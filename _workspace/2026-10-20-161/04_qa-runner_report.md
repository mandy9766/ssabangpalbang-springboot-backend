# QA 결과 - S15P31F104-161 (backend만)

시작 전 확인: Gradle 데몬 15856 IDLE, 실행 중인 테스트 없음. Testcontainers만 사용(로컬 ssabangpalbang-postgres 미접속). 코드 수정 없음.

| 레이어 | 명령 | 결과 | 비고 |
|---|---|---|---|
| backend | `./gradlew test --rerun` | BUILD SUCCESSFUL (2m 13s). 358 클래스 / 2,440건, 실패 0, 오류 0, 건너뜀 37 | `build/test-results/test` XML 집계 |
| backend | `./gradlew postgresTest --rerun` | BUILD SUCCESSFUL (5m 55s). 44 클래스 / 212건, 실패 0, 오류 0, 건너뜀 0 | `build/test-results/postgresTest` XML 집계 |

## 160 테스트 동작 불변 확인 (결과 XML, 이번 실행 timestamp 2026-10-21T02:51Z)
| 클래스 | tests | 실패 | 오류 | 건너뜀 |
|---|---|---|---|---|
| TransactionSyncWriterPostgresTest | 10 | 0 | 0 | 0 |
| TransactionSyncJobPostgresTest | 16 (기존 13 + 161 신규 3, testcase 16건 확인) | 0 | 0 | 0 |
| TransactionGapReprocessorPostgresTest (161 신규) | 18 | 0 | 0 | 0 |

03 보고서 수치와 일치(기본 358/2,440/skip 37, postgres 44/212). 기존 160 Writer 10건은 통과. Job 13건 무수정 여부는 이름별 diff는 하지 않았고 보고서 기재(무수정 + 3건 추가)와 XML 총 16건 통과로만 확인.

## 실패 상세
없음.

## 미실행
- frontend / ai: 변경 없음(요청 범위 밖).
- stt-kafka-e2e 태그: 기본 제외 대상.
- 기본 test의 건너뜀 37건은 기존 @Disabled/조건부 건너뜀(이번 변경과 무관해 보이나 건별 원인은 확인하지 않음).
