"""실험(실행)마다 따로 폴더를 만들어, 새로 돌린 결과가 이전 실험 파일을 덮어쓰거나 섞이지 않게 한다.

make_maps.py는 maps\\<시각>[_이름]\\에, check_maps.py는 results\\<시각>[_이름]\\에 쓴다.
--out으로 폴더를 직접 고르면, 그 폴더에 파일이 이미 있을 때는 멈춘다. --overwrite를 주면 이 도구가 쓴 파일만 지우고 다시 쓴다.
"""
import csv
import datetime
import glob
import os
import sys


def stamp():
    return datetime.datetime.now().strftime('%Y%m%d-%H%M%S')


def new_folder(base, name=None):
    """base 아래에 '<시각>[_이름]' 폴더 경로를 정한다. 같은 이름이 있으면 -2, -3을 붙인다."""
    label = stamp() + ('_' + safe(name) if name else '')
    path = os.path.join(base, label)
    count = 2
    while os.path.exists(path):
        path = os.path.join(base, '%s-%d' % (label, count))
        count += 1
    return path


def safe(name):
    return ''.join('_' if ch in '\\/:*?"<>| ' else ch for ch in name.strip())


def prepare(out, overwrite, patterns):
    """out 폴더를 쓸 준비를 한다. patterns: 이 도구가 쓰는 파일 이름(와일드카드). 다른 파일은 건드리지 않는다."""
    mine = sorted({path for pattern in patterns for path in glob.glob(os.path.join(out, pattern))})
    if mine and not overwrite:
        sys.exit('이미 결과가 있는 폴더입니다: %s\n'
                 '이전 실험을 지키려면 --out을 빼거나(새 폴더를 자동으로 만듦) 다른 폴더를 주세요. '
                 '정말 덮어쓰려면 --overwrite를 붙입니다.' % os.path.abspath(out))
    for path in mine:    # 덮어쓸 때도 지난번 파일이 남아 섞이지 않게 먼저 지운다(예: 이번엔 안 그린 그래프)
        os.remove(path)
    os.makedirs(out, exist_ok=True)


def append_index(index_path, row):
    """여러 실험을 한눈에 비교하는 목록(results\\runs.csv)에 한 줄 더한다."""
    rows = []
    if os.path.exists(index_path):
        with open(index_path, encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != list(row):    # 열이 바뀌었으면 예전 목록을 남기고 새로 시작한다
                f.close()
                os.replace(index_path, index_path[:-4] + '_old_%s.csv' % stamp())
            else:
                rows = [one for one in reader if one['folder'] != row['folder']]    # --overwrite로 다시 쓴 실험은 한 줄만
    with open(index_path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(row))
        writer.writeheader()
        writer.writerows(rows + [row])
