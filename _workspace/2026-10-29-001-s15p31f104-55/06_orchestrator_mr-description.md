## 📌 관련 작업

- Jira: S15P31F104-55 [BE-016] core·GPS/후속 데이터 보존·삭제·로그 정책
- 관련 이슈: S15P31F104-230(BE-031, develop 선반영 — 백업 30일·파기 플래그), 124(PM-011 개인정보처리방침), 172(BE-040 문의), 221(INF-007 관리자 웹), 127(BE-032 GPS 기록)

## 📝 작업 요약

실제 저장 자료별 보존 기간·파기 시점·처리 주체를 `docs/privacy/DATA_RETENTION_INVENTORY.md` 한 문서에 정리해 124·127·172·221이 참조할 기준을 만들었습니다. 탈퇴 파기에서 빠져 있던 자료(신청 소개글, 게시글 제목·본문 등)를 메우고, 서버·AI 로그에 개인정보·서명 URL이 남는 지점을 제거했습니다. 백업 보존은 develop에 먼저 들어온 S15P31F104-230의 30일 기준에 맞췄습니다.

## 🔧 주요 변경 사항

- 탈퇴 파기 확장(`MemberDataPurgeRepository`)
  - 항상: 탈퇴자가 actor인 팔로우·스터디 신청 알림 삭제(230과 합침), `study_application.intro` NULL
  - `deleteContents=true`: 보낸 쪽지 삭제(230과 합침), 게시글 제목 `삭제된 글`·본문 고정 문구로 덮어쓰기(DB 제약상 빈 값 불가), 댓글 본문 `''`, 아파트 리뷰 본문 NULL — 이미 소프트 삭제된 행 포함
- `V87__add_member_purge_actor_index.sql`: `notification(actor_id)` 부분 인덱스(데이터 변경 없음, CD 게이트 ADDITIVE)
- `SttAudioExpiryScheduler`: 업로드 24시간이 지난 STT 실패·미요청 음성을 10분 주기로 정리(대기·처리 중 작업 음성 제외)
- 로그: 전역·채팅 예외 처리기와 파기 스케줄러의 DB 예외는 클래스·SQLState만(`DatabaseFailureLogging`), 탈퇴 접수 시 `memberId·withdrawalId·channel` 1줄(커밋 후), AI는 httpx·httpcore WARNING 고정(서명 URL·Kakao 쿼리 제거)·챗봇 검색어는 길이만
- 고지: API.md·웹 계정 삭제 안내·Swagger를 실제 동작으로 정정(게시글·댓글·리뷰는 "탈퇴한 회원", 채팅·쪽지는 파기 뒤 `탈퇴회원#…`, 스터디장 본문은 공동 기록으로 남음, 백업 최대 30일)
- 운영 도구·문서: 읽기 전용 점검 `infra/cd/ops/retentioncheck.sh`(파기 대상 건수·덤프 30일·로그 설정 등 건수만 출력), 인벤토리, ERD V87 절, INF-007 백업·복원 후 재파기, F104 8-1-1 원장 없는 탈퇴 회원 backfill 절차, `docs/review/BE-016_VERIFICATION.md`, BE-031 문서 정합

## 🧩 변경 범위

- [ ] Frontend
- [x] Backend
- [x] AI
- [x] Database
- [x] Infra / CI/CD
- [x] 문서
- [ ] 기타

## ✅ 테스트 결과

### 테스트 수행 여부

- [x] 변경 범위에 맞는 테스트를 완료했습니다.
- [ ] 테스트를 수행하지 못했습니다.

### 수행한 테스트

- 테스트 방법: `./gradlew test`, `./gradlew postgresTest`, ai `pytest`, `PYTHON=python bash infra/cd/ops/tests/stub_test.sh`, `python -m unittest test_backup_restore_guards`, `flyway_history_gate.classify(V87)`
- 테스트 환경: Windows 로컬, Docker(Testcontainers), Python venv
- 테스트 결과(최신 develop 머지 후):
  - backend `./gradlew test`: 3677개, 실패 0
  - backend `postgresTest` 변경 관련(`MemberWithdrawalPostgresTest`, `MemberPurgeActorIndexMigrationPostgresTest`, `ApartmentReviewPostgresTest`): 28개, 실패 0 / V87 번호 변경 후 탈퇴·마이그레이션 16개 재확인, 실패 0
  - backend `postgresTest` 전체: 머지 전 789개 중 8개 실패(전부 위 기존 결함). 최종 머지 후 전체 실행은 시간 관계로 중단
  - ai `pytest`: 관련 19개 통과, 전체 1030 통과·2 실패(`test_report_evidence.py`, 체크아웃 경로의 "P3" 문자열 때문, 변경 전에도 실패)
  - infra `stub_test.sh` 75개 통과, `test_backup_restore_guards` 통과, V87 게이트 분류 문제 0건

### 테스트하지 못한 항목

- 미수행 항목: 운영 `retentioncheck` 실행, ai 컨테이너에서 STT 1건 후 `X-Amz-Signature` 0건 확인, 로컬 탈퇴→파기 E2E
- 사유: 운영 접근·컨테이너 재빌드가 필요해 이번 작업에서 실행하지 않음
- 추후 확인 계획: 배포 후 `docs/review/BE-016_VERIFICATION.md`의 NOT_VERIFIED 칸 채우기

## 📸 실행 결과 또는 화면

해당 없음

## 🗄️ DB 및 API 변경

- [ ] DB 스키마 변경
- [x] Flyway 마이그레이션 추가
- [ ] API 요청 또는 응답 변경
- [x] Swagger 또는 API 명세 수정
- [ ] 해당 없음

변경 내용: V87 인덱스 1개 추가(develop V86 다음 번호). REST 요청·응답 필드 변경 없음(`MemberWithdrawalRequest`는 `@Schema` 설명만), API.md 회원 탈퇴 처리 기준 서술 갱신.

## ⚠️ 리뷰 시 확인할 부분

- `MemberDataPurgeRepository.softDeleteContents`: 게시글 제목·본문 고정 문구 덮어쓰기와 이미 삭제된 행 재처리 조건
- 230과 겹친 actor 알림·쪽지 삭제를 한 번만 실행하도록 합친 부분
- 운영 파기 플래그는 BE-031 기록상 2026-10-28부터 켜져 있음. 원장 없는 탈퇴 회원 3명 backfill SQL(F104 8-1-1)은 사람이 승인 후 1회 실행해야 하며 이 MR은 운영 데이터를 바꾸지 않음
- 기존 결함(이번 변경 무관): `Comment{Create,Delete,Update}PostgresIntegrationTest` 8건이 `CommunityTextModerationService` 빈 누락으로 base에서도 실패
- 범위 밖: 앱 `settings.tsx` 탈퇴 안내의 쪽지 발신자·제목 표현, Mapbox 텔레메트리, 신고·관리자 접근 기록 1년 정리 작업

## ☑️ 최종 체크리스트

- [x] 최신 develop 내용을 현재 브랜치에 반영했습니다.
- [x] 로컬 빌드 또는 실행에 성공했습니다.
- [x] 변경 범위에 맞는 테스트를 수행했습니다.
- [x] 불필요한 디버깅 코드와 주석을 제거했습니다.
- [x] 비밀번호, 토큰, 인증서 등 비밀정보를 포함하지 않았습니다.
- [x] 필요한 문서와 API 명세를 함께 수정했습니다.
- [x] MR 제목과 커밋 메시지가 팀 컨벤션에 맞습니다.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
