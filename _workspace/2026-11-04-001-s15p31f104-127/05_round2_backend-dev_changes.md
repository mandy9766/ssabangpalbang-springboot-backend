# 05 round2 backend-dev changes: S15P31F104-127, flyway-guard 대응

이 라운드는 사용자 결정(스펙 27·30행, D3, Spec Change Log 2026-11-05)만 반영했다. V101은 develop에 없고 운영에도 적용되지 않았으므로 새 번호를 만들지 않고 V101 파일을 직접 고쳤다.

- 커밋: `a563e9fe` `🐛 fix(S15P31F104-127): flyway-guard 허용 형태로 V101 정리(TRUNCATE 트리거 제거, 관리자 열람 감사 전용 테이블)`(+ Co-Authored-By). 푸시는 하지 않았다.
- origin/develop 최신(`dde9ecfd`) 기준으로 Flyway 최고 버전은 여전히 V100이다. V101을 쓰는 원격 브랜치는 이 브랜치 하나뿐이다.

## 가드 결과

| 확인 | 결과 |
|---|---|
| `migration_sql_policy.inspect_sql(V101, False)`, `inspect_sql(V101, True)` | `['REVIEW_REQUIRED'] []`. 검토 해시를 등록하면 통과한다 |
| `migration_guard.py --repo . --base origin/develop --head HEAD` (BASE `dde9ecfd`, HEAD `a563e9fe`) | 결과는 `{"code": "REVIEW_REQUIRED", "path": "V101__create_location_usage_ledger.sql", "sha256": "eae09fb68adb7b782806c03fa7a24a04de9bcb4cd2f40367fd5fc3c79178354f"}` 하나뿐이고 판정은 `MIGRATION_GUARD=BLOCKED`(종료 코드 1)다. 운영 검토 해시를 등록하기 전에는 이 판정이 정상이다. UNSUPPORTED_SQL은 없다 |
| **새 sha256** | **`eae09fb68adb7b782806c03fa7a24a04de9bcb4cd2f40367fd5fc3c79178354f`** (`sha256sum`으로 같은 값 확인) |

이제 V101에는 아래 문장만 남는다.

- `CREATE TABLE` 3개: `location_consent_event`, `location_usage_ledger`, `location_ledger_view_audit`
- `CREATE INDEX` 6개
- `RETURNS trigger` plpgsql 함수 2개와 `BEFORE UPDATE OR DELETE` / `BEFORE UPDATE` 행 트리거 2개
- `COMMENT ON TABLE/COLUMN`

`ALTER TABLE admin_audit_log DROP/ADD CONSTRAINT`와 TRUNCATE 트리거는 삭제했다.

## 변경 파일

| 경로 | 변경 |
|---|---|
| `V101__create_location_usage_ledger.sql` | `location_usage_ledger_no_truncate` 트리거와 가드 함수의 TRUNCATE 분기를 삭제했다. 이제 UPDATE는 항상 23514이고 DELETE는 purge 플래그가 켜져 있을 때만 통과한다. `admin_audit_log` ALTER 두 문장을 삭제했다. 신규 `location_ledger_view_audit` 테이블을 V88 `residence_evidence_access_log`와 같은 모양으로 추가했다: `target_member_id`에는 FK가 없고 `ck_location_ledger_view_audit_action`, 인덱스 3개, COMMENT TABLE/COLUMN을 둔다. 머리 주석과 `COMMENT ON TABLE location_usage_ledger`도 갱신했다 |
| `admin/domain/AdminAuditAction.java` | origin/develop 원문으로 되돌렸다(두 값 제거) |
| `demoseed/DemoSeedResetService.java` | origin/develop 원문으로 되돌렸다(B1 때 넣은 `SET LOCAL`과 주석 제거) |
| `locationledger/domain/LocationLedgerViewAudit.java`, `LocationLedgerViewAction.java` (신규) | `@Immutable` 엔티티와 action enum이다 |
| `locationledger/repository/LocationLedgerViewAuditRepository.java` (신규) | `save`만 노출한다 |
| `locationledger/service/LocationLedgerAuditRecorder.java` | 새 테이블에 저장한다. 둘 다 REQUIRES_NEW로 커밋하며, 열람은 `LOCATION_LEDGER_VIEWED`, 거부는 `LOCATION_LEDGER_VIEW_DENIED`로 남긴다 |
| `locationledger/controller/AdminLocationUsageController.java`, `domain/LocationUsageRecord.java` | 주석을 새 테이블과 새 트리거 규칙에 맞췄다 |
| `test/.../AdminLocationUsageHttpTest.java` | 새 리포지토리를 mock하고 새 엔티티의 필드(`login_id`, `target_member_id`, `action`)로 단언한다 |
| `test/.../LocationLedgerMemberHttpTest.java` | mock 대상을 새 리포지토리로 바꿨다 |
| `test/.../LocationUsageLedgerPostgresTest.java` | TRUNCATE 23514 기대를 제거하고 플래그 켠 TRUNCATE 케이스를 다음 케이스로 바꿨다: 플래그 켠 DELETE는 허용되고, 그 뒤 플래그 없는 DELETE는 23514다. "pg_trigger에 `location_usage_ledger_guard`만 있음" 케이스를 추가했다. 관리자 감사 케이스는 새 테이블 기준이며 다음을 확인한다: 열람과 거부가 login_id·ip와 함께 남는다, `admin_audit_log`는 0행이다, 없는 회원 ID 거부도 기록된다(FK 없음), `admin_audit_log`에 `LOCATION_LEDGER_VIEWED`를 넣으면 CHECK 23514다(CHECK 미변경). 다음 기대는 유지했다: UPDATE와 플래그 없는 DELETE는 23514, 플래그 켠 UPDATE도 23514 |
| `test/.../DemoSeedResetPostgresTest.java` | "원장·동의 행이 있어도 리셋 성공"을 유지했다. 리셋 뒤 확인은 플래그 없는 DELETE 23514만 남겼다(TRUNCATE 기대 제거) |
| `test/.../Be033ErdV7ConstraintPostgresTest.java` | `admin_audit_log` CHECK 조각을 develop 원문으로 되돌렸다. `location_ledger_view_audit`의 FK 1개, CHECK 1개(조각 포함), 인덱스 3개(정의 포함)를 추가했다 |
| `infra/cd/ops/retentioncheck.sh` | `LOCATION_LEDGER_VIEW_DENIALS_LAST_31D`를 `table_count`로 `location_ledger_view_audit`에서 센다. V101 적용 전에는 `TABLE_ABSENT`다. 머리 설명도 바꿨다 |
| `infra/cd/ops/tests/stub_test.sh` | pg 스텁 패턴을 `*admin_audit_log*`에서 `*location_ledger_view_audit*`로 바꿨다. 76번(테이블 없음)에 `LOCATION_LEDGER_VIEW_DENIALS_LAST_31D=TABLE_ABSENT` 기대를 추가했다 |
| `docs/API.md` | 원장 append-only 설명을 "UPDATE 항상, DELETE는 파기 작업만, TRUNCATE 경로 없음"으로 고쳤다. 관리자 열람 감사 위치를 `location_ledger_view_audit`(1년, 탈퇴 파기 대상 아님)로 바꿨다 |
| `docs/ERD.md` | 다음을 반영했다: 새 테이블 행과 제약·인덱스 5행, `admin_audit_log` 두 행(설명·CHECK)을 develop 원문으로 원복, TRUNCATE 트리거 행 삭제, 원장 설명, 기존 행 처리, CD 게이트 문구(REVIEW_REQUIRED) |
| `docs/privacy/DATA_RETENTION_INVENTORY.md` | 다음을 반영했다: `admin_audit_log` 관련 세 곳(2-1 관리자 접근 기록 행, 4-1 문단, 4-1 표)을 develop 원문 기준으로 원복, 2-1·4-1·5절에 "위치 원장 열람 기록" 행 추가, 4-1 문단을 "세 테이블"로 수정, 원장 행의 트리거 설명(V101:45~53, TRUNCATE 트리거 없음), 5-2 열람 경로 문구, 변경 이력 2026-11-05 |
| `docs/deferred-work.md` | 1년 정리 대상을 `location_ledger_view_audit`로 바꿨다 |
| `docs/review/spec-s15p31f104-127.md` | 직접 고치지 않았다. 오케스트레이터가 고쳐 둔 작업 트리 변경(라운드2 결정 반영)을 같은 커밋에 포함했다. 따로 커밋해야 하면 알려 달라 |

회원 탈퇴 파기(`MemberDataPurgeRepository`)는 새 테이블을 건드리지 않는다. 관리자 행위 기록이기 때문이다.

## 테스트

| 명령 | 결과 |
|---|---|
| `./gradlew postgresTest`로 LocationUsageLedger, DemoSeedReset, MemberWithdrawal, FieldVisitBe014, FieldVisitCloseVote, Be033 실행 | 63개 중 62개 통과. LocationUsageLedgerPostgresTest 13/13, DemoSeedResetPostgresTest 2/2, MemberWithdrawalPostgresTest 16/16, FieldVisitBe014PostgresE2ETest 14/14, FieldVisitCloseVotePostgresE2ETest 13/13, Be033ErdV7ConstraintPostgresTest 4/5 |
| Be033 실패 1건 비교 | develop baseline(408fcb35 스키마)과 unexpected/missing 집합이 FK·cascade FK·UNIQUE·CHECK 네 묶음 모두 **동일**하다. 새로 생기거나 사라진 항목은 0개이고, location 관련 항목은 없다. V101의 FK·CHECK·인덱스는 매니페스트와 일치한다 |
| 관리자 열람 HTTP 테스트 | AdminLocationUsageHttpTest 6/6, LocationLedgerMemberHttpTest 5/5 (전체 test 실행 결과에 포함) |
| `./gradlew test` 전체 | **BUILD SUCCESSFUL. 514개 클래스, 3911개 테스트, 실패 0, 에러 0, skip 40** |
| `test_log_privacy_scan.py` | OK (`findings=14 failures=0`), allowlist 변경 없음 |
| `PYTHON=…/Python312/python bash infra/cd/ops/tests/stub_test.sh` | **89 passed, 0 failed**. 끝난 뒤 `ps -ef`로 stub·retentioncheck 자식 프로세스가 남지 않은 것을 확인했다 |

## 메모

- PR에 적을 것: V101은 `REVIEW_REQUIRED`다. 운영 검토자가 위 sha256을 등록해야 flyway-guard를 통과한다.
- 앱 코드에는 원장 TRUNCATE 경로가 없다. 데모 리셋(demoseed 프로필)은 TRUNCATE CASCADE로 원장도 비우는데, 결정대로 이를 허용한다.
