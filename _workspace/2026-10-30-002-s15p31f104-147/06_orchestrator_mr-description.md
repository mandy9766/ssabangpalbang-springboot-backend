## 📌 관련 작업

- Jira: S15P31F104-147 [BE-034] 알림함에 저장되는 1:1 쪽지의 신고·차단·7일 제재 연계
- 관련 이슈: 107(BE-024 차단 공통, 완료), 110(BE-025 7일 제한 — 검사 위치만 표시), 101(FE-009 신고 진입점 — 알림함 쪽지 신고 버튼 이관), 236(Be033 매니페스트 V83 항목)

## 📝 작업 요약

쪽지 차단 검사가 저장 트랜잭션 밖에 있어 차단과 경합하면 쪽지가 저장되고 푸시까지 나가던 틈을 막았습니다. 내가 차단한 회원이 보낸 쪽지·팔로우 알림을 알림함과 모든 안 읽은 수에서 조회 시점에 빼고, 쪽지를 신고할 수 있게 했습니다. 7일 제재는 110(BE-025) 몫이라 이번에는 검사 위치만 표시했습니다.

## 🔧 주요 변경 사항

- 쪽지 전송
  - 저장 트랜잭션 안에서 팔로우 행을 `FOR SHARE`로 다시 읽고 양방향 차단을 재확인(팔로우 없음 403 `MEMBER_MESSAGE_FOLLOW_REQUIRED`, 차단 403 `MEMBER_BLOCKED_RELATION`, 저장 0건)
  - 같은 `clientMessageId`를 다른 수신자에게 재사용하면 400 `COMMON_INVALID_REQUEST`(`data.field=clientMessageId`), 동시 재시도 경로 포함
  - 차단 뒤 같은 요청 재전송은 기존 결과만 반환(새 저장·푸시 없음)
- 푸시: 쪽지·팔로우 리스너가 토큰 조회 전에 양방향 차단이면 FCM 생략
- 알림 숨김: `NotificationVisibility` — 내가 차단한 발신자의 `MESSAGE`·`MEMBER_FOLLOWED`를 목록, 단건 읽음·전체 읽음 응답의 `unreadCount`, 홈 `unreadNotificationCount`에서 제외(데이터 변경 없음, 해제 시 다시 보임). 요청당 차단 목록 1회 조회
- 프로필 팔로잉 목록: 나를 차단한 회원은 `canFollow`·`canSendMessage` false
- 쪽지 신고: 신고 대상 `MESSAGE`(V92 CHECK 교체, 기존 값 유지), 받은 사람만 신고, 스냅샷은 본문, 관리자 COMMUNITY 범위, 수신자 비노출
- 앱: 차단·해제 뒤 알림·홈 요약 새로고침, 쪽지 화면 403·400 문구 처리(`memberMessageErrors.ts`), 신고 타입 `'MESSAGE'` 추가(신고 버튼은 101)
- `Be033ErdV7ConstraintPostgresTest` 매니페스트에 221(V88 residence_evidence)과 147(`'message'`) 항목 추가
- 문서: API.md(쪽지·팔로우·알림·홈·신고·팔로잉), ERD V92, 보존 인벤토리

## 🧩 변경 범위

- [x] Frontend
- [x] Backend
- [ ] AI
- [x] Database
- [ ] Infra / CI/CD
- [x] 문서
- [ ] 기타

## ✅ 테스트 결과

### 테스트 수행 여부

- [x] 변경 범위에 맞는 테스트를 완료했습니다.
- [ ] 테스트를 수행하지 못했습니다.

### 수행한 테스트

- 테스트 방법: `./gradlew test`, `./gradlew postgresTest`(관련 클래스), `npm run typecheck`, `npm run test:member-block`, `npm run test:content-report`
- 테스트 환경: Windows 로컬, Docker(Testcontainers)
- 테스트 결과:
  - backend 전체 `test`: 3758개, 실패 0 (구현 직후)
  - 최신 develop(V88~V91, 119 포함) 머지 후: 관련 단위 175개, Postgres 27개(V91 DB에 V92 적용, 4인자 `read()` 경로 포함) 실패 0
  - frontend typecheck 오류 0, member-block 9개·content-report 11개 통과
  - 계약 검토: BLOCKER 0, MAJOR 0, MINOR 3(모두 수정)

### 테스트하지 못한 항목

- 미수행 항목: 실기기 화면 확인, Jira "제재 전송" 인수 조건
- 사유: 에뮬레이터 미기동. 7일 제재 기능 자체가 110(BE-025)에서 아직 구현 전
- 추후 확인 계획: 110 머지 후 `MemberMessageService`의 표시된 위치에 제재 검사 연결·테스트

## 📸 실행 결과 또는 화면

해당 없음

## 🗄️ DB 및 API 변경

- [ ] DB 스키마 변경
- [x] Flyway 마이그레이션 추가
- [x] API 요청 또는 응답 변경
- [x] Swagger 또는 API 명세 수정
- [ ] 해당 없음

변경 내용: V92 `content_report` 대상 CHECK에 `MESSAGE` 추가(DROP/ADD, 기존 값 유지, 데이터 변경 없음 — CD 게이트 REVIEW_REQUIRED). 쪽지 전송에 403 `MEMBER_BLOCKED_RELATION`·400 `clientMessageId` 응답 추가, 신고 `targetType=MESSAGE`. 알림·홈 응답 필드는 그대로이고 값 계산만 바뀜.

## ⚠️ 리뷰 시 확인할 부분

- `MemberMessageWriter`의 `FOR SHARE` 재확인 순서와 멱등 경로
- `NotificationVisibility` JPQL(`actorId IS NULL` 우선, 빈 차단 목록 `[0]`)
- V92은 CHECK 교체라 CD 게이트에서 REVIEW_REQUIRED(V78·V82와 같은 방식)
- develop에 119의 V91(`add_report_generation_trace`)이 먼저 들어와 147은 V92로 재번호, ERD `content_report` 설명은 양쪽(쪽지 본문·FE-013 문구) 병합
- `Be033ErdV7ConstraintPostgresTest` 1건 실패는 V83 `field_photo_draft*` 항목 누락(236, 이번 변경 이전부터)
- 남은 것: 팔로우·차단 동시 요청 경합 시 `/members/me/followings` 표시(Deferred), 알림함 쪽지 신고 버튼(101)

## ☑️ 최종 체크리스트

- [x] 최신 develop 내용을 현재 브랜치에 반영했습니다.
- [x] 로컬 빌드 또는 실행에 성공했습니다.
- [x] 변경 범위에 맞는 테스트를 수행했습니다.
- [x] 불필요한 디버깅 코드와 주석을 제거했습니다.
- [x] 비밀번호, 토큰, 인증서 등 비밀정보를 포함하지 않았습니다.
- [x] 필요한 문서와 API 명세를 함께 수정했습니다.
- [x] MR 제목과 커밋 메시지가 팀 컨벤션에 맞습니다.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
