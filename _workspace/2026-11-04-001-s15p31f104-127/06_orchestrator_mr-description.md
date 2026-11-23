## 📌 관련 작업

- Jira: S15P31F104-127 [BE-032] GPS 실제 이용·제공 확인자료 기록·보존·파기
- 관련 이슈: S15P31F104-125(FE-015 동의 화면), S15P31F104-144(PM-016 국내 위치 적용성), S15P31F104-55(BE-016), S15P31F104-123/230(BE-031)

## 📝 작업 요약

서버가 사용자 실제 좌표를 받아 처리하는 4곳(임장 시작 반경 확인, 홈 날씨, 아파트 주변 검색, 챗봇 위치)마다 **좌표 없이** "언제·무슨 목적·어떤 결과"를 남기는 append-only 원장을 추가했습니다. 위치 동의·철회 이력 API, 본인/지정 관리자 열람(감사 기록), 설정값 기반 보존·파기(기본 꺼짐)도 함께 넣었습니다. 법정 보존 기간은 144 결과 전이라 확정하지 않고 설정값(잠정 180일)으로 두었습니다.

## 🔧 주요 변경 사항

- `V103__create_location_usage_ledger.sql`: `location_usage_ledger`(좌표·해시·거리·주소 컬럼 없음), `location_consent_event`, append-only 행 트리거(UPDATE 항상 차단, DELETE는 `SET LOCAL ssabangpalbang.location_ledger_purge='on'` 트랜잭션에서만), 관리자 열람 감사 전용 `location_ledger_view_audit`(V88 거주 증빙 열람 기록과 같은 방식). `admin_audit_log`는 변경 없음
- `locationledger` 패키지: `LocationUsageRecorder`(REQUIRES_NEW, 바깥 요청이 롤백돼도 기록 유지), 동의 API `GET/PUT/DELETE /api/v1/members/me/location-consent`, 본인 열람 `GET /api/v1/members/me/location-usage`, 관리자 열람 `GET /api/v1/admin/review/location-usage`(REVIEW 권한 + `SSABANGPALBANG_LOCATION_LEDGER_VIEWER_ADMIN_IDS`, 빈 목록이면 전원 거부, 허용·거부 모두 `location_ledger_view_audit`에 기록), 파기 스케줄러(기본 꺼짐)
- 기록 지점: `FieldVisitStartService`(반경 판정 직전, 거부돼도 OUT_OF_RANGE 기록), `HomeService`, `ApartmentService`(NEARBY), `ChatbotMessageController`(RECEIVED_UNUSED)
- 기록 실패 시: 임장 시작·주변 검색은 `503 LOCATION_LEDGER_UNAVAILABLE`, 홈은 좌표를 버리고 기본 위치로 응답, 챗봇은 무시
- 파기: 보존 기간 경과 원장 삭제, 세션 종료 30일 지난 임장 시작 좌표 해시(`field_visit_start_request`) 삭제. 탈퇴 파기는 동의 이력만 지우고 원장은 보존 기간까지 유지
- 탈퇴 안내 한 줄 추가: 웹 탈퇴 페이지, 앱 설정(gps 트랙만)
- infra: `retentioncheck.sh`에 원장 count 키(값 노출 없음), `docker-compose.prod.yml`·`.env.prod.example`에 env 3개
- 문서: API.md, ERD.md, DATA_RETENTION_INVENTORY.md, GPS_LOCATION_DECLARATION.md, BE-031.md, 스펙 `docs/review/spec-s15p31f104-127.md`, deferred-work.md

## 🧩 변경 범위

- [x] Frontend
- [x] Backend
- [ ] AI
- [x] Database
- [x] Infra / CI/CD
- [x] 문서
- [ ] 기타

## ✅ 테스트 결과

### 테스트 수행 여부

- [x] 변경 범위에 맞는 테스트를 완료했습니다.
- [ ] 테스트를 수행하지 못했습니다.

### 수행한 테스트

- 테스트 방법:
  - `./gradlew test` — 3911 tests, 실패 0, 오류 0, skipped 40
  - `./gradlew postgresTest` (B1 수정 후 재실행) — LocationUsageLedgerPostgresTest 12/12, DemoSeedResetPostgresTest 2/2, MemberWithdrawalPostgresTest 16/16, FieldVisitBe014PostgresE2ETest 14/14, FieldVisitCloseVotePostgresE2ETest 13/13
  - `python -m unittest infra/scripts/tests/test_log_privacy_scan.py` — 6 OK, allowlist 변경 없음
  - `bash infra/cd/ops/tests/stub_test.sh` — 89 passed, 0 failed
  - frontend `npm run typecheck` 통과, `npm run lint` 오류 0(기존 경고 2, 변경 파일 아님), `npm run test` 412/412
  - V103에 좌표류 컬럼명(lat/lng/lon/coord/distance/fingerprint) grep 0건
  - flyway-guard 대응 수정(a563e9fe) 후: `./gradlew test` 3911/실패 0, Postgres 6클래스 62/63(Be033 1건은 develop 기존 실패와 동일 집합), stub 89/89, 로그 점검 OK
  - 최신 develop(dde9ecfd, 마이그레이션 추가 없음) 병합 후 충돌 없음, 관련 단위 테스트 81/81 재통과
- 테스트 환경: 로컬 Windows 11, Docker Desktop + Testcontainers PostgreSQL
- 테스트 결과: 아래 1건 외 전부 통과

### 테스트하지 못한 항목

- 미수행 항목:
  - `Be033ErdV7ConstraintPostgresTest` 1건 실패 — **develop(408fcb35)에서도 동일 실패**(BM 과금·문의·사진 초안 테이블이 제약 매니페스트에 없음). 별도 worktree로 비교해 불일치 212개 요소가 완전히 같음을 확인. V103 항목은 매니페스트에 추가함
  - 수동 확인: 로컬 compose gps 앱 시나리오, 관리자 웹 조회 후 `admin_audit_log` 2행, `flyway_history_gate.py`의 V103 보고
  - 앱 화면 렌더링(탈퇴 안내 한 줄의 core/gps 분기는 코드로만 확인)
- 사유: 수동 절차·실기기 필요, Be033은 이번 범위 밖(BE-033 매니페스트 정비)
- 추후 확인 계획: gps 내부 APK QA(11/17) 때 수동 시나리오 확인

## 📸 실행 결과 또는 화면

해당 없음

## 🗄️ DB 및 API 변경

- [x] DB 스키마 변경
- [x] Flyway 마이그레이션 추가
- [x] API 요청 또는 응답 변경
- [ ] Swagger 또는 API 명세 수정
- [ ] 해당 없음

변경 내용: V103 신규 테이블 3개·트리거 2개(BEFORE UPDATE/DELETE)·트리거 함수 2개. 기존 테이블 변경 없음. 신규 엔드포인트 5개, 임장 시작·아파트 검색에 503 `LOCATION_LEDGER_UNAVAILABLE` 추가(기존 성공 응답 불변). API.md는 갱신, Swagger `@ApiResponses`의 503은 미반영(deferred).

## ⚠️ 리뷰 시 확인할 부분

- **운영 배포 전 필수**
  - **flyway-guard `REVIEW_REQUIRED`**: V103에 트리거 함수가 있어 운영 담당자의 검토 해시 등록이 필요합니다. 파일 `V103__create_location_usage_ledger.sql`, SHA-256 `eae09fb68adb7b782806c03fa7a24a04de9bcb4cd2f40367fd5fc3c79178354f`. 280 가드 정책으로 로컬 확인: 검토 전 `REVIEW_REQUIRED`, 검토 후 PASS(`UNSUPPORTED_SQL` 없음). 처음 버전의 `BEFORE TRUNCATE` 트리거와 `admin_audit_log` CHECK 교체는 CD 허용 범위 밖이라 제거함
  - **마이그레이션 번호 V101 → V103**: 215(!235)가 V102를 먼저 병합해 파일 이름만 바꿈(SQL·SHA-256 동일, 검토 등록 유효). V103 트리거의 `current_setting` 호출은 새 flyway-guard(e49cf0f5) 자동 문법 밖이라, **V103이 운영에 적용되기 전에 가드·CD를 업그레이드하지 않도록** 재명과 순서 조율
  - 운영 적용 시 기존 CD의 백업·격리 리허설(INF-007/98 절차) 그대로
  - CD가 compose를 갱신하지 않으므로 env 3개(`SSABANGPALBANG_LOCATION_LEDGER_RETENTION_DAYS`, `…_PURGE_ENABLED`, `…_VIEWER_ADMIN_IDS`)는 운영에 수동 반영. 없으면 기본값(180일·파기 꺼짐·열람 관리자 없음)으로 동작
- 보존 기간 180일은 144(위치정보법 적용성) 결과 전 잠정값이며 파기 스케줄러는 꺼진 상태로 배포
- 원장 기록이 REQUIRES_NEW라 요청당 커넥션 2개를 씁니다(운영 풀 10). 동시 임장 시작이 몰리면 30초 대기 후 503 가능. 현재 앱은 주변 검색을 호출하지 않음
- 125(FE-015) 담당: 동의 화면은 `GET/PUT/DELETE /api/v1/members/me/location-consent`(API.md 신규 절)를 사용. 서버는 지금 동의 없이도 거부하지 않고 기록만 함(강제는 125 배포 시 결정)
- 원장 TRUNCATE는 트리거로 막지 않습니다(CD 허용 범위). 앱 코드에 TRUNCATE 경로는 없고 데모 리셋(demoseed 전용)만 비웁니다

## ☑️ 최종 체크리스트

- [x] 최신 develop 내용을 현재 브랜치에 반영했습니다.
- [x] 로컬 빌드 또는 실행에 성공했습니다.
- [x] 변경 범위에 맞는 테스트를 수행했습니다.
- [x] 불필요한 디버깅 코드와 주석을 제거했습니다.
- [x] 비밀번호, 토큰, 인증서 등 비밀정보를 포함하지 않았습니다.
- [x] 필요한 문서와 API 명세를 함께 수정했습니다.
- [ ] MR 제목과 커밋 메시지가 팀 컨벤션에 맞습니다.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
