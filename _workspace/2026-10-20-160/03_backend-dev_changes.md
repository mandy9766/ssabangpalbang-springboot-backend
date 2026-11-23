# S15P31F104-160 TransactionSyncJob — backend-dev 변경 보고

작업 트리: 157·158·159 미커밋 상태 그대로 위에서 작업(사용자 결정). 157~159 파일은 스펙이 요구한 곳만 고쳤다(아래 "공유 파일" 표시).
실제 공공데이터·카카오 API는 호출하지 않았다. 로컬 Postgres 컨테이너(ssabangpalbang-postgres)에 붙지 않았다.

## 1. 변경 파일

### main

| 경로 | 설명 |
|---|---|
| `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/dataload/client/AptTradeClient.java` | (공유: 158이 수정한 파일) `@Profile("dataload-tx")` 제거, `find()`·`getLastTotalCount()`·인스턴스 상태 `lastTotalCount` 제거, `fetch(lawdCode, dealYm): TradeFetchResult` 추가. 장애·오류 응답·해석 실패·건수 불일치 → `ExternalApiException(EXTERNAL_API_FAILED)`, NODATA(`03`)·`totalCount=0` → 빈 결과. `aptDong`·`cdealDay`·`umdNm` 파싱. 클라이언트 내부 로그 제거(예외로만 알림) |
| `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/dataload/dto/AptTradeItem.java` | `aptDong`, `cancellationDay`, `legalDongName` 필드를 끝에 추가 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/dataload/dto/TradeFetchResult.java` | 신규. `(items, totalCount, pageCount)` |
| `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/dataload/ApartmentTransactionDataLoadService.java` | `fetch()`로 바꿔 컴파일만 유지. "V38 이후 실행 금지" 클래스 주석 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/BatchIngestProperties.java` | (공유: 158 신규 파일) `transaction.{chunk-size=1000, retry-limit=3, retry-backoff-ms=1000, max-months=240}` 추가 |
| `backend/src/main/resources/application.yaml` | (공유) `batch.ingest.transaction.*` 환경변수 기본값 추가 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/ledger/IngestTaskLedgerRepository.java` | (공유: 158 신규 파일) 실거래 원장 `createTransactionTaskIfAbsent`·`startTransactionTask`·`addTransactionCounts`·`finishTransactionTask(+pageCount)`·`TransactionTaskCounts` 추가. 아파트 메서드는 그대로 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/ledger/TransactionPartitionLedgerListener.java` | 신규. 시작 RUNNING(카운터·page_count 0), 종료 page_count·DONE/FAILED. 오류 분류는 158 `ApartmentPartitionLedgerListener.classify` 재사용 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncJobConfig.java` | 신규. Job·Manager/Worker Step·`@StepScope` Partitioner/Reader·`@JobScope` Processor(매처 보유)·Writer·리스너·`transactionSyncRetryTemplate`(158 `externalApiRetryTemplate` 사용) |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncJobParametersValidator.java` | 신규. runKey·fromYm·toYm 형식, from≤to, to≤현재 월(Asia/Seoul, `Clock` 빈), from≥200601, 기간≤max-months |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionPartitioner.java` | 신규. `lawdCodes × [fromYm..toYm]`, 이름 `{lawdCode}_{dealYm}`, 원장 PENDING 생성 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TradeItemReader.java` | 신규(`@StepScope`). `open`에서 재시도로 전체 페이지 조회, `pageCount`를 StepExecutionContext에 기록, saveState=false, 10,000건 초과 시 경고 로그 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TradeNormalizer.java` | 신규. 정규화·dedup_key(면적 소수 2자리 HALF_UP)·해제일(`yy.MM.dd`) 파싱·INVALID_FIELD/PARSE_ERROR 분류·결손 payload |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncProcessor.java` | 신규. 정규화 → `TradeMatchInput` → `ApartmentMatcher` → `Upsert`/`Gap` |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncItem.java` | 신규. sealed `Upsert(row, dedupKey)`, `Gap(gapKey, reason, detail, matcherVersion, payload)` |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionRow.java` | 신규. UPSERT 값 record |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncWriter.java` | 신규. Chunk 내 중복 키 마지막 1건, 다중 VALUES UPSERT(1,000행 단위 분할) + `RETURNING (xmax = 0)`, 결손 해결·기록, 원장 누적 |

### test

| 경로 | 설명 |
|---|---|
| `backend/src/test/java/com/ssafy/ssabangpalbang/apartment/dataload/client/AptTradeClientTest.java` | (공유: 158이 키 노출 테스트를 추가한 파일) 새 계약으로 재작성. XML 픽스처(가짜 값): 정상+새 필드, 공백 필드, 2페이지(1350), 2페이지 0건 불일치, 초과 불일치, totalCount=0, NODATA 03, resultCode 30, 게이트웨이 22, 01·02·04·05 재시도, resultCode 없음, totalCount 없음, 5xx/4xx, 타임아웃(키·cause 없음), XML 파싱 실패, 빈 본문 — 19건 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/apartment/dataload/support/TransactionFieldMapperTest.java` | 레코드 필드 추가에 맞춰 생성자 인자 3개(null) 추가만 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TradeItemFixture.java` | 신규. 테스트용 거래 빌더(가짜 값) |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TradeNormalizerTest.java` | 신규 28건 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncProcessorTest.java` | 신규 7건(메모리 스냅샷, DB 불필요) |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncJobParametersValidatorTest.java` | 신규 11건(고정 Clock, 서울 월 경계 포함) |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionPartitionerTest.java` | 신규 2건 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncJobStartupTest.java` | 신규 3건(H2: 기동 시 미실행, 설정 기본값, 잘못된 기간 거부) |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncWriterPostgresTest.java` | 신규 10건(`@Tag("postgres")`) |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncJobPostgresTest.java` | 신규 13건(`@Tag("postgres")`, `AptTradeClient` `@MockitoBean`) |

### docs

| 경로 | 설명 |
|---|---|
| `docs/BATCH_INGEST.md` | (공유) 2절 cdealDay 문구를 "가정 반영·미확인"으로 갱신, 7절 "차단 장치 없음" 문구 추가, **10절 TransactionSyncJob** 신설(구성·설정·응답 해석·정규화/결손 분류·UPSERT·카운터/오류 코드·미확인 가정/한계) |

마이그레이션 추가 없음(V38 사용). REST·Kafka 계약 변경 없음 → `docs/API.md` 변경 없음.

## 2. 스펙 Task별 완료 여부

| Task | 상태 |
|---|---|
| [backend] `AptTradeClient`, `AptTradeItem` — 프로필 제거, 결과 객체, 예외화, NODATA, 건수 검증, 새 필드 | 완료 |
| [backend] `ApartmentTransactionDataLoadService` — 컴파일 유지 | 완료 |
| [backend] `TradeNormalizer` — dedup_key·단위·해제일·오류 분류 | 완료 |
| [backend] `IngestTaskLedgerRepository`, `TransactionPartitionLedgerListener` — 실거래 원장 | 완료 |
| [backend] `batch/transaction/*` — Partitioner·Reader·Processor·Writer·JobConfig | 완료 |
| [backend] `BatchIngestProperties`, `application.yaml` | 완료 |
| [backend] 테스트 — Code Map 목록, I/O 매트릭스 전 행 | 작성 완료. Postgres 테스트 2종은 **실행하지 못함**(5절) |
| [docs] `docs/BATCH_INGEST.md` | 완료 |

I/O 매트릭스 → 테스트 대응:

| 매트릭스 행 | 테스트 |
|---|---|
| 정상 수집 237/231/6 | JobPostgres `정상_수집은_231행_결손_6행_원장_DONE이고_빈_월은_DONE_0건이다` |
| 빈 월(totalCount=0·NODATA) | Client `totalCount가_0이면…`, `NODATA_결과코드_03은…` + JobPostgres 위 테스트의 11650 Partition |
| 다중 페이지 1350 | Client `totalCount가_1350이면_2페이지를_읽는다` + JobPostgres `totalCount_1350이면…` |
| 페이지 누락 | Client `두_번째_페이지가_0건이라…` + JobPostgres `페이지를_다_읽었는데…` |
| API 장애(3회) | Client `타임아웃은_재시도_대상…`, `HTTP_5xx…` + JobPostgres `타임아웃이_재시도_끝에…`(times(3), 다른 Partition DONE, Job FAILED, 키 없음) |
| 한도·인증 오류 22·30 | Client `키_오류_resultCode_30…`, `게이트웨이_한도_초과_봉투_22…` + JobPostgres `한도_초과_resultCode_22…`(times(1)) |
| 재수집 동일 | JobPostgres `같은_응답을_새_runKey로…` + WriterPostgres `신규는_INSERT_같은_값_재기록은…` |
| 가격 정정 | JobPostgres `가격만_바뀌면…` + WriterPostgres `가격이_바뀌면…`(collected_at 유지) |
| 해제 / 해제일 이상 | JobPostgres `해제로_다시_오면…해제일이_이상하면_NULL이다` + Normalizer 2건 + WriterPostgres |
| 매칭 변경 | JobPostgres `재수집_때_수동_규칙으로_매칭이_바뀌면…` + WriterPostgres |
| 키 필수값 누락 / 숫자 파싱 실패 | Normalizer 다수 + Processor + JobPostgres `키_필수값_누락은…PARSE_ERROR_결손이다` |
| 미매칭 / 결손 재발 / 결손 해소 | Processor + JobPostgres(재수집·수동 규칙) + WriterPostgres |
| Chunk 내 중복 키 | WriterPostgres + JobPostgres `같은_Chunk에_같은_dedup_key가_2건이면…` |
| 면적 표기 차이 / 반올림 충돌 | Normalizer `면적_표기만_다르면…`, `반올림하면_같아지는…` |
| 잘못된 기간 | Validator 11건 + Startup(H2) + JobPostgres `잘못된_기간이면…` |

## 3. 실행한 명령과 결과

| 명령 (`cd backend`) | 결과 |
|---|---|
| `./gradlew compileJava compileTestJava` | 성공 |
| `./gradlew test --tests 'com.ssafy.ssabangpalbang.batch.*' --tests 'com.ssafy.ssabangpalbang.apartment.dataload.*'` | 19개 클래스 187건, 실패 0 · 오류 0 · 건너뜀 0 (160 신규·변경분: AptTradeClientTest 19, TradeNormalizerTest 28, TransactionSyncJobParametersValidatorTest 11, TransactionSyncProcessorTest 7, TransactionSyncJobStartupTest 3, TransactionPartitionerTest 2) |
| `./gradlew test` (전체 기본) | **BUILD SUCCESSFUL**, 355개 클래스 2,415건, 실패 0 · 오류 0 · 건너뜀 37 (`build/test-results/test` XML 집계, 모두 이번 실행 산출) |
| `./gradlew postgresTest --tests '*TransactionSync*'` | **실행 불가**: 2개 클래스 모두 `initializationError` — Testcontainers `Could not find a valid Docker environment`. Docker Desktop 엔진이 `docker version`/`docker info`에 `500 Internal Server Error`(dockerDesktopLinuxEngine)를 반환. 10:28~10:55(약 25분) 폴링했으나 회복하지 않음 |
| `./gradlew postgresTest`(전체) | 위와 같은 이유로 실행하지 않음 |

시작 전 다른 세션의 gradle 테스트 실행기(`Gradle Test Executor`)가 없는 것을 확인했다(떠 있던 java 프로세스는 VS Code 언어 서버·Gradle 데몬·컴파일 워커).
Docker Desktop은 다른 세션·로컬 컨테이너에 영향을 줄 수 있어 재시작하지 않았다.

## 4. 스펙 해석 결정

1. **매처 빈 범위**: `ApartmentMatcher`·`ApartmentMatchSnapshot`이 `final` 클래스라 `@JobScope`(CGLIB 프록시) 빈으로 직접 만들 수 없다. 대신 `TransactionSyncProcessor`를 `@JobScope` 빈으로 두고 그 팩토리 메서드에서 `new ApartmentMatcher(loader.load())`를 만든다. JobExecution마다 스냅샷 1회, `ExecutionContext`에 넣지 않음, 159 코드 수정 없음 — 스펙 의도와 같다.
2. **`TransactionSyncItem.Gap` 모양**: 스펙 Code Map은 `Gap(PendingGap)`이지만 `PendingGap`에는 `taskId`가 들어가고 taskId는 Writer 시점에만 안다. 158 `ApartmentSyncItem.Gap`과 같이 `Gap(gapKey, reason, detail, matcherVersion, payload)`로 두고 Writer가 `PendingGap`으로 바꾼다.
3. **`TransactionGapReason`**: 159가 만든 `batch/gap/GapReasonCode`를 그대로 썼다(스펙 "159가 만든 실거래 사유 enum 재사용"). 새 enum을 만들지 않았다(m3 미결정 사항 건드리지 않음).
4. **빈 값과 숫자 오류 구분**: 가격이 없거나 숫자가 아니거나 음수면 `PARSE_ERROR`(가격 NULL 저장 금지). 면적·층은 **값이 비어 있으면 결손이 아니고** 키에 빈 문자열·컬럼에 NULL(BATCH_INGEST 3.1 "값 없는 필드는 빈 문자열"). 값이 있는데 숫자가 아니면 `PARSE_ERROR`이며 키에는 원문(trim)이 들어간다. 면적이 음수이거나 `NUMERIC(8,2)`를 넘으면(정수부 7자리 이상) `PARSE_ERROR`(DB 오류로 Chunk 전체가 실패하는 것을 막음).
5. **검증 순서**: (1) aptSeq·aptDong 길이·계약일 → `INVALID_FIELD`+`RAW:` (2) dedup_key 200자 초과 → `INVALID_FIELD`+`RAW:` (3) 숫자 → `PARSE_ERROR`+dedup_key (4) 매처. 필드 오류 결손은 매처를 거치지 않아 `matcher_version=NULL`.
6. **계약일**: 숫자가 아니거나 없는 날짜(2/30)도 "날짜로 바꿀 수 없음"으로 보고 `INVALID_FIELD`+`RAW:`(BATCH_INGEST 3.1·3.3).
7. **해제일**: `yy.MM.dd` 정확히 2자리씩만 받는다(`26.9.20`은 NULL). 연도는 2000+yy. 해제가 아니면 `cdealDay`가 있어도 NULL.
8. **재시도 단위**: 스펙대로 클라이언트가 `fetch` 안에서 페이지·건수를 검증하고 Reader가 `fetch` 호출을 재시도로 감싼다(158 Reader와 같은 방식). 2페이지에서 일시 장애가 나 재시도하면 1페이지부터 다시 부른다. 건수 불일치는 재시도하지 않는다(`invalidResponse`, 응답 해석 실패로 분류).
9. **게이트웨이 봉투**: `returnAuthMsg` 또는 `returnReasonCode`가 있으면 `ExternalApiException.resultCode(returnReasonCode)` → 22·30은 재시도 안 함, 01·02·04·05는 재시도(158 분류 그대로).
10. **page_count**: Reader가 조회 성공 시 StepExecutionContext에 남기고 리스너가 종료 시 기록한다. 조회가 실패하면 값이 없어 0을 유지한다. 빈 월(NODATA·totalCount=0)은 1.
11. **결손 해결 순서**: Writer는 UPSERT → `resolveByBatch`(저장한 모든 키, 변경없음 포함) → `upsertPending` 순서(158과 같음). 같은 Chunk에서 같은 키가 저장과 결손으로 동시에 나오면 결손이 PENDING으로 남는다(드문 경우, 문서 10.5에 기록).
12. **Writer 문장 분할**: 행당 파라미터 12개라 chunk-size를 크게 바꿔도 PostgreSQL 바인드 한도(32,767)를 넘지 않게 한 문장 최대 1,000행으로 나눈다.
13. **`AptTradeClient` 로그**: 이전에는 실패를 로그로 남기고 빈 리스트를 돌려줬다. 이제 예외만 던지고 로그는 재시도 리스너·원장 리스너가 남긴다(안전한 메시지만). 158이 추가했던 "로그에 키 없음" 테스트 2건은 "예외 메시지·cause에 키 없음" 테스트로 바뀌었다.
14. **옛 `dataload-tx` 서비스 동작 차이(최소)**: 장애가 이제 빈 리스트가 아니라 예외라, 그 조합은 `load()`의 기존 `catch (RuntimeException)`에서 "처리 실패: <안전한 메시지>" 로그로 끝난다. 건수 불일치도 예외가 된다. 그 밖의 동작은 그대로이며 클래스 주석에 "V38 이후 실행 금지"를 적었다.
15. **매칭 실패 단지 확인**: JobPostgres 정상 수집 테스트가 실행 전후 `apartment` 행 수가 같은지 확인한다.

## 5. 미확인 가정 (repo 안 근거로만 판단)

repo 안에서 스펙 가정과 **다르다는 근거는 찾지 못했다**(검색: `cdealDay`, `NODATA`, `aptDong`, `umdNm`, `rgstDate`, `dealingGbn`, `*.xml` 픽스처, `privateDocs` 없음). 그래서 스펙 가정대로 구현했고, 아래는 실제 응답으로 확인 전인 "미확인 가정"이다. 공공데이터 키 승인 후 실제 응답 1건으로 확인해야 한다.

| 항목 | 가정 | repo 근거 |
|---|---|---|
| `cdealDay` 형식 | `yy.MM.dd`(예 `26.09.20`) | 스펙 Design Notes ⑥, BATCH_INGEST 2절 예시뿐. 반대 근거 없음 |
| 실거래 API NODATA `resultCode` | `03` | 같은 공공데이터포털의 K-apt 단지목록·기본정보 클라이언트/테스트가 `03`(`NODATA_ERROR`)을 쓴다(`AptListClient`, `AptBasisInfoClient`, `AptListClientTest`). 실거래 API 자체 근거는 없음. 기존 `AptTradeClient`는 `00`·`000`만 정상으로 봤다 |
| `aptDong` 형식 | 동 번호 문자열, trim만 함(예 `101`) | 근거 없음(기존 코드가 읽지 않았음). 159 매처 테스트의 `101` 등 가짜 값뿐 |
| 실거래 정상 `resultCode` | `00` 또는 `000` | 기존 `AptTradeClient`·테스트 픽스처(`000`) |

## 6. 159 미결정 사항 영향 (건드리지 않음)

- **m2(필드 검증이 수동 규칙보다 먼저)**: `umdCd`가 없는 거래는 수동 규칙이 있어도 매처가 `INVALID_FIELD`를 돌려준다. 160은 이를 dedup_key를 `gap_key`로 한 `INVALID_FIELD` 결손으로 그대로 기록한다. 막히는 점 없음.
- **m3(`GapReasonCode` 이름)**: 현행 이름 그대로 사용. 이름이 바뀌면 `TradeNormalizer`·`TransactionSyncItem`·`TransactionSyncProcessor`의 import만 바뀐다.
- **m8(공백만 다른 수동 규칙 → 스냅샷 생성 `IllegalStateException`)**: `@JobScope` Processor 생성이 실패해 거래가 1건 이상 있는 모든 Partition이 `UNKNOWN`으로 실패하고 Job은 FAILED가 된다(빈 Partition은 DONE). 데이터 오염은 없지만 207에서 저장 시 trim 강제 등으로 막아야 한다. BATCH_INGEST 10.7에 기록.

## 7. 다른 레이어·담당 경로 밖 요청

- `.claude/skills/ssbp-backend/references/batch-ingest.md`(담당 경로 밖): "`AptTradeClient`는 `dataload-tx` 프로필" 등 160 이전 설명이 남아 있다. `B/batch/transaction`·`TransactionSyncJob` 요약 갱신 요청.
- `docs/ERD.md`: 스키마 변경이 없어 수정하지 않았다. "아파트·실거래 배치 적재" 절에서 BATCH_INGEST 10절을 가리키는 링크가 필요하면 157 담당과 협의.
- frontend/ai 요청 없음.

## 8. 남은 이슈·미실행 항목

- **`./gradlew postgresTest` 미실행**(Docker 엔진 500). `TransactionSyncWriterPostgresTest`(10건)·`TransactionSyncJobPostgresTest`(13건)는 컴파일만 확인했고 통과 여부는 모른다. 기존 postgres 스위트(157~159 포함) 회귀도 확인하지 못했다. Docker 회복 후 `cd backend && ./gradlew postgresTest --tests '*TransactionSync*'` → `./gradlew postgresTest` 순서로 실행이 필요하다. 대신 수행한 검증: 컴파일, 정규화·처리·검증·Partition·클라이언트 단위 테스트, H2 기동 테스트(Job 등록·미실행·설정·파라미터 거부).
- Postgres에서만 확인되는 위험(미검증): 다중 VALUES UPSERT의 `IS DISTINCT FROM` 행 비교와 `RETURNING (xmax = 0)`, `COALESCE(CAST(? AS INTEGER), page_count)`, `@JobScope` Processor 프록시가 Partition 실행 중 해석되는지, `LocalDate`의 `setObject` 바인딩.
- 매칭률·결손 수치는 mock 데이터뿐이며 실제 수치가 아니다.
- 같은 runKey 재시작·고립 RUNNING(162), 실행 트리거·runKey 생성·`dataload-tx` 제거(163), 결손 재처리(161)는 범위 밖.
