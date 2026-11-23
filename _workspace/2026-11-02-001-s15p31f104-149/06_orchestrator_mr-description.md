## 📌 관련 작업

- Jira: S15P31F104-149 [BE-036] 익명 멤버 평가·리뷰 신고와 비식별 보호 연계
- 관련 이슈: 110(BE-025 7일 제한), 105/113(BE-022·027 판정·숨김·복구), 101(FE-009 신고 진입점), 147(BE-034 쪽지 신고, 같은 패턴)

## 📝 작업 요약

스터디원 익명 평가에 공개 상태(`PUBLISHED`·`HIDDEN`)를 추가했습니다. 숨긴 평가는 목록·요약·프로필 요약·새 신고 대상에서 빠집니다. 신고 대상 확인은 목록에 보이는 범위에 맞췄고, 신고 스냅샷에는 태그·좋아요를 함께 남깁니다. 신고자·피평가자·제3자가 부르는 모든 응답에 작성자가 드러나지 않는다는 점은 회귀 테스트로 고정했습니다. 7일 제재(110)와 숨김·복구 실행 API(105/113)는 만들지 않고 연결 위치만 남겼습니다.

## 🔧 주요 변경 사항

- `V98__add_member_review_status.sql`: `member_review.status VARCHAR(20) NOT NULL DEFAULT 'PUBLISHED'`, CHECK `ck_member_review_status`(`PUBLISHED`·`HIDDEN`)를 추가했습니다. 기존 행은 기본값으로 `PUBLISHED`가 되며 데이터 변경 SQL은 없습니다.
- 목록·요약(`reviewCount`·`likeReceivedCount`·`topTags`)과 `GET /members/me`·`/members/{id}`의 `reviewSummary`는 `PUBLISHED`만 셉니다. 요약은 조회 시점에 집계하므로 숨기거나 복구하면 바로 반영됩니다.
- 중복 작성 검사, `reviewedByMe`, `pendingReviewCount`는 숨긴 평가도 셉니다. 숨긴 뒤 같은 대상에게 다시 쓸 수 없습니다.
- 신고 대상 `MEMBER_REVIEW`: 공개 상태이고 피평가자가 활성일 때만 받습니다. 그 밖에는 `404 CONTENT_REPORT_TARGET_NOT_FOUND`로, 숨김 여부를 구별할 수 없습니다. 스냅샷 형식은 `태그: …` / `좋아요: 예|아니오` / 본문이고, 태그는 저장한 순서대로 씁니다.
- 관리자 신고 상세: 숨긴 평가는 `content.state=HIDDEN`으로 보입니다. 작성자 표시와 감사 기록은 기존 그대로입니다.
- `MemberReviewService`: 제재 검사가 들어갈 자리에 `// BE-025(110)` 주석을 넣었습니다(중복 검사 뒤, UGC 동의 앞). 로직은 바꾸지 않았습니다.
- 프론트: `ContentReportTargetType`에 `'MEMBER_REVIEW'`만 추가했습니다. 화면 진입점은 101에서 만듭니다.
- 문서: API.md(등록·목록·프로필·신고·관리자 유형표·차단 절의 익명 평가 예외), ERD.md(V98), DATA_RETENTION_INVENTORY.md, 스펙 `docs/review/spec-s15p31f104-149.md`, deferred-work.md.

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

- 테스트 방법:
  - backend 대상 테스트 `./gradlew test --tests "*MemberReview*" --tests "*ContentReport*" --tests "*AdminModeration*" --tests "*MemberServiceTest" --tests "*StudyMember*"`
  - postgresTest 대상: MemberReview*·ContentReport*·AdminModeration·MemberBlock·Be033·Billing
  - 전체 `./gradlew test`
  - frontend `npm run test:content-report`·`typecheck`·`lint`·prettier
  - CD 게이트 `infra/cd/flyway_history_gate.py`
- 테스트 환경: 로컬 Windows, Docker Testcontainers(PostgreSQL)
- 테스트 결과:
  - 대상 단위 테스트 163/163 통과
  - postgresTest 82건 중 81건 통과. 새 `MemberReviewAnonymityPostgresTest`와 Billing 31건 포함이고, 실패 1건은 아래에 적었습니다
  - 전체 `./gradlew test` 3,832건 통과(skip 37). V98 변경 전에 실행했습니다
  - 프론트 신고 테스트 13/13, typecheck 통과
  - CD 게이트 `PENDING_MIGRATION=98:…:ADDITIVE`, `FLYWAY_GATE=PASS`, 비가산 0건

### 테스트하지 못한 항목

- 미수행 항목: `Be033ErdV7ConstraintPostgresTest` 매니페스트 일치 테스트 통과, `npm run lint` 통과, 운영 DB 이력 기준 CD 게이트
- 사유:
  - Be033: 503b19b 기준선에서도 같은 제약 67개(V89·V93~V97 테이블)가 매니페스트에 없어 실패합니다. 149의 `ck_member_review_status`는 매니페스트와 일치합니다.
  - lint: 이번에 건드리지 않은 `SponsoredCard.tsx`의 기존 오류 2건입니다. 변경한 두 파일만 돌리면 0건입니다.
  - CD 게이트: 운영 이력 TSV가 없어 저장소 V1~V97로 만든 이력을 썼습니다.
- 추후 확인 계획: Be033 매니페스트 정리는 deferred-work.md에 별도 항목으로 남겼습니다. 머지 직전에 origin/develop에 V98이 비어 있는지 다시 확인합니다.

## 📸 실행 결과 또는 화면

해당 없음(화면 변경 없음)

## 🗄️ DB 및 API 변경

- [x] DB 스키마 변경
- [x] Flyway 마이그레이션 추가
- [x] API 요청 또는 응답 변경
- [x] Swagger 또는 API 명세 수정
- [ ] 해당 없음

변경 내용:
- V98에서 `member_review.status`와 CHECK를 추가했습니다(가산 DDL).
- 응답 필드는 그대로이고, 숨긴 평가가 목록·요약·신고 대상에서 빠지는 의미만 바뀝니다.
- docs/API.md에 반영했습니다.

## ⚠️ 리뷰 시 확인할 부분

- 익명성: 일반 응답·오류 `data`·로그에 `reviewer_id`, 작성자 닉네임, 평가 `studyId`가 새로 노출되지 않는지 봐 주세요. 차단은 익명 평가 목록·요약·작성에 반영하지 않았습니다. 반영하면 차단 전후 목록을 비교해 작성자를 알아낼 수 있고, 작성을 거절하면 차단 사실이 드러나기 때문입니다.
- 숨김·복구를 실행하는 API는 없습니다. 테스트는 SQL로 상태를 바꿔 검증했습니다. 105/113이 `UPDATE member_review SET status`로 붙이면 됩니다.
- 공개 상태에서 신고한 회원이 숨김 뒤 다시 신고하면 200 duplicate가 아니라 404를 받습니다. 아파트 리뷰의 기존 동작과 같습니다.

## ☑️ 최종 체크리스트

- [x] 최신 develop 내용을 현재 브랜치에 반영했습니다.
- [x] 로컬 빌드 또는 실행에 성공했습니다.
- [x] 변경 범위에 맞는 테스트를 수행했습니다.
- [x] 불필요한 디버깅 코드와 주석을 제거했습니다.
- [x] 비밀번호, 토큰, 인증서 등 비밀정보를 포함하지 않았습니다.
- [x] 필요한 문서와 API 명세를 함께 수정했습니다.
- [x] MR 제목과 커밋 메시지가 팀 컨벤션에 맞습니다.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
