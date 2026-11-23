---
title: 'RAG 임베딩 원장과 아파트 문서 버전 기록 (BATCH-009)'
type: 'feature'
created: '2026-10-28'
status: 'approved'
baseline_commit: '91b2f3a72b17bd9f6fd909090aaab3fcc84c9fb3'
jira: 'S15P31F104-232'
context: ['docs/BATCH_INGEST.md', 'docs/ERD.md', 'docs/review/spec-apartment-merge.md', 'docs/review/spec-admin-apartment-registry.md', 'ai/app/rag/documents.py', 'docs/ops/F104_CD_RECOVERY_STATUS.md', 'infra/cd/flyway_history_gate.py']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** 아파트 RAG 문서(`apartment_rag_document`, `source_type='APARTMENT'`)는 수동 CLI(`python -m app.rag.index_public`)로만 갱신된다. 배치 동기화나 관리자 수정으로 단지가 새로 생기거나 문서 내용이 바뀌어도 그 사실이 어디에도 남지 않아 RAG 갱신이 빠진다. 또 "실제 문서 내용이 바뀐 변경"과 "좌표·`updated_at`만 바뀐 변경"을 구분할 기준이 없다.

**Approach:** `apartment`에 우리 정수 문서 버전 `rag_version`을 둔다. 이 값은 RAG 문서를 만드는 7개 필드가 실제로 바뀔 때만 +1 한다. 대상(유형+ID)당 1행인 RAG 임베딩 원장 `rag_embedding_ledger`를 새로 만든다. 7개 필드를 바꾸는 모든 앱 쓰기 경로(배치 UPSERT, 배치 병합 합계, 관리자 수동 등록·수정, 관리자 병합 합계)는 버전 증가와 원장 요청을 원본 변경과 같은 DB 트랜잭션 안에서 기록한다. 233(AI 증분 색인 API)과 234(실행기)가 그대로 쓸 원장 컬럼, 상태 전이, 식별자·버전 계약은 이 스펙에서 확정한다.

**확정 결정(2026-10-28 사용자 승인, 재논의하지 않음):**
1. 대상은 아파트 문서(`APARTMENT`)만이다. 실거래는 챗봇이 DB를 직접 조회하므로 임베딩하지 않는다. 리포트는 기존 `ReportRagIndexListener` 흐름을 유지한다. 대상 유형 컬럼은 나중에 `REPORT` 등도 받을 수 있게 둔다.
2. 버전은 `apartment.rag_version`(정수)이다. 7개 필드(`name`, `address`, `district_name`, `dong_name`, `household_count`, `completion_year_month`, `parking_space_count`)가 실제로 바뀔 때만 +1 한다. 좌표·`updated_at` 등 문서와 무관한 변경은 버전을 올리지 않는다. 신규 단지는 버전 1이다.
3. 정규화 문서 텍스트와 해시는 AI(233)가 계산한다. BE는 문서 텍스트나 해시를 만들지 않는다.
4. 원장은 대상당 1행이다. 새 변경이 오면 요청 버전을 올리고 PENDING으로 되돌린다. PROCESSING 중이면 요청 버전만 올리고, 완료 시 "요청 버전 > 처리 완료 버전"이면 PENDING으로 남긴다(완료 규칙 구현은 234, 컬럼·계약은 232).
5. 관리자가 7개 필드를 바꾸는 수정도 원장에 기록한다. 관리자 단지 삭제·병합 시 RAG 문서 정리는 범위 밖이다.
6. 별도 이슈(범위 밖): 삭제·병합 단지 RAG 문서 정리, 리포트 색인 실패 재시도, 챗봇 "최근 N건 목록" 답변.

## Boundaries & Constraints

**Always:**
- **문서 필드(정본):** `contracts/batch-009/apartment_rag_fields.json`의 `documentFields` 7개다. 이 목록은 `ai/app/rag/documents.py`의 `ApartmentRow` 필드에서 `id`와 `updated_at`을 뺀 것과 같아야 한다(AI 테스트로 고정).
- **변경 판정:** 7개 필드 튜플을 SQL `IS DISTINCT FROM`으로 비교한다(NULL↔값 변경도 변경으로 본다). 배치는 기존 "새 값이 null이면 기존 값 유지" 규칙을 그대로 적용한 뒤(`COALESCE(EXCLUDED.x, a.x)`) 비교한다. 그래서 null이 들어와도 버전이 오르지 않는다. `name`은 지금처럼 COALESCE 없이 비교한다.
- **버전 증가:** 한 SQL 문이 7개 필드를 바꾸면 `rag_version = rag_version + 1`. 버전은 단조 증가만 보장하고 연속성은 보장하지 않는다(한 Chunk에서 UPSERT와 합계 재계산이 둘 다 바꾸면 +2가 될 수 있다). 신규 INSERT는 DB 기본값 1이다. 앱 SQL은 증가식 말고는 `rag_version`을 쓰지 않는다.
- **같은 트랜잭션:** 원장 요청(`RagEmbeddingLedgerRepository.request`)은 원본 변경과 같은 트랜잭션에서 호출한다. 배치는 Chunk 트랜잭션, 관리자는 기존 `transactionTemplate` 블록 안이다. 트랜잭션이 없으면 `IllegalStateException`을 던진다. 원본이 롤백되면 원장도 롤백되고, 원장 쓰기가 실패하면 원본도 롤백된다.
- **원장 요청 규칙:** `(target_type, target_id)` UNIQUE. 같은 대상에는 요청 버전이 기존 `requested_version`보다 클 때만 반영하고, 같거나 작으면 아무것도 하지 않는다. 반영 시 PROCESSING이 아니면 `status='PENDING'`, `attempt_count=0`, `next_attempt_at=now()`로 바꾸고, PROCESSING이면 `requested_version`과 `updated_at`만 바꾼다. 한 문장에서 같은 대상이 두 번 나오지 않도록 Java에서 대상별 최대 버전으로 합치고 `target_id` 오름차순으로 넣는다.
- **변경 감지:** 신규(INSERT)이거나 문장 실행 후 `rag_version`이 실행 전보다 큰 행만 원장에 요청한다. 실행 전 값은 같은 SQL 문의 CTE나 같은 트랜잭션의 `FOR UPDATE` 잠금 조회로 얻는다(Contracts의 "앱 쓰기 경로" 참고).
- **적재와 임베딩의 독립:** `apartment_ingest_task`의 상태·카운터(`fetched/inserted/updated/gap`)와 `WriteResult` 계산은 바꾸지 않는다. 원장 상태는 적재 성공 판정에 쓰지 않는다.
- **마이그레이션은 추가형만 쓴다:** `CREATE TABLE`, `CREATE INDEX`, `ALTER TABLE ... ADD COLUMN ... DEFAULT`, `ADD CONSTRAINT`, `COMMENT ON`만 쓴다. CD 게이트(`infra/cd/flyway_history_gate.py`)를 사람 검토 없이 통과해야 한다.
- 데모 리셋은 `rag_embedding_ledger`를 보존한다(아파트·RAG 색인을 보존하므로 대기 요청도 보존).

**Ask First:**
- **승인 결정(Q1~Q5, 2026-10-28 사용자 승인: 다섯 항목 모두 추천안 채택 — Q1 앱 SQL, Q2-A 백필 없음, Q3 V81·병합 직전 재확인, Q4 수동 등록·병합 합계 포함, Q5 FAILED는 종료 상태):**
  - **Q1 (기록 위치):** 버전 증가와 원장 기록은 앱 SQL에서 한다(추천). DB 트리거 방식은 Design Notes에서 기각했다. 트리거로 바꾸려면 운영 CD에서 파일 sha256을 사람이 검토해 등록해야 한다. 앱 SQL 방식을 승인하는가?
  - **Q2 (기존 아파트 백필):** (A, 추천) 백필하지 않는다. 배포 전부터 있던 아파트는 `rag_version=1`이고 원장 행이 없다. 이후 7개 필드가 바뀔 때만 요청이 생기고, 기존 문서는 `index_public` 전체 색인 결과로 본다. (B) 전 아파트를 PENDING v1으로 넣는다. 234 첫 실행이 전량 재색인(233 해시 채움)을 한다. (C) 전 아파트를 DONE v1으로 넣는다. B·C는 CD 게이트가 마이그레이션 DML(`INSERT`)을 막으므로 별도 운영 SQL이나 앱 작업이 필요하다. 운영 DB의 아파트 문서가 실제로 전부 색인돼 있는지는 확인하지 못했다.
  - **Q3 (Flyway 번호):** `V81`을 쓴다. V75는 결번으로 남긴다. 이유: V76~V80 적용 뒤 V75를 넣으면 게이트가 `OUT_OF_ORDER_PENDING_MIGRATION`으로 막는다. 로컬에 있는 모든 브랜치·원격 ref에 V75·V81 이상 파일이 없음을 확인했다. 열린 MR ref는 fetch하지 않아 확인하지 못했으므로 병합 직전에 develop과 열린 MR을 다시 확인한다.
  - **Q4 (결정 2·5에서 도출한 범위):** 관리자 수동 등록(신규 → v1)과 병합 시 대표 아파트의 세대수·주차 합계 변경도 기록 대상에 넣는다. 결정 5의 "삭제·병합 문서 정리 제외"는 흡수·삭제된 단지 문서 정리만 뜻한다고 해석했다. 이 해석이 맞는가?
  - **Q5 (FAILED 의미):** FAILED는 자동 재시도하지 않는 종료 상태(영구 오류·상한 초과)로 둔다. 일시 실패 뒤 재시도를 기다리는 행은 `PENDING` + `attempt_count>0` + 미래의 `next_attempt_at`으로 둔다. 시도 횟수는 234가 선점(claim)할 때 +1 한다. 이 의미로 확정하는가?
- **구현 중 멈출 상황:**
  - 7개 필드를 바꾸는 앱 경로가 Code Map 밖에서 새로 발견될 때(현재 확인한 경로는 Design Notes의 표).
  - `V81`이 다른 브랜치·MR에서 이미 쓰였을 때.
  - AI 문서(`normalize_apartment`)가 7개 밖의 `apartment` 컬럼을 쓰게 바뀌어 있을 때.
  - 원장 요청 때문에 기존 postgres 테스트의 기대값(`WriteResult`, 결손, 원장 카운터)을 바꿔야 할 때.

**Never:**
- BE에서 RAG 문서 텍스트·해시를 만들지 않는다. 정규화 로직을 Java로 옮기지 않는다.
- 실거래·리포트를 원장에 넣지 않는다(`RagTargetType`은 `APARTMENT`만).
- 좌표, `district_code`, `legal_dong_code`, `complex_code`, `source`, `source_note`, `updated_at` 변경만으로 버전을 올리지 않는다.
- 원장 기록을 커밋 뒤 이벤트(`@TransactionalEventListener`·`AFTER_COMMIT`)나 비동기 작업으로 하지 않는다. "최선 노력" fallback(실패를 삼키고 원본만 커밋)도 금지한다.
- 마이그레이션에 DML, 트리거, `$`로 감싼 함수 본문을 넣지 않는다.
- 앱 코드에서 원장 행을 삭제하지 않는다.
- 232에서 AI API 호출, 스케줄러·선점·완료 처리를 구현하지 않는다(234). AI 코드의 운영 동작을 바꾸지 않는다(233).
- `ReportRagIndexListener`, `index_public`, `index_report` 흐름을 바꾸지 않는다.
- `apartment_ingest_task`/`transaction_ingest_task` 스키마와 카운터를 바꾸지 않는다.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| 배치 신규 단지 | 새 kaptCode `Upsert` | `apartment` INSERT, `rag_version=1`. 원장 `(APARTMENT, id, requested_version=1, PENDING, attempt_count=0, completed_version NULL)` 1행 | 원장 쓰기 실패 시 Chunk 전체 롤백(아파트 행 없음), Step FAILED(기존 Chunk 실패와 같음) |
| 배치 동일 데이터 재수집 | 같은 값 `Upsert` | 아파트 UPDATE 없음(`WriteResult` 변경없음). 원장 행 수·`requested_version`·`updated_at` 변화 없음 | - |
| 배치 문서 무관 필드만 변경 | 좌표·`district_code`·`legal_dong_code`만 다름 | 아파트 UPDATE(`updated`+1, `updated_at` 갱신), `rag_version` 그대로, 원장 변화 없음 | - |
| 배치 문서 필드 변경 | 7개 중 하나 이상 다름(예: 세대수 1297→1300) | `rag_version` +1(1→2), 원장 `requested_version=2`, `status=PENDING` | 위와 같음 |
| 배치 새 값 null | 세대수 등 null | 기존 값 유지, 버전·원장 변화 없음 | - |
| 배치 NULL→값 | 기존 `address` NULL, 새 값 있음 | 버전 +1, 원장 요청 | - |
| 병합 대표(PRIMARY) 단지코드 | 대표 `name` 변경 + 별칭 세대수 변경이 같은 Chunk에 | UPSERT +1, 합계 재계산 +1 → `rag_version` +2. 원장 요청은 최종 버전 1건 | 같은 대상 중복은 Java에서 최대 버전으로 합침 |
| 흡수(ABSORBED) 별칭 값만 변경 | 흡수 코드 이름·주소만 바뀌고 합계는 같음 | 별칭 행만 UPDATE, 대표 아파트 버전·원장 변화 없음 | - |
| 흡수 별칭 세대수 변경 | 합계가 달라짐 | 대표 `household_count` 갱신, `rag_version` +1, 원장 요청 | - |
| 관리자 수동 등록 | `POST` 등록 성공 | `rag_version=1`, 원장 PENDING v1(Q4) | 원장 실패 시 등록 롤백 → 기존 500 처리 |
| 관리자 수동 수정(문서 필드) | MANUAL 단지 `name` 변경 | 버전 +1, 원장 요청 | 원장 실패 시 수정 롤백 |
| 관리자 수동 수정(문서 무관) | 좌표·법정동코드·`sourceNote`만 변경 | 버전·원장 변화 없음(`district_code`는 바뀔 수 있음) | - |
| 관리자 KAPT 단지 수정 | `source=KAPT` | 기존대로 409 `APARTMENT_SOURCE_READ_ONLY`, 원장 변화 없음 | - |
| 관리자 K-apt 전환 | `convert` | `complex_code`·`source`만 변경, 버전·원장 변화 없음. 다음 동기화가 값을 바꾸면 그때 요청 | - |
| 관리자 병합 | 대표 합계가 달라짐 | 대표 버전 +1, 원장 요청. 흡수 아파트의 원장 행은 그대로 남는다(정리는 Deferred) | 병합 트랜잭션 실패 시 원장도 롤백 |
| 원장 DONE에서 새 버전 | `DONE, requested=completed=2` + 새 v3 | `requested_version=3, PENDING, attempt_count=0, next_attempt_at=now()`, `completed_version=2`·`completed_at` 유지 | - |
| 원장 PROCESSING에서 새 버전 | `PROCESSING, requested=2, attempt_id=U` + v3 | `requested_version=3`만 변경. `status`, `attempt_id`, `lease_expires_at`, `attempt_count`는 그대로 | - |
| 원장 FAILED에서 새 버전 | `FAILED` + 더 큰 버전 | `PENDING, attempt_count=0, next_attempt_at=now()`, `last_error_code/last_error` 유지 | - |
| 같은/낮은 버전 요청 | `requested=3`에 v3 또는 v2 | 변화 없음(중복 요청 없음) | - |
| 결손 기록 실패(요청만 남는 경우) | UPSERT·원장 요청 뒤 결손 기록 실패 | 아파트·원장·결손 해결·카운터 모두 롤백 | `DataAccessException` 전파(기존) |
| 원장 기록 실패(데이터만 남는 경우) | 원장 SQL 예외 | 아파트 변경 롤백 | 예외 전파, 실패를 삼키지 않음 |
| 트랜잭션 없이 호출 | `request()`를 트랜잭션 밖에서 호출 | `IllegalStateException` | 코드 버그로 본다 |
| 배포 전부터 있던 아파트 | `rag_version=1`, 원장 행 없음 | 문서 무관 변경이면 원장 행 생기지 않음. 문서 변경 시 v2로 새 행(Q2-A 기준) | - |
| 적재·임베딩 독립 | 적재 Job 성공, 원장 PENDING | `apartment_ingest_task.status=DONE`, 원장은 PENDING 그대로. 적재 상태 조회 결과 불변 | - |

</frozen-after-approval>

## Code Map

- `backend/src/main/resources/db/migration/V81__add_rag_embedding_ledger.sql` -- (신규) `apartment.rag_version` 추가, `rag_embedding_ledger` 테이블·제약·인덱스·COMMENT. 추가형 DDL만 쓴다.
- `backend/src/main/java/com/ssafy/ssabangpalbang/batch/rag/RagTargetType.java` -- (신규) enum `APARTMENT`(DB 값 = `name()`).
- `backend/src/main/java/com/ssafy/ssabangpalbang/batch/rag/RagEmbeddingLedgerRepository.java` -- (신규) `@Repository`, JdbcTemplate. `request(RagTargetType, Map<Long,Integer>)`, `request(RagTargetType, long, int)`. 트랜잭션 확인(`TransactionSynchronizationManager.isActualTransactionActive()`), 다중 VALUES UPSERT. 배치가 관리자 패키지에 의존하지 않도록 `batch/` 아래에 둔다(관리자는 이미 `batch.gap`·`batch.run`을 쓴다).
- `backend/src/main/java/com/ssafy/ssabangpalbang/batch/apartment/ApartmentSyncWriter.java` -- UPSERT에 `rag_version` 증가식 추가, 이전 버전 CTE와 `RETURNING id, rag_version`. `ALIAS_TOTALS_SQL`에 `rag_version + 1`과 `RETURNING`을 추가하고 `update` 대신 `query`로 실행. 대상별 최대 버전으로 합친 뒤 `RagEmbeddingLedgerRepository.request`(합계 재계산 뒤, 결손 해결 전). 생성자 인자 추가. 클래스 javadoc 목록에 원장 단계 추가.
- `backend/src/main/java/com/ssafy/ssabangpalbang/batch/apartment/ApartmentSyncJobConfig.java` -- `apartmentSyncWriter` 빈에 `RagEmbeddingLedgerRepository` 주입(137행 부근).
- `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/AdminApartmentRepository.java` -- `insertManual`이 `RETURNING id, rag_version`을 돌려주게 한다(반환 record). 수정용 잠금 조회 `lockForUpdate(id)`(source, rag_version)를 추가한다. `updateManual`에 증가식(CAST 포함)과 `RETURNING rag_version`을 넣고 반환을 `Optional<Integer>`로 바꾼다. `lockSource`는 `convert`가 그대로 쓴다.
- `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/AdminApartmentService.java` -- `register`·`update` 트랜잭션 블록 안에서 원장 요청. 생성자 인자 추가. javadoc에 RAG 원장 한 줄.
- `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/merge/ApartmentKaptAliasRepository.java` -- `applyAliasTotals(long)`에 `rag_version = a.rag_version + 1`과 `RETURNING a.rag_version`. 반환을 `Optional<Integer>`(바뀐 경우 새 버전)로 바꾼다. javadoc "식은 ApartmentSyncWriter와 같아야 한다"에 버전 증가 포함.
- `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/merge/ApartmentMergeService.java` -- `mergeInTransaction`에서 `applyAliasTotals` 결과가 있으면 대표 id로 원장 요청(204행 부근). 생성자 인자 추가.
- `backend/src/main/java/com/ssafy/ssabangpalbang/demoseed/DemoSeedResetService.java` -- `PRESERVED_TABLES`에 `rag_embedding_ledger` 추가, javadoc 보존 목록 갱신.
- `contracts/batch-009/apartment_rag_fields.json` -- (신규) 문서 필드 정본(내용은 Contracts).
- `backend/src/test/resources/contracts/batch-009/apartment_rag_fields.json` -- (신규) 위 파일의 바이트 동일 복사본(Jenkins는 backend context만 COPY한다, `ChatbotAiContractFixtureTest` 관례).
- `backend/src/test/java/com/ssafy/ssabangpalbang/batch/rag/RagEmbeddingLedgerRepositoryPostgresTest.java` -- (신규) 원장 요청 규칙·제약·트랜잭션 확인.
- `backend/src/test/java/com/ssafy/ssabangpalbang/batch/apartment/ApartmentSyncWriterPostgresTest.java` -- 생성자 인자 추가, 버전·원장 시나리오, 롤백 양방향.
- `backend/src/test/java/com/ssafy/ssabangpalbang/batch/apartment/ApartmentSyncAliasPostgresTest.java` -- 병합 합계 경로의 버전·원장.
- `backend/src/test/java/com/ssafy/ssabangpalbang/batch/apartment/ApartmentSyncJobPostgresTest.java` -- 적재 성공과 원장 상태가 독립인지 확인.
- `backend/src/test/java/com/ssafy/ssabangpalbang/apartment/admin/AdminApartmentServicePostgresTest.java` -- 생성자(122행 `service(...)`) 인자 추가, 등록·수정 버전·원장, 원장 실패 롤백.
- `backend/src/test/java/com/ssafy/ssabangpalbang/apartment/admin/merge/ApartmentMergeServicePostgresTest.java` -- 생성자(730행) 인자 추가, 병합 합계 버전·원장.
- `backend/src/test/java/com/ssafy/ssabangpalbang/apartment/admin/relink/AdminChangeExclusivityTest.java` -- `ApartmentMergeService` 생성자(228행) 인자 추가.
- `backend/src/test/java/com/ssafy/ssabangpalbang/quality/Be033ErdV7ConstraintPostgresTest.java` -- 매니페스트(`EXPECTED_UNIQUES`, `EXPECTED_CHECKS`, `laterCheckFragments()`, `EXPECTED_INDEXES`, `EXPECTED_INDEX_DEFINITIONS`)에 V81 제약·인덱스 추가.
- `ai/tests/test_rag_embedding_contract.py` -- (신규) `ApartmentRow` 필드와 계약 JSON 일치, backend 복사본 바이트 동일.
- `docs/ERD.md` -- "아파트·실거래 배치 적재" 아래 `### V81 RAG 임베딩 원장 (S15P31F104-232)` 추가, `apartment.rag_version` 설명.
- `docs/BATCH_INGEST.md` -- 머리말 정본 목록과 1절 표에 V81 추가, 8.4·8.10에 버전 증가 한 줄씩, 새 `## 17. RAG 임베딩 원장 (S15P31F104-232)`(Contracts 요약, 상태 전이, 233·234 계약 위치).

변경하지 않는 것(확인함): `ApartmentSyncProcessor`, `ApartmentSnapshotRepository`, `apartment/domain/Apartment.java`(JPA 엔티티는 `rag_version`을 매핑하지 않는다. JPA INSERT는 DB 기본값 1을 받는다. 엔티티는 테스트에서만 생성), `ApartmentReferenceMover`(원장은 FK 없는 `target_id`라 옮기지 않는다), `ApartmentTransferService`(아파트 필드를 바꾸지 않는다), `ReportRagIndexListener`, `ai/app/**`.

## Contracts

### DB: `V81__add_rag_embedding_ledger.sql`

**`apartment` 컬럼 추가(기존 행은 기본값 1):**

| 컬럼 | 타입 | 제약 | 의미 |
|---|---|---|---|
| `rag_version` | `INTEGER NOT NULL DEFAULT 1` | `ck_apartment_rag_version CHECK (rag_version >= 1)` | RAG 문서 버전. 7개 문서 필드가 실제로 바뀔 때만 +1. 같은 버전이면 7개 필드 값이 같다(앱 경로 기준) |

**`rag_embedding_ledger` (신규):**

| 컬럼 | 타입 | NULL | 기본값 | 의미 / 누가 쓰나 |
|---|---|---|---|---|
| `id` | `BIGSERIAL PK` | N | | |
| `target_type` | `VARCHAR(20)` | N | | 대상 유형. 지금은 `APARTMENT`만(Java enum이 제한) |
| `target_id` | `BIGINT` | N | | 대상 id(`apartment.id`). FK 없음(대상이 삭제돼도 행은 남는다, 유형이 여럿일 수 있다) |
| `requested_version` | `INTEGER` | N | | 색인이 필요한 최신 문서 버전. 232 요청만 올린다(단조 증가) |
| `completed_version` | `INTEGER` | Y | | 마지막으로 색인 완료된 버전(234가 AI 응답 `indexedVersion`으로 기록) |
| `status` | `VARCHAR(20)` | N | `'PENDING'` | `PENDING`/`PROCESSING`/`DONE`/`FAILED` |
| `attempt_count` | `INTEGER` | N | `0` | 현재 요청 버전에 대한 시도 횟수(234가 선점 시 +1, 232 새 버전 반영 시 0) |
| `next_attempt_at` | `TIMESTAMPTZ` | N | `now()` | `PENDING`일 때 이 시각 이후 선점 가능. 다른 상태에서는 의미 없음 |
| `attempt_id` | `UUID` | Y | | 234 선점 시 발급하는 시도 식별자. 완료·실패 갱신은 이 값이 같을 때만 한다 |
| `lease_expires_at` | `TIMESTAMPTZ` | Y | | 234 처리 임대 만료 시각. 지나면 다른 실행기가 다시 선점 |
| `last_error_code` | `VARCHAR(50)` | Y | | 마지막 실패 코드(값 목록은 234가 정함). 비밀·원문 금지 |
| `last_error` | `VARCHAR(500)` | Y | | 마지막 실패 요약(500자 절단). 서비스 키·DB 계정·문서 원문 금지 |
| `created_at` | `TIMESTAMPTZ` | N | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | N | `now()` | 원장 행이 바뀔 때마다 갱신 |
| `completed_at` | `TIMESTAMPTZ` | Y | | 마지막 색인 완료 시각 |

제약 이름과 정의(Be033 매니페스트와 맞춘다):
- `uk_rag_embedding_ledger_target UNIQUE (target_type, target_id)`
- `ck_rag_embedding_ledger_target_type CHECK (target_type ~ '^[A-Z][A-Z_]{0,19}$')`: 형식만 검사한다(이유는 Design Notes D3).
- `ck_rag_embedding_ledger_target_id CHECK (target_id >= 1)`
- `ck_rag_embedding_ledger_status CHECK (status IN ('PENDING', 'PROCESSING', 'DONE', 'FAILED'))`
- `ck_rag_embedding_ledger_versions CHECK (requested_version >= 1 AND (completed_version IS NULL OR (completed_version >= 1 AND completed_version <= requested_version)))`
- `ck_rag_embedding_ledger_attempt_count CHECK (attempt_count >= 0)`
- `ck_rag_embedding_ledger_lease CHECK ((status = 'PROCESSING' AND attempt_id IS NOT NULL AND lease_expires_at IS NOT NULL) OR (status <> 'PROCESSING' AND attempt_id IS NULL AND lease_expires_at IS NULL))`
- `ck_rag_embedding_ledger_done CHECK (status <> 'DONE' OR (completed_version = requested_version AND completed_at IS NOT NULL))`
- `ck_rag_embedding_ledger_failed CHECK (status <> 'FAILED' OR last_error_code IS NOT NULL)`
- 인덱스 `idx_rag_embedding_ledger_ready ON rag_embedding_ledger (status, next_attempt_at, id)`: 234 선점(PENDING·만료 PROCESSING)과 235 상태별 건수 조회에 쓴다.
- 각 컬럼에 `COMMENT ON COLUMN`을 단다(위 "의미" 열).
- 기존 행 처리: `apartment` 기존 행은 `rag_version=1`(PG11+ 상수 기본값이라 테이블을 다시 쓰지 않는다). 원장 백필은 없다(Q2-A). DML이 없으므로 게이트 `classify()` 결과는 빈 목록이어야 한다.

### 상태 전이(232 요청 + 234 계약)

| 현재 | 사건 | 다음 | 바뀌는 컬럼 | 구현 |
|---|---|---|---|---|
| (행 없음) | 요청 v | PENDING | `requested_version=v, attempt_count=0, next_attempt_at=now()` | 232 |
| PENDING / DONE / FAILED | 요청 v > `requested_version` | PENDING | `requested_version=v, attempt_count=0, next_attempt_at=now(), updated_at`(`completed_*`, `last_error*` 유지) | 232 |
| PROCESSING | 요청 v > `requested_version` | PROCESSING | `requested_version=v, updated_at`만 | 232 |
| any | 요청 v ≤ `requested_version` | 그대로 | 없음 | 232 |
| PENDING(`next_attempt_at ≤ now`) 또는 PROCESSING(`lease_expires_at ≤ now`) | 선점 | PROCESSING | 새 `attempt_id`, `lease_expires_at=now()+임대`, `attempt_count+1` | 234 |
| PROCESSING(`attempt_id` 일치) | AI `INDEXED`/`UNCHANGED`, `indexedVersion = requested_version` | DONE | `completed_version=indexedVersion, completed_at=now()`, `attempt_id/lease=NULL`, `last_error*=NULL` | 234 |
| PROCESSING(`attempt_id` 일치) | AI 성공, `indexedVersion < requested_version`(처리 중 새 버전) | PENDING | `completed_version=indexedVersion, completed_at=now(), attempt_count=0, next_attempt_at=now()`, `attempt_id/lease=NULL` | 234 |
| PROCESSING(`attempt_id` 일치) | 재시도 가능 오류, 상한 이하 | PENDING | `next_attempt_at=now()+backoff`, `last_error_code/last_error`, `attempt_id/lease=NULL` | 234 |
| PROCESSING(`attempt_id` 일치) | 영구 오류 또는 상한 초과 | FAILED | `last_error_code/last_error`, `attempt_id/lease=NULL`(단, 선점 이후 `requested_version`이 올랐으면 FAILED 대신 PENDING·`attempt_count=0`) | 234 |
| PROCESSING(`attempt_id` 불일치) | 늦게 온 응답 | 그대로 | 없음(0행 갱신 → 무시) | 234 |

- 234 완료·실패 UPDATE는 항상 `WHERE id=? AND status='PROCESSING' AND attempt_id=?` 조건으로 한다. DONE/PENDING 판정은 같은 UPDATE 안에서 현재 `requested_version`과 비교해 정한다(232 요청과 경쟁해도 잃는 갱신이 없게).
- AI가 `TARGET_NOT_FOUND`(아파트 삭제·병합 흡수)를 돌려줄 때의 상태는 234에서 정한다(추천: FAILED + `last_error_code='TARGET_NOT_FOUND'`, 삭제 단지 정리 이슈가 이 행을 쓴다).

### 앱 쓰기 경로(232 구현)

7개 필드 비교식(배치 UPSERT, `ON CONFLICT DO UPDATE SET` 안, `a.`는 기존 행):
```sql
rag_version = a.rag_version + CASE WHEN (
    a.name, a.address, a.district_name, a.dong_name,
    a.household_count, a.completion_year_month, a.parking_space_count
) IS DISTINCT FROM (
    EXCLUDED.name,
    COALESCE(EXCLUDED.address, a.address),
    COALESCE(EXCLUDED.district_name, a.district_name),
    COALESCE(EXCLUDED.dong_name, a.dong_name),
    COALESCE(EXCLUDED.household_count, a.household_count),
    COALESCE(EXCLUDED.completion_year_month, a.completion_year_month),
    COALESCE(EXCLUDED.parking_space_count, a.parking_space_count)
) THEN 1 ELSE 0 END
```
- 기존 `WHERE a.source = 'KAPT' AND (11개 필드) IS DISTINCT FROM (...)`는 그대로 둔다. 7개는 11개에 포함되므로 문서 변경은 반드시 UPDATE 대상이 된다.
- 이전 버전은 같은 문장의 CTE로 얻는다. 첫 파라미터는 이번 UPSERT 단지코드 배열이다.
  ```sql
  WITH previous AS (
      SELECT id, rag_version FROM apartment WHERE complex_code = ANY (?)
  ), upserted AS (
      INSERT INTO apartment AS a (...) VALUES ... ON CONFLICT (complex_code) DO UPDATE SET ... WHERE ...
      RETURNING a.id, a.complex_code, a.rag_version, (a.xmax = 0) AS inserted
  )
  SELECT u.id, u.complex_code, u.rag_version, u.inserted, p.rag_version AS previous_rag_version
  FROM upserted u LEFT JOIN previous p ON p.id = u.id
  ```
  요청 대상: `inserted` 이거나 `rag_version > previous_rag_version`. `insertedCodes`/`updatedCodes` 계산은 지금과 같다.
- 배치 `ALIAS_TOTALS_SQL`과 관리자 `ApartmentKaptAliasRepository.applyAliasTotals`: `SET ..., rag_version = a.rag_version + 1`, `RETURNING a.id, a.rag_version`. 기존 WHERE가 세대수·주차 변경만 걸러내고, 두 필드 모두 문서 필드이므로 반환된 행은 모두 요청 대상이다.
- 관리자 `insertManual`: `RETURNING id, rag_version` → 요청(v1).
- 관리자 `updateManual`: `SET rag_version = rag_version + CASE WHEN (name, address, district_name, dong_name, household_count, completion_year_month, parking_space_count) IS DISTINCT FROM (CAST(? AS VARCHAR), CAST(? AS VARCHAR), CAST(? AS VARCHAR), CAST(? AS VARCHAR), CAST(? AS INTEGER), CAST(? AS VARCHAR), CAST(? AS INTEGER)) THEN 1 ELSE 0 END, ...` + `RETURNING rag_version`. 행 비교식의 NULL 파라미터는 타입을 추론할 수 없어 CAST가 필요하다(`ALIAS_UPDATE_ROW` 관례). 이전 버전은 같은 트랜잭션의 `lockForUpdate`(`SELECT source, rag_version ... FOR UPDATE`)로 얻고, 새 버전이 더 클 때만 요청한다.
- `RagEmbeddingLedgerRepository.request` SQL:
  ```sql
  INSERT INTO rag_embedding_ledger AS l (target_type, target_id, requested_version, status, attempt_count,
                                         next_attempt_at, created_at, updated_at)
  VALUES (?, ?, ?, 'PENDING', 0, now(), now(), now()), ...
  ON CONFLICT (target_type, target_id) DO UPDATE SET
      requested_version = EXCLUDED.requested_version,
      status = CASE WHEN l.status = 'PROCESSING' THEN l.status ELSE 'PENDING' END,
      attempt_count = CASE WHEN l.status = 'PROCESSING' THEN l.attempt_count ELSE 0 END,
      next_attempt_at = CASE WHEN l.status = 'PROCESSING' THEN l.next_attempt_at ELSE now() END,
      updated_at = now()
  WHERE l.requested_version < EXCLUDED.requested_version
  ```
  빈 맵이면 SQL을 실행하지 않는다. 반환값은 영향 행 수다(로그·테스트용).

### 공유 계약 파일 `contracts/batch-009/apartment_rag_fields.json`(backend 복사본과 바이트 동일, UTF-8, LF, 끝 개행 1개)

```json
{
  "contract": "batch-009-apartment-rag-document",
  "targetType": "APARTMENT",
  "versionColumn": "apartment.rag_version",
  "documentFields": [
    "name",
    "address",
    "district_name",
    "dong_name",
    "household_count",
    "completion_year_month",
    "parking_space_count"
  ]
}
```

### AI 색인 요청 식별자·버전(233이 구현하고 234가 호출. 232에서 확정)

- 경로와 내부 인증 방식은 233에서 정한다. 기존 `POST /internal/v1/rag/reports/{reportId}`와 같은 `/internal/v1/rag` 아래에 둔다.
- 요청 본문(JSON, camelCase):

| 필드 | 타입 | NULL | 의미 |
|---|---|---|---|
| `targetType` | string | N | `"APARTMENT"`(원장 `target_type`) |
| `targetId` | integer(int64, ≥1) | N | 원장 `target_id` = `apartment.id` |
| `version` | integer(int32, ≥1) | N | 234가 선점할 때 읽은 원장 `requested_version` |

- 버전 의미: AI는 요청 `version`의 문서가 아니라 **현재 `apartment` 행**으로 문서를 만들고, 그때 읽은 `apartment.rag_version`을 색인 버전으로 저장·반환한다. 원본 변경과 원장 요청이 한 트랜잭션에 커밋되므로 항상 `apartment.rag_version ≥ version`이다. 늦게 온 이전 버전 요청이 최신 문서를 덮지 않게 하는 저장 규칙(색인 버전·해시 컬럼)은 233에서 만든다.
- 234가 필요로 하는 응답 최소 필드(233은 필드를 더할 수 있지만 이름·의미를 바꾸지 않는다):

| 필드 | 타입 | NULL | 의미 |
|---|---|---|---|
| `targetType` | string | N | 요청 값 |
| `targetId` | int64 | N | 요청 값 |
| `outcome` | string | N | `INDEXED`(임베딩함) / `UNCHANGED`(해시·모델·형식 동일해 생략) / `TARGET_NOT_FOUND`(아파트 없음) |
| `indexedVersion` | int32 | Y | 색인(또는 확인)한 `apartment.rag_version`. `TARGET_NOT_FOUND`면 null |

- 오류 분류(234 재시도 판정): HTTP 5xx·타임아웃·연결 실패는 재시도 가능, 4xx는 영구 오류다. 오류 코드 이름은 233이 정한다.

### 레이어별 맞출 곳

- **backend-dev(232):** 위 마이그레이션, 원장 Repository, 5개 쓰기 경로, 데모 리셋 보존, 테스트, 계약 파일 2벌.
- **ai-dev(232):** `ai/tests/test_rag_embedding_contract.py`만 추가한다. 운영 코드 변경 없음. 233에서는 위 요청·응답 필드와 버전 의미를 그대로 구현하고 `apartment.rag_version`을 읽는다.
- **frontend-dev:** 변경 없음.
- REST(`docs/API.md`): 변경 없음.

## Tasks & Acceptance

**Execution:**
- [ ] [backend] `backend/src/main/resources/db/migration/V81__add_rag_embedding_ledger.sql` -- Contracts DB 절대로 작성한다. 작성 직전 `V81` 미사용을 다시 확인한다(Q3).
- [ ] [backend] `batch/rag/RagTargetType.java`, `batch/rag/RagEmbeddingLedgerRepository.java` -- 신규. 트랜잭션 확인, 대상별 최대 버전 합치기, `target_id` 오름차순, 빈 입력이면 실행하지 않음.
- [ ] [backend] `batch/apartment/ApartmentSyncWriter.java` -- CTE UPSERT, 증가식, 합계 재계산 `RETURNING`, 원장 요청 단계 추가. `WriteResult` 의미는 유지.
- [ ] [backend] `batch/apartment/ApartmentSyncJobConfig.java` -- 빈 주입.
- [ ] [backend] `apartment/admin/AdminApartmentRepository.java`, `AdminApartmentService.java` -- 등록·수정 경로(Q4 승인 기준). `convert`는 바꾸지 않는다.
- [ ] [backend] `apartment/admin/merge/ApartmentKaptAliasRepository.java`, `ApartmentMergeService.java` -- 병합 합계 경로(Q4 승인 기준).
- [ ] [backend] `demoseed/DemoSeedResetService.java` -- 보존 목록에 추가.
- [ ] [backend] `contracts/batch-009/apartment_rag_fields.json`, `backend/src/test/resources/contracts/batch-009/apartment_rag_fields.json` -- Contracts 내용 그대로, 바이트 동일.
- [ ] [backend] `batch/rag/RagEmbeddingLedgerRepositoryPostgresTest.java` -- 신규. 아래 AC 1, 7~11, 13.
- [ ] [backend] `ApartmentSyncWriterPostgresTest.java` -- AC 2~6, 12, 14, 15. 계약 JSON의 `documentFields`를 classpath에서 읽어 필드마다 "그 필드만 바꾼 Upsert → 버전 +1"을 검사한다. 필드→Upsert 변경 매핑이 계약 목록을 정확히 덮는지도 단언한다. `@AfterEach`에서 `rag_embedding_ledger`를 비운다.
- [ ] [backend] `ApartmentSyncAliasPostgresTest.java` -- AC 6.
- [ ] [backend] `ApartmentSyncJobPostgresTest.java` -- AC 16.
- [ ] [backend] `AdminApartmentServicePostgresTest.java` -- AC 17~19(필드별 검사는 계약 JSON 기준).
- [ ] [backend] `ApartmentMergeServicePostgresTest.java`, `AdminChangeExclusivityTest.java` -- 생성자 인자 추가, AC 20.
- [ ] [backend] `quality/Be033ErdV7ConstraintPostgresTest.java` -- V81 UNIQUE 1(`rag_embedding_ledger(target_type,target_id)`), CHECK 9(`apartment` 1 + 원장 8, 정의 조각 포함), 명시적 INDEX 1(`idx_rag_embedding_ledger_ready`)을 매니페스트에 반영. UNIQUE 백킹 인덱스를 따로 적는지는 기존 매니페스트 규칙을 따른다.
- [ ] [ai] `ai/tests/test_rag_embedding_contract.py` -- 신규. (1) `dataclasses.fields(ApartmentRow)`에서 `id`, `updated_at`을 뺀 이름 목록(순서 포함)이 `contracts/batch-009/apartment_rag_fields.json`의 `documentFields`와 같다. (2) `normalize_apartment`가 7개 필드를 하나씩 바꿀 때마다 결과 문자열이 바뀐다(None→값 포함). (3) 루트 정본과 `backend/src/test/resources/contracts/batch-009/` 복사본의 SHA-256이 같다(`test_chatbot_schema.py` 33행 관례).
- [ ] [docs] `docs/ERD.md`, `docs/BATCH_INGEST.md` -- Code Map 설명대로.

**Acceptance Criteria:**
1. Given 빈 원장, when `request(APARTMENT, {10:1})`, then `(APARTMENT,10)` 1행이 `requested_version=1, status='PENDING', attempt_count=0, completed_version IS NULL, attempt_id IS NULL`이다.
2. Given 새 단지 `T232-1`, `T232-2`, when 한 Chunk로 기록, then 두 아파트 모두 `rag_version=1`이고 원장 2행이 각각 `requested_version=1, PENDING`이다. `WriteResult(2,2,0,0)`은 기존과 같다.
3. Given 2번 상태, when 같은 값으로 다시 기록, then `WriteResult(2,0,0,0)`, 원장 행 수 2, 각 행 `updated_at`·`requested_version` 불변.
4. Given `T232-1`(v1), when 경도만 127.03→127.04로 바꿔 기록, then `WriteResult.updated=1`, `rag_version=1`, 원장 불변.
5. Given `T232-1`(v1), when 계약 `documentFields` 7개 중 하나만 바꿔 기록(필드마다 반복), then 매번 `rag_version`이 1 오르고 원장 `requested_version`이 그 값, `status='PENDING'`이다. 새 값 null로 기록하면 버전·원장이 불변이다.
6. Given 병합 대표 아파트(별칭 PRIMARY+ABSORBED, v1), when 흡수 단지코드 세대수가 바뀐 `AliasUpdate`를 기록, then 대표 `household_count`가 새 합계, `rag_version=2`, 원장 `requested_version=2`. When 흡수 단지코드 이름만 바뀌면, then 대표 버전·원장 불변.
7. Given 원장 `DONE, requested=2, completed=2, completed_at=t`, when `request(…,3)`, then `requested_version=3, status='PENDING', attempt_count=0, completed_version=2, completed_at=t`.
8. Given 원장 `PROCESSING, requested=2, attempt_id=U, lease_expires_at=L, attempt_count=1`, when `request(…,3)`, then `requested_version=3`이고 `status='PROCESSING', attempt_id=U, lease_expires_at=L, attempt_count=1`이다.
9. Given 원장 `FAILED, attempt_count=5, last_error_code='X'`, when `request(…,4)`(기존 3), then `PENDING, attempt_count=0, last_error_code='X'`.
10. Given 원장 `requested=3`, when `request(…,3)` 또는 `request(…,2)`, then 반환 0, 행 불변.
11. Given 트랜잭션 없음, when `request` 호출, then `IllegalStateException`, 원장 행 없음.
12. Given Chunk(UPSERT `T232-1` 신규 + 300자 초과 gap_key 결손), when 기록, then `DataAccessException`이 나고 아파트 0행, 원장 0행이다("요청만 남는 경우").
13. Given 아래 값, when 직접 INSERT/UPDATE, then CHECK 위반(SQLState 23514)이다: `status='X'`, `requested_version=0`, `completed_version > requested_version`, `status='PROCESSING' AND attempt_id IS NULL`, `status='DONE' AND completed_version <> requested_version`, `status='FAILED' AND last_error_code IS NULL`, `status='PENDING' AND attempt_id IS NOT NULL`. `(target_type,target_id)` 중복은 23505다.
14. Given 원장 요청에서 예외를 던지는 `RagEmbeddingLedgerRepository` 대역, when 신규 `T232-1` Chunk 기록, then 예외가 전파되고 아파트 0행이다("데이터만 커밋되고 요청 누락").
15. Given 2~5번 실행 뒤, then 불변식 쿼리 `SELECT count(*) FROM apartment a LEFT JOIN rag_embedding_ledger l ON l.target_type='APARTMENT' AND l.target_id=a.id WHERE a.complex_code LIKE 'T232-%' AND (l.id IS NULL OR l.requested_version <> a.rag_version)` 결과가 0이다.
16. Given 적재 Job 1회 성공(신규 N건), then `apartment_ingest_task.status='DONE'`이고 원장은 N행 모두 `PENDING`이다. 원장 한 행을 `FAILED`(`last_error_code='TEST'`)로 바꾼 뒤 같은 데이터로 다시 실행해도 Job은 성공하고 원장은 `FAILED` 그대로다.
17. Given 관리자 수동 등록 성공, then 새 아파트 `rag_version=1`, 원장 PENDING v1이다.
18. Given MANUAL 단지(v1), when 계약 7개 필드 중 하나만 바꿔 `update`(필드마다), then `rag_version` +1, 원장 요청. When 좌표·`legalDongCode`·`sourceNote`만 바꾸면, then 버전·원장 불변(`legalDongCode`를 바꿀 때는 `districtName`, `dongName` 입력을 그대로 둔다).
19. Given 원장 요청에서 예외를 던지는 대역, when 수동 등록·수정, then 아파트 행이 생기지 않거나 수정 전 값 그대로다.
20. Given 대표 합계가 바뀌는 병합, then 대표 `rag_version` +1, 원장 요청 1건. 흡수 아파트의 기존 원장 행은 그대로다. 합계가 같은 병합이면 원장 불변이다.
21. Given V81 파일, when `flyway_history_gate.classify()`, then 빈 목록(사람 검토 없이 게이트 통과).
22. Given AI 테스트, then `documentFields`와 `ApartmentRow` 필드가 같고 두 계약 파일의 SHA-256이 같다.

## Spec Change Log

- 2026-10-28: 초안 승인. Q1~Q5 모두 추천안으로 확정(status draft → approved).

## Design Notes

**코드 확인 결과(요청 1~4):**

1. **배치 UPSERT 변경 판정**(`ApartmentSyncWriter` 51~93행): 이미 `WHERE a.source='KAPT' AND (11개 필드) IS DISTINCT FROM (EXCLUDED/COALESCE 11개)`로 "값이 실제로 바뀐 행만 UPDATE"하고, `RETURNING (a.xmax = 0)`으로 INSERT/UPDATE를 나눈다. 11개에는 좌표·`district_code`·`legal_dong_code`가 들어 있다. 그래서 기존 `updated` 카운터만으로는 문서 변경을 알 수 없고, 7개 부분 집합을 따로 비교해야 한다. PostgreSQL 17(`infra/docker-compose.*.yml` 이미지 `17-vector-postgis`)은 `RETURNING`에서 OLD 값을 못 읽는다(PG18 기능). 그래서 이전 버전은 같은 문장의 CTE로 읽는다. null 유지 규칙은 비교 전에 `COALESCE`가 적용되므로 null 입력은 버전을 올리지 않는다.
   - 병합 경로: 별칭 단지코드는 `apartment_kapt_alias`만 UPDATE한다(문서 무관). PRIMARY는 `withoutTotals`로 세대수·주차를 null로 넘기므로 UPSERT에서는 그 두 필드가 바뀌지 않는다. 대신 Chunk 끝 `ALIAS_TOTALS_SQL`(130~146행)이 대표의 `household_count`·`parking_space_count`(둘 다 문서 필드)를 바꾼다. 그래서 이 문장에도 버전 증가가 필요하다. ABSORBED는 `apartment` 행이 없다.
   - 트랜잭션: Step은 `.chunk(chunkSize, transactionManager)`(`ApartmentSyncJobConfig` 92행)이고 fault-tolerant(skip)가 아니다. Writer의 모든 JdbcTemplate 호출은 그 Chunk 트랜잭션에 묶인다(기존 `Chunk_기록이_실패하면_아파트_결손_해결_카운터가_모두_롤백된다` 테스트로 확인된 동작). 원장 요청도 Writer 안에서 같은 JdbcTemplate으로 하므로 같은 트랜잭션이다.
2. **관리자 수정**(`apartment/admin/`): `AdminApartmentService.update` → `AdminApartmentRepository.updateManual`이 `source='MANUAL'` 단지의 7개 필드(name, address, district_name, dong_name, household_count, completion_year_month, parking_space_count)를 포함한 전 필드를 SET한다. 값이 같아도 UPDATE한다. **KAPT 단지는 수정할 수 없다**(409 `APARTMENT_SOURCE_READ_ONLY`). 그 밖에 7개 필드를 바꾸는 관리자 경로는 `insertManual`(수동 등록, 신규)과 `ApartmentKaptAliasRepository.applyAliasTotals`(병합, 대표 합계)다. `convertToKapt`는 `complex_code`·`source`·`updated_by`만, 이관(`transfer/`)은 참조 이전과 삭제만 한다. main 코드에 JPA `Apartment` 저장은 없다(`Apartment.create`는 테스트에서만 쓴다). 앱 밖 경로로는 로컬 데모 SQL `backend/src/main/resources/db/local/asdf-report-demo.sql`의 직접 INSERT가 있고, 이것은 원장을 거치지 않는다(Deferred).
3. **Flyway 번호**: 최신 V80, V75 결번(V76·V77은 BM 사진 작업이 V74·V75에서 재번호한 것, `docs/ERD.md` 14행). 로컬 브랜치·원격 ref 전체에서 V75와 V81 이상은 없다. 게이트가 out-of-order를 막으므로 V75는 쓰지 않고 V81을 쓴다(Q3).
4. **테스트 관례**: `@Tag("postgres")` + Testcontainers `Be033PostgresContainerFactory` + Flyway 전체 migrate, `./gradlew postgresTest`(Docker 필요, `maxParallelForks=1`). Writer 테스트는 `TransactionTemplate.execute`로 Chunk 트랜잭션을 흉내 낸다. 누락/요청만 남는 경우는 AC 12(원장 뒤 단계 실패 → 둘 다 롤백), AC 14·19(원장 단계 실패 → 원본 롤백), AC 15(커밋 뒤 불변식)로 확인한다. 스키마 제약은 `Be033ErdV7ConstraintPostgresTest` 매니페스트가 전수 비교한다.

**D1. 앱 SQL vs DB 트리거(Q1).** 트리거(`BEFORE UPDATE`로 버전 계산, `AFTER INSERT OR UPDATE`로 원장 UPSERT)는 모든 경로를 자동으로 덮고 비교식이 한 곳에 모인다는 장점이 있다. 그래도 기각한다. 이유는 셋이다. (1) CD 게이트가 `$` 본문과 `EXECUTE`·`UPDATE`가 든 `CREATE TRIGGER`를 비추가형으로 막는다(`flyway_history_gate.py` `BLOCKED`, `strip_sql`). 그래서 배포마다 사람이 운영 호스트 `/etc/f104-reviewed-migrations.sha256`에 파일 해시를 등록해야 한다. 2026-10-27 V76 때 이 문제로 develop 배포가 멈췄다(`docs/ops/F104_CD_RECOVERY_STATUS.md` 178~180행). (2) 트리거 함수를 고칠 때마다 같은 검토가 다시 필요하다. (3) `apartment`에 숨은 쓰기가 생겨 모든 postgres 테스트에 원장 부작용이 퍼진다. 대가로 앱 경로 5곳에 같은 규칙을 넣어야 한다. 이 위험은 계약 JSON을 기준으로 필드별 테스트(AC 5·18·22)와 BATCH_INGEST.md 규칙 문구("7개 필드를 바꾸는 SQL은 버전 증가와 원장 요청을 같은 트랜잭션에서")로 줄인다. 앱 밖 직접 SQL은 버전을 올리지 않는다. 이것은 알려진 한계이고, 보정은 `index_public` 전체 색인으로 한다.

**D2. 234용 선점·임대·시도 컬럼을 232에 넣는 이유.** (1) 232의 요청 규칙이 PROCESSING 행에서 시도 식별자·임대를 건드리지 않아야 한다. 그래서 컬럼 의미가 지금 정해져 있어야 한다. (2) 불변식(`ck_..._lease`, `ck_..._done`)을 처음부터 걸 수 있다. (3) 나중에 CHECK를 바꾸려면 `DROP CONSTRAINT`가 필요한데, 게이트가 `DROP`을 막는다. 컬럼을 추가하는 것은 게이트가 허용하지만 제약 재정의는 어렵다. 그래서 최종 형태를 지금 확정한다. 모두 NULL 허용이거나 기본값이 있는 추가형이라 232 동작에 비용이 없다. `leased_by`(실행기 이름)는 넣지 않는다. 시도 식별자로 충분하고, 필요하면 234가 추가형으로 더한다.

**D3. `target_type` CHECK를 형식 검사로 둔 이유.** 결정 1은 나중에 `REPORT` 등을 받을 수 있게 둘 것을 요구한다. `IN ('APARTMENT')`로 막으면 값을 추가할 때 `DROP CONSTRAINT`가 필요하고, 게이트가 이를 막는다. 그래서 DB는 대문자 형식만 검사하고, 허용 값은 Java `RagTargetType` enum이 제한한다. 지금 `REPORT`를 CHECK 목록에 미리 넣는 것도 피한다. 리포트를 원장에 태우지 않는다는 결정과 어긋나는 신호가 되기 때문이다.

**D4. FAILED·재시도 의미(Q5).** 235의 "상태별 건수"에서 FAILED가 사람이 볼 대상(영구 오류·상한 초과)만 뜻하도록, 재시도 대기는 PENDING에 둔다. 시도 횟수를 선점 시 올리므로 임대가 만료된 시도(실행기 비정상 종료)도 상한에 들어간다.

**D5. 동시성.** 배치와 관리자 변경은 `IngestJobRunner.runExclusive`로 서로 배타다. 배치 Partition은 구(LAWD) 단위이고 병합은 같은 시군구끼리라, 두 Partition이 같은 아파트·원장 행을 건드리지 않는다. 원장 다중 VALUES는 `target_id` 오름차순으로 넣는다. 234의 갱신은 행 1개씩 `attempt_id` 조건으로 한다. CTE의 이전 버전 읽기와 UPSERT 사이에 다른 트랜잭션이 끼어들어도 원장 요청은 "더 큰 버전일 때만" 반영되므로 중복이 생기지 않는다.

**D6. 기존 아파트(Q2-A).** 원장 행이 없는 v1 아파트는 "색인 완료로 간주"한다. 불변식 쿼리(AC 15)는 원장 행이 없는 v1을 위반으로 보지 않도록 232 배포 뒤 생긴 행으로만 범위를 좁혀야 한다. 운영 점검 SQL은 235로 미룬다.

## Verification

**Commands:**
- `cd backend && ./gradlew test` -- 기존 H2·단위 테스트 전부 통과(생성자 변경 컴파일 포함).
- `cd backend && ./gradlew postgresTest --tests '*RagEmbeddingLedger*' --tests '*ApartmentSyncWriter*' --tests '*ApartmentSyncAlias*' --tests '*ApartmentSyncJob*' --tests '*ApartmentSyncManualProtection*' --tests '*AdminApartmentService*' --tests '*ApartmentMergeService*' --tests '*AdminChangeExclusivity*' --tests '*ApartmentReferenceCoverage*' --tests '*Be033ErdV7Constraint*'` -- Docker 필요. 모두 통과.
- `cd backend && ./gradlew postgresTest` -- 전체 postgres 회귀 통과(원장 부작용으로 깨지는 기존 테스트 없음).
- `cd ai && python -m pytest tests/test_rag_embedding_contract.py tests/test_rag_documents.py tests/test_rag_index_api.py -q` -- 통과.
- `python -c "import sys; sys.path.insert(0, 'infra/cd'); import flyway_history_gate as g; print(g.classify(open('backend/src/main/resources/db/migration/V81__add_rag_embedding_ledger.sql', encoding='utf-8').read()))"` (저장소 루트) -- `[]` 출력.
- `cd infra/cd && python -m pytest test_flyway_history_gate.py -q` -- 기존 게이트 테스트 통과(게이트 코드는 바꾸지 않음).

**Manual checks (if no CLI):**
- 로컬 DB(`docs/LOCAL_DEVELOPMENT.md`)에 V81 적용 뒤 `SELECT count(*), min(rag_version), max(rag_version) FROM apartment;`는 전부 1, `SELECT count(*) FROM rag_embedding_ledger;`는 0.
- 한 구로 아파트 동기화를 실행한 뒤 `SELECT status, count(*) FROM rag_embedding_ledger GROUP BY status;`: 같은 구를 다시 실행했을 때 건수가 늘지 않는다.
- 병합 직전에 develop·열린 MR의 `db/migration` 최고 번호를 다시 확인한다(V81 충돌 없음).

## Deferred

- 삭제·병합(흡수)·이관으로 사라진 아파트의 RAG 문서와 남은 원장 행 정리(결정 6, 234의 `TARGET_NOT_FOUND` 처리와 연계).
- 리포트 색인 실패 재시도 없음(결정 6). 원장 `target_type`은 받을 수 있게 열어 둠.
- 챗봇 "최근 N건 목록" 답변(결정 6).
- 운영 정합성 점검 SQL: 요청 누락(`a.rag_version > COALESCE(l.requested_version, 1)` 또는 232 배포 뒤 생성된 아파트인데 원장 행 없음)과 요청만 남음(`l.requested_version > a.rag_version`)을 `backend/src/main/resources/db/ops/batch_ingest_consistency_check.sql`에 넣는다 → 235.
- 앱 밖 직접 SQL(로컬 데모 SQL `db/local/asdf-report-demo.sql`, 운영 수기 SQL)은 `rag_version`을 올리지 않는다. 필요하면 `index_public --all`로 보정한다는 운영 문서 → 235.
- 기존 아파트 백필(Q2에서 B·C를 고르면 운영 SQL 또는 앱 작업으로 별도 처리).
- `.claude/skills/ssbp-backend/references/batch-ingest.md` 요약에 RAG 원장 반영(+ CLAUDE.md 변경 이력) → 235 완료 후 한 번에.
