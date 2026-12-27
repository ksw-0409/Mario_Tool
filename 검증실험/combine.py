"""세트별 정적 결과(하드 일치율, 소프트 위반율)와 동적 결과(성공률, 클리어율, 클리어 시간)를 한 표로 묶고 논문 양식 그림을 그린다.

matplotlib가 있는 정적 검사기의 .venv로 이 폴더에서 실행한다.
    ..\\sturgeon_검사기\\.venv\\Scripts\\python combine.py sets.json

sets.json: [{"set": "세트1 난이도", "static": "<check_maps 결과 폴더>", "dynamic": "<ExperimentRunner 결과 폴더>",
             "maps": "<맵 폴더>", "lock_check": "<lock_check.csv, 세트4만>"}, ...]
static 또는 dynamic이 없으면 그 칸은 비운다. 결과는 results\\<시각>\\에 새로 쓴다(덮어쓰지 않음).
"""
import csv
import json
import os
import shutil
import statistics
import sys
from collections import OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKER = os.path.join(os.path.dirname(HERE), 'sturgeon_검사기')
sys.path.insert(0, CHECKER)

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

import charts_paper as cp  # noqa: E402  정적 검사기·마리오 쪽 그림과 같은 양식
import runs  # noqa: E402
from check_maps import SOFT_TARGET  # noqa: E402

AGENTS = OrderedDict([('robinBaumgarten', 'Robin (A*)'), ('trondEllingsen', 'Trond'), ('andySloane', 'Andy'), ('michal', 'Michal')])
# 에이전트 색: 같은 파랑 계열을 진하기로 나누고 빗금을 더해 흑백에서도 구분한다
AGENT_STYLE = {'robinBaumgarten': ('#4C72B0', None), 'trondEllingsen': ('#8fa9d3', '////'),
               'andySloane': ('#d5e0f0', '....'), 'michal': ('#ffffff', 'xxxx')}
AGENT_MARK = {'robinBaumgarten': 'o', 'trondEllingsen': 's', 'andySloane': '^', 'michal': 'D'}


def read_csv(path, encoding='utf-8-sig'):
    with open(path, encoding=encoding, newline='') as f:
        return list(csv.DictReader(f))


def static_numbers(folder):
    with open(os.path.join(folder, 'total.json'), encoding='utf-8') as f:
        total = json.load(f)
    return {'maps_static': total['maps'], 'hard_passed': total['hard_passed'], 'hard_checks': total['hard_checks'],
            'hard_rate': total['hard_rate'], 'soft_violations': total['soft_violations'], 'soft_items': total['soft_items'],
            'soft_rate': total['soft_rate'] if total['soft_items'] else None}


def dynamic_rows(folder):
    return read_csv(os.path.join(folder, 'results_detail.csv'), 'utf-8')


def dynamic_numbers(rows):
    if not rows:
        return {}
    wins = [row for row in rows if row['성공여부'] == 'true']
    times = [float(row['클리어시간(초)']) for row in wins if row['클리어시간(초)']]
    return {'plays': len(rows), 'wins': len(wins), 'success_rate': len(wins) / len(rows),
            'completion': statistics.mean(float(row['완료율']) for row in rows),
            'clear_time': statistics.mean(times) if times else None}


def pct(value, digits=1):
    return '-' if value is None else '%.*f%%' % (digits, value * 100)


def num(value, digits=1):
    return '-' if value is None else '%.*f' % (digits, value)


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    with open(sys.argv[1], encoding='utf-8') as f:
        sets = json.load(f)
    SHORT.update({one['set']: one['short'] for one in sets if one.get('short')})
    out = runs.new_folder(os.path.join(HERE, 'results'))
    os.makedirs(os.path.join(out, 'paper'))
    shutil.copy(sys.argv[1], os.path.join(out, 'sets.json'))

    table, by_agent, by_level = [], [], []
    detail = {}
    for one in sets:
        row = {'set': one['set']}
        if one.get('static'):
            row.update(static_numbers(one['static']))
        rows = dynamic_rows(one['dynamic']) if one.get('dynamic') else []
        detail[one['set']] = rows
        row.update(dynamic_numbers(rows))
        if one.get('lock_check'):
            locks = read_csv(one['lock_check'])
            ok = [line for line in locks if line['status'] == 'ok']
            row['lock_kept'] = sum(int(line['locked_kept']) for line in ok)
            row['lock_cells'] = sum(int(line['locked_cells']) for line in ok)
            row['lock_kept_rate'] = row['lock_kept'] / max(1, row['lock_cells'])
        if one.get('maps'):
            log = read_csv(os.path.join(one['maps'], 'make_log.csv'))
            row['made'] = sum(line['status'] == 'ok' for line in log)
            row['requested'] = len(log)
        table.append(row)
        for agent in AGENTS:
            numbers = dynamic_numbers([line for line in rows if line['에이전트ID'] == agent])
            if numbers:
                by_agent.append({'set': one['set'], 'agent': agent, **numbers})
        if one.get('by_level'):
            groups = {line['group']: line for line in read_csv(os.path.join(one['static'], 'groups.csv'))}
            for tier, label in one['by_level'].items():
                group = groups.get(label, {})
                base = {'set': one['set'], 'level': tier, 'label': label,
                        'hard_rate': float(group['hard_rate']) if group else None,
                        'soft_rate': float(group['soft_rate']) if group and int(group['soft_items']) else None,
                        'mean_item': group.get('mean_item'), 'mean_enemy': group.get('mean_enemy'), 'mean_gap': group.get('mean_gap'),
                        'mean_fall_zone_ratio': group.get('mean_fall_zone_ratio')}
                tier_rows = [line for line in rows if line['난이도'] == tier]
                by_level.append({**base, 'agent': '전체', **dynamic_numbers(tier_rows)})
                for agent in AGENTS:
                    by_level.append({**base, 'agent': agent, **dynamic_numbers([line for line in tier_rows if line['에이전트ID'] == agent])})

    write_tables(out, table, by_agent, by_level)
    figs = []
    plt.rcParams.update(cp.STYLE)
    figs += fig_static(out, table)
    figs += fig_dynamic(out, [one['set'] for one in sets if detail[one['set']]], by_agent)
    if by_level:
        figs += fig_levels(out, by_level)
    with open(os.path.join(out, 'run.json'), 'w', encoding='utf-8') as f:
        json.dump({'sets': sets, 'figures': [os.path.relpath(path, out) for path in figs]}, f, ensure_ascii=False, indent=1)
    print(open(os.path.join(out, 'summary.md'), encoding='utf-8').read())
    print('결과: ' + out)


def write_tables(out, table, by_agent, by_level):
    fields = ['set', 'requested', 'made', 'maps_static', 'hard_passed', 'hard_checks', 'hard_rate', 'soft_violations', 'soft_items',
              'soft_rate', 'plays', 'wins', 'success_rate', 'completion', 'clear_time', 'lock_kept', 'lock_cells', 'lock_kept_rate']
    for name, rows, keys in (('summary.csv', table, fields),
                             ('by_agent.csv', by_agent, ['set', 'agent', 'plays', 'wins', 'success_rate', 'completion', 'clear_time']),
                             ('by_level.csv', by_level, ['set', 'level', 'label', 'agent', 'hard_rate', 'soft_rate', 'mean_item', 'mean_enemy',
                                                         'mean_gap', 'mean_fall_zone_ratio', 'plays', 'wins', 'success_rate', 'completion',
                                                         'clear_time'])):
        if not rows:
            continue
        with open(os.path.join(out, name), 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=keys, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(rows)
    lines = ['## 세트별 정적·동적 결과', '',
             '| 세트 | 생성 성공 | 하드 제약 일치율 | 소프트 제약 위반율 | 성공률 | 클리어율(완료율) | 평균 클리어 시간(초) | 잠근 칸 유지 |',
             '|---|---|---|---|---|---|---|---|']
    for row in table:
        lines.append('| %s | %s | %s | %s | %s | %s | %s | %s |' % (
            row['set'], '%d/%d' % (row['made'], row['requested']) if 'made' in row else '-',
            '%s (%d/%d)' % (pct(row['hard_rate']), row['hard_passed'], row['hard_checks']) if 'hard_rate' in row else '-',
            '%s (%d/%d)' % (pct(row.get('soft_rate')), row['soft_violations'], row['soft_items']) if row.get('soft_items') else '-',
            '%s (%d/%d)' % (pct(row['success_rate']), row['wins'], row['plays']) if 'plays' in row else '-',
            pct(row.get('completion')), num(row.get('clear_time')),
            '%s (%d/%d)' % (pct(row['lock_kept_rate']), row['lock_kept'], row['lock_cells']) if 'lock_cells' in row else '-'))
    lines += ['', '## 에이전트별 동적 결과 (성공률 / 클리어율 / 평균 클리어 시간)', '',
              '| 세트 | ' + ' | '.join(AGENTS.values()) + ' |', '|---|' + '---|' * len(AGENTS)]
    for name in OrderedDict.fromkeys(row['set'] for row in by_agent):
        cells = []
        for agent in AGENTS:
            found = [row for row in by_agent if row['set'] == name and row['agent'] == agent]
            cells.append('%s / %s / %s초' % (pct(found[0]['success_rate']), pct(found[0]['completion']), num(found[0]['clear_time']))
                         if found else '-')
        lines.append('| %s | %s |' % (name, ' | '.join(cells)))
    if by_level:
        lines += ['', '## 난이도 단계별 (세트1)', '',
                  '| 단계 | 하드 일치율 | 소프트 위반율 | 평균 적 | 평균 구멍 칸 | 성공률(전체) | ' + ' | '.join(AGENTS.values()) + ' | 클리어율(전체) |',
                  '|---|---|---|---|---|---|' + '---|' * len(AGENTS) + '---|']
        for level in OrderedDict.fromkeys(row['level'] for row in by_level):
            rows = {row['agent']: row for row in by_level if row['level'] == level}
            whole = rows['전체']
            lines.append('| %s | %s | %s | %s | %s | %s | %s | %s |' % (
                whole['label'], pct(whole['hard_rate']), pct(whole['soft_rate']), whole['mean_enemy'], whole['mean_gap'],
                pct(whole.get('success_rate')), ' | '.join(pct(rows[agent].get('success_rate')) for agent in AGENTS),
                pct(whole.get('completion'))))
    with open(os.path.join(out, 'summary.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


SHORT = {}    # 세트 이름 -> 그림 가로축에 쓸 짧은 이름 (sets.json의 short)


def short(name):
    return SHORT.get(name) or name.replace(' ', '\n', 1)


def fig_static(out, table):
    rows = [row for row in table if 'hard_rate' in row]
    if not rows:
        return []
    fig, axes = plt.subplots(1, 2, figsize=(cp.WIDTH, 0.24 * len(rows) + 0.8), gridspec_kw={'wspace': 0.9})
    names = [row['set'] for row in rows]
    missed = cp.rate_bars(axes[0], names, [row['hard_rate'] for row in rows], 1.0, 1.0, '하드 제약 일치율 (%)')
    cp.panel(axes[0], 'a')
    soft = [row.get('soft_rate') or 0 for row in rows]
    top = cp.nice_top(max(soft) * 1.1, 0.1)
    missed |= cp.rate_bars(axes[1], names, soft, SOFT_TARGET, top, '소프트 제약 위반율 (%)', lower_is_better=True)
    for yy, row in zip(list(range(len(rows)))[::-1], rows):
        if row.get('soft_rate') is None:
            axes[1].text(SOFT_TARGET * 100 + top * 100 * 0.03, yy, '검사 없음 (설정값 없음)', va='center', fontsize=cp.FS - 1)
    cp.panel(axes[1], 'b')
    cp.target_legend(fig, axes, missed)
    return cp.save(fig, os.path.join(out, 'paper'), 'fig1_static_by_set')


def agent_legend(fig, axes, marker=False):
    if marker:
        items = [Line2D([], [], color=cp.INK, marker=AGENT_MARK[agent], markersize=3.5, linewidth=0.8, markerfacecolor=AGENT_STYLE[agent][0],
                        markeredgecolor=cp.EDGE, label=label) for agent, label in AGENTS.items()]
    else:
        items = [Patch(facecolor=AGENT_STYLE[agent][0], edgecolor=cp.EDGE, linewidth=0.6, hatch=AGENT_STYLE[agent][1], label=label)
                 for agent, label in AGENTS.items()]
    fig.subplots_adjust(top=0.80)
    fig.legend(handles=items, loc='upper center', bbox_to_anchor=(0.5, 1.0), ncol=len(items), frameon=False,
               handlelength=1.6, columnspacing=1.2, borderaxespad=0.2)


def fig_dynamic(out, names, by_agent):
    if not names:
        return []
    metrics = [('success_rate', '성공률 (%)', 100), ('completion', '클리어율 (%)', 100), ('clear_time', '평균 클리어 시간 (초)', 1)]
    fig, axes = plt.subplots(1, 3, figsize=(cp.WIDTH, 2.1), gridspec_kw={'wspace': 0.35})
    width = 0.8 / len(AGENTS)
    for ax, (key, label, scale), letter in zip(axes, metrics, 'abc'):
        for index, agent in enumerate(AGENTS):
            xs, ys = [], []
            for xx, name in enumerate(names):
                found = [row for row in by_agent if row['set'] == name and row['agent'] == agent]
                if found and found[0].get(key) is not None:
                    xs.append(xx - 0.4 + width * (index + 0.5))
                    ys.append(found[0][key] * scale)
            color, hatch = AGENT_STYLE[agent]
            ax.bar(xs, ys, width=width, color=color, edgecolor=cp.EDGE, linewidth=0.6, hatch=hatch, zorder=2)
        ax.set_xticks(range(len(names)), [short(name) for name in names])
        ax.set_ylabel(label)
        if scale == 100:
            ax.set_ylim(0, 100)
        cp.plain(ax, grid_axis='y')
        cp.panel(ax, letter)
    agent_legend(fig, axes)
    return cp.save(fig, os.path.join(out, 'paper'), 'fig2_dynamic_by_set')


def fig_levels(out, by_level):
    levels = list(OrderedDict.fromkeys(row['level'] for row in by_level))
    labels = [row['label'].split(' ')[0] for row in by_level if row['agent'] == '전체']
    fig, axes = plt.subplots(1, 3, figsize=(cp.WIDTH, 2.0), gridspec_kw={'wspace': 0.35})
    metrics = [('success_rate', '성공률 (%)', 100), ('completion', '클리어율 (%)', 100)]
    for ax, (key, label, scale), letter in zip(axes, metrics, 'ab'):
        for agent in AGENTS:
            ys = [next(row for row in by_level if row['level'] == level and row['agent'] == agent).get(key) for level in levels]
            ax.plot(range(len(levels)), [None if y is None else y * scale for y in ys], color=cp.INK, linewidth=0.8,
                    marker=AGENT_MARK[agent], markersize=3.5, markerfacecolor=AGENT_STYLE[agent][0], markeredgecolor=cp.EDGE,
                    markeredgewidth=0.6, zorder=3)
        ax.set_xticks(range(len(levels)), labels)
        ax.set_xlabel('난이도 단계')
        ax.set_ylabel(label)
        ax.set_ylim(0, 102)
        cp.plain(ax, grid_axis='y')
        cp.panel(ax, letter)
    # (c) 단계별 정적 수치: 평균 적 수와 구멍 칸 수(설정값이 그대로 지켜졌는지는 하드 일치율로 확인)
    ax = axes[2]
    whole = [next(row for row in by_level if row['level'] == level and row['agent'] == '전체') for level in levels]
    xs = range(len(levels))
    ax.bar([x - 0.2 for x in xs], [float(row['mean_enemy']) for row in whole], width=0.4, color=cp.BAR, edgecolor=cp.EDGE, linewidth=0.6,
           zorder=2, label='적 수')
    ax.bar([x + 0.2 for x in xs], [float(row['mean_gap']) for row in whole], width=0.4, color='#d5e0f0', edgecolor=cp.EDGE, linewidth=0.6,
           hatch='////', zorder=2, label='구멍 칸 수')
    ax.set_xticks(list(xs), labels)
    ax.set_xlabel('난이도 단계')
    ax.set_ylabel('맵당 평균 개수')
    ax.set_ylim(0, 28)
    ax.legend(frameon=False, loc='upper left', ncol=2, handlelength=1.2, columnspacing=0.8)
    cp.plain(ax, grid_axis='y')
    cp.panel(ax, 'c')
    agent_legend(fig, axes[:2], marker=True)
    return cp.save(fig, os.path.join(out, 'paper'), 'fig3_difficulty_levels')


if __name__ == '__main__':
    main()
