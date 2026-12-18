"""정적 검증 도구 테스트. 생성기와 비교하므로 생성기 저장소의 파이썬으로 실행한다: ..\\..\\ai_sturgeon\\.venv\\Scripts\\python test_static_eval.py"""
import json
import os
import random
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import repo  # noqa: E402

ROOT = repo.use_repo()

import app  # noqa: E402
import measure as m  # noqa: E402
from check_maps import check_map  # noqa: E402
from generate import platform_problems  # noqa: E402
from sturgeon_core.common import GOAL_TEXT, OPEN_TEXTS, START_TEXT, read_level  # noqa: E402
from sturgeon_core.generator import SKY_HEIGHT  # noqa: E402
from sturgeon_core.moves import JUMP_ARCS, platform_moves  # noqa: E402
from unity import compare_grids, read_unity  # noqa: E402

MOVES = platform_moves()

# 6행 20열. 0행이 맨 위
GRID = [
    '--------------------',
    '---SSS---QS----SS---',    # 발판 3칸, 2칸, 2칸. 간격 3, 4
    '--------------------',
    '-E----------<>---}--',
    '{-----XX----[]---X--',
    'XXXXX--XXXXXXX---XXX',    # 구멍 2칸, 3칸
]


def result(found, check):
    return next(one for one in found if one['check'] == check)


class MeasureTest(unittest.TestCase):
    def test_same_definitions_as_engine(self):
        """타일 기호와 상수가 엔진과 같아야 따로 잰 값이 의미가 있다."""
        self.assertEqual(m.OPEN, OPEN_TEXTS + START_TEXT + GOAL_TEXT)
        self.assertEqual(m.COUNT_TILES, app.CONTROLS)
        self.assertEqual((m.ENDS, m.SKY_HEIGHT), (app.ENDS, SKY_HEIGHT))
        for gap in range(0, 30):
            self.assertEqual(m.pit_widths(gap), app.pit_widths(gap))
        self.assertEqual(m.JUMP_ARCS, JUMP_ARCS)
        self.assertEqual(m.platform_moves(), platform_moves())

    def test_counts(self):
        self.assertEqual(m.count_tiles(GRID, 'item'), 1)
        self.assertEqual(m.count_tiles(GRID, 'brick'), 6)
        self.assertEqual(m.count_tiles(GRID, 'pipe'), 1)
        self.assertEqual(m.count_tiles(GRID, 'enemy'), 1)
        self.assertEqual(m.count_tiles(GRID, 'gap'), 5)
        self.assertEqual(m.count_tiles(GRID, 'block'), 2)    # 오른쪽 끝 4칸 안의 깃발 받침은 세지 않는다
        self.assertEqual(m.count_tiles(GRID, 'brick', m.section_to_area([1, 8], 6, 20)), 3)

    def test_pits_and_platforms(self):
        self.assertEqual(m.pits(GRID), [(5, 2), (14, 3)])
        self.assertEqual(m.platforms(GRID), [(1, 3, 3), (1, 9, 2), (1, 15, 2)])
        self.assertEqual(m.platform_gaps(GRID), [(1, 6, 3), (1, 11, 4)])
        # 계단(땅에 얹힌 블록)과 파이프는 발판이 아니다
        self.assertFalse([one for one in m.platforms(GRID) if one[0] >= 3])

    def test_partly_supported_run(self):
        """일부만 땅에 얹힌 막힌 칸 묶음은 발판이 아니지만, 떠 있는 부분은 최대 길이 검사를 받는다."""
        grid = ['------', '-SSSS-', '-X----', 'XXXXXX']
        self.assertEqual(m.platforms(grid), [])
        self.assertEqual(m.floating_runs(grid), [(1, 2, 3)])

    def test_safe_start_and_reach(self):
        self.assertEqual(m.safe_start_problems(GRID, 3), [(3, 1, 'E')])
        self.assertEqual(m.safe_start_problems(GRID, 5), [(3, 1, 'E'), (5, 5, '-')])
        ok, steps = m.reachable(GRID, MOVES)
        self.assertTrue(ok)
        walled = [row[:8] + 'X' + row[9:] if rr < 5 else row for rr, row in enumerate(GRID)]
        self.assertEqual(m.reachable(walled, MOVES), (False, None))

    def test_same_as_platform_problems(self):
        """발판 최소 길이와 간격 위반 수가 generate.platform_problems(앱이 쓰는 검사기)와 같아야 한다. 무작위 맵 300장."""
        rng = random.Random(7)
        for _ in range(300):
            rows, cols = rng.randint(4, 9), rng.randint(8, 30)
            grid = [''.join(rng.choice('----XSE') for _ in range(cols)) for _ in range(rows - 1)] + ['X' * cols]
            low, high, near, far = rng.randint(1, 5), rng.choice([None, 2, 3, 5]), rng.randint(1, 5), rng.choice([None, 3, 6])
            plats, spaces = m.platforms(grid), m.platform_gaps(grid)
            sizes = sum(size < low or (high is not None and size > high) for _, _, size in plats)
            gaps = sum(size < near or bool(far and size > far) for _, _, size in spaces)
            self.assertEqual((sizes, gaps), platform_problems(grid, low, high, near, far), '\n'.join(grid))


class CheckTest(unittest.TestCase):
    def test_all_pass(self):
        params = {'cols': 20, 'item': 1, 'brick': 6, 'enemy': 1, 'gap': 5, 'pipe': 1, 'block': 2,
                  'platformMin': 2, 'platformMax': 3, 'platformGap': 3, 'platformGapMax': 4, 'safeStart': 3}
        found = check_map(GRID, dict(params, safeStart=0), MOVES)
        failed = [one for one in found if not one['passed']]
        self.assertEqual(failed, [])
        self.assertEqual({one['check'] for one in found} - {'safe_start'},
                         {'width', 'item', 'brick', 'enemy', 'gap', 'pipe', 'block', 'pit_width', 'platform_max', 'reachable',
                          'platform_min', 'platform_gap_min', 'platform_gap_max'})

    def test_failures(self):
        found = check_map(GRID, {'item': 3, 'enemy': 0, 'platformMin': 3, 'platformGapMax': 3, 'safeStart': 3}, MOVES)
        self.assertEqual(result(found, 'item')['detail'], '차이 -2')
        self.assertFalse(result(found, 'item')['passed'])
        self.assertIn('+2까지 허용', result(found, 'enemy')['detail'])    # 0을 원했는데 1: 앱의 완화 재시도로 보인다
        self.assertFalse(result(found, 'enemy')['passed'])
        self.assertEqual((result(found, 'platform_min')['n'], result(found, 'platform_min')['violations']), (3, 2))
        self.assertEqual(result(found, 'platform_gap_max')['violations'], 1)
        self.assertFalse(result(found, 'safe_start')['passed'])

    def test_auto_values_not_checked(self):
        found = check_map(GRID, {'item': None, 'platformMin': 0, 'platformMax': 0}, MOVES)
        self.assertEqual([one['check'] for one in found], ['reachable'])

    def test_generated_map(self):
        """편집기와 같은 경로로 만든 맵은 하드 제약을 모두 지켜야 한다."""
        texts = [''.join(row) for row in read_level(os.path.join(ROOT, 'samples', 'mario-1-1-clean.lvl'))]
        params = {'cols': 32, 'item': 4, 'enemy': 4, 'gap': 9, 'brick': 11, 'platformMin': 2, 'platformMax': 4,
                  'platformGap': 2, 'platformGapMax': 6, 'safeStart': 5}
        from make_maps import request
        tiles = app.make_map(request(params, 1, texts))['tiles']
        found = check_map(tiles, params, MOVES)
        self.assertEqual([one for one in found if one['kind'] == 'hard' and not one['passed']], [])


class UnityTest(unittest.TestCase):
    def test_compare(self):
        same = compare_grids(GRID, list(GRID))
        self.assertEqual((same['rate'], same['mismatches']), (1.0, []))
        moved = list(GRID)
        moved[3] = moved[3].replace('E', '-')
        diff = compare_grids(GRID, moved[:-1])
        self.assertEqual(diff['matched'], 120 - 1 - 20)
        self.assertFalse(diff['same_size'])
        self.assertIn((3, 1, 'E', '-'), diff['mismatches'])

    def test_read_json_bottom_origin(self):
        cells = [{'x': cc, 'y': len(GRID) - 1 - rr, 'tile': text} for rr, row in enumerate(GRID) for cc, text in enumerate(row) if text != '-']
        for cell in cells:
            if cell['tile'] == 'E':
                cell['tile'] = 'Goomba'    # 프리팹 이름을 legend로 글자에 맞춘다
        data = {'width': 20, 'height': 6, 'cells': cells, 'legend': {'Goomba': 'E'}}
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'map.json')
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f)
            self.assertEqual(read_unity(path), GRID)


if __name__ == '__main__':
    unittest.main()
