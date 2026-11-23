# 03 backend-dev 변경 기록 — S15P31F104-232 RAG 임베딩 원장

- 기준: `docs/review/spec-rag-embedding-ledger.md`(approved, Q1~Q5 추천안)
- 브랜치: `feature/S15P31F104-232-rag-embedding-ledger`(커밋하지 않음)

## 1. 변경 파일

### 신규
| 경로 | 설명 |
|---|---|
| `backend/src/main/resources/db/migration/V81__add_rag_embedding_ledger.sql` | `apartment.rag_version INTEGER NOT NULL DEFAULT 1` + `ck_apartment_rag_version`, `rag_embedding_ledger` 테이블(UNIQUE 1·CHECK 8)·`idx_rag_embedding_ledger_ready`·컬럼 COMMENT. 추가형 DDL만 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/rag/RagTargetType.java` | enum `APARTMENT`만 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/rag/RagEmbeddingLedgerRepository.java` | `request(type, Map<Long,Integer>)`, `request(type, long, int)`. 트랜잭션 확인(`isActualTransactionActive`, 아니면 `IllegalStateException`), `target_id` 오름차순 다중 VALUES UPSERT(1000행 단위), 빈 맵 미실행, id·버전 < 1이면 `IllegalArgumentException` |
| `contracts/batch-009/apartment_rag_fields.json` | 문서 필드 정본(스펙 Contracts 그대로) |
| `backend/src/test/resources/contracts/batch-009/apartment_rag_fields.json` | 위와 바이트 동일(UTF-8, LF, 끝 개행 1개). SHA-256 둘 다 `80848c08ad006b80fbb7abe62750b879de42d33f421c61e221842e423c2822f2` |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/rag/RagEmbeddingLedgerRepositoryPostgresTest.java` | AC 1, 7~11, 13 + 다중 대상 정렬, 빈 맵, 인자 검증, `apartment.rag_version` 기본값·CHECK |

### 수정 (main)
| 경로 | 설명 |
|---|---|
| `batch/apartment/ApartmentSyncWriter.java` | UPSERT를 `WITH previous ... , upserted AS (INSERT ... RETURNING a.id, a.complex_code, a.rag_version, (a.xmax=0))` CTE로 감싸 이전 버전 조회, `ON CONFLICT DO UPDATE SET`에 7개 필드 증가식 추가(기존 11개 WHERE 유지). `ALIAS_TOTALS_SQL`에 `rag_version = a.rag_version + 1`·`RETURNING a.id, a.rag_version`, `query`로 실행. 대상별 최대 버전 합친 뒤 합계 재계산 뒤·결손 해결 전에 원장 요청. 생성자 인자 추가, javadoc 단계 추가. `WriteResult` 계산 불변 |
| `batch/apartment/ApartmentSyncJobConfig.java` | `apartmentSyncWriter` 빈에 `RagEmbeddingLedgerRepository` 주입 |
| `apartment/admin/AdminApartmentRepository.java` | `lockForUpdate(id)` → `LockedApartment(source, ragVersion)`, `insertManual` → `InsertedApartment(id, ragVersion)`(`RETURNING id, rag_version`), `updateManual` → `Optional<Integer>`(CAST 포함 증가식 + `RETURNING rag_version`). `lockSource`는 `convert`용으로 그대로 |
| `apartment/admin/AdminApartmentService.java` | 생성자 인자 추가, `register` 트랜잭션 안에서 v1 요청, `update`는 `lockForUpdate`로 이전 버전을 잡고 새 버전이 크면 요청. `convert` 미변경. javadoc 한 줄 |
| `apartment/admin/merge/ApartmentKaptAliasRepository.java` | `applyAliasTotals` 반환 `Optional<Integer>`(바뀐 경우 새 버전), `rag_version + 1`, `RETURNING a.rag_version`. javadoc 갱신 |
| `apartment/admin/merge/ApartmentMergeService.java` | 생성자 인자 추가, `mergeInTransaction`에서 합계가 바뀌면 대표 id로 원장 요청. javadoc 한 줄 |
| `demoseed/DemoSeedResetService.java` | `PRESERVED_TABLES`에 `rag_embedding_ledger`, javadoc 보존 목록 |

### 수정 (test)
| 경로 | 설명 |
|---|---|
| `batch/apartment/ApartmentSyncWriterPostgresTest.java` | 생성자 인자, AC 2~5(계약 JSON classpath 로드 → 필드별 변경, 매핑이 계약 목록과 정확히 같은지 단언, null 유지), NULL→값, AC 12, 14, 15(불변식 쿼리). `@AfterEach`에서 원장 비움 |
| `batch/apartment/ApartmentSyncAliasPostgresTest.java` | AC 6: Writer 빈으로 흡수 단지코드 세대수 변경 → 대표 +1·원장, 이름만 변경 → 불변. 기존 Job 테스트에 대표 +2·원장 최종 버전 1건·재실행 불변 단언 추가 |
| `batch/apartment/ApartmentSyncJobPostgresTest.java` | AC 16(적재 DONE·원장 PENDING 3행, FAILED 행이 재실행 뒤에도 FAILED) |
| `apartment/admin/AdminApartmentServicePostgresTest.java` | 생성자 인자, AC 17~19(필드별 검사는 계약 JSON 기준) |
| `apartment/admin/merge/ApartmentMergeServicePostgresTest.java` | 생성자 인자, AC 20(합계 변경 → 대표 v2·요청 1건·흡수 원장 행 유지, 합계 같으면 원장 0행) |
| `apartment/admin/relink/AdminChangeExclusivityTest.java` | `ApartmentMergeService` 생성자 인자 |
| `quality/Be033ErdV7ConstraintPostgresTest.java` | `EXPECTED_UNIQUES` 1, `EXPECTED_CHECKS`·`EXPECTED_CHECK_FRAGMENTS` 9(apartment 1 + 원장 8), `EXPECTED_INDEXES`·`EXPECTED_INDEX_DEFINITIONS` 1. UNIQUE 백킹 인덱스는 기존 규칙대로 적지 않음 |

### 수정 (docs)
| 경로 | 설명 |
|---|---|
| `docs/ERD.md` | 배치 적재 절 마이그레이션 목록에 V81, mermaid `APARTMENT.rag_version`·`RAG_EMBEDDING_LEDGER`, 데모 리셋 보존 문단, `### V81 RAG 임베딩 원장 (S15P31F104-232)`(제약 표·FK 없음 이유·기존 데이터) |
| `docs/BATCH_INGEST.md` | 머리말 정본 목록·1절 표·데모 리셋 문단에 V81, 8.4·8.10에 버전 증가 한 줄씩, `## 17. RAG 임베딩 원장 (S15P31F104-232)`(17.1 대상·버전, 17.2 쓰기 경로 표, 17.3 요청 규칙, 17.4 상태 전이, 17.5 AI 계약, 17.6 기존 데이터·한계) |

## 2. Task별 완료 여부

| Task | 상태 |
|---|---|
| [backend] V81 마이그레이션(작성 직전 V81 미사용 재확인) | 완료 |
| [backend] `RagTargetType`, `RagEmbeddingLedgerRepository` | 완료 |
| [backend] `ApartmentSyncWriter` | 완료 |
| [backend] `ApartmentSyncJobConfig` | 완료 |
| [backend] `AdminApartmentRepository`/`Service`(convert 미변경) | 완료 |
| [backend] `ApartmentKaptAliasRepository`/`ApartmentMergeService` | 완료 |
| [backend] `DemoSeedResetService` | 완료 |
| [backend] 계약 파일 2벌 | 완료 |
| [backend] `RagEmbeddingLedgerRepositoryPostgresTest` | 완료 |
| [backend] `ApartmentSyncWriterPostgresTest` | 완료 |
| [backend] `ApartmentSyncAliasPostgresTest` | 완료 |
| [backend] `ApartmentSyncJobPostgresTest` | 완료 |
| [backend] `AdminApartmentServicePostgresTest` | 완료 |
| [backend] `ApartmentMergeServicePostgresTest`, `AdminChangeExclusivityTest` | 완료 |
| [backend] `Be033ErdV7ConstraintPostgresTest` | 완료 |
| [docs] `docs/ERD.md`, `docs/BATCH_INGEST.md` | 완료 |
| [ai] `ai/tests/test_rag_embedding_contract.py` | 담당 아님(ai-dev) |

## 3. 실행한 명령과 결과

| 명령 | 결과 |
|---|---|
| `for r in refs/heads refs/remotes ...; git ls-tree ... db/migration \| grep V75\|V8x\|V9x` | 로컬 브랜치·원격 ref 전체에서 V75·V81 이상 없음. 작업 트리 최고 번호 V80. 열린 MR ref는 fetch하지 않아 미확인(병합 직전 재확인 필요, 스펙 Q3) |
| `python -c "...flyway_history_gate as g; print(g.classify(open('backend/.../V81__add_rag_embedding_ledger.sql').read()))"`(저장소 루트) | `[]` (AC 21) |
| `cd backend && ./gradlew compileJava compileTestJava` | 성공 |
| `./gradlew postgresTest --tests '*RagEmbeddingLedger*' --tests '*ApartmentSyncWriter*' --tests '*Be033ErdV7Constraint*'` | 32건 통과, 실패 0(RagEmbeddingLedgerRepositoryPostgresTest 12, ApartmentSyncWriterPostgresTest 15, Be033ErdV7ConstraintPostgresTest 5) |
| `./gradlew postgresTest --tests '*ApartmentSyncAlias*' --tests '*ApartmentSyncJob*' --tests '*ApartmentSyncManualProtection*' --tests '*AdminApartmentService*' --tests '*ApartmentMergeService*' --tests '*AdminChangeExclusivity*' --tests '*ApartmentReferenceCoverage*'` | 73건 통과, 실패 0(AdminApartmentService 26, ApartmentMergeService 19, ApartmentReferenceCoverage 2, AdminChangeExclusivity 2, ApartmentSyncAlias 6, ApartmentSyncJob 14, ApartmentSyncManualProtection 4) |
| `./gradlew test --tests 'com.ssafy.ssabangpalbang.batch.*' --tests 'com.ssafy.ssabangpalbang.apartment.*'` | 75개 클래스 610건 통과, 실패 0 |
| `git diff --check`, CRLF 검사 | 문제 없음 |

Docker 29.9.1이 떠 있어 위 postgres 테스트는 Testcontainers로 실제 실행했다.

## 4. 미실행·미해결

- 전체 `./gradlew test`, 전체 `./gradlew postgresTest`는 지시대로 돌리지 않았다(통합 검증 단계 몫).
- `ai/tests/test_rag_embedding_contract.py`: 이 머신의 시스템 Python에 pytest가 없고 `ai/.venv`도 없어 실행하지 못했다(ai-dev 담당). 계약 파일 내용·바이트 동일성은 위 SHA-256으로만 확인했다.
- `infra/cd/test_flyway_history_gate.py`는 게이트 코드를 바꾸지 않아 돌리지 않았다.
- 열린 MR의 V81 사용 여부는 미확인(병합 직전 재확인).

## 5. 스펙과 다르거나 해석이 필요한 결정

1. **AC 6의 "v1 → 2" 수치:** `ApartmentSyncAliasPostgresTest`는 `setUp`에서 관리자 병합을 실행하고, 그 병합이 대표 세대수 300→500으로 합계를 바꿔 이미 대표가 v2가 된다(이 동작 자체가 Q4·AC 20 경로). 그래서 AC 6 테스트는 절대값 대신 "직전 버전 +1"과 "원장 requested_version = 새 버전"으로 단언했다. 병합 직후 v2·원장 v2는 별도 테스트로 고정했다.
2. **Be033 CHECK 위치:** 스펙은 `laterCheckFragments()`도 언급했지만, 최신 V78~V80 관례대로 `EXPECTED_CHECKS` + `EXPECTED_CHECK_FRAGMENTS`에 넣었다(검증 로직상 두 방식 결과는 같다).
3. **`RagEmbeddingLedgerRepository` 추가 동작:** 스펙에 없는 두 가지를 넣었다. (a) 1000행 단위로 문장을 나눈다(Chunk 1000 기준 파라미터 3000개, 상한 대비 여유. 현재 호출 경로에서는 항상 한 문장). (b) 대상 id·버전이 1 미만이면 `IllegalArgumentException`(DB CHECK보다 먼저 코드 버그로 드러나게). 트랜잭션 확인은 빈 맵보다 먼저 한다.
4. **Writer 요청 조건:** 스펙의 "inserted 이거나 rag_version > previous"에 더해 `previous_rag_version`이 NULL인데 inserted가 아닌 경우(정상 흐름에서는 생기지 않음)도 요청한다. 요청은 "더 큰 버전일 때만" 반영되므로 중복이 생기지 않는다.

## 6. 관찰(범위 밖, 바꾸지 않음)

- `AdminApartmentService.update`는 `register`·`convert`와 달리 `IngestJobRunner.runExclusive` 밖에서 트랜잭션을 실행한다(기존 코드). 스펙 D5는 "배치와 관리자 변경은 runExclusive로 배타"라고 적었지만 수정 경로는 예외다. 수정 대상은 `source='MANUAL'`이고 배치 UPSERT는 `source='KAPT'`만 갱신하므로 같은 아파트·원장 행을 두고 경쟁하지 않는다. 원장 요청도 "더 큰 버전만 반영"이라 손실 갱신이 없다. 필요하면 별도 이슈로 판단.
- 관리자 `applyAliasTotals`에는 배치 `ALIAS_TOTALS_SQL`과 달리 `a.source = 'KAPT'` 조건이 없다(기존 코드, 병합 대표가 MANUAL이면 별칭이 없어 호출되지 않음).

## 7. 다른 레이어 요청

- ai-dev: `ai/tests/test_rag_embedding_contract.py`가 읽을 두 계약 파일은 위 경로에 스펙 Contracts 그대로 있다(SHA-256 `80848c08…22f2`). 이 머신에서 pytest 실행 환경이 없으니 ai 쪽 실행 결과는 ai-dev 보고를 기준으로 한다.
- frontend: 요청 없음. REST(`docs/API.md`) 변경 없음.
