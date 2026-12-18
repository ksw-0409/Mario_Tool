"""검사할 맵을 편집기와 같은 경로(app.make_map)로 한꺼번에 만든다. 맵마다 설정값을 <이름>.params.json에 남긴다.

생성기를 부르므로 생성기 저장소의 파이썬(clingo가 설치된 .venv)으로 실행한다. 이 폴더에서:
    ..\\..\\ai_sturgeon\\.venv\\Scripts\\python make_maps.py                  # 아래 묶음 전부 × 난수 번호 1~5
    ..\\..\\ai_sturgeon\\.venv\\Scripts\\python make_maps.py --seeds 1 2 3 --groups L3 L4 --name L3L4
    ..\\..\\ai_sturgeon\\.venv\\Scripts\\python make_maps.py --repo D:\\다른곳\\ai_sturgeon

맵은 실행할 때마다 새 폴더 maps\\<시각>[_이름]\\에 쓴다. 이전 실험의 맵과 섞이면, 이번에 실패한 맵 자리에
지난번 맵이 남아 그대로 검사되는 일이 생기기 때문이다. --out으로 맵이 있는 폴더를 주면 멈추고, --overwrite면 지우고 쓴다.

묶음의 값은 ai_prompt.md의 난이도 표(1~6단계)와 "두루뭉술한 말 풀기" 표에서 가져왔다(2026-12-18 기준).
AI 챗이 이 값을 set으로 보내면 편집기가 만드는 맵과 같은 요청이다. 그림은 입히지 않는다(글자 맵만 검사하므로).
"""
import argparse
import csv
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import repo  # noqa: E402
import runs  # noqa: E402

PLATFORM_KEYS = {'platformMin': 'min', 'platformMax': 'max', 'platformGap': 'gap', 'platformGapMax': 'far', 'maxStep': 'step'}
COUNT_KEYS = ('item', 'enemy', 'gap', 'brick', 'pipe', 'block')

# 이름 -> ai.py 파라미터. 적지 않은 타일 수는 자동(null)이다
GROUPS = {
    'L1': {'label': '1 아주 쉬움', 'cols': 32, 'item': 8, 'enemy': 0, 'gap': 0, 'brick': 16,
           'platformMin': 5, 'platformMax': 0, 'platformGap': 0, 'platformGapMax': 3, 'safeStart': 8},
    'L2': {'label': '2 쉬움', 'cols': 32, 'item': 6, 'enemy': 2, 'gap': 4, 'brick': 14,
           'platformMin': 3, 'platformMax': 6, 'platformGap': 0, 'platformGapMax': 4, 'safeStart': 6},
    'L3': {'label': '3 보통', 'cols': 32, 'item': 4, 'enemy': 4, 'gap': 9, 'brick': 11,
           'platformMin': 2, 'platformMax': 4, 'platformGap': 2, 'platformGapMax': 6, 'safeStart': 5},
    'L4': {'label': '4 어려움', 'cols': 36, 'item': 2, 'enemy': 6, 'gap': 12, 'brick': 9,
           'platformMin': 0, 'platformMax': 3, 'platformGap': 4, 'platformGapMax': 0, 'safeStart': 4},
    'L5': {'label': '5 아주 어려움', 'cols': 44, 'item': 1, 'enemy': 8, 'gap': 16, 'brick': 9,
           'platformMin': 0, 'platformMax': 2, 'platformGap': 5, 'platformGapMax': 0, 'safeStart': 2},
    'L6': {'label': '6 한계', 'cols': 60, 'item': 0, 'enemy': 10, 'gap': 20, 'brick': 10,
           'platformMin': 0, 'platformMax': 2, 'platformGap': 6, 'platformGapMax': 0, 'safeStart': 2},
    'P1': {'label': '발판 크고 촘촘', 'cols': 32, 'brick': 16,
           'platformMin': 5, 'platformMax': 0, 'platformGap': 0, 'platformGapMax': 3, 'safeStart': 5},
    'P2': {'label': '발판 작고 띄엄띄엄', 'cols': 32, 'brick': 8,
           'platformMin': 0, 'platformMax': 2, 'platformGap': 6, 'platformGapMax': 0, 'safeStart': 5},
}


def request(params, seed, texts):
    """ai.py 파라미터 -> 편집기가 /api/generate로 보내는 요청 (web/index.html과 같은 모양)."""
    return {'sample': {'texts': texts}, 'cols': params['cols'], 'seed': seed, 'keepHeight': params.get('keepHeight', True),
            'safeStart': params.get('safeStart', 5),
            'counts': {name: params[name] for name in COUNT_KEYS if params.get(name) is not None},
            'platform': {key: params.get(name) or 0 for name, key in PLATFORM_KEYS.items()}}


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='검사할 맵을 편집기와 같은 방법으로 만든다.')
    ap.add_argument('--groups', nargs='+', default=list(GROUPS), choices=list(GROUPS))
    ap.add_argument('--seeds', type=int, nargs='+', default=[1, 2, 3, 4, 5])
    ap.add_argument('--repo', default=repo.REPO, help='맵 생성기 저장소(ai_sturgeon) 폴더')
    ap.add_argument('--sample', help='학습할 샘플 lvl. 없으면 저장소의 samples/mario-1-1-clean.lvl')
    ap.add_argument('--out', help='맵 폴더. 없으면 maps\\<시각>[_이름]\\를 새로 만든다')
    ap.add_argument('--name', help='새 맵 폴더 이름 뒤에 붙일 말')
    ap.add_argument('--overwrite', action='store_true', help='--out 폴더에 맵이 있어도 지우고 다시 쓴다')
    args = ap.parse_args()

    root = repo.use_repo(args.repo)
    import app
    from sturgeon_core.common import read_level
    args.sample = args.sample or os.path.join(root, 'samples', 'mario-1-1-clean.lvl')
    texts = [''.join(row) for row in read_level(args.sample)]
    args.out = args.out or runs.new_folder(os.path.join(HERE, 'maps'), args.name)
    runs.prepare(args.out, args.overwrite, ('*.lvl', '*.txt', '*.params.json', 'make_log.csv'))
    print('맵 폴더: ' + os.path.abspath(args.out))
    log = []
    for key in args.groups:
        params = GROUPS[key]
        for seed in args.seeds:
            stem = '%s-s%d' % (key, seed)
            began = time.time()
            try:
                result, error = app.make_map(request(params, seed, texts)), ''
            except (RuntimeError, TimeoutError) as err:
                result, error = None, str(err) or '시간 초과'
            seconds = round(time.time() - began, 1)
            status = 'ok' if result else ('실패: ' + (error or '조건을 모두 만족하는 맵이 없음'))
            print('%-6s %5.1f초 %s' % (stem, seconds, status))
            log.append({'map': stem, 'group': params['label'], 'seed': seed, 'seconds': seconds, 'status': status,
                        'app_platform_problems': ' '.join(map(str, result['platformProblems'])) if result else ''})
            if not result:
                continue
            with open(os.path.join(args.out, stem + '.lvl'), 'w', encoding='utf-8', newline='\n') as f:
                f.write('\n'.join(result['tiles']) + '\n')
            saved = {'group': params['label'], 'seed': seed, 'sample': os.path.basename(args.sample), 'keepHeight': True,
                     **{name: params.get(name) for name in ('cols', *COUNT_KEYS, *PLATFORM_KEYS, 'safeStart')}}
            with open(os.path.join(args.out, stem + '.params.json'), 'w', encoding='utf-8') as f:
                json.dump(saved, f, ensure_ascii=False, indent=1)
    with open(os.path.join(args.out, 'make_log.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(log[0]))
        writer.writeheader()
        writer.writerows(log)
    done = [one for one in log if one['status'] == 'ok']
    print('성공 %d/%d, 평균 %.1f초' % (len(done), len(log), sum(one['seconds'] for one in done) / max(1, len(done))))
    print('검사: python check_maps.py "%s"' % os.path.relpath(args.out, HERE))


if __name__ == '__main__':
    main()
