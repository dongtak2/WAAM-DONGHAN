# WAAM IC-PBL — BAHS V5.6

INE4107 멀티로봇 WAAM 경로계획. 기존 `waam-icpbl` 기반의 규칙 기반 하이브리드 최적화 확장이다. STL 및 config를 입력받아 세 로봇의 시간 지정 TCP 경로를 출력한다. 사전 학습 없음.

- 고정 소스: `fc7fac37626674726ea289dda636611e4ad7542d` (원본 기반: `60fb987`)
- 검증 환경: Python `3.11.9`, WAAM Validator 1.0.2, 논리 CPU 2번, AC 전원.
- 고정 옵션: `--reuse --ls 0 --hybrid --hybrid-reserve --budget 650000 --deadline 260`.
- Solver 외부 제한: 모델별 300초(설치·채점 제외). 초과는 실패이며 내부 260초 목표는 엄격한 상한이 아니다.

## 구조
`src/` 실행 코드, `tools/` 평가·설치·포장, `docs/` 설계·수도코드·출처·환경·해시, `data/` 입력 설명, `results/` 실험 CSV, `archive/upstream/` 원본 문서 및 기존 exporter 보존본. 대시보드 및 폐기 실험 코드는 필수 실행에 필요하지 않아 제외했다. `WAAM_Validator/`는 로컬 외부 채점기(기본 제출 ZIP에서 제외).

## Windows 재현
Python 3.11.9와 Git을 준비한다. ZIP을 `WAAM_BAHS_Final` 폴더에 풀거나 GitHub 저장소를 clone한 뒤 해당 폴더에서 명령을 실행한다. 로컬 `WAAM_Validator/`에는 검증된 채점기 소스를 복사한다(가상환경 제외). 외부 ZIP만 받은 경우 아래 출처에서 `docs/VALIDATOR_SOURCE.txt`의 커밋을 checkout하고 해시를 확인한다. 로컬 소스가 원격과 다르면 원본 검증 환경의 별도 복사본이 필요하다.

채점기 폴더가 없는 경우에만, 재배포 및 접근 권한이 있는 별도 채점기를 준비한다.

```powershell
git clone https://github.com/Ha-An/WAAM_Validator.git WAAM_Validator
git -C WAAM_Validator checkout --detach 256772344996ecc66c8a7cb44bcf72c7b70d3a79
```

채점기의 해시가 일치하지 않으면 임의로 검사를 해제하지 말고 기존 검증 환경에서 채점기 소스를 가져온다.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\setup.ps1
.\WAAM_Validator\.venv\Scripts\python tools\run_public.py --cpu 2
.\WAAM_Validator\.venv\Scripts\python src\export_waam.py --scenario WAAM_Validator\tests\01 --output out\01 --cpu 2
```

`src/export_waam.py`는 제출 어댑터로 기존 `--scenario`, `--output` 인터페이스를 유지하며 고정 BAHS 플래그로 `solve.py`를 한 번 실행한다. 기본적으로 check/run을 수행한다. FAIL 시 무제한 재실행하지 않는다. 기존 exporter는 `archive/upstream/`에 보존했다. `src/solve.py` 및 핵심 모듈은 커밋 그대로이다. `solve.py`를 플래그 없이 직접 실행하면 기존 기본값을 쓰므로 BAHS 재현이 아니다. 공개 평가는 `tools/run_public.py`로 실행한다.

## Colab/Linux
`tools/colab_run.ipynb`는 ZIP을 풀고 외부 채점기를 준비한 뒤 실행하는 노트북이다. Windows와 다른 환경이므로 `--portable`을 사용하고 실측 결과를 별도로 기록한다. Windows 재현으로 간주하지 않는다. 300초 성능은 Colab에서 아직 검증되지 않았다. 라이브러리의 플랫폼 호환성에 따라 별도 설치 조정이 필요할 수 있다.

## 결과
공개 6개 × 3회 BAHS 모두 PASS, 충돌 0, 개별 모델 최대 251.1초. 강화 대조군 합계 112260.345초, BAHS 1·3회차 111905.777초, 2회차 111859.012초. 시간 기반 탐색으로 모델 04의 Makespan이 변동했다. 개별 최고값을 고정 출력하지 않으며 동일한 경로·시간을 보장하지 않는다. 미공개 STL 및 원본 독립 실행과의 비교는 미완료. `results/`의 기존 실험 CSV와 새 제출 폴더 재검증 결과를 구분한다.

| 반복 | 강화 대조군 Makespan (s) | BAHS Makespan (s) | 개선율 | BAHS 판정 |
|---|---:|---:|---:|---|
| 1 | 112260.345 | 111905.777 | 0.3158% | 6/6 PASS |
| 2 | 112260.345 | 111859.012 | 0.3575% | 6/6 PASS |
| 3 | 112260.345 | 111905.777 | 0.3158% | 6/6 PASS |

강화 대조군은 동일 개발 소스에서 신규 기능을 끈 비교 실험이며, 독립 원본 커밋 재실행 결과가 아니다. 위 CSV는 기존 Windows 개발 환경의 증빙이며, 이 ZIP에서 새롭게 실행한 검증 결과가 아니다.

## GitHub 업로드 / 파일 무결성
ZIP을 풀면 `src/`, `tools/`, `docs/`, `data/`, `results/`, `archive/`가 저장소 루트에 위치한다. `.gitattributes`는 Git의 줄바꿈 자동 변환으로 기존 소스 해시가 달라지지 않도록 한다. `.gitignore`는 외부 채점기와 가상환경 및 실행 임시 파일을 제외한다. 기존 CSV 6개는 보존한다. SHA-256은 `docs/SHA256.json`에 기록되어 있으며 실행 전 `submission_common.py`가 검사한다.

기존 코드 및 채점기의 재배포 권한과 과제 규정을 먼저 확인한 뒤 업로드한다. 공개 저장소에 올릴 권한이 확인되지 않았다면 공개하지 않는다.

## 출처 / 사용 범위
기반 코드: https://github.com/hosukim03/waam-icpbl (60fb987). 채점기: https://github.com/Ha-An/WAAM_Validator (별도 저장소). 신규 확장: CAPS, ACPC, ILS, LACS, Adaptive Budget Allocation. 기존 형상 생성, 충돌 검사 및 Greedy 기반은 기존 구현을 활용한다. 기존 코드 전체를 독자 작성한 것으로 표시하지 않는다. 제출·재배포 전 원저작자와 수업 담당자의 허가 및 과제 규정을 확인해야 한다. 기본 ZIP은 Validator를 제외하며, 허가된 경우에만 `--include-validator` 사용.
