r"""정적 검증: 완성된 맵 파일(lvl/txt)만 읽고 잰 값을 생성할 때 정한 파라미터와 비교한다.

실행 (이 폴더에서. 파이썬 3.8 이상이면 되고 맵 생성기 저장소나 clingo는 필요 없다):
    python check_maps.py maps\20261218-200500_기본40장
    python check_maps.py maps\20261218-200500_기본40장 --name 기준선          # 결과 폴더 이름 뒤에 붙일 말
    python check_maps.py 내맵.lvl --params 설정.json --out results\내맵
    python check_maps.py maps\20261218-200500_기본40장 --unity Unity가_내보낸_폴더

결과는 실행할 때마다 새 폴더 results\<시각>[_이름]\에 쓰므로 이전 실험이 덮어써지지 않는다.
--out으로 이미 결과가 있는 폴더를 주면 멈추고, --overwrite를 붙이면 그 폴더의 결과 파일만 지우고 다시 쓴다.
실행마다 run.json(명령, 입력, 요약)을 남기고, results\runs.csv에 한 줄씩 쌓아 실험끼리 비교할 수 있게 한다.

맵 하나마다 같은 이름의 '<이름>.params.json'에 설정값을 둔다(ai.py의 파라미터 이름과 같다). --params를 주면 모든 맵에 그 설정을 쓴다.
결과: checks.csv(맵×검사 한 줄씩), maps.csv(맵마다 잰 값), summary.csv(검사별 일치율·위반율), groups.csv(묶음별), 그래프 PNG(matplotlib가 없으면 SVG), report.html
"""
import argparse
import csv
import datetime
import glob
import json
import os
import sys
from collections import Counter, OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import charts  # noqa: E402
import measure as m  # noqa: E402
import runs  # noqa: E402
from unity import compare_grids, find_unity_file, read_unity  # noqa: E402

HARD_TARGET = 1.0       # 하드 제약 일치율 목표 100%
SOFT_TARGET = 0.10      # 소프트 제약 위반율 목표 10% 이하 (2026-12-27에 5%에서 바꿈)
UNITY_TARGET = 1.0      # Unity 배치 후 칸 일치율 목표 100%

# 검사 이름 -> (보여 줄 이름, 종류)
CHECKS = OrderedDict([
    ('width', ('맵 길이', 'hard')),
    ('item', ('아이템 수', 'hard')),
    ('enemy', ('적 수', 'hard')),
    ('brick', ('벽돌 수', 'hard')),
    ('pipe', ('파이프 수', 'hard')),
    ('block', ('쌓인 땅 수', 'hard')),
    ('gap', ('구멍 칸 합계', 'hard')),
    ('pit_width', ('구멍 너비', 'hard')),
    ('platform_max', ('발판 최대 길이', 'hard')),
    ('safe_start', ('시작 안전 구역', 'hard')),
    ('reachable', ('클리어 가능', 'hard')),
    ('platform_min', ('발판 최소 길이', 'soft')),
    ('platform_gap_min', ('발판 최소 간격', 'soft')),
    ('platform_gap_max', ('발판 최대 간격', 'soft')),
    ('unity_cells', ('Unity 칸 일치', 'unity')),
])
COUNT_NAMES = ('item', 'enemy', 'brick', 'pipe', 'block', 'gap')
GRADE_NAMES = {'hard': '상', 'medium': '중', 'easy': '하'}    # 이전 실험 폴더(my_txt/output/experiment) 이름
RELAX = 2    # app.make_map은 정확한 수로 못 풀면 이만큼 더 많이 나오는 것을 허용해 다시 푼다


def number(params, name):
    value = params.get(name)
    return None if value is None or isinstance(value, bool) else int(value)


def check_map(grid, params, moves):
    """맵 하나의 검사 결과 목록. 설정이 없는(자동, 끔) 항목은 검사하지 않는다."""
    rows, cols = len(grid), len(grid[0])
    area = m.section_to_area(params.get('section'), rows, cols)
    locks = [m.section_to_area(one, rows, cols) for one in params.get('locks') or ()]

    def is_free(rr, cc):    # 플랫폼, 구멍 너비, 안전 구역 조건은 구역 안의 잠그지 않은 칸에만 걸린다 (app.free_rects)
        return m.inside(area, rr, cc) and not any(m.inside(one, rr, cc) for one in locks)

    def touches_free(rr, start, size):
        return any(is_free(rr, cc) for cc in range(start, start + size))

    results = []

    def add(check, setting, measured, n, violations, detail=''):
        name, kind = CHECKS[check]
        results.append({'check': check, 'name': name, 'kind': kind, 'setting': setting, 'measured': measured,
                        'n': n, 'violations': violations, 'passed': violations == 0, 'detail': detail})

    cols_set = number(params, 'cols')
    if cols_set is not None:
        add('width', cols_set, cols, 1, int(cols != cols_set))

    for name in COUNT_NAMES:
        value = number(params, name)
        if value is None:
            continue
        if name == 'gap' and area[2] < rows:
            continue    # 구역이 바닥 줄을 포함하지 않으면 앱도 구멍 수를 걸지 않는다
        found = m.count_tiles(grid, name, area)
        detail = ''
        if value < found <= value + RELAX:
            detail = '정확한 수가 아님. 앱이 +%d까지 허용해 다시 푼 결과로 보임' % RELAX
        elif found != value:
            detail = '차이 %+d' % (found - value)
        add(name, value, found, 1, int(found != value), detail)

    gap = number(params, 'gap') or 0
    if gap and not params.get('section'):
        low, high = m.pit_widths(gap)
        widths = [size for start, size in m.pits(grid) if touches_free(rows - 1, start, size)]
        bad = [size for size in widths if not low <= size <= high]
        add('pit_width', '%d~%d' % (low, high), ' '.join(map(str, widths)) or '-', len(widths), len(bad),
            ('범위 밖: ' + ' '.join(map(str, bad))) if bad else '')

    top = number(params, 'platformMax') or 0
    if top:
        found = [one for one in m.floating_runs(grid) if touches_free(*one)]
        bad = [one for one in found if one[2] > top]
        add('platform_max', top, max((one[2] for one in found), default=0), len(found), len(bad),
            ' '.join('%d행%d열(%d칸)' % (rr + 1, cc + 1, size) for rr, cc, size in bad))

    safe = number(params, 'safeStart') or 0
    if safe:
        problems = m.safe_start_problems(grid, safe)
        if problems is not None:
            problems = [one for one in problems if is_free(one[0], one[1])]
            add('safe_start', safe, len(problems), 1, int(bool(problems)),
                ' '.join('%d행%d열%s' % (rr + 1, cc + 1, '구멍' if text != 'E' else '적') for rr, cc, text in problems))

    step = number(params, 'maxStep') or None
    reach = m.reachable(grid, moves, step)
    if reach is not None:
        ok, moves_used = reach
        add('reachable', '가능' + (' (높이 차 %d 이하)' % step if step else ''), moves_used if ok else '불가능', 1, int(not ok))

    small = number(params, 'platformMin') or 0
    found = [one for one in m.platforms(grid) if touches_free(*one)]
    if small > 1:
        bad = [one for one in found if one[2] < small]
        add('platform_min', small, ' '.join(str(one[2]) for one in found) or '-', len(found), len(bad),
            ' '.join('%d행%d열(%d칸)' % (rr + 1, cc + 1, size) for rr, cc, size in bad))
    spaces = [one for one in m.platform_gaps(grid) if touches_free(*one)]
    near = number(params, 'platformGap') or 0
    if near > 1:
        bad = [one for one in spaces if one[2] < near]
        add('platform_gap_min', near, ' '.join(str(one[2]) for one in spaces) or '-', len(spaces), len(bad),
            ' '.join('%d행%d열(%d칸)' % (rr + 1, cc + 1, size) for rr, cc, size in bad))
    far = number(params, 'platformGapMax') or 0
    if far:
        bad = [one for one in spaces if one[2] > far]
        add('platform_gap_max', far, ' '.join(str(one[2]) for one in spaces) or '-', len(spaces), len(bad),
            ' '.join('%d행%d열(%d칸)' % (rr + 1, cc + 1, size) for rr, cc, size in bad))
    return results


def describe(grid, params, moves):
    """맵 하나의 잰 값 (maps.csv 한 줄)."""
    rows, cols = len(grid), len(grid[0])
    plats, spaces, holes = m.platforms(grid), m.platform_gaps(grid), m.pits(grid)
    reach = m.reachable(grid, moves, number(params, 'maxStep') or None)
    info = OrderedDict([('rows', rows), ('cols', cols)])
    for name in COUNT_NAMES:
        info[name] = m.count_tiles(grid, name)
    info['pits'] = len(holes)
    info['pit_widths'] = ' '.join(str(size) for _, size in holes)
    info['platforms'] = len(plats)
    info['platform_mean'] = round(sum(one[2] for one in plats) / len(plats), 2) if plats else ''
    info['platform_gaps'] = len(spaces)
    info['platform_gap_mean'] = round(sum(one[2] for one in spaces) / len(spaces), 2) if spaces else ''
    # 이전 검사기(my_txt/txt.py)의 낙사구역 비율: 바닥 줄에서 딛을 수 없는 칸의 비율
    info['fall_zone_ratio'] = round(sum(text in m.OPEN for text in grid[-1]) / cols, 4)
    info['reachable'] = '' if reach is None else reach[0]
    info['path_moves'] = '' if reach is None or not reach[0] else reach[1]
    return info


def find_maps(paths):
    found = []
    for path in paths:
        if os.path.isdir(path):
            found += sorted(glob.glob(os.path.join(path, '*.lvl')) + glob.glob(os.path.join(path, '*.txt')), key=natural)
        elif any(ch in path for ch in '*?'):
            found += sorted(glob.glob(path))
        else:
            found.append(path)
    return found


def natural(path):
    """1, 2, 10 순서로 정렬한다."""
    stem = stem_of(path)
    return (0, int(stem), '') if stem.isdigit() else (1, 0, stem)


def map_names(paths):
    """결과에 쓸 맵 이름. 폴더가 달라 이름이 겹치면(easy/1.txt, hard/1.txt) 폴더 이름을 앞에 붙인다."""
    stems = [stem_of(path) for path in paths]
    return [('%s/%s' % (folder_of(path), stem)) if stems.count(stem) > 1 else stem for path, stem in zip(paths, stems)]


def folder_of(path):
    return os.path.basename(os.path.dirname(os.path.abspath(path)))


def stem_of(path):
    return os.path.splitext(os.path.basename(path))[0]


def load_params(path, shared):
    if shared is not None:
        return shared
    # 맵마다의 <이름>.params.json, 없으면 같은 폴더의 params.json(그 폴더의 모든 맵에 같은 설정, 예: 난이도별 폴더)
    for side in (os.path.splitext(path)[0] + '.params.json', os.path.join(os.path.dirname(path), 'params.json')):
        if os.path.exists(side):
            with open(side, encoding='utf-8-sig') as f:
                return json.load(f)
    return None


def write_csv(path, rows, fields):
    # 엑셀에서 한글이 깨지지 않게 BOM을 붙인다
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


def summarize(checks, maps_count):
    """검사별 요약 줄 목록과 전체 요약."""
    by_check = defaultdict(list)
    for one in checks:
        by_check[one['check']].append(one)
    lines = []
    for check, (name, kind) in CHECKS.items():
        found = by_check.get(check)
        if not found:
            continue
        line = OrderedDict([('check', check), ('name', name), ('kind', kind), ('maps', len(found)),
                            ('maps_passed', sum(one['passed'] for one in found))])
        if kind == 'soft':
            items = sum(one['n'] for one in found)
            bad = sum(one['violations'] for one in found)
            line.update(items=items, violations=bad, rate=round(bad / items, 4) if items else '',
                        target='위반율 <= %d%%' % (SOFT_TARGET * 100), met=(bad / items <= SOFT_TARGET) if items else '')
        elif kind == 'unity':
            items = sum(one['n'] for one in found)
            bad = sum(one['violations'] for one in found)
            line.update(items=items, violations=bad, rate=round((items - bad) / items, 4) if items else '',
                        target='칸 일치율 = 100%', met=bad == 0)
        else:
            line.update(items=len(found), violations=sum(not one['passed'] for one in found),
                        rate=round(line['maps_passed'] / len(found), 4), target='일치율 = 100%',
                        met=line['maps_passed'] == len(found))
        lines.append(line)

    hard = [one for one in checks if one['kind'] == 'hard']
    soft = [one for one in checks if one['kind'] == 'soft']
    soft_items = sum(one['n'] for one in soft)
    soft_bad = sum(one['violations'] for one in soft)
    hard_maps = defaultdict(bool)
    for one in hard:
        hard_maps[one['map']] |= not one['passed']
    total = OrderedDict([
        ('maps', maps_count),
        ('hard_checks', len(hard)), ('hard_passed', sum(one['passed'] for one in hard)),
        ('hard_rate', round(sum(one['passed'] for one in hard) / len(hard), 4) if hard else ''),
        ('maps_all_hard_passed', sum(not failed for failed in hard_maps.values())),
        ('soft_items', soft_items), ('soft_violations', soft_bad),
        ('soft_rate', round(soft_bad / soft_items, 4) if soft_items else ''),
    ])
    total['hard_met'] = (total['hard_passed'] == len(hard)) if hard else ''
    total['soft_met'] = (soft_bad / soft_items <= SOFT_TARGET) if soft_items else ''    # 검사할 것이 없으면 ''
    return lines, total


AVERAGED = ('cols', 'item', 'enemy', 'brick', 'pipe', 'block', 'gap', 'pits', 'platforms', 'platform_mean', 'platform_gap_mean',
            'fall_zone_ratio', 'path_moves')


def group_lines(checks, maps, groups):
    """묶음마다 하드·소프트 결과와, 잰 값의 평균(이전 검사기의 등급별 평균 줄)."""
    lines = []
    for group in groups:
        found = [one for one in checks if one['group'] == group]
        infos = [info for info in maps if info['group'] == group]
        hard = [one for one in found if one['kind'] == 'hard']
        soft = [one for one in found if one['kind'] == 'soft']
        items = sum(one['n'] for one in soft)
        lines.append(OrderedDict([
            ('group', group), ('maps', len(infos)),
            ('hard_checks', len(hard)), ('hard_passed', sum(one['passed'] for one in hard)),
            ('hard_rate', round(sum(one['passed'] for one in hard) / len(hard), 4) if hard else ''),
            ('soft_items', items), ('soft_violations', sum(one['violations'] for one in soft)),
            ('soft_rate', round(sum(one['violations'] for one in soft) / items, 4) if items else ''),
        ]))
        for name in AVERAGED:
            values = [info[name] for info in infos if info.get(name) not in ('', None)]
            lines[-1]['mean_' + name] = round(sum(values) / len(values), 3) if values else ''
    return lines


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='완성된 맵 파일만 읽고 설정값과 비교한다.')
    ap.add_argument('maps', nargs='+', help='맵 파일(lvl/txt), 폴더, 또는 와일드카드')
    ap.add_argument('--params', help='모든 맵에 쓸 설정 JSON. 없으면 맵마다 <이름>.params.json')
    ap.add_argument('--out', help='결과 폴더. 없으면 results\\<시각>[_이름]\\를 새로 만든다')
    ap.add_argument('--name', help='새 결과 폴더 이름 뒤에 붙일 말 (예: 기준선, 6단계수정)')
    ap.add_argument('--overwrite', action='store_true', help='--out 폴더에 결과가 있어도 지우고 다시 쓴다')
    ap.add_argument('--unity', help='Unity가 내보낸 맵 폴더. 같은 이름의 txt/lvl/json을 찾아 칸마다 비교한다')
    args = ap.parse_args()

    moves = m.platform_moves()    # 이동 규칙만 쓴다. 솔버 결과는 쓰지 않는다
    shared = None
    if args.params:
        with open(args.params, encoding='utf-8-sig') as f:
            shared = json.load(f)

    paths = find_maps(args.maps)
    if not paths:
        inner = sorted(folder for path in args.maps if os.path.isdir(path) for folder in os.listdir(path)
                       if glob.glob(os.path.join(path, folder, '*.lvl')) or glob.glob(os.path.join(path, folder, '*.txt')))
        sys.exit('맵 파일을 찾지 못했습니다: %s%s' % (' '.join(args.maps), (
            '\n하위 폴더는 섞이지 않게 따로 검사합니다. 실험 하나를 골라 주세요: ' + ', '.join(inner)) if inner else ''))
    args.out = args.out or runs.new_folder(RESULTS, args.name)
    runs.prepare(args.out, args.overwrite, OUTPUT_FILES)
    began = datetime.datetime.now()

    checks, maps, mismatches, problems = [], [], [], []
    spread = OrderedDict()    # 묶음 -> 발판 길이·간격 분포와 설정 범위 (그래프용)
    for path, name in zip(paths, map_names(paths)):
        stem = stem_of(path)
        try:
            grid = m.read_grid(path)
        except (OSError, ValueError) as err:
            problems.append('%s: 읽지 못함 (%s)' % (path, err))
            continue
        params = load_params(path, shared)
        if params is None:
            problems.append('%s: 설정 파일(%s.params.json)이 없어 잰 값만 남깁니다' % (path, stem))
            params = {}
        group = str(params.get('group') or GRADE_NAMES.get(folder_of(path), folder_of(path)))
        odd = set(''.join(grid)) - set(m.KNOWN)
        if odd:
            problems.append('%s: 모르는 타일 %s (막힌 칸으로 봄)' % (name, ' '.join(sorted(odd))))
        found = check_map(grid, params, moves)
        if args.unity:
            other = find_unity_file(args.unity, stem)
            if other is None:
                problems.append('%s: Unity 파일 없음' % stem)
            else:
                try:
                    same = compare_grids(grid, read_unity(other))
                except (OSError, ValueError, KeyError) as err:
                    problems.append('%s: Unity 파일을 읽지 못함 (%s)' % (other, err))
                else:
                    name, kind = CHECKS['unity_cells']
                    found.append({'check': 'unity_cells', 'name': name, 'kind': kind, 'setting': '100%',
                                  'measured': '%.2f%%' % (same['rate'] * 100), 'n': same['cells'],
                                  'violations': len(same['mismatches']), 'passed': not same['mismatches'],
                                  'detail': '' if same['same_size'] else '크기가 다름'})
                    mismatches += [{'map': name, 'row': rr + 1, 'col': cc + 1, 'expected': want, 'unity': got}
                                   for rr, cc, want, got in same['mismatches']]
        for one in found:
            one.update(map=name, group=group)
        checks += found
        info = OrderedDict([('map', name), ('group', group), ('seed', params.get('seed', ''))])
        for name in ('cols', *COUNT_NAMES, 'platformMin', 'platformMax', 'platformGap', 'platformGapMax', 'maxStep', 'safeStart'):
            info['set_' + name] = '' if params.get(name) is None else params[name]
        info.update(describe(grid, params, moves))
        info['hard_failed'] = sum(not one['passed'] for one in found if one['kind'] == 'hard')
        info['soft_items'] = sum(one['n'] for one in found if one['kind'] == 'soft')
        info['soft_violations'] = sum(one['violations'] for one in found if one['kind'] == 'soft')
        unity = [one for one in found if one['kind'] == 'unity']
        info['unity_rate'] = round((unity[0]['n'] - unity[0]['violations']) / unity[0]['n'], 4) if unity else ''
        maps.append(info)
        data = spread.setdefault(group, {'sizes': Counter(), 'gaps': Counter(),
                                         'size_range': (number(params, 'platformMin') or 0, number(params, 'platformMax') or 0),
                                         'gap_range': (number(params, 'platformGap') or 0, number(params, 'platformGapMax') or 0)})
        data['sizes'].update(one[2] for one in m.platforms(grid))
        data['gaps'].update(one[2] for one in m.platform_gaps(grid))

    if not maps:
        sys.exit('읽은 맵이 없습니다.\n' + '\n'.join(problems))
    groups = list(OrderedDict.fromkeys(info['group'] for info in maps))
    summary, total = summarize(checks, len(maps))
    by_group = group_lines(checks, maps, groups)

    write_csv(os.path.join(args.out, 'checks.csv'), checks,
              ['map', 'group', 'check', 'name', 'kind', 'setting', 'measured', 'n', 'violations', 'passed', 'detail'])
    write_csv(os.path.join(args.out, 'maps.csv'), maps, list(maps[0]))
    write_csv(os.path.join(args.out, 'summary.csv'), summary,
              ['check', 'name', 'kind', 'maps', 'maps_passed', 'items', 'violations', 'rate', 'target', 'met'])
    write_csv(os.path.join(args.out, 'groups.csv'), by_group, list(by_group[0]))
    if args.unity:
        write_csv(os.path.join(args.out, 'unity_mismatches.csv'), mismatches, ['map', 'row', 'col', 'expected', 'unity'])
    with open(os.path.join(args.out, 'total.json'), 'w', encoding='utf-8') as f:
        json.dump(total, f, ensure_ascii=False, indent=1)
    record = OrderedDict([('time', began.strftime('%Y-%m-%d %H:%M:%S')), ('command', ' '.join(sys.argv)),
                          ('maps_input', [os.path.abspath(path) for path in args.maps]),
                          ('params', os.path.abspath(args.params) if args.params else '맵마다 <이름>.params.json'),
                          ('unity', os.path.abspath(args.unity) if args.unity else ''), ('total', total),
                          ('notices', problems)])
    with open(os.path.join(args.out, 'run.json'), 'w', encoding='utf-8') as f:
        json.dump(record, f, ensure_ascii=False, indent=1)

    figures = charts.make_all(args.out, summary, checks, by_group, spread, HARD_TARGET, SOFT_TARGET)
    try:
        import charts_paper    # 논문용 그림(paper\\). matplotlib가 있을 때만
    except ImportError:
        pass
    else:
        charts_paper.make_all(args.out, summary, checks, by_group, spread, HARD_TARGET, SOFT_TARGET, total)
    charts.write_report(os.path.join(args.out, 'report.html'), total, summary, by_group, checks, figures, problems,
                        HARD_TARGET, SOFT_TARGET)

    print('맵 %d장 검사' % len(maps))
    print('하드 제약 일치율: %s (%d/%d) %s' % (percent(total['hard_rate']), total['hard_passed'], total['hard_checks'],
                                         VERDICT[total['hard_met']]))
    print('소프트 제약 위반율: %s (%d/%d) %s' % (percent(total['soft_rate']), total['soft_violations'], total['soft_items'],
                                          VERDICT[total['soft_met']]))
    for line in summary:
        print('  %-10s %-4s %s' % (line['name'], line['kind'], percent(line['rate'])))
    for line in problems:
        print('알림: ' + line)
    print('결과: ' + os.path.abspath(args.out))
    if os.path.abspath(os.path.dirname(os.path.abspath(args.out))) == os.path.abspath(RESULTS):
        runs.append_index(os.path.join(RESULTS, 'runs.csv'), OrderedDict([
            ('folder', os.path.basename(os.path.abspath(args.out))), ('time', record['time']),
            ('maps_input', ' '.join(args.maps)), ('maps', total['maps']),
            ('hard_rate', total['hard_rate']), ('hard_met', total['hard_met']),
            ('soft_rate', total['soft_rate']), ('soft_met', total['soft_met']),
            ('unity', 'O' if args.unity else '')]))


RESULTS = os.path.join(HERE, 'results')
OUTPUT_FILES = ('checks.csv', 'maps.csv', 'summary.csv', 'groups.csv', 'unity_mismatches.csv', 'total.json', 'run.json',
                'report.html', '*.png', '*.svg', 'paper/*.pdf', 'paper/*.png', 'paper/captions.md')
VERDICT = {True: '목표 달성', False: '목표 미달', '': '검사 없음'}


def percent(value):
    return '-' if value == '' else '%.1f%%' % (value * 100)


if __name__ == '__main__':
    main()
