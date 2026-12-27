"""검증용 맵 세트 4가지를 만든다. 모든 세트가 같은 크기(64열 × 샘플 높이 14행)다.

생성기 저장소의 파이썬(clingo가 있는 .venv)으로 이 폴더에서 실행한다.
    ..\\..\\ai_sturgeon\\.venv\\Scripts\\python make_sets.py difficulty            # 세트1: 난이도 1~6단계 × 난수 1~10 = 60장
    ..\\..\\ai_sturgeon\\.venv\\Scripts\\python make_sets.py baseline              # 세트3: 파라미터·제약을 더하지 않은 기존 Sturgeon 60장
    ..\\..\\ai_sturgeon\\.venv\\Scripts\\python make_sets.py locks --base <세트1 폴더>  # 세트4: 세트1 맵 일부를 잠그고 다시 만들기
    ..\\..\\ai_sturgeon\\.venv\\Scripts\\python make_sets.py chat                  # 세트2: AI 챗 요청 문장 20개 (Claude API 비용이 든다)

맵은 정적 검사기 폴더의 maps\\<시각>_<세트 이름>\\에 새로 만들고(덮어쓰지 않음), 맵마다 <이름>.params.json을 남긴다.
기존 코드는 고치지 않는다. 편집기와 같은 경로(app.make_map, ai.ask)를 그대로 부른다.
"""
import argparse
import csv
import json
import os
import shutil
import sys
import time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKER = os.path.join(os.path.dirname(HERE), 'sturgeon_검사기')
sys.path.insert(0, CHECKER)

import repo  # noqa: E402
import runs  # noqa: E402
from make_maps import COUNT_KEYS, PLATFORM_KEYS, request  # noqa: E402  편집기와 같은 요청 모양

COLS = 64
SAMPLE = 'mario-1-1-clean.lvl'    # 편집기의 기본 샘플(samples 폴더에서 이름순 첫 쌍)

# ai_prompt.md의 난이도 표(64열, 2026-12-18 기준). AI 챗이 "쉬운 맵" 등에 쓰는 값과 같다
LEVELS = {
    'L1': {'label': '1 아주 쉬움', 'item': 16, 'enemy': 0, 'gap': 0, 'brick': 32,
           'platformMin': 5, 'platformMax': 0, 'platformGap': 0, 'platformGapMax': 3, 'safeStart': 8},
    'L2': {'label': '2 쉬움', 'item': 12, 'enemy': 4, 'gap': 8, 'brick': 28,
           'platformMin': 3, 'platformMax': 6, 'platformGap': 0, 'platformGapMax': 4, 'safeStart': 6},
    'L3': {'label': '3 보통', 'item': 8, 'enemy': 8, 'gap': 18, 'brick': 22,
           'platformMin': 2, 'platformMax': 4, 'platformGap': 2, 'platformGapMax': 6, 'safeStart': 5},
    'L4': {'label': '4 어려움', 'item': 4, 'enemy': 11, 'gap': 21, 'brick': 18,
           'platformMin': 0, 'platformMax': 3, 'platformGap': 4, 'platformGapMax': 0, 'safeStart': 4},
    'L5': {'label': '5 아주 어려움', 'item': 2, 'enemy': 12, 'gap': 19, 'brick': 16,
           'platformMin': 0, 'platformMax': 2, 'platformGap': 5, 'platformGapMax': 0, 'safeStart': 2},
    'L6': {'label': '6 한계', 'item': 0, 'enemy': 13, 'gap': 21, 'brick': 14,
           'platformMin': 0, 'platformMax': 2, 'platformGap': 6, 'platformGapMax': 0, 'safeStart': 2},
}
for _one in LEVELS.values():
    _one['cols'] = COLS

# 세트2: 기획자가 AI 챗에 하는 말. 모두 새 맵을 만드는 요청이다
CHAT_MESSAGES = [
    '쉬운 맵 만들어줘', '아주 쉬운 맵으로 만들어줘', '중간 난이도로 만들어줘', '어려운 맵 만들어줘', '아주 어려운 맵 만들어줘',
    '적 많은 맵 만들어줘', '적 적은 맵 만들어줘', '아이템 많은 맵 만들어줘', '구덩이 큰 맵 만들어줘', '구덩이가 작은 맵 만들어줘',
    '구덩이 없는 맵 만들어줘', '발판 많은 맵 만들어줘', '발판이 크고 촘촘한 맵 만들어줘', '발판이 작고 띄엄띄엄 있는 맵 만들어줘',
    '파이프 많은 맵 만들어줘', '아이템 5개, 적 3마리로 만들어줘', '초보자가 편하게 즐길 수 있는 맵 만들어줘',
    '숙련자를 위한 도전적인 맵 만들어줘', '적은 많지만 구덩이는 없는 맵 만들어줘', '시작 지점은 안전하고 적당히 어려운 맵 만들어줘',
]

# 세트4: 잠글 구간. app.make_map의 모양 [행 시작, 열 시작, 행 끝, 열 끝] (0부터, 끝은 포함 안 함)
LOCK_PATTERNS = {
    'A 앞쪽 16열': [[0, 0, 14, 16]],
    'B 가운데 16열': [[0, 24, 14, 40]],
    'C 앞 12열 + 뒤쪽 위 16×9': [[0, 0, 14, 12], [0, 48, 9, 64]],
}
LOCK_SOURCES = [('L%d' % level, seed) for level in range(1, 7) for seed in (1, 2)]    # 12장
LOCK_SEED_SHIFT = 100    # 다시 만들 때의 난수 번호 = 원래 번호 + 100

_worker = {}


def setup():
    """worker마다 한 번: 생성기를 불러오고 샘플을 읽는다."""
    if not _worker:
        root = repo.use_repo(os.environ.get('STURGEON_REPO') or repo.REPO)
        import app
        from sturgeon_core.common import read_level
        _worker['app'] = app
        _worker['root'] = root
        _worker['texts'] = [''.join(row) for row in read_level(os.path.join(root, 'samples', SAMPLE))]
    return _worker


def saved_params(params, group, seed, extra=None):
    return {'group': group, 'seed': seed, 'sample': SAMPLE, 'keepHeight': params.get('keepHeight', True),
            **{name: params.get(name) for name in ('cols', *COUNT_KEYS, *PLATFORM_KEYS, 'safeStart')}, **(extra or {})}


def write_map(folder, stem, tiles, params):
    with open(os.path.join(folder, stem + '.lvl'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(tiles) + '\n')
    with open(os.path.join(folder, stem + '.params.json'), 'w', encoding='utf-8') as f:
        json.dump(params, f, ensure_ascii=False, indent=1)


def make_one(job):
    """job = (stem, 요청). 편집기와 같은 app.make_map으로 만든다."""
    stem, req = job
    app = setup()['app']
    req = {**req, 'sample': {'texts': setup()['texts']}}
    began = time.time()
    try:
        result, error = app.make_map(req), ''
    except TimeoutError:
        result, error = None, '시간 초과'
    except RuntimeError as err:
        result, error = None, str(err)
    if result is None and not error:
        error = '조건을 모두 만족하는 맵이 없음. ' + app.why_impossible(req)
    return stem, round(time.time() - began, 1), result, error


def baseline_one(job):
    """파라미터·제약을 더하지 않은 기존 Sturgeon: 패턴, 타일 분포, 도달 가능성만. 같은 샘플, 같은 크기, 같은 시작·끝 칸."""
    stem, seed = job
    w = setup()
    from generate import generate
    from sturgeon_core.learn import learn
    scheme = learn([w['texts']])
    began = time.time()
    try:
        result, error = generate(scheme, len(w['texts']), COLS, seed=seed, ends=w['app'].ENDS, time_limit=w['app'].TIME_LIMIT), ''
    except TimeoutError:
        result, error = None, '시간 초과'
    return stem, round(time.time() - began, 1), result, error or ('' if result else '맵 없음')


def run_jobs(func, jobs, workers):
    with Pool(workers) as pool:
        for done in pool.imap(func, jobs):
            stem, seconds, result, error = done
            print('%-12s %5.1f초 %s' % (stem, seconds, 'ok' if result else '실패: ' + error), flush=True)
            yield done


def write_log(folder, log):
    with open(os.path.join(folder, 'make_log.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(log[0]))
        writer.writeheader()
        writer.writerows(log)
    done = [one for one in log if one['status'] == 'ok']
    print('성공 %d/%d, 평균 %.1f초 -> %s' % (len(done), len(log), sum(one['seconds'] for one in done) / max(1, len(done)), folder))


def new_set_folder(name):
    folder = runs.new_folder(os.path.join(CHECKER, 'maps'), name)
    os.makedirs(folder)
    return folder


# ---------------------------------------------------------------- 세트1

def make_difficulty(args):
    out = new_set_folder('세트1_난이도')
    jobs, info = [], {}
    for key, params in LEVELS.items():
        os.makedirs(os.path.join(out, key), exist_ok=True)
        for seed in args.seeds:
            stem = '%s-s%02d' % (key, seed)
            jobs.append((stem, request(params, seed, None)))
            info[stem] = (key, params, seed)
    log = []
    for stem, seconds, result, error in run_jobs(make_one, jobs, args.workers):
        key, params, seed = info[stem]
        log.append({'map': stem, 'group': params['label'], 'seed': seed, 'seconds': seconds,
                    'status': 'ok' if result else '실패: ' + error,
                    'app_platform_problems': ' '.join(map(str, result['platformProblems'])) if result else ''})
        if result:
            write_map(os.path.join(out, key), stem, result['tiles'], saved_params(params, params['label'], seed))
    write_log(out, log)


# ---------------------------------------------------------------- 세트3

def make_baseline(args):
    out = new_set_folder('세트3_기준Sturgeon')
    target = runs.new_folder(os.path.join(CHECKER, 'maps'), '세트3_기준Sturgeon_목표대조')
    os.makedirs(target)
    seeds = list(range(1, 61))
    log = []
    for stem, seconds, result, error in run_jobs(baseline_one, [('B-s%02d' % seed, seed) for seed in seeds], args.workers):
        seed = int(stem.split('-s')[1])
        log.append({'map': stem, 'group': '기준', 'seed': seed, 'seconds': seconds, 'status': 'ok' if result else '실패: ' + error,
                    'app_platform_problems': ''})
        if not result:
            continue
        # 기본 검사: 기존 Sturgeon에는 타일 수·플랫폼 설정이 없으므로 길이와 클리어 가능만 비교하고 나머지는 잰 값만 남긴다
        write_map(out, stem, result['tiles'], saved_params({'cols': COLS, 'safeStart': 0, 'keepHeight': False}, '기준 Sturgeon', seed))
        # 목표 대조: 같은 맵을 난이도 표의 목표값과 비교한다(난수 1~10 -> 1단계, 11~20 -> 2단계 ...). 제약 없이 의도를 맞추는지 본다
        key = 'L%d' % ((seed - 1) // 10 + 1)
        params = LEVELS[key]
        write_map(target, stem, result['tiles'], saved_params(params, '기준 vs ' + params['label'], seed, {'keepHeight': False}))
    write_log(out, log)
    shutil.copy(os.path.join(out, 'make_log.csv'), os.path.join(target, 'make_log.csv'))


# ---------------------------------------------------------------- 세트4

def lock_to_section(lock):
    """app 모양 -> ai.py/검사기 모양 [첫 열, 마지막 열, 첫 행, 마지막 행] (1부터)."""
    r0, c0, r1, c1 = lock
    return [c0 + 1, c1, r0 + 1, r1]


def make_locks(args):
    base = os.path.abspath(args.base)
    out = new_set_folder('세트4_구간잠금')
    jobs, info = [], {}
    patterns = list(LOCK_PATTERNS.items())
    for number, (key, seed) in enumerate(LOCK_SOURCES):
        source = os.path.join(base, key, '%s-s%02d.lvl' % (key, seed))
        with open(source, encoding='utf-8') as f:
            tiles = [line.rstrip('\n') for line in f if line.strip()]
        name, locks = patterns[number % len(patterns)]
        stem = 'K%02d-%s-s%02d' % (number + 1, key, seed)
        req = request(LEVELS[key], seed + LOCK_SEED_SHIFT, None)
        req.update(tiles=tiles, locks=locks)
        jobs.append((stem, req))
        info[stem] = (key, seed, name, locks, tiles, source)
    log, kept_rows = [], []
    for stem, seconds, result, error in run_jobs(make_one, jobs, args.workers):
        key, seed, name, locks, old, source = info[stem]
        params = LEVELS[key]
        cells = [(rr, cc) for rr in range(len(old)) for cc in range(len(old[0])) if any(a <= rr < c and b <= cc < d for a, b, c, d in locks)]
        row = {'map': stem, 'source': os.path.relpath(source, CHECKER), 'group': params['label'], 'lock_pattern': name,
               'locks': json.dumps([lock_to_section(one) for one in locks]), 'seed': seed + LOCK_SEED_SHIFT, 'seconds': seconds,
               'status': 'ok' if result else '실패: ' + error, 'locked_cells': len(cells)}
        if result:
            new = result['tiles']
            same = sum(new[rr][cc] == old[rr][cc] for rr, cc in cells)
            changed_free = sum(new[rr][cc] != old[rr][cc] for rr in range(len(old)) for cc in range(len(old[0])) if (rr, cc) not in set(cells))
            free_cells = len(old) * len(old[0]) - len(cells)
            row.update(locked_kept=same, lock_kept_rate=round(same / len(cells), 4), free_cells=free_cells, free_changed=changed_free,
                       free_changed_rate=round(changed_free / free_cells, 4))
            extra = {'locks': [lock_to_section(one) for one in locks], 'lockSource': os.path.basename(source)}
            write_map(out, stem, new, saved_params(params, '잠금 ' + name, seed + LOCK_SEED_SHIFT, extra))
            with open(os.path.join(out, stem + '.original.json'), 'w', encoding='utf-8') as f:
                json.dump({'tiles': old, 'locks_app': locks}, f, ensure_ascii=False, indent=1)
        log.append({key2: row.get(key2, '') for key2 in ('map', 'group', 'seed', 'seconds', 'status')} | {'app_platform_problems': ''})
        kept_rows.append(row)
    write_log(out, log)
    fields = ['map', 'source', 'group', 'lock_pattern', 'locks', 'seed', 'seconds', 'status', 'locked_cells', 'locked_kept', 'lock_kept_rate',
              'free_cells', 'free_changed', 'free_changed_rate']
    with open(os.path.join(out, 'lock_check.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows({key: one.get(key, '') for key in fields} for one in kept_rows)
    done = [one for one in kept_rows if one.get('locked_cells') and one.get('locked_kept') is not None and 'locked_kept' in one]
    total, kept = sum(one['locked_cells'] for one in done), sum(one['locked_kept'] for one in done)
    print('잠근 칸 유지: %d/%d (%.2f%%), 맵 %d장' % (kept, total, 100 * kept / max(1, total), len(done)))


# ---------------------------------------------------------------- 세트2

DEFAULT_PARAMS = {'cols': 64, 'safeStart': 5, 'keepHeight': True, 'section': None, 'locks': [],
                  'item': None, 'gap': None, 'brick': None, 'pipe': None, 'block': None, 'enemy': None,
                  'platformMin': 0, 'platformMax': 0, 'platformGap': 0, 'platformGapMax': 0, 'maxStep': 0}
TILE_NAMES = ['아이템', '구멍', '벽돌', '파이프', '쌓인 땅', '적']


def make_chat(args):
    w = setup()
    import ai
    texts = w['texts']
    air_enemy = any(text == 'E' and (r + 1 >= len(texts) or texts[r + 1][c] in '-o') for r, row in enumerate(texts) for c, text in enumerate(row))
    out = new_set_folder('세트2_AI챗')
    log, talks = [], []
    messages = CHAT_MESSAGES[:args.limit] if args.limit else CHAT_MESSAGES
    for number, message in enumerate(messages, 1):
        stem = 'C%02d' % number
        seed = number
        params, history, last_error = dict(DEFAULT_PARAMS), [], None
        record = {'map': stem, 'message': message, 'seed': seed}
        result, tries = None, 0
        for attempt in range(2):    # 편집기처럼 실패하면 한 번만 AI에게 완화를 부탁한다
            said = message if attempt == 0 else '맵 만들기 실패: %s 조건을 완화해서 다시 만들어줘.' % last_error
            state = {'파라미터': params, '마지막_실패': last_error, '쓸_수_있는_타일': TILE_NAMES, '적이_공중에도_나옴': air_enemy}
            began = time.time()
            try:
                answer = ai.ask(said, state, history)
            except RuntimeError as err:
                record.update({'ai_error_%d' % attempt: str(err)})
                break
            ai_seconds = round(time.time() - began, 1)
            tries += 1
            history = history + [{'role': 'user', 'text': said}, {'role': 'ai', 'text': '%s (바꾼 값: %s)' % (
                answer['reply'], json.dumps(answer['set'], ensure_ascii=False))}]
            talks.append({'map': stem, 'attempt': attempt, 'said': said, 'reply': answer['reply'], 'set': answer['set'],
                          'make': answer['make'], 'keep': answer['keep'], 'ai_seconds': ai_seconds})
            params = {**params, **answer['set']}
            forced = None
            if params.get('cols') != COLS:    # 모든 세트를 같은 크기로: AI가 다른 길이를 골라도 64열로 맞춘다
                forced, params['cols'] = params.get('cols'), COLS
            params['section'], params['locks'] = None, []    # 새 맵 요청만 보낸다
            record.update({'ai_set_%d' % attempt: json.dumps(answer['set'], ensure_ascii=False), 'reply_%d' % attempt: answer['reply'],
                           'make_%d' % attempt: answer['make'], 'cols_forced_%d' % attempt: forced or ''})
            if not answer['make']:
                last_error = None
                record['status'] = 'AI가 make=false'
                break
            stem_, seconds, result, error = make_one((stem, request(params, seed, None)))
            record['seconds_%d' % attempt] = seconds
            if result:
                break
            last_error = error if error.startswith('조건을') else error
            record['error_%d' % attempt] = error
        record['ai_calls'] = tries
        record['status'] = 'ok' if result else record.get('status') or '실패'
        print('%s %-40s %s' % (stem, message, record['status']), flush=True)
        if result:
            write_map(out, stem, result['tiles'], saved_params(params, 'AI 챗', seed, {'message': message}))
        log.append(record)
    fields = sorted({key for one in log for key in one}, key=lambda k: (k not in ('map', 'message', 'seed', 'status', 'ai_calls'), k))
    with open(os.path.join(out, 'chat_log.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(log)
    with open(os.path.join(out, 'chat_answers.jsonl'), 'w', encoding='utf-8') as f:
        for one in talks:
            f.write(json.dumps(one, ensure_ascii=False) + '\n')
    write_log(out, [{'map': one['map'], 'group': 'AI 챗', 'seed': one['seed'],
                     'seconds': one.get('seconds_1', one.get('seconds_0', 0)), 'status': one['status'], 'app_platform_problems': ''}
                    for one in log])
    print('AI 호출 %d번' % sum(one['ai_calls'] for one in log))


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='검증용 맵 세트를 만든다 (모두 64열).')
    ap.add_argument('set', choices=['difficulty', 'baseline', 'locks', 'chat'])
    ap.add_argument('--seeds', type=int, nargs='+', default=list(range(1, 11)))
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--base', help='locks: 세트1 맵 폴더')
    ap.add_argument('--limit', type=int, help='chat: 앞의 몇 개만 (시험용)')
    args = ap.parse_args()
    {'difficulty': make_difficulty, 'baseline': make_baseline, 'locks': make_locks, 'chat': make_chat}[args.set](args)


if __name__ == '__main__':
    main()
