"""Unity에 배치한 맵이 생성한 맵과 칸마다 같은지 비교하는 자리.

Unity 게임은 아직 설계 중이라, 여기서는 Unity 쪽이 내보낼 파일 형식과 비교 함수만 정해 둔다.
Unity 쪽에서 둘 중 하나로 내보내면 check_maps.py --unity 폴더 로 바로 검사된다.

1. 글자 격자 (.txt 또는 .lvl): 생성기 lvl과 같은 모양. 0행이 맨 위.
2. 칸 목록 (.json):
   {"width": 32, "height": 14, "origin": "bottom",
    "cells": [{"x": 0, "y": 0, "tile": "X"}, {"x": 6, "y": 1, "tile": "{"}, ...]}
   - x는 왼쪽부터, y는 origin이 "bottom"(기본, Unity 좌표처럼 위로 증가)이면 바닥부터, "top"이면 맨 위부터 센다.
   - cells에 없는 칸은 빈 칸 '-'으로 본다.
   - tile은 생성기와 같은 글자다. 프리팹 이름을 쓰려면 "legend": {"Goomba": "E", ...}를 넣는다.
   - 2x2 파이프처럼 여러 칸을 차지하는 프리팹은 차지한 칸마다 <, >, [, ]를 하나씩 적는다.
"""
import json
import os

from measure import read_grid

EXTENSIONS = ('.txt', '.lvl', '.json')


def find_unity_file(folder, stem):
    for end in EXTENSIONS:
        path = os.path.join(folder, stem + end)
        if os.path.exists(path):
            return path
    return None


def read_unity(path):
    """Unity가 내보낸 파일 -> 글자 격자(0행이 맨 위)."""
    if not path.lower().endswith('.json'):
        return read_grid(path)
    with open(path, encoding='utf-8-sig') as f:
        data = json.load(f)
    width, height = int(data['width']), int(data['height'])
    legend = data.get('legend') or {}
    from_top = data.get('origin', 'bottom') == 'top'
    grid = [['-'] * width for _ in range(height)]
    for cell in data['cells']:
        x, y = int(cell['x']), int(cell['y'])
        row = y if from_top else height - 1 - y
        if not (0 <= x < width and 0 <= row < height):
            raise ValueError('맵 밖의 칸: x=%d, y=%d' % (x, y))
        text = legend.get(cell['tile'], cell['tile'])
        if len(text) != 1:
            raise ValueError('타일은 글자 하나여야 합니다: %r' % cell['tile'])
        grid[row][x] = text
    return [''.join(row) for row in grid]


def compare_grids(expected, actual):
    """칸 일치 결과. 크기가 다르면 겹치는 칸만 비교하고, 겹치지 않는 칸은 모두 불일치로 센다.

    {'cells': 생성 맵의 칸 수, 'matched': 같은 칸 수, 'rate': 일치율(0~1), 'same_size': 크기가 같은지,
     'mismatches': [(행, 열, 생성 맵 타일, Unity 타일)]}
    """
    rows, cols = len(expected), len(expected[0])
    mismatches = []
    for rr in range(rows):
        for cc in range(cols):
            want = expected[rr][cc]
            got = actual[rr][cc] if rr < len(actual) and cc < len(actual[rr]) else ''
            if want != got:
                mismatches.append((rr, cc, want, got or '(없음)'))
    cells = rows * cols
    same_size = len(actual) == rows and all(len(row) == cols for row in actual)
    return {'cells': cells, 'matched': cells - len(mismatches), 'rate': (cells - len(mismatches)) / cells,
            'same_size': same_size, 'mismatches': mismatches}
