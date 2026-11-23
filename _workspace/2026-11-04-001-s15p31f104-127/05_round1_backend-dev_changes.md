# 05 round1 backend-dev changes — S15P31F104-127 리뷰 B1

범위: 리뷰 B1만(MINOR m1~m3는 손대지 않음). 사용자 결정 (a) 적용. 커밋 안 함.

## 수정 내용

| 경로 | 변경 |
|---|---|
| `backend/src/main/resources/db/migration/V101__create_location_usage_ledger.sql` | `location_usage_ledger_guard()`: `TG_OP IN ('DELETE','TRUNCATE')`이고 `current_setting('ssabangpalbang.location_ledger_purge', true) = 'on'`이면 통과(DELETE는 `RETURN OLD`, 문장 단위 TRUNCATE는 `RETURN NULL`). UPDATE는 플래그와 관계없이 23514. 위 주석("UPDATE 항상 금지, DELETE·TRUNCATE는 플래그 트랜잭션만, 플래그를 켜는 코드는 파기 작업과 데모 리셋뿐")과 `COMMENT ON TABLE` 갱신. 트리거 정의(이름·대상)는 그대로. V101은 미적용 새 파일이라 직접 수정 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/demoseed/DemoSeedResetService.java` | `reset`의 `TRUNCATE … RESTART IDENTITY CASCADE` 직전 같은 트랜잭션에서 `SET LOCAL ssabangpalbang.location_ledger_purge = 'on'` 실행(+주석 1줄). `@Transactional` 메서드 안이라 SET LOCAL 범위는 리셋 트랜잭션 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/locationledger/domain/LocationUsageRecord.java` | 클래스 주석의 트리거 설명을 새 규칙으로 |
| `docs/ERD.md` | 원장 설명(UPDATE 항상 금지, DELETE·TRUNCATE는 플래그 트랜잭션만, 플래그를 켜는 코드 2곳), 트리거 2행(guard: UPDATE는 플래그 무관 23514 / no_truncate: 플래그 on이면 통과) |
| `docs/privacy/DATA_RETENTION_INVENTORY.md` | 2-1 원장 행 트리거 설명·줄 번호(V101:54~57), 관리자 접근 기록 행 V101 줄 번호(:62 → :67) |
| `docs/API.md` | 위치정보 이용 기록 절 머리말의 append-only 설명 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/locationledger/LocationUsageLedgerPostgresTest.java` | 신규 케이스 2개: (1) 플래그 켠 트랜잭션에서도 UPDATE 23514·행 불변 (2) 플래그 켠 트랜잭션의 TRUNCATE 성공 → 이후 플래그 없는 TRUNCATE는 다시 23514(SET LOCAL이 새지 않음). 기존 "플래그 없는 UPDATE/DELETE/TRUNCATE 23514" 케이스 유지 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/demoseed/DemoSeedResetPostgresTest.java` (신규, `@Tag("postgres")`) | 기존 컨테이너 패턴. (1) 회원·원장·동의 이벤트·보존 아파트가 있는 상태에서 `reset(RESET_TOKEN)` 성공, 원장·동의·회원 0행, 아파트 유지 (2) 리셋 뒤 새 원장 행에 대한 플래그 없는 DELETE·TRUNCATE는 23514. demoseed 프로필은 `DemoSeedRunner`가 앱을 종료시키므로 test 프로필 컨텍스트에서 서비스를 직접 만들고 TransactionTemplate 한 트랜잭션 안에서 호출(실제 `@Transactional` 경로와 같은 조건) |

스펙 문서(`docs/review/spec-s15p31f104-127.md`)는 오케스트레이터가 이미 개정했으므로 수정하지 않았다.

## 테스트

| 명령 | 결과 |
|---|---|
| `./gradlew postgresTest --tests "*LocationUsageLedgerPostgresTest" --tests "*DemoSeedResetPostgresTest" --tests "*MemberWithdrawalPostgresTest" --tests "*FieldVisitBe014PostgresE2ETest"` | **BUILD SUCCESSFUL**. LocationUsageLedgerPostgresTest 12/12, DemoSeedResetPostgresTest 2/2, MemberWithdrawalPostgresTest 16/16, FieldVisitBe014PostgresE2ETest 14/14 (총 44, 실패 0) |
| 음성 대조: `DemoSeedResetService`의 SET LOCAL을 임시로 빼고 `DemoSeedResetPostgresTest` 실행 | 2/2 **실패**(B1 재현 확인) → 원복 후 위 통과 결과 |
| `./gradlew test` 전체 | **BUILD SUCCESSFUL, 514 클래스 3911 테스트, 실패 0·에러 0, skip 40** |
| `test_log_privacy_scan.py` | OK, `findings=14 failures=0`, allowlist 변경 없음(새 로그 없음) |

`Be033ErdV7ConstraintPostgresTest`·`FieldVisitCloseVotePostgresE2ETest`는 이번 수정이 제약·인덱스·정리 코드를 바꾸지 않아 재실행하지 않았다(트리거 함수 본문만 변경, 매니페스트는 트리거를 검사하지 않음).

## 남은 메모

- `flyway_history_gate` 분류는 그대로 non-additive(함수 2·트리거 3·DROP CONSTRAINT 1)라 수동 검토 대상.
- 플래그를 켜는 경로가 파기 작업 + 데모 리셋 2곳이 됐다. 데모 리셋은 `@Profile("demoseed")` 전용이고 토큰 확인 뒤에만 실행된다.
