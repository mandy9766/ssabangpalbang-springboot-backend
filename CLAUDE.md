# 싸방팔방 (S15P31F104)

모노레포: `frontend/`(Expo RN), `backend/`(Spring Boot), `ai/`(FastAPI), `infra/`. 개발 환경은
`docs/LOCAL_DEVELOPMENT.md`, API 정본은 `docs/API.md`.

## 하네스: 싸방팔방 기능 개발

**목표:** 요청·Jira 이슈를 스펙 → 승인 → 레이어별 병렬 구현 → 테스트·계약 교차 검증 → MR 설명 초안까지
일관된 품질로 진행한다.

**호출 조건:** 기능 구현, 버그 수정, Jira 이슈(S15P31F104-NNN) 진행, 이전 실행의 수정·보완·리뷰 반영
요청이면 `ssbp-dev` 스킬을 사용한다. 단순 질문·한 줄 수정에는 쓰지 않는다.
레이어별 규칙은 `ssbp-backend`, `ssbp-frontend`, `ssbp-ai` 스킬, 검증은 `ssbp-verify`, 계약 검토는
`ssbp-contract-check`에 있다(`ssbp` = 싸방팔방).

**변경 이력**

| 날짜 | 변경 | 대상 | 이유 |
|---|---|---|---|
| 2026-10-20 | 하네스 초기 구성 | `.claude/agents/` 6개, `.claude/skills/ssbp-*` 7개 | revfactory/harness v2 방식으로 팀 개발 흐름 표준화 |
| 2026-10-22 | 배치 적재 참조 문서 갱신 | `.claude/skills/ssbp-backend/references/batch-ingest.md` | 157~164 구현으로 옛 dataload 적재기 설명이 낡음(삭제된 클래스·프로필 제거, 현재 패키지 구조와 결정 D1~D3·U1·U2 요약) |
| 2026-11-05 | 미매칭 거리 추천 요약 추가 | `.claude/skills/ssbp-backend/references/batch-ingest.md` | aptSeq 대표 주소 지오코딩 거리 추천(V104 캐시, BATCH_INGEST 17절)이 생겨 경계(자동 연결 없음)·캐시·운영 백필 절차 요약 |
