"""완성된 맵(글자 격자)만 보고 타일 수, 구멍, 발판을 잰다.

생성기의 솔버 결과나 경로는 쓰지 않는다. 같은 정의를 다시 구현해서, 엔진이 말한 것과 따로 확인하는 것이 목적이다.
격자는 문자열 목록이고 0행이 맨 위, 마지막 행이 바닥이다. 타일 기호는 ai_sturgeon의 sturgeon_core/common.py와 같다.
상수와 이동 규칙은 생성기 저장소 없이도 돌도록 옮겨 왔다. 저장소의 값과 같은지는 test_static_eval.py가 확인한다.
"""
from collections import deque
from itertools import groupby

OPEN = '-Eo{}'        # 지나갈 수 있는 칸: 빈 칸, 적, 동전, 시작, 끝
START, GOAL = '{', '}'
ENDS = 4              # 시작과 끝 깃발이 놓이는 양쪽 가장자리 열 수 (app.ENDS)
SKY_HEIGHT = 4        # 바닥에서 이 칸 수보다 높은 곳을 공중으로 본다 (generator.SKY_HEIGHT)

# 파라미터 이름 -> 세는 타일. app.CONTROLS와 같다. 파이프는 왼쪽 위 조각 '<'로 하나를 센다
COUNT_TILES = {'item': 'Q?', 'brick': 'S', 'pipe': '<', 'enemy': 'E', 'block': 'X', 'gap': '-'}
KNOWN = '-XSQ?E<>[]{}o'    # 생성기가 쓰는 타일. 다른 글자는 막힌 칸으로 본다

# 점프 궤적. sturgeon_core/moves.py의 JUMP_ARCS와 같다. 게임의 점프가 바뀌면 둘을 함께 고친다
JUMP_ARCS = [
    [(-1, 0), (-2, 0), (-3, 0), (-4, 0), (-4, 1)],
    [(-1, 0), (-1, 1), (-2, 1), (-2, 2), (-3, 2), (-3, 3), (-4, 3), (-4, 4)],
]


def platform_moves(jump_arcs=None):
    """이동 하나 = (도착 칸, 지나는 동안 비어 있어야 할 칸들, 막혀 있어야 할 칸들). sturgeon_core.moves.platform_moves와 같다."""
    below = ((1, 0),)
    moves = [((1, 0), (), ()), ((1, 1), ((1, 0),), ()), ((1, -1), ((1, 0),), ()),    # 낙하
             ((0, 1), (), below), ((0, -1), (), below)]                              # 걷기
    for arc in jump_arcs or JUMP_ARCS:
        for side in (1, -1):
            points = [(dr, side * dc) for dr, dc in arc]
            for ii, dest in enumerate(points):
                moves.append((dest, tuple(points[:ii]), below))
    return list(dict.fromkeys(moves))


def read_grid(path):
    """lvl 또는 txt. META 줄과 빈 줄은 건너뛴다. 줄 길이가 다르면 오류."""
    with open(path, encoding='utf-8-sig') as f:
        rows = [line.rstrip('\r\n') for line in f]
    rows = [row for row in rows if row and not row.startswith('META')]
    if not rows:
        raise ValueError('빈 맵입니다')
    if len({len(row) for row in rows}) != 1:
        raise ValueError('줄 길이가 서로 다릅니다')
    return rows


def section_to_area(section, rows, cols):
    """ai.py 형식 [첫 열, 마지막 열(, 첫 행, 마지막 행)] (1부터, 끝 포함) -> (행 시작, 열 시작, 행 끝, 열 끝) (0부터, 끝 제외)."""
    if not section:
        return 0, 0, rows, cols
    c0, c1 = section[0] - 1, section[1]
    r0, r1 = (section[2] - 1, section[3]) if len(section) == 4 else (0, rows)
    return max(0, r0), max(0, c0), min(rows, r1), min(cols, c1)


def inside(area, rr, cc):
    return area[0] <= rr < area[2] and area[1] <= cc < area[3]


def count_tiles(grid, name, area=None):
    """파라미터 하나에 해당하는 타일 수. app.make_map이 세는 곳과 같은 곳에서 센다.

    gap: 맨 아래 줄의 빈 칸 '-'
    block: 바닥 줄을 뺀 땅 'X'. 바닥 바로 위 줄의 오른쪽 끝 ENDS칸(끝 깃발 받침 자리)은 세지 않는다
    """
    rows, cols = len(grid), len(grid[0])
    area = area or (0, 0, rows, cols)
    texts = COUNT_TILES[name]
    total = 0
    for rr in range(rows):
        for cc in range(cols):
            if not inside(area, rr, cc) or grid[rr][cc] not in texts:
                continue
            if name == 'gap' and rr != rows - 1:
                continue
            if name == 'block' and (rr == rows - 1 or (rr == rows - 2 and cc >= cols - ENDS)):
                continue
            total += 1
    return total


def runs(cells):
    """참/거짓 목록에서 (참인지, 시작 열, 길이) 묶음."""
    found, cc = [], 0
    for value, group in groupby(cells):
        size = len(list(group))
        found.append((value, cc, size))
        cc += size
    return found


def pits(grid):
    """바닥 줄에서 가로로 이어진 지나갈 수 있는 칸 = 구멍. (시작 열, 너비) 목록."""
    return [(start, size) for is_open, start, size in runs([text in OPEN for text in grid[-1]]) if is_open]


def platform_rows(grid):
    """바닥 줄을 뺀 줄마다 (줄 번호, 막힌 칸 목록, 떠 있는 칸 목록). 떠 있는 칸 = 막혀 있고 바로 아래가 빈 칸."""
    found = []
    for rr in range(len(grid) - 1):
        solid = [text not in OPEN for text in grid[rr]]
        floating = [is_solid and grid[rr + 1][cc] in OPEN for cc, is_solid in enumerate(solid)]
        found.append((rr, solid, floating))
    return found


def platforms(grid):
    """공중 발판: 가로로 이어진 막힌 칸 중 아래가 모두 빈 것. 계단, 파이프, 땅에 얹힌 블록은 빠진다.

    (행, 시작 열, 길이) 목록. generator.add_platforms의 정의와 같다.
    """
    found = []
    for rr, solid, floating in platform_rows(grid):
        for is_solid, start, size in runs(solid):
            if is_solid and all(floating[start:start + size]):
                found.append((rr, start, size))
    return found


def floating_runs(grid):
    """떠 있는 칸이 가로로 이어진 묶음 (행, 시작 열, 길이). 최대 길이 검사에 쓴다.

    일부만 땅에 얹힌 막힌 칸 묶음 안에서도 떠 있는 부분이 최대 길이를 넘으면 안 된다(솔버가 그렇게 막는다).
    """
    return [(rr, start, size) for rr, _, floating in platform_rows(grid)
            for is_floating, start, size in runs(floating) if is_floating]


def platform_gaps(grid):
    """같은 줄의 이웃한 발판 사이 빈 칸 (행, 시작 열, 너비).

    양쪽 끝 칸이 모두 떠 있는 막힌 칸이고 그 사이가 모두 지나갈 수 있는 칸일 때만 센다.
    generate.platform_problems와 같은 정의다. 사이에 파이프나 계단이 끼어 있으면 간격으로 보지 않는다.
    """
    found = []
    for rr, solid, floating in platform_rows(grid):
        for is_solid, start, size in runs(solid):
            if not is_solid and start > 0 and start + size < len(solid) and floating[start - 1] and floating[start + size]:
                found.append((rr, start, size))
    return found


def find_tile(grid, text):
    return next(((rr, cc) for rr, row in enumerate(grid) for cc, one in enumerate(row) if one == text), None)


def safe_start_problems(grid, distance):
    """시작에서 distance칸 안(과 그 왼쪽)의 구멍 칸과 적. [(행, 열, 타일)] 목록. 시작이 없으면 None."""
    start = find_tile(grid, START)
    if start is None:
        return None
    limit = start[1] + distance
    bottom = len(grid) - 1
    return [(rr, cc, text) for rr, row in enumerate(grid) for cc, text in enumerate(row)
            if cc <= limit and ((rr == bottom and text in OPEN) or (rr != bottom and text == 'E'))]


def reachable(grid, moves, max_step=None):
    """시작에서 끝까지 이동 규칙으로 갈 수 있으면 (True, 이동 수), 없으면 (False, None). 시작이나 끝이 없으면 None.

    moves는 platform_moves() 형식. max_step이 있으면 공중에서 공중으로 그보다 높이 차가 큰 이동은 못 쓴다.
    맵 밖으로 나가는 이동은 쓰지 않는다(엔진과 같다).
    """
    start, goal = find_tile(grid, START), find_tile(grid, GOAL)
    if start is None or goal is None:
        return None
    rows, cols = len(grid), len(grid[0])
    sky = rows - SKY_HEIGHT

    def is_open(rr, cc):
        return grid[rr][cc] in OPEN

    def is_in(rr, cc):
        return 0 <= rr < rows and 0 <= cc < cols

    steps = {start: 0}
    queue = deque([start])
    while queue:
        rr, cc = queue.popleft()
        if (rr, cc) == goal:
            return True, steps[goal]
        for (dr, dc), need_open, need_closed in moves:
            if max_step is not None and rr < sky and rr + dr < sky and abs(dr) > max_step:
                continue
            dest = rr + dr, cc + dc
            cells = [dest, *((rr + r, cc + c) for r, c in need_open), *((rr + r, cc + c) for r, c in need_closed)]
            if dest in steps or not all(is_in(*cell) for cell in cells):
                continue
            if (is_open(*dest) and all(is_open(rr + r, cc + c) for r, c in need_open)
                    and not any(is_open(rr + r, cc + c) for r, c in need_closed)):
                steps[dest] = steps[(rr, cc)] + 1
                queue.append(dest)
    return False, None


def pit_widths(gap):
    """구멍 합계가 gap칸일 때 구멍 하나의 (최소, 최대) 너비. app.pit_widths와 같은 식이다(테스트에서 같은지 확인)."""
    high = min(max(3, 2 + gap // 4), 6)
    return high - 2, high


def overlaps(area, rr, start, size):
    """(행, 시작 열, 길이) 묶음이 구역에 걸치는지."""
    return area[0] <= rr < area[2] and start < area[3] and start + size > area[1]
