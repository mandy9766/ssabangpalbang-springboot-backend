# 계약·스펙 검토 (S15P31F104-149 / BE-036)

contract-reviewer 반환 본문을 오케스트레이터가 저장(리뷰어는 쓰기 도구 없음). B1은 오케스트레이터가 `git ls-tree origin/develop`으로 재확인함(origin/develop 5076210에 `V97__add_test_business_billing_ledger.sql`).

요약: BLOCKER 1, MAJOR 0, MINOR 3 — 모두 backend-dev.

## BLOCKER
- [B1] Flyway V97 번호 충돌 — `backend/src/main/resources/db/migration/V97__add_member_review_status.sql`
  - origin/develop이 503b19b → 5076210(codex/S15P31F104-174-business-billing 머지)로 전진, develop에 `V97__add_test_business_billing_ledger.sql`(BE-042) 존재. V98은 develop·모든 원격 브랜치에서 비어 있음.
  - 머지 시 Flyway "Found more than one migration with version 97"로 기동·postgres 테스트 실패.
  - 조치: V98로 변경. 함께 고칠 곳: `MemberReviewStatus.java:4` Javadoc, `MemberReviewPostgresTest.java:51-52`(상수 "97"), `:218` 테스트명, `:379` 주석, `docs/ERD.md:1209·1211·1220`, `docs/privacy/DATA_RETENTION_INVENTORY.md:74·416·452`, V97 SQL 주석, 스펙 Change Log. develop의 ERD.md·DATA_RETENTION_INVENTORY.md 끝에 BE-042 절이 있어 머지 충돌 예상 → develop 반영 후 `classify(V98)=[]`·게이트 재확인.

## MAJOR
없음.

## MINOR
- [m1] 매트릭스 "커서 중간 숨김" 미검증 — `MemberReviewRepository.java:86` `findNextPageByRevieweeIdAndStatus`의 상태 조건을 지워도 테스트가 통과함(next-page Postgres 테스트는 전부 PUBLISHED, 서비스 테스트는 mock, 익명성 테스트는 첫 페이지만). 조치: HIDDEN 행을 사이에 둔 next-page 테스트 1건.
- [m2] 스냅샷 태그 순서(`ORDER BY t.id`) 구별 테스트 없음 — `ContentReportPostgresTest.java:434-435`, `ContentReportTargetReader.java:150`. 픽스처 PUNCTUAL→SHARES_INFO가 id 순서이자 알파벳 순서라 `ORDER BY t.tag_code`로 바뀌어도 통과. 조치: 알파벳 역순 삽입 케이스 1건.
- [m3] 익명성 회귀가 작성자 닉네임 값은 검사 안 함 — `MemberReviewAnonymityPostgresTest.java:185-190`. 조치(선택): 18개 응답에 `doesNotContain("작성자")`.

## 범위 밖(deferred 후보)
- `Be033ErdV7ConstraintPostgresTest` 매니페스트 일치 테스트가 503b19b 기준선부터 실패(V89·V93~V96 테이블 미등록). billing V97 테이블로 더 늘 것. 149의 `ck_member_review_status`는 등록됨(397·640행). 별도 일감.
- 공개 상태에서 신고한 C가 숨김 뒤 재신고하면 200 duplicate가 아니라 404(`ContentReportService.java:35-38` 대상 확인 → `:57-66` 중복 판정). 스펙 Always·아파트 리뷰 기존 동작과 일치. 작성자 정보 노출 없음. 정책 확인 거리로만 기록.
- 스펙 Deferred(2인 스터디 추론 한계, 평가 본문 자동 점검 없음, 관리자 상세 현재 태그·좋아요 없음) 유지.

## 중점 항목 판정
1. 익명성: 문제없음. 일반 DTO에 작성자 필드 추가 없음, review·moderation 패키지 `log.*` 0건, `ContentReportResponse`에 owner·snapshot 없음. 숨김·없는 ID·탈퇴 피평가자 모두 같은 404, 공개 상태 확인이 SELF_TARGET보다 먼저라 존재 구별 통로 없음.
2. HIDDEN 필터: 문제없음. PUBLISHED 조건 — 목록 2쿼리(`MemberReviewRepository.java:68-104`), 요약 3값(`MemberReviewSummaryReader.java:24-35`, 프로필 `MemberService.java:118·172`), 신고 대상 확인(`ContentReportTargetReader.java:144-171`). 조건 없음(의도) — `existsBy…`, `findRevieweeIdsByStudyIdAndReviewerId`, `pendingReviewCount`. 관리자 원문은 상태 무관 읽기 + HIDDEN/ACTIVE 매핑(`AdminModerationQueryRepository.java:295-302, 391-400`). 서비스 지표·AI·알림의 member_review 읽기 0건.
3. Flyway: 데이터 변경 SQL 0건, `classify(V97)=[]`, CHECK·enum·엔티티·Be033 매니페스트 일치. 번호는 B1.
4. 문서·타입: API.md·ERD.md·DATA_RETENTION_INVENTORY.md 코드와 일치(번호만 B1). 프론트 union 8값 = 백엔드 enum 8값.
5. 스냅샷 D2: 일치(`ContentReportTargetReader.java:174-191`).

## 백엔드의 스펙 이탈 3건 — 모두 타당
1. 스터디 멤버 목록에서 A는 같은 스터디원이라 memberId가 나오는 게 정상(스펙 문구 자체가 지킬 수 없는 조건). 대체 검사(작성자 키 없음·키 구성 동일·reviewedByMe false)로 충분. C·D는 403.
2. pendingReviewCount 테스트를 Anonymity 클래스에 둔 것: 기존 Testcontainers 테스트가 없었고 실제 API로 더 넓게 검증.
3. 메서드명 `…AndStatus`: T2 지시에 부합, 옛 이름 참조 없음.

## Acceptance 대조
| AC | 충족 | 근거 |
|---|---|---|
| T1 V97 적용 시 PUBLISHED, DELETED 23514 | 충족(번호 B1) | `MemberReviewPostgresTest`(218행) |
| T1 Be033 통과 | 확인불가 | 기준선부터 실패(범위 밖) |
| T2 숨김 제외·복구·중복/내가 평가한 대상 | 충족 | `MemberReviewPostgresTest`·`MemberReviewRepositoryTest` |
| T2 리더·프로필·목록 값 일치 | 충족 | `MemberReviewQueryServiceTest`·`MemberServiceTest` |
| T2 pendingReviewCount | 충족(위치 변경) | `MemberReviewAnonymityPostgresTest` |
| T3 스냅샷·404·SELF·재신고 | 충족 | `ContentReportPostgresTest:431-514`, `ContentReportServiceTest`, `ContentReportTargetReaderSnapshotTest` |
| T4 관리자 HIDDEN·작성자·감사 | 충족 | `AdminModerationPostgresTest` |
| T5 기존 MemberReviewServiceTest | 충족(보고 기준) | 주석만 변경 |
| T6 익명성 회귀 | 충족 | 컨트롤러 2건 + Anonymity 3건 |
| T7 프론트 | 충족 | `contentReport.test.mjs` |
| 매트릭스 "커서 중간 숨김" | 미검증 | m1 |
