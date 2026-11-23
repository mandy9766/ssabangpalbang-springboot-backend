# S15P31F104-161 수정 라운드 2(1단계) — backend-dev 변경 내역

입력: `05_round2_input_review.md`(R1). 지적 항목만 고쳤다. 커밋하지 않았다.
스키마·마이그레이션·REST 계약 변경 없음(`docs/API.md`·`docs/ERD.md` 무변경).

**테스트 미실행(1단계 제약: Gradle 실행 금지, 다른 세션이 같은 build 폴더 사용 중).** 컴파일도 하지 않았다. IDE 진단으로
본 범위에서는 새 오류가 없었다. 2단계에서 아래 "2단계 요청"을 반영한 뒤 테스트를 돌려야 한다.

## 변경 파일

| 파일 | 내용 |
| --- | --- |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/gap/ReprocessScope.java` | 새 범위 `allExceptJobExecution(long jobExecutionId)` / `record AllExceptJobExecution`(1 이상 검증, `toString`=`all(exceptJobExecution=N)`) 추가. sealed `permits`에 추가. `all()` 설명을 "관리자 전체 재처리, 아무것도 빼지 않음"으로 바꿈 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/gap/IngestGapRepository.java` | `lockPendingTransactionGaps`: `AllExceptJobExecution`이면 `AND NOT EXISTS (SELECT 1 FROM transaction_ingest_task ingest_task WHERE ingest_gap.task_type = 'TRANSACTION_INGEST' AND ingest_task.id = ingest_gap.task_id AND ingest_task.job_execution_id = ?)`를 붙이고 파라미터를 바인딩. 잠금 절을 `FOR UPDATE SKIP LOCKED` → `FOR UPDATE OF ingest_gap SKIP LOCKED`로 한정(모든 범위 공통) |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/gap/TransactionGapReprocessor.java` | Javadoc만: 자동 재처리 제외 대상과 이유, 관리자 호출은 제외 없음, 한계(Job 시작 뒤 커밋된 규칙·아파트는 이번 실행의 수집 결손에 다음 실행·관리자 재처리에서 반영, 재시작 시 이전 실행에서 완료된 Partition 결손은 빠지지 않음). `@param scope` 설명 갱신. 로직 변경 없음 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionGapReprocessTasklet.java` | `ReprocessScope.all()` → `ReprocessScope.allExceptJobExecution(stepExecution.getJobExecutionId())`(`Objects.requireNonNull`). 클래스 Javadoc에 범위·이유·한계 추가 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncJobConfig.java` | 클래스 Javadoc 한 줄만: 마지막 Step이 같은 실행의 수집 결손을 뺀다 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/gap/TransactionGapReprocessorTest.java` | `범위_팩토리는_입력을_검증한다`에 `allExceptJobExecution` 검증(동등성, `all()`과 다름, toString, 0·음수 거부) 추가. 신규 `제외_실행_범위는_묶음마다_그대로_잠금_조회에_넘기고_나머지_규칙은_전체_범위와_같다` |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionGapReprocessTaskletTest.java` | 두 테스트의 기대 범위를 `allExceptJobExecution(stepExecution.getJobExecutionId())`로 변경, 첫 테스트 이름 변경(`이_JobExecution의_수집_결손을_뺀_범위를_BATCH로_재처리하고_…`), `all()`로 호출하지 않음을 검증 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/gap/TransactionGapReprocessorPostgresTest.java` | 신규 2건 + 헬퍼(`ingestTask`, `gapWithTask`, `reobserve`, `dedupKey`), 상수 `THIS_JOB`/`OTHER_JOB`, cleanup에 `DELETE FROM transaction_ingest_task WHERE run_key LIKE '20991231_%'` 추가(아래) |

### Postgres 신규 테스트

1. `Job_마지막_Step_범위는_같은_실행의_수집_원장이_기록하거나_재관측한_결손을_건너뛰고_retry_count를_올리지_않는다`
   - 빠져야 함(3건): 이번 실행 원장이 기록한 결손(매칭 가능 X·불가 Y 둘 다), 다른 실행 원장이 기록한 뒤 이번 실행 원장이
     `IngestGapRepository.upsertPending`으로 재관측한 결손(실제로 `task_id`가 바뀌는 것까지 확인). 세 행 모두 전후 동일,
     `retry_count=0`, `last_retried_at` NULL.
   - 처리돼야 함(5건): 다른 실행 원장, `task_id` NULL, `task_type`·`task_id` 모두 NULL, `task_type='APARTMENT_INGEST'`이고
     `task_id`가 이번 실행 원장 id와 같은 값(다형 id 충돌), `task_type='GAP_REPROCESS'`이고 같은 id 값.
   - 기대: `ReprocessResult(5, 3, 2, 0, 0)`, X 실거래는 층 13·14·15만 저장.
2. `관리자_재처리는_같은_실행의_수집_결손도_빼지_않는다`: 이번 실행 원장이 기록한 결손 3건을 `byGapIds`·`byAptSeq`·`all()`
   (`ADMIN:7`)로 각각 처리 → 각 1건 대상, 해결·재시도 기록이 정상.

## 결정과 이유

1. **API 형태: `ReprocessScope`에 새 범위 추가.** 리포지토리가 이미 범위 타입별로 WHERE를 붙이는 구조라 가장 작은 변경이다.
   `reprocess` 오버로드나 옵션 인자를 두면 `byAptSeq`+제외 같은 쓰이지 않는 조합이 생긴다. 관리자 경로(`all`·`byAptSeq`·
   `byGapIds`)는 SQL 조건이 그대로다.
2. **NOT EXISTS 사용.** 지시의 `NOT (task_type = … AND task_id IN (…))`는 `task_type='TRANSACTION_INGEST'`이고 `task_id`가
   NULL이면 `NULL IN (…)`이 NULL이 되어 전체가 NULL → 행이 빠진다. NOT EXISTS는 항상 참/거짓이라 NULL 행이 남는다.
   `task_type` 비교를 하위 조회 안에 둬서 다른 원장 유형의 같은 id 값도 빼지 않는다. 테스트 1이 이 경우들을 고정한다.
3. **`FOR UPDATE OF ingest_gap`.** PostgreSQL은 WHERE 절 하위 조회(sublink)의 테이블을 잠그지 않는 것으로 알고 있지만,
   잠금 대상을 명시해 `transaction_ingest_task` 행을 잠글 여지를 없앴다. FROM 테이블이 하나뿐이라 기존 범위의 의미는 같다.
   2단계 `postgresTest`(특히 SKIP LOCKED 동시성 2건)로 확인 필요.
4. **인덱스 추가 안 함.** `transaction_ingest_task.job_execution_id`에 인덱스는 없지만 하위 조회는 PK(`id = task_id`)로
   찾고 원장 행 수가 작다(시군구 × 월). 실측은 164 범위.
5. **재시작 한계.** 실패한 JobExecution을 재시작하면 이전 실행에서 완료된 Partition은 다시 돌지 않아 그 원장의
   `job_execution_id`가 이전 값이다. 그 결손은 빠지지 않고 다시 시도된다(`retry_count`만 더 오름, 정합성 문제 없음).
   Javadoc에 적었다.
6. **한계 문구 근거.** `TransactionSyncJobConfig` Javadoc대로 매칭 스냅샷은 JobExecution마다 한 번(Job 시작 시) 만든다.
   그래서 한계는 "Partition 매칭 뒤"가 아니라 "Job 시작(스냅샷 생성) 뒤 커밋된 규칙·아파트"로 적었다.

## TransactionSyncJobPostgresTest 161 테스트 3건 판단

| 테스트 | 판단 |
| --- | --- |
| `모든_Partition이_성공하면_마지막에_결손_재처리_Step이_돌아_수집_범위_밖_월의_결손도_해결한다` | **기대값 바뀜.** 이번 실행이 기록한 미매칭 6건(`UNMATCHED`)이 대상에서 빠진다. `oldGap`은 `task_id` NULL이라 그대로 대상 |
| `Partition이_하나라도_실패하면_결손_재처리_Step은_실행되지_않는다` | 변화 없음(Step 미실행) |
| `결손_재처리_묶음이_DB_오류면_Step과_Job이_FAILED다` | 변화 없음. 수집 응답이 비어 이번 실행 결손이 없고, `oldGap`(`task_id` NULL)만 대상 → `failedWithError=1` 그대로 |

다른 Job 테스트(재수집·수동 규칙·RAW 키 등)는 재처리 Step 결과를 단언하지 않는다. 이전에는 재처리 Step이 이번 실행 결손의
`reason_code`·`matcher_version`을 같은 값으로 다시 썼고, 이제는 쓰지 않는다. 값이 같으므로 단언에 영향 없다.

## 2단계 요청

### 요청 1. `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncJobPostgresTest.java`

`모든_Partition이_성공하면_마지막에_결손_재처리_Step이_돌아_수집_범위_밖_월의_결손도_해결한다`(현재 451~482행 부근)를 다음처럼 바꾼다.

1. 테스트 이름 → `모든_Partition이_성공하면_마지막에_결손_재처리_Step이_돌아_수집_범위_밖_월의_결손을_해결하고_이번_실행의_수집_결손은_건너뛴다`
2. 단언 변경:
   ```java
   assertThat(reprocessStep.getReadCount()).isEqualTo(1);          // 기존 1 + UNMATCHED
   assertThat(reprocessStep.getWriteCount()).isEqualTo(1);         // 그대로
   assertThat(reprocessStep.getFilterCount()).isZero();            // 기존 UNMATCHED
   assertThat(reprocessStep.getExecutionContext().getInt("gapReprocess.resolved")).isEqualTo(1);  // 그대로
   assertThat(reprocessStep.getExecutionContext().getInt("gapReprocess.targeted")).isEqualTo(1);  // 추가
   ```
   그리고 retry_count 단언을 바꾼다.
   ```java
   // 기존: ... hasSize(UNMATCHED).containsOnly(1);
   assertThat(jdbcTemplate.queryForList("""
           SELECT retry_count FROM ingest_gap WHERE data_type = 'TRANSACTION' AND status = 'PENDING'
           """, Integer.class)).as("이번 실행이 기록한 결손은 재처리하지 않는다").hasSize(UNMATCHED).containsOnly(0);
   assertThat(jdbcTemplate.queryForObject("""
           SELECT COUNT(*) FROM ingest_gap
           WHERE data_type = 'TRANSACTION' AND status = 'PENDING' AND last_retried_at IS NOT NULL
           """, Integer.class)).isZero();
   ```
3. (선택, 권장) 같은 테스트 또는 새 테스트로 "이전 실행이 기록한 결손은 다음 실행 마지막 Step에서 재처리된다"를 고정:
   첫 `run()` 뒤 두 번째 `run()`에서 `givenTrades`를 빈 응답으로 바꾸면(`when(tradeClient.fetch(GANGNAM, DEAL_YM)).thenReturn(new TradeFetchResult(List.of(), 0, 1))`)
   두 번째 실행은 그 결손을 재관측하지 않으므로 마지막 Step `readCount=UNMATCHED`, `filterCount=UNMATCHED`, PENDING
   `retry_count`가 모두 1. 같은 응답으로 다시 돌리면 재관측으로 `task_id`가 두 번째 실행 원장으로 바뀌어 다시 빠진다(`readCount=0`).

### 요청 2. `docs/BATCH_INGEST.md` 11절

1. 11.1 표 첫 행 "범위" 칸: `PENDING 실거래 결손 전체` → `PENDING 실거래 결손 전체 − 같은 JobExecution의 수집 Partition이 기록·재관측한 결손`.
   관리자 행 "범위" 칸: `단지(aptSeq) 또는 결손 id 목록` → `전체, 단지(aptSeq) 또는 결손 id 목록(제외 없음)`.
2. 11.1 서비스 bullet의 범위 목록에 추가: "`allExceptJobExecution(jobExecutionId)`(Job 마지막 Step 전용, 아래)".
3. 11.1 마지막 bullet "Job 파라미터는 바뀌지 않았다. 재처리 Step은 결손 전체를 대상으로 하므로 수집 기간과 무관하다." 다음에 bullet 추가:
   > - **자동 재처리의 제외 대상**: 마지막 Step은 `ReprocessScope.allExceptJobExecution(이 Step의 JobExecution id)`로
   >   호출해, 같은 실행의 수집 Partition이 방금 기록·재관측한 결손을 뺀다. SQL 조건은
   >   `NOT EXISTS (SELECT 1 FROM transaction_ingest_task t WHERE ingest_gap.task_type = 'TRANSACTION_INGEST' AND t.id = ingest_gap.task_id AND t.job_execution_id = :jobExecutionId)`.
   >   수집이 재관측하면 `upsertPending`이 `task_id`를 그 실행 원장으로 바꾸므로 시각 비교 없이 정확하다. `task_id`가
   >   NULL이거나 다른 원장 유형(`APARTMENT_INGEST`·`GAP_REPROCESS`)인 결손은 빼지 않는다(NOT IN 대신 NOT EXISTS를 쓰는 이유).
   >   이유: 그 결손은 같은 코드와 Job 시작 때 만든 스냅샷으로 방금 매칭에 실패했으므로, 다시 돌려도 결과가 같고
   >   `retry_count`만 오른다(재적재 후 약 3만 건/실행의 불필요한 UPDATE).
   >   **한계**: Job 시작(스냅샷 생성) 뒤에 커밋된 수동 규칙·아파트는 이번 실행의 수집 결손에 반영되지 않고, 다음 수집 실행
   >   (재관측 또는 그 실행의 마지막 Step)이나 관리자 재처리에서 반영된다. 실패한 JobExecution을 재시작하면 이전 실행에서
   >   이미 완료된 Partition의 원장은 `job_execution_id`가 이전 값이라 그 결손은 빠지지 않고 다시 시도된다.
4. 11.3 표 순서 1의 SQL 예시 끝 `FOR UPDATE SKIP LOCKED` → `FOR UPDATE OF ingest_gap SKIP LOCKED`, 그리고 문장 끝에
   "(Job 마지막 Step은 위 제외 조건이 더 붙는다)" 추가.
5. 11.6 두 번째 bullet("매 TransactionSyncJob 실행마다 방금 Partition이 기록한 결손까지 다시 매칭하므로, 바뀐 것이 없으면 그
   결손들의 `retry_count`가 실행마다 1씩 오른다. …")을 다음으로 교체:
   > - 마지막 Step은 같은 실행이 수집한 결손을 빼므로, 매 실행 다시 관측되는 결손의 `retry_count`는 오르지 않는다. 수집 범위
   >   밖으로 밀려난 월의 결손만 실행마다 재시도되어 `retry_count`가 1씩 오른다. `retry_count`는 "재처리 시도 횟수"이지
   >   실패 심각도가 아니다.
6. 11.5 로그 bullet의 `scope=…` 예시에 마지막 Step은 `scope=all(exceptJobExecution=N)`으로 남는다고 덧붙인다(선택).

### 요청 3. 테스트 실행(2단계)

`cd backend && ./gradlew test --tests 'com.ssafy.ssabangpalbang.batch.*'` 그리고
`./gradlew postgresTest --tests 'com.ssafy.ssabangpalbang.batch.*'`(요청 1 반영 후). 특히 확인할 것:
`TransactionGapReprocessorPostgresTest` 신규 2건과 `두_실행이_동시에_돌아도_…`·`다른_실행이_잠근_결손은_…`(잠금 절 `OF ingest_gap` 변경),
`TransactionGapReprocessTaskletTest` 2건(`MetaDataInstanceFactory` 기본 JobExecution id가 1 이상이라는 가정),
`TransactionSyncJobPostgresTest` 161 테스트 3건.

## 다른 레이어·오케스트레이터 요청

- 스펙(`docs/review/spec-ingest-gap-reprocess.md`)에 마지막 Step 범위를 "PENDING 전체"로 적은 곳이 있으면 이번 결정에 맞춰
  고쳐야 한다(이번 라운드에서 스펙 문서는 건드리지 않았다).

## 남은 이슈

- 테스트 미실행(1단계 제약). 컴파일 확인도 2단계 몫이다.

---

## 2단계 (2026-10-21, 160 후속 세션 종료 후 제약 해제)

160 세션이 끝난 뒤 `TransactionSyncJobPostgresTest`와 `docs/BATCH_INGEST.md` 최신본을 다시 읽고 반영했다. 160 세션 변경
(3.1, 10.x, Job 테스트의 다른 메서드)은 건드리지 않았다. 커밋하지 않았다.

### 추가 변경 파일

| 파일 | 내용 |
| --- | --- |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncJobPostgresTest.java` | (요청 1) `모든_Partition이_성공하면_…` → 이름 `…_수집_범위_밖_월의_결손을_해결하고_이번_실행의_수집_결손은_건너뛴다`, `readCount` 1+UNMATCHED→1, `filterCount` UNMATCHED→0, `gapReprocess.targeted`=1 추가, PENDING `retry_count` `containsOnly(1)`→`containsOnly(0)`, `last_retried_at IS NOT NULL` 0건 추가. 신규 `이전_실행이_기록한_결손은_다음_실행이_재관측하지_않으면_마지막_Step에서_재처리되고_재관측하면_다시_빠진다`(1차 수집 → 빈 응답 2차: 재처리 read=6·filter=6·retry_count 모두 1 → 같은 응답 3차: 재처리 read=0, retry_count 1 유지, PENDING 6건의 `task_id`가 3차 실행 원장) |
| `docs/BATCH_INGEST.md` | (요청 2) 11.1 표 두 행 범위 칸, 서비스 범위 목록에 `allExceptJobExecution`, "Job 파라미터" bullet 문구 조정, **자동 재처리의 제외 대상**·**한계** bullet 추가. 11.3 순서 1 SQL `FOR UPDATE OF ingest_gap SKIP LOCKED` + "(Job 마지막 Step은 11.1의 제외 조건이 더 붙는다)". 11.5 로그 bullet에 `scope=all(exceptJobExecution=N)`. 11.6 retry_count bullet 교체(매 실행 재관측되는 결손은 오르지 않고, 이번 실행이 관측하지 않은 결손만 오른다) |

### 검증

실행 전 Gradle Test Executor 프로세스 없음을 확인했다(남아 있던 것은 데몬 2개와 컴파일 워커 1개).

| 명령 (`cd backend`) | 결과 |
| --- | --- |
| `./gradlew test` (전체) | **BUILD SUCCESSFUL**(4m 39s). 359개 클래스 **2,449건, 실패 0 · 오류 0 · 건너뜀 37**(`build/test-results/test` XML 집계). 160 세션 보고 2,448 대비 +1(신규 단위 테스트) |
| `./gradlew postgresTest` (전체) | **BUILD SUCCESSFUL**(6m 7s). 44개 클래스 **216건, 실패 0 · 오류 0 · 건너뜀 0**. 160 세션 보고 213 대비 +3(Reprocessor Postgres 신규 2, Job 신규 1) |

따로 확인한 항목:

- `TransactionGapReprocessorTest` 20건 통과(신규 1 포함).
- `TransactionGapReprocessTaskletTest` 2건 **통과**(`MetaDataInstanceFactory` 기본 JobExecution id로 범위 생성 문제 없음).
- `TransactionGapReprocessorPostgresTest` 20건 통과. 그중 SKIP LOCKED 동시성 2건
  `두_실행이_동시에_돌아도_각_결손은_한_번만_해결되고_resolved_합은_100이다`, `다른_실행이_잠근_결손은_기다리지_않고_건너뛴다`
  **통과**(잠금 절 `FOR UPDATE OF ingest_gap` 변경 후). 신규 `Job_마지막_Step_범위는_…`, `관리자_재처리는_같은_실행의_수집_결손도_빼지_않는다` 통과.
- `TransactionSyncJobPostgresTest` 18건 통과. 161 테스트 3건(수정 1, 무변경 2)과 신규 1건 포함.

### 남은 이슈

- 스펙 문서(`docs/review/spec-ingest-gap-reprocess.md`)의 마지막 Step 범위 표현 정리는 오케스트레이터 몫(1단계에 적은 그대로).
