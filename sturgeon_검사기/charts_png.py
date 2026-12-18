"""검사 결과 그래프를 matplotlib로 그려 PNG로 저장한다. charts.make_all이 부른다.

matplotlib가 없으면 charts.py가 대신 SVG를 쓴다. 설치: .venv\\Scripts\\python -m pip install -r requirements.txt

- 글꼴: Pretendard(설치돼 있으면), 없으면 맑은 고딕. 보고서에 넣어도 읽히게 글씨를 크게(본문 13pt, 제목 17pt) 쓴다.
- 색은 뜻이 있을 때만 쓴다. 목표 달성은 초록, 목표 미달·범위 밖은 빨강(항상 '미달' 같은 글자와 함께),
  설정과 비교만 하는 점은 파랑, 허용 범위 띠는 옅은 파랑, 목표선은 회색 점선. 숫자와 이름은 늘 검은 글자로 쓴다.
"""
import glob
import math
import os

import matplotlib

matplotlib.use('Agg')    # 창 없이 파일로만 그린다
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Patch  # noqa: E402

DPI = 200
TEXT = '#191919'
TEXT_2 = '#5f5f5f'
GRID = '#e8e8e8'
TRACK = '#f1f1f1'        # 100%까지의 빈 막대 자리
SERIES = '#257de0'       # 파랑: 설정과 비교하는 값
BAND = '#cce3fd'         # 허용 범위 띠 (파랑의 옅은 단계)
GOOD = '#0aac23'         # 목표 달성
CRITICAL = '#dc3c3d'     # 목표 미달, 범위 밖

SIZE = 13            # 본문 글씨
SMALL = 11.5         # 눈금, 주석
TITLE = 17
PANEL = 14.5


def use_font():
    """Pretendard를 찾아 등록한다(matplotlib 글꼴 목록에 늦게 깔린 글꼴은 안 보일 수 있어 파일로 직접 넣음)."""
    places = [os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'Fonts'),
              os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts'),
              os.path.expanduser('~/Library/Fonts'), '/Library/Fonts', os.path.expanduser('~/.local/share/fonts'),
              '/usr/share/fonts', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')]
    for place in places:
        for path in glob.glob(os.path.join(place, '**', 'Pretendard-*.[ot]tf'), recursive=True):
            font_manager.fontManager.addfont(path)
    names = {font.name for font in font_manager.fontManager.ttflist}
    for name in ('Pretendard', 'Malgun Gothic', 'AppleGothic', 'NanumGothic', 'Noto Sans CJK KR'):
        if name in names:
            return name
    return 'sans-serif'


FONT = use_font()
plt.rcParams.update({
    'font.family': [FONT, 'Malgun Gothic', 'sans-serif'],
    'axes.unicode_minus': False,
    'font.size': SIZE,
    'text.color': TEXT,
    'axes.labelcolor': TEXT_2,
    'axes.labelsize': SIZE,
    'axes.edgecolor': '#c4c4c4',
    'axes.titleweight': 'bold',
    'axes.titlesize': PANEL,
    'axes.titlelocation': 'left',
    'axes.titlepad': 14,
    'xtick.color': TEXT_2,
    'xtick.labelsize': SMALL,
    'ytick.color': TEXT,
    'ytick.labelsize': SIZE,
    'legend.fontsize': SMALL,
    'figure.facecolor': 'white',
    'savefig.facecolor': 'white',
})


def tidy(ax, grid_axis='x'):
    for side in ('top', 'right', 'left'):
        ax.spines[side].set_visible(False)
    ax.grid(axis=grid_axis, color=GRID, linewidth=1)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=8)


def ratio(good, total):
    return '%.1f%%  (%d/%d)' % (100 * good / total, good, total) if total else '-'


def nice_top(value, floor):
    value = max(value, floor)
    step = 10 ** math.floor(math.log10(value))
    for unit in (1, 2, 2.5, 5, 10):
        if value <= unit * step:
            return unit * step
    return 10 * step


def heading(fig, axes, title, subtitle, panel_titles=False):
    """그림 맨 위 왼쪽(맨 왼쪽 글자와 같은 줄)에 제목과 설명을 단다."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    lefts = [ax.get_window_extent(renderer).x0 for ax in axes]
    for ax in axes:
        for label in ax.get_yticklabels() + [ax.yaxis.label]:
            if label.get_text() and label.get_visible():
                lefts.append(label.get_window_extent(renderer).x0)
    left = min(lefts) / fig.bbox.width
    top = max(ax.get_position().y1 for ax in axes)
    inch = 1 / fig.get_figheight()
    lift = 0.62 if panel_titles else 0.3
    fig.text(left, top + (lift + 0.02) * inch, subtitle, fontsize=SIZE - 0.5, color=TEXT_2, va='bottom')
    fig.text(left, top + (lift + 0.36) * inch, title, fontsize=TITLE, fontweight='bold', va='bottom')
    return left, top + (lift + 0.38) * inch    # 범례를 놓을 높이(제목 줄)


def status_legend(fig, axes, top, shown):
    """shown: 그림에 나온 상태 {'good', 'bad'}. 나온 것만 범례에 넣는다."""
    items = [Patch(facecolor=GOOD, label='목표 달성')] if 'good' in shown else []
    if 'bad' in shown:
        items.append(Patch(facecolor=CRITICAL, label='목표 미달'))
    items.append(Line2D([], [], color=TEXT_2, linestyle=(0, (4, 3)), linewidth=1.5, label='목표선'))
    right = max(ax.get_position().x1 for ax in axes)
    fig.legend(handles=items, loc='lower right', bbox_to_anchor=(right, top), ncol=len(items),
               frameon=False, handlelength=1.4, handleheight=0.9, columnspacing=1.4, borderaxespad=0)


def hbars(ax, items, top, target, target_label, lower_is_better=False, track=False):
    """items: [(이름, 값 0~1, 막대 끝 글자)]. 위에서부터 차례로 그린다. 목표를 지키면 초록, 못 지키면 빨강."""
    ys = list(range(len(items)))[::-1]
    scale = top * 100
    missed = [(raw > target) if lower_is_better else (raw < target) for _, raw, _ in items]
    if track:
        ax.barh(ys, [scale] * len(items), height=0.62, color=TRACK, zorder=1)
    values = [raw * 100 for _, raw, _ in items]
    ax.barh(ys, [max(value, scale * 0.004) for value in values], height=0.62,
            color=[CRITICAL if bad else GOOD for bad in missed], zorder=2)
    ax.set_yticks(ys, [item[0] for item in items])
    ax.set_xlim(0, scale * 1.42)    # 오른쪽에 값 글자 자리
    parts = 4 if float(scale / 4).is_integer() else 5    # 눈금이 6.25%처럼 끊기지 않게
    ticks = [scale * ii / parts for ii in range(parts + 1)]
    ax.set_xticks(ticks, ['%g%%' % round(tick, 1) for tick in ticks])
    ax.set_ylim(-0.75, len(items) - 0.1)
    for yy, value, (_, _, label), bad in zip(ys, values, items, missed):
        xx = (scale if track else min(value, scale)) + scale * 0.025
        text = ax.text(xx, yy, label, va='center', fontsize=SIZE, color=TEXT, zorder=5, 
                       bbox=dict(facecolor='white', edgecolor='none', pad=2))    # 목표선이 글자를 가르지 않게
        if bad:
            ax.annotate('미달', xy=(1, 0.5), xycoords=text, xytext=(10, 0), textcoords='offset points', va='center',
                        fontsize=SIZE - 1, color='white', fontweight='bold', zorder=5,
                        bbox=dict(boxstyle='round,pad=0.3,rounding_size=0.5', facecolor=CRITICAL, edgecolor='none'))
    ax.axvline(target * 100, color=TEXT_2, linestyle=(0, (4, 3)), linewidth=1.5, zorder=3)
    ax.text(target * 100, len(items) - 0.42, target_label, ha='center', va='bottom', fontsize=SMALL, color=TEXT_2,
            bbox=dict(facecolor='white', edgecolor='none', pad=1.5), zorder=4)
    tidy(ax)
    ax.spines['bottom'].set_bounds(0, scale)    # 축선은 눈금 끝까지만
    return {'bad' if bad else 'good' for bad in missed}


def save(fig, path):
    fig.savefig(path, dpi=DPI, bbox_inches='tight', pad_inches=0.35)
    plt.close(fig)
    return path


def bar_height(count, extra=1.6):
    return 0.56 * count + extra


def hard_chart(path, summary, target):
    lines = [line for line in summary if line['kind'] in ('hard', 'unity')]
    if not lines:
        return None
    items = []
    for line in lines:
        good, total = ((line['items'] - line['violations'], line['items']) if line['kind'] == 'unity'
                       else (line['maps_passed'], line['maps']))
        items.append((line['name'], line['rate'], ratio(good, total)))
    fig, ax = plt.subplots(figsize=(10, bar_height(len(items))))
    bad = hbars(ax, items, 1.0, target, '목표 %g%%' % (target * 100), track=True)
    _, top = heading(fig, [ax], '하드 제약 일치율', '검사한 맵 중 설정한 값과 똑같이 나온 비율 (높을수록 좋음)')
    status_legend(fig, [ax], top, bad)
    return save(fig, path)


def soft_chart(path, summary, target):
    lines = [line for line in summary if line['kind'] == 'soft' and line['items']]
    if not lines:
        return None
    items = [(line['name'], line['rate'], ratio(line['violations'], line['items'])) for line in lines]
    top = nice_top(max(item[1] for item in items) * 1.15, target * 2)
    fig, ax = plt.subplots(figsize=(10, bar_height(len(items))))
    bad = hbars(ax, items, top, target, '목표 %g%% 이하' % (target * 100), lower_is_better=True)
    _, top_y = heading(fig, [ax], '소프트 제약 위반율', '발판 하나, 간격 하나마다 설정 범위를 벗어난 비율 (낮을수록 좋음)')
    status_legend(fig, [ax], top_y, bad)
    return save(fig, path)


def group_chart(path, by_group, hard_target, soft_target):
    lines = [line for line in by_group if line['hard_checks']]
    if len(lines) < 2:
        return None
    fig, (left, right) = plt.subplots(1, 2, figsize=(15, bar_height(len(lines), 2.0)), gridspec_kw={'wspace': 0.62})
    hard = [(line['group'] or '(없음)', line['hard_rate'], ratio(line['hard_passed'], line['hard_checks'])) for line in lines]
    bad = hbars(left, hard, 1.0, hard_target, '목표 %g%%' % (hard_target * 100), track=True)
    left.set_title('하드 제약 일치율  (높을수록 좋음)')
    soft = [(line['group'] or '(없음)', line['soft_rate'] if line['soft_items'] else 0,
             ratio(line['soft_violations'], line['soft_items']) if line['soft_items'] else '검사 없음') for line in lines]
    top = nice_top(max(item[1] for item in soft) * 1.15, soft_target * 2)
    bad = bad | hbars(right, soft, top, soft_target, '목표 %g%% 이하' % (soft_target * 100), lower_is_better=True)
    right.set_title('소프트 제약 위반율  (낮을수록 좋음)')
    _, top_y = heading(fig, [left, right], '묶음(난이도)별 결과', '묶음마다 하드 제약을 얼마나 지켰고, 발판 크기·간격을 얼마나 벗어났는지',
                       panel_titles=True)
    status_legend(fig, [left, right], top_y, bad)
    return save(fig, path)


def counts_chart(path, checks):
    """설정한 개수(가로)와 맵에서 센 개수(세로). 점선 위에 있으면 일치."""
    names = ['item', 'enemy', 'brick', 'gap', 'pipe', 'block']
    data = {name: [one for one in checks if one['check'] == name] for name in names}
    names = [name for name in names if data[name]]
    if not names:
        return None
    cols_n = 2 if len(names) == 4 else min(3, len(names))    # 4개면 2×2로 빈 칸 없이
    rows_n = math.ceil(len(names) / cols_n)
    fig, axes = plt.subplots(rows_n, cols_n, figsize=(4.4 * cols_n, 4.5 * rows_n), squeeze=False,
                             gridspec_kw={'wspace': 0.38, 'hspace': 0.62})
    for ax in axes.flat[len(names):]:
        ax.set_visible(False)
    any_bad = False
    for ax, name in zip(axes.flat, names):
        found = data[name]
        spots = {}
        for one in found:
            key = (int(one['setting']), int(one['measured']))
            spots[key] = spots.get(key, 0) + 1
        biggest = max(max(key) for key in spots)
        top = max(4, 4 * math.ceil(biggest * 1.1 / 4))
        ax.plot([0, top], [0, top], color=TEXT_2, linestyle=(0, (4, 3)), linewidth=1.3, zorder=1)
        most = max(spots.values())
        for (want, got), count in sorted(spots.items()):
            bad = want != got
            any_bad |= bad
            ax.scatter(want, got, s=70 + 260 * count / most, color=CRITICAL if bad else SERIES, alpha=0.9,
                       edgecolor='white', linewidth=2, zorder=3)
            if bad:
                ax.annotate('%d→%d' % (want, got), (want, got), textcoords='offset points', xytext=(9, -15),
                            fontsize=SMALL, color=CRITICAL, fontweight='bold')
        ax.set_xlim(-top * 0.08, top * 1.08)
        ax.set_ylim(-top * 0.08, top * 1.08)
        ax.set_xticks([top * ii / 4 for ii in range(5)], ['%g' % (top * ii / 4) for ii in range(5)])
        ax.set_yticks([top * ii / 4 for ii in range(5)], ['%g' % (top * ii / 4) for ii in range(5)])
        ax.tick_params(axis='y', labelsize=SMALL, labelcolor=TEXT_2)
        ax.set_aspect('equal')
        ax.set_xlabel('설정한 개수')
        ax.set_ylabel('센\n개수', rotation=0, va='center', ha='right', labelpad=10)
        tidy(ax, 'both')
        ax.spines['left'].set_visible(True)
        bad_n = sum(count for (want, got), count in spots.items() if want != got)
        ax.set_title(found[0]['name'])
        ax.text(1.0, 1.0 + 0.3 / 4.5 * 1.0, '일치 %d/%d' % (len(found) - bad_n, len(found)), transform=ax.transAxes,
                ha='right', va='bottom', fontsize=SMALL, fontweight='bold', color=CRITICAL if bad_n else GOOD)
    _, top_y = heading(fig, list(axes.flat[:len(names)]), '설정한 개수와 맵에서 센 개수',
                       '점선 위에 있으면 설정과 똑같이 나온 것. 점이 클수록 그 값이 나온 맵이 많음', panel_titles=True)
    items = [Line2D([], [], marker='o', linestyle='', markersize=10, markerfacecolor=SERIES, markeredgecolor='white', label='일치')]
    if any_bad:
        items.append(Line2D([], [], marker='o', linestyle='', markersize=10, markerfacecolor=CRITICAL, markeredgecolor='white',
                            label='불일치'))
    items.append(Line2D([], [], color=TEXT_2, linestyle=(0, (4, 3)), linewidth=1.5, label='설정 = 측정'))
    right = max(ax.get_position().x1 for ax in axes.flat[:len(names)])
    fig.legend(handles=items, loc='lower right', bbox_to_anchor=(right, top_y), ncol=len(items),
               frameon=False, borderaxespad=0, columnspacing=1.4)
    return save(fig, path)


def spread_chart(path, spread):
    """묶음마다 발판 길이와 간격이 몇 칸씩 나왔는지. 옅은 띠가 설정한 허용 범위다."""
    groups = [group for group, data in spread.items() if data['sizes'] or data['gaps']]
    if not groups:
        return None
    fig, axes = plt.subplots(1, 2, figsize=(15, 0.62 * len(groups) + 2.2), gridspec_kw={'wspace': 0.5})
    panels = (('sizes', 'size_range', '발판 길이 (칸)'), ('gaps', 'gap_range', '발판 사이 간격 (칸)'))
    any_out = False
    for ax, (key, range_key, title) in zip(axes, panels):
        top = max([max(spread[group][key], default=0) for group in groups] + [8]) + 1
        most = max([max(spread[group][key].values(), default=1) for group in groups])
        for ii, group in enumerate(groups):
            yy = len(groups) - 1 - ii
            low, high = spread[group][range_key]
            if low or high:
                left, right = (low or 1) - 0.5, (high if high else top) + 0.5
                ax.add_patch(FancyBboxPatch((left, yy - 0.32), right - left, 0.64, boxstyle='round,pad=0,rounding_size=0.2',
                                            facecolor=BAND, edgecolor='none', zorder=1))
            for value, count in sorted(spread[group][key].items()):
                out = bool((low and value < low) or (high and value > high))
                any_out |= out
                ax.scatter(value, yy, s=30 + 300 * count / most, color=CRITICAL if out else SERIES,
                           edgecolor='white', linewidth=1.6, zorder=3)
        ax.set_yticks(range(len(groups))[::-1], [group or '(없음)' for group in groups])
        ax.set_xticks(range(0, top + 1, 2 if top <= 16 else 4))
        ax.set_xlim(0, top + 0.5)
        ax.set_ylim(-0.7, len(groups) - 0.3)
        ax.set_title(title)
        tidy(ax)
    _, top_y = heading(fig, list(axes), '발판 길이와 간격의 분포',
                       '묶음마다 몇 칸짜리가 나왔는지. 점 크기는 개수. 간격은 양쪽이 모두 공중 발판인 빈 칸만 셈', panel_titles=True)
    items = [Patch(facecolor=BAND, label='설정한 허용 범위'),
             Line2D([], [], marker='o', linestyle='', markersize=10, markerfacecolor=SERIES, markeredgecolor='white', label='범위 안')]
    if any_out:
        items.append(Line2D([], [], marker='o', linestyle='', markersize=10, markerfacecolor=CRITICAL, markeredgecolor='white',
                            label='범위 밖'))
    fig.legend(handles=items, loc='lower right', bbox_to_anchor=(axes[1].get_position().x1, top_y),
               ncol=len(items), frameon=False, borderaxespad=0, columnspacing=1.4)
    return save(fig, path)


def make_all(out_path, summary, checks, by_group, spread, hard_target, soft_target):
    """(파일 이름, 그리는 함수) 순서대로 그리고, 그려진 파일 경로 목록을 돌려준다."""
    figures = []
    for name, maker in (('hard_match.png', lambda p: hard_chart(p, summary, hard_target)),
                        ('soft_violation.png', lambda p: soft_chart(p, summary, soft_target)),
                        ('groups.png', lambda p: group_chart(p, by_group, hard_target, soft_target)),
                        ('counts.png', lambda p: counts_chart(p, checks)),
                        ('platform_spread.png', lambda p: spread_chart(p, spread))):
        path = maker(os.path.join(out_path, name))
        if path:
            figures.append(path)
    return figures
