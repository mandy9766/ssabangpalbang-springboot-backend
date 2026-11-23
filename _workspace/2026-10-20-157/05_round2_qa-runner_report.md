# QA 결과 (라운드 2, 격리 worktree wt157, HEAD e5bfbfb + 157 변경분)
| 레이어 | 명령 | 결과 | 비고 |
|---|---|---|---|
| backend | ./gradlew test | BUILD SUCCESSFUL, 2258건 / 실패 0 / 에러 0 / 스킵 37 | 343 클래스, 5m41s |
| backend | ./gradlew postgresTest | BUILD SUCCESSFUL, 147건 / 실패 0 / 에러 0 / 스킵 0 | 38 클래스, Docker 기동 확인, 6m54s |
| backend | postgresTest BatchIngestSchemaPostgresTest | 11 통과 | |
| backend | test BatchStartupConfigurationTest | 4 통과 | 기본 test 태스크 쪽 결과 |
| backend | postgresTest Be033ErdV7ConstraintPostgresTest | 3 통과 | |
| backend | runtimeClasspath spring-batch-core | 5.2.6 | |
| docs | grep APARTMENT_NOT_REGISTERED (docs/review 제외) | 0건 | |

## 실패 상세
없음.

## 비고
- 스킵 37건은 기본 test 태스크의 기존 스킵이며 이번 변경과의 관련성은 확인하지 않았다(파일별 사유 미조사).
- 건수는 build/test-results XML의 testsuite 속성 합산값이다.
- BatchStartupConfigurationTest는 postgresTest XML에 없고 test 결과에서 4건 확인.

## 미실행
없음.
