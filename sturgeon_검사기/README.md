# Sturgeon 맵 정적 검증기

완성된 맵 파일(lvl/txt)만 읽고 적·아이템·블록 수, 구멍 너비, 발판 길이와 간격을 다시 세어 생성할 때 정한 파라미터와 비교한다.
솔버의 답이나 경로는 쓰지 않는다. 엔진과 같은 정의를 따로 구현해서, 엔진이 지켰다고 한 것을 결과물로 확인하는 것이 목적이다.

| 목표 | 재는 방법 |
|---|---|
| 하드 제약 일치 100% | 검사(맵 × 항목)마다 설정과 똑같으면 통과. 통과한 검사 수 / 전체 검사 수 |
| 소프트 제약 위반 10% 이하 | 발판 하나, 간격 하나마다 설정 범위를 벗어나면 위반. 위반 수 / 검사한 발판·간격 수 |
| Unity 배치 후 칸 일치 100% | Unity가 내보낸 격자와 칸마다 비교. 같은 칸 수 / 전체 칸 수 (`unity.py`, 아래 참고) |

## 폴더

| 파일 | 역할 | 필요한 것 |
|---|---|---|
| `check_maps.py` | 검사, CSV·그래프·보고서 출력 | 파이썬 3.8 이상만. 생성기 저장소 없이 돈다 |
| `measure.py` | 맵에서 타일 수, 구멍, 발판, 간격, 도달 가능성 재기 | 〃 |
| `charts.py` | report.html. 그래프는 matplotlib가 있으면 `charts_png.py`(PNG), 없으면 SVG로 직접 그림 | 〃 |
| `charts_png.py` | matplotlib PNG 그래프 | 이 폴더의 `.venv`(matplotlib) |
| `runs.py` | 실행마다 새 결과 폴더 만들기, 덮어쓰기 막기, `results\runs.csv` 목록 | |
| `unity.py` | Unity 배치 결과와 칸 비교 | 〃 |
| `make_maps.py` | 검사할 맵을 편집기와 같은 경로(`app.make_map`)로 만들기 | 생성기 저장소와 그 `.venv` |
| `test_static_eval.py` | 이 도구의 테스트. 생성기와 정의가 같은지도 확인 | 〃 |
| `repo.py` | 생성기 저장소 위치. 이 폴더에서 위로 올라가며 처음 만나는 `ai_sturgeon`(지금은 `C:\Myproject\ai_sturgeon`). 바꾸려면 `--repo` 또는 환경 변수 `STURGEON_REPO` | |
| `maps/<시각>[_이름]/` | `make_maps.py`가 실행마다 만든 맵과 설정 | |
| `maps/이전실험_20261218/` | 엔진을 고치기 전(2026-12-18) 맵 모음. 안의 README 참고 | |
| `results/<시각>[_이름]/` | `check_maps.py`가 실행마다 쓴 검사 결과 | |
| `results/runs.csv` | 지금까지 돌린 검사 목록(폴더, 입력, 하드 일치율, 소프트 위반율) | |

## 실행 (이 폴더에서)

```
..\..\ai_sturgeon\.venv\Scripts\python make_maps.py --name 기본40장       # 맵 만들기 (8묶음 × 난수 5개 = 40장) -> maps\<시각>_기본40장\
.venv\Scripts\python check_maps.py maps\<시각>_기본40장 --name 기본40장   # 검사 -> results\<시각>_기본40장\
..\..\ai_sturgeon\.venv\Scripts\python test_static_eval.py             # 이 도구의 테스트 (몇 초)
```

`make_maps.py`는 끝에 검사 명령을 그대로 찍어 준다. `check_maps.py`는 어느 파이썬으로 돌려도 되고, 그래프를 PNG로 받으려면 matplotlib가 있는 이 폴더의 `.venv`로 돌린다(없으면 SVG). 처음 한 번 설치:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

편집기에서 "lvl 저장"으로 받은 맵은 설정을 JSON으로 적어 함께 넘긴다.

```
.venv\Scripts\python check_maps.py map-3.lvl --params 설정.json --name map-3
```

## 새 실험을 돌리면 (이전 결과는 그대로 남음)

실행할 때마다 새 폴더를 만들어 쓰므로 이전 실험의 맵과 결과는 덮어써지지 않는다.

- `make_maps.py` → `maps\<시각>[_이름]\`, `check_maps.py` → `results\<시각>[_이름]\`. 시각은 `20261218-203015` 꼴, `--name`은 뒤에 붙는 말.
- 각 결과 폴더에 `run.json`(실행 시각, 명령, 입력 폴더, 설정 파일, 요약)이 남고, `results\runs.csv`에 한 줄씩 쌓여 실험끼리 비교할 수 있다.
- `--out`으로 이미 파일이 있는 폴더를 주면 아무것도 쓰지 않고 멈춘다. `--overwrite`를 붙이면 그 폴더에서 이 도구가 쓴 파일(csv, json, png, svg, html / 맵이면 lvl, txt, params.json, make_log.csv)만 지우고 다시 쓴다. 지난번 파일이 섞여 남지 않게 먼저 지운다.
- `check_maps.py maps`처럼 실험 폴더들을 담은 상위 폴더를 주면 섞어 검사하지 않고, 어느 실험을 검사할지 고르라고 알려 준다.

예전 방식(한 폴더에 계속 쓰기)에서 생기던 문제: `make_maps.py`가 같은 이름의 맵만 덮어써서, 이번에 실패한 맵이나 `--groups`로 빠진 묶음의 자리에 지난번 맵이 남아 함께 검사됐다. 결과 폴더도 csv는 덮어써지지만 이번에 안 만든 파일(예: `--unity` 없이 돌렸을 때의 `unity_mismatches.csv`)은 지난번 것이 남았다.

## 설정 파일

맵 `이름.lvl`(또는 `.txt`) 옆의 `이름.params.json`. 이름은 `ai.py`의 파라미터와 같다. `null`(자동)이나 0(끔)인 항목은 비교하지 않고 잰 값만 남긴다.

```json
{"group": "3 보통", "seed": 1, "cols": 32, "item": 4, "enemy": 4, "gap": 9, "brick": 11, "pipe": null, "block": null,
 "platformMin": 2, "platformMax": 4, "platformGap": 2, "platformGapMax": 6, "maxStep": 0, "safeStart": 5,
 "section": null, "locks": []}
```

`section`이 있으면 타일 수를 그 구역 안에서 센다. `locks`가 있으면 발판·구멍 너비·안전 구역 검사는 잠그지 않은 칸에 걸친 것만 본다(앱과 같다).

## 검사 항목

| 검사 | 종류 | 정의 |
|---|---|---|
| 맵 길이 | 하드 | 열 수 = `cols` |
| 아이템·적·벽돌·파이프 수 | 하드 | `Q?`, `E`, `S`, `<`(파이프 하나) 개수 = 설정 |
| 쌓인 땅 수 | 하드 | 바닥 줄을 뺀 `X`. 바닥 바로 위 줄의 오른쪽 끝 4칸(끝 깃발 받침)은 빼고 센다 |
| 구멍 칸 합계 | 하드 | 맨 아래 줄의 `-` 개수 = `gap` |
| 구멍 너비 | 하드 | 맨 아래 줄에서 이어진 빈 칸 하나하나가 `pit_widths(gap)` 범위 안 (gap 9 → 2~4칸) |
| 발판 최대 길이 | 하드 | 아래가 빈 막힌 칸이 가로로 `platformMax`칸보다 길게 이어지지 않음 |
| 시작 안전 구역 | 하드 | 시작 `{`에서 `safeStart`칸 안(과 왼쪽)에 구멍과 적이 없음 |
| 클리어 가능 | 하드 | `sturgeon_core/moves.py`의 이동 규칙으로 `{`에서 `}`까지 넓이 우선 탐색. `maxStep`이 있으면 그 높이 차 제한도 적용 |
| 발판 최소 길이 | 소프트 | 공중 발판(아래가 모두 빈 막힌 칸 묶음) 하나하나가 `platformMin`칸 이상 |
| 발판 최소·최대 간격 | 소프트 | 같은 줄 이웃 발판 사이 빈 칸이 `platformGap` 이상, `platformGapMax` 이하. 양쪽 끝이 모두 공중 발판일 때만 센다 |

- 이동 규칙(점프 궤적)은 생성기의 `sturgeon_core/moves.py`에서 옮겨 왔다. 게임의 점프를 바꾸면 `measure.JUMP_ARCS`도 함께 고친다(테스트가 다르면 실패한다).
- 발판 정의는 `generator.add_platforms`, 간격 정의는 `generate.platform_problems`와 같다. 무작위 맵 300장으로 `platform_problems`와 위반 수가 같은지 테스트한다.
- 하드 개수가 설정보다 1~2개 많으면 `detail`에 "앱이 +2까지 허용해 다시 푼 결과로 보임"이라고 적는다. `app.make_map`은 정확한 수로 못 풀면 2개 더 나오는 것을 허용해 다시 풀기 때문이다. 이 경우도 불일치로 센다.

## 결과 파일

| 파일 | 내용 |
|---|---|
| `checks.csv` | 맵 × 검사 한 줄씩: 설정, 잰 값, 검사 수, 위반 수, 통과, 어긋난 위치 |
| `maps.csv` | 맵마다 설정과 잰 값(타일 수, 구멍 너비 목록, 발판 수·평균 길이, 간격 평균, 경로 이동 수) |
| `summary.csv` | 검사 항목별 일치율·위반율과 목표 달성 여부 |
| `groups.csv` | 묶음(난이도 단계 등)별 하드 일치율과 소프트 위반율 |
| `total.json` | 전체 하드 일치율, 소프트 위반율, 목표 달성 여부 |
| `hard_match.png`, `soft_violation.png`, `groups.png`, `counts.png`, `platform_spread.png` | 그래프 (matplotlib가 없으면 같은 이름의 `.svg`) |
| `report.html` | 그래프와 표를 모은 보고서. 브라우저로 연다 |
| `run.json` | 이 실행의 시각, 명령, 입력, 요약, 알림 |
| `paper/fig1~fig4.pdf`, `.png` | 논문용 그림(아래). PDF는 벡터라 논문 편집기에 그대로 넣는다. PNG는 600dpi |
| `paper/captions.md` | 그림 설명 초안. 이번 결과의 숫자로 채움 |

CSV는 엑셀에서 한글이 깨지지 않게 UTF-8 BOM으로 쓴다. 그래프는 matplotlib로 200dpi PNG를 그리고, matplotlib가 없으면 SVG를 직접 쓴다. PNG 글꼴은 Pretendard(설치돼 있거나 이 폴더의 `fonts\`에 있으면), 없으면 맑은 고딕이다. 색은 뜻이 있을 때만 쓴다: 목표 달성 초록, 목표 미달·범위 밖 빨강(항상 '미달' 글자와 함께), 설정과 비교하는 점 파랑, 허용 범위 옅은 파랑.

## 논문용 그림 (`charts_paper.py`)

보고서 그림과 따로, 결과 폴더의 `paper\`에 논문 양식 그림을 쓴다. 그림 안에는 제목·설명을 넣지 않고(그림 설명은 `captions.md` 초안을 다듬어 논문에 쓴다) 패널을 (a), (b)로만 나눈다.

| 그림 | 내용 |
|---|---|
| `fig1_constraint_rates` | (a) 하드 제약 항목별 일치율, (b) 소프트 제약 항목별 위반율 |
| `fig2_groups` | 묶음별 (a) 하드 일치율, (b) 소프트 위반율 |
| `fig3_counts` | 타일 개수 설정값 대 측정값 (항목마다 한 칸) |
| `fig4_platform_spread` | 묶음별 (a) 발판 길이, (b) 발판 간격 분포와 허용 범위 |

- 2단 논문 전체 폭 7.0인치, 글씨 8pt. 원래 크기로 넣으면 본문 글씨와 비슷하다. 1단에 넣을 때는 `charts_paper.WIDTH`를 3.5로 바꾼다.
- 컬러: 값은 파랑(#4C72B0), 허용 범위는 옅은 파랑, 목표 미달·범위 밖은 빨강(#C44E52). 흑백 인쇄에서도 구분되게 목표 미달 막대는 빗금, 범위 밖 값은 X 모양을 함께 쓴다. 점선은 목표. 흑백 학회지면 `charts_paper.GRAYSCALE = True`.
- 마리오 에이전트 쪽 그림(`MarioAI/experiments`)과 한 논문에 들어가므로 양식을 맞췄다: 맑은 고딕, 같은 파랑·빨강, 검은 테두리 막대, 옅은 점선 보조선, 축선은 왼쪽·아래만, 범례는 오른쪽 위 한 줄, 막대 위 숫자 없음. 글꼴은 PDF에 넣어 둔다.

## Unity 칸 일치 (인터페이스만)

Unity 게임은 설계 중이라 내보낼 형식과 비교 함수만 정해 두었다. Unity에서 맵마다 같은 이름으로 아래 중 하나를 내보내면 `--unity 폴더`로 검사된다.

1. 글자 격자 `이름.txt`: 생성기 lvl과 같은 모양(0행이 맨 위).
2. 칸 목록 `이름.json`: `{"width": 32, "height": 14, "origin": "bottom", "cells": [{"x": 0, "y": 0, "tile": "X"}, ...], "legend": {"Goomba": "E"}}`
   - `origin`이 `bottom`(기본)이면 y는 바닥부터 위로(Unity 좌표), `top`이면 맨 위부터.
   - 없는 칸은 빈 칸 `-`. 2x2 파이프처럼 여러 칸짜리 프리팹은 차지한 칸마다 `<`, `>`, `[`, `]`를 적는다.

결과에 `Unity 칸 일치` 검사(목표 100%)가 더해지고, 다른 칸은 `unity_mismatches.csv`에 행·열·기대 타일·Unity 타일로 남는다.
Unity 쪽에서 바로 부를 비교 함수는 `unity.compare_grids(생성 맵, Unity 맵)`이다.

## 이전 검사기(my_txt/txt.py)와의 관계

`C:\Myproject\my_txt\txt.py`(등급 폴더의 txt에서 아이템·적 수와 낙사구역 비율을 세어 평균을 내던 검사기)의 기능을 이 검사기에 합쳤다. 원본 폴더는 건드리지 않았다. 지금 `C:\Myproject\my_txt`는 없고, 같은 맵 300장이 `..\MarioAI\levels\experiment`에 있다(2026-12-18에 두 곳의 검사 결과 csv가 똑같음을 확인).

- `maps.csv`에 `fall_zone_ratio`(바닥 줄에서 딛을 수 없는 칸의 비율, txt.py의 낙사구역 비율과 같은 정의)를 넣었다.
- `groups.csv`에 묶음별 평균(`mean_item`, `mean_enemy`, `mean_fall_zone_ratio` 등)을 넣었다. txt.py의 등급별 평균 줄에 해당한다.
- 폴더 이름이 `hard`, `medium`, `easy`면 묶음 이름을 상, 중, 하로 쓴다. 설정 파일이 없으면 폴더 이름이 묶음이 된다.
- 폴더 안의 `params.json` 하나로 그 폴더의 모든 맵에 같은 설정(예: 등급별 목표값)을 줄 수 있다.
- 모르는 타일 글자는 알림에 남긴다(txt.py의 미분류 심볼 경고).
- 차이: txt.py는 아이템을 `Q`만 셌고, 여기서는 앱과 같이 `Q`와 `?`를 센다.

```
.venv\Scripts\python check_maps.py ..\MarioAI\levels\experiment\hard ..\MarioAI\levels\experiment\medium ..\MarioAI\levels\experiment\easy --name 이전실험300장
```

## 측정 기록

### 2026-12-18 생성기 맵 40장

`make_maps.py` 기본값(샘플 `mario-1-1-clean.lvl`, 샘플 높이 지키기 켬, 묶음 8개 × 난수 번호 1~5)으로 만들고 `check_maps.py`로 검사했다. 맵은 `maps/이전실험_20261218/20261218-200500_기본40장/`, 결과는 `results/20261218-201900_기본40장/`.

- 생성: 40/40 성공, 평균 6.2초(묶음별 평균 2.6~14.9초, 6단계 60열이 가장 느림). Windows PC 한 대, 한 장씩 차례로.
- 하드 제약 일치율 **100%** (305/305). 개수, 구멍 너비, 발판 최대 길이, 시작 안전 구역, 클리어 가능 모두 어긋남 없음. 앱의 "+2 허용" 재시도로 나온 맵도 없었다.
- 소프트 제약 위반율 **2.6%** (6/228), 당시 목표 5% 이하 달성.
  - 위반 6건은 모두 6단계(한계)의 발판 최소 간격이다(설정 6칸, 실제 2칸 5건, 5칸 1건, L6-s1과 L6-s5). 6단계만 따로 보면 19.4%(6/31)로 목표를 넘는다.
  - 발판 최소 길이 0/81, 최대 간격 0/40.

### 2026-12-18 이전 실험 맵 300장 (my_txt/output/experiment)

설정 파일이 없어 설정과의 비교는 하지 않고 잰 값과 클리어 가능 여부만 봤다. 결과는 `results/20261218-200800_이전실험300장/`.

- 클리어 가능: 하 100/100, 중 100/100, **상 87/100**. 상 13장(5, 13, 18, 25, 36, 47, 55, 57, 67, 77, 80, 82, 88번)은 이 생성기의 이동 규칙(점프 높이 4칸, 거리 4칸)으로 시작에서 끝까지 갈 수 없었다. 예: 5번은 시작 땅 바로 뒤에 17칸짜리 구멍이 있고 닿을 수 있는 발판이 없다.
  이 맵들을 만든 C++ 코드가 다른 점프 규칙을 썼다면 결과가 다를 수 있다. 그 코드의 점프 궤적을 `measure.JUMP_ARCS`에 넣고 다시 재면 확인된다.
- 묶음별 평균(상/중/하): 아이템 2.9/5.7/9.7, 적 8.1/5.0/2.9, 낙사구역 비율 0.382/0.165/0.034.
