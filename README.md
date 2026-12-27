# Mario_Tool: 생성한 마리오 맵의 검증 도구

맵 생성 엔진이 만든 맵이 **기획자가 정한 조건을 지켰는지**(정적 검증), **실제로 플레이해 깰 수 있는지**(동적 검증)를 재는 도구와 실험 결과입니다.

| 검증 | 방법 | 폴더 |
|---|---|---|
| 정적 | 맵 파일만 읽어 적·아이템 수, 구멍 너비, 발판 길이와 간격을 다시 세고 설정값과 비교 | [`sturgeon_검사기`](sturgeon_검사기/README.md) |
| 동적 | Mario AI 에이전트가 맵을 직접 플레이해 성공률, 완료율, 클리어 시간을 측정 | [`MarioAI`](MarioAI/experiments/README.md) |

## 결과 (2026-12-27, 64열 × 14행)

| 세트 | 맵 | 하드 제약 일치율 | 소프트 제약 위반율 | A* 에이전트 성공률 | 에이전트 4개 평균 성공률 |
|---|---|---|---|---|---|
| 난이도 1~6단계 | 60 | 100% (520/520) | 0% (0/750) | 98.3% | 42.5% |
| AI 챗으로 만든 맵 | 20 | 100% (122/122) | 0% (0/135) | 100% | 51.2% |
| 기존 Sturgeon (비교 기준) | 60 | 100% (120/120) | - | 95.0% | 43.8% |
| 구간 잠금 | 12 | 100% (104/104) | 0.7% (1/136) | 100% | 41.7% |

- **하드 제약**은 반드시 지켜야 하는 조건(개수, 구멍 너비, 클리어 가능 등), **소프트 제약**은 되도록 지키는 조건(발판 최소 길이와 간격)입니다. 목표는 하드 100%, 소프트 위반 10% 이하입니다.
- 기존 Sturgeon 맵은 조건 없이 만들어서 맵 길이와 클리어 가능 여부, 두 항목만 검사했습니다.
- 에이전트마다 맵 하나를 3번씩 플레이했습니다. 에이전트별, 난이도 단계별 값은 [종합 결과표](검증실험/results/20261227-182920/summary.md)에 있습니다.

## 폴더

| 폴더 | 내용 |
|---|---|
| `sturgeon_검사기` | 정적 검사기(Python), 검사한 맵(`maps`), 검사 결과(`results`) |
| `MarioAI` | Mario AI Framework에 실험 실행기(`src/experiment`)를 더한 것(Java), 플레이 결과(`experiments`) |
| [`검증실험`](검증실험/README.md) | 맵 세트를 만들고 두 검증의 결과를 표와 그림으로 묶는 스크립트. 어느 결과 폴더가 최종인지도 정리 |
| [`보고서_최종본_자료`](보고서_최종본_자료/README.md) | 활용보고서에 쓰인 맵, CSV, 그래프 모음 |

## 실행

Windows PowerShell 기준이며, 저장소를 받은 폴더에서 시작합니다. 저장소에 든 맵으로 바로 해 볼 수 있습니다.

### 정적 검사 (Python 3.8 이상)

```powershell
cd sturgeon_검사기
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python check_maps.py maps\20261227-181738_세트1_난이도\L1 --name 연습
```

결과는 `results\<시각>_연습\`에 생깁니다. `report.html`을 브라우저로 열면 됩니다.

### 동적 검증 (JDK 17에서 확인)

```powershell
cd MarioAI
javac -encoding UTF-8 -d out (Get-ChildItem src -Recurse -Filter *.java | ForEach-Object { $_.FullName })
java -cp out experiment.ExperimentRunner --levels ..\sturgeon_검사기\maps\20261227-181738_세트1_난이도\L1 --trials 3 --out experiments\연습
```

맵 하나를 화면으로 보려면 이렇게 실행합니다. 에이전트 이름 대신 `human`을 쓰면 직접 플레이합니다(방향키, A 달리기, S 점프).

```powershell
java -cp out PlayLevel ..\sturgeon_검사기\maps\20261227-181738_세트1_난이도\L1\L1-s01.lvl robinBaumgarten 60
```

새 맵을 만드는 `make_maps.py`와 `make_sets.py`에는 맵 생성 엔진 저장소(`ai_sturgeon`)가 옆 폴더에 있어야 합니다.

## 관련 저장소

- [Mario](https://github.com/ksw-0409/Mario): 생성한 맵을 배치하고 플레이하는 Unity 검증 게임
- [ai_sturgeon](https://github.com/ksw-0409/ai_sturgeon) (비공개): 맵 생성 엔진과 웹 편집기

## 출처

- `MarioAI`: [Mario AI Framework](https://github.com/amidos2006/Mario-AI-Framework) (Ahmed Khalifa 외). 원본 설명은 [MarioAI/README.md](MarioAI/README.md)
- 맵 생성과 이동 규칙: [Sturgeon](https://github.com/crowdgames/sturgeon-pub) (Seth Cooper, MIT)

`MarioAI/img`의 그림을 포함한 Mario 그림의 권리는 닌텐도에 있습니다. 이 프로젝트는 닌텐도와 관계가 없으며 비상업적 연구·학습용입니다.
