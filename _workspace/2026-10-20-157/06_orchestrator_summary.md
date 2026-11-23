# 157 요약
변경: backend/build.gradle, application.yaml, application-test.yaml, V38, V39, BatchIngestSchemaPostgresTest(11), BatchStartupConfigurationTest(4), Be033 매니페스트(157 제약 추가), docs/BATCH_INGEST.md, docs/ERD.md.
Task: 스펙 Tasks 전부 완료. AC 9개 충족.
테스트: ./gradlew test 2258건 실패 0(skipped 37). postgresTest 147건 중 1 실패(Be033 member_review_tag 매니페스트 누락, HEAD에서도 동일 — 157 무관). spring-batch-core 5.2.6.
미해결: M1(demoseed 리셋이 신규 테이블 TRUNCATE, 사람 결정), M3(aptSeq 빈 값 키 규칙, 사람 결정), MINOR m1~m5.
미실행: 로컬 DB 복제본 수동 점검, dataload 프로필 실기동.
수정 라운드: 1회(M2 문서 수정, 완료; 문서만 변경해 재검증 생략).

## 라운드 2 (리뷰 반영, 2026-10-20)

- 반영: R1 API.md 원복, R2 .gitignore 원복·하네스 규칙 .git/info/exclude 이동, R3 aptSeq 빈 값·길이 초과 규칙, R4 created_by FK 제거·데모 리셋 보존 목록, R5 Be033 V32 3줄, R6 APARTMENT_NOT_REGISTERED 폐지.
- 스펙 정본 status done, Tasks 체크, Change Log·Deferred 갱신. deferred-work 3건(m2, m4, 163 runKey) 추가.
- 검증(157만 담은 격리 worktree wt157): test 2258/실패 0, postgresTest 147/실패 0.
- 재검토: BLOCKER 0, MAJOR 1(RM1 BATCH_INGEST.md 8절은 158 내용 → 커밋 분리 필요), MINOR 3(rm1~rm3). 수정 루프 2라운드 상한이라 고치지 않고 사용자 판단으로 넘김.
- 작업 트리 주의: 158 작업이 같은 트리에 섞여 있음(apartment/dataload/*, batch/apartment|gap|ledger|support, application.yaml의 dataload·batch.ingest 블록, BATCH_INGEST.md 8절, spec-apartment-sync-job.md). 157 커밋은 wt157 구성과 같은 범위로 잘라야 함.
