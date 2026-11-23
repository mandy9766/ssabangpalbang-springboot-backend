# 수정 라운드 1 — backend-dev (S15P31F104-149)

기준: 브랜치 `feature/S15P31F104-149-member-review-report-anonymity`, origin/develop 61fb688로 fast-forward한 뒤 stash pop한 작업 트리. 커밋·푸시 없음. stash@{0}은 건드리지 않음.

## 지적별 처리

| 지적 | 상태 | 내용 |
|---|---|---|
| B1 Flyway 번호 충돌 | 완료 | `V97__add_member_review_status.sql` → `V98__add_member_review_status.sql`(untracked라 mv, 내용은 그대로. SQL 주석에는 번호가 없음). 번호를 적은 곳을 모두 V98로 바꿈 |
| 충돌 마커 2곳 | 완료 | `docs/ERD.md`: BE-042(V97) 절 다음에 우리 절(V98)을 두고 둘 다 살림. `docs/privacy/DATA_RETENTION_INVENTORY.md`: 아래 "결정" 참고. 두 파일 `git add`로 UU 해제(현재 `M `) |
| m1 커서 중간 숨김 | 완료 | `MemberReviewPostgresTest.다음_페이지는_커서_사이의_숨긴_평가를_건너뛴다` |
| m2 스냅샷 태그 순서 | 완료 | `ContentReportPostgresTest.스냅샷_태그는_코드_알파벳순이_아니라_저장한_순서다` |
| m3 작성자 닉네임 | 완료 | `MemberReviewAnonymityPostgresTest`: 18개 응답 모두 `doesNotContain(AUTHOR_NICKNAME)` 추가 |

## 변경 파일

- `backend/src/main/resources/db/migration/V98__add_member_review_status.sql`: V97 파일에서 이름만 바꿈.
- `backend/src/main/java/com/ssafy/ssabangpalbang/review/domain/MemberReviewStatus.java`: Javadoc `(V97)` → `(V98)`.
- `backend/src/test/java/com/ssafy/ssabangpalbang/review/repository/MemberReviewPostgresTest.java`
  - 상수 `V97`/"97" → `V98`/"98", 테스트명 `V98이_적용되면_기존_평가는_PUBLISHED이고_HIDDEN_외_상태는_거부한다`, `previousVersion` 주석을 V98 기준으로 바꿈. 기준 버전이 "97"(BE-042)인지 검사하는 줄을 추가함. 임시 DB 이름 접두사와 픽스처 이메일을 v96 → v97로 바꿈.
  - m1: 평가 4건(최신, 숨김, 그다음, 가장 오래됨). 첫 페이지 size 1 → [최신]. 다음 페이지 size 2 → [그다음, 가장 오래됨]. 상태 조건을 지우면 [숨김, 그다음]이 돼서 실패한다.
- `backend/src/test/java/com/ssafy/ssabangpalbang/moderation/ContentReportPostgresTest.java`: m2. 태그를 SHARES_INFO → PUNCTUAL 순서로 넣고 스냅샷이 `태그: 정보 공유를 잘해요, 시간 약속을 잘 지켜요\n좋아요: 예`인지 검사한다. `ORDER BY t.tag_code`였다면 순서가 반대로 나온다.
- `backend/src/test/java/com/ssafy/ssabangpalbang/review/MemberReviewAnonymityPostgresTest.java`: m3. `AUTHOR_NICKNAME = "작성자"` 상수를 만들고 픽스처와 18개 응답 검사에서 같이 씀.
- `docs/ERD.md`: 충돌을 정리함. BE-042 V97 절 다음에 `## 스터디원 익명 평가 공개 상태 (BE-036, S15P31F104-149, V98)`. 절 안의 파일명과 "적용된 V98" 표기도 바꿈.
- `docs/privacy/DATA_RETENTION_INVENTORY.md`: 충돌을 정리함. 74행, 8절 마이그레이션 목록, 변경 이력 행을 V98로 바꿈.
- `docs/review/spec-s15p31f104-149.md`: Approach, Always(39행), Ask First(49행), Matrix(86행), Code Map, Contracts, T1, T8 문서 항목, T6 테스트명과 기준 버전, Design Notes, Verification 게이트 줄을 V98로 바꿈. Spec Change Log에 "수정 라운드1: develop BE-042가 V97 선점 → V98" 한 줄을 추가함.
- `docs/API.md`: V97 언급이 없어서 바꾸지 않음.

`grep -rn "V97\|\"97\"" backend/src docs`로 남은 곳을 확인함. `ERD.md:1208`(BE-042 절 제목), `requirements/BE-042.md:32`, `review/BE-042_2026-11-02.md:43`은 billing 것이다. `MemberReviewPostgresTest:221-222`(기준 버전 = BE-042 V97 검사)와 스펙의 V97 언급(BE-042 설명, 이전 이력)은 의도한 것이다. 우리 마이그레이션을 V97로 가리키는 곳은 0건이다.

## 결정

- DATA_RETENTION_INVENTORY 충돌 배치: develop 쪽은 변경 이력 표 바로 뒤에 `## BE-042` 절(산문)을 붙였고, 우리 쪽은 같은 표에 행 1개를 붙였다. 지시대로 "BE-042 다음"에 두면 우리 표 행이 표에서 떨어져 표가 깨진다. 그래서 우리 행(V98)은 표의 마지막 행(147 다음)으로 두고 그 뒤에 BE-042 절을 이어 붙였다. 양쪽 내용은 모두 그대로다. ERD.md는 지시대로 BE-042 절 → 우리 절 순서다.

## 검증 (2026-11-02, 로컬 Docker 29.9.1)

| 항목 | 결과 |
|---|---|
| `./gradlew compileJava compileTestJava` | 성공 |
| 단위 `./gradlew test --tests "*MemberReview*" --tests "*ContentReport*" --tests "*AdminModeration*" --tests "*MemberServiceTest" --tests "*StudyMember*"` | 21개 클래스 163건, 실패 0, 오류 0, 스킵 0 |
| `./gradlew postgresTest` 대상 9개 클래스 | 82건 중 81건 통과, 1건 실패(Be033 매니페스트, 아래) |

postgres 클래스별 결과(건수/실패):
- MemberReviewPostgresTest 8/0 (m1 1건 추가)
- MemberReviewAnonymityPostgresTest 3/0 (m3)
- ContentReportPostgresTest 19/0 (m2 1건 추가)
- ContentReportMessageTargetMigrationPostgresTest 1/0
- AdminModerationPostgresTest 8/0
- MemberBlockPostgresTest 7/0
- BillingPostgresTest 23/0
- BillingHttpPostgresTest 8/0
- Be033ErdV7ConstraintPostgresTest 5/1

Be033 실패: `현재_운영_스키마의_FK_UNIQUE_CHECK_정의가_확정_매니페스트와_일치한다`. 4개 실패 블록이 모두 "the following elements were unexpected"(매니페스트에 없는 실제 제약)다. FK 37, cascade FK 2, UNIQUE 14, CHECK 53건이고 billing `bm_billing_*` 등 기존 미등록 테이블이 들어 있다. "could not find"(매니페스트에 있는데 DB에 없는 것) 블록은 0개다. 그 목록들에 `member_review` 관련 항목은 0건이다. 즉 `ck_member_review_status`는 매니페스트에 등록돼 있고 DB와 일치한다. 기준선부터 있던 문제(리뷰어 범위 밖 항목)다.

CD 게이트: 현재 migration 디렉터리에서 V98을 뺀 V1~V97(BE-042 billing 포함, 88개 파일)의 이름과 Flyway checksum으로 이력 TSV를 만들어 실행함.
```
APPLIED_TOP_VERSION=97
RELEASE_TOP_VERSION=98
PENDING_COUNT=1
PENDING_MIGRATION=98:V98__add_member_review_status.sql:ADDITIVE
FLYWAY_GATE=PASS
```
`classify(V98)=[]`(비가산 문장 0건).

## 다른 레이어 요청 / 남은 이슈

- 없음. frontend/·admin/·ai/는 수정하지 않음.
- 남은 일: 병합 직전에 `git ls-tree origin/develop backend/src/main/resources/db/migration/`로 V98이 비어 있는지 다시 확인해야 함.
