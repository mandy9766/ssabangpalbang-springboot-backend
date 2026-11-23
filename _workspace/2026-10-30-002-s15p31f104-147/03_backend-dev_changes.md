# 03 backend-dev changes — S15P31F104-147 (BE-034)

브랜치 `feature/S15P31F104-147-message-block-sanction`(base f9f4137). 커밋·푸시 안 함.

## 0. 스펙과 다르게 한 것 (먼저 확인)

| 항목 | 스펙 | 실제 | 이유 |
|---|---|---|---|
| 마이그레이션 번호 | V89 | **V90** `V90__add_content_report_message_target.sql` | 착수 시 `git fetch origin` 결과 `origin/develop`(b756e36)에 `V89__add_photo_draft_analysis.sql`(S15P31F104-236)이 이미 있음. 확정 결정 Q2 "충돌 시 재번호"에 따라 최고 번호+1로 정함. SQL 본문은 스펙 Contracts와 같다(CHECK DROP/ADD, 데이터 변경 없음) |
| T1 Postgres 잠금 테스트 | 불안정하면 생략 가능 | 넣었고 통과 | FOR SHARE끼리 막지 않는 것까지 확인(FOR UPDATE가 아님) |
| T4 Postgres 테스트 위치 | `NotificationVisibilityPostgresTest` 또는 기존 | `MemberMessageBlockPostgresTest` 안에 T1·T4·T5 Postgres 검증을 함께 둠 | 컨테이너·컨텍스트 기동 1회로 줄이려고 |

**알릴 것 (develop 쪽 문제, 이번 범위 밖):** `origin/develop`에 V88이 두 개 있다(`V88__add_chatbot_generation_trace.sql`, `V88__create_residence_evidence_file.sql`). Flyway는 같은 버전 두 개면 기동 시 실패한다. 이 브랜치를 develop에 맞출 때 드러난다. 담당 이슈(FE-014/S15P31F104-120 또는 221)에서 재번호가 필요하다.

## 1. 변경 파일

### main
- `backend/src/main/java/com/ssafy/ssabangpalbang/member/repository/FollowRepository.java` — `findForShare(followerId, followingId)`(`@Lock(PESSIMISTIC_READ)` → PostgreSQL `FOR SHARE`) 추가
- `backend/src/main/java/com/ssafy/ssabangpalbang/member/service/MemberMessageWriter.java` — REQUIRES_NEW 안에서 팔로우 공유 잠금 재조회(없으면 `MEMBER_MESSAGE_FOLLOW_REQUIRED`) → `existsEither`(참이면 `MEMBER_BLOCKED_RELATION`) → 저장·이벤트. 생성자에 `FollowRepository`, `MemberBlockRepository` 추가
- `backend/src/main/java/com/ssafy/ssabangpalbang/member/service/MemberMessageService.java` — Q5: 멱등 기존 행(일반·동시성 복구 경로 모두)의 수신자가 다르면 400 `INVALID_INPUT_VALUE`(`COMMON_INVALID_REQUEST`), `data={field:"clientMessageId", reason:"다른 회원에게 이미 사용한 clientMessageId입니다."}`. 검사 순서·D1 클래스 주석, `// BE-025(110): 7일 소통 제한 검사 위치` 주석(Q1 A)
- `backend/src/main/java/com/ssafy/ssabangpalbang/member/event/MemberMessagePushListener.java`, `MemberFollowPushListener.java` — 토큰 조회 전 `existsEither`면 `log.info(... notificationId={}, reason=blocked_relation)` 후 return. 예외는 기존 catch가 받음
- `backend/src/main/java/com/ssafy/ssabangpalbang/notification/service/NotificationVisibility.java` (신규) — `hiddenActorIds`(비면 `[0]`), `countVisibleUnread`
- `backend/src/main/java/com/ssafy/ssabangpalbang/notification/repository/NotificationRepository.java` — `findSnapshotPage`에 `hiddenActorIds` 조건(`actorId IS NULL OR type NOT IN ('MESSAGE','MEMBER_FOLLOWED') OR actorId NOT IN :hiddenActorIds`), `countVisibleUnread` 추가. `countByRecipientIdAndIsReadFalse`는 남김(main 호출처 0)
- `backend/src/main/java/com/ssafy/ssabangpalbang/notification/service/NotificationService.java` — 목록 조회에 숨김 목록 전달, 목록·단건 읽음·전체 읽음 `unreadCount`를 `countVisibleUnread`로
- `backend/src/main/java/com/ssafy/ssabangpalbang/home/service/HomeCoreService.java` — `NotificationRepository` 대신 `NotificationVisibility.countVisibleUnread`
- `backend/src/main/java/com/ssafy/ssabangpalbang/member/repository/MemberRepository.java` — `findPublicProfileFollowings` SELECT에 `blockedViewer` EXISTS 열 추가(countQuery 그대로)
- `backend/src/main/java/com/ssafy/ssabangpalbang/member/repository/PublicProfileFollowingRow.java` — `getBlockedViewer()`
- `backend/src/main/java/com/ssafy/ssabangpalbang/member/dto/response/PublicProfileFollowingResponse.java` — `canFollow`·`canSendMessage`에 `!blockedViewer`
- `backend/src/main/java/com/ssafy/ssabangpalbang/moderation/domain/ContentReportTargetType.java` — `MESSAGE`
- `backend/src/main/java/com/ssafy/ssabangpalbang/moderation/repository/ContentReportTargetReader.java` — `readMessage`(type MESSAGE, recipient=신고자, actor NOT NULL → `Target(actor_id, body)`)
- `backend/src/main/java/com/ssafy/ssabangpalbang/moderation/service/AdminModerationQueryService.java` — `MESSAGE → COMMUNITY`
- `backend/src/main/java/com/ssafy/ssabangpalbang/moderation/repository/AdminModerationQueryRepository.java` — `contentSelect` `MESSAGE`(D7 파생 테이블, 수신자 미노출). `searchSpec`은 default 그대로
- `backend/src/main/resources/db/migration/V90__add_content_report_message_target.sql` (신규) — CHECK 교체

### test
- `member/service/MemberMessageWriterTest.java` — 저장 직전 팔로우 없음 403 / 차단 403(저장·이벤트 0), 기존 성공 테스트는 팔로우 있음·차단 없음
- `member/service/MemberMessageServiceTest.java` — 차단 뒤 같은 clientMessageId 재전송 200(writer·팔로우·동의 0회), 다른 수신자 400(`data.field`·`data.reason` 단언), 동시성 복구 경로 다른 수신자 400, writer의 `MEMBER_BLOCKED_RELATION` 전파
- `member/controller/MemberControllerTest.java` — Q5 400 JSON(`$.code=COMMON_INVALID_REQUEST`, `$.data.field=clientMessageId`, `$.data.reason`), 403 `MEMBER_BLOCKED_RELATION`
- `member/event/MemberMessagePushListenerTest.java`, `MemberFollowPushListenerTest.java` — 차단이면 토큰 조회·FCM 0, 차단 조회 예외 시 밖으로 안 던지고 경고 로그 1건(본문 미포함)
- `notification/integration/NotificationEventCoveragePushTransactionTest.java` — 생성자 인자 추가
- `notification/repository/NotificationRepositoryTest.java`(H2) — Matrix "기존 알림 숨김"(3건·미읽음 1), 빈 목록 `[0]`(6건, 카운트 = 기존 카운트 = 3), actor 없음·스터디 알림은 보임
- `notification/service/NotificationServiceTest.java` — 숨김 목록 전달 검증, 목록·읽음·전체 읽음 `unreadCount`가 visibility 값, `updatedCount`는 저장소 값
- `home/service/HomeCoreServiceTest.java` — 홈 카운트가 visibility 값
- `member/service/MemberServiceTest.java` — 나를 차단한 회원 항목 `canFollow=false`·`canSendMessage=false`, 목록 크기 유지
- `moderation/service/AdminModerationQueryServiceTest.java` — COMMUNITY 유형 목록에 MESSAGE, REVIEW·AI_OPS 경로 MESSAGE 400
- `moderation/ContentReportPostgresTest.java` — 받은 쪽지 신고(`target_type='MESSAGE'`, owner=A, snapshot="원문"), 남의 쪽지·팔로우 알림·actor 없음·없는 ID 404
- `moderation/AdminModerationPostgresTest.java` — COMMUNITY 신고함 MESSAGE 1건, REVIEW 400, 상세 `content.body="원문"`, `admin_audit_log` 1행(MESSAGE), 쪽지 아닌 알림 ID는 원문 없음
- `member/service/MemberMessageBlockPostgresTest.java` (신규) — 사전 검사 뒤 차단 커밋 → 403 FOLLOW_REQUIRED·행 0 / 팔로우+차단 공존 → 403 BLOCKED_RELATION / 정상 저장 / FOR SHARE 잠금 중 차단 대기(2초 미완료 → 커밋 뒤 완료, 공유 잠금끼리는 안 막음) / 알림 숨김·해제 시 복귀 / 나를 차단한 사람 쪽지는 보임·빈 목록 / 프로필 팔로잉 `blockedViewer`

### docs
- `docs/API.md` — 쪽지 전송(머리말, 4 멱등성 Q5, 6 FCM 재확인, 7 제외 범위 갱신·BE-025 위치, 8 차단과 신고 신설, Exception: Q5 400·403 `MEMBER_BLOCKED_RELATION`·규칙 미동의 참조, 프론트 처리), 알림 목록 "차단 숨김" 절, 단건 읽음·전체 읽음 `unreadCount`, 홈 `unreadNotificationCount`, 공개 프로필 팔로잉 `canFollow`·`canSendMessage`, 콘텐츠 신고 `MESSAGE`(대상·볼 수 있는 조건), 관리자 신고함 COMMUNITY 범위·`content` 표
- `docs/ERD.md` — V90 절, `ck_content_report_target_type` 행, `content_report` 스냅샷 설명
- `docs/privacy/DATA_RETENTION_INVENTORY.md` — 신고 행에 쪽지 본문 스냅샷·V90, 마이그레이션 목록 V90, 쪽지 행 줄 번호 갱신(`MemberMessageWriter.java:49`), 변경 이력

## 2. Task별 완료

| Task | 상태 |
|---|---|
| T1 저장 직전 재확인 | 완료 |
| T2 Q5 400·순서 주석·BE-025 위치 주석 | 완료 |
| T3 FCM 리스너 차단 재확인 | 완료 |
| T4 알림 숨김(목록·4개 카운트) | 완료 |
| T5 프로필 팔로잉 역방향 차단 | 완료 |
| T6 신고 대상 MESSAGE + 마이그레이션 | 완료(번호 V90, 위 0절) |
| T9 문서 | 완료 |
| T10 제재 코드 없음(주석만) | 완료 |
| T7·T8 | 담당 아님(frontend) |

## 3. 테스트

- `./gradlew compileJava`, `./gradlew compileTestJava` — 성공
- `./gradlew test --tests "*MemberMessage*" --tests "*MemberFollowPushListener*" --tests "*Notification*" --tests "*HomeCoreService*" --tests "*ContentReport*" --tests "*AdminModeration*" --tests "*MemberServiceTest" --tests "*MemberBlock*" --tests "*MemberControllerTest"` — 273개 통과, 실패 0
- `./gradlew postgresTest --tests "*MemberMessageBlockPostgresTest" --tests "*ContentReportPostgresTest" --tests "*AdminModerationPostgresTest" --tests "*MemberBlockPostgresTest" --tests "*Be033ErdV7ConstraintPostgresTest" --tests "*NotificationInsertPostgresIntegrationTest"`(Docker 사용) — 38개 중 37 통과, **1 실패**:
  - `Be033ErdV7ConstraintPostgresTest.현재_운영_스키마의_FK_UNIQUE_CHECK_정의가_확정_매니페스트와_일치한다` — 매니페스트에 없는 항목이 모두 `field_photo_draft*`·`field_record.source_photo_draft_id`(V83)와 `residence_evidence_*`(V88)다. `content_report`·`notification`·`follow` 항목은 없다. 테스트 파일에 두 테이블 언급이 0건이라 기준선(f9f4137)부터 있던 매니페스트 누락이다. 이번 변경과 무관해서 고치지 않았다. 같은 클래스의 다른 4개(제약 이름 검사 포함)는 통과
  - 빈 DB에서 V1→V90 Flyway 적용은 위 Postgres 테스트 전부에서 성공(`ddl-auto=validate`)
- `./gradlew test`(전체, postgres 제외) — 3758개, 건너뜀 37, 실패 0. BUILD SUCCESSFUL
- Flyway 게이트(기록만): 로컬 V1~V88 파일로 만든 이력 TSV(79행, 스크래치패드) 기준
  `python -I infra/cd/flyway_history_gate.py --history <tsv> --migrations backend/src/main/resources/db/migration`
  → `PENDING_MIGRATION=90:V90__add_content_report_message_target.sql:REVIEW_REQUIRED`, `NON_ADDITIVE_STATEMENT=90:ALTER TABLE content_report DROP CONSTRAINT ck_content_report_target_type`, `FLYWAY_GATE=BLOCKED`(exit 1). 스펙 예상과 같다(V78·V82 방식). 사용자 결정에 따라 그대로 진행

## 4. 다른 레이어 요청 (frontend-dev)

1. **쪽지 전송 `POST /api/v1/members/{memberId}/messages` 새 응답 두 개**
   - `403`, `code="MEMBER_BLOCKED_RELATION"`, `message="이 회원과는 팔로우하거나 쪽지를 주고받을 수 없습니다."`, `data=null`. 저장 직전 재확인에서 팔로우는 있는데 차단이 있을 때만 나온다. 전송 불가로 처리(문구 "이 회원에게는 쪽지를 보낼 수 없어요.").
   - `400`, `code="COMMON_INVALID_REQUEST"`, `data={"field":"clientMessageId","reason":"다른 회원에게 이미 사용한 clientMessageId입니다."}`. 같은 발신자가 다른 수신자에게 이미 저장한 clientMessageId를 재사용했을 때. 기존 검증 오류와 형식이 같다(`data.field`/`data.reason`). UUID 형식 오류도 같은 `code`·`field`이므로 앱은 `reason`이나 상황(새 UUID로 재시도)으로 처리한다. 새 쪽지마다 새 UUID를 만들면 나오지 않는다.
   - 차단 뒤 일반 전송은 지금처럼 `403 MEMBER_MESSAGE_FOLLOW_REQUIRED`(차단이 팔로우를 지움).
2. **신고 `POST /api/v1/content-reports`**: `targetType`에 `'MESSAGE'` 추가. `targetId`=받은 쪽지의 `notificationId`, `targetPart`는 `null`(보내면 400). 받은 사람만 가능, 그 밖에는 `404 CONTENT_REPORT_TARGET_NOT_FOUND`. 응답 형식은 다른 유형과 같고 스냅샷은 없다. (화면 진입점 T8은 101로 이관됨, 타입만.)
3. **알림 목록·카운트**: 필드 변화 없음. `GET /api/v1/notifications`의 `content`·`unreadCount`, `PATCH .../{id}/read`·`PATCH .../read-all`의 `unreadCount`, `GET /api/v1/home`의 `unreadNotificationCount`에서 **내가 차단한 회원이 보낸 `MESSAGE`·`MEMBER_FOLLOWED`가 빠진다**. 해제하면 다시 보인다. `read-all`의 `updatedCount`는 숨긴 행도 센다. 서버 값이 바뀌므로 차단·해제 성공 뒤 `['notifications']`, `['home','summary']` 무효화가 필요하다(T7).
4. **프로필 팔로잉 탭**: 목록 회원이 나를 차단했으면 그 항목 `canFollow=false`, `canSendMessage=false`. 필드 추가 없음, 목록에서 빠지지도 않음.

## 5. 남은 이슈

- 병합 직전 `origin/develop` 최고 번호 재확인(현재 V89 → 이 MR은 V90). develop의 V88 중복은 별도 해결 필요.
- `Be033ErdV7ConstraintPostgresTest` 매니페스트 누락(V83·V88 테이블)은 기존 문제. 해당 이슈 담당이 매니페스트 갱신 필요.
- 스펙 Deferred 그대로: 팔로우·차단 동시 요청 경합(D6), BE-025 제재 검사(D5 위치에 주석), 차단 수 많을 때 native NOT EXISTS, FCM 결과 `send_status` 기록.
