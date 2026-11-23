# 03 backend-dev 변경 기록 — S15P31F104-149 (BE-036)

- 브랜치: `feature/S15P31F104-149-member-review-report-anonymity` (origin/develop 503b19b 기준)
- 범위: T1~T6(backend), T8(docs). 커밋·푸시 안 함.
- 멈춤 조건 확인(구현 전): `origin/develop` 최고 V96(503b19b, fetch 후 동일), `member_review`에 status 없음,
  `review/` 아래 제재 검사 없음 → 해당 없음. 진행함.

## 변경 파일

### main
| 경로 | 내용 |
|---|---|
| `backend/src/main/resources/db/migration/V97__add_member_review_status.sql` (신규) | 스펙 계약 그대로. `status VARCHAR(20) NOT NULL DEFAULT 'PUBLISHED'` + `ck_member_review_status`. 데이터 변경 SQL 없음 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/review/domain/MemberReviewStatus.java` (신규) | `PUBLISHED`, `HIDDEN` |
| `backend/src/main/java/com/ssafy/ssabangpalbang/review/domain/MemberReview.java` | `@Enumerated(STRING) @Column(nullable=false, length=20) status`, 생성자에서 `PUBLISHED`. 상태 변경 메서드 없음(Q2 A) |
| `backend/src/main/java/com/ssafy/ssabangpalbang/review/repository/MemberReviewRepository.java` | `countByRevieweeIdAndStatus`, `countByRevieweeIdAndStatusAndLikedTrue`, `aggregateTagCountsByRevieweeIdAndStatus`, `findFirstPageByRevieweeIdAndStatus`, `findNextPageByRevieweeIdAndStatus`(JPQL `AND review.status = :status`). 옛 `countByRevieweeId`·`countByRevieweeIdAndLikedTrue`는 호출처가 없어져 삭제. `existsBy…`·`findRevieweeIdsByStudyIdAndReviewerId`는 그대로 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/review/service/MemberReviewSummaryReader.java` | 세 요약값을 `PUBLISHED` 기준 메서드로 조회 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/review/service/MemberReviewQueryService.java` | 페이지 조회 메서드 이름·인자(`PUBLISHED`)만 변경, 클래스 Javadoc |
| `backend/src/main/java/com/ssafy/ssabangpalbang/review/service/MemberReviewService.java` | (Q1 A) 클래스 Javadoc 검사 순서, `requireAgreed` 바로 앞 `// BE-025(110): 7일 소통 제한 검사 위치(중복 검사 뒤, UGC 동의 앞)`. 로직 변경 없음 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/moderation/repository/ContentReportTargetReader.java` | `readMemberReview`: 스펙 T3 SQL(공개 상태·피평가자 ACTIVE·`deleted_at IS NULL`, `string_agg(tag_code ORDER BY t.id)`), 스냅샷 조립 `memberReviewSnapshot`(패키지 전용 static) |
| `backend/src/main/java/com/ssafy/ssabangpalbang/moderation/repository/AdminModerationQueryRepository.java` | `MEMBER_REVIEW` SELECT `NULL::TEXT AS raw_state` → `t.status AS raw_state`. `state()`는 이미 `HIDDEN`→HIDDEN, 그 밖→ACTIVE |

### test
| 경로 | 내용 |
|---|---|
| `backend/src/test/java/com/ssafy/ssabangpalbang/review/repository/MemberReviewRepositoryTest.java` | H2 DDL에 `status` + CHECK. 메서드 이름 변경 반영. 신규: `새_평가는_PUBLISHED로_저장된다`, `숨긴_평가는_목록과_세_요약값에서_빠진다`, `복구하면_다음_조회부터_다시_센다`, `숨긴_평가도_중복_검사와_내가_평가한_대상에는_남는다`, `공개_상태_CHECK가_다른_값을_거절한다` |
| `backend/src/test/java/com/ssafy/ssabangpalbang/review/repository/MemberReviewPostgresTest.java` | 메서드 이름 반영. 신규: `V97이_적용되면_기존_평가는_PUBLISHED이고_HIDDEN_외_상태는_거부한다`(새 DB에 V97 바로 아래 버전까지 적용 → 평가 INSERT → V97 → `PUBLISHED`, `DELETED` UPDATE SQLState 23514), 숨김·복구·중복 3건(Matrix 데이터) |
| `backend/src/test/java/com/ssafy/ssabangpalbang/review/service/MemberReviewQueryServiceTest.java` | 메서드 이름 반영. 신규 `요약은_공개_평가_기준_리더를_쓰고_프로필과_목록이_같은_값을_준다`(실제 리더 + `HIDDEN` 호출 없음 검증) |
| `backend/src/test/java/com/ssafy/ssabangpalbang/member/service/MemberServiceTest.java` | 신규 같은 이름 테스트: 실제 리더로 `getMyProfile(B)`·`getPublicProfile(C,B)`의 `reviewSummary`가 같고 `PUBLISHED`만 조회 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/review/controller/MemberReviewQueryControllerTest.java` | 신규 `피평가자_본인과_제3자_응답_모두_작성자와_스터디를_노출하지_않는다`(viewer 12·13, 엔티티에 작성자 90001·스터디 80001이 있어도 JSON에 없음) |
| `backend/src/test/java/com/ssafy/ssabangpalbang/moderation/ContentReportPostgresTest.java` | 정리 대상에 `member_review_tag`·`member_review` 추가. 신규 6건: 스냅샷(태그·좋아요·본문, 제3자·피평가자 신고 모두 피신고자=A), 본문 없는 스냅샷, 숨김·WITHDRAWN·`deleted_at`·없는 ID 404, SELF_TARGET, 재신고 duplicate, 신고 뒤 숨김(스냅샷 유지·관리자 원문 HIDDEN) |
| `backend/src/test/java/com/ssafy/ssabangpalbang/moderation/service/ContentReportServiceTest.java` | 신규 4건: 피신고자·스냅샷 저장(응답에 없음), SELF_TARGET, 재신고, 대상 없음 404 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/moderation/repository/ContentReportTargetReaderSnapshotTest.java` (신규) | 스냅샷 형식 단위 테스트 3건(태그 없음 생략, 모르는 코드는 코드 그대로 포함) |
| `backend/src/test/java/com/ssafy/ssabangpalbang/moderation/controller/ContentReportControllerTest.java` | 신규 `스터디원_평가_신고_응답과_내_신고_조회에_피신고자와_스냅샷이_없다` |
| `backend/src/test/java/com/ssafy/ssabangpalbang/moderation/AdminModerationPostgresTest.java` | 기존 일곱 가지 원문 테스트에 `MEMBER_REVIEW` state ACTIVE 확인 추가. 신규 `숨긴_스터디원_평가는_상세에서_HIDDEN이고_작성자가_보인다`(신고함 owner, 상세 owner·author·원문, 감사 기록 1행, REVIEW 권한 400) |
| `backend/src/test/java/com/ssafy/ssabangpalbang/review/MemberReviewAnonymityPostgresTest.java` (신규) | MockMvc + 실제 JWT 필터. 3건: 역추적 불가(아래 참고), `차단해도_평가_목록과_요약은_바뀌지_않는다`, `숨긴_평가를_쓴_대상은_남은_평가_인원에서_빠지고_멤버_목록에는_평가함으로_남는다`(pendingReviewCount·reviewedByMe·재작성 409·공개 목록 0) |
| `backend/src/test/java/com/ssafy/ssabangpalbang/quality/Be033ErdV7ConstraintPostgresTest.java` | CHECK 목록·정의 맵에 `member_review.ck_member_review_status`(`status`, `published`, `hidden`) |

### docs (T8)
| 경로 | 내용 |
|---|---|
| `docs/API.md` | 평가 등록 처리 기준(숨긴 평가도 중복, 검사 순서와 110 위치, 차단 미반영, "별도 범위" 문장을 실제 상태로), 평가 목록 처리 기준(PUBLISHED만, 조회 시점 집계·즉시 반영, 커서 중간 숨김, 차단 미반영), 내/공개 프로필 `reviewSummary` 2곳, 콘텐츠 신고 `MEMBER_REVIEW` 볼 수 있는 조건·스냅샷 형식·SELF_TARGET·숨김 후 보존, 관리자 유형표 `MEMBER_REVIEW` rating·state, 차단 절 익명 평가 예외(Q5) |
| `docs/ERD.md` | 맨 끝에 "스터디원 익명 평가 공개 상태 (BE-036, V97)" 절(컬럼·CHECK·기존 행·노출 규칙·남는 곳·인덱스 없음·게이트·롤백·제약 표) |
| `docs/privacy/DATA_RETENTION_INVENTORY.md` | 스터디원 평가 행에 V97·공개 상태·숨김 원문 보존·스냅샷 내용, 마이그레이션 파일 목록에 V97, 변경 이력 1행 |

## Task별 완료 여부

| Task | 상태 | 비고 |
|---|---|---|
| T1 | 완료 | V97·enum·엔티티·H2 DDL·매니페스트. Be033 매니페스트 테스트는 아래 "남은 문제" 1 |
| T2 | 완료 | 내 스터디 `pendingReviewCount` 테스트는 새 익명성 Postgres 클래스에 넣음(아래 결정 2) |
| T3 | 완료 | |
| T4 | 완료 | |
| T5 | 완료 | `MemberReviewServiceTest` 기존 테스트 전부 통과(동작 변경 없음) |
| T6 | 완료 | 스터디 멤버 목록은 A ID 검사에서 제외(아래 결정 1) |
| T8 | 완료 | |
| T7 | 범위 밖 | frontend-dev 담당. 작업 트리에 `frontend/src/features/contentReport/*` 변경이 보이는데 내가 만든 것이 아님 |

## 실행한 테스트와 결과

모두 `cd backend` 기준, Docker 29.9.1 사용 가능 환경.

1. `./gradlew test --tests "*MemberReview*" --tests "*ContentReport*" --tests "*AdminModeration*" --tests "*MemberServiceTest" --tests "*StudyMember*" --tests "*Be033ErdV7ConstraintPostgresTest"`
   → BUILD SUCCESSFUL, 21개 클래스 163건 통과, 실패 0, 건너뜀 0 (기본 `test`는 postgres 태그 제외)
2. `./gradlew postgresTest --tests "*MemberReviewPostgresTest" --tests "*MemberReviewAnonymityPostgresTest" --tests "*ContentReportPostgresTest" --tests "*ContentReportMessageTargetMigrationPostgresTest" --tests "*AdminModerationPostgresTest" --tests "*Be033ErdV7ConstraintPostgresTest" --tests "*MemberBlockPostgresTest"`
   → 49건 중 48건 통과, 1건 실패
   - MemberReviewPostgresTest 7/7, MemberReviewAnonymityPostgresTest 3/3, ContentReportPostgresTest 18/18,
     ContentReportMessageTargetMigrationPostgresTest 1/1, AdminModerationPostgresTest 8/8, MemberBlockPostgresTest 7/7
   - Be033ErdV7ConstraintPostgresTest 4/5 — `현재_운영_스키마의_FK_UNIQUE_CHECK_정의가_확정_매니페스트와_일치한다` 실패(기존 실패, 남은 문제 1)
3. `./gradlew postgresTest --tests "*MemberWithdrawalPostgresTest" --tests "*Be033CoreQueryPlanPostgresTest" --tests "*Be017AccessGuardPostgresTest"` → 21건 모두 통과(15·3·3)
4. `./gradlew test`(전체 회귀, postgres 제외) → BUILD SUCCESSFUL, 501개 클래스 3832건, 실패 0, 건너뜀 37
5. 기준선 비교: 503b19b 깨끗한 worktree(`/c/b149`, 확인 뒤 제거)에서 `./gradlew postgresTest --tests "*Be033ErdV7ConstraintPostgresTest"` → 같은 테스트가 같은 내용으로 실패(5건 중 1건)
6. CD 게이트: `classify(V97)` = `[]`. V1~V96 이력 TSV(87행, 현재 파일로 체크섬 계산)를 만들어
   `python -I infra/cd/flyway_history_gate.py --history <tsv> --migrations backend/src/main/resources/db/migration`
   → `APPLIED_TOP_VERSION=96`, `PENDING_MIGRATION=97:V97__add_member_review_status.sql:ADDITIVE`, `FLYWAY_GATE=PASS`, exit 0. 비가산 문장 0건

미실행: 전체 `./gradlew postgresTest`(모든 postgres 태그). member_review·신고·관리자·탈퇴·접근 가드 관련 postgres 클래스만 돌렸다.

## 스펙과 다르게 한 결정과 이유

1. **익명성 회귀(T6)에서 스터디 멤버 목록은 "A의 회원 ID가 나오지 않는다" 검사에서 뺐다.** 멤버 목록은 같은 스터디 멤버를 보여 주는 기능이라 피평가자 B가 부르면 A가 멤버로 나오는 것이 정상이다(작성자로서가 아니라). 그래서 이 응답은 작성자 키(`reviewerId` 등)가 없고, 모든 항목의 키 구성이 같으며, B의 `reviewedByMe`가 모두 false인지(평가 작성자와 연결되는 필드가 없음)를 본다. C·D는 스터디 멤버가 아니라 이 API가 403이라 호출 목록에서 뺐다. 나머지 6종(평가 목록, `/members/me`, `/members/{B}`, 내 스터디, 신고 접수, 내 신고 조회)은 B·C·D 각각 18개 응답 모두 A ID(90001)와 작성자 키가 없음을 확인했다. 스터디장은 A가 아닌 별도 회원으로 잡아 공개 프로필 스터디 탭 등에 A가 섞이지 않게 했다.
2. **`숨긴_평가를_쓴_대상은_남은_평가_인원에서_빠진다`를 "기존 내 스터디 목록 Postgres 테스트"에 넣지 못했다.** Testcontainers 기반 내 스터디 목록 테스트가 없다(`MemberStudyRepositoryLocalIntegrationTest`는 `RUN_LOCAL_INFRA_TESTS` 로컬 인프라 전용). 대신 `MemberReviewAnonymityPostgresTest`에서 실제 API(`/members/me/studies`, `/studies/{id}/members`)로 `pendingReviewCount`·`reviewedByMe`·재작성 409를 함께 확인했다.
3. 리포지토리 페이지·태그 집계 메서드 이름도 `…AndStatus`로 바꿨다(스펙은 카운트 메서드 이름만 명시). 상태 인자를 받는다는 것을 이름으로 드러내려는 것이고 호출처는 `MemberReviewQueryService`·`MemberReviewSummaryReader`뿐이다.
4. 스냅샷 조립은 `ContentReportTargetReader.memberReviewSnapshot`(패키지 전용 static)로 빼서 단위 테스트(`ContentReportTargetReaderSnapshotTest`)를 추가했다. moderation이 `review.domain.ReviewTag` enum을 직접 쓰는 것은 스펙 T3 지시대로다.

## 다른 레이어 요청

- frontend-dev(T7): 스펙대로 `ContentReportTargetType`에 `'MEMBER_REVIEW'`만. 백엔드 응답 필드 변경 없음. `reviewSummary`·`summary` 값 의미만 "공개 평가 기준"으로 바뀌었다.
- 101(FE-009, 박효정) 전달 사항(스펙 Q6): 신고 `targetId`는 `reviewId`만, 작성자 정보 표시·차단 버튼 금지.
- 105/113(이상민) 전달 사항(스펙 Q2·D4): 숨김·복구는 `UPDATE member_review SET status = 'HIDDEN'|'PUBLISHED'`로 붙이면 노출·집계가 바로 따라온다(재계산 없음). 113 대상 목록에 스터디원 평가 추가 필요. 처리 통지에 작성자를 넣지 않는다.
- 110(BE-025, 이상민): 검사 위치는 `MemberReviewService.createReview`의 `// BE-025(110)` 주석 자리(중복 검사 뒤, UGC 동의 앞).

## 남은 문제

1. **`Be033ErdV7ConstraintPostgresTest.현재_운영_스키마의_FK_UNIQUE_CHECK_정의가_확정_매니페스트와_일치한다`가 develop 기준선(503b19b)에서부터 실패한다.** 매니페스트에 없는 FK 25·cascade FK 2·UNIQUE 8·CHECK 34개(`bm_inquiry*`·`business_performance_event`·`business_metric_*`·`service_metric_*`·`field_photo_draft*`·`photo_job` 등 V89·V93~V96 테이블)가 "unexpected"로 나온다. 이번 브랜치와 기준선의 실패 내용·개수가 같고, `member_review.ck_member_review_status`는 unexpected·missing 어디에도 없다(새 항목이 맞게 등록됨). 스펙의 멈춤 조건("Be033 **외** 다른 스키마 매니페스트 테스트가 깨질 때")에는 해당하지 않아 진행했다. 다른 일감(BE-040·041·018, 236)의 매니페스트 누락이라 이번 범위에서 고치지 않았다. 인수 조건 "Be033ErdV7ConstraintPostgresTest가 갱신된 매니페스트로 통과한다"는 이 기존 실패 때문에 충족 표시를 못 한다.
2. 병합 직전 `git ls-tree origin/develop backend/src/main/resources/db/migration/`로 V97 충돌을 다시 확인해야 한다(2026-11-02 fetch 기준 최고 V96).
3. 스펙 Deferred 항목(평가 본문 자동 점검 없음, 관리자 상세에 현재 태그·좋아요 없음, 2인 스터디 추론 한계)은 그대로다.
