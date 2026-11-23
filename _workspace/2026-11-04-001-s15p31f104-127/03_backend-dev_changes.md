# 03 backend-dev changes — S15P31F104-127 (BE-032) 위치정보 이용 기록 원장

- 브랜치: `feature/S15P31F104-127-location-usage-ledger` (develop `408fcb35` 기준), 커밋·푸시 안 함
- 스펙: `docs/review/spec-s15p31f104-127.md` (Q1~Q8 권장안 확정본). 조건 분기는 권장안 쪽만 구현
- Flyway 번호: 구현 직전 `git fetch` 후 develop·모든 원격 브랜치 확인 → 최고 V100, **V101 사용**(충돌 없음)

## 1. 변경 파일

### backend main (신규 `locationledger/` 패키지)
| 경로 | 내용 |
|---|---|
| `backend/src/main/resources/db/migration/V101__create_location_usage_ledger.sql` | `location_consent_event`, `location_usage_ledger`, 인덱스 3, append-only 트리거 3(원장 UPDATE/DELETE/TRUNCATE, 동의 UPDATE), `admin_audit_log` action CHECK 교체. 스펙 Contracts DB 그대로 + COMMENT 2줄 |
| `locationledger/domain/LocationUsageRecord.java` | `@Immutable` 원장 엔티티, 정적 팩토리 `use(...)`만(PROVIDE 경로 없음) |
| `locationledger/domain/LocationConsentEvent.java` | `@Immutable` 동의 이벤트, `agreed`/`withdrawn` 팩토리 |
| `locationledger/domain/LocationConsentSnapshot.java` | 최신 동의 이벤트 → 원장 스냅샷(state/eventId/version), NONE↔eventId null 불변식 |
| `locationledger/domain/LocationUsagePurpose`·`LocationProcessingType`·`LocationUsageOutcome`·`LocationConsentState`·`LocationConsentEventType` | enum 5종 |
| `locationledger/repository/LocationUsageRecordRepository.java` | `Repository`(JpaRepository 아님): `saveAndFlush`, `findByMemberId(Pageable)`만 노출 → delete 메서드 없음 |
| `locationledger/repository/LocationConsentEventRepository.java` | `saveAndFlush`, 최신 1건 조회, `lockMember`(`SELECT id FROM member WHERE id=? FOR NO KEY UPDATE`) |
| `locationledger/repository/LocationLedgerPurgeRepository.java` | JdbcTemplate. `SET LOCAL ...purge='on'` + 기간 지난 원장 DELETE(LIMIT), 종료 N일 지난 `field_visit_start_request` DELETE(LIMIT). `Propagation.MANDATORY` |
| `locationledger/config/LocationLedgerProperties.java`, `LocationLedgerConfiguration.java` | `retention-days`(1~3650), `viewer-admin-ids`(Set<Long>, `isViewer`), `start-fingerprint-retention-days`(1~3650), `purge.enabled/cron/batch-size`(1~5000). 범위 밖이면 기동 실패 |
| `locationledger/service/LocationUsageRecorder.java` | `record(memberId, purpose, outcome, studyId, fieldSessionId)`. TransactionTemplate `PROPAGATION_REQUIRES_NEW`로 최신 동의 조회 → INSERT. 모든 RuntimeException(커넥션 획득·커밋 실패 포함)을 `LocationLedgerUnavailableException`으로 감싸고 warn 1줄(`purpose`, `memberId`, 예외 클래스) |
| `locationledger/service/LocationLedgerUnavailableException.java` | 런타임 예외(목적 코드만 보유) |
| `locationledger/service/LocationConsentService.java` | GET/PUT/DELETE 규칙(같은 버전 AGREED면 새 행 없음, AGREED일 때만 WITHDRAWN), 회원 행 잠금으로 직렬화 |
| `locationledger/service/LocationUsageQueryService.java` | 본인 열람, 관리자 열람(입력 검증 → 지정 여부(거부 감사 후 403) → 조회 → 열람 감사 → 응답). `expiresAt`은 응답 생성 시 계산 |
| `locationledger/service/LocationLedgerAuditRecorder.java` | `admin_audit_log`에 `REQUIRES_NEW`로 VIEWED/VIEW_DENIED, `target_type='MEMBER'` |
| `locationledger/service/LocationLedgerPurgeScheduler.java` | `@ConditionalOnProperty(purge.enabled=true)`, cron `0 30 * * * *` Asia/Seoul. 원장·시작 위치 해시를 각각 별도 트랜잭션으로(한쪽 실패해도 다른 쪽 진행), 로그는 건수·예외 클래스만 |
| `locationledger/controller/LocationUsageController.java` | `GET /api/v1/members/me/location-usage` |
| `locationledger/controller/LocationConsentController.java` | `GET/PUT/DELETE /api/v1/members/me/location-consent` |
| `locationledger/controller/AdminLocationUsageController.java` | `GET /api/v1/admin/review/location-usage` |
| `locationledger/dto/**`, `locationledger/code/LocationLedgerResponseCode.java` | 요청/응답 DTO, 성공 코드 5종 |

### backend main (기존 파일 수정)
| 경로 | 내용 |
|---|---|
| `fieldvisit/service/FieldVisitStartService.java` | `requireWithinRadius`에서 거리 계산 후·판정 전 `WITHIN_RANGE`/`OUT_OF_RANGE` 기록(최초 시작은 sessionId null, 후발 참여는 기존 세션 ID). `alreadyStartedFromHistory`·`alreadyStartedExisting`의 `measureDistance` 뒤 `ALREADY_STARTED`. 기록 실패 → `BusinessException(LOCATION_LEDGER_UNAVAILABLE, "…임장을 시작할 수 없어요…")`. `logIdempotencyMismatch` 그대로 |
| `home/service/HomeService.java` | 좌표가 있을 때만 `HOME_WEATHER/USED` 기록. 실패하면 좌표를 null로 보고 다음 임장 → 기본 위치 |
| `apartment/service/ApartmentService.java` | `search`에서 NEARBY면 조회 전에 `APARTMENT_NEARBY_SEARCH/USED` 기록, 실패 → 503. 기존 패턴대로 `@Autowired(required=false)` 필드이며 null이어도 503(조용히 건너뛰지 않음) |
| `chatbot/controller/ChatbotMessageController.java` | `askService.ask` 성공 뒤 `request.location() != null`이면 `CHATBOT_LOCATION/RECEIVED_UNUSED`, 실패는 무시(기록기 warn). `ask` 시그니처 그대로 |
| `global/error/ErrorCode.java` | `LOCATION_LEDGER_UNAVAILABLE`(503), `LOCATION_LEDGER_VIEWER_REQUIRED`(403) |
| `admin/domain/AdminAuditAction.java` | `LOCATION_LEDGER_VIEWED`, `LOCATION_LEDGER_VIEW_DENIED` |
| `member/repository/MemberDataPurgeRepository.java` | `deletePersonalData`에 `DELETE FROM location_consent_event WHERE member_id=?`(:125). 원장은 건드리지 않음 |
| `member/controller/AccountDeletionPageController.java` | `DELETION_NOTICE`에 "위치정보 이용 기록(시각·목적, 좌표 없음)은 정해진 보존 기간 동안 남았다가 지워져요." (:59) |
| `backend/src/main/resources/application.yaml` | `ssabangpalbang.location-ledger.*` 블록(`residence-evidence` 옆), "미정(Q9) 잠정값" 주석 |

### backend test
| 경로 | 내용 |
|---|---|
| `locationledger/service/LocationUsageRecorderTest.java` (신규) | NONE/WITHDRAWN/AGREED 스냅샷, REQUIRES_NEW 전파, INSERT 실패·트랜잭션 시작 실패 → 전용 예외 |
| `locationledger/service/LocationConsentServiceTest.java` (신규) | 잠금 순서, 같은 버전 멱등, 철회 규칙, 회원 없음 404 |
| `locationledger/service/LocationLedgerPurgeSchedulerTest.java` (신규) | 설정값 전달, 한쪽 실패해도 다른 쪽 진행, `purge.enabled` false/미지정이면 빈 없음 |
| `locationledger/config/LocationLedgerPropertiesTest.java` (신규) | 기본값, 빈 지정 목록 = 전원 거부, 범위 밖 기동 실패 |
| `locationledger/controller/LocationLedgerMemberHttpTest.java` (신규) | 401, 본인 ID로만 조회·정렬, 응답에 latitude/longitude/distance/fingerprint 없음, page/size 400, 동의 3 API 코드, 버전 형식 400 |
| `locationledger/controller/AdminLocationUsageHttpTest.java` (신규) | 앱 JWT 401(원장 미노출), REVIEW 없음 403(감사 없음), 지정 밖 403+DENIED 감사, 지정 200+no-store+VIEWED 감사, 없는 회원 빈 목록+감사, 입력 400 |
| `locationledger/LocationUsageLedgerPostgresTest.java` (신규, `@Tag("postgres")`) | 좌표 컬럼 0개, UPDATE/DELETE/TRUNCATE 23514·행 불변, 동의 UPDATE 23514·DELETE 허용, 바깥 롤백 뒤 원장 잔존(회원 행 `FOR NO KEY UPDATE` 상태에서), 동의→동의→철회 스냅샷, 본인 열람 범위·순서, admin_audit_log CHECK, 181/179일 경계·batch-size, Q8 31/10일, 기본 컨텍스트에 스케줄러 빈 없음 |
| `locationledger/LocationLedgerTestSupport.java` (신규) | Postgres 테스트 정리용(SET LOCAL 후 원장·동의 삭제) |
| `fieldvisit/service/FieldVisitStartServiceTest.java` | recorder mock, WITHIN_RANGE(세션 생성 전, sessionId null)·OUT_OF_RANGE·ALREADY_STARTED(이력·기존 참여 둘 다), 기록 실패 503+세션/참여/이력/이벤트 없음, 비스터디원 403 0행, 멱등 충돌 0행 |
| `home/service/HomeServiceTest.java` | 기록 성공 검증, 실패 시 NEXT_VISIT/DEFAULT이고 CURRENT_LOCATION으로 날씨·특보 조회 안 함, 좌표 없음·형식 오류 0행 |
| `apartment/service/ApartmentSearchServiceTest.java` | NEARBY 기록, 실패 503+검색 안 함, 키워드 0행 |
| `chatbot/controller/ChatbotAskControllerTest.java`, `ChatbotMessageControllerTest.java` | recorder `@MockitoBean`, location 있으면 1행·실패해도 202, 없으면 0행 |
| `member/service/MemberWithdrawalPostgresTest.java` | setUp 원장 정리, 탈퇴 파기 후 원장 2행 유지·동의 0·시작 해시 0 |
| `fieldvisit/service/FieldVisitBe014PostgresE2ETest.java` | cleanup에 원장 정리, 최초 시작 WITHIN_RANGE/NONE/세션 null, 같은 clientRequestId → ALREADY_STARTED(세션 ID), 반경 밖 422+세션·이력 0+OUT_OF_RANGE, 비스터디원 403 0행 |
| `fieldvisit/service/FieldVisitCloseVotePostgresE2ETest.java` | cleanup에 원장 정리(원장 FK 때문에 회원 삭제가 실패하지 않게) |
| `quality/Be033ErdV7ConstraintPostgresTest.java` | V101 FK 2·CHECK 7·인덱스 3·admin_audit_log action 조각 추가 |

### infra
| 경로 | 내용 |
|---|---|
| `infra/cd/ops/retentioncheck.sh` | 2-2절: `LOCATION_LEDGER_PURGE_ENABLED`(true/false/ABSENT/OTHER), `LOCATION_LEDGER_RETENTION_DAYS`(앱 env 정수 1~3650만 사용, 없음·빈값 180, 그 밖은 값 미출력 + REQUIRED_FAIL), `LOCATION_LEDGER_ROWS`·`LOCATION_LEDGER_PAST_RETENTION`(table_count, V101 전 TABLE_ABSENT), `LOCATION_LEDGER_VIEW_DENIALS_LAST_31D`, `START_FINGERPRINTS_PAST_30D`. count만 출력 |
| `infra/cd/ops/tests/stub_test.sh` | pg 스텁에 새 테이블 패턴, 66·76번 기대값 추가, 88(값 있음)·89(잘못된 retention 값) 신규 |
| `infra/docker-compose.prod.yml` | `SSABANGPALBANG_LOCATION_LEDGER_RETENTION_DAYS:-180`, `…_PURGE_ENABLED:-false`, `…_VIEWER_ADMIN_IDS:-` |
| `infra/.env.prod.example` | 위 3키 설명 |

### docs
| 경로 | 내용 |
|---|---|
| `docs/API.md` | 머리 변경 요약, 활성 API 목록 5행, 신규 절 "위치정보 이용 기록·동의 (BE-032)"(5 엔드포인트), 임장 시작 처리 기준 2절·503 예시, 아파트 검색 처리 기준·503, 홈 한 줄, 회원 탈퇴 처리 기준(동의 삭제·원장 유지) |
| `docs/ERD.md` | V101 절(두 테이블·제약·인덱스·트리거·CD 게이트 수동 검토), `admin_audit_log` 설명·CHECK 행 |
| `docs/privacy/DATA_RETENTION_INVENTORY.md` | 2-1 행 2개 추가 + 챗봇 좌표·시작 해시·관리자 접근 기록 행 갱신, 2-3, 4-1, 5절(확인자료 행 채움·동의 이력 행·시작 해시 행), 5-2, 7절 Q4(시작 해시만 확정)·Q9(설정값 구현, 기간 미확정), 8절 색인, 변경 이력 |
| `docs/GPS_LOCATION_DECLARATION.md` | 1절 표 아래 "서버 기록"(1·3·4 원장, 2·5 미수신) + 홈 외부 전달 메모, 4-3절 보관·삭제 기준을 원장으로 연결 |
| `docs/requirements/BE-031.md` | "위치" 행에 동의 이력 삭제, "남김"에 원장(Q2=A) |

## 2. 스펙 Task 완료 여부

| Task | 상태 |
|---|---|
| [backend] V101 | 완료 |
| [backend] domain·repository·config | 완료 |
| [backend] LocationUsageRecorder | 완료 |
| [backend] FieldVisitStartService + ErrorCode | 완료 |
| [backend] HomeService | 완료 |
| [backend] ApartmentService | 완료 |
| [backend] ChatbotMessageController (Q3a=A) | 완료 |
| [backend] LocationConsentService·Controller (Q4=A) | 완료 |
| [backend] LocationUsageQueryService·Controller | 완료 |
| [backend] AdminLocationUsageController·AuditRecorder·AdminAuditAction (Q6=A) | 완료 |
| [backend] PurgeScheduler·PurgeRepository (+Q8=B) | 완료 |
| [backend] MemberDataPurgeRepository·AccountDeletionPageController (Q2=A, Q4=A) | 완료 |
| [backend] application.yaml | 완료 |
| [backend] 테스트 | 완료 |
| [frontend] settings.tsx | 담당 밖(frontend-dev) |
| [frontend] 이용 내역 화면 | Q7=B로 보류(125로 넘김) |
| [infra] retentioncheck.sh + stub_test.sh | 완료 |
| [infra] docker-compose.prod.yml + .env.prod.example | 완료 |
| [docs] API.md / ERD.md / DATA_RETENTION_INVENTORY.md / GPS_LOCATION_DECLARATION.md / BE-031.md | 완료 |

## 3. 실행한 검증과 결과

| 명령 | 결과 |
|---|---|
| `cd backend && ./gradlew test --tests "com.ssafy.ssabangpalbang.locationledger.*" --tests "*FieldVisitStartServiceTest" --tests "*HomeServiceTest" --tests "*ApartmentSearchServiceTest" --tests "*ChatbotMessageControllerTest" --tests "*ChatbotAskControllerTest"` | **통과 91/91** (11개 클래스, 실패 0) |
| `cd backend && ./gradlew postgresTest --tests "*LocationUsageLedgerPostgresTest" --tests "*MemberWithdrawalPostgresTest" --tests "*FieldVisitBe014PostgresE2ETest" --tests "*FieldVisitCloseVotePostgresE2ETest" --tests "*Be033ErdV7ConstraintPostgresTest"` (Docker 29.9.1) | 58개 중 57 통과, 1 실패. LocationUsageLedgerPostgresTest 10/10, MemberWithdrawalPostgresTest 16/16, FieldVisitBe014PostgresE2ETest 14/14, FieldVisitCloseVotePostgresE2ETest 13/13, Be033ErdV7ConstraintPostgresTest 4/5. **실패 1건은 기존 실패**: V101·테스트 수정 전(스키마는 develop 408fcb35와 동일) 같은 테스트로 돌린 baseline도 같은 테스트가 실패했고, 실패 메시지의 unexpected/missing 목록이 baseline과 동일함을 diff로 확인(BM·사진 초안 테이블, V101 항목 없음) |
| `cd backend && ./gradlew test` (전체, postgres 태그 제외) | **BUILD SUCCESSFUL, 514 클래스 3911 테스트, 실패 0·에러 0, skip 40** |
| `python -m unittest discover -s infra/scripts/tests -p "test_log_privacy_scan.py"` (Python312 직접 경로) | **OK 6 tests**, `LOG_PRIVACY_SCAN findings=14 failures=0`. `log_privacy_allowlist.txt` 변경 없음(git status 깨끗) |
| `PYTHON=/c/Users/SSAFY/AppData/Local/Programs/Python/Python312/python bash infra/cd/ops/tests/stub_test.sh` | **89 passed, 0 failed** (새 88·89번 포함, 66·76번에 새 키 기대값) |
| `grep -n -i -E "lat\|lng\|lon\|coord\|distance\|fingerprint" V101__*.sql` | **0건** |
| `git fetch` 후 develop·모든 원격 브랜치 migration 검색 | 최고 V100, V101 비어 있음 |
| `bash -n` retentioncheck.sh / stub_test.sh, `git diff --check` | 문법·공백 문제 없음 |
| `flyway_history_gate.classify(V101)` (로컬 파이썬 호출) | 예상대로 non-additive 6문장(함수 2·트리거 3·DROP CONSTRAINT 1) → 배포 시 수동 검토 |
| `npm run lint && npm run test:release-track` | **미실행**(frontend 담당 밖) |
| `infra/cd/test_flyway_history_gate.py` | **미실행**(이 PC에 pytest 없음, 스펙 검증 목록 밖) |

## 4. 스펙과 다르게 한 점·판단

1. **기록기 구현 방식**: `@Transactional(REQUIRES_NEW)` 대신 생성자에서 만든 `TransactionTemplate`(PROPAGATION_REQUIRES_NEW)를 쓴다. 전파 수준은 같고, 커넥션 획득·커밋 실패(프록시 바깥에서 나는 예외)까지 `LocationLedgerUnavailableException`으로 잡기 위해서다. 그래야 임장 시작·주변 검색의 fail-closed가 모든 실패 경로에서 503이 된다.
2. **실패 로그 위치**: warn 로그는 기록기에서 1줄만 남기고 호출 쪽(홈·챗봇)은 다시 로그하지 않는다. 스펙의 "warn 1줄"을 요청당 1줄로 지키려는 것이다.
3. **챗봇 기록 시점**: `askService.ask`가 성공한 뒤 기록한다. 질문이 다른 이유(404·409 등)로 거부되면 0행이다("좌표를 쓰기 전 다른 이유로 거부된 요청은 기록하지 않는다"와 맞춤). `location`을 읽지 못해 역직렬화가 null을 준 요청(필드 누락·형식 오류)도 0행이다(`request.location() != null` 기준, 스펙 그대로).
4. **홈 기록 시점**: `Coordinates.parse` 성공 뒤, `homeCoreService.load` 다음, 날씨 위치 선택 직전에 기록한다(코어 로드가 실패하면 좌표를 쓰지 않으므로 0행).
5. **Cache-Control: no-store**: 본인 열람·관리자 열람 응답에 붙였다(거주 증빙 열람과 같은 방식). 스펙에 명시는 없고 성공 응답 본문은 그대로다.
6. **파기 두 대상을 다른 트랜잭션으로**: 스펙은 "한 트랜잭션에서 SET LOCAL 후 DELETE … 같은 실행에서 field_visit_start_request 삭제"다. 원장 DELETE는 한 트랜잭션 안에서 SET LOCAL 후 실행하고, 시작 위치 해시 삭제는 같은 실행의 별도 트랜잭션이다. 한쪽 실패가 다른 쪽을 막지 않게 하려는 것이고 SET LOCAL 범위도 원장 DELETE로 좁아진다.
7. **동의 회원 잠금 쿼리 위치**: `MemberRepository`를 주입하지 않고 `LocationConsentEventRepository.lockMember` 네이티브 쿼리로 같은 SQL을 실행한다(다른 도메인 리포지토리 직접 주입 금지 규칙).
8. **retentioncheck 보존 기간 값**: 앱 컨테이너 env의 값이 정수 1~3650이 아니면 SQL에 넣지 않고 `LOCATION_LEDGER_RETENTION_DAYS=OTHER` + `REQUIRED_FAIL=LOCATION_LEDGER_RETENTION_DAYS_INVALID`, `LOCATION_LEDGER_PAST_RETENTION=NOT_CHECKED`로 둔다(값 노출·SQL 주입 방지). env가 없거나 비어 있으면 180.
9. **Be033 매니페스트 테스트 갱신**: 스펙 Code Map에 없지만, V101이 FK·CHECK·인덱스를 추가하므로 `quality/Be033ErdV7ConstraintPostgresTest`의 기대 목록에 V101 항목을 넣었다(넣지 않으면 V101 때문에 실패 항목이 늘어난다).

## 5. 다른 레이어·운영 요청

- **frontend-dev**: 계약 변경 없음. 임장 시작 `503 LOCATION_LEDGER_UNAVAILABLE`은 서버 `message`("위치 이용 기록을 남기지 못해 지금은 임장을 시작할 수 없어요. 잠시 후 다시 시도해 주세요.")를 기존 `FieldVisitStartApiError` 분기로 보여 주면 된다. 탈퇴 안내 웹 문구는 "위치정보 이용 기록(시각·목적, 좌표 없음)은 정해진 보존 기간 동안 남았다가 지워져요."로 넣었다(gps 트랙 settings.tsx 문구와 뜻을 맞춰 주세요).
- **125(박효정)**: 동의 화면은 `GET/PUT/DELETE /api/v1/members/me/location-consent`(API.md 신규 절)를 그대로 쓴다. `noticeVersion`은 `^[A-Za-z0-9._-]+$` 1~40자. 이용 내역 화면(Q7=B)은 `GET /api/v1/members/me/location-usage`.
- **운영(PR에 적을 것)**: CD는 compose를 갱신하지 않으므로 새 env 3개의 운영 반영은 수동이다. 기본값(180/false/빈 목록)이면 env가 없어도 동작은 같다. V101은 `flyway_history_gate.py`가 수동 검토로 분류한다(로컬 `classify` 결과: `$BODY$` 함수 2, 트리거 3, `DROP CONSTRAINT` 1). 운영 적용 전 백업(INF-007).
- **관리자 웹**: 원장 조회 화면 없음(Deferred). API만.

## 6. 남은 이슈·리스크

- **커넥션 풀**: 기록은 바깥 트랜잭션이 커넥션을 쥔 채 두 번째 커넥션을 얻는다(REQUIRES_NEW). 임장 시작(`@Transactional`)과 주변 검색(`@Transactional(readOnly)`)에서 동시 요청이 풀 크기(운영 Hikari 10)에 가까우면 커넥션 대기 → 타임아웃 → 503이 될 수 있다(교착은 아니고 connection-timeout 뒤 풀림). 주변 검색은 현재 앱이 호출하지 않고 임장 시작은 스터디 단위 잠금으로 직렬화돼 실제 위험은 낮다. 홈·챗봇은 바깥 트랜잭션이 없다.
- **잠금 호환**: 원장 INSERT의 FK 검사(KEY SHARE)는 임장 시작이 거는 회원 행 `FOR NO KEY UPDATE`와 충돌하지 않음을 Postgres 테스트로 확인했다. 다른 코드가 회원 행에 `FOR UPDATE`를 잡고 임장 시작의 잠금을 기다리는 경로가 생기면 교착 가능성이 있으니 리뷰 때 확인 바람.
- **Be033ErdV7ConstraintPostgresTest**: develop 기준으로 이미 1건 실패(BM·사진 초안 테이블 FK·UNIQUE·CHECK가 매니페스트에 없음). 이번 변경 후 실패 내용은 baseline과 동일함을 diff로 확인(V101 항목은 모두 매니페스트에 반영). 나머지 4개 테스트는 통과.
- `infra/cd/test_flyway_history_gate.py`는 이 PC에 pytest가 없어 실행하지 못했다(스펙 검증 목록 밖).
- 프론트 `npm run lint && npm run test:release-track`은 frontend-dev 범위라 실행하지 않았다.
- 원장 열람 기록·`admin_audit_log` 1년 정리 작업은 없음(스펙 Deferred).
