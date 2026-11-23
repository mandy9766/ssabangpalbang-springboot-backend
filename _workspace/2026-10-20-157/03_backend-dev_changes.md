# 03 backend-dev changes — S15P31F104-157 (배치 적재 스키마·중복 방지 설계)

스펙: `docs/review/spec-batch-ingest-schema.md` (approved, frozen 블록 미수정)

## Ask First 조건 점검 (모두 해당 없음 → 진행)

| 조건 | 확인 결과 |
| --- | --- |
| V38/V39 번호 충돌 | 최고 번호 V37. 로컬·`origin/master` 브랜치 모두 V38/V39 없음 |
| spring-batch-core 5.2.x 아님 | Gradle 해석 결과 `spring-batch-core:5.2.6`(runtimeClasspath·testRuntimeClasspath), Boot 3.5.16 BOM |
| 의존성 추가로 `./gradlew test` 깨짐 | 깨지지 않음(아래 결과) |
| 실거래 id 참조 데이터 | 코드상 `apartment_rag_document.source_type`은 `APARTMENT`/`REPORT`만 씀(`ai/app/rag/documents.py` `SourceType`). `apartment_transaction`을 참조하는 FK 없음. 운영 DB 실데이터는 확인 불가 → BATCH_INGEST.md 7절 사전 확인 SQL로 정리 직전 확인하도록 문서화 |
| 스펙에 없는 컬럼·테이블·기존 제약 변경 | 없음. 아래 "스펙과 다르게 한 점" 참조 |

## 변경 파일

| 경로 | 설명 |
| --- | --- |
| `backend/build.gradle` | `spring-boot-starter-batch`, `testImplementation spring-batch-test` 추가 |
| `backend/src/main/resources/application.yaml` | `spring.batch.job.enabled=false`, `spring.batch.jdbc.initialize-schema=never` |
| `backend/src/main/resources/application-test.yaml` | `spring.batch.jdbc.initialize-schema=embedded` + `spring.batch.job.enabled=false`(아래 결정 1) |
| `backend/src/main/resources/db/migration/V38__add_batch_ingest_schema.sql` (신규) | 실거래 컬럼 6개 + match_method CHECK + `(apt_seq)` 인덱스, `apartment_ingest_task`, `transaction_ingest_task`(+마지막 성공 조회 인덱스), `ingest_gap`(CHECK 5개, 부분 UNIQUE, 상태 인덱스), `apartment_match_rule`(UNIQUE, FK 2개), 카운터 의미 포함 `COMMENT ON` |
| `backend/src/main/resources/db/migration/V39__add_spring_batch_metadata.sql` (신규) | spring-batch-core 5.2.6 jar의 `org/springframework/batch/core/schema-postgresql.sql` 원본 그대로 + 출처 버전·sha256 주석. 본문 sha256 `cdbd4e85…cc60`이 jar 원본과 같음 확인 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/BatchIngestSchemaPostgresTest.java` (신규) | `@Tag("postgres")` 11개: target=37 시드 → 최신 적용 보존, 빈 DB 전체 적용, 인덱스 정의, I/O 매트릭스 제약 전부 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/BatchStartupConfigurationTest.java` (신규) | H2 4개: `JobLauncherApplicationRunner` 미등록(기동 시 Job 미실행), `JobRepository` 존재, H2에 `batch_job_instance` 생성, main yaml `job.enabled=false`·`initialize-schema=never`, local/prod yaml이 덮어쓰지 않음 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/quality/Be033ErdV7ConstraintPostgresTest.java` | 스키마 매니페스트에 V38/V39 FK 7개, UNIQUE 4개, CHECK 15개(+정의 조각) 추가(아래 결정 2) |
| `docs/BATCH_INGEST.md` (신규) | 스키마 구성·설정, 단위, dedup_key/매칭 키/gap_key(`RAW:`+sha256 정규화 JSON) 규칙, 해제·정정 처리, 결손 상태 전이, 카운터 관계식, 원장 vs Batch 메타, 정리·재적재 절차(트랜잭션 정리 SQL, RESTART IDENTITY 없음, 정리 전 배치 금지) |
| `docs/ERD.md` | "아파트·실거래 배치 적재" 절: mermaid ERD, V38 제약·인덱스 표, 기존 데이터 처리 |
| `.claude/skills/ssbp-backend/references/batch-ingest.md` | "확정 스키마 (157)" 절과 BATCH_INGEST.md 링크, 번호 주의 문구 갱신. **주의: 현재 `.gitignore`가 `/.claude/skills/ssbp-*/`를 무시하므로 이 변경은 커밋에 포함되지 않는다** |

엔티티·Job·Matcher·Writer 코드는 만들지 않았다(Deferred).

## Task별 완료 여부

| Task | 상태 |
| --- | --- |
| [backend] build.gradle 의존성 + 5.2.x 확인 | 완료 (5.2.6) |
| [backend] application.yaml / application-test.yaml | 완료 |
| [backend] V38 | 완료 |
| [backend] V39 | 완료 |
| [backend] BatchIngestSchemaPostgresTest | 완료, 통과 |
| [docs] BATCH_INGEST.md | 완료 |
| [docs] ERD.md, batch-ingest.md | 완료 (batch-ingest.md는 gitignore 대상) |

## 실행한 명령과 결과

| 명령 | 결과 |
| --- | --- |
| `./gradlew dependencies --configuration runtimeClasspath` / `testRuntimeClasspath` | spring-batch-core 5.2.6, spring-batch-infrastructure 5.2.6, spring-batch-test 5.2.6 |
| `./gradlew test` (H2 전체, 1차: 의존성·yaml 추가 직후) | BUILD SUCCESSFUL. 342 클래스, 2254 tests, 실패 0, 에러 0, skipped 37 |
| `./gradlew test` (H2 전체, 최종 상태) | BUILD SUCCESSFUL. 343 클래스, 2258 tests, 실패 0, 에러 0, skipped 37 |
| `./gradlew test --tests 'com.ssafy.ssabangpalbang.batch.*' --tests '...SsabangpalbangApplicationTests'` | BatchStartupConfigurationTest 4/4, SsabangpalbangApplicationTests 1/1 통과 |
| `./gradlew postgresTest --tests '*BatchIngestSchemaPostgresTest*' --tests '*Be033ErdV7ConstraintPostgresTest*'` (Docker 29.6.1) | BatchIngestSchemaPostgresTest 11/11 통과. Be033 3개 중 1개 실패 — **기존 실패**(아래) |
| Be033 검증용 임시 실행(V32 항목 3줄을 임시로 넣고 실행 후 원복) | Be033 3/3 통과 → 157에서 추가한 매니페스트 항목은 정확함 |
| `./gradlew postgresTest` (전체, 최종 상태) | BUILD FAILED(기존 실패 1건). 38 클래스, 147 tests, 실패 1, 에러 0. 실패는 Be033 `member_review_tag` 매니페스트 누락(아래)뿐이고 V38/V39 관련 실패 없음 |

### 기존 실패: Be033ErdV7ConstraintPostgresTest (157과 무관)

- `현재_운영_스키마의_FK_UNIQUE_CHECK_정의가_확정_매니페스트와_일치한다`가 HEAD(e5bfbfb)에서도 실패한다.
  V32(`member_review_tag`)가 만든 FK `member_review_tag(review_id)->member_review(id)`(ON DELETE CASCADE)와
  UNIQUE `uq_member_review_tag (review_id, tag_code)`가 매니페스트에 없다
  (`git show HEAD:...Be033ErdV7ConstraintPostgresTest.java | grep -c member_review_tag` = 0).
- 157 범위가 아니어서 고치지 않았다. 고치려면 매니페스트에 다음 3줄을 추가하면 된다(임시 적용으로 3/3 통과 확인):
  - `EXPECTED_FOREIGN_KEYS`: `"member_review_tag(review_id)->member_review(id)"`
  - `EXPECTED_CASCADE_FOREIGN_KEYS`: `"member_review_tag(review_id)->member_review(id)"`
  - `EXPECTED_UNIQUES`: `"member_review_tag(review_id,tag_code)"`

## 스펙과 다르게 하거나 스펙에 없던 결정

1. **`application-test.yaml`에 `spring.batch.job.enabled=false`도 추가.** `src/test/resources/application.yaml`이
   main `application.yaml`을 클래스패스에서 가려서 테스트에서는 main의 `job.enabled=false`가 적용되지 않는다.
   158 이후 Job 빈이 생기면 모든 H2 `@SpringBootTest`에서 Job이 자동 실행되므로 test 프로필에도 넣었다.
2. **`Be033ErdV7ConstraintPostgresTest` 매니페스트 갱신(Code Map 밖).** 이 테스트는 public 스키마의 FK·UNIQUE·CHECK
   전체 집합을 정확히 비교하므로 V38/V39를 추가하면 반드시 갱신해야 한다. 157 제약만 추가했다.
3. **`BatchStartupConfigurationTest` 추가(Code Map 밖).** AC "기동 시 Job이 실행되지 않는다"를 테스트로 확인하기 위해 추가.
4. **제약 이름을 명시**(`uk_*`, `ck_*`, `fk_*`, `uq_ingest_gap_pending`, `idx_*`). 스펙은 이름을 정하지 않았다.
5. **`ck_*_counts`는 카운터 전체를 하나의 CHECK로 묶음**(스펙의 "≥0"). `ingest_gap.retry_count`에는 스펙대로 CHECK를 두지 않았다.
6. **문서상 해석(구현 158~161에서 확정 필요):**
   - 아파트 결손 `gap_key` = 단지코드(`kaptCode` = `apartment.complex_code`). 스펙은 실거래 키와 RAW 규칙만 명시.
   - `RAW:` 정규화 JSON = 필드명 사전순, 공백 없는 직렬화, 값 trim, null·빈 값 필드 제외, UTF-8 SHA-256 소문자 hex.
   - `APARTMENT_NOT_REGISTERED` vs `APARTMENT_NOT_FOUND` 판정 기준은 160에서 정하도록 문서에 남김.
   - `cdealDay` 원문 형식은 160에서 XML 픽스처로 확정하도록 문서에 남김.
   - 카운터 관계식: 실거래 `fetched = matched + gap`, `matched >= inserted + updated`; 아파트 `fetched >= inserted + updated + gap`.
   - 알려진 한계: 같은 날 같은 단지·동·층·면적 2건은 1행으로 합쳐짐, API에서 사라진 거래는 반영 안 함.

## 다른 레이어 요청

- frontend/ai: 없음. REST·Kafka 계약 변경 없음(`docs/API.md` 미수정, 기존 2026-10-20 문구 유지).
- 리뷰어 참고: `.claude/skills/ssbp-backend/references/batch-ingest.md` 갱신분은 gitignore로 MR에 포함되지 않는다.

## 미실행·남은 항목

- 스펙 Manual check(로컬 `ssabangpalbang-postgres` 복제본에 V38·V39 적용 후 apartment 3,381 / apartment_transaction 198,501 불변 확인)는
  실행하지 않았다(원본 로컬 DB를 건드리지 않기 위해, 복제본 미준비). 동일 성격의 보존 검증은 Testcontainers 테스트로 대신했다.
- 운영 DB의 `apartment_rag_document` 실데이터 확인은 불가 → 재적재 절차 3단계에서 확인.
- `dataload`/`dataload-tx` 프로필 실제 기동은 하지 않았다(외부 API·로컬 DB 필요). Java main 코드는 바뀌지 않았고 H2 컨텍스트 기동 테스트는 통과.
- 기존 실패 Be033(V32 매니페스트 누락) 수정 여부는 별도 결정 필요.
