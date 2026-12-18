# 동적 검증: 에이전트 클리어율 측정

맵 생성기(`C:\Myproject\ai_sturgeon`)가 만든 맵을 마리오 에이전트가 실제로 플레이해 보고 클리어율을 잰다.
코드는 `src/experiment/`, 결과는 이 폴더에 쌓인다.

## 실행

모든 명령은 프로젝트 루트(`C:\Myproject\Mario_tool\MarioAI`)에서 실행한다.

```powershell
# 컴파일
javac -encoding UTF-8 -d out (Get-ChildItem src -Recurse -Filter *.java | ForEach-Object { $_.FullName })

# 이전 실험과 같은 설정 (levels/experiment 의 easy/medium/hard 300개 맵, 에이전트 4개)
java -cp out experiment.ExperimentRunner

# Sturgeon 출력 폴더의 .lvl 맵을 모든 에이전트로 3번씩
java -cp out experiment.ExperimentRunner --levels ..\..\ai_sturgeon\output --agents all --trials 3 --out experiments\sturgeon_run1

# 맵 하나를 화면으로 보기 (human 이면 직접 플레이: 방향키, A 달리기, S 점프)
java -cp out PlayLevel ..\..\ai_sturgeon\output\map.lvl andySloane 60

# 옵션 목록 / 에이전트 목록
java -cp out experiment.ExperimentRunner --help
java -cp out experiment.ExperimentRunner --list-agents
```

| 옵션 | 기본값 | 뜻 |
|---|---|---|
| `--levels` | `levels/experiment` | 레벨 폴더 또는 맵 파일 하나. 하위 폴더가 있으면 폴더마다 난이도 하나로 본다. 없으면 폴더 이름이 난이도가 된다. `.txt`, `.lvl` 둘 다 읽는다 |
| `--tiers` | 자동 | 쓸 하위 폴더 (`easy,medium,hard` 순서가 먼저) |
| `--agents` | `robinBaumgarten,trondEllingsen,andySloane,michal` | 에이전트 ID를 쉼표로, 또는 `all` (human 제외 10개) |
| `--trials` | 1 | 맵 x 에이전트마다 반복 횟수 |
| `--time` | 60 | 한 판 제한시간 (게임 안 시간, 초) |
| `--mario` | 0 | 시작 상태 0=작은 마리오, 1=큰 마리오, 2=불꽃 마리오 |
| `--out` | `experiments/experiment` | 결과 폴더 (같은 폴더면 덮어씀) |

맵의 `{`, `}`(VGLC 시작/도착)는 엔진 기호 `M`, `F`로 바꿔 읽는다.

## 결과 파일

`--out` 폴더에 다섯 개가 생긴다.

| 파일 | 내용 |
|---|---|
| `results_detail.csv` | 시도 1건당 1행: 레벨ID, 난이도, 에이전트ID, 시도, 성공여부, 완료율, 클리어시간(초), 점프횟수 |
| `results_summary.csv` | (난이도, 레벨, 에이전트)별 → (난이도, 에이전트)별(레벨ID=전체) → 에이전트별(둘 다 전체) 집계: 시도횟수, 성공횟수, 성공률, 평균완료율, 평균클리어시간, 평균점프횟수 |
| `graph_success_rate.png` | 성공률: 클리어한 판 / 전체 판 |
| `graph_completion.png` | 클리어율(완료율): 맵 끝까지 간 거리 비율, 모든 판 평균 |
| `graph_clear_time.png` | 평균 클리어 시간(초): 클리어한 판만 평균 |

그래프는 가로축이 에이전트, 막대 색이 난이도(+전체)다. 평균클리어시간과 평균점프횟수는 클리어한 판만으로 계산하므로, 클리어한 판이 없으면 빈칸(그래프에서는 막대 없음)이다. 그래프는 논문 그림 형식이라 그림 안에 제목이 없고, 세로축 이름으로 지표를 구분한다.

이미 있는 결과로 그래프만 다시 그리려면:

```powershell
java -cp out experiment.ResultGraphWriter experiments\experiment\results_detail.csv [그래프 폴더]
```

CSV는 BOM 없는 UTF-8이라 엑셀에서 바로 열면 한글이 깨질 수 있다. 엑셀의 "데이터 > 텍스트/CSV"로 UTF-8을 골라 연다.

## 측정할 때 주의

- **robinBaumgarten은 매 틱 시간 예산(40ms) 안에서 탐색한다.** 컴퓨터가 바쁘면 결과가 달라진다. 같은 맵에서도 클리어 시간과 점프 수가 실행마다 조금씩 다르고, 다른 프로그램이 CPU를 쓰는 중에는 실패한 판의 완료율도 달라졌다. 실험은 한 번에 하나만 돌리고, robin은 `--trials` 3 이상을 권한다.
- trondEllingsen, andySloane, michal은 같은 맵이면 결과가 매번 똑같다(24개 맵으로 두 번 돌려 확인). random, sergeyPolikarpov는 난수를 쓴다.

## 폴더

| 폴더 | 내용 |
|---|---|
| `experiment/` | 이전 실험: 300개 맵 x 에이전트 4개 x 1회 (ExperimentRunner 기본 출력 위치) |
| `dummy_sample/` | **더미 데이터** (실측 아님). 그래프 모양 확인용 |
| `archive/480trials/`, `archive/60trials/` | 더 이전 실행 결과. 난이도를 상/중/하로 적던 때의 것이라 참고용 |
