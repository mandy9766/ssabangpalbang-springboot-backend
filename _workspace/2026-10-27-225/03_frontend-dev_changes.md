# 03 frontend-dev changes — S15P31F104-225 관리자 웹 미매칭 실거래 관리 화면

브랜치 `feature/S15P31F104-225-admin-transaction-gap`(227 `2bf40fd` 위). 커밋하지 않음. 범위 `admin/**`만.

## 변경 파일

수정(3)
- `admin/src/api/matchRules.ts` — 227 파일에 **추가만**: `MatchRuleRequest`·`MatchRuleBlockReason`·`MatchRulePreview`·`MatchRuleApplyResult`·`MatchRuleDeletePreview`·`MatchRuleDeleteResult`, `previewMatchRule`·`applyMatchRule`·`previewMatchRuleDelete`·`deleteMatchRule`, `import type { ReprocessSummary }`. 기존 `getMatchRules`·`matchRuleKeys`·`MatchRuleItem` 불변(diff 삭제 줄 0).
- `admin/src/routes.tsx` — `/transactions/unmatched` element → `UnmatchedPage`, 메뉴 없는 `/transactions/unmatched/exclusions`(`APARTMENT`) 추가, import 2줄.
- `admin/README.md` — "미매칭 실거래 (ADMIN-FE-002)" 절 추가(화면 주소·판정·규칙/제외·API 모듈·로컬 확인 SQL). 기존 줄 삭제 없음.

신규 — API
- `admin/src/api/transactionGaps.ts` — 타입·`getTransactionGapGroups`(**`aptSeq` 필터 포함**)·`getTransactionGaps`·`getTransactionSources`·`recollectTransactions`·`transactionGapKeys`·`GAP_REASON_CODES`
- `admin/src/api/exclusions.ts` — `createExclusion`·`getExclusions`·`deleteExclusion`·`exclusionKeys`

신규 — `admin/src/pages/transactions/unmatched/`
- 순수 로직: `labels.ts`, `copy.ts`, `unmatchedFilters.ts`, `groupSummary.ts`, `linkForm.ts`, `exclusionForm.ts`, `recollectForm.ts`, `unmatchedErrors.ts`, `gapPayload.ts`
- 테스트: `copy.test.ts`, `unmatchedFilters.test.ts`, `groupSummary.test.ts`, `linkForm.test.ts`, `exclusionForm.test.ts`, `recollectForm.test.ts`, `unmatchedErrors.test.ts`, `testFixtures.ts`(테스트 전용 묶음 fixture)
- 화면: `UnmatchedPage.tsx`, `GroupListView.tsx`, `GroupTable.tsx`, `ReviewRequiredSection.tsx`, `WorkspaceView.tsx`, `WorkspaceHeader.tsx`, `GroupFindings.tsx`, `CandidateComparePanel.tsx`, `LinkRulePanel.tsx`, `ScopeFields.tsx`, `ReprocessResultView.tsx`, `ActiveRulesTable.tsx`, `GapTable.tsx`, `SourceRecordsModal.tsx`, `ExclusionModal.tsx`, `ExclusionListPage.tsx`, `RecollectModal.tsx`, `parts.tsx`(카드·조회 실패·태그 조각), `useMatchRuleApply.ts`(적용·다시 처리 훅)

224·227 파일은 `matchRules.ts` 추가 외 수정 없음(라우트 표·README 는 스펙 Task 대상). 224·227 이름은 import 로만 재사용:
`request`/`ApiError`, `apiErrors`(`describeApiError`·`describeQueryError`·`getErrorData`·`getValidationError`·`hasErrorCode`·`isIngestRunningError`·`isForbiddenError`·`isNotFoundError`·`INGEST_RUNNING_MESSAGE`), `apartments`(`getApartment`·`checkApartmentDuplicate`·`apartmentKeys`·`PageResponse`),
`CompareCard`·`ImpactPreviewPanel`·`ServerWarningList`·`QueryErrorResult`·`PageHeader`·`ApartmentSearchSelect`·`ApartmentSourceTag`·`CoordinateMap`, `useSingleFlight`, `utils/format`, `seoulDistricts`,
`registerLink`(`buildApartmentRegisterUrl`·`sanitizeReturnTo`·`parseLinkApartmentId`·`LINK_APARTMENT_ID_PARAM`), `relinkLink`(`buildRelinkUrl`·`relinkPrefillFromRequest`·`RelinkScopeChoice`·`RelinkPrefill`),
`linkFilters.buildLinkListUrl`, `linkReview`(`formatActor`·`pickSourceFields`), `relinkErrors.isOutcomeUnknown`, `relinkForm`(`findScopeRule`·`isActiveRule` 재내보내기), `transactionLinks.SourceWarningCode`, 227 `labels`(`labelOf`·`scopeLabel`·`WARNING_*`), `LinkTags`(`ToneTag`·`WarningTags`), 224 `copy`(`MATCHED_BY_LABELS`·`KAPT_LOAD_FAILURE_REASON_LABELS`).

## Task별 완료

| Task | 상태 |
|---|---|
| A `transactionGaps.ts` | 완료(+ 묶음 `aptSeq` 필터) |
| A `matchRules.ts` 추가 | 완료(추가만) |
| A `exclusions.ts` | 완료(범위별 필요한 키만) |
| A `labels`·`copy`·`copy.test` | 완료(금지어 6패턴, "미등재 의심" ↔ "확정할 수 없" 동반 검사) |
| A `unmatchedFilters` | 완료 |
| A `groupSummary` | 완료(단, `summaryFromGaps` 없음 — 아래 결정 1) |
| A `linkForm` | 완료(`canApply` 입력에 `request` 추가, `applyGate` 추가) |
| A `exclusionForm`·`recollectForm` | 완료 |
| A `unmatchedErrors` | 완료 |
| B 목록·구역·표 | 완료 |
| B 작업 화면·머리·판정 | 완료 |
| B 후보 비교 | 완료 |
| B 규칙 패널·범위·결과·규칙 표 | 완료 |
| B 결손 표·원문 모달 | 완료 |
| B 제외 모달·제외 목록 | 완료 |
| B 재수집 모달 | 완료(실행은 하지 않음) |
| B `routes.tsx` | 완료 |
| C README | 완료 |

## 명령 결과 (`admin/`)

- `npm run typecheck` — 오류 0
- `npm test` — 24 파일 / 326 테스트 통과(신규 7 파일 / 88 테스트)
- `npm run build` — 성공(typecheck 포함, `dist/` 생성. 기존과 같은 500kB 청크 경고만)
- `prettier --check` 변경·신규 파일 전부 통과(README 포함)

## 수동 확인 (로컬 백엔드 8080 + dev 5174, 저장소 밖 headless Chrome CDP 스크립트)

로컬 DB 에 미매칭 결손이 0건이라(`ingest_gap` 0행) **임시 결손 5행**(aptSeq `TEST-225-A`·`TEST-225-B`, 후보 아파트 #16·#17)을 넣어 확인한 뒤 지웠다(아래 "DB 변경").

- 목록: `/transactions/unmatched` → 구역 요청 `groups?reasonCode=REVIEW_REQUIRED&page=0&size=10` + 본 목록 `groups?page=0&size=20`. 순위·건수 막대·동(`101 2 · 102 1 · 동 없음 1`)·기간·사유·후보/경고·상태 태그(부분일치 확인 필요 1·미처리·분할 의심·동 정보 없음 1) 표시.
- URL: `?districtCode=11680&reasonCode=AMBIGUOUS_MATCH&page=2` → 요청 `…&page=1&size=20`, 사유 필터 안내 표시·구역 숨김. `?reasonCode=FOO&districtCode=abc` → 두 값 없이 요청. 빠른 보기 → `?reasonCode=AMBIGUOUS_MATCH`. 빈 목록 문구 확인.
- 404: `?aptSeq=`21자 → API 요청 0건, 404 화면.
- 작업 화면(결손 0건 aptSeq `11680-9999`): `groups?aptSeq=11680-9999&page=0&size=1` → 0행 → "남은 미매칭 거래가 없어요" + 검수·제외 목록 링크, 규칙·제외 표.
- 작업 화면 `TEST-225-A`: 요약(서버 집계), 판정 5종(부분일치 확인 필요·후보 여러 개·원문 값 오류·원문 미보관·동 정보 없는 결손), 후보 #16(BUILD_YEAR_GAP → 건축연도 행만 강조)·#17(ADDRESS_MISMATCH → 도로명·법정동 행 강조), 고른 대상만 지도.
  범위 라디오 둘 다 미선택·미리보기 비활성 → "특정 동"+빈 동 비활성 → "단지 전체" 활성 → 미리보기 본문 `{"aptSeq":"TEST-225-A","aptDong":"","apartmentId":16}` → 3·1·0건, 분할 의심 경고+병합 링크, 확인 체크 전 적용 비활성. 대상 #17로 바꾸면 "다시 미리보기" 안내·적용 비활성.
- 작업 화면 `TEST-225-B`(후보 없음 `APARTMENT_NOT_FOUND`): `POST duplicate-check {"name":"테스트미확인맨션","address":"강남구 테스트로 1","legalDongCode":"1168010100"}` 1회 → `NO_CANDIDATE` → "미등재 의심 — K-apt 등록 여부는 확정할 수 없어요". 목록 화면에서는 duplicate-check 0건.
- 224 등록 진입: `/apartments/new?returnTo=/transactions/unmatched?districtCode=11680&aptSeq=TEST-225-A&scope=COMPLEX&name=역삼테스트빌&address=강남구 역삼로 309&legalDongCode=1168010100&dongName=역삼동&aptSeq=TEST-225-A`. 복귀 시뮬레이션 `?aptSeq=TEST-225-A&scope=DONG&aptDong=101&linkApartmentId=16` → 주소에서 `linkApartmentId` 제거(replace), 범위 특정 동 101 복원, 대상 #16 선택.
- 원문 보기: `transaction-sources?gapKey=…` → 원문 없음 안내만(표 없음). 재수집 모달: 기본값 강남구·202608~202609, 확인 체크 전 비활성(실행 안 함).
- 제외·해제(테스트 결손 #4만): 확인 버튼 2연타 → `POST /exclusions {"scope":"TRANSACTION","gapId":4,"reason":"…"}` **1건** 201 → "제외 규칙 #1 · 결손 1건 제외" → `['admin','apartment']` 무효화로 묶음·결손·규칙·제외 재조회. 제외 목록에서 해제 2연타 → `DELETE /exclusions/1` **1건** → "되돌림 1 · 원문으로 다시 만듦 0 · 재처리 결과(대상 1·해결 0·여전히 실패 1)". 새로고침 `includeDeleted=true` → 해제됨·관리자 #1·시각, 해제 확인창에 사유 칸 없음.
- 실행 안 한 것: 규칙 적용·다시 처리·규칙 삭제(저장 거래 생성 가능 → 미리보기까지만), 단지 제외 409·적용 409·실행 중 409(재현 데이터 없음 — 단위 테스트로 대체), 원문 재수집(공공 API), 권한 회수·세션 만료·백엔드 중지(백엔드를 끄지 말라는 지시).

스크린샷(저장소 밖): `C:\Users\SSAFY\AppData\Local\Temp\claude\c--Users-SSAFY-Desktop-pjt3-S15P31F104\edfa2281-0f25-4ac1-ad8c-31d744d9d52a\scratchpad\out1\01_list.png`, `…\out3\10_ws_a.png`, `…\out3\11_ws_a_preview.png`, `…\out3\14_recollect_modal.png`, `…\out3\15_ws_b.png`, `…\out4\20_exclude_result.png`, `…\out4\21_release_result.png`, `…\out4\22_exclusions_deleted.png`

### DB 변경과 되돌림

- 넣음: `ingest_gap` TRANSACTION PENDING 5행(gap_key `TEST-225-%`, id 1~5). 화면 조작으로 `ingest_exclusion_rule` 1행(#1, 사유 "화면 확인용 테스트 제외(225)") 생성·해제.
- 지움: `DELETE FROM ingest_gap WHERE gap_key LIKE 'TEST-225-%'`(5행), `DELETE FROM ingest_exclusion_rule WHERE reason='화면 확인용 테스트 제외(225)'`(1행). 이후 `ingest_gap`·`ingest_exclusion_rule`·`apartment_match_rule`·`transaction_source_record` 모두 0행(시작 상태와 같음).
- 남은 흔적: 시퀀스 값(`ingest_gap_id_seq` 5, `ingest_exclusion_rule` 1) 증가, 로그인 감사 로그(`admin_audit_log`) 몇 행 — 정상 로그인 기록.

## 스펙과 다르게 한 결정

1. **작업 화면 요약은 BE aptSeq 필터만**(사용자 결정 1): `getTransactionGapGroups({aptSeq, page:0, size:1})`. 스펙의 "같은 목록 페이지 재조회·최근 100건 요약"과 `summaryFromGaps`, "최근 100건 기준(전체 N건)" 문구, 227 `getTransactionLinks` 합산은 만들지 않았다(Acceptance 의 `summaryFromGaps` 항목은 결정으로 대체). 목록 조건(`districtCode`·`reasonCode`·`page`)은 "목록으로"용으로만 URL 에 둔다.
2. 원문 미보관 판정은 묶음 API 에 원문 정보가 없어 `transaction-gaps?aptSeq=…&size=100`(최근 100건) 표본으로 센다. 전체가 100건보다 많으면 "최근 결손 100건 중 …"으로 표본임을 밝힌다.
3. 같은 범위·같은 대상 규칙(`activeRule.apartmentId === 대상`)이 있으면 서버가 차단 검사 없이 재처리만 하므로(`created=false`) 미리보기 `blockReason`(저장 거래·덮을 결손)으로 적용을 막지 않는다(실행 중만 막음). `linkForm.test.ts` 로 고정.
4. `canApply` 는 `applyBlock` 계산을 위해 입력에 `request` 를 더했고, 막힌 이유를 고르기 위해 `applyGate` 를 추가했다. 확인 체크는 224 `ImpactPreviewPanel` 내장 체크를 쓴다.
5. 재처리 판정: `COMPLETED` 인데 `failedWithError>0` 이면 `partial`(성공 아님). 성공 문구는 `excluded>0` 이면 "모두 연결" 대신 연결·제외 건수를 나눠 쓴다.
6. 상태 태그 "미처리"는 I/O 행 기준(규칙·저장 거래가 모두 없을 때)으로 붙이고 "분할 의심"과 함께 나올 수 있다. "원문 일부 미보관" 태그는 묶음 필드가 없어 "지번·건축연도 없음"으로 대신한다(스펙 I/O 행과 같음). "부분일치 확인 필요 N" 태그 추가.
7. 판정 색: Ant Alert 4색만 있어 부분일치·미등재 의심·원문 미보관은 주황, 후보 여러 개·기존 단지를 찾지 못함·동 정보 없음·중복 후보는 파랑, 원문 값 오류·K-apt 수집 실패는 빨강. 제목으로 구분.
8. 넘김 전 "이 화면에서는 저장 거래 N건을 바꾸지 않았어요"는 N 을 아는 경우(미리보기·409 저장 거래 영향·규칙 삭제 미리보기·단지 제외 409)만 숫자, 다른 아파트 규칙(RULE_UPDATE)은 숫자 없이 표시.
9. 적용 결과 뒤 "바뀌지 않은 저장 거래"의 재연결 링크는 type 없이 `{aptSeq, scope, apartmentId}` 만 넘긴다(방금 규칙이 생겨 RULE_APPLY 가 맞지 않을 수 있어 227 이 규칙 유무로 고르게).
10. 결손 표 기간 필터는 입력 후 "기간 적용"(형식 오류·시작>끝이면 버튼 비활성). 필터 상태는 URL 에 두지 않는다(작업 화면 안 보조 표).
11. "선택 결손 재처리" 기능·안내 없음(결정 3-2), 해제는 확인 창만(3-1), 제외 목록 화면 + 상태 태그(3-3), "부분일치 확인 필요" 구역(2) — 사용자 결정대로. 구역 설명에 "이 구역의 건수·동·기간은 부분일치 결손만 센 값"을 덧붙였다(서버 집계가 사유 필터를 따르므로).

## 다른 레이어 요청 (변경 없음, 후보)

- R1 은 이번 BE 변경으로 해소. 스펙 R2~R9 그대로 남음(정렬·기간·검색, 해제 사유, 선택 재처리, 처리 이력, "동 없음" 필터, 제외 목록 aptSeq 필터·TRANSACTION aptSeq 표기, 재수집 진행 조회, API.md 표기).
- 추가 후보: 묶음 응답에 원문 미보관 결손 수(`sourceMissingCount`) — 지금은 결손 100건 표본으로 센다.

## 남은 이슈

- 규칙 적용·다시 처리·규칙 삭제·409(저장 거래·규칙 충돌·실행 중)·결과 불명·권한 회수/세션 만료/백엔드 중지 화면은 실제 백엔드로 재현하지 않았다(로컬 DB 에 사례 없음, 지시상 미리보기까지). 판단 로직은 단위 테스트로만 확인.
- 공유 dev 서버에서 headless Chrome 전체 스크린샷 1회가 응답 없이 멈춰(CDP `captureScreenshot`) 해당 단계만 다시 찍었다. 앱 오류·콘솔 오류는 관찰되지 않았다.
- 작업 화면이 세로로 길다(요약→판정→비교→규칙→결과→규칙 표→제외→결손). 배치는 리뷰에서 조정 여지.
- `testFixtures.ts` 는 테스트 전용이지만 `src/` 아래라 typecheck 대상(번들에는 포함되지 않음).
