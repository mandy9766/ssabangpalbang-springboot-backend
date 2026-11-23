# QA 결과 (라운드 3, 최종 전체 회귀, 2026-10-22)
사전 확인: Gradle Test Executor 없음(GradleWorkerMain 4개는 컴파일 워커 데몬). 진행.

| 레이어 | 명령 | 클래스 | 건수 | 실패 | 오류 | 건너뜀 |
|---|---|---|---|---|---|---|
| backend | ./gradlew test | 364 | 2,491 | 0 | 0 | 37 |
| backend | ./gradlew postgresTest | 53 | 289 | 0 | 0 | 0 |

## 기준선 대비
- test 2,491 = 기준선과 동일(건너뜀 37 동일). U1 추가 3건은 전부 postgres 태그라 test 쪽 증감 없음과 부합.
- postgresTest 286 -> 289 (+3) = IngestConsistencyCheckerPostgresTest +2, IngestPipelineIntegrationPostgresTest +1 과 일치.

## 실패 상세
없음.

## 미실행
없음. (postgresTest 중 Hikari "connection closed" WARN은 컨테이너 종료 후 로그이며 실패 아님.)
