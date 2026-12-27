"""소프트 제약 개선 전후 비교. 2026-12-27에 바꾼 탐색 방식(발판 조건이 있으면 usc 먼저)의 결과를 개선 전과 나란히 그린다.

이 폴더에서 두 단계로 실행한다.
    ..\\..\\ai_sturgeon\\.venv\\Scripts\\python before_after.py chat <세트2 맵 폴더>      # 저장된 설정으로 AI 챗 세트를 다시 만든다 (API를 부르지 않음)
    ..\\sturgeon_검사기\\.venv\\Scripts\\python before_after.py plot before_after.json   # 전후 표와 그림

before_after.json: [{"set": 이름, "before": <개선 전 check_maps 결과 폴더>, "after": <개선 후>, "by_level": true/없음}, ...]
"""
import csv
import glob
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'sturgeon_검사기'))


def make_chat(source):
    import make_sets as ms
    out = ms.new_set_folder('세트2_AI챗_설정재사용')
    jobs, info = [], {}
    for path in sorted(glob.glob(os.path.join(source, '*.params.json'))):
        with open(path, encoding='utf-8') as f:
            params = json.load(f)
        stem = os.path.basename(path)[:-len('.params.json')]
        jobs.append((stem, ms.request(params, params['seed'], None)))
        info[stem] = params
    log = []
    for stem, seconds, result, error in ms.run_jobs(ms.make_one, jobs, 2):
        log.append({'map': stem, 'group': 'AI 챗', 'seed': info[stem]['seed'], 'seconds': seconds, 'status': 'ok' if result else '실패: ' + error,
                    'app_platform_problems': ' '.join(map(str, result['platformProblems'])) if result else ''})
        if result:
            ms.write_map(out, stem, result['tiles'], info[stem])
    ms.write_log(out, log)


def read_total(folder):
    with open(os.path.join(HERE, folder, 'total.json'), encoding='utf-8') as f:
        total = json.load(f)
    return total['soft_violations'], total['soft_items']


def plot(config):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    import charts_paper as cp
    import runs
    from check_maps import SOFT_TARGET
    target = SOFT_TARGET * 100
    with open(config, encoding='utf-8') as f:
        sets = json.load(f)
    out = runs.new_folder(os.path.join(HERE, 'results'), '개선전후')
    os.makedirs(os.path.join(out, 'paper'))
    shutil.copy(config, out)

    by_set, by_level = [], []    # (이름, (개선 전 위반, 전체), (개선 후 위반, 전체))
    for one in sets:
        by_set.append((one['set'], read_total(one['before']), read_total(one['after'])))
        if one.get('by_level'):
            groups = []
            for key in ('before', 'after'):
                with open(os.path.join(HERE, one[key], 'groups.csv'), encoding='utf-8-sig', newline='') as f:
                    groups.append({row['group']: (int(row['soft_violations']), int(row['soft_items'])) for row in csv.DictReader(f)})
            by_level += [(name, groups[0][name], groups[1][name]) for name in groups[0]]

    with open(os.path.join(out, 'before_after.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['구분', '항목', '개선 전 위반', '개선 전 전체', '개선 전 위반율', '개선 후 위반', '개선 후 전체', '개선 후 위반율'])
        for kind, rows in (('세트', by_set), ('난이도 단계', by_level)):
            for name, (bad0, all0), (bad1, all1) in rows:
                writer.writerow([kind, name, bad0, all0, round(bad0 / all0, 4), bad1, all1, round(bad1 / all1, 4)])

    plt.rcParams.update(cp.STYLE)
    rows_max = max(len(by_set), len(by_level))
    fig, axes = plt.subplots(1, 2, figsize=(cp.WIDTH, 0.33 * rows_max + 0.8), gridspec_kw={'wspace': 0.42})
    top = cp.nice_top(max(before[0] / before[1] for _, before, _ in by_set + by_level) * 1.1, 0.1) * 100
    top = min(top, 70)
    for ax, rows, letter in zip(axes, (by_set, by_level), 'ab'):
        ys = list(range(len(rows)))[::-1]
        for yy, (_, before, after) in zip(ys, rows):
            for (bad, count), offset, is_after in ((before, 0.19, False), (after, -0.19, True)):
                rate = bad / count * 100
                # 개선 전은 기존 그림의 "목표 미달"과 같은 빨강 빗금, 개선 후는 파랑
                ax.barh(yy + offset, rate, height=0.34, zorder=2, color=cp.BAR if is_after else cp.MISS, edgecolor=cp.EDGE, linewidth=0.6,
                        hatch=None if is_after else '////')
                ax.text(rate + 1.2, yy + offset, '%s%%' % (('%.1f' % rate) if bad else '0'),
                        va='center', fontsize=cp.FS - 1, zorder=4,
                        bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': 0.6})    # 0%는 막대가 안 보이므로 값을 적는다
        ax.axvline(target, color=cp.INK, linestyle=(0, (3, 2)), linewidth=0.7, zorder=3)
        ax.set_yticks(ys, [name for name, _, _ in rows])
        ax.set_ylim(-0.55, len(rows) - 0.45)
        ax.set_xlim(0, top)
        ax.set_xticks(range(0, int(top) + 1, 10))
        ax.set_xlabel('소프트 제약 위반율 (%)')
        cp.plain(ax, grid_axis='x')
        cp.panel(ax, letter)
    items = [Patch(facecolor=cp.MISS, edgecolor=cp.EDGE, linewidth=0.6, hatch='////', label='개선 전'),
             Patch(facecolor=cp.BAR, edgecolor=cp.EDGE, linewidth=0.6, label='개선 후'),
             Line2D([], [], color=cp.INK, linestyle=(0, (3, 2)), linewidth=0.7, label='목표 (%g%% 이하)' % target)]
    x1, y1 = cp.legend_spot(fig, axes)
    fig.legend(handles=items, loc='lower right', bbox_to_anchor=(x1, y1 + 0.13 / fig.get_figheight()), ncol=3, frameon=False, handlelength=1.6,
               columnspacing=1.4, borderaxespad=0.2)
    paths = cp.save(fig, os.path.join(out, 'paper'), 'fig_soft_before_after')
    with open(os.path.join(out, 'paper', 'captions.md'), 'w', encoding='utf-8') as f:
        f.write('생성 엔진 개선 전후의 소프트 제약 위반율. (a) 세트별, (b) 난이도 세트의 단계별. 점선은 목표(%g%% 이하)임. '
                'AI 챗 세트의 개선 후 값은 개선 전과 같은 설정값으로 맵을 다시 만들어 측정함.\n' % target)
    print(open(os.path.join(out, 'before_after.csv'), encoding='utf-8-sig').read())
    print('\n'.join(paths))


AGENTS = [('robinBaumgarten', 'Robin (A*)'), ('trondEllingsen', 'Trond'), ('andySloane', 'Andy'), ('michal', 'Michal')]


def plot_dynamic(config):
    """Mario AI 에이전트별 성공률을 엔진 버전끼리 비교한다. config: {"versions": [이름...], "sets": [{"set": 이름, "dynamic": [결과 폴더...]}]}"""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    import charts_paper as cp
    import runs
    with open(config, encoding='utf-8') as f:
        data = json.load(f)
    out = runs.new_folder(os.path.join(HERE, 'results'), '개선전후_MarioAI')
    os.makedirs(os.path.join(out, 'paper'))
    shutil.copy(config, out)
    versions, table = data['versions'], []
    for one in data['sets']:
        for version, folder in zip(versions, one['dynamic']):
            with open(os.path.join(HERE, folder, 'results_detail.csv'), encoding='utf-8-sig', newline='') as f:
                plays = list(csv.DictReader(f))
            for agent, label in [*AGENTS, ('', '전체')]:
                mine = [row for row in plays if not agent or row['에이전트ID'] == agent]
                wins = sum(row['성공여부'] == 'true' for row in mine)
                table.append({'세트': one['set'], '버전': version, '에이전트': label, '성공': wins, '판': len(mine), '성공률': round(wins / len(mine), 4),
                              '평균 클리어율': round(sum(float(row['완료율']) for row in mine) / len(mine), 4)})
    with open(os.path.join(out, 'dynamic_before_after.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)

    plt.rcParams.update(cp.STYLE)
    looks = [(cp.MISS, '////'), ('#d5e0f0', None), (cp.BAR, None)][-len(versions):]
    fig, axes = plt.subplots(1, len(data['sets']), figsize=(cp.WIDTH, 2.2), sharey=True, gridspec_kw={'wspace': 0.12})
    width = 0.84 / len(versions)
    for ax, one, letter in zip(axes, data['sets'], 'abc'):
        for index, (version, (color, hatch)) in enumerate(zip(versions, looks)):
            for xx, (_, label) in enumerate(AGENTS):
                row = next(row for row in table if (row['세트'], row['버전'], row['에이전트']) == (one['set'], version, label))
                at = xx - 0.42 + width * (index + 0.5)
                ax.bar(at, row['성공률'] * 100, width=width, color=color, edgecolor=cp.EDGE, linewidth=0.6, hatch=hatch, zorder=2)
                ax.text(at, row['성공률'] * 100 + 2, '%.0f' % (row['성공률'] * 100), ha='center', va='bottom', fontsize=cp.FS - 2.5, zorder=4)
        ax.set_xticks(range(len(AGENTS)), [label.replace(' ', '\n') for _, label in AGENTS])
        ax.set_xlabel(one['set'])
        ax.set_ylim(0, 112)
        ax.set_yticks(range(0, 101, 20))
        cp.plain(ax, grid_axis='y')
        cp.panel(ax, letter)
    axes[0].set_ylabel('성공률 (%)')
    fig.subplots_adjust(top=0.80)
    fig.legend(handles=[Patch(facecolor=color, edgecolor=cp.EDGE, linewidth=0.6, hatch=hatch, label=version) for version, (color, hatch) in zip(versions, looks)],
               loc='upper center', bbox_to_anchor=(0.5, 1.0), ncol=len(versions), frameon=False, handlelength=1.6, columnspacing=1.4, borderaxespad=0.2)
    paths = cp.save(fig, os.path.join(out, 'paper'), 'fig_dynamic_before_after')
    print(open(os.path.join(out, 'dynamic_before_after.csv'), encoding='utf-8-sig').read())
    print('\n'.join(paths))


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    {'chat': make_chat, 'plot': plot, 'dynamic': plot_dynamic}[sys.argv[1]](sys.argv[2])
