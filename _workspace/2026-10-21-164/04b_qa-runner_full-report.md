# QA 전체 검증 (157~164, 미커밋 작업 트리)

사전 확인: Gradle Test Executor 없음(java 프로세스 중 Test Executor 0, 데몬 IDLE/STOPPED만). Docker 기동 확인.

| 레이어 | 명령 | 클래스 | 건수 | 실패 | 오류 | 건너뜀 | 시간 |
|---|---|---|---|---|---|---|---|
| backend | ./gradlew test | 364 | 2,491 | 0 | 0 | 37 | 5m 9s |
| backend | ./gradlew postgresTest | 53 | 286 | 0 | 0 | 0 | 9m 22s |

기준선(161 R2) 대비: test 2,449 -> 2,491 (+42), postgresTest 216 -> 286 (+70). 실패 0.

건너뜀 37건: 모두 `*LocalIntegrationTest` / `LocalInfrastructureConnectionTest` 16개 클래스(로컬 인프라 필요 테스트, 조건부 스킵). batch 패키지 스킵 없음.

## 실패/오류
없음.

## 162/163/164 신규 테스트 (batch/run, status, web)
| 클래스 | 태스크 | 통과 |
|---|---|---|
| batch.run.IngestJobRunnerPipelineTest | test | 5 |
| batch.run.IngestSchedulerTest | test | 14 |
| batch.web.BatchInternalBlankTokenSecurityTest | test | 1 |
| batch.web.BatchInternalControllerTest | test | 10 |
| batch.run.IngestJobRestartPostgresTest | postgresTest | 7 |
| batch.run.IngestJobRunnerConcurrencyTest | postgresTest | 3 |
| batch.run.IngestPipelinePostgresTest | postgresTest | 7 |
| batch.run.InterruptedExecutionRecoveryPostgresTest | postgresTest | 3 |
| batch.run.RunKeyGeneratorPostgresTest | postgresTest | 6 |
| batch.status.IngestStatusQueryServicePostgresTest | postgresTest | 5 |
| 합계 | | test 30 / postgresTest 31 = 61 (전부 통과) |

참고: batch/config 하위 테스트 클래스는 없음(`batch.BatchStartupConfigurationTest` 는 batch 루트에 있음). batch/status 에 non-postgres 단위 테스트 클래스는 없음.

## 컴파일 경고
- `compileJava`/`compileTestJava` 강제 재컴파일(--rerun-tasks) 결과 javac Note만 존재: "deprecated API 사용 또는 override"(main, test 각각), "unchecked/unsafe 연산"(test). -Xlint 미지정이라 파일 특정 불가. 새 코드 기인 여부는 미확인.
- 테스트 로그에 Hikari "Failed to validate connection ... closed" WARN 다수(postgresTest, 컨테이너/풀 종료 시점 소음, 실패 없음).

## 미실행
없음 (frontend/ai는 요청 범위 밖).
