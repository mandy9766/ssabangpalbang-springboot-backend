# 03 backend-dev changes — S15P31F104-164 배치 적재 정합성·장애·재시작 통합 검증

스펙: `docs/review/spec-batch-ingest-verification.md`(approved, frozen 블록·스펙 파일 수정 안 함). 157~163이 커밋되지 않은
작업 트리 위에서 진행했다(사용자 결정). **기능 코드(main Java)는 한 줄도 바꾸지 않았다.** 추가한 것은 운영 점검 SQL 1개(main
resources, Flyway 경로 밖), 테스트 코드·픽스처, 문서다.

**테스트는 실행하지 않았다(지시).** `./gradlew compileJava compileTestJava`만 실행했다. 실제 API 호출·키 파일 열람·로컬
Postgres 컨테이너 접속·리허설은 하지 않았다.

## 변경 파일

### 신규 main resources
- `backend/src/main/resources/db/ops/batch_ingest_consistency_check.sql`: 불변식 I1~I8 점검 SELECT 8개. 결과 열
  `invariant, subject, detail`, 위반 행 반환(0행이면 정상). I7·I8은 요약 1행. `psql -f`와 테스트가 같이 쓴다

### 신규 test
- `backend/src/test/java/com/ssafy/ssabangpalbang/batch/integration/IngestConsistencyChecker.java`: 위 SQL 파일을 읽어
  `-- [In]` 표시 기준으로 나눠 실행, 위반 행 수집·단언(`assertNoViolations`, `violationsOf`), 불변식 9 스냅샷 비교 도구
- `.../batch/integration/IngestFixtures.java`: 가짜 지역(강남·서초)·단지·거래 빌더, 237/231/6·1,350건·정정·해제·aptSeq 변형,
  XML·JSON 템플릿을 **실제 `AptTradeClient`·`AptListClient`가 `MockRestServiceServer`로 해석한 결과**로 돌려줌(페이지 수는
  운영 코드가 계산), Testcontainers 속성 등록, 정리·Batch 메타 삭제
- `.../batch/integration/IngestPipelineIntegrationPostgresTest.java`(`@Tag("postgres")`): 매트릭스 1~12행 = `m01`~`m12`,
  각 시나리오 끝에서 점검 SQL 위반 0행(아파트 Job이 도는 m01·m12는 I9도). `@Disabled` Ask First 재현 4개(`askFirstA`~`D`)
- `.../batch/integration/IngestConsistencyCheckerPostgresTest.java`(`@Tag("postgres")`, Spring 없이 Flyway만): 인수 조건 3 —
  정합 데이터 0행, I1~I8마다 깬 데이터를 넣으면 그 쿼리가 잡음(I6 부분 UNIQUE·I8 FK는 잠시 내렸다가 `pg_get_indexdef`·
  `pg_get_constraintdef` 정의 그대로 복구), I3 메타 정리 원장 건너뛰기, I9
- `.../batch/integration/IngestConsistencyCheckSqlFormatTest.java`(태그 없음, Docker 불필요): SQL 파일이 I1~I8 순서·SELECT/WITH만·
  쓰기 문 없음, 파서 형식 규칙
- `.../batch/run/IngestJobRunnerTestAccess.java`: `IngestJobRunner`의 package-private 테스트 훅(`setPipelinePollInterval`,
  `isPipelineActive`)을 다른 패키지 테스트가 쓰도록 연 test 전용 public 클래스(동작 변경 없음)
- `backend/src/test/resources/batch/fixtures/`: `trade-response.xml`, `trade-item.xml`, `apartment-list-response.json`,
  `apartment-list-item.json`(템플릿, 가짜 값, 키 없음), `README.md`

### 문서
- `docs/review/BATCH_INGEST_VERIFICATION.md`(신규): 불변식 표, 자동 검증 매트릭스(결과 "미실행"), 점검 SQL 자체 검증, 실행 명령,
  발견 사항 164-A~D, 리허설 환경·절차(복제본 생성·앱 연결·I9 스냅샷·runbook·점검)·측정 항목(값 전부 "미실측")·측정 SQL과 방법,
  남은 운영 한계
- `docs/BATCH_INGEST.md`: **14절 신규 추가만**(기존 1~13절은 수정하지 않음). 점검 SQL 파일·실행법·결과 열, 불변식 표와
  위반 시 조치, 불변식 9 스냅샷, 파일 형식 규칙, 검증 보고서 링크

## Task별 완료 여부

| Task | 상태 |
| --- | --- |
| [backend] `IngestFixtures`, 픽스처 파일 | 완료(컴파일 확인) |
| [backend] `batch_ingest_consistency_check.sql`, `IngestConsistencyChecker` | 완료(컴파일 확인). SQL은 실제 DB에서 실행해 보지 못함 |
| [backend] `IngestPipelineIntegrationPostgresTest` 매트릭스 1~12행 | 작성 완료(컴파일 확인), 미실행 |
| [backend] 전체 회귀 `test`·`postgresTest` | 이번 범위 아님(오케스트레이터가 실행) |
| [docs] 리허설 실행 | 이번 범위 아님. 절차·측정 항목만 작성, 수치 칸 "미실측" |
| [docs] `BATCH_INGEST_VERIFICATION.md`, `BATCH_INGEST.md` 갱신 | 완료(결과·수치 칸은 실행 후 채움) |

## 컴파일 결과

`cd backend && ./gradlew compileJava compileTestJava` → BUILD SUCCESSFUL(2회, 마지막 편집 후 포함).

## 실행하지 않은 테스트와 명령

```bash
cd backend
# Docker 불필요(기본 test 태스크에 포함됨)
./gradlew test --tests 'com.ssafy.ssabangpalbang.batch.integration.IngestConsistencyCheckSqlFormatTest'
# Docker 필요(postgres 태그)
./gradlew postgresTest --tests 'com.ssafy.ssabangpalbang.batch.integration.IngestConsistencyCheckerPostgresTest'
./gradlew postgresTest --tests 'com.ssafy.ssabangpalbang.batch.integration.IngestPipelineIntegrationPostgresTest'
# 묶음
./gradlew postgresTest --tests 'com.ssafy.ssabangpalbang.batch.integration.*'
```

- `IngestPipelineIntegrationPostgresTest`: 12개 실행 + 4개 `@Disabled`(Ask First 재현, 스킵으로 집계됨).
- 비동기(파이프라인·`restart`) 대기는 모두 상한 60초, 래치 30초. 파이프라인 폴링 간격은 테스트에서 50ms로 줄인다.

## 스펙 해석 결정

1. **점검 SQL 결과 형식**: 모든 쿼리가 `invariant, subject, detail` 3열. I1~I6은 위반 대상 1행씩, I7·I8은 표 전체 행 검사라
   (재적재 전 기존 행 수십만 건 가능) 건수·id 범위 요약 1행. "1쿼리 1불변식, 위반 행을 반환"은 지킨다.
2. **I3 "마지막 Batch Step 실행"**: Job 이름 + `runKey` 파라미터 + Worker Step 이름(`apartmentSyncWorkerStep:lawd-{lawd}`,
   `transactionSyncWorkerStep:{lawd}_{ym}`)으로 묶은 Step 실행 중 `step_execution_id`가 가장 큰 것. 재시작에서 건너뛴 완료
   Partition은 이전 실행의 Step이 마지막이다. 원장 `job_execution_id`가 `batch_job_execution`에 없으면(보존 기간 후 메타 정리,
   6절) 비교 불가로 건너뛴다. 메타는 있는데 그 Partition Step이 없으면 위반이다.
3. **I4 "실행 중인 JobExecution"**: 원장의 `job_execution_id`가 `STARTING`·`STARTED`·`STOPPING`인지로 본다(runKey 기준이
   아니라 원장이 가리키는 실행 기준). 강제 종료 직후에는 메타도 실행 중이라 SQL로는 고립을 못 잡는다 — m10에서 이 상태가
   I4 위반이 아님을 확인하고, 기동 시 정리 후 0행을 확인한다.
4. **불변식 9**: 스냅샷이 필요해 점검 SQL에 넣지 않았다(스펙 Code Map도 SQL은 1~8). 테스트는 `IngestConsistencyChecker`의
   스냅샷 비교, 리허설은 복제본에 `verify_apartment_id_before` 테이블을 만드는 절차로 문서화했다.
5. **"XML·JSON 픽스처"**: 클라이언트 빈은 mock이지만 mock이 돌려주는 값은 템플릿 XML·JSON을 실제 클라이언트가 해석한 결과다.
   그래서 1,350건 `page_count=2`는 테스트가 정한 값이 아니라 `AptTradeClient`가 계산한 값이다. 기본정보·상세·좌표 응답은
   mock 값(record)으로 줬다.
6. **11행 수동 요청 409**: HTTP 대신 `BatchInternalController` 빈을 직접 호출해 `BusinessException(BATCH_JOB_ALREADY_RUNNING)`과
   그 `HttpStatus.CONFLICT`를 확인한다(Token·필터 체인 설정 위험을 피함. HTTP 매핑은 기존 `BatchInternalControllerTest`).
   스케줄은 `IngestScheduler`를 테스트에서 생성해 `runScheduledPipeline()` 호출(cron 대기 없음, `batch.schedule.enabled` 안 켬).
7. **8행 DB 장애 주입 위치**: Writer 순서(UPSERT → 결손 해결 → 결손 기록 → 카운터)에서 결손 기록만 실패하도록 `ingest_gap`에
   임시 CHECK를 걸었다. 앞서 성공한 UPSERT까지 롤백되는지(같은 Chunk 트랜잭션) 확인하기 위해서다. 9행은 162와 같이
   `apartment_transaction` 임시 CHECK로 두 번째 Chunk만 실패시킨다.
8. **2행 인수 조건의 Step 카운트**: 논란 없는 `readCount = 원장 fetched`만 m02에서 확인하고, 문구 그대로의
   `writeCount = inserted+updated`는 164-C 재현(`@Disabled`)으로 분리했다. 기대값을 현재 동작(237)에 맞춰 바꾸지 않았다.
9. **runKey**: 직접 실행은 `20200101_NNN`(파이프라인의 오늘 날짜 runKey와 겹치지 않게), 테스트마다 Batch 메타·원장을 지운다.

## 발견한 잠재 결함·스펙 해석 차이(Ask First — 수정 안 함, 코드 읽기 기반, 미검증)

재현 테스트는 `IngestPipelineIntegrationPostgresTest`의 `@Disabled askFirst*`(스펙 기대값으로 작성 → 현재 코드에서 실패 예상).
상세는 `docs/review/BATCH_INGEST_VERIFICATION.md` 4절.

- **164-A(I5, 스펙 해석 차이)**: 같은 Partition에 정상 거래와 dedup_key가 같은 `PARSE_ERROR` 거래(가격 해석 실패 등)가 있으면
  같은 Chunk에서 UPSERT → `resolveByBatch` → `upsertPending` 순서라 `gap_key`=저장된 dedup_key인 PENDING이 남는다.
  `TradeDuplicateResolver`가 PARSE_ERROR 항목을 바꾸지 않기 때문. BATCH_INGEST 10.5에 "결손이 PENDING으로 남는다"고 문서화돼
  있어 설계 의도와 불변식 5가 충돌한다. 재현: `askFirstA_…`(정상 1건 + `dealAmount="가격오류"` 쌍둥이 1건).
- **164-B(I5)**: 이전 수집에서 저장된 거래가 다음 수집에서 매칭 실패(수동 규칙 삭제, K-apt 주소 변경으로 도로명 키 변경)하면
  행은 옛 매칭(옛 `apartment_id`)대로 남고 같은 키의 `APARTMENT_NOT_FOUND` PENDING이 생긴다. 재현: `askFirstB_…`.
- **164-C(인수 조건 문구)**: Processor가 결손을 거르지 않고 Writer로 넘기므로 Step `writeCount` = fetched(237), 원장
  `inserted+updated` = 231. 재현: `askFirstC_…`.
- **164-D(잠재 결함, 158·160 리스너)**: `TransactionPartitionLedgerListener.afterStep`/`ApartmentPartitionLedgerListener.afterStep`이
  원장 종료 기록의 `DataAccessException`을 잡아 `ExitStatus.FAILED`만 돌려준다. Spring Batch `AbstractStep`에서 afterStep 반환값은
  ExitStatus에만 반영되고 `BatchStatus`는 `COMPLETED`로 남으므로, Manager Step·Job이 `COMPLETED`가 되고(재시작
  `ALREADY_COMPLETED`) 원장은 `RUNNING`으로 고착된다. Job이 실행 중이 아니라 기동 시 정리 대상도 아니다 → I4 위반 지속.
  재현: `askFirstD_…`(`transaction_ingest_task`에 `CHECK (status <> 'DONE') NOT VALID` 임시 제약 → 종료 기록만 실패).

## 다른 레이어·문서 요청

- `.claude/skills/ssbp-backend/references/batch-ingest.md`(내 경로 밖): "구현 시 주의"에 정합성 점검 SQL
  (`db/ops/batch_ingest_consistency_check.sql`, BATCH_INGEST 14절)과 형식 규칙을 한 줄 추가해 달라. 162·163의 갱신 요청도 남아 있다.
- frontend·ai 요청: 없음.

## 남은 이슈

- 점검 SQL은 실제 PostgreSQL에서 한 번도 실행하지 않았다. 문법 오류가 있으면 `IngestConsistencyCheckerPostgresTest`의
  `정합한_데이터에서는_모든_점검이_0행이다`가 가장 먼저 실패한다.
- `IngestPipelineIntegrationPostgresTest`는 Spring 컨텍스트 + 별도 Postgres 컨테이너 1개를 쓴다(기존 배치 Postgres 테스트와 같은
  비용). m11은 래치 기반 비동기라 일괄 실행 때 시간 의존 실패가 없는지 봐 달라.
- 리허설 실측(매트릭스 13행)·전체 회귀는 하지 않았다. 보고서 수치 칸은 "미실측"·"미실행"이다.
- 159 미결정(m2·m3·m8), 158 결정 이월은 건드리지 않았다.
