"""논문에 넣을 그림. 결과 폴더의 paper\\에 fig1~fig4를 PDF(벡터)와 PNG(600dpi)로, 그림 설명 초안을 captions.md로 쓴다.

보고서용 그림(charts_png.py)과 다른 점:
- 그림 안에 제목·설명 글을 넣지 않는다(논문의 그림 설명으로 간다). 패널은 (a), (b)로만 구분한다.
- 2단 논문의 전체 폭(7.0인치) 기준, 글씨 8pt. 논문에 원래 크기로 넣으면 본문 글씨와 비슷하게 보인다.
- 컬러: 값은 파랑, 허용 범위는 옅은 파랑, 목표 미달·범위 밖은 빨강. 흑백으로 인쇄돼도 구분되게 목표 미달은 빗금,
  범위 밖 값은 X 모양을 함께 쓴다. 흑백 학회지면 GRAYSCALE = True로 바꾼다.
- 마리오 에이전트 쪽 그림과 같은 양식: 맑은 고딕, 검은 테두리 막대, 옅은 점선 보조선, 오른쪽 위 한 줄 범례, 막대 위 숫자 없음.
"""
import math
import os

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

import charts_png  # noqa: F401  (Pretendard 글꼴 등록)

WIDTH = 7.0          # 2단 논문 전체 폭(인치). 1단 폭은 3.5
GRAYSCALE = False    # True면 회색만 쓴다(흑백 인쇄 학회지용)
INK = '#222222'
# 마리오 에이전트 쪽 그림(MarioAI/experiments)과 한 논문에 같이 들어가므로 같은 색·글꼴·선 양식을 쓴다
BAR, BAND, MISS = ('#5b5b5b', '#e3e3e3', '#8c8c8c') if GRAYSCALE else ('#4C72B0', '#d5e0f0', '#C44E52')
EDGE = '#000000'
GRID = '#cccccc'
FS = 8

STYLE = {
    'font.family': ['Malgun Gothic', charts_png.FONT, 'sans-serif'],
    'font.size': FS,
    'axes.titlesize': FS,
    'axes.labelsize': FS,
    'xtick.labelsize': FS - 0.5,
    'ytick.labelsize': FS - 0.5,
    'legend.fontsize': FS - 0.5,
    'text.color': INK,
    'axes.labelcolor': INK,
    'axes.edgecolor': INK,
    'axes.linewidth': 0.6,
    'xtick.color': INK,
    'ytick.color': INK,
    'xtick.major.width': 0.6,
    'ytick.major.width': 0.6,
    'xtick.major.size': 2.5,
    'ytick.major.size': 0,
    'xtick.direction': 'out',
    'axes.grid': False,
    'axes.titlelocation': 'left',
    'axes.titleweight': 'bold',
    'axes.titlepad': 4,
    'hatch.linewidth': 0.6,
    'hatch.color': EDGE,
    'pdf.fonttype': 42,      # 글꼴을 PDF에 넣어 편집기에서 글자가 깨지지 않게
    'svg.fonttype': 'none',
    'figure.facecolor': 'white',
    'savefig.facecolor': 'white',
}


def plain(ax, left=True, grid_axis=None):
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_visible(left)
    if grid_axis:
        ax.grid(axis=grid_axis, color=GRID, linestyle=(0, (3, 3)), linewidth=0.5)
        ax.set_axisbelow(True)


def legend_spot(fig, axes):
    """범례 자리: 그림 오른쪽 위, 패널 글자 (a)(b)와 같은 줄."""
    return (max(ax.get_position().x1 for ax in axes), max(ax.get_position().y1 for ax in axes) + 0.04 / fig.get_figheight())


def target_legend(fig, axes, missed):
    """오른쪽 위 한 줄 범례: 목표선과(있으면) 목표 미달 막대."""
    items = [Line2D([], [], color=INK, linestyle=(0, (3, 2)), linewidth=0.7, label='목표')]
    if missed:
        items.append(Patch(facecolor=MISS, edgecolor=EDGE, linewidth=0.6, hatch='////', label='목표 미달'))
    fig.legend(handles=items, loc='lower right', bbox_to_anchor=legend_spot(fig, axes),
               ncol=len(items), frameon=False, handlelength=1.6, columnspacing=1.4, borderaxespad=0.2)


def panel(ax, letter):
    ax.set_title('(%s)' % letter, loc='left', x=-0.02, fontweight='bold')


def save(fig, folder, name):
    paths = []
    for ext, extra in (('pdf', {}), ('png', {'dpi': 600})):
        path = os.path.join(folder, '%s.%s' % (name, ext))
        fig.savefig(path, bbox_inches='tight', pad_inches=0.03, **extra)
        paths.append(path)
    plt.close(fig)
    return paths


def rate_bars(ax, names, values, target, top, xlabel, lower_is_better=False, show_target=True):
    """가로 막대(%). 검은 테두리, 목표를 못 지킨 막대는 빨강+빗금. 막대 위 숫자는 쓰지 않는다(값은 축과 표로)."""
    ys = list(range(len(names)))[::-1]
    any_missed = False
    for yy, value in zip(ys, values):
        missed = value > target if lower_is_better else value < target
        any_missed |= missed
        ax.barh(yy, value * 100, height=0.6, zorder=2, color=MISS if missed else BAR, edgecolor=EDGE, linewidth=0.6,
                hatch='////' if missed else None)
    if show_target:
        ax.axvline(target * 100, color=INK, linestyle=(0, (3, 2)), linewidth=0.7, zorder=3)
    ax.set_yticks(ys, names)
    ax.set_ylim(-0.6, len(names) - 0.4)
    parts = 4 if float(top * 100 / 4).is_integer() else 5
    ax.set_xticks([top * 100 * ii / parts for ii in range(parts + 1)])
    ax.xaxis.set_major_formatter(lambda value, _: '%g' % value)
    ax.set_xlim(0, top * 100 * 1.02)
    ax.set_xlabel(xlabel)
    plain(ax, grid_axis='x')
    return any_missed


def nice_top(value, floor):
    value = max(value, floor)
    step = 10 ** math.floor(math.log10(value))
    for unit in (1, 2, 2.5, 5, 10):
        if value <= unit * step:
            return unit * step
    return 10 * step


def fig_rates(folder, summary, hard_target, soft_target):
    hard = [line for line in summary if line['kind'] in ('hard', 'unity')]
    soft = [line for line in summary if line['kind'] == 'soft' and line['items']]
    if not hard and not soft:
        return []
    count = max(len(hard), len(soft))
    fig, axes = plt.subplots(1, 2 if hard and soft else 1, figsize=(WIDTH, 0.2 * count + 0.75), squeeze=False,
                             gridspec_kw={'wspace': 0.75})
    axes = list(axes.flat)
    used = list(axes)
    missed = False
    letters = iter('ab')
    if hard:
        ax = axes.pop(0)
        missed = rate_bars(ax, [line['name'] for line in hard], [line['rate'] for line in hard], hard_target, 1.0,
                           '하드 제약 일치율 (%)')
        panel(ax, next(letters))
    if soft:
        ax = axes.pop(0)
        top = nice_top(max(line['rate'] for line in soft) * 1.1, soft_target * 2)
        missed |= rate_bars(ax, [line['name'] for line in soft], [line['rate'] for line in soft], soft_target, top,
                  '소프트 제약 위반율 (%)', lower_is_better=True)
        panel(ax, next(letters))
    target_legend(fig, used, missed)
    return save(fig, folder, 'fig1_constraint_rates')


def fig_groups(folder, by_group, hard_target, soft_target):
    lines = [line for line in by_group if line['hard_checks']]
    if len(lines) < 2:
        return []
    names = [line['group'] or '(없음)' for line in lines]
    soft_lines = [line for line in lines if line['soft_items']]
    fig, axes = plt.subplots(1, 2 if soft_lines else 1, figsize=(WIDTH, 0.2 * len(lines) + 0.75), squeeze=False,
                             gridspec_kw={'wspace': 0.75})
    axes = list(axes.flat)
    missed = rate_bars(axes[0], names, [line['hard_rate'] for line in lines], hard_target, 1.0, '하드 제약 일치율 (%)')
    panel(axes[0], 'a')
    if soft_lines:
        values = [line['soft_rate'] if line['soft_items'] else 0 for line in lines]
        top = nice_top(max(values) * 1.1, soft_target * 2)
        missed |= rate_bars(axes[1], names, values, soft_target, top, '소프트 제약 위반율 (%)', lower_is_better=True)
        panel(axes[1], 'b')
    target_legend(fig, axes, missed)
    return save(fig, folder, 'fig2_groups')


def fig_counts(folder, checks):
    names = [name for name in ('item', 'enemy', 'brick', 'gap', 'pipe', 'block') if any(one['check'] == name for one in checks)]
    if not names:
        return []
    cols = min(4, len(names))
    rows = math.ceil(len(names) / cols)
    side = (WIDTH - 0.5) / cols
    fig, axes = plt.subplots(rows, cols, figsize=(WIDTH, side * rows * 1.02), squeeze=False,
                             gridspec_kw={'wspace': 0.42, 'hspace': 0.55})
    for ax in axes.flat[len(names):]:
        ax.set_visible(False)
    for index, (ax, name) in enumerate(zip(axes.flat, names)):
        found = [one for one in checks if one['check'] == name]
        pairs = {}
        for one in found:
            key = (int(one['setting']), int(one['measured']))
            pairs[key] = pairs.get(key, 0) + 1
        top = max(4, 4 * math.ceil(max(max(key) for key in pairs) * 1.1 / 4))
        ax.plot([0, top], [0, top], color=INK, linestyle=(0, (3, 2)), linewidth=0.6, zorder=1)
        good = [key for key in pairs if key[0] == key[1]]
        bad = [key for key in pairs if key[0] != key[1]]
        ax.scatter([key[0] for key in good], [key[1] for key in good], s=18, facecolor=BAR, edgecolor=EDGE, linewidth=0.6,
                   zorder=3)
        if bad:
            ax.scatter([key[0] for key in bad], [key[1] for key in bad], s=22, marker='x', color=MISS, linewidth=1, zorder=4)
        ax.set_xlim(-top * 0.06, top * 1.06)
        ax.set_ylim(-top * 0.06, top * 1.06)
        ticks = [top * ii / 4 for ii in range(5)]
        ax.set_xticks(ticks, ['%g' % tick for tick in ticks])
        ax.set_yticks(ticks, ['%g' % tick for tick in ticks])
        ax.tick_params(axis='y', length=2.5)
        ax.set_aspect('equal')
        plain(ax, grid_axis='both')
        ax.set_title('(%s) %s' % ('abcdef'[index], found[0]['name']), x=0, fontweight='normal')
        ax.set_xlabel('설정값')
        if index % cols == 0:
            ax.set_ylabel('측정값')
    return save(fig, folder, 'fig3_counts')


def fig_spread(folder, spread):
    groups = [group for group, data in spread.items() if data['sizes'] or data['gaps']]
    if not groups:
        return []
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 0.24 * len(groups) + 0.95), gridspec_kw={'wspace': 0.6})
    any_out = False
    for ax, (key, range_key, label), letter in zip(axes, (('sizes', 'size_range', '발판 길이 (칸)'),
                                                          ('gaps', 'gap_range', '발판 사이 간격 (칸)')), 'ab'):
        top = max([max(spread[group][key], default=0) for group in groups] + [8]) + 1
        most = max([max(spread[group][key].values(), default=1) for group in groups])
        for ii, group in enumerate(groups):
            yy = len(groups) - 1 - ii
            low, high = spread[group][range_key]
            if low or high:
                start, end = (low or 1) - 0.5, (high if high else top + 0.5) + 0.5
                ax.add_patch(Rectangle((start, yy - 0.34), end - start, 0.68, facecolor=BAND, edgecolor='none', zorder=1))
            inside = [(value, count) for value, count in spread[group][key].items()
                      if not ((low and value < low) or (high and value > high))]
            outside = [(value, count) for value, count in spread[group][key].items() if (value, count) not in inside]
            any_out |= bool(outside)
            ax.scatter([value for value, _ in inside], [yy] * len(inside), s=[6 + 38 * count / most for _, count in inside],
                       color=BAR, edgecolor=EDGE, linewidth=0.5, zorder=3)
            if outside:
                ax.scatter([value for value, _ in outside], [yy] * len(outside), s=26, marker='x', color=MISS, linewidth=1,
                           zorder=4)
        ax.set_yticks(range(len(groups))[::-1], [group or '(없음)' for group in groups])
        ax.set_xticks(range(0, top + 1, 2 if top <= 16 else 4))
        ax.set_xlim(0, top + 1)
        ax.set_ylim(-0.6, len(groups) - 0.4)
        ax.set_xlabel(label)
        plain(ax, grid_axis='x')
        panel(ax, letter)
    items = [Patch(facecolor=BAND, edgecolor='none', label='설정한 허용 범위'),
             Line2D([], [], marker='o', linestyle='', markersize=4, markerfacecolor=BAR, markeredgecolor=EDGE, markeredgewidth=0.5,
                    label='범위 안 (크기: 빈도)')]
    if any_out:
        items.append(Line2D([], [], marker='x', linestyle='', markersize=4.5, color=MISS, markeredgewidth=1, label='범위 밖'))
    fig.legend(handles=items, loc='lower right', bbox_to_anchor=legend_spot(fig, axes), ncol=len(items), frameon=False,
               handlelength=1.2, columnspacing=1.6)
    return save(fig, folder, 'fig4_platform_spread')


def captions(folder, total, summary, by_group, hard_target, soft_target, made):
    """그림 설명 초안. 숫자는 이번 결과에서 채운다."""
    def pct(value):
        return '%.1f%%' % (value * 100) if value != '' else '-'
    lines = ['# 그림 설명 초안', '', '숫자는 이 실행의 결과에서 자동으로 채웠습니다. 논문 문체에 맞게 다듬어 쓰세요.', '']
    if 'fig1_constraint_rates' in made:
        text = ('**그림 1.** 생성 맵 %d장의 제약 검증 결과. (a) 하드 제약 항목별 일치율(설정값과 맵에서 다시 센 값이 같은 맵의 비율, 목표 %g%%), '
                '(b) 소프트 제약 항목별 위반율(설정 범위를 벗어난 발판·간격의 비율, 목표 %g%% 이하). 점선은 목표, 빗금 막대는 목표 미달. '
                '전체 하드 일치율 %s(%d/%d), 소프트 위반율 %s(%d/%d).'
                % (total['maps'], hard_target * 100, soft_target * 100, pct(total['hard_rate']), total['hard_passed'],
                   total['hard_checks'], pct(total['soft_rate']), total['soft_violations'], total['soft_items']))
        lines += [text, '']
    if 'fig2_groups' in made:
        worst = max(by_group, key=lambda line: line['soft_rate'] if line['soft_items'] else -1)
        lines += ['**그림 2.** 묶음(난이도 단계)별 (a) 하드 제약 일치율과 (b) 소프트 제약 위반율. 묶음마다 맵 %d장. '
                  '소프트 위반율이 가장 높은 묶음은 "%s"(%s).' % (by_group[0]['maps'], worst['group'], pct(worst['soft_rate'])), '']
    if 'fig3_counts' in made:
        lines += ['**그림 3.** 타일 개수의 설정값(가로)과 생성된 맵에서 센 값(세로). 점선(y = x) 위의 점은 일치, X는 불일치. '
                  '설정이 "자동"인 맵은 제외.', '']
    if 'fig4_platform_spread' in made:
        lines += ['**그림 4.** 묶음별 (a) 공중 발판 길이와 (b) 이웃한 공중 발판 사이 간격의 분포. 회색 띠는 설정한 허용 범위, '
                  '점의 크기는 빈도, X는 범위를 벗어난 값. 간격은 양쪽이 모두 공중 발판인 경우만 셈.', '']
    with open(os.path.join(folder, 'captions.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))


def make_all(out_path, summary, checks, by_group, spread, hard_target, soft_target, total):
    folder = os.path.join(out_path, 'paper')
    os.makedirs(folder, exist_ok=True)
    made = []
    with plt.rc_context(STYLE):
        for name, maker in (('fig1_constraint_rates', lambda: fig_rates(folder, summary, hard_target, soft_target)),
                            ('fig2_groups', lambda: fig_groups(folder, by_group, hard_target, soft_target)),
                            ('fig3_counts', lambda: fig_counts(folder, checks)),
                            ('fig4_platform_spread', lambda: fig_spread(folder, spread))):
            if maker():
                made.append(name)
    captions(folder, total, summary, by_group, hard_target, soft_target, made)
    return folder
