# BAHS V5.6 — Multi-Robot WAAM Path Planning

**Budget-Aware Adaptive Hybrid Solver (BAHS)**

INE4107 IC-PBL | 3-Robot Wire Arc Additive Manufacturing (WAAM)

BAHS는 STL 형상과 공정 설정을 입력받아 세 로봇의 적층 경로와 시간별 작업 일정을 생성하는 규칙 기반 하이브리드 최적화 알고리즘이다. 형상 분석, 작업량 균형화, 그리디 스케줄링, 적응형 탐색을 결합하여 제조 Makespan을 최소화하는 것을 목표로 한다. 사전 학습 및 별도의 학습 데이터는 필요하지 않다.

## 1. 알고리즘 구성

| 기법 | 설명 |
|---|---|
| Geometry & Toolpath Planning | STL 슬라이싱, 단면 형상 분석 및 적층 경로 생성 |
| Workload Balancing | 로봇별 작업 영역 및 작업량 분배 |
| CAPS (Completion-Aware Priority Scheduling) | 시작 가능 시각뿐 아니라 예상 작업 수행 시간을 고려하는 그리디 배차 |
| ACPC (Adaptive Candidate-Policy Co-Optimization) | 형상별 설정 후보와 배차 정책을 함께 탐색하고 완성해를 평가 |
| ILS (Incremental Local Search) | 레이어 체크포인트를 복원하여 병목 구간 이후를 부분 재계획 |
| LACS (Layer-Adaptive Chunk Search) | 레이어별 작업 분할 길이를 적응적으로 조정 |
| Adaptive Budget Allocation | 잔여 시간 및 충돌 검사 예산을 고려하여 후보 탐색과 국소 탐색을 제어 |

충돌 회피와 공정 제약을 고려하여 경로를 생성한다. 완성된 초기해를 확보한 뒤 개선 후보를 탐색하며, 전체 Makespan이 개선된 완성해를 채택한다. ILS와 LACS는 계산 예산과 형상 조건에 따라 수행되며 항상 적용되는 것은 아니다.

```mermaid
flowchart TD
    A[STL / config.yaml] --> B[Geometry analysis and toolpath generation]
    B --> C[Workload balancing and initial schedule]
    C --> D[Candidate-policy search: ACPC / CAPS]
    D --> E[Budget-aware refinement]
    E --> F[ILS / LACS / eligible local search]
    F --> G[Select best completed schedule]
    G --> H[trajectory.csv]
    H --> I[WAAM Validator]
```

### 최종 실행 설정

```text
--reuse --ls 0 --hybrid --hybrid-reserve --budget 650000 --deadline 260
```

- 내부 탐색 시간 목표: 260초 (엄격한 상한은 아님)
- 충돌 검사 탐색 예산: 650,000회 (휴리스틱 예산)
- 외부 경로 생성 제한: 모델당 300초
- 계산 자원: 논리 CPU 1개에 제한

상세 설계: [DESIGN.md](docs/DESIGN.md) · [수도코드](docs/수도코드.md)

## 2. 검증 결과

WAAM Validator v1.0.2의 공개 모델 01~06을 대상으로 Windows에서 세 차례 반복 실험을 수행하였다. **18/18 PASS**, 충돌 0건, 최대 개별 경로 생성 시간 251.1초를 기록하였다.

### 모델별 성능

아래 수치는 전체 Makespan이 가장 낮았던 2회차 전체 실행 결과이다.

| Model | Makespan (s) | Generation time (s) | IoU (%) | Collisions | Result |
|:---:|---:|---:|---:|---:|:---:|
| 01 | 913.410 | 7.5 | 99.68 | 0 | PASS |
| 02 | 1,386.926 | 35.5 | 99.66 | 0 | PASS |
| 03 | 1,288.043 | 17.4 | 98.70 | 0 | PASS |
| 04 | 27,248.555 | 251.1 | 99.95 | 0 | PASS |
| 05 | 75,706.803 | 238.0 | 99.90 | 0 | PASS |
| 06 | 5,315.275 | 2.9 | 99.61 | 0 | PASS |
| **Total** | **111,859.012** | **552.4** | — | **0** | **6/6 PASS** |

- Makespan: 계획된 제조 작업의 완료 시간 (Validator 산출값)
- Generation time: 경로 파일 생성에 소요된 실제 계산 시간 (설치 및 채점 시간 제외)
- IoU: Validator가 산출한 전체 형상 정합도

### 반복 실험

| Run | Total makespan (s) | Total generation time (s) | Result |
|:---:|---:|---:|:---:|
| [1](results/V56_hybrid_public.csv) | 111,905.777 | 519.8 | 6/6 PASS |
| [2](results/hybrid_rep2.csv) | 111,859.012 | 552.4 | 6/6 PASS |
| [3](results/hybrid_rep3.csv) | 111,905.777 | 512.4 | 6/6 PASS |

최소 전체 IoU는 98.70%이며, 모든 반복 실험에서 모델별 경로 생성 시간 300초 이내를 충족하였다. 최종 로컬 제출 폴더에서도 사용자 확인 기준 01~06 모두 PASS를 확인하였다. 위 수치는 저장된 반복 실험 CSV에 근거하며, 별도의 최종 폴더 재검증 수치와 혼합하지 않았다.

## 3. 실행 환경 및 설치

- Python 3.11.9
- Windows, 논리 CPU 2번 사용, AC 전원 연결 (기록된 실험 조건)
- WAAM Validator 1.0.2
- Python 의존성: [requirements_frozen.txt](requirements_frozen.txt)

저장소 루트에서 실행한다. `WAAM_Validator/`는 별도로 준비해야 한다. 이미 검증된 Validator 소스가 있다면 가상환경을 제외하고 복사한다. 없다면 접근 권한이 있는 경우 다음 명령으로 지정된 버전을 준비한다.

```powershell
git clone https://github.com/Ha-An/WAAM_Validator.git WAAM_Validator
git -C WAAM_Validator checkout --detach 256772344996ecc66c8a7cb44bcf72c7b70d3a79
```

Validator 소스 및 공개 입력 파일은 `docs/VALIDATOR_SHA256.json`과 일치해야 한다. 불일치 시 기존 검증에 사용한 소스를 확보한다.

새 가상환경 설치:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\setup.ps1
```

Python 3.11.9 실행 파일을 직접 지정해야 하는 경우 `-Python` 옵션을 사용한다. 기존 독립 가상환경이 정상 설치되어 있으면 재설치할 필요가 없다.

> Windows PowerShell에서 설치 마지막 단계에 `NameError: name 'tools' is not defined`가 발생하면, 패키지 설치 자체가 성공했는지 확인하고 아래 명령으로 환경 검증을 수행한다. 해시 검사 오류가 있으면 원인을 해결한 후 실행한다.

```powershell
$py = '.\WAAM_Validator\.venv\Scripts\python.exe'
& $py -m pip check
@'
import sys
sys.path.insert(0, 'tools')
from submission_common import verify
verify()
print('Environment verification: PASS')
'@ | & $py -
```

## 4. 실행 및 평가

### 공개 모델 01~06 일괄 검증

```powershell
.\WAAM_Validator\.venv\Scripts\python.exe tools\run_public.py --cpu 2
```

특정 모델만 실행하려면 `--models 01,02`와 같이 지정한다. CPU 2를 사용할 수 없는 환경에서는 `--cpu`를 생략하면 사용 가능한 논리 CPU가 선택된다.

- 생성 궤적: `jobs_report/<timestamp>/<model>/`
- 성능 기록: `results/report_public_*.csv` 및 해당 JSON 메타데이터

### 단일 모델 경로 생성 및 검증

```powershell
.\WAAM_Validator\.venv\Scripts\python.exe src\export_waam.py --scenario WAAM_Validator\tests\01 --output out\01 --cpu 2
```

입력 폴더에는 `target.stl`, `config.yaml`이 필요하다. 출력 경로는 존재하지 않는 새 폴더를 지정한다. `trajectory.csv`를 생성하고 기본적으로 Validator의 `check` 및 `run`을 수행한다. 최종 BAHS 옵션은 자동 적용된다. `solve.py`를 옵션 없이 직접 실행하면 최종 BAHS 실행 설정과 다를 수 있다.

### WAAM Validator 로컬 UI

```powershell
.\WAAM_Validator\.venv\Scripts\waam-validator.exe ui out\01
```

브라우저에서 `http://127.0.0.1:8050`에 접속한다. 다른 모델은 해당 궤적이 생성된 작업 폴더를 지정하여 실행한다.

### Google Colab / Linux

[tools/colab_run.ipynb](tools/colab_run.ipynb)를 참고한다. CPU 런타임에서 `--portable` 모드를 사용하며, Windows와 다른 환경에서의 성능은 별도로 측정한다.

## 5. 저장소 구조

```text
src/                    # 경로 생성 및 최적화 소스코드
  solve.py              # 최종 Solver
  export_waam.py        # 단일 모델 실행 인터페이스
  schedule_v8.py        # 로봇 스케줄링 및 충돌 회피
  hybrid_search.py      # 후보·정책 탐색 및 예산 배분
  candidate_policy.py   # 후보 정책 탐색 지원
  incremental_ls.py     # 증분 국소 탐색 지원
  adaptive_chunk.py     # 적응형 Chunk 탐색 지원
tools/                  # 설치, 공개 평가, Colab 실행
docs/                   # 설계, 수도코드, 환경 및 파일 해시
data/                   # 입력 데이터 규격
results/                # 실험 결과 CSV
archive/upstream/       # 출처 관련 자료
requirements_frozen.txt # 의존성 버전
```

## 6. 재현성 및 사용 범위

- 고정 Solver 소스: `fc7fac37626674726ea289dda636611e4ad7542d`
- 시간 기반 탐색으로 동일 형상에서도 탐색 범위, Makespan 및 계산 시간이 달라질 수 있다. 공개 모델 이외의 형상과 Colab 환경에서의 성능은 아직 검증되지 않았다.
- 실행 전 `docs/SHA256.json`과 `docs/VALIDATOR_SHA256.json`을 검사한다. `.gitattributes`는 Git 줄바꿈 변환으로 인한 해시 불일치를 방지한다. Validator와 가상환경은 저장소에 포함하지 않는다.

## 7. Credits

- 기반 구현: [waam-icpbl](https://github.com/hosukim03/waam-icpbl) (`60fb987`) — 형상 처리, 경로 생성, 그리디 스케줄링, 충돌 검사 등의 기반 기능 활용
- BAHS 확장: CAPS, ACPC, ILS, LACS 및 Adaptive Budget Allocation
- 외부 검증 도구: [WAAM Validator](https://github.com/Ha-An/WAAM_Validator) v1.0.2

기반 코드 및 외부 검증 도구의 사용·재배포는 원저작자 허가와 수업 규정을 따른다. 원저작자의 라이선스 또는 사용 허가를 확인하기 전에는 공개 재배포하지 않는다.
