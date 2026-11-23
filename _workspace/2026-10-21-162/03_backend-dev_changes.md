# 03 backend-dev changes — S15P31F104-162 작업 실패·재실행

스펙: `docs/review/spec-ingest-job-restart.md`(approved, frozen 블록 미수정). 157~161 미커밋 작업 트리 위에서 진행.
157~161 코드·테스트는 `IngestTaskLedgerRepository`에 메서드 1개를 추가(Edit, 기존 내용 유지)한 것 말고는 수정하지 않았다.
`docs/BATCH_INGEST.md`는 끝에 12절만 덧붙였다(기존 절 미수정).

## 변경 파일

신규 main (`backend/src/main/java/com/ssafy/ssabangpalbang/batch/run/`)
- `RunStatus.java`: `STARTED`, `ALREADY_RUNNING`, `ALREADY_COMPLETED`, `NOT_FOUND`, `INVALID`
- `RunResult.java`: `record RunResult(RunStatus status, Long jobExecutionId, String message)`
- `IngestJobNames.java`: 두 Job 이름 상수(158·160 `JOB_NAME` 참조) + `ALL`, `contains`
- `BatchMetadataQueryRepository.java`: runKey(identifying 파라미터)로 JobInstance id를 조회한다(`BATCH_JOB_EXECUTION_PARAMS`)
- `IngestJobRunner.java`: `restart(jobName, runKey)`, JVM `ReentrantLock` + `JobExplorer.findRunningJobExecutions` 동시 실행 차단, 비동기 `TaskExecutorJobLauncher`(내부 생성, 빈 아님)
- `InterruptedExecutionRecovery.java`: `ApplicationReadyEvent` 리스너. 중단 실행·Step 실행을 FAILED로, 원장을 FAILED/INTERRUPTED로 바꾼다

수정 main
- `batch/ledger/IngestTaskLedgerRepository.java`: `int failRunningTasks(String runKey, String errorCode, String errorMessage)`를 추가했다. 아파트·실거래 원장의 해당 runKey `RUNNING` 행만 FAILED로 바꾸고, 카운터·retry_count는 유지한다

신규 test (`backend/src/test/java/com/ssafy/ssabangpalbang/batch/run/`, 모두 `@Tag("postgres")`, 외부 클라이언트 mock)
- `IngestRunTestSupport.java`: 공용 도구. 컨테이너 설정, 아파트 시드, 가짜 거래, 비동기 실행 대기
- `IngestJobRestartPostgresTest.java` (7): 4 Partition 중 1개 실패 후 재시작, 2번째 Chunk 장애 1,350건, 결손 6건 포함 재시작, ALREADY_COMPLETED, NOT_FOUND/INVALID, 같은 runKey·다른 기간 INVALID, 재처리 Step만 재시작
- `InterruptedExecutionRecoveryPostgresTest.java` (3): STARTED 실행 + RUNNING 원장 2건 정리 후 restart, STARTING·STOPPING 정리, 정상 데이터·다른 Job 이름 불변
- `IngestJobRunnerConcurrencyTest.java` (3): 아파트 Job 실행 중 거절, 같은 Job의 다른 runKey 거절, 두 스레드 동시 재시작

docs
- `docs/BATCH_INGEST.md` 12절 신설(12.1~12.6). 단일 인스턴스 전제, 재시작 결과 표, 완료 Partition 건너뛰기, 카운터 "마지막 실행 기준"(1,350→inserted 350) 예시, 기동 시 정리, 동시 실행 차단, 한계를 담았다
- `docs/ERD.md`, `docs/API.md`: 변경 없음. 스키마·REST 변경이 없고, ERD는 `last_error_code` 값을 열거하지 않는다

## Task별 완료 여부

| Task | 상태 |
|---|---|
| [backend] `batch/run/*` 재시작 서비스·결과 타입·동시 실행 검사 | 완료 |
| [backend] `InterruptedExecutionRecovery` + `failRunningTasks` | 완료 |
| [backend] Partitioner 재시작 동작 확인 | 완료. 변경 불필요(아래 확인 근거) |
| [backend] 테스트 3종 | 작성 완료(13 케이스) |
| [docs] `BATCH_INGEST.md` 재시작·정리·전제 | 완료(12절) |

### Partitioner 확인 근거 (Ask First 해당 없음)
- spring-batch-core 5.2.6 소스(`SimpleStepExecutionSplitter`)를 보면, 재시작 때 `partition()`을 다시 호출하고 Partition 이름(`{lawd}_{ym}`, `lawd-{lawd}`)이 결정적이다. 그래서 `getLastStepExecution`이 COMPLETED인 작업자 Step은 건너뛴다. 재호출되는 `createTransactionTaskIfAbsent`는 `ON CONFLICT DO NOTHING`이라 DONE 원장의 `updated_at`도 바뀌지 않는다.
- 161 재처리 Step: 재시작 시 Manager Step(COMPLETED)과 Partition은 건너뛰고 재처리 Step만 다시 실행한다. 이는 기대한 동작이다. 이전 실행의 Partition 결손이 재처리 대상에 들어가는 점은 161 `TransactionGapReprocessor` javadoc에 이미 적힌 한계와 같다. 그래서 Ask First로 보지 않았다.

## 테스트 실행 기록

코디네이터의 "162에서는 test/postgresTest를 실행하지 말라(164 이후 일괄 실행)" 지시는 아래 실행이 **이미 끝난 뒤**에 받았다. 지시를 받은 뒤에는 테스트를 새로 실행하지 않았다(컴파일 확인만 했다).

지시 전에 이미 끝난 실행(기록용, `cd backend`):
- `./gradlew postgresTest --tests '*IngestJobRestart*' --tests '*InterruptedExecution*' --tests '*IngestJobRunner*'`: 13 tests, 실패 0, 오류 0, 스킵 0 (IngestJobRestart 7, Concurrency 3, Recovery 3)
- `./gradlew test`: 359 클래스, 2449 tests, 실패 0, 오류 0, 스킵 37. H2 컨텍스트에서 기동 정리 실패 로그 0건
- `./gradlew postgresTest`(전체): 47 클래스, 229 tests, 실패 0, 오류 0, 스킵 0. 로컬 `ssabangpalbang-postgres` 컨테이너는 사용하지 않았다(Testcontainers만 사용)

지시 후:
- `./gradlew compileJava compileTestJava`: BUILD SUCCESSFUL

164 이후 일괄 실행 때 다시 확인할 테스트(이번 변경분):
- `com.ssafy.ssabangpalbang.batch.run.IngestJobRestartPostgresTest`
- `com.ssafy.ssabangpalbang.batch.run.InterruptedExecutionRecoveryPostgresTest`
- `com.ssafy.ssabangpalbang.batch.run.IngestJobRunnerConcurrencyTest`
- 회귀: `./gradlew test`, `./gradlew postgresTest` 전체

## 스펙 해석 결정

1. **restart는 비동기다.** 잠금은 "검사부터 실행 등록까지"만 잡는다(Design Notes). 동기 실행이면 두 번째 요청이 끝날 때까지 기다렸다가 ALREADY_COMPLETED를 받게 되어 AC(한쪽 STARTED, 한쪽 ALREADY_RUNNING)와 맞지 않는다. 그래서 `IngestJobRunner`가 내부에 `TaskExecutorJobLauncher` + `SimpleAsyncTaskExecutor("ingest-job-")`를 만든다. 앱 전역 `JobLauncher` 빈은 바꾸지 않았다(기존 테스트는 동기 실행 그대로).
2. **판정 순서**: Job 이름·runKey 검증(INVALID) → 잠금 → instance 조회(NOT_FOUND) → 마지막 실행 COMPLETED(ALREADY_COMPLETED) / 실행 중(ALREADY_RUNNING) / ABANDONED·UNKNOWN(INVALID) → 두 Job 실행 중 검사(ALREADY_RUNNING) → 실행. `ALREADY_RUNNING`의 jobExecutionId는 실행 중인 실행의 id다.
3. **runKey 조회**: transactionSyncJob은 identifying 파라미터에 fromYm·toYm이 있어 JobExplorer API로는 runKey만으로 찾을 수 없다. 그래서 Batch 메타 SQL(`BatchMetadataQueryRepository`)로 찾는다. 같은 runKey에 기간이 다른 JobInstance가 둘 이상이면 `INVALID`를 돌려준다(어느 쪽을 이을지 임의로 고르지 않는다. 스펙 매트릭스에 없는 경우).
4. **기동 정리는 IngestJobRunner와 같은 잠금 안에서 실행하고, 이 JVM이 등록한 실행은 건너뛴다.** 웹 서버가 ApplicationReadyEvent 전에 요청을 받아 실행을 등록하는 경우(163 REST)를 막기 위해서다. 원장을 먼저, 메타를 나중에 바꾼다(중간 실패 시 다음 기동에서 다시 정리된다). 정리 실패는 error 로그만 남기고 기동은 막지 않는다.
5. 정리된 원장의 `finished_at`은 정리 시각으로 둔다. `last_error_message`는 고정 한국어 문구다.
6. `failRunningTasks`는 스펙대로 아파트·실거래 원장을 모두 갱신한다. 단일 인스턴스 전제에서 기동 시점의 RUNNING은 모두 고립 행이므로 안전하다. 다만 실행 중 실행과 runKey가 다른 RUNNING 원장은 건드리지 않는다(스펙 "같은 runKey").
7. "서버 강제 종료" 테스트는 실패한 실제 실행의 메타·원장을 SQL로 STARTED/RUNNING 상태로 되돌려 재현했다. 스레드를 실제로 죽이는 방식은 쓰지 않았다.

## 163이 이어서 쓸 지점

- 클래스: `com.ssafy.ssabangpalbang.batch.run.IngestJobRunner` (`@Component`)
  - `public RunResult restart(String jobName, String runKey)`
  - 내부: `private final ReentrantLock lock`, `private final TaskExecutorJobLauncher launcher`(비동기), `Optional<JobExecution> findRunningIngestExecution()`(package-private), `launchedExecutionIds`(등록한 실행 id. 실행 등록 직후 반드시 add해야 기동 정리가 건드리지 않는다)
  - 163의 `startNew(...)` 구현 방식: `lock.lock()` → `findRunningIngestExecution()`이 있으면 `RunResult.alreadyRunning(id, msg)` → `launcher.run(job, params)` → `launchedExecutionIds.add(id)` → `RunResult.started(...)` → finally unlock. `JobInstanceAlreadyCompleteException`은 ALREADY_COMPLETED로, `JobExecutionAlreadyRunningException`은 ALREADY_RUNNING으로, `JobRestartException`·`JobParametersInvalidException`은 INVALID로 매핑한다.
- 동작 요약: 두 Job 합쳐 한 번에 하나만 실행한다. 실행 중이면 기다리지 않고 ALREADY_RUNNING을 돌려준다. STARTED는 등록만 됐다는 뜻이고, 결과는 Batch 메타·원장으로 확인한다. `JobLauncher`로 직접 실행하면 차단되지 않으므로 운영 경로는 반드시 `IngestJobRunner`를 거쳐야 한다.
- 기동 정리는 `InterruptedExecutionRecovery.onApplicationReady()`에서 자동으로 돈다. 163에서 다중 인스턴스가 결정되면 Ask First(DB 잠금 필요)에 해당한다.
- REST 응답 매핑(예: STARTED→202, ALREADY_RUNNING→409)과 ErrorCode/ResponseCode·API.md 갱신은 163 몫이다.

## 다른 레이어·문서 요청

- `.claude/skills/ssbp-backend/references/batch-ingest.md`(담당 경로 밖): "현재 구조"에 `batch/run`(재시작·기동 정리·동시 실행 차단, BATCH_INGEST 12절)과 단일 인스턴스 전제를 추가해 달라.
- `docs/BATCH_INGEST.md` 10.6의 "같은 runKey 재시작·고립 RUNNING은 162."와 5절은 기존 절이라 수정하지 않았다. 필요하면 12절 참조로 바꿔 달라(다른 세션이 BATCH_INGEST를 편집 중일 수 있어 append만 했다).
- frontend·ai 요청: 없음.

## 미실행·남은 이슈

- 스펙 Manual check(로컬에서 실제 프로세스를 강제 종료한 뒤 재기동해 확인): 실행 경로가 163에 생기므로 미실시. 공공데이터·카카오 API 호출도 하지 않았다.
- 159 미결정(m2·m3·m8)은 손대지 않았다.
- `SimpleAsyncTaskExecutor`는 빈이 아니어서 컨텍스트 종료 때 닫히지 않는다. 실행 중 Job 스레드는 JVM 종료 시 끊기고, 다음 기동에서 정리 대상이 된다(설계 의도와 일치).
