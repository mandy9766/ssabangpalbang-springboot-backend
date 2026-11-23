# 03 backend-dev changes — S15P31F104-163 수동·스케줄 실행 및 갱신 상태 연결

스펙: `docs/review/spec-ingest-run-schedule.md`(approved, frozen 블록 수정 안 함). 157~162가 커밋되지 않은 작업 트리 위에서
진행했다(선행 머지 조건 무시는 사용자 결정). 스펙이 요구한 범위 밖의 157~162 코드는 고치지 않았다. 예외는 아래 "157~162 파일
수정"에 적은 것뿐이다. 164 스펙 파일은 건드리지 않았다.

**테스트는 실행하지 않았다(사용자 지시).** `./gradlew compileJava compileTestJava`만 실행했다.

## 변경 파일

### 신규 main
- `backend/src/main/java/com/ssafy/ssabangpalbang/batch/BatchRunProperties.java`: `batch.schedule.{enabled,cron,recent-months}`, `batch.internal-token` 바인딩(record). `toString`에서 Token을 가린다. recent-months < 1이면 기동 시 오류
- `.../batch/run/RunKeyGenerator.java`: 두 원장 + `BATCH_JOB_EXECUTION_PARAMS`에서 그날(Asia/Seoul) 최대 번호 + 1. 999 초과 시 `IllegalStateException`
- `.../batch/run/IngestPipelineExecutor.java`: 파이프라인 전용 단일 스레드 실행기(`@Component`, `ingest-pipeline-*`). `TaskExecutor` 타입은 빈으로 노출하지 않음
- `.../batch/run/PipelineTrigger.java`: `SCHEDULE`, `MANUAL`(로그용)
- `.../batch/run/PipelineResult.java`: `record PipelineResult(RunStatus status, String runKey, Long jobExecutionId, String message)`
- `.../batch/run/IngestScheduler.java`: `@ConditionalOnProperty(batch.schedule.enabled=true)`, `@Scheduled(cron = "${batch.schedule.cron:0 0 4 * * *}", zone = "Asia/Seoul")`, 기간 = 이번 달 − (N−1) ~ 이번 달
- `.../batch/config/BatchInternalSecurityConfiguration.java`: `/internal/v1/batch/**` 전용 SecurityFilterChain(`@Order(1)`), 필터 서블릿 자동 등록 끔, `@EnableConfigurationProperties(BatchRunProperties)`
- `.../batch/web/BatchInternalAuthenticationFilter.java`: 리포트 내부 필터와 같은 방식(SHA-256 + `MessageDigest.isEqual`). Token이 비면 모든 요청 미인증, 경고 로그 1회
- `.../batch/web/BatchInternalSecurityErrorHandler.java`: 401/403 공통 응답 래퍼 + `Cache-Control: no-store`
- `.../batch/web/BatchInternalController.java`: `POST /internal/v1/batch/pipelines`, `POST /internal/v1/batch/jobs/{jobName}/restart`, `GET /internal/v1/batch/status`
- `.../batch/web/dto/BatchPipelineRequest.java`, `BatchRestartRequest.java`, `BatchRunResponse.java`, `BatchResponseCode.java`
- `.../batch/status/IngestStatusQueryService.java`, `IngestStatusResponse.java`, `IngestStatusQueryRepository.java`(JdbcTemplate)

### 수정 main
- `.../batch/run/IngestJobRunner.java` (162): 생성자에 `RunKeyGenerator`, `IngestPipelineExecutor` 추가. `startPipeline(fromYm, toYm, trigger)`, 파이프라인 진행 표시(`activePipelineRunKey`), 파이프라인 스레드의 아파트 종료 대기 → 실거래 등록(`continuePipeline`, `launchPipelineTransaction`), 테스트용 `isPipelineActive()`·`setPipelinePollInterval()`(package-private). `restart`에는 "파이프라인 진행 중이면 `ALREADY_RUNNING`" 검사 1개만 추가했다(아래 결정 4)
- `.../global/error/ErrorCode.java`: `BATCH_INTERNAL_AUTHENTICATION_FAILED`(401), `BATCH_INTERNAL_ACCESS_DENIED`(403), `BATCH_JOB_ALREADY_RUNNING`(409), `BATCH_JOB_ALREADY_COMPLETED`(409), `BATCH_RUN_NOT_FOUND`(404), `BATCH_RUN_INVALID`(400)
- `.../global/openapi/OpenApiConfiguration.java`: 보안 스킴 `batchInternalBearerAuth` 추가(기존 스킴은 바꾸지 않음)
- `.../apartment/dataload/DataLoadProperties.java`: `sigungu-codes`·`deal-year-months`·`dry-run` 제거(요청 지연·타임아웃만 유지)
- `.../apartment/dataload/DataLoadClientConfig.java`: 주석의 "dataload 프로필" 문구만 정정
- `backend/src/main/resources/application.yaml`: `batch.schedule.*`(env `BATCH_SCHEDULE_ENABLED`·`BATCH_SCHEDULE_CRON`·`BATCH_SCHEDULE_RECENT_MONTHS`), `batch.internal-token: ${BATCH_INTERNAL_TOKEN:}` 추가, dataload 주석 정정
- `backend/src/main/resources/application-local.yaml`: `dataload.sigungu-codes`·`deal-year-months`·`dry-run` 제거

### 삭제 main
- `.../apartment/dataload/ApartmentDataLoadRunner.java`
- `.../apartment/dataload/ApartmentDataLoadService.java`
- `.../apartment/dataload/ApartmentTransactionDataLoadRunner.java`
- `.../apartment/dataload/ApartmentTransactionDataLoadService.java`
- 이 네 클래스를 참조하는 테스트는 원래 없었다. 삭제 뒤 `compileTestJava` 통과(정리할 테스트 없음). API 클라이언트(`AptListClient`·`AptBasisInfoClient`·`AptTradeClient`·`KakaoGeocodingClient`)와 공용 매퍼(`support/*`)는 남겼다

### 신규 test
- `backend/src/test/java/com/ssafy/ssabangpalbang/batch/run/RunKeyGeneratorPostgresTest.java` (`@Tag("postgres")`, 6)
- `.../batch/run/IngestPipelinePostgresTest.java` (`@Tag("postgres")`, 5, 외부 클라이언트 4종 mock)
- `.../batch/run/IngestSchedulerTest.java` (단위, 12)
- `.../batch/web/BatchInternalControllerTest.java` (`@WebMvcTest`, 10) + `BatchInternalBlankTokenSecurityTest.java` (`@WebMvcTest`, 1: Token 미설정 401)
- `.../batch/status/IngestStatusQueryServicePostgresTest.java` (`@Tag("postgres")`, 4)
- `.../batch/run/IngestPipelineTestSupport.java`: 공용 도구(Batch 메타 삭제, 파이프라인 종료 대기, 실행 id 조회)

### infra
- `infra/docker-compose.prod.yml`: `app.environment`에 `BATCH_SCHEDULE_ENABLED`(기본 false), `BATCH_SCHEDULE_CRON`(기본 `0 0 4 * * *`), `BATCH_SCHEDULE_RECENT_MONTHS`(기본 3), `BATCH_INTERNAL_TOKEN`(기본 빈 값), `PUBLIC_DATA_SERVICE_KEY`(기본 빈 값) 추가. `docker compose -f docker-compose.prod.yml --env-file .env.prod.example config`로 렌더링만 확인했다(컨테이너 기동 없음)
- `infra/.env.prod.example`: 위 5개 변수 이름만 추가(값 모두 비움, 주석으로 기본값 안내)

### docs
- `docs/BATCH_INGEST.md`: 끝에 **13절** 추가(13.1 실행 위치, 13.2 runKey, 13.3 파이프라인, 13.4 정기 실행·환경변수, 13.5 내부 API 요약·노출 범위, 13.6 상태 필드, 13.7 재적재 runbook, 13.8 한계). 기존 1~12절은 수정하지 않았다
- `docs/API.md`: "활성 API 목록" 표 끝(내부 리포트 행 바로 아래)에 3행 추가, "폐기된 API" 바로 앞에 새 절 "내부 배치 적재 API 공통 정책" + 상세 3개 추가. 기존 절은 수정하지 않았다
- `docs/ERD.md`: 변경 없음(스키마 변경 없음)

## Task별 완료 여부

| Task | 상태 |
|---|---|
| [backend] `RunKeyGenerator`, `IngestJobRunner.startPipeline`, `IngestPipelineExecutor` | 완료 |
| [backend] `IngestScheduler` + 속성 | 완료(속성은 새 `BatchRunProperties`, 결정 1) |
| [backend] 내부 API 컨트롤러·인증 필터·보안 설정 | 완료 |
| [backend] `IngestStatusQueryService` | 완료 |
| [backend] 옛 dataload 러너·서비스·설정 삭제(클라이언트 유지), 컴파일·테스트 정리 | 완료(깨지는 테스트 없음) |
| [infra] `docker-compose.prod.yml`, `.env.prod.example` | 완료(값 없음) |
| [backend] 테스트 5종 | 작성 완료, **미실행(사용자 지시)** |
| [docs] `BATCH_INGEST.md` runbook·상태 필드, `API.md` 내부 배치 API | 완료 |

## 컴파일·테스트

- `cd backend && ./gradlew compileJava compileTestJava`: BUILD SUCCESSFUL(마지막 실행 기준. `Note: deprecated/unchecked` 안내만 있음)
- `./gradlew test`, `./gradlew postgresTest`: **미실행(사용자 지시, 164까지 구현 후 일괄 실행)**. 통과 여부는 확인하지 않았다
- 로컬 Postgres 컨테이너(`ssabangpalbang-postgres`)에는 붙지 않았다. 공공데이터·카카오 API 호출 없음

### 실행하지 않은 테스트(164 이후 일괄 실행 대상)

| 클래스 | 종류 | 실행 명령 (`cd backend`) |
|---|---|---|
| `com.ssafy.ssabangpalbang.batch.run.IngestSchedulerTest` | 단위 | `./gradlew test --tests 'com.ssafy.ssabangpalbang.batch.run.IngestSchedulerTest'` |
| `com.ssafy.ssabangpalbang.batch.web.BatchInternalControllerTest` | WebMvc | `./gradlew test --tests 'com.ssafy.ssabangpalbang.batch.web.*'` |
| `com.ssafy.ssabangpalbang.batch.web.BatchInternalBlankTokenSecurityTest` | WebMvc | (위와 같음) |
| `com.ssafy.ssabangpalbang.batch.run.RunKeyGeneratorPostgresTest` | postgres | `./gradlew postgresTest --tests '*RunKey*' --tests '*IngestPipeline*' --tests '*IngestStatus*'` |
| `com.ssafy.ssabangpalbang.batch.run.IngestPipelinePostgresTest` | postgres | (위와 같음, Docker 필요) |
| `com.ssafy.ssabangpalbang.batch.status.IngestStatusQueryServicePostgresTest` | postgres | (위와 같음) |
| 회귀 | 전체 | `./gradlew test`, `./gradlew postgresTest` (특히 162 `batch.run.*` 3종, `OpenApiDocumentationTest`, 리포트 내부 보안 테스트, `BatchStartupConfigurationTest`) |

AC 대응: runKey `_001`/`_002`·두 Job 같은 runKey(Pipeline·RunKey), 아파트 성공/1개 구 실패 시 실거래 실행·`ALREADY_RUNNING` 시 미실행(Pipeline), 2026-10-22→`202608~202610`·2027-01→`202611~202701`(Scheduler), 실행 중 409·스케줄 건너뜀(Pipeline·Controller·Scheduler), 401 3종·Token 미설정 401(Controller·BlankToken), 실패 후 마지막 성공 시각 유지·latestRun 실패(Status), 옛 클래스 부재(컴파일로 확인, `./gradlew test` 통과는 미확인).

## 스펙 해석 결정

1. **속성 클래스를 새로 만들었다(`BatchRunProperties`, prefix `batch`).** Code Map은 `BatchIngestProperties`에 넣으라고 했지만 그 클래스는 prefix가 `batch.ingest`라 frozen 계약 키(`batch.schedule.*`, `batch.internal-token`)를 바인딩할 수 없다. prefix를 바꾸면 158·160 코드가 깨지므로 별도 record로 두었다. 키·환경변수 이름은 스펙 그대로다.
2. **application-prod.yaml은 고치지 않았다.** 새 키는 모든 프로필에 적용되는 `application.yaml`에 env placeholder로 넣었다(prod도 같은 값을 읽는다). 중복 정의를 피했다.
3. **파이프라인 흐름**: 요청 스레드가 잠금 안에서 runKey 생성 → 실거래 파라미터 검증(160 `TransactionSyncJobParametersValidator`를 Job에서 꺼내 그대로 사용, 중복 구현 없음) → 실행 중 검사 → 아파트 Job 등록까지 하고 202. 파이프라인 스레드는 `JobExplorer`를 2초 간격으로 조회해 아파트 종료를 기다린 뒤, 잠금 안에서 실행 중 검사 후 실거래 Job을 등록하고 종료까지 기다린다. 162 비동기 런처를 그대로 쓴다(실행 등록 직후 `launchedExecutionIds`에 추가).
4. **파이프라인 진행 중 플래그를 `restart`에도 적용했다.** 아파트 Job 종료와 실거래 Job 등록 사이(수 초)에는 실행 중 실행이 없어 162 검사만으로는 재시작이 끼어들 수 있다. `restart`에 검사 1개를 추가했다(162 기존 판정 순서·결과는 그대로, 마지막에 하나 추가).
5. **아파트 결과별 처리**: `COMPLETED`·`FAILED`(일부든 전부든) → 실거래 실행, `STOPPED`·`ABANDONED`·`UNKNOWN` → 미실행. 스펙은 "일부 Partition 실패"만 명시했는데, 전체 실패도 FAILED이고 이전 단지 데이터로 매칭이 가능하다는 Design Notes ② 근거가 같아 실행으로 두었다. 엄격하게 바꾸려면 `continuePipeline`의 분기 하나만 고치면 된다.
6. **판정 순서**: 기간 `INVALID`를 실행 중 검사보다 먼저 한다(잘못된 입력은 상태와 무관하게 400).
7. **REST 응답 매핑**: 202 성공은 `ApiResponse.success`(`BATCH_PIPELINE_STARTED`·`BATCH_JOB_RESTARTED`), 실패는 `BusinessException(ErrorCode, message, data)` → 공통 래퍼. 계약 `409 {status: "ALREADY_RUNNING"}`은 래퍼의 `data.status`로 담았다. `data`에는 null이 아닌 `jobName`·`runKey`·`status`·`jobExecutionId`만 넣는다(`BusinessException`이 null 값을 허용하지 않음).
8. **`IngestPipelineExecutor`는 `TaskExecutor` 타입 빈을 노출하지 않는 래퍼 `@Component`다.** `TaskExecutor` 빈을 추가하면 앱 전역 `@Async` 기본 실행기 선택·Boot 자동 구성에 영향을 줄 수 있어서다(현재 `@Async`는 모두 이름 지정이지만 영향 범위를 좁혔다).
9. **상태 조회**: `coveredFromYm/ToYm`은 지역 필터와 무관(스펙상 필터는 `lastSuccessByLawdMonth`만). `latestRun`은 가장 최근에 등록된 적재 Job 실행의 runKey 기준이고, 상태는 Job별 마지막 실행, `failedPartitions`는 그 runKey의 `FAILED` 원장 수(아파트+실거래), `finishedAt`은 실행 중이면 null. Batch 메타 시각(`TIMESTAMP`)은 JVM 기본 시간대로 해석해 Asia/Seoul 오프셋으로 반환한다(운영 `TZ=Asia/Seoul`). `pendingGaps`는 아파트·실거래 결손 모두 포함.
10. **401 응답 코드**는 리포트와 분리해 `BATCH_INTERNAL_AUTHENTICATION_FAILED`를 새로 만들었다.
11. 보안 체인 `@Order(1)`은 리포트 내부 체인과 같은 순서값이다. 두 체인의 `securityMatcher`가 겹치지 않아 문제없다고 판단했다(테스트 미실행이라 회귀 실행 때 확인 필요).
12. 테스트 5종 중 컨트롤러 테스트는 Token 미설정 설정이 다른 컨텍스트라 `BatchInternalBlankTokenSecurityTest`로 한 클래스를 더 나눴다(리포트 내부 API 테스트와 같은 구성). `@Nested` + 다른 `@TestPropertySource`는 실행 확인 없이 쓰기에 위험해 피했다.

## Ask First 점검 결과(중단 사유 없음)

- **`/internal` 외부 노출 여부(확인함, 노출 없음)**: `infra/nginx/ssabangpalbang.conf` 443 서버는 `/api/`, `~ ^/oauth/(kakao|naver)/callback$`, `= /actuator/health`, `= /ws`만 `proxy_pass`하고 마지막 `location /`는 `return 404`다. 80 서버는 HTTPS 리다이렉트, `ssabangpalbang-bootstrap.conf`는 503뿐이다. `infra/docker-compose.prod.yml`의 `app` 포트는 `"127.0.0.1:8080:8080"`(호스트 루프백만). 저장소 안에서 다른 프록시 설정(`*.conf`, Caddyfile 등)은 찾지 못했다. 참고: 같은 compose 네트워크의 `ai` 컨테이너는 `app:8080`에 닿을 수 있다(리포트 Worker가 쓰는 경로). 내부 네트워크이며 배치 Token이 필요하므로 외부 노출로 보지 않았다. 저장소 밖(EC2 보안 그룹·호스트 방화벽, Jenkins 등)은 확인할 수 없다.
- 2대 이상 인스턴스 계획: 저장소에서 발견하지 못함.
- 일일 호출 한도 실측: 실제 API를 호출하지 않았으므로 해당 없음(미실측).
- BE-005 다른 상태 필드 요구: 받지 않음.

## 다른 레이어·문서 요청(담당 경로 밖)

- `.claude/skills/ssbp-backend/references/batch-ingest.md`: "현재 구조"의 `ApartmentDataLoadService`·`ApartmentTransactionDataLoadService`·`dataload`/`dataload-tx` 프로필 설명이 낡았다. 삭제 사실과 `batch/run`(파이프라인·스케줄러), `batch/web`(내부 API), `batch/status`(BE-005 조회), BATCH_INGEST 13절로 갱신해 달라(162 요청도 아직 남아 있음).
- `exec/README.md` 547행: "`PUBLIC_DATA_SERVICE_KEY` … 로컬 `dataload`·`dataload-tx` profile 전용. 현재 운영 Compose에는 주입되지 않음" → 이제 운영 compose `app`에 주입되고 프로필은 제거됨. `BATCH_INTERNAL_TOKEN`·`BATCH_SCHEDULE_*` 행 추가가 필요하다.
- frontend·ai 요청: 없음.

## 남은 이슈

- 테스트 전부 미실행. 특히 `IngestPipelinePostgresTest`는 비동기·래치 기반이라 일괄 실행 때 시간 의존 실패가 없는지 봐 줘야 한다(대기는 모두 상한 30~60초).
- `docs/BATCH_INGEST.md` 7절·`docs/ERD.md` 324행의 "`dataload-tx` 프로필은 163에서 제거될 때까지 실행하지 않는다" 문구는 기존 절이라 고치지 않았다(13절 첫머리에 "제거됨으로 읽는다"고 적음). 필요하면 정리해 달라.
- `demoseed/DemoSeedProperties.java`·`DemoSeedRunner.java` javadoc이 "`ApartmentDataLoadRunner`와 같은 방식"이라고 삭제된 클래스를 언급한다(컴파일 영향 없음, 담당 도메인 밖이라 두었다).
- 스펙 Manual check(로컬 `curl`로 파이프라인 실행 → `/status`)는 실제 키·서버 기동이 필요해 하지 않았다. 162의 "강제 종료 후 재기동" 수동 확인도 이제 실행 경로가 있으나 미실시.
- 159 미결정(m2·m3·m8)은 손대지 않았다.
- 파이프라인 대기 중 서버 종료 시 실거래 Job 미실행(새 파이프라인 필요), 두 Job 사이 몇 초간 `latestRun` 표시 한계는 BATCH_INGEST 13.8에 적었다.
