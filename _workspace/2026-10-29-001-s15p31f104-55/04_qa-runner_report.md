# 04 qa-runner 보고 (오케스트레이터가 반환 메시지를 옮겨 적음)

qa-runner는 파일 쓰기를 하지 않아 반환 메시지를 그대로 정리했다.

| 레이어 | 명령 | 결과 | 비고 |
|---|---|---|---|
| backend | `./gradlew test` | 3631 tests, 0 failed, 37 skipped | 6m56s |
| backend | `./gradlew postgresTest` | 789 tests, 8 failed | 8건 모두 Comment{Create,Delete,Update}PostgresIntegrationTest. V83·MemberWithdrawalPostgresTest 실패 없음 |
| backend | base 5423209에서 Comment* 3클래스 | 8 run, 8 failed | 같은 원인(`CommunityTextModerationService` 빈 없음) → **기존 결함, 이번 변경 무관** |
| ai | 지정 4개 파일 | 19 passed | scratchpad `aivenv` |
| ai | 전체 pytest | 1030 passed, 2 failed, 13 skipped | `test_report_evidence.py` 2건, 변경 전에도 실패(ai-dev 측정). 체크아웃 경로의 "P3" 때문이라는 원인은 qa 미검증 |
| infra | `PYTHON=python bash infra/cd/ops/tests/stub_test.sh` | 70 passed, 0 failed | |
| infra | `python -m unittest test_backup_restore_guards` | 32 passed | pytest 미설치로 unittest 사용 |
| infra | flyway_history_gate V83 분류 | `FLYWAY_GATE=PASS`, V83=ADDITIVE | 운영 이력 없이 로컬 TSV로 분류만 확인 |
| docs | `grep -rn "모든 백업에서 즉시" docs` | 스펙 파일 인용 4건 외 0건 | |
| docs | 인벤토리 경로 재확인 | 미실행 | docs-infra 보고 72건 존재 |

미실행: 운영 `retentioncheck`, ai 컨테이너 `docker logs ai | grep -c X-Amz-Signature`.
정리: base worktree 등록 해제 완료. scratchpad `bw` 폴더는 경로 길이 문제로 남음(무해).
