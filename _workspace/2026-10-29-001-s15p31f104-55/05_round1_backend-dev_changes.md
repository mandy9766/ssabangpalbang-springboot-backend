# 05 round1 backend-dev changes — S15P31F104-55 (BE-016)

입력: `05_round1_input_decisions.md`(결정 1~4), `04_contract-reviewer_findings.md`(M1, M2), `04_qa-runner_report.md`.
커밋하지 않음. `admin/`·`docs/privacy`·`docs/ERD.md`·`infra/`는 손대지 않음. 수정 경로는 `backend/**`와 `docs/API.md`뿐이다.

## 항목별 처리

| # | 지적·결정 | 처리 |
|---|---|---|
| 1 | 결정 2: 게시글 제목도 덮어쓰기 | 완료 |
| 2 | 결정 4: 파기 스케줄러 로그 | 완료 |
| 3 | M1, 결정 3: 채팅·쪽지 발신자 고지 정정 | 완료. 코드 동작은 바꾸지 않음 |
| 4 | M2(웹 부분) | 변경 없음 |

**1. 게시글 제목 덮어쓰기**
- 제약: `ck_post_title_not_blank`(V6:23-24, `char_length(btrim(title)) BETWEEN 1 AND 200`)가 빈 제목을 막는다. 그래서 고정 문구 `PURGED_POST_TITLE = "삭제된 글"`로 덮어쓴다.
- 대상은 `deleteContents=true`인 회원의 자동 리포트가 아닌 모든 글이다. 이미 소프트 삭제된 글도 포함한다.
- 조건은 `deleted_at IS NULL OR title <> ? OR content <> ?`라서, 이미 바꾼 행은 다시 갱신하지 않는다.
- `MemberWithdrawalPostgresTest.purgeClearsPostCommentAndReviewBodiesOnlyWhenDeleteContents`에 제목 검증을 넣었다. 살아 있던 글과 이미 지운 글 모두 `title = PURGED_POST_TITLE`인지 보고, `deleteContents=false` 회원의 글은 제목 `'제목'`이 그대로인지 본다.

**2. 파기 스케줄러 로그**
- `MemberDataPurgeScheduler.purgeSafely`: DB 예외면 `DatabaseFailureLogging`으로 `withdrawalId`·예외 클래스·SQLState만 남긴다. 그 밖의 예외는 기존대로 스택을 남긴다. 이 경로의 메시지는 내부 ID만 담는다.
- `eraseFiles`: 예외 객체를 넘기지 않고 `fileId={} type={}`만 남긴다.
- 로그 캡처 테스트: `MemberDataPurgeSchedulerTest.파기와_파일_삭제가_실패해도_ID와_예외_클래스만_로그에_남긴다`.
  - 가짜 행 값(`purge-row@example.test`, 닉네임)을 담은 `DataIntegrityViolationException`과, 가짜 S3 키를 담은 게이트웨이 예외를 넣는다.
  - 로그에 ID·클래스·`sqlState=23514`는 있고 값은 없는지 확인한다.

**3. 채팅·쪽지 발신자 고지 정정(코드 동작 변경 없음)**

맞춘 표현: 게시글·댓글·아파트 리뷰는 `탈퇴한 회원`, 채팅·보낸 쪽지는 파기 뒤 익명화된 닉네임 `탈퇴회원#…`. 스터디원 평가는 응답에 작성자가 없어서(`MemberReviewItemResponse`) "작성자가 보이지 않는다"로 정정했다.
- `docs/API.md:3311`: 위 표현으로 바꾸고, 유예 기간에는 원래 닉네임이라는 점도 적었다. 게시글은 제목·본문을 비운다고 적었다.
- `docs/API.md:3360`: `title`→`삭제된 글`과 두 제약 이름을 추가했다.
- `docs/API.md:3361`: `탈퇴회원#…`를 명시하고 "`탈퇴한 회원` 문구로 바꾸지 않는다"를 넣어 3311과 모순되지 않게 했다.
- `AccountDeletionPageController.java:50-53`(`DELETION_NOTICE`): 같은 표현을 쓰고, "선택하면 제목·본문까지 지워요"로 바꿨다.
- `MemberWithdrawalRequest.java:21-24` `@Schema`: 같은 표현, 그리고 "true면 게시글 제목·본문과 댓글·리뷰 본문도 비웁니다".
- `AccountDeletionPageControllerTest`: 두 화면 모두 "채팅과 보낸 쪽지는 익명화된 닉네임(탈퇴회원#…)으로 보여요", "작성자가 \"탈퇴한 회원\"으로", "선택하면 제목·본문까지 지워요"를 확인한다. "모든 백업에서 즉시"가 없는지도 계속 확인한다.

**4. M2 웹 부분 — 변경 없음**
- 웹 문구 `AccountDeletionPageController.java:59` "서비스 백업에 남아 있던 정보는 백업 보존 기간이 지나면 함께 사라져요"에는 숫자가 없어서 지시대로 그대로 두었다.
- `docs/API.md`의 백업 관련 문장(3311 끝, 3367)도 "백업 보존 기간이 지나면 함께 사라진다"뿐이다. "최대 7일" 같은 단정 표현은 없다(`rg "7일"` 결과는 HOT 게시글 관련 문장뿐). 그래서 고치지 않았다.

## 테스트 (`cd backend`)

| 명령 | 결과 |
|---|---|
| `./gradlew test --tests 'com.ssafy.ssabangpalbang.member.*' --tests 'com.ssafy.ssabangpalbang.auth.*' --tests '*ExceptionHandlerLogTest' --tests '*SttAudioExpirySchedulerTest'` | 63 클래스 491개 중 실패 0, 오류 0, 건너뜀 14 |
| 그중 이번 라운드 관련 | MemberDataPurgeSchedulerTest 2/2, AccountDeletionPageControllerTest 10/10, MemberWithdrawalServiceTest 9/9, GlobalExceptionHandlerLogTest 3/3, ChatMessageExceptionHandlerLogTest 1/1, SttAudioExpirySchedulerTest 3/3 |
| `./gradlew postgresTest --tests '*MemberWithdrawalPostgresTest' --tests '*MemberPurgeActorIndexMigrationPostgresTest' --tests '*ApartmentReviewPostgresTest'` | 28개 통과(14 + 2 + 12), 실패 0 |

- 전체 `./gradlew test`·`postgresTest`는 이번 라운드에 다시 돌리지 않았다. 바뀐 범위는 member 패키지와 docs다.
- 지난 전체 postgresTest의 Comment* 8건 실패는 base에서도 실패하는 기존 결함이다(qa-runner 확인). 범위 밖이다.

## 문서 색인용 최종 줄 번호

`backend/src/main/java/com/ssafy/ssabangpalbang/member/repository/MemberDataPurgeRepository.java`
- 26-27 `PURGED_POST_TITLE`·`PURGED_POST_CONTENT`
- 31-135 `deletePersonalData`
  - 59 수신 알림 삭제
  - 63-70 actor 알림 삭제(`MEMBER_FOLLOWED`·`STUDY_APPLICATION_SUBMITTED`, 66행 `actor_id = ?`)
  - 73 `study_application.intro = NULL`
- 143-216 `softDeleteContents`
  - 149 post 제목·본문 덮어쓰기
  - 169 post_comment 본문 `''`
  - 182 보낸 쪽지(`MESSAGE`) 삭제
  - 187 chat_message
  - 201 apartment_review 본문 NULL
- 222-248 `findFilesToErase`
- 250-262 `markFilesForErasure`

`backend/src/main/java/com/ssafy/ssabangpalbang/member/controller/AccountDeletionPageController.java`
- 44-61 `DELETION_NOTICE`
  - 46 복구 14일
  - 47-49 파기 항목
  - 50-53 남는 글과 발신자 표시
  - 54 스터디장 공동 기록
  - 55 임장 리포트
  - 56 신고 기록 1년
  - 57-58 스터디장 스터디 종료
  - 59 백업
- 62- `DELETE_CONTENTS_CHECKBOX`

그 밖의 파일
- `backend/src/main/java/com/ssafy/ssabangpalbang/member/service/MemberDataPurgeScheduler.java`: 51 `eraseFiles`(57 로그), 65 `purgeSafely`(70 `logIfDatabaseFailure`)
- `backend/src/main/java/com/ssafy/ssabangpalbang/member/service/MemberWithdrawalService.java`: 120 호출, 133 `logAcceptedAfterCommit`
- `docs/API.md`: 3311 회원 탈퇴 머리말, 3360 `deleteContents=true` 처리, 3361 `deleteContents=false` 쪽지 표시, 3367 백업

## 다른 레이어 요청

- docs(인벤토리) 담당이 반영해 주세요.
  - 게시글 제목 `삭제된 글` 덮어쓰기(이미 삭제된 글 포함)
  - 발신자 표시 표현: 게시글·댓글·아파트 리뷰는 `탈퇴한 회원`, 채팅·보낸 쪽지는 파기 뒤 `탈퇴회원#…`, 스터디원 평가는 작성자 비노출
  - `MemberDataPurgeScheduler` 로그 마스킹 범위 추가. m4는 이제 두 처리기와 파기 스케줄러 두 지점이다.
  - 위 줄 번호
- frontend(Deferred, 범위 밖): 앱 `settings.tsx` 안내를 같은 표현("제목·본문까지", 발신자 표시)으로 맞춰야 한다.
