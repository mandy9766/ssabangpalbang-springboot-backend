# S15P31F104-161 결손 기록·재처리 — backend-dev 변경 보고

작업 트리: 157~160 미커밋 상태 그대로 위에서 작업(사용자 결정). 157~160 파일은 스펙이 요구한 곳(160 Writer UPSERT 공용화,
TransactionSyncJobConfig 마지막 Step, Code Map에 있는 `IngestGapRepository` 메서드 추가, Code Map이 "보강"으로 지정한
`TransactionSyncJobPostgresTest`, `docs/BATCH_INGEST.md`)만 고쳤다. 공공데이터·카카오 API를 호출하지 않았다.
로컬 Postgres 컨테이너(ssabangpalbang-postgres)에 붙지 않았다(Postgres 검증은 Testcontainers만).

## 1. 변경 파일

### main

| 경로 | 설명 |
|---|---|
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionUpsertRepository.java` | 신규 `@Repository`. 160 Writer의 다중 VALUES UPSERT SQL·1,000행 분할·`RETURNING (xmax = 0)` 집계를 그대로 옮김. `upsert(Collection<Upsert>): UpsertCounts(inserted, updated)`. 같은 dedup_key 2건이면 `IllegalArgumentException`(호출자가 먼저 합침) |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncWriter.java` | (160 파일) UPSERT를 `TransactionUpsertRepository`로 위임. 동작 불변(중복 합치기·해결·결손 기록·원장 순서 동일). `MAX_ROWS_PER_STATEMENT`는 공용 상수 참조. 기존 `(JdbcTemplate, …)` 생성자는 유지(160 테스트 무수정), 주 생성자는 `(TransactionUpsertRepository, …)` |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncJobConfig.java` | (160 파일) `.start(manager).next(transactionGapReprocessStep)`, `GAP_REPROCESS_STEP_NAME`, Tasklet Step 빈(`ResourcelessTransactionManager`), Writer 빈이 공용 UPSERT 빈 사용. Job 파라미터 불변 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionGapReprocessTasklet.java` | 신규. `reprocess(all(), "BATCH")`, StepContribution(read=대상, write=해결, filter=여전히 실패, readSkip=건너뜀) + ExecutionContext `gapReprocess.*` 5개. `failedWithError>0`이면 `IllegalStateException`(집계만, 비밀값 없음) → Step·Job FAILED |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/gap/IngestGapRepository.java` | (158 파일, Code Map 지정) 메서드 추가만: `lockPendingTransactionGaps(scope, afterId, limit)`(`FOR UPDATE SKIP LOCKED`, id 순), `resolveById(ids, resolvedBy)`, `markRetried(List<RetriedGap>)`, record `LockedGap`·`RetriedGap`. 기존 메서드 불변 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/gap/ReprocessScope.java` | 신규 sealed interface: `all()`, `byAptSeq(String)`(trim, 빈 값 거부), `byGapIds(Collection<Long>)`(중복 제거, null 원소 거부) |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/gap/ReprocessResult.java` | 신규 record `(targeted, resolved, stillFailed, skipped, failedWithError)`, `EMPTY`, `hasError()` |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/gap/TradePayloadReader.java` | 신규. payload JSON → `AptTradeItem`(160 계약 17개 필드, trim·빈 값 null). 객체 아님·문자열 아닌 값이면 `IllegalArgumentException`, 계약 밖 필드는 무시 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/gap/TransactionGapReprocessor.java` | 신규 `@Service`. `reprocess(ReprocessScope, String resolvedBy): ReprocessResult`. 500건 묶음 × `TransactionTemplate(REQUIRES_NEW)`, 키셋(`id > 직전 마지막 id`), 첫 묶음에서 스냅샷 1회, `TransactionSyncProcessor`(160 정규화 + 159 매처) 재사용, UPSERT → `resolveById` → `markRetried`, 행 수 불일치 시 묶음 롤백, 예외 시 롤백·중단 |

### test

| 경로 | 설명 |
|---|---|
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/gap/TradePayloadReaderTest.java` | 신규 6건(17개 필드, Writer 직렬화 왕복, null·공백, 계약 밖 필드, 계약 위반 거부, 빈 객체) |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/gap/TransactionGapReprocessorTest.java` | 신규 17건(Mockito, DB 없음): resolvedBy 형식 8종 거부·무상호작용, 대상 0건 스냅샷 미생성, 키셋 이어 조회·해결/재시도 분리, payload 불량 건너뜀, id 범위 건너뜀 수, 잠금 조회 실패 `failedWithError=1`, 묶음 실패 시 다음 묶음 미조회, 해결 행 수 불일치 → 실패, 묶음 내 같은 dedup_key 합치기, 범위 팩토리 검증 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionGapReprocessTaskletTest.java` | 신규 2건(집계 → StepContribution·ExecutionContext, 오류 시 예외) |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/gap/TransactionGapReprocessorPostgresTest.java` | 신규 18건(`@Tag("postgres")`, Testcontainers) — 아래 매트릭스 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncJobPostgresTest.java` | (160 파일, 스펙이 "보강" 지정) 기존 13건 무수정 + 3건 추가: 마지막 Step 실행·범위 밖 월 결손 해결·StepExecution 집계 / Partition 실패 시 Step 미실행 / 재처리 DB 오류 시 Step·Job FAILED. import 4개·클래스 주석 한 줄 추가 |

### docs

| 경로 | 설명 |
|---|---|
| `docs/BATCH_INGEST.md` | **11절 실거래 결손 재처리** 신설(실행 시점·서비스 계약, 대상, 처리 규칙, 원자성·동시성·오류, 결과 집계, payload 보관·알려진 한계). 4절 retry 문장에 11절 참조, 10.1 표에 재처리 Step 행, 10.5에 UPSERT 공용화 문장 추가 |

마이그레이션 추가 없음(V38 컬럼 사용). REST·Kafka 계약 변경 없음 → `docs/API.md`·`docs/ERD.md` 변경 없음.

## 2. 스펙 Task별 완료 여부

| Task | 상태 |
|---|---|
| [backend] `TransactionUpsertRepository` — 160 Writer UPSERT 공용화(동작 불변, 160 테스트 통과 유지) | 완료. 160 Writer/Job Postgres 테스트 무수정 통과 |
| [backend] `IngestGapRepository` — 잠금 조회·id 해결·재시도 기록 | 완료 |
| [backend] `TradePayloadReader`, `ReprocessScope`, `ReprocessResult`, `TransactionGapReprocessor` | 완료 |
| [backend] `TransactionGapReprocessTasklet`, `TransactionSyncJobConfig` — 마지막 Step | 완료 |
| [backend] 테스트 — I/O 매트릭스 전 행 | 완료 |
| [docs] `docs/BATCH_INGEST.md` — 재처리 절 | 완료(11절) |

I/O 매트릭스 → 테스트(`GapPg` = `TransactionGapReprocessorPostgresTest`, `JobPg` = `TransactionSyncJobPostgresTest`, `GapUnit` = `TransactionGapReprocessorTest`):

| 매트릭스 행 | 테스트 |
|---|---|
| 수동 규칙 추가 후 | GapPg `수동_규칙이_생긴_결손은_MANUAL_RULE로_저장되고_RESOLVED_BATCH_나머지는_retry_count가_오른다`(AC1: 3/2/1) |
| 여전히 미매칭 | 위 테스트(Y: retry 0→1, last_retried_at) + `같은_입력으로_다시_돌리면…`(AC2: targeted=1, 행 수 불변, retry 2) |
| 사유 변경 | GapPg `재매칭_결과_후보가_둘이면_PENDING으로_두고_사유를_AMBIGUOUS_MATCH로_바꾼다` |
| 필드 결손 | GapPg `계약일이_없는_INVALID_FIELD_결손은_다시_실패하고_gap_key와_payload는_그대로다` |
| 이미 실거래 있음 | GapPg `같은_dedup_key_실거래가_이미_있으면_행을_늘리지_않고_결손만_RESOLVED된다` |
| RAW 키 결손 해소 | GapPg `RAW_키_결손도_정규화가_되면_새_dedup_key로_저장하고_id로_해결한다` |
| RESOLVED/IGNORED · 아파트 결손 | GapPg `RESOLVED_IGNORED_결손과_아파트_결손은_건드리지_않는다`(all·byGapIds·byAptSeq 세 범위 모두, AC8) |
| UPSERT 실패 | GapPg `UPSERT가_DB_오류면_그_묶음은_실거래와_결손_모두_원상이고_다음_묶음은_처리하지_않는다`(묶음 2건, 두 번째 묶음의 두 번째 UPSERT에 NOT VALID CHECK 위반 주입, AC3) |
| RESOLVED 갱신 실패 | GapPg `UPSERT_뒤_결손_RESOLVED_갱신이_실패하면_실거래_UPSERT도_롤백된다` + `재시도_기록이_실패하면_같은_묶음의_UPSERT와_RESOLVED도_롤백된다` |
| 동시 실행 | GapPg `두_실행이_동시에_돌아도_각_결손은_한_번만_해결되고_resolved_합은_100이다`(AC4, 묶음 10으로 교차) + `다른_실행이_잠근_결손은_기다리지_않고_건너뛴다`(결정적 SKIP LOCKED) |
| 관리자 부분 재처리 | GapPg `관리자_aptSeq_재처리는…ADMIN이다`(AC5) + `관리자_id_재처리는…없는_id는_건너뜀에_센다` |
| resolvedBy 형식 | GapPg `잘못된_resolvedBy는_IllegalArgumentException이고_아무것도_바뀌지_않는다`(AC6) + GapUnit 8종 |
| 자동 실행 위치 | JobPg `모든_Partition이_성공하면_마지막에_결손_재처리_Step이_돌아_수집_범위_밖_월의_결손도_해결한다` + `Partition이_하나라도_실패하면_결손_재처리_Step은_실행되지_않는다`(AC7) + `결손_재처리_묶음이_DB_오류면_Step과_Job이_FAILED다` |
| 대상 0건 | GapPg `대상이_없으면_집계_0으로_바로_끝난다` + GapUnit(스냅샷 미생성) |
| (추가) payload 계약 위반 | GapPg `payload가_계약과_다르면_건너뛰고_상태를_바꾸지_않으며_다른_결손은_처리한다` |
| (추가) apartment 행 미생성 | GapPg `매칭_실패_거래로_apartment_행을_만들지_않는다` |

## 3. 실행한 명령과 결과

gradle 실행 전마다 다른 gradle 테스트 프로세스가 없는지 확인했다. 시작 시점에는 160의 `postgresTest --rerun`이 돌고
있어(PID 6880/23676) 끝날 때까지 gradle을 돌리지 않고 코드만 작성했다(그 프로세스는 건드리지 않음). 그 실행 결과(161 변경 전
기준선): 43개 클래스 191건, 실패 0.

| 명령 (`cd backend`) | 결과 |
|---|---|
| `./gradlew compileJava compileTestJava` | 성공 |
| `./gradlew test --tests 'com.ssafy.ssabangpalbang.batch.*' --tests 'com.ssafy.ssabangpalbang.apartment.dataload.*'` | 22개 클래스 212건, 실패 0 · 오류 0 · 건너뜀 0 (161 신규: TradePayloadReaderTest 6, TransactionGapReprocessorTest 17, TransactionGapReprocessTaskletTest 2) |
| `./gradlew postgresTest --tests '*GapReprocess*' --tests '*TransactionSync*'` | 3개 클래스 44건, 실패 0: TransactionGapReprocessorPostgresTest 18, TransactionSyncJobPostgresTest 16(기존 13 + 신규 3), TransactionSyncWriterPostgresTest 10(무수정) |
| `./gradlew test` (전체 기본) | **BUILD SUCCESSFUL**(3m 41s), 358개 클래스 2,440건, 실패 0 · 오류 0 · 건너뜀 37 (`build/test-results/test` XML 집계, 모두 이번 실행 산출). 160 기준 355/2,415 대비 +3 클래스 +25건 |
| `./gradlew postgresTest` (전체) | **BUILD SUCCESSFUL**(6m 1s), 44개 클래스 212건, 실패 0 · 오류 0 · 건너뜀 0 (모두 이번 실행 산출). 기준선 43/191 대비 +1 클래스 +21건. `Be033ErdV7ConstraintPostgresTest` 3건·`BatchIngestSchemaPostgresTest` 11건 통과(스키마 변경 없음 확인, 테스트용 제약은 각 테스트에서 추가 후 삭제) |

동시성 테스트 실제 로그: 두 실행이 `대상=50, 해결=50`씩 나눠 처리했다(SKIP LOCKED 교차 확인). 테스트 로그의
`[batch-gap-reprocess]` 줄은 범위·resolvedBy·집계만 담고 serviceKey 등 비밀값은 없다(grep 0건).

## 4. 스펙 해석 결정

1. **잠금 조회 시그니처에 `afterId` 추가**: Code Map은 `lockPendingTransactionGaps(scope, limit)`이지만, 다시 실패한 결손은 PENDING으로 남아 같은 조건으로 다시 조회되면 같은 실행이 무한 반복한다. 그래서 id 키셋(`id > 직전 묶음 마지막 id`)을 인자로 받는다. 잠근 행이 묶음 크기보다 적으면 끝낸다.
2. **`markRetried`는 묶음 단위 `batchUpdate`**: Code Map의 `markRetried(id, reasonCode, detail, matcherVersion)` 단건 대신 `markRetried(List<RetriedGap>)`로 500건을 한 번에 보낸다. 갱신 값은 스펙 그대로(`retry_count+1`, `last_retried_at`, `reason_code`, `reason_detail`, `matcher_version`).
3. **다시 실패해도 `gap_key`·`payload`·`last_seen_at`·`task_type/task_id`는 바꾸지 않는다**: 스펙이 갱신 대상으로 사유·상세·매처 버전만 지정했다. `gap_key`를 바꾸면 PENDING 부분 UNIQUE와 충돌할 수 있다. 결과: RAW 결손이 이제 dedup_key를 만들 수 있지만 여전히 미매칭이면 `gap_key`는 RAW 그대로이고, 이후 수집이 같은 거래를 dedup_key `gap_key`로 새 PENDING을 만들 수 있다(BATCH_INGEST 11.6에 기록).
4. **정규화·매칭 재사용 단위**: `TradeNormalizer` + `ApartmentMatcher`를 직접 부르지 않고 160 `TransactionSyncProcessor`(둘을 조합하는 클래스)를 그대로 쓴다. 결손 payload·사유·`matcher_version`(필드 오류는 NULL) 규칙까지 수집과 완전히 같아진다. 실행마다 `new TransactionSyncProcessor(new ApartmentMatcher(loader.load()))`.
5. **스냅샷 생성 시점**: 대상 0건이면 조회하지 않도록 첫 묶음(잠금 후, 같은 트랜잭션)에서 1회 만든다. 스냅샷 생성 실패(159 m8 `IllegalStateException`)도 묶음 오류로 보고 롤백·중단 → 마지막 Step FAILED.
6. **묶음 트랜잭션 전파 `REQUIRES_NEW`**: 207 관리자 서비스가 자기 `@Transactional` 안에서 호출해도 묶음마다 독립 커밋·롤백이 되도록 했다. 마지막 Step은 `ResourcelessTransactionManager`로 DB 트랜잭션을 잡지 않는다(실행 내내 열린 바깥 트랜잭션·커넥션 2개 점유 방지).
7. **집계 정의**: `targeted` = 잠근 결손 수(롤백된 묶음 포함), `resolved`·`stillFailed`는 커밋된 묶음만, `skipped` = payload 불량(잠갔지만 변경 없음) + id 범위의 미대상 id(없음·PENDING 아님·아파트·잠금 중·중단으로 미도달), `failedWithError` = 롤백된 묶음 크기. 잠금 조회 자체가 실패해 크기를 모르면 1(오류 신호가 0으로 사라지지 않게). 스펙의 5개 필드만 두었다.
8. **"DB 오류"의 범위**: 묶음 안의 모든 `RuntimeException`을 롤백·중단 대상으로 본다(DataAccessException만이 아니라 행 수 불일치 `IllegalStateException`, 스냅샷 생성 실패 포함). 매칭 실패·payload 불량은 오류가 아니다.
9. **payload 계약 위반 처리**: 최상위가 객체가 아니거나 문자열이 아닌 값이 있으면 그 결손은 상태를 바꾸지 않고 건너뛴다(`skipped`, 경고 로그에 결손 id만). Ask First "payload 필드가 160 계약과 다르게 저장돼 있을 때"는 **현재 repo에서 해당 사례가 없다**(160 Writer가 `TradeNormalizer.payload` 17개 필드만 문자열로 저장, `TradePayloadReaderTest` 왕복 테스트로 확인). 실행 중 발견되면 데이터를 바꾸지 않고 건너뛰도록만 했다.
10. **안전 장치**: `resolveById`·`markRetried` 반영 행 수가 기대와 다르면 `IllegalStateException`으로 묶음을 롤백한다(잠근 행이라 정상이라면 일어나지 않음; "UPSERT 후 RESOLVED 누락"을 남기지 않기 위해). 드라이버가 `SUCCESS_NO_INFO`를 주면 1건으로 센다.
11. **로그**: `[batch-gap-reprocess]` 접두사, 종료 시 범위(`all`/`aptSeq=…`/`gapIds(N건)`)·resolvedBy·집계만. 결손 id 목록·payload는 남기지 않는다. 묶음 실패 로그에는 예외 스택을 남긴다(DB 메시지에 서비스 키·URL이 들어갈 경로 없음).
12. **원장 카운터**: 재처리 결과를 `transaction_ingest_task`에 더하지 않는다(스펙 "별도 원장 테이블은 만들지 않는다", 원장은 수집분 의미 유지). `task_type='GAP_REPROCESS'`도 쓰지 않았다(가리킬 원장 행이 없음).

## 5. Ask First 점검

| 조건 | 판단 |
|---|---|
| 160 Writer UPSERT가 재사용할 수 없는 형태 | private 메서드였다. 스펙이 "분리 자체는 허용, 동작 변경은 보고"라 분리했다. **동작 변경 없음**(SQL·분할·집계·호출 순서 동일, Writer 생성자 시그니처 유지, 160 Writer 10건·Job 13건 무수정 통과). 유일한 차이: Job의 Writer가 쓰는 UPSERT 객체가 `@Repository` 빈(예외 변환 프록시)이 됨 — JdbcTemplate가 이미 `DataAccessException`을 던지므로 원장 오류 분류(`DB_ERROR`)는 같다 |
| payload 필드가 160 계약과 다름 | 해당 없음(4절 9) |
| 결손 수만 건으로 마지막 Step 시간 증가 | 실측 불가(실데이터 없음). 164 측정 대상으로 BATCH_INGEST 11.6에 기록 |

## 6. 159·160 미결정 사항 영향 (건드리지 않음)

- 159 m2(필드 검증이 수동 규칙보다 먼저): `umdCd`가 없는 결손은 수동 규칙이 생겨도 재처리에서 계속 `INVALID_FIELD`로 남는다(retry만 증가). 막히지 않음.
- 159 m3(`GapReasonCode` 이름): 현행 이름 그대로(`reason().name()`).
- 159 m8(공백만 다른 수동 규칙 → 스냅샷 실패): 재처리 첫 묶음이 롤백되고 `failedWithError=묶음 크기`로 마지막 Step FAILED → Job FAILED. 데이터 변경 없음.
- 160 m1(Chunk 경계 쌍둥이): 재처리는 묶음 안에서만 같은 키를 합친다. 묶음 경계를 넘는 같은 키는 다음 묶음에서 UPDATE 또는 변경없음 — 160과 같은 성질.
- 160 m2(같은 Chunk에서 저장·결손 동시): 재처리 Step이 직후에 다시 매칭하므로 그 결손은 같은 Job 안에서 닫힐 수 있다(매칭 성공 시). 160 Writer 동작은 바꾸지 않았다.
- 160 m3(Writer 롤백 테스트): 손대지 않았다. 재처리 쪽은 "UPSERT 성공 후 다음 문장 실패" 롤백을 별도로 검증했다(4절 매트릭스 RESOLVED 갱신 실패 2건).

## 7. 다른 레이어·담당 경로 밖 요청

- `.claude/skills/ssbp-backend/references/batch-ingest.md`(담당 경로 밖): 160 이전 설명이 남아 있고 161 내용도 없다. "재처리는 `TransactionSyncJob` 마지막 Step + `TransactionGapReprocessor` 서비스, 세 번째 Job 없음, UPSERT는 `TransactionUpsertRepository` 공용" 요약 갱신 요청.
- 207(관리자): `TransactionGapReprocessor.reprocess(ReprocessScope.byAptSeq(..)|byGapIds(..), "ADMIN:" + memberId)` 사용. 반환 집계 의미는 BATCH_INGEST 11.5. 서비스는 묶음마다 `REQUIRES_NEW`로 커밋하므로 호출자 트랜잭션 롤백이 재처리 결과를 되돌리지 않는다.
- frontend/ai 요청 없음.

## 8. 남은 이슈·미실행 항목

- 결손 수만 건일 때 마지막 Step 소요 시간·`byAptSeq`(payload JSON 조건, 인덱스 없음) 성능은 실측하지 않았다(164).
- 매 수집 실행마다 방금 기록한 결손도 재매칭해 `retry_count`가 실행마다 오른다(스펙 범위 그대로, 문서화).
- 같은 runKey 재시작 시 재처리 Step 재실행 정책(완료된 Step은 재시작 시 건너뜀)은 162 범위.
- 160 테스트 이름 `같은_응답을_새_runKey로_재수집하면_변경이_없고_결손은_last_seen_at만_갱신된다`: 이제 마지막 Step 때문에 결손의 `retry_count`·`last_retried_at`도 바뀐다. 테스트 단언은 이를 보지 않아 통과하지만 이름이 실제 동작보다 좁다(160 파일이라 이름은 그대로 둠).
- 스펙 Manual check(로컬 DB 복제본에서 1개월 실행)는 하지 않았다(로컬 DB 접속 금지 지시). JobPg 첫 추가 테스트가 같은 시나리오(범위 밖 2019-01 결손이 수동 규칙으로 해결)를 Testcontainers에서 검증한다.
