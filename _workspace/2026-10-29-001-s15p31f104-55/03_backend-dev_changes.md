# 03 backend-dev changes — S15P31F104-55 (BE-016)

- 브랜치: `feature/S15P31F104-55-data-retention` (base `5423209`). 커밋·푸시하지 않음.
- 승인 스펙: `docs/review/spec-s15p31f104-55.md` (확정 결정 Q3a~d, Q5, Q11 반영)
- 수정 경로: `backend/**`, `docs/API.md`만. `docs/ERD.md`·`docs/privacy`·`infra/`·`ai/`·`frontend/`·`admin/`은 손대지 않음.

## Task별 완료 여부

| Task | 상태 | 요약 |
|---|---|---|
| T3 파기 확장 | 완료 (Q3a는 아래 "표시 확인" 참고) | (a) actor 알림 삭제, (b) 신청 intro NULL, Q3a 보낸 쪽지 삭제(deleteContents=true만), Q3b 게시글·댓글·리뷰 본문 비움, Q3c 고지만, API.md·웹 안내 동기화 |
| T4 V83 | **부분 완료**: 인덱스만. **Q5 backfill INSERT는 보류(질문 1)** | `V83__add_member_purge_actor_index.sql` = 부분 인덱스. 스펙의 INSERT는 CD 게이트가 막아 넣지 않음 |
| T5 STT 만료 음성 정리 | 완료 | `SttAudioExpiryScheduler` + `SttAudioExpiryQueryRepository` |
| T6 DB 예외 로그 | 완료 | 두 처리기 모두 DB 예외면 `type`·`sqlState`만 남김 |
| 추가 요청: 탈퇴 접수 로그(D절 Q1 제안안) | 완료 | 앱·웹(비밀번호·소셜) 모두 `MemberWithdrawalService.requestWithdrawal`을 거치므로 거기에 한 줄을 넣음. 커밋 뒤 INFO `[member-withdrawal] 탈퇴를 접수했습니다. memberId={} withdrawalId={} channel={}` |

## 변경 파일

| 경로 | 설명 |
|---|---|
| `backend/src/main/java/com/ssafy/ssabangpalbang/member/repository/MemberDataPurgeRepository.java` | `deletePersonalData`: `actor_id`=탈퇴자 `MEMBER_FOLLOWED`·`STUDY_APPLICATION_SUBMITTED` 알림 삭제, `study_application.intro` NULL. `softDeleteContents`: 보낸 쪽지(`type='MESSAGE'`) 삭제, post 본문을 고정 문구 `PURGED_POST_CONTENT`로 교체, post_comment 본문 `''`, apartment_review 본문 NULL. 이미 소프트 삭제된 글·댓글·리뷰도 본문을 비움. 클래스 주석에 공동 기록·동기화 규칙 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/member/controller/AccountDeletionPageController.java` | 안내 목록을 상수 `DELETION_NOTICE` 하나로 묶어 폼·소셜 확인 두 화면이 같은 문구를 씀. 보낸 팔로우·신청 알림, 신청 소개글, 보낸 쪽지, "본문까지 지워요", 스터디장 작성물 "공동 기록이라 남아요", "백업 보존 기간이 지나면 함께 사라져요" 추가. 체크박스 문구에 "보낸 쪽지" 추가 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/member/dto/request/MemberWithdrawalRequest.java` | `deleteContents` Swagger 설명에 보낸 쪽지·본문 비움 반영 |
| `backend/src/main/resources/db/migration/V83__add_member_purge_actor_index.sql` (신규) | `CREATE INDEX idx_notification_actor_id ON notification (actor_id) WHERE actor_id IS NOT NULL;` 하나 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/fieldvisit/stt/repository/SttAudioExpiryQueryRepository.java` (신규) | 만료(`expires_at <= now`)된 `STT_AUDIO`(`COMPLETED`, 미삭제) 중 `PENDING`·`PROCESSING` stt_job이 없는 파일 조회 (JdbcClient) |
| `backend/src/main/java/com/ssafy/ssabangpalbang/fieldvisit/stt/service/SttAudioExpiryScheduler.java` (신규) | `SttAudioCleanupScheduler`와 같은 `@ConditionalOnExpression`. 10분 고정 지연(`...stt.reliability.audio-expiry-poll-interval`, 기본 10m), 1회 100건, `MediaService.delete(ownerId, fileId)`. 실패하면 `fileId`·예외 클래스만 warn 하고 다음 주기에 재시도 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/global/error/DatabaseFailureLogging.java` (신규) | `DataAccessException` 또는 원인 체인의 `SQLException`이면 `"{msg} type={class} sqlState={state}"`만 로그(메시지·스택 없음). 체인 깊이 32 제한 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/global/error/GlobalExceptionHandler.java` | `handleUnexpectedException`이 위 헬퍼 사용. 그 밖의 예외는 기존대로 스택 포함. 응답은 그대로 500 `COMMON_INTERNAL_SERVER_ERROR` |
| `backend/src/main/java/com/ssafy/ssabangpalbang/chat/controller/ChatMessageExceptionHandler.java` | `handleUnexpected`에 같은 규칙 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/member/service/MemberWithdrawalService.java` | 추가 요청. `@Slf4j`와 `logAcceptedAfterCommit`. 트랜잭션 동기화가 켜져 있으면 `afterCommit`에서, 아니면 바로 INFO 한 줄을 남긴다. 값은 memberId·withdrawalId·channel뿐이고, 롤백된 접수는 로그를 남기지 않는다. 백업 복원 뒤 백업 이후 접수된 탈퇴를 다시 적용하는 근거로 쓴다 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/member/service/MemberWithdrawalServiceTest.java` | 추가 요청. `탈퇴_접수는_앱과_웹_모두_회원ID_원장ID_채널만_로그에_남긴다`(OutputCapture). APP·WEB 두 줄이 있고 이메일·닉네임·Refresh Token이 없는지 확인 |
| `docs/API.md` | 회원 탈퇴 머리말·`deleteContents` 설명·처리 기준(actor 알림, intro, deleteContents 본문 비움·쪽지, false일 때 쪽지 표시, 스터디장 공동 기록, 백업 "보존 기간 경과 시 소멸"), 웹 삭제 페이지 `deleteContents` 설명·안내 목록 동기화 문장, STT "음성 원본 삭제" 절에 만료 정리 작업 규칙 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/member/service/MemberWithdrawalPostgresTest.java` | 신규 테스트 4개(아래), setUp에 `study_application`·`apartment_review` 정리 추가 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/member/MemberPurgeActorIndexMigrationPostgresTest.java` (신규) | 빈 DB에 V83 적용 + V82 상태 DB(데이터 포함)에 V83 적용 시 행 불변·인덱스 정의 확인 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/global/error/GlobalExceptionHandlerLogTest.java` (신규) | `unexpectedDataAccessExceptionLogsTypeAndSqlStateOnly` 외 2개 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/chat/controller/ChatMessageExceptionHandlerLogTest.java` (신규) | `unexpectedDataAccessExceptionLogsTypeAndSqlStateOnly` |
| `backend/src/test/java/com/ssafy/ssabangpalbang/fieldvisit/stt/service/SttAudioExpirySchedulerTest.java` (신규) | `deletesExpiredAudioOfFailedJob`, `skipsAudioOfActiveJob`, `retriesOnNextRunWhenGatewayFails` (H2 `@JdbcTest` + MediaService mock) |
| `backend/src/test/java/com/ssafy/ssabangpalbang/member/controller/AccountDeletionPageControllerTest.java` | 두 화면이 확장 범위·공동 기록·백업 문구를 같게 보이고 "모든 백업에서 즉시"가 없는지 확인 |

추가 요청 테스트(`MemberWithdrawalPostgresTest`): `withdrawalAcceptanceLogsIdsAndChannelAfterCommitWithoutPersonalData`. 실제 트랜잭션 커밋 뒤에 실제 원장 ID로 로그가 남고, 이메일·닉네임은 없는지 확인한다.

신규 T3 테스트(`MemberWithdrawalPostgresTest`):
- `purgeDeletesNotificationsWhoseBodyCarriesWithdrawnActorNickname`: B·스터디장이 받은 A actor 알림 0행. A가 받은 알림 삭제. actor 없는 `REPORT_COMPLETED`, 다른 actor 알림은 남음
- `purgeClearsStudyApplicationIntroButKeepsStatus`: A의 intro NULL, `status`·`decided_at` 유지, 다른 신청자 intro 유지
- `purgeDeletesSentMessagesOnlyWhenDeleteContents`: false면 쪽지가 남고 발신자 닉네임은 `탈퇴회원#…`, true면 0행
- `purgeClearsPostCommentAndReviewBodiesOnlyWhenDeleteContents`: true면 살아 있던 글·이미 지운 글 모두 본문 교체/비움. 이미 AUTHOR로 지운 리뷰는 사유 유지. false인 회원 글은 그대로

## 실행한 테스트

| 명령 (`cd backend`) | 결과 |
|---|---|
| `./gradlew compileJava compileTestJava` | 성공 |
| `./gradlew test --tests '*ExceptionHandlerLogTest' --tests '*ExceptionHandlerTest' --tests '*SttAudioExpirySchedulerTest' --tests '*AccountDeletionPageControllerTest' --tests '*MemberDataPurge*'` | 8 클래스 39개 통과, 실패 0 |
| `./gradlew postgresTest --tests '*MemberWithdrawalPostgresTest' --tests '*MemberPurgeActorIndexMigrationPostgresTest' --tests '*ApartmentReviewPostgresTest'` | 최종 28개 통과(MemberWithdrawalPostgresTest 14 + MemberPurgeActorIndexMigrationPostgresTest 2 + ApartmentReviewPostgresTest 12), 실패 0. Testcontainers + 로컬 Docker. 첫 실행에서 2개 실패했고 아래 "결정 2"로 고친 뒤 통과 |
| `./gradlew test` (전체, postgres·stt-kafka-e2e·matching-eval 태그 제외) | 476 클래스 3630개 중 실패 0, 오류 0, 건너뜀 37 (추가 요청 반영 전에 실행) |
| 추가 요청 반영 뒤 `./gradlew test --tests 'com.ssafy.ssabangpalbang.member.*' --tests 'com.ssafy.ssabangpalbang.auth.*'` | 60 클래스 483개 중 실패 0, 건너뜀 14 |
| `./gradlew postgresTest` (전체, 추가 요청 반영 전) | 108 클래스 788개 중 **8개 실패**(오류 0). 실패는 `community.service.CommentCreatePostgresIntegrationTest`·`CommentDeletePostgresIntegrationTest`·`CommentUpdatePostgresIntegrationTest` 3개 클래스에 몰려 있다. 원인은 모두 컨텍스트 로드 실패다: `NoSuchBeanDefinitionException: CommunityTextModerationService`. 이 테스트들의 좁은 `@Import` 목록에 S15P31F104-114(`e962791`)가 추가한 `CommunityTextModerationService`가 빠져 있다. 이번 변경은 이 클래스들과 그 의존성을 건드리지 않는다. 기존 문제로 판단하며, base에서 다시 돌려 확인하지는 않았다. 나머지 780개는 통과 |
| CD 게이트 시뮬레이션: `infra/cd/flyway_history_gate.py`의 `evaluate`에 V1~V82를 적용 이력으로 넣고 실행(파일 수정 없음, python 직접 호출) | `PENDING_MIGRATION=83:V83__add_member_purge_actor_index.sql:ADDITIVE`, problems 0 |
| `python -m pytest infra/cd/sim/test_migration_review.py` | **실행 못 함**: 로컬 python에 pytest가 없음. 이 테스트는 `F104_REVIEWED_SOURCES`(서버의 원본 `f104-auto-deploy`)가 없으면 전부 skip되는 구조이기도 함. 대신 위 게이트 시뮬레이션을 돌림. 스펙이 말한 "V83을 test_migration_review.py에 넣기"는 infra 파일이라 수정하지 않음 |

로컬 bootRun(8080)은 건드리지 않았고, 빌드 디렉터리 잠금 문제는 없었다.

## 스펙과 다르게 한 결정과 이유

1. **V83에 Q5 backfill INSERT를 넣지 않음(질문 1).** 스펙 Contracts는 "달러 인용 SQL이 없어 CD 마이그레이션 검토 규칙을 그대로 통과한다"고 적었지만 사실과 다르다.
   - `infra/cd/flyway_history_gate.py:47-50` `BLOCKED`에 `INSERT`가 있다. 스펙의 INSERT를 넣으면 `classify()`가 비추가형으로 분류한다(실측: `index+backfill` → INSERT 문 반환, `FLYWAY_GATE=BLOCKED`).
   - 자동 배포 컨트롤러도 데이터 변경 SQL을 `DESTRUCTIVE_OR_DATA_CHANGING_SQL_REQUIRES_REVIEW`로 멈춘다. sha256 검토 기록이 있어도 트리거 함수만 면제된다(`infra/cd/sim/test_migration_review.py:80-91`, `test_reviewed_file_cannot_carry_anything_else`).
   - V60~V82에 INSERT/UPDATE/DELETE 마이그레이션은 0건이다. V83에 INSERT를 넣으면 V76 때처럼 이후 모든 develop 자동 배포가 멈춘다(`docs/ops/F104_CD_RECOVERY_STATUS.md:178`).
   - 그래서 V83은 인덱스만 담았다. backfill SQL은 스펙 원문 그대로 질문 1에 적어 둔다.
2. **post 본문은 NULL 대신 고정 문구로 교체.** `post.content`에는 `ck_post_content_length`(V6:25-29, `content IS NOT NULL AND char_length(btrim(content)) BETWEEN 1 AND 5000`)가 있다. NULL이나 빈 문자열로 바꾸면 파기 트랜잭션이 통째로 실패한다(첫 postgres 실행에서 실제로 실패함).
   - 제약을 푸는 `DROP CONSTRAINT` 마이그레이션도 CD 게이트에 막힌다.
   - 그래서 `MemberDataPurgeRepository.PURGED_POST_CONTENT = "탈퇴한 회원이 삭제한 글입니다."`로 원문을 덮는다. 원문은 DB에 남지 않는다.
   - `post_comment.content`는 NOT NULL만 있어 `''`, `apartment_review.content`는 nullable이라 NULL로 비운다.
3. **이미 소프트 삭제된 글·댓글·리뷰도 본문을 비움.** 기존 SQL은 `deleted_at IS NULL`/`status <> 'DELETED'`만 대상으로 했다. 그러면 회원이 예전에 지운 글의 본문이 DB에 남는다.
   - Q3b 취지(DB에서도 비운다)에 맞춰 이미 지운 행도 본문만 비운다. `deleted_at`은 `COALESCE`로 기존 값을 유지한다.
   - 리뷰의 `deleted_reason`도 기존 값(AUTHOR·MERGE)을 유지한다. 이미 비운 행은 다시 갱신하지 않는다.
4. **Q3a 표시 확인 결과: 코드 변경 없음(질문 3 참고).**
   - 알림 목록의 `actor`는 `NotificationService.findActors`(`notification/service/NotificationService.java:209-231`)가 member 행의 닉네임을 그대로 쓴다. 상태 검사는 없다.
   - 채팅 기록도 같다. `chat/repository/ChatMessageRepository.java:33` `m.nickname AS senderNickname`이고 상태 검사가 없다.
   - 그래서 쪽지 발신자는 채팅과 같이 유예 중에는 원래 닉네임, 파기 후에는 `Member.anonymize()`의 `탈퇴회원#<12자>`로 보인다.
   - "채팅과 같은 규칙"은 이미 충족된다고 판단했다. 테스트 `purgeDeletesSentMessagesOnlyWhenDeleteContents`가 파기 후 닉네임 접두사를 확인한다.
   - API.md에는 "파기로 익명화된 닉네임으로 보인다(채팅과 같은 규칙)"라고 적었다.
5. **T5 주기·배치는 프로퍼티 레코드에 넣지 않음.** `SttReliabilityProperties` 생성자를 여러 테스트가 직접 호출해서 필드를 늘리지 않았다.
   - 주기는 `@Scheduled` 플레이스홀더 기본값 10m, 배치는 상수 100(`MemberDataPurgeScheduler`와 같음)으로 했다. `application.yaml`은 바꾸지 않았다.
   - 대상에 `DONE` 작업 음성도 포함된다. 스펙 조건이 PENDING·PROCESSING만 제외하기 때문이다. 정상 경로라면 `SttAudioCleanupScheduler`가 먼저 지운다.
   - 두 작업이 겹쳐도 게이트웨이 404는 성공으로 처리돼 안전하다(`MediaMutationService.delete` 280-285행).
6. **T6 헬퍼 위치.** 두 처리기가 같은 규칙을 쓰도록 `global/error/DatabaseFailureLogging`에 정적 헬퍼를 두었다. 로그 형식은 `… type=<FQCN> sqlState=<5자리>`다.

## 질문 (진행 전 결정 필요)

1. **Q5 backfill 방식 재결정(T4).** 스펙 전제("CD 규칙 통과")가 틀려서 V83 backfill은 넣지 않았다. 다음 중 하나를 골라 주세요.
   - (a) **운영 수동 SQL**: T10 절차에 넣는다. 사람이 `retentioncheck`로 건수 확인 → 백업 → 아래 SQL 1회 실행 → 건수 재확인. 원래 Q5의 "수동 처리" 안이다.
   - (b) 별도 V84 마이그레이션: infra가 CD 컨트롤러·게이트 정책에 "검토된 INSERT 허용"을 추가한 뒤 넣는다. 패치 5차가 필요하다.
   - (c) 앱 코드 backfill: 예를 들어 파기 스케줄러가 원장 없는 WITHDRAWN에 원장을 만든다. 재설계라서 하지 않았다.
   - 스펙의 SQL(그대로 쓸 수 있음):
     `INSERT INTO member_withdrawal (member_id, channel, delete_contents, status, requested_at, purge_scheduled_at) SELECT m.id, 'APP', FALSE, 'PENDING', COALESCE(m.deleted_at, m.updated_at), COALESCE(m.deleted_at, m.updated_at) + INTERVAL '14 days' FROM member m WHERE m.status='WITHDRAWN' AND NOT EXISTS (SELECT 1 FROM member_withdrawal w WHERE w.member_id=m.id);`
   - 주의: `requested_at`이 2026-10-27 이전이면 `purge_scheduled_at`도 이미 지나 있다. 플래그를 켠 첫 정각에 바로 파기된다.
2. **게시글 제목.** Q3b는 "본문"만 말해서 `post.title`(사용자 작성, NOT NULL·비공백 제약)은 그대로 남는다. 제목도 고정 문구로 바꿀지 결정이 필요하다. 바꾸려면 `softDeleteContents`에 한 줄을 추가하면 된다.
3. **쪽지·채팅 발신자 표시.** 결정 문구가 글자 그대로 `탈퇴한 회원`(게시글·댓글·아파트 리뷰처럼 memberId null)을 원한다면 별도 작업이 필요하다.
   - 현재 채팅도 그렇게 보이지 않으므로 알림 `actor`와 채팅 `sender`를 함께 바꿔야 한다.
   - `NotificationActor.memberId`가 FE 타입에서 `number`(non-null)라 계약 변경이 따른다.
   - 이번에는 결정 문구의 "채팅과 같은 규칙"을 따라 바꾸지 않았다.

## 다른 레이어 요청

- **docs(T1 인벤토리, `docs/privacy/DATA_RETENTION_INVENTORY.md`)**
  - post 본문은 NULL이 아니라 고정 문구로 덮는다(결정 2).
  - 이미 삭제된 글·댓글·리뷰 본문도 비운다(결정 3).
  - STT 실패·미요청 음성은 `SttAudioExpiryScheduler`가 만료 후 10분 주기로 지운다. 조건은 STT 신뢰성·게이트웨이 on일 때다.
  - 원장 없는 WITHDRAWN 회원 backfill은 보류됐다(질문 1). 근거 행 번호는 새 파일 기준으로 다시 따 주세요.
  - `MemberDataPurgeRepository` 행 번호가 바뀌었다(deletePersonalData 30~134, softDeleteContents 142~211).
- **docs/ERD.md**: `notification`에 부분 인덱스 `idx_notification_actor_id (actor_id) WHERE actor_id IS NOT NULL`(V83)을 반영해 주세요.
- **infra(T8 retentioncheck·T10 절차)**
  - V83에 backfill이 없으므로 "원장 없는 WITHDRAWN 수"는 배포 후에도 그대로다(운영 3명).
  - T10 선행 조건에 질문 1의 결정을 넣어 주세요.
  - (a)로 정하면 수동 SQL 단계를 넣어 주세요. 읽기 전용 원칙과 분리된 별도 승인 단계가 필요하다.
- **frontend(Deferred)**: 앱 `settings.tsx` 탈퇴 안내를 웹과 같은 항목으로 맞춰 주세요. 항목은 보낸 팔로우·신청 알림, 신청 소개글, 보낸 쪽지, 선택 시 본문 삭제, 스터디장 작성물 공동 기록, 백업 보존 기간 경과 시 소멸이다. 웹 문구 정본은 `AccountDeletionPageController.DELETION_NOTICE`다.

## 남은 이슈

- **파기 스케줄러 실패 로그(T6 범위 밖, 플래그 켜기 전 권장).**
  - `MemberDataPurgeScheduler.purgeSafely`(`member/service/MemberDataPurgeScheduler.java:64-74`)는 실패 시 예외 스택 전체를 남긴다.
  - 파기 SQL이 제약 위반으로 실패하면 PostgreSQL `Detail: Failing row contains (…)`에 행 값(닉네임·본문 등)이 그대로 찍힌다. 이번 첫 postgres 실행 실패 메시지에서 실제로 확인했다.
  - `DatabaseFailureLogging.logIfDatabaseFailure`를 한 줄 적용하면 막힌다. 범위 승인을 받으면 바로 넣겠다.
  - `eraseFiles`의 warn 로그도 예외 객체를 넘긴다. 다만 게이트웨이 예외라 DB 값은 없다.
- 웹 안내의 "백업 보존 기간이 지나면 함께 사라져요"는 T9(덤프 7일 정리)가 운영에 들어가야 사실이 된다. T9 배포 전에 이 문구가 먼저 나가는지 순서를 확인해 주세요.
- `SttAudioExpiryScheduler`는 계속 실패하는 파일이 100개 쌓이면 뒤 파일이 밀린다(주석으로 표시). 지금 수준에서는 시도 횟수 컬럼을 두지 않았다.
