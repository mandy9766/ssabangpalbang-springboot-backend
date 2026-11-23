# QA 결과 (S15P31F104-127 / BE-032)

기준 develop 408fcb35, 미커밋 변경 32개 경로(작업 트리). 코드·테스트 수정 없음.

| 레이어 | 명령 | 결과 | 비고 |
|---|---|---|---|
| backend | `./gradlew cleanTest test` | 통과: 3911 tests, 실패 0, 오류 0, skipped 40 | BUILD SUCCESSFUL 7m52s |
| backend postgres | `./gradlew postgresTest --continue --tests` 5개 클래스 | 58 중 실패 1 | 아래 |
|  | LocationUsageLedgerPostgresTest | 10/10 통과 | |
|  | MemberWithdrawalPostgresTest | 16/16 통과 | |
|  | FieldVisitBe014PostgresE2ETest | 14/14 통과 | |
|  | FieldVisitCloseVotePostgresE2ETest | 13/13 통과 | |
|  | Be033ErdV7ConstraintPostgresTest | 5 중 1 실패 | develop에서도 동일 실패(아래) |
| infra | `python -m unittest infra/scripts/tests/test_log_privacy_scan.py` | 6 통과 | findings=14 failures=0. `git diff`/status로 infra/scripts 변경 없음(allowlist 포함) |
| infra | `PYTHON=.../Python312/python bash infra/cd/ops/tests/stub_test.sh` | 89 passed, 0 failed | retentioncheck 원장 키 2건 ok. 첫 실행은 내가 건 timeout 580초에 끊겨 재실행(전체 약 20분) |
| frontend | `npm run typecheck` | 통과 | |
| frontend | `npm run lint` | 에러 0, 경고 2 | community.tsx withSequence, home.tsx hasUnread 미사용(변경 파일 아님) |
| frontend | `npm run test` | 412 통과 / 0 실패 | test:release-track 포함 |
| spec grep | V101 `lat\|lng\|lon\|coord\|distance\|fingerprint` | 0건 | 컬럼 정의 없음 |
| spec grep | origin/develop 마이그레이션 최신 | V100 | 모든 원격 ref에서 V101 파일 없음 |

## 실패 상세
- Be033ErdV7ConstraintPostgresTest.현재_운영_스키마의_FK_UNIQUE_CHECK_정의가_확정_매니페스트와_일치한다 — AssertJ MultipleFailures 4건(foreign keys, cascade foreign keys, unique constraints, check constraints). 원인: bm_billing_*, bm_inquiry*, business_performance_event, service_metric_event, field_photo_draft* 등 BM/사진 초안 계열 FK·UNIQUE·CHECK가 매니페스트에 없음(unexpected).
- develop 408fcb35 별도 worktree에서 같은 클래스만 실행: 동일하게 5 중 1 실패, 같은 4개 failure 라벨. 실패 메시지의 not found/unexpected 요소 212개가 작업 트리와 집합 비교로 완전히 일치(차집합 0/0). 작업 트리 쪽 "actual" 덤프에만 location_usage_ledger 항목이 추가로 보이고(develop 0회, 작업 트리 15회), 불일치 요소에는 포함되지 않음 = 변경 이전부터 있던 실패이며 BE-032가 만든 것이 아님. 담당: 이 이슈 범위 밖(BE-033 매니페스트 정비).
- 참고: 작업 트리 쪽 기대 목록이 location_usage_ledger를 이미 반영했는지는 별도 확인하지 않음(불일치 집합에 없으므로 반영된 것으로 추정).

## 미실행
- 스펙 Manual checks(로컬 compose gps 앱 시나리오, 관리자 웹 조회 2행, flyway_history_gate 수동 검토 보고) — 수동 절차, 미실행.
- `npm run test:release-track`는 단독 실행하지 않고 `npm run test`에 포함되어 통과.

## 정리
- git worktree 제거 완료(등록 해제). 경로가 길어 git의 디렉터리 삭제가 실패했고, 스크래치패드의 wt 폴더 잔여물은 수동 삭제 필요할 수 있음(저장소 영향 없음). 작업 트리 변경 수는 시작 때와 같음.
- stub_test 자식 프로세스 잔존 없음.
