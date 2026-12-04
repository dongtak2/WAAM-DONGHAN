# BAHS V5.6 설계

목표: 유효한 3로봇 경로의 Makespan 최소화. 형상/충돌/도달/속도 등 Validator 제약을 유지한다. 시간은 모델당 300초 외부 제한; 260초 내부 목표; 검사 예산 650000 (소프트 휴리스틱).

## 기반과 신규 개발 구분
- 기반: slicing, contour/linked/medial 경로, geometry score, 영역 균형, greedy 및 collision checker, 기존 설정 후보와 경계 LS2.
- CAPS: 기존 시작 시각 기반 후보 평가에 예상 작업 수행 시간 λT를 가산(λ=0,1 비교), 기존 queue break 규칙 유지.
- ACPC: 설정×정책 조합을 표본 평가 및 예산에 따라 실행. 완성해 중 최소 makespan 유지.
- ILS: 레이어 시작 체크포인트 복원, 비용 대비 병목 개선 가능성으로 suffix와 경계 탐색 대상 선택. 전체 suffix 재계획, 엄격 개선 시만 채택.
- LACS: 기준 chunk의 1.25배, 0.75배를 가능한 레이어에 시도. 같은 시작 상태에서 완료 시각 비교, suffix 전체 결과 개선 시만 채택.
- Budget allocation: 초기해와 정책 비교 후 잔여 시간 60%, 검사 예산 75% 확보를 조건부 적용. 경로 생성 비용이 높고 pilot이 같으며 refinement 불가하면 초기해 유지. 작은 전체 레이어 pilot에서는 기존 LS2 비교. LACS/ILS 결과는 독립 후보로 비교(개선량 누적 아님).
- 비활성: GSC, anytime, risk/load, BALS, recipe warm-start, 간격 탐색, RL. 기존 reuse만 활성.

## 한계
예산 비용 추정은 보장된 상한이 아니다. 실제 환경 속도에 따라 탐색 범위와 결과가 달라질 수 있다. 공개 모델 개발에 사용했으며 미공개 일반화는 검증되지 않았다. 모든 소스가 독자 개발된 것은 아니다.
