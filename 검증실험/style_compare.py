"""보고서 그림 7: 같은 결과를 첫 양식(왼쪽)과 수정한 양식(오른쪽)으로 그려 나란히 붙인다. 목표선은 check_maps.SOFT_TARGET을 따른다.

첫 양식을 그린 코드는 남아 있지 않아 첫 그림(2026-12-18)을 보고 다시 만들었다. 오른쪽은 charts_paper.fig_rates 그대로다.
    ..\\sturgeon_검사기\\.venv\\Scripts\\python style_compare.py ..\\sturgeon_검사기\\results\\20261218-201900_기본40장
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'sturgeon_검사기'))

import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

import charts_paper as cp  # noqa: E402
import charts_png  # noqa: E402
import runs  # noqa: E402
from check_maps import HARD_TARGET, SOFT_TARGET  # noqa: E402

GRAY, RED = '#5b5b5b', '#b2182b'
SIZE, SIDE = (3500, 717), 1655    # 보고서에 들어 있던 그림과 같은 크기(px), 한쪽 폭


def first_style(folder, summary, soft_target):
    """첫 양식: 회색 막대, 막대 끝에 값, 범례와 보조선 없음."""
    hard = [line for line in summary if line['kind'] == 'hard']
    soft = [line for line in summary if line['kind'] == 'soft' and line['items']]
    fig, axes = plt.subplots(1, 2, figsize=(cp.WIDTH, 0.2 * len(hard) + 0.75), gridspec_kw={'wspace': 1.03})
    for ax, lines, target, top, label, letter in (
            (axes[0], hard, HARD_TARGET, 1.0, '하드 제약 일치율 (%)', 'a'),
            (axes[1], soft, soft_target, cp.nice_top(max(line['rate'] for line in soft) * 1.1, soft_target * 2), '소프트 제약 위반율 (%)', 'b')):
        for yy, line in enumerate(reversed(lines)):
            missed = line['rate'] > target if ax is axes[1] else line['rate'] < target
            ax.barh(yy, line['rate'] * 100, height=0.62, color='white' if missed else GRAY, edgecolor=RED if missed else GRAY,
                    linewidth=0.8, hatch='/////' if missed else None, zorder=2)
            ax.text(line['rate'] * 100 + top * 100 * 0.035, yy, '%.1f' % (line['rate'] * 100), va='center')
        ax.axvline(target * 100, color=cp.INK, linestyle=(0, (3, 2)), linewidth=0.8, zorder=3)
        ax.set_yticks(range(len(lines)), [line['name'] for line in reversed(lines)])
        ax.set_ylim(-0.6, len(lines) - 0.4)
        parts = 4 if float(top * 100 / 4).is_integer() else 5
        ax.set_xticks([top * 100 * ii / parts for ii in range(parts + 1)])
        ax.xaxis.set_major_formatter(lambda value, _: '%g' % value)
        ax.set_xlim(0, top * 100)
        ax.set_xlabel(label)
        cp.plain(ax, left=False)
        cp.panel(ax, letter)
    return cp.save(fig, folder, '첫양식')


def make(source, out, soft_target):
    with open(os.path.join(source, 'summary.csv'), encoding='utf-8-sig', newline='') as f:
        summary = [dict(line, rate=float(line['rate']), items=int(line['items'])) for line in csv.DictReader(f) if line['rate']]
    paper = os.path.join(out, 'paper')
    os.makedirs(paper, exist_ok=True)
    with plt.rc_context(dict(cp.STYLE, **{'font.family': [charts_png.FONT, 'sans-serif'], 'hatch.color': RED})):
        left = first_style(paper, summary, soft_target)[1]
    with plt.rc_context(cp.STYLE):
        right = cp.fig_rates(paper, summary, HARD_TARGET, soft_target)[1]
    canvas = Image.new('RGB', SIZE, 'white')
    for path, x in ((left, 5), (right, SIZE[0] - SIDE - 5)):
        with Image.open(path) as image:
            image = image.convert('RGB')
            scale = min(SIDE / image.width, (SIZE[1] - 10) / image.height)
            image = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
        canvas.paste(image, (x, SIZE[1] - 5 - image.height))
    path = os.path.join(paper, 'fig_style_compare.png')
    canvas.save(path, dpi=(500, 500))
    return path


if __name__ == '__main__':
    print(make(sys.argv[1], runs.new_folder(os.path.join(HERE, 'results'), '양식비교'), SOFT_TARGET))
