"""검사 결과 그래프(SVG)와 보고서(HTML). 새 라이브러리 없이 SVG 글자를 직접 쓴다.

색은 한 가지 계열(파랑)만 막대와 점에 쓰고, 목표선은 회색 점선, 값은 글자로 적는다.
SVG는 흰 배경의 정적 그림이라 보고서에 넣거나 따로 열어도 같다. 마우스를 올리면 <title>로 값이 나온다.
"""
import html
import math
import os

FONT = "-apple-system, 'Segoe UI', 'Malgun Gothic', sans-serif"
SURFACE = '#ffffff'
TEXT = '#191919'
TEXT_2 = '#666666'
GRID = '#e6e6e6'
AXIS = '#bdbdbd'
SERIES = '#257de0'       # 기본 팔레트 1번
BAND = '#dce9f9'         # 허용 범위 띠 (1번 색의 옅은 단계)
CRITICAL = '#dc3c3d'     # 목표 미달 표시. 항상 글자와 함께 쓴다
VERDICT = {True: '달성', False: '미달', '': '검사 없음'}


def esc(text):
    return html.escape(str(text), quote=True)


class Svg:
    def __init__(self, width, height, title):
        self.width, self.height = width, height
        self.parts = ['<rect width="%d" height="%d" fill="%s"/>' % (width, height, SURFACE),
                      self.text(16, 26, title, size=15, weight=600)]

    @staticmethod
    def text(x, y, value, size=12, color=TEXT, anchor='start', weight=400):
        return ('<text x="%.1f" y="%.1f" font-size="%d" fill="%s" text-anchor="%s" font-weight="%d">%s</text>'
                % (x, y, size, color, anchor, weight, esc(value)))

    def add(self, part):
        self.parts.append(part)

    def save(self, path):
        body = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="%s">\n%s\n</svg>\n'
                % (self.width, self.height, self.width, self.height, esc(FONT), '\n'.join(self.parts)))
        with open(path, 'w', encoding='utf-8') as f:
            f.write(body)
        return body


def bar_path(x, y, width, height, radius=4):
    """왼쪽은 기준선에 붙고 오른쪽 끝만 둥근 가로 막대."""
    if width <= 0:
        return ''
    r = min(radius, width, height / 2)
    return ('M%.1f,%.1f H%.1f Q%.1f,%.1f %.1f,%.1f V%.1f Q%.1f,%.1f %.1f,%.1f H%.1f Z'
            % (x, y, x + width - r, x + width, y, x + width, y + r, y + height - r, x + width, y + height, x + width - r, y + height, x))


def nice_top(value, floor):
    """축 끝값: floor 이상, 1·2·5 단위로 올림."""
    value = max(value, floor)
    step = 10 ** math.floor(math.log10(value))
    for unit in (1, 2, 2.5, 5, 10):
        if value <= unit * step:
            return unit * step
    return 10 * step


def hbar_panel(svg, x0, y0, width, items, top, target, target_label, lower_is_better=False):
    """가로 막대 묶음. items: [(이름, 값 0~1, 마우스 설명, 막대 끝 글자)]. 축은 %로 적는다."""
    label_w, row_h, bar_h = 118, 30, 14
    plot_w = width - label_w - 170    # 오른쪽에 값 글자와 미달 표시 자리
    left = x0 + label_w
    bottom = y0 + row_h * len(items)
    ticks = 5
    for ii in range(ticks + 1):
        value = top * ii / ticks
        xx = left + plot_w * ii / ticks
        svg.add('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-width="1"/>' % (xx, y0 - 4, xx, bottom, GRID))
        svg.add(Svg.text(xx, bottom + 16, '%g%%' % round(value * 100, 1), size=11, color=TEXT_2, anchor='middle'))
    for ii, (name, value, tip, label) in enumerate(items):
        yy = y0 + row_h * ii + (row_h - bar_h) / 2
        svg.add(Svg.text(left - 8, yy + bar_h - 2, name, anchor='end'))
        width_px = plot_w * min(value, top) / top
        missed = value > target if lower_is_better else value < target
        svg.add('<g><title>%s</title><rect x="%.1f" y="%.1f" width="%.1f" height="%d" fill="transparent"/>'
                '<path d="%s" fill="%s"/></g>' % (esc(tip), left, yy - 6, plot_w + 90, bar_h + 12,
                                                  bar_path(left, yy, max(width_px, 1.5), bar_h), SERIES))
        svg.add(Svg.text(left + width_px + 6, yy + bar_h - 2, label, color=TEXT))
        if missed:
            svg.add(Svg.text(left + width_px + 10 + 7.2 * len(label), yy + bar_h - 2, '✕ 미달', color=CRITICAL, weight=600))
    xx = left + plot_w * min(target, top) / top
    svg.add('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-width="1.5" stroke-dasharray="4 3"/>'
            % (xx, y0 - 8, xx, bottom + 2, TEXT_2))
    svg.add(Svg.text(xx, y0 - 12, target_label, size=11, color=TEXT_2, anchor='middle'))
    svg.add('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="1"/>' % (left, y0 - 4, left, bottom, AXIS))
    return bottom + 24


def ratio(passed, total):
    return '%.1f%% (%d/%d)' % (100 * passed / total, passed, total) if total else '-'


def hard_chart(path, summary, target):
    lines = [line for line in summary if line['kind'] in ('hard', 'unity')]
    if not lines:
        return None
    items = []
    for line in lines:
        if line['kind'] == 'unity':
            good, total = line['items'] - line['violations'], line['items']
            tip = '%s: 칸 %d개 중 %d개 일치' % (line['name'], total, good)
        else:
            good, total = line['maps_passed'], line['maps']
            tip = '%s: 맵 %d장 중 %d장 일치' % (line['name'], total, good)
        items.append((line['name'], line['rate'], tip, ratio(good, total)))
    svg = Svg(760, 92 + 30 * len(items), '하드 제약 일치율 (검사한 맵 중 설정과 똑같이 나온 비율)')
    hbar_panel(svg, 16, 64, 760, items, 1.0, target, '목표 %g%%' % (target * 100))
    svg.save(path)
    return path


def soft_chart(path, summary, target):
    lines = [line for line in summary if line['kind'] == 'soft' and line['items']]
    if not lines:
        return None
    items = [(line['name'], line['rate'], '%s: %d개 중 %d개 위반' % (line['name'], line['items'], line['violations']),
              ratio(line['violations'], line['items'])) for line in lines]
    top = nice_top(max(item[1] for item in items) * 1.15, target * 2)
    svg = Svg(760, 92 + 30 * len(items), '소프트 제약 위반율 (발판 크기·간격 중 설정을 벗어난 비율)')
    hbar_panel(svg, 16, 64, 760, items, top, target, '목표 %g%% 이하' % (target * 100), lower_is_better=True)
    svg.save(path)
    return path


def group_chart(path, by_group, hard_target, soft_target):
    lines = [line for line in by_group if line['hard_checks']]
    if len(lines) < 2:
        return None
    row_h = 30
    height = 110 + row_h * len(lines)
    svg = Svg(940, height, '묶음별 결과')
    svg.add(Svg.text(16, 54, '하드 제약 일치율', size=13, weight=600))
    svg.add(Svg.text(486, 54, '소프트 제약 위반율', size=13, weight=600))
    hard = [(line['group'] or '(없음)', line['hard_rate'], '%s: 검사 %d개 중 %d개 일치' % (line['group'], line['hard_checks'], line['hard_passed']),
             ratio(line['hard_passed'], line['hard_checks'])) for line in lines]
    hbar_panel(svg, 16, 84, 460, hard, 1.0, hard_target, '목표 %g%%' % (hard_target * 100))
    soft = [(line['group'] or '(없음)', line['soft_rate'] if line['soft_items'] else 0,
             '%s: %d개 중 %d개 위반' % (line['group'], line['soft_items'], line['soft_violations']),
             ratio(line['soft_violations'], line['soft_items']) if line['soft_items'] else '검사 없음') for line in lines]
    top = nice_top(max(item[1] for item in soft) * 1.15, soft_target * 2)
    hbar_panel(svg, 486, 84, 460, soft, top, soft_target, '목표 %g%% 이하' % (soft_target * 100), lower_is_better=True)
    svg.save(path)
    return path


def counts_chart(path, checks):
    """설정한 개수(가로)와 맵에서 센 개수(세로). 대각선 위에 있으면 일치."""
    names = ['item', 'enemy', 'brick', 'gap', 'pipe', 'block']
    data = {name: [one for one in checks if one['check'] == name] for name in names}
    names = [name for name in names if data[name]]
    if not names:
        return None
    cell, pad = 220, 46
    cols_n = min(3, len(names))
    rows_n = math.ceil(len(names) / cols_n)
    svg = Svg(32 + cols_n * (cell + pad), 60 + rows_n * (cell + pad + 10), '설정한 개수와 맵에서 센 개수 (점선 위면 일치)')
    for index, name in enumerate(names):
        found = data[name]
        x0 = 16 + pad + (index % cols_n) * (cell + pad)
        y0 = 70 + (index // cols_n) * (cell + pad + 10)
        biggest = max(max(int(one['setting']), int(one['measured'])) for one in found)
        top = max(4, 4 * math.ceil(biggest * 1.1 / 4))    # 눈금 4칸이 정수로 떨어지게
        def px(value):
            return x0 + cell * value / top
        def py(value):
            return y0 + cell - cell * value / top
        svg.add(Svg.text(x0, y0 - 8, found[0]['name'], size=13, weight=600))
        for ii in range(5):
            value = top * ii / 4
            svg.add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s"/>' % (x0, py(value), x0 + cell, py(value), GRID))
            svg.add(Svg.text(x0 - 6, py(value) + 4, '%g' % value, size=11, color=TEXT_2, anchor='end'))
            svg.add(Svg.text(px(value), y0 + cell + 16, '%g' % value, size=11, color=TEXT_2, anchor='middle'))
        svg.add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.5" stroke-dasharray="4 3"/>'
                % (px(0), py(0), px(top), py(top), TEXT_2))
        svg.add('<rect x="%.1f" y="%.1f" width="%d" height="%d" fill="none" stroke="%s"/>' % (x0, y0, cell, cell, AXIS))
        svg.add(Svg.text(x0 + cell / 2, y0 + cell + 32, '설정', size=11, color=TEXT_2, anchor='middle'))
        svg.add(Svg.text(x0 - 30, y0 + cell / 2, '측정', size=11, color=TEXT_2, anchor='middle'))
        spots = {}
        for one in found:
            spots.setdefault((int(one['setting']), int(one['measured'])), []).append(one['map'])
        for (want, got), maps in sorted(spots.items()):
            tip = '%s 설정 %d, 측정 %d: %d장 (%s)' % (found[0]['name'], want, got, len(maps), ', '.join(maps[:6]) + (' …' if len(maps) > 6 else ''))
            svg.add('<g><title>%s</title><circle cx="%.1f" cy="%.1f" r="9" fill="transparent"/>'
                    '<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s" stroke="%s" stroke-width="2"/></g>'
                    % (esc(tip), px(want), py(got), px(want), py(got), SERIES, SURFACE))
            if want != got:
                svg.add(Svg.text(px(want) + 8, py(got) + 16, '%d→%d' % (want, got), size=11, color=CRITICAL, weight=600))
    svg.save(path)
    return path


def spread_chart(path, spread):
    """묶음마다 발판 길이와 간격이 몇 칸씩 나왔는지. 옅은 띠가 설정한 허용 범위다."""
    groups = [group for group, data in spread.items() if data['sizes'] or data['gaps']]
    if not groups:
        return None
    row_h, label_w, plot_w = 34, 120, 300
    svg = Svg(16 + 2 * (label_w + plot_w + 30), 128 + row_h * len(groups), '발판 길이와 간격의 분포 (띠: 설정한 허용 범위, 점 크기: 개수)')
    for panel, (key, rng_key, title) in enumerate((('sizes', 'size_range', '발판 길이 (칸)'), ('gaps', 'gap_range', '발판 사이 간격 (칸)'))):
        x0 = 16 + panel * (label_w + plot_w + 30) + label_w
        y0 = 84
        top = max([max(spread[group][key], default=0) for group in groups] + [8]) + 1
        def px(value):
            return x0 + plot_w * value / top
        svg.add(Svg.text(x0 - label_w + 4, 58, title, size=13, weight=600))
        for value in range(0, top + 1, 2 if top <= 16 else 4):
            svg.add('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s"/>' % (px(value), y0 - 6, px(value), y0 + row_h * len(groups), GRID))
            svg.add(Svg.text(px(value), y0 + row_h * len(groups) + 16, str(value), size=11, color=TEXT_2, anchor='middle'))
        for ii, group in enumerate(groups):
            yy = y0 + row_h * ii + row_h / 2
            data = spread[group]
            low, high = data[rng_key]
            if low or high:
                a, b = px((low or 1) - 0.5), px((high if high else top) + 0.5)
                svg.add('<rect x="%.1f" y="%.1f" width="%.1f" height="%d" rx="3" fill="%s"><title>%s</title></rect>'
                        % (a, yy - 11, b - a, 22, BAND, esc('허용 범위 %s~%s칸' % (low or 1, high or '제한 없음'))))
            svg.add(Svg.text(x0 - 8, yy + 4, group or '(없음)', anchor='end'))
            counter = data[key]
            biggest = max(counter.values(), default=1)
            for value, count in sorted(counter.items()):
                radius = 2.5 + 6.5 * math.sqrt(count / biggest)
                out = (low and value < low) or (high and value > high)
                svg.add('<g><title>%s</title><circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="1.5"/></g>'
                        % (esc('%s · %d칸: %d개%s' % (group, value, count, ' (범위 밖)' if out else '')), px(value), yy, radius,
                           CRITICAL if out else SERIES, SURFACE))
    svg.add(Svg.text(16, 128 + row_h * len(groups) - 10, '빨간 점은 허용 범위 밖(소프트 제약 위반). 간격은 양쪽이 모두 공중 발판인 빈 칸만 셉니다.',
                     size=11, color=TEXT_2))
    svg.save(path)
    return path


def make_all(out, summary, checks, by_group, spread, hard_target, soft_target):
    """그래프 파일 경로 목록. matplotlib가 있으면 PNG(charts_png.py), 없으면 SVG로 그린다."""
    try:
        import charts_png
    except ImportError:
        print('알림: matplotlib가 없어 그래프를 SVG로 그립니다. PNG로 받으려면 requirements.txt를 설치하세요.')
    else:
        for old in os.listdir(out):    # 예전에 그린 SVG가 남아 헷갈리지 않게 지운다
            if old.endswith('.svg'):
                os.remove(os.path.join(out, old))
        return charts_png.make_all(out, summary, checks, by_group, spread, hard_target, soft_target)
    figures = []
    for name, maker in (('hard_match.svg', lambda p: hard_chart(p, summary, hard_target)),
                        ('soft_violation.svg', lambda p: soft_chart(p, summary, soft_target)),
                        ('groups.svg', lambda p: group_chart(p, by_group, hard_target, soft_target)),
                        ('counts.svg', lambda p: counts_chart(p, checks)),
                        ('platform_spread.svg', lambda p: spread_chart(p, spread))):
        path = maker(os.path.join(out, name))
        if path:
            figures.append(path)
    return figures


def table(rows, fields, heads):
    head = ''.join('<th>%s</th>' % esc(name) for name in heads)
    body = ''.join('<tr>%s</tr>' % ''.join('<td>%s</td>' % esc(row.get(field, '')) for field in fields) for row in rows)
    return '<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (head, body)


def pct(value):
    return '-' if value == '' else '%.1f%%' % (value * 100)


def write_report(path, total, summary, by_group, checks, figures, problems, hard_target, soft_target):
    failed = [one for one in checks if not one['passed']]
    summary_rows = [{**line, 'rate': pct(line['rate']), 'met': {True: '달성', False: '미달', '': '-'}[line['met']]} for line in summary]
    group_rows = [{**line, 'hard_rate': pct(line['hard_rate']), 'soft_rate': pct(line['soft_rate'])} for line in by_group]
    pictures = ''.join('<figure><img src="%s" alt="%s"></figure>' % (esc(os.path.basename(one)), esc(os.path.basename(one)))
                       if one.endswith('.png') else '<figure>%s</figure>' % open(one, encoding='utf-8').read() for one in figures)
    head = ('<p class="big">하드 제약 일치율 <b>%s</b> (%d/%d, 목표 %g%%: %s) · 소프트 제약 위반율 <b>%s</b> (%d/%d, 목표 %g%% 이하: %s) · 맵 %d장, 하드 제약을 모두 지킨 맵 %d장</p>'
            % (pct(total['hard_rate']), total['hard_passed'], total['hard_checks'], hard_target * 100, VERDICT[total['hard_met']],
               pct(total['soft_rate']), total['soft_violations'], total['soft_items'], soft_target * 100, VERDICT[total['soft_met']],
               total['maps'], total['maps_all_hard_passed']))
    doc = '''<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><title>정적 검증 결과</title>
<style>
body {{ font-family: {font}; color: {text}; background: #fafafa; margin: 24px auto; max-width: 1060px; padding: 0 16px; }}
h1 {{ font-size: 22px; }} h2 {{ font-size: 17px; margin-top: 32px; }}
.big {{ font-size: 15px; line-height: 1.6; }}
figure {{ margin: 16px 0; background: #fff; border: 1px solid #e6e6e6; border-radius: 8px; overflow-x: auto; padding: 8px; }}
figure img {{ max-width: 100%; height: auto; display: block; }}
table {{ border-collapse: collapse; background: #fff; font-size: 13px; }}
th, td {{ border: 1px solid #e0e0e0; padding: 4px 8px; text-align: left; vertical-align: top; }}
th {{ background: #f3f3f3; }}
.note {{ color: #666; font-size: 13px; }}
</style></head><body>
<h1>정적 검증 결과</h1>
{head}
<p class="note">완성된 맵 파일만 읽고 다시 센 값입니다. 솔버의 답이나 경로는 쓰지 않았습니다. 하드: 반드시 지켜야 하는 조건(맵마다 일치/불일치). 소프트: 되도록 지키는 조건(발판 하나, 간격 하나마다 위반을 셈).</p>
{pictures}
<h2>검사별 요약</h2>
{summary}
<h2>묶음별 요약</h2>
{groups}
<h2>어긋난 검사 ({failed_n}건)</h2>
{failed}
{problems}
</body></html>
'''.format(font=FONT, text=TEXT, head=head, pictures=pictures,
           summary=table(summary_rows, ['name', 'kind', 'maps', 'maps_passed', 'items', 'violations', 'rate', 'target', 'met'],
                         ['검사', '종류', '맵 수', '통과한 맵', '검사 수', '위반', '비율', '목표', '결과']),
           groups=table(group_rows, ['group', 'maps', 'hard_checks', 'hard_passed', 'hard_rate', 'soft_items', 'soft_violations', 'soft_rate'],
                        ['묶음', '맵 수', '하드 검사', '하드 통과', '하드 일치율', '소프트 검사', '소프트 위반', '소프트 위반율']),
           failed_n=len(failed),
           failed=table(failed, ['map', 'name', 'kind', 'setting', 'measured', 'violations', 'detail'],
                        ['맵', '검사', '종류', '설정', '측정', '위반 수', '내용']) if failed else '<p>없음</p>',
           problems=('<h2>알림</h2><ul>%s</ul>' % ''.join('<li>%s</li>' % esc(one) for one in problems)) if problems else '')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(doc)
