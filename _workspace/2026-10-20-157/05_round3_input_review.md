# 라운드 3 입력: 라운드 2 재검토 MINOR 반영 (2026-10-21, 사용자 지시 "수정할 것 수정")

| ID | 원 지적 | 수정 | 담당 |
|---|---|---|---|
| rm1 | V38:38 dedup_key COMMENT에 aptSeq 빈 값 예외 없음 | COMMENT에 "aptSeq 필수(비었거나 20자 초과면 저장하지 않고 INVALID_FIELD 결손)" 추가 | backend-dev |
| rm2 | 데모 리셋 RESTART IDENTITY로 member id 재사용 → 보존된 created_by·ADMIN:n이 다른 회원을 가리킬 수 있음 | docs/ERD.md의 created_by FK 없음 설명 문단에 한 줄 추가(BATCH_INGEST.md는 160 세션이 작업 중이라 이번에는 제외) | backend-dev |
| rm3 | 스펙이 git 미추적 하네스 문서 참조 | 스펙 context·Tasks 수정 완료 | orchestrator(완료) |
| RM1 | BATCH_INGEST.md 8절(158) 혼재 | 커밋 분리 시 처리(코드 수정 아님) | orchestrator |
