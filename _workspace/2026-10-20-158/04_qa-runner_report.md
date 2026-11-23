# QA 결과 (S15P31F104-158, backend)
| 레이어 | 명령 | 결과 | 비고 |
|---|---|---|---|
| backend | ./gradlew test --rerun | 통과 (348 클래스, 2291 tests, 실패 0, 오류 0, skipped 37) | BUILD SUCCESSFUL 4m53s. 첫 실행은 UP-TO-DATE라 --rerun으로 강제 재실행 |
| backend | ./gradlew postgresTest --rerun | 통과 (40 클래스, 167 tests, 실패 0, 오류 0, skipped 0) | BUILD SUCCESSFUL 7m13s. Docker 정상(ssabangpalbang-postgres healthy) |

skipped 37은 기본 test의 기존 @Disabled/assume 계열로, 이번 변경 실패와 무관(미분석).
postgresTest 시작 전 실행 중인 다른 gradle 테스트 프로세스 없음 확인(유휴 데몬만 존재).

## 실패 상세
없음.

## 미실행
- frontend/ai: 요청 범위 외(backend만).
