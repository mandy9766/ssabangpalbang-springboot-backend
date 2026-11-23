# 05 round4 — docs/API.md 배치 적재 에픽(157~164) 대조·갱신

범위: `docs/API.md`만 수정. 코드·다른 문서는 변경하지 않음. 커밋하지 않음. 문서 변경이라 gradle 미실행.
코드 경로 접두사 `B/` = `backend/src/main/java/com/ssafy/ssabangpalbang/`. API.md 행 번호는 수정 후 기준.

## 1. 고친 항목

| # | API.md 행 | 변경 | 근거 |
| --- | --- | --- | --- |
| 1 | 21299 | 쌍둥이 거래 "알려진 한계" 문장에 남는 1건 = 해제 안 된 것 중 최고가(모두 해제면 최고가 해제 거래), 나머지 가격·해제 정보 미저장 추가 | `B/batch/transaction/TradeDuplicateResolver.java:62-65`, BATCH_INGEST 10.5·10.7 |
| 2 | 21302 (신규) | D2: 재수집 매칭 실패·관리자 수동 규칙 삭제 시 거래 행 삭제 → 목록에서 빠짐, 결손 이동, 규칙 재생성 시 재처리로 복귀(새 행이라 `transactionId` 바뀜), `legal_dong_code` 없으면 그 월 재수집 필요. 관리자 기능은 207 예정으로 표기 | `B/batch/transaction/TransactionUpsertRepository.java:107-117`, `TransactionSyncWriter.java:106-112`, `B/batch/matching/ApartmentMatchRuleDeletionService.java:108`, BATCH_INGEST 9.7·10.5 |
| 3 | 21303 | 재적재 방법 "TransactionSyncJob 실행" → "13.7 절차에 따라 `POST /internal/v1/batch/pipelines`". 적용 대상에 매칭 실패 거래 삭제 추가 | 옛 적재기 삭제·파이프라인 경유(BATCH_INGEST 13·13.7), `IngestJobRunner`만 실행 경로(12.5) |
| 4 | 21433 | `dataUpdatedAt`은 현재 응답에 없음, 사용자용 수집 상태 REST API 없음(BE-005 예정) 명시 | `B/` 전체에서 `IngestStatusQueryService` 사용처는 `B/batch/` 안(`BatchInternalController`)뿐, `dataUpdatedAt` 0건 |
| 5 | 34305-34309 | 공통 정책: 실행 결과 오류의 최상위 `message`는 실행기 설명(ErrorCode 기본 메시지 아님), 오류 `data`는 null 항목 생략·순서 비보장, 성공 `data`는 null 포함 | `B/global/error/GlobalExceptionHandler.java:37-49`(`withMessage`), `B/batch/web/BatchInternalController.java:171-179`, `B/batch/web/dto/BatchRunResponse.java:39-52`, `B/global/error/BusinessException.java:35`(`Map.copyOf` → 순서 비보장), Jackson null 포함(기본값) |
| 6 | 34316, 34318 | 401 `message`·`data=null`, 400 `COMMON_INVALID_REQUEST`의 `data` = `{field, reason}`(본문 파싱 불가면 null) | `B/batch/web/BatchInternalSecurityErrorHandler.java:42-48`, `B/global/error/ErrorCode.java:583-587`, `GlobalExceptionHandler.java:51-154,208-216` |
| 7 | 34331-34333 | 정기 실행은 `BATCH_SCHEDULE_ENABLED=true`일 때만(기본 꺼짐), 같은 "경로" → 같은 실행 로직 `IngestJobRunner.startPipeline` | `B/batch/run/IngestScheduler.java:33,67`, `B/batch/BatchRunProperties.java:10,41-43` |
| 8 | 34353 | 240개월은 기본값(`batch.ingest.transaction.max-months`), 양 끝 포함 | `application.yaml:90`, `B/batch/transaction/TransactionSyncJobParametersValidator.java:58-60` |
| 9 | 34357-34360 | 400 사유(runKey 999 소진, 종료 중 실행기 거절) 처리 기준에도 명시. 기간 오류가 실행 중 검사보다 먼저라 실행 중이어도 400 | `B/batch/run/IngestJobRunner.java:133-137,143-158,167-172` |
| 10 | 34367-34369 | D3 runKey의 `transactionSyncJob` 재시작은 404 `NOT_FOUND`(13.3). 아파트 Job `STOPPED`·`ABANDONED`·`UNKNOWN` 미실행, 실거래 등록 직전 다른 Job 실행 중이면 건너뜀 | `IngestJobRunner.java:306-323,350-360`, BATCH_INGEST 13.3 |
| 11 | 34393 | 202 필드 표에 `jobName`(항상 null) 추가 | `BatchRunResponse.java:28-31` |
| 12 | 34401-34406 | 파이프라인 오류 `data` 구성(status, jobExecutionId만), ALREADY_RUNNING `jobExecutionId` 없음 2가지(①두 Job 사이 대기 ②`JobExecutionAlreadyRunningException`)로 정리, INVALID에 `200601` 이전·아파트 Job 등록 거절 추가 | `B/batch/run/PipelineResult.java:22-31`, `IngestJobRunner.java:149-158,192-196` |
| 13 | 34456-34468 (신규 절) | 재시작 "처리 기준" 표를 BATCH_INGEST 12.2와 같은 판정으로 추가(`jobExecutionId` 유무 포함, D3 runKey 실거래 NOT_FOUND) | `IngestJobRunner.java:213-283`, `B/batch/run/RunResult.java:9-13` |
| 14 | 34490-34496 | 재시작 202 필드 표 추가 | `BatchRunResponse.java:33-36`, `BatchInternalController.java:124-129` |
| 15 | 34500-34523 | 재시작 오류 표: ALREADY_RUNNING에 두 Job 사이 대기, NOT_FOUND에 D3 runKey, INVALID에 재시작 거절(`JobRestartException`) 추가. `ALREADY_COMPLETED` 오류 예시 JSON 추가(메시지는 코드 문자열 그대로) | `IngestJobRunner.java:238-242,270-279`, `BatchInternalController.java:171-179` |
| 16 | 34535 | 연동여부: BE-005가 서비스를 "사용" → "주입해 쓸 예정, 사용자용 REST API 없음" | 위 4번과 같음, BATCH_INGEST 13.6 마지막 항목 |
| 17 | 34581-34603 | `/status` 필드 표: `latestDealDate` 타입 `String(yyyy-MM-dd)`, `lastSuccessByLawdMonth[]` 하위 필드 3개·빈 배열, `latestRun.runKey` 추가, `latestRun`은 MAX runKey 기준(163 m7), `BatchStatus` 값 전체, `transactionStatus=null` 사유(시작 전·두 Job 사이·D3 건너뜀), `failedPartitions` 감소, `pendingGaps` Long·오름차순·`{}`. `latestRun` 해석 4줄(D3는 restart 없이 새 파이프라인) 추가 | `B/batch/status/IngestStatusResponse.java:19-47`, `IngestStatusQueryRepository.java:52-83,119-131`, `IngestStatusQueryService.java:32-74`, BATCH_INGEST 13.6 |

확인 결과 이미 맞아 그대로 둔 것: 경로·메서드·HTTP 상태(202/400/401/404/409/200), 응답 code 값(`BATCH_PIPELINE_STARTED`·`BATCH_JOB_RESTARTED`·`BATCH_STATUS_SUCCESS`, ErrorCode 6개), 요청 필드·형식(`fromYm`·`toYm` `\d{4}(0[1-9]|1[0-2])`, `runKey` `\d{8}_\d{3}`, `lawdCode` `\d{5}`), 인증 정책(전용 체인 `@Order(1)`, 빈 Token이면 전부 401, 403 미발생), 202·409·200 예시 JSON 필드명, D3 처리 기준·13.3 조치 문구(34363-34366).

## 2. 코드·다른 문서와 다르지만 고치지 않은 것

| 항목 | 내용 | 이유 |
| --- | --- | --- |
| 목차 190-192행 상태 "진행 중" | 문서 안에 상태 기준 정의가 없다. 코드가 master에 있는 API도 "진행 중"이다(`/api/v1/notifications` GET·`read-all`, `/api/v1/auth/password-reset/request` — `NotificationController.java:23,69`, `AuthController.java:53`). "완료"인 내부 리포트 API는 연동여부가 "실제 Worker E2E 미검증"이다. 구현·테스트 기준인지 머지 기준인지 판단할 수 없어 바꾸지 않았다. 담당자 최태선은 유지 | 지시대로 기준 불명 시 보고만 |
| 최종 갱신 헤더 | API.md 3행 `최종 갱신: 2026-07-31`만 있고 변경 이력 표는 없다. 163·round2·round3 수정 때도 갱신하지 않았다 | 표가 없어 추가하지 않음. 날짜를 바꿀지는 팀 판단 |
| `IngestStatusQueryService` Javadoc(15-16행) | "BE-005 화면·챗봇이 … 보여 줄 때 쓰고"라고 현재형이지만 사용처는 내부 API뿐 | 코드 수정 금지 |
| `BatchRunResponse.toErrorData`(39-52행) | `LinkedHashMap`으로 순서를 잡지만 `BusinessException` 생성자(`BusinessException.java:35`)가 `Map.copyOf`로 복사해 JSON 항목 순서는 보장되지 않는다. 기능 영향 없음. API.md에는 "순서는 보장하지 않는다"로 적음 | 코드 수정 금지 |
| `BatchRunResponse` `@param jobExecutionId`(16행)·Swagger restart 409 설명 | null 경우(두 Job 사이 대기, 등록 단계 거절)를 적지 않음. `RunResult`·`PipelineResult` Javadoc에는 있음 | 코드 수정 금지 |
| m7 이슈 번호 | 지시문은 "162 m7"이나 코드(`IngestStatusQueryRepository.java:67`)와 BATCH_INGEST 13.6은 "163 m7". API.md는 163 m7로 적음 | 코드·정본 기준 |
