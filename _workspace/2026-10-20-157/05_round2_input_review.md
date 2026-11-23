# 라운드 2 입력: 사용자 리뷰 반영 (2026-10-20)

사용자가 아래 수정을 승인했다(M1의 FK 변경은 스펙 Ask First 항목이며, 이번에 승인됨).

| ID | 원 지적 | 수정 내용 | 담당 |
|---|---|---|---|
| R1 | m3 | `docs/API.md` 변경을 HEAD로 되돌린다. 새 키·갱신 동작은 160·재적재 이후 API.md에 반영한다 | backend-dev |
| R2 | m5 | `.gitignore` 하네스 규칙을 `.git/info/exclude`로 옮기고 `.gitignore`는 HEAD로 원복 | orchestrator |
| R3 | M3 + m1 | `docs/BATCH_INGEST.md` 키 규칙에 추가: aptSeq가 비었거나 길이 초과(apt_seq 20, apt_dong 30)면 `INVALID_FIELD` 결손, gap_key는 `RAW:` 키 | backend-dev |
| R4 | M1 | V38 `apartment_match_rule.created_by`의 member FK 제거(FK 없는 BIGINT, `ingest_gap.resolved_by`와 같은 방식). Be033 매니페스트에서 해당 FK 1줄 제거. `DemoSeedResetService.PRESERVED_TABLES`에 `apartment_ingest_task`, `transaction_ingest_task`, `ingest_gap`, `apartment_match_rule` 추가. ERD.md·BATCH_INGEST.md·스펙 사본 기술 동기화 | backend-dev |
| R5 | 범위 밖 | Be033 매니페스트에 V32 누락 3줄 추가(157과 무관, MR 설명에 별도 명시) | backend-dev |
| R6 | Jira 변경(156·157·159·161·164) | `APARTMENT_NOT_REGISTERED` 폐지. 미매칭은 K-apt 미등록 단지 포함 모두 `APARTMENT_NOT_FOUND`, 후보가 여럿이라 확정 못 하면 `AMBIGUOUS_MATCH`. V38 `ingest_gap.reason_code` COMMENT, `docs/BATCH_INGEST.md` 4절 표·문구 수정(backend-dev). 스펙 사본과 하네스 references/batch-ingest.md는 orchestrator. K-apt 미등록 단지는 207에서 관리자가 수동 등록(complex_code 예: `MANUAL-{aptSeq}`) 후 수동 규칙으로 연결 | backend-dev / orchestrator |

이후 `./gradlew test`, `./gradlew postgresTest` 재실행, 스펙 done·Tasks 체크·deferred-work(m2, m4) 추가.
