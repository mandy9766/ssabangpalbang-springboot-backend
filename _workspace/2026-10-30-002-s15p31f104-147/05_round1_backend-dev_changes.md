# 05 round1 backend-dev changes — S15P31F104-147 수정 라운드1 (백엔드)

지적 항목만 고쳤다. 커밋 안 함.

## 1. 번호 V90 → V91

- `backend/src/main/resources/db/migration/V90__add_content_report_message_target.sql` → `V91__add_content_report_message_target.sql`. 파일이 아직 추적 전이라 `git mv`는 쓸 수 없었다("not under version control"). 일반 `mv`로 옮겼다. SQL 본문은 그대로다(주석에 번호 없음).
- 147을 가리키는 V90 표기를 V91로 바꿨다.
  - `docs/ERD.md`: 절 제목, 파일명, 번호 사유(V89=236, V90=120 챗봇 추적, !163), 롤백 문구, `ck_content_report_target_type` 행
  - `docs/privacy/DATA_RETENTION_INVENTORY.md`: 신고 행 2곳, 마이그레이션 목록, 변경 이력
  - `Be033ErdV7ConstraintPostgresTest.java`: `'message'` 조각 옆에 `// 'message'는 V91(147)` 주석
  - `docs/API.md`에는 마이그레이션 번호 표기가 없었다.
- 확인: 이번 `git fetch` 기준 `origin/develop`에는 아직 `V88` 두 개와 `V89`가 있고 V90은 없다. !163은 아직 develop에 안 들어온 것으로 보인다. 병합 직전에 다시 확인해야 한다.
- 게이트(기록만): 같은 V1~V88 이력 TSV로 `PENDING_MIGRATION=91:V91__add_content_report_message_target.sql:REVIEW_REQUIRED`, `NON_ADDITIVE_STATEMENT=91:ALTER TABLE content_report DROP CONSTRAINT ck_content_report_target_type`, `FLYWAY_GATE=BLOCKED`. 이전과 같다.

## 2. m1 — 팔로우 API 푸시 재확인 문서

- `docs/API.md` 사용자 팔로우 절 "MVP 메시지 전송 가능 여부" 끝(기존 Push 설명 바로 뒤)에 한 줄을 추가했다. "Push는 팔로우 저장이 커밋된 뒤 보낸다. 보내기 직전에 두 회원 사이 차단(어느 쪽이든)을 다시 확인하고, 차단이면 Push를 보내지 않는다(FCM 0회, `MEMBER_FOLLOWED` 알림 행은 남는다). 차단 확인이 실패해도 요청 결과는 바뀌지 않는다(BE-034)."
- 쪽지 절 6번에도 같은 표현으로 "FCM 0회"를 넣어 두 절의 문구를 맞췄다.

## 3. m2 — 목록 요청에서 member_block을 한 번만 읽기

- `NotificationVisibility.java`: `countVisibleUnread(Long memberId, List<Long> hiddenActorIds)` 오버로드를 추가했다. 기존 `countVisibleUnread(memberId)`는 이 오버로드를 부른다.
- `NotificationService.getNotifications`: `hiddenActorIds`를 한 번 읽어 `findSnapshotPage`와 `countVisibleUnread(memberId, hiddenActorIds)`에 같은 목록을 넘긴다. 단건 읽음·전체 읽음·홈은 요청당 한 번만 세므로 그대로 둔다.
- 테스트
  - `NotificationServiceTest`
    - 신규 `목록_조회는_차단_목록을_한번만_읽어_목록과_unreadCount에_같이_쓴다`: `hiddenActorIds` 1회, 1-인자 카운트 0회, 목록·카운트에 같은 `[7, 8]`
    - 첫 테스트는 목록과 카운트가 모두 `[7]`을 받는지 확인
    - 목록 테스트들의 카운트 스텁을 2-인자로 바꿈
    - 통합 테스트는 목록 2-인자, 읽음·전체 읽음은 1-인자로 나눔
  - 신규 `NotificationVisibilityTest`: 빈 목록이면 `[0]`, 1-인자는 차단 목록을 읽어 셈, 2-인자는 `member_block`을 읽지 않음

## 4. m3 — 앞 버전 DB에 V91 적용 (진행)

- 신규 `backend/src/test/java/com/ssafy/ssabangpalbang/moderation/ContentReportMessageTargetMigrationPostgresTest.java`(`@Tag("postgres")`, `Be033PostgresContainerFactory`, `MemberPurgeActorIndexMigrationPostgresTest`와 같은 방식).
- 순서
  1. V91 바로 아래 버전까지 migrate한다.
  2. 기존 POST 신고 1행을 넣고, 이 상태에서 `MESSAGE` 행이 CHECK로 거부되는지 본다.
  3. 최신까지 migrate한다.
  4. V91이 성공으로 기록되고 기존 `content_report` 행이 바뀌지 않았는지 본다.
  5. `MESSAGE` 신고 행이 들어가고, 목록에 없는 `NOTIFICATION`은 여전히 거부되는지 본다.
- "앞 버전"은 Flyway info에서 V91 아래 최고 번호로 고른다. 이 브랜치에서는 V88이고, develop 병합 뒤에는 V90(V89 포함)이 된다. Flyway 무료판은 없는 target을 허용하지 않아서(`?` 접미는 Teams 전용) `target("89")`로 고정하지 않았다.

## 검증

- `./gradlew compileJava compileTestJava` — 성공
- `./gradlew test --tests "*Notification*" --tests "*HomeCoreService*" --tests "*MemberMessage*" --tests "*MemberFollowPushListener*" --tests "*ContentReport*" --tests "*AdminModeration*"` — 185개 통과, 실패 0
- `./gradlew postgresTest --tests "*ContentReportMessageTargetMigrationPostgresTest" --tests "*MemberMessageBlockPostgresTest" --tests "*ContentReportPostgresTest" --tests "*AdminModerationPostgresTest" --tests "*Be033ErdV7ConstraintPostgresTest" --tests "*MemberPurgeActorIndexMigrationPostgresTest"`(Docker) — 31개 중 30 통과
  - 신규 마이그레이션 테스트 1/1, MemberMessageBlock 7/7, ContentReport 9/9, AdminModeration 7/7, MemberPurgeActorIndexMigration 2/2(V91 추가 뒤에도 V87 테스트 정상)
  - `Be033ErdV7ConstraintPostgresTest` 4/5. 남은 1건은 round0과 같이 V83 `field_photo_draft*` 항목만 다르다(236 몫). `residence_evidence*`·`content_report`는 차이에 없다.
- 전체 `./gradlew test`는 이번 라운드에 다시 돌리지 않았다(요청 범위가 관련 테스트와 compile이라서).
