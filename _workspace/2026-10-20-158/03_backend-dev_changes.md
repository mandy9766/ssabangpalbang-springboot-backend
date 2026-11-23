# 03 backend-dev changes — S15P31F104-158 ApartmentSyncJob

- 스펙: `docs/review/spec-apartment-sync-job.md` (approved, frozen 블록 수정 없음)
- 전제: 157 변경(V38·V39, batch 의존성·설정)이 커밋되지 않은 작업 트리 상태에서 착수(사용자 결정). 157 파일은 수정하지 않았다.
- 실제 공공데이터·카카오 API는 호출하지 않았다. 테스트 픽스처의 키는 `test-key`, `TEST-SECRET-KEY` 같은 가짜 문자열뿐이다.

## 1. 변경 파일

### main (수정)
| 경로 | 내용 |
|---|---|
| `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/dataload/DataLoadClientConfig.java` | 프로필 제거. `@Qualifier("publicDataRestTemplate")` RestTemplate 빈, `SimpleClientHttpRequestFactory`로 connect/read 타임아웃 적용 |
| `.../apartment/dataload/DataLoadProperties.java` | `connectTimeout`(5s), `readTimeout`(15s) 추가 |
| `.../apartment/dataload/client/AptListClient.java` | 프로필 제거, Qualifier 주입. 호출 실패·오류 resultCode·빈 응답 → `ExternalApiException(LIST_FETCH_FAILED)`. `totalCount=0`·`resultCode=03`은 빈 목록. URL 담긴 원본 메시지 로그 제거 |
| `.../apartment/dataload/client/AptBasisInfoClient.java` | 프로필 제거, Qualifier 주입, 테스트용 생성자 추가. 실패·오류 resultCode → `ExternalApiException(EXTERNAL_API_FAILED)`. item 없음·`resultCode=03`·null body는 `Optional.empty()` |
| `.../apartment/dataload/client/KakaoGeocodingClient.java` | 프로필 제거, Qualifier 주입. 호출 실패 → `ExternalApiException(EXTERNAL_API_FAILED)`. documents 없음·좌표 파싱 실패는 기존처럼 `Optional.empty()` |
| `.../apartment/dataload/client/AptTradeClient.java` | 생성자에 `@Qualifier("publicDataRestTemplate")`만 추가(동작·프로필 유지). 공용 빈의 타임아웃이 함께 적용됨 |
| `.../apartment/dataload/ApartmentDataLoadService.java` | 클라이언트 예외를 잡아 예전처럼 빈 결과로 처리하는 `orEmpty` 헬퍼(안전한 메시지만 warn 로그). 기존 dataload 동작 유지 |
| `backend/src/main/resources/application.yaml` | `dataload.connect-timeout`/`read-timeout`, `batch.ingest.apartment.chunk-size`(1000)/`retry-limit`(3) 추가(환경변수 override 가능). lawd-codes 기본값은 Java 상수 |

### main (신규)
| 경로 | 내용 |
|---|---|
| `.../apartment/dataload/client/ExternalApiException.java` | `ErrorCode{LIST_FETCH_FAILED, EXTERNAL_API_FAILED}`, `httpStatus`, `retryable`. 원본 예외를 cause로 붙이지 않고 메시지에 API명·HTTP 상태·예외 클래스명만 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/BatchIngestProperties.java` | `batch.ingest.lawd-codes`(서울 25개 구), `apartment.chunk-size`(1000), `apartment.retry-limit`(3) |
| `.../batch/apartment/ApartmentSyncJobConfig.java` | Job `apartmentSyncJob`(runKey 형식 검증) → Manager Step(Partitioner + `SyncTaskExecutor`) → Worker Step(chunk). 외부 API 재시도 `RetryTemplate` 빈 |
| `.../batch/apartment/ApartmentLawdPartitioner.java` | lawd_code별 ExecutionContext, 원장 `INSERT ... ON CONFLICT DO NOTHING`(PENDING). 5자리 숫자 아니면 예외 |
| `.../batch/apartment/ApartmentListItemReader.java` | `open`에서 목록 조회(재시도), kaptCode 중복 제거(경고 1회), 상태 저장 안 함 |
| `.../batch/apartment/ApartmentSyncProcessor.java` | 기본·상세·좌표 조합 → `Upsert` 또는 `Gap`. 좌표 재조회 조건(신규/좌표없음/정규화 주소 변경) |
| `.../batch/apartment/ApartmentSyncWriter.java` | 다중 VALUES UPSERT(`COALESCE`, `IS DISTINCT FROM`, `RETURNING (xmax = 0)`), Gap 해결·기록, 원장 카운터 누적 — 한 Chunk 트랜잭션 |
| `.../batch/apartment/ApartmentSyncItem.java` | sealed `Upsert` / `Gap` |
| `.../batch/apartment/ApartmentSnapshotRepository.java` | (Code Map 외 추가) Processor용 기존 단지 주소·좌표 JDBC 조회 |
| `.../batch/ledger/IngestTaskLedgerRepository.java` | 원장 생성·시작(RUNNING·카운터 0·job_execution_id·retry_count)·카운터 누적·종료(DONE/FAILED, 1,000자 절단) |
| `.../batch/ledger/ApartmentPartitionLedgerListener.java` | Worker Step before/after 원장 전이, 실패 분류(`LIST_FETCH_FAILED`/`EXTERNAL_API_FAILED`/`DB_ERROR`/`UNKNOWN`) |
| `.../batch/gap/IngestGapRepository.java` | PENDING upsert(`ON CONFLICT (data_type, gap_key) WHERE status='PENDING'`), gap_key 목록 `RESOLVED`/`BATCH` 처리. 161 재사용용 enum `IngestDataType`, `IngestTaskType` |
| `.../batch/gap/ApartmentGapReason.java` | (Code Map 외 추가) `BASIC_INFO_NOT_FOUND`, `GEOCODING_FAILED` |
| `.../batch/support/ApartmentAddressNormalizer.java` | 괄호 참고항목 제거·공백 정리. 새 주소 null이면 "변경 없음" |

### test
| 경로 | 내용 |
|---|---|
| `backend/src/test/java/com/ssafy/ssabangpalbang/apartment/dataload/client/AptListClientTest.java` | 기존 `returnsEmptyListOnServiceKeyError`를 예외 기대로 변경. 0건·NODATA·타임아웃(키 미노출)·503·403 추가 |
| `.../apartment/dataload/client/AptBasisInfoClientTest.java` (신규) | 파싱, item 없음, NODATA, 오류 resultCode, 타임아웃(키 미노출), 502 |
| `.../apartment/dataload/client/KakaoGeocodingClientTest.java` | 401 비재시도, 타임아웃 재시도 추가 |
| `.../batch/apartment/ApartmentSyncProcessorTest.java` (신규, Mockito) | 신규/지번 fallback/GEOCODING_FAILED/BASIC_INFO_NOT_FOUND/주소 동일 시 카카오 0회/주소 변경 재조회/재조회 실패 시 기존 좌표/재시도 성공/재시도 초과/비재시도 |
| `.../batch/apartment/ApartmentSyncJobStartupTest.java` (신규, H2) | 기동 후 `batch_job_execution` 0행, 설정 기본값(25개 구·1000·3), runKey 검증 |
| `.../batch/support/ApartmentAddressNormalizerTest.java` (신규) | 정규화 규칙 |
| `.../batch/ledger/ApartmentPartitionLedgerListenerTest.java` (신규) | 오류 분류·키 미노출·1,000자 절단 |
| `.../batch/apartment/ApartmentSyncWriterPostgresTest.java` (신규, `@Tag("postgres")`) | INSERT/변경없음(id·updated_at 불변)/null 유지/UPDATE/Gap 반복(PENDING 1행·last_seen_at)/자동 해결/카운터 누적/실패 시 전체 롤백/name null DB 오류 |
| `.../batch/apartment/ApartmentSyncJobPostgresTest.java` (신규, `@Tag("postgres")`, 클라이언트 `@MockitoBean`) | 인수 조건 Job 단위 검증(아래 표) |

### docs
| 경로 | 내용 |
|---|---|
| `docs/BATCH_INGEST.md` | 5절 아파트 카운터 관계를 등식으로 보강, 8절 "ApartmentSyncJob" 신설(구성, 설정, 좌표 재조회 조건, UPSERT·null 유지, 오류 분류·재시도, 결손·카운터, 키 노출 방지, 알려진 한계) |

`docs/API.md`, `docs/ERD.md`: 변경 없음(REST·스키마 변경 없음).

## 2. Task별 완료 여부

| Task | 상태 |
|---|---|
| [backend] DataLoadClientConfig·DataLoadProperties·클라이언트 3개·ExternalApiException | 완료 |
| [backend] ApartmentDataLoadService 예외 변경 대응 | 완료(기존 동작 유지) |
| [backend] batch/ledger, batch/gap | 완료 |
| [backend] batch/apartment/* (Partitioner·Reader·Processor·Writer·JobConfig·재시도) | 완료 |
| [backend] application.yaml 기본값 | 완료 |
| [backend] 테스트(Processor 단위, Writer·Job Postgres, 클라이언트 오류 단위) | 완료 |
| [docs] BATCH_INGEST.md | 완료 |

### 인수 조건 대응

| AC | 검증 테스트 | 결과 |
|---|---|---|
| 빈 DB + 11680 목록 3건 → 3행 INSERT, 원장 DONE·3/3/0/0 | `ApartmentSyncJobPostgresTest.빈_DB에_목록_3건이면...` | 통과 |
| 새 runKey 재실행 → inserted 0·updated 0, id·updated_at 불변, 카카오 0회 | `...같은_입력을_새_runKey로_재실행하면...` | 통과 |
| 기존 1297, 새 `kaptdaCnt=0` → 1297 유지 | `...새_응답의_세대수가_0이면...`, Writer null 유지 테스트 | 통과 |
| 신규 좌표 실패 → 행 없음·Gap PENDING 1·gap=1, 재실행 시 PENDING 1·last_seen_at 갱신 | `...신규_단지_좌표_실패는...` | 통과 |
| 이후 좌표 성공 → INSERT, Gap RESOLVED·BATCH·resolved_at | 같은 테스트 3번째 실행 | 통과 |
| 11680 목록 타임아웃 + 11650 정상 → 11680 FAILED·LIST_FETCH_FAILED, 11650 DONE, Job FAILED, Gap 없음 | `...목록_조회_실패_Partition만_FAILED...` (재시도 3회 호출도 검증) | 통과 |
| 0/999/1,000/1,001건 → fetched 일치, 등식 성립 | `...목록_건수와_chunk_경계에...`(Parameterized 4건) | 통과 |
| serviceKey 포함 URL 실패 → `last_error_message`에 serviceKey 없음 | 위 목록 실패 테스트(+`batch_step_execution.exit_message`도 검사), 클라이언트 단위 테스트 | 통과 |
| 기동 시 `batch_job_execution` 0행 | `ApartmentSyncJobStartupTest`(test 프로필, H2) | 통과 — 아래 미실행 참고 |
| (매트릭스) 단지 처리 중 장애 → 커밋된 Chunk 유지, EXTERNAL_API_FAILED | `...단지_처리_중_외부_API가_계속_실패하면...`(1,001건, 1,000건 커밋 확인) | 통과 |
| (매트릭스) 중복 kaptCode → 1번만 처리 | `...목록에_같은_kaptCode가_두_번...` | 통과 |
| (매트릭스) 기본정보 없음 → BASIC_INFO_NOT_FOUND, 작업 계속 | `...기본정보가_없으면...` | 통과 |

## 3. 실행한 명령과 결과 (backend 디렉터리, 2026-10-20)

| 명령 | 결과 |
|---|---|
| `./gradlew compileJava` | 성공 |
| `./gradlew test --tests 'com.ssafy.ssabangpalbang.batch.*' --tests 'com.ssafy.ssabangpalbang.apartment.dataload.*'` | 12 클래스, 63 테스트, 실패 0 |
| `./gradlew postgresTest --tests '*ApartmentSync*'` (1차) | 20 중 3 실패 → 원인 수정(아래 4-1, 테스트 헬퍼) |
| `./gradlew postgresTest --tests '*ApartmentSync*'` (최종) | ApartmentSyncJobPostgresTest 12 + ApartmentSyncWriterPostgresTest 8 = 20, 실패 0 |
| `./gradlew test` (전체) | 348 클래스, 2,291 테스트, 실패 0, 오류 0, skipped 37 |
| `./gradlew postgresTest` (전체, Docker) | 40 클래스, 167 테스트, 실패 0, 오류 0 |

참고: 전체 postgresTest에서 알려진 기존 실패 `Be033ErdV7ConstraintPostgresTest`도 이번 실행에서는 3/3 통과했다.
이 파일은 작업 트리에서 다른 작업(157 쪽)으로 수정된 상태였고 나는 손대지 않았다.

## 4. 스펙과 다르게 했거나 해석한 결정

1. **기존 단지의 좌표를 null이 아니라 기존 값으로 넘긴다.** PostgreSQL은 `INSERT ... ON CONFLICT`에서 충돌 판정 전에
   제안 행의 NOT NULL을 검사한다(`apartment.longitude/latitude NOT NULL`). 첫 Postgres 실행에서 기존 단지 재실행이
   `null value in column "longitude"`로 실패해 확인했다. Processor가 재조회하지 않았거나 재조회에 실패한 기존 단지에
   기존 좌표를 채워 넘기고, SQL의 `COALESCE`는 방어용으로 유지했다. "좌표를 null로 덮어쓰지 않는다"는 그대로 지켜진다.
   같은 이유로 `name`이 null인 신규 단지는 DB 오류다(스펙상 `name`은 null 유지 대상 아님, BATCH_INGEST 8.8에 한계로 기록).
2. **`retry-limit=3`은 첫 호출을 포함한 최대 시도 횟수(총 3회)다.** Spring Batch `retryLimit`·spring-retry `maxAttempts`와
   같은 의미로 맞췄다. 스펙 문구 "재시도 3회 후"를 "재시도 3번 추가(총 4회)"로 읽어야 한다면 기본값이나 구현을 바꿔야 한다
   — 리뷰에서 확인 필요.
3. **재시도는 Chunk 단위(faultTolerant)가 아니라 외부 호출 1건 단위**로 `RetryTemplate`(spring-batch가 이미 끌어오는
   spring-retry, 새 의존성 아님)을 썼다. Chunk 재시도는 Chunk 안 모든 단지의 외부 호출을 다시 하기 때문이다.
   재시도 간격은 클라이언트의 `request-delay-ms`만 두고 별도 backoff는 넣지 않았다.
4. **resultCode 분류(응답 DTO는 바꾸지 않음):** `03`(NODATA)은 데이터 없음(목록 → 빈 목록, 기본정보 → `BASIC_INFO_NOT_FOUND`).
   `01/02/04/05`는 일시 장애로 재시도, 그 밖의 오류 코드(30 키 오류, 22 한도 초과 등)는 즉시 실패. HTTP 5xx·429·I/O는 재시도,
   그 밖의 4xx·응답 해석 실패는 즉시 실패.
5. **Gap 재관측 시 갱신 컬럼**: 스펙의 `last_seen_at·payload·task_id·reason_*`에 더해 BATCH_INGEST 4절 규칙대로
   `task_type`, `matcher_version`도 갱신한다(아파트는 각각 `APARTMENT_INGEST`, NULL로 고정이라 실질 차이 없음, 161 재사용 대비).
6. **자동 해결 대상**: INSERT·UPDATE뿐 아니라 "변경없음"으로 끝난 단지도 저장 성공으로 보고 PENDING Gap을 해결한다
   (예: 지난번 BASIC_INFO_NOT_FOUND였던 기존 단지가 이번엔 정상이고 값 변화 없음).
7. **kaptCode 없는 목록 항목**은 저장도 Gap 키 계산도 불가하므로 경고 로그만 남기고 건너뛴다(`fetched`에 미포함).
8. **Code Map 외 신규 파일 2개**: `ApartmentSnapshotRepository`(Processor의 기존 단지 조회를 JPA 대신 JDBC로 — Chunk 동안
   엔티티 1,000개가 영속성 컨텍스트에 쌓이지 않게), `ApartmentGapReason` enum(reason_code를 Java enum으로 관리하는 157 규칙).
9. **공용 HTTP 빈 1개**: 스펙대로 `publicDataRestTemplate` 하나를 카카오 클라이언트도 함께 쓴다. `AptTradeClient`(dataload-tx)도
   같은 빈을 쓰게 Qualifier만 붙였고, 그 결과 기존 실거래 적재기에도 타임아웃이 걸린다.
10. Partition 실행 순서는 Spring Batch `SimpleStepExecutionSplitter`가 Set으로 다뤄 보장되지 않는다(순차 실행은 보장).

## 5. Ask First 해당 여부

- 157 미머지 상태: 사용자 결정으로 착수(요청 원문). 작업 중 다른 세션이 V38(`apartment_match_rule.created_by` FK 제거,
  14:59 수정), `docs/BATCH_INGEST.md`, `docs/ERD.md`, `DemoSeedResetService.java`, `Be033ErdV7ConstraintPostgresTest.java`를
  수정했다. 이 Job이 쓰는 `apartment_ingest_task`, `ingest_gap`, `uq_ingest_gap_pending` 정의는 바뀌지 않았음을 확인했다.
  BATCH_INGEST.md는 그 변경 위에 내 절(5절 보강, 8절)을 덧붙였다.
- chunk·타임아웃 기본값 변경: 없음(1000 / 5s / 15s 그대로).
- 응답 형식 차이로 DTO 변경: 없음.
- 중복 원천 데이터: 실제 API를 호출하지 않아 관측하지 않음(매트릭스대로 구현·테스트만).

## 6. 다른 레이어·후속 작업 요청

- **163(실행 경로) / infra**: `public-data.service-key`, `kakao.rest-api-key` 매핑은 `application-local.yaml`에만 있다. 운영에서
  Job을 돌리려면 prod 설정(또는 공통 yaml)에 `${PUBLIC_DATA_SERVICE_KEY:}`, `${KAKAO_REST_API_KEY:}` 매핑과 배포 환경변수 주입이
  필요하다. 키가 비면 목록 API가 오류 resultCode를 돌려줘 모든 Partition이 `LIST_FETCH_FAILED`로 실패한다(조용히 0건 처리되지 않음).
- 선택 환경변수: `DATALOAD_CONNECT_TIMEOUT`, `DATALOAD_READ_TIMEOUT`, `BATCH_INGEST_APARTMENT_CHUNK_SIZE`,
  `BATCH_INGEST_APARTMENT_RETRY_LIMIT`.
- 162: 같은 runKey 재시작 시 Partitioner는 다시 호출되지 않고(기존 StepExecution 재사용) Reader는 처음부터 다시 읽는다.
  리스너는 원장이 PENDING이 아니면 `retry_count`를 올린다. 고립 RUNNING 정리는 미구현.
- frontend/ai: 요청 없음.

## 7. 미실행·남은 이슈

- 실제 API로 lawd 1개 수동 실행(스펙 Manual check): 지시에 따라 실행하지 않았다. 매칭률·건수 같은 실측치는 없다.
- "기본(local) 프로필로 기동 시 batch_job_execution 0행": local 프로필 실기동은 하지 않았다. test 프로필 H2 컨텍스트에서
  0행을 확인했고, main yaml `spring.batch.job.enabled=false`는 157의 `BatchStartupConfigurationTest`가 검사한다.
  Job은 runKey 없이 실행되면 파라미터 검증에서 거부된다.
- 작업 중 다른 세션의 `gradlew postgresTest`(15:03 시작, 같은 backend 디렉터리)가 결과 파일을 잡고 있어 한 번 실행이
  막혔다. 그 프로세스가 끝난 뒤 다시 실행했고 해당 프로세스는 건드리지 않았다.
- `kaptName` 빈 신규 단지 → Partition `DB_ERROR`(4-1). 실데이터에서 나오면 처리 규칙을 정해야 한다.
