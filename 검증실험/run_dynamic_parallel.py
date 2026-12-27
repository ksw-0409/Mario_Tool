"""동적 검증을 나눠서 동시에 돌린다. run_dynamic.sh와 같은 조건(에이전트 4개, 3회, 60초)이고 결과 폴더와 CSV 형식도 같다.

    ..\\sturgeon_검사기\\.venv\\Scripts\\python run_dynamic_parallel.py <세트이름>=<맵 폴더> [...]

- trond, andy, michal은 시간 예산을 쓰지 않아 동시에 돌려도 결과가 같다. 먼저 한꺼번에 끝낸다.
- robin(A*)은 매 틱 40ms 안에서 탐색하므로 컴퓨터가 바쁘면 결과가 달라진다. 다른 작업이 끝난 뒤, 성능 코어를 2개씩 나눠 준
  4개만 동시에 돌린다. 영향이 없는지는 이미 잰 맵을 같이 넣어 예전 값과 비교해 확인한다.
- 난이도 폴더(L1~L6)는 폴더마다 나눠 돌린 뒤 하나로 합친다. 나눈 결과는 parts\\에 남는다.
"""
import csv
import os
import queue
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
MARIO = os.path.join(os.path.dirname(HERE), 'MarioAI')
FAST = ['trondEllingsen', 'andySloane', 'michal']
ROBIN = 'robinBaumgarten'
ORDER = [ROBIN] + FAST
SLOTS = ['F', 'F0', 'F00', 'F000']    # 성능 코어 2개(논리 4개)씩. i9-13900HX는 논리 0~15가 성능 코어


def play(levels, agent, out, mask=None):
    command = ['java', '-cp', 'out', 'experiment.ExperimentRunner', '--levels', levels, '--agents', agent, '--trials', '3', '--out', out]
    if mask:
        command = ['cmd', '/c', 'start', '', '/b', '/wait', '/affinity', mask] + command
    began = time.time()
    subprocess.run(command, cwd=MARIO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    if not os.path.exists(os.path.join(out, 'results_detail.csv')):
        raise RuntimeError('결과가 없음: ' + out)
    print('%s %-16s %4d초  %s' % (time.strftime('%H:%M:%S'), agent, time.time() - began, os.path.relpath(levels, HERE)), flush=True)


def read(path):
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def merge(out, parts):
    rows = []
    for _, folder in parts:
        rows += read(os.path.join(folder, 'results_detail.csv'))
    rows.sort(key=lambda r: (r['난이도'], r['레벨ID'], ORDER.index(r['에이전트ID']), int(r['시도'])))
    with open(os.path.join(out, 'results_detail.csv'), 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    groups = {}
    for keys in (lambda r: (r['레벨ID'], r['난이도'], r['에이전트ID']), lambda r: ('전체', r['난이도'], r['에이전트ID']),
                 lambda r: ('전체', '전체', r['에이전트ID'])):
        for row in rows:
            groups.setdefault(keys(row), []).append(row)
    with open(os.path.join(out, 'results_summary.csv'), 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['레벨ID', '난이도', '에이전트ID', '시도횟수', '성공횟수', '성공률', '평균완료율', '평균클리어시간(초)', '평균점프횟수'])
        for key, lines in groups.items():
            wins = [r for r in lines if r['성공여부'] == 'true']
            writer.writerow([*key, len(lines), len(wins), len(wins) / len(lines), statistics.mean(float(r['완료율']) for r in lines),
                             statistics.mean(float(r['클리어시간(초)']) for r in wins) if wins else '',
                             statistics.mean(int(r['점프횟수']) for r in wins) if wins else ''])
    subprocess.run(['java', '-cp', 'out', 'experiment.ResultGraphWriter', os.path.join(out, 'results_detail.csv')], cwd=MARIO,
                   stdout=subprocess.DEVNULL, check=True)
    return rows


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    stamp = time.strftime('%Y%m%d-%H%M%S')
    sets = []
    for arg in sys.argv[1:]:
        name, levels = arg.split('=', 1)
        levels = os.path.abspath(levels)
        out = os.path.join(MARIO, 'experiments', stamp + '_' + name)
        os.makedirs(os.path.join(out, 'parts'))
        tiers = [os.path.join(levels, sub) for sub in sorted(os.listdir(levels)) if os.path.isdir(os.path.join(levels, sub))] or [levels]
        sets.append((out, [(tier, agent, os.path.join(out, 'parts', os.path.basename(tier) + '_' + agent)) for tier in tiers for agent in ORDER]))
    jobs = [job for _, parts in sets for job in parts]
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(lambda job: play(*job), [job for job in jobs if job[1] in FAST]))
    slots = queue.Queue()
    for mask in SLOTS:
        slots.put(mask)

    def robin(job):
        mask = slots.get()
        try:
            play(*job, mask)
        finally:
            slots.put(mask)
    with ThreadPoolExecutor(len(SLOTS)) as pool:
        list(pool.map(robin, [job for job in jobs if job[1] == ROBIN]))
    for out, parts in sets:
        rows = merge(out, [(tier, folder) for tier, _, folder in parts])
        wins = sum(r['성공여부'] == 'true' for r in rows)
        print('%s: %d/%d' % (out, wins, len(rows)), flush=True)


if __name__ == '__main__':
    main()
