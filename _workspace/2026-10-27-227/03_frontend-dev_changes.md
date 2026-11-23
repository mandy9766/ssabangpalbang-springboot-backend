# 03 frontend-dev 변경 — S15P31F104-227 [ADMIN-FE-003] 매칭 검수·재연결 화면

- 브랜치: `feature/S15P31F104-227-admin-transaction-link-review` (224 커밋 `94bbeca` 위, 미커밋)
- 스펙: `docs/review/spec-admin-transaction-link-review-web.md` (approved, Ask First 1 사용자 결정 반영)
- 범위: `admin/**` 만. backend·frontend·docs/API.md 변경 없음.

## 변경 파일

수정(기존):
- `admin/src/routes.tsx` — `/transactions/matches` element → `LinkReviewListPage`, 메뉴 없는 라우트 4개(`/transactions/matches/links/:aptSeq`, `/relink`, `/relinks`, `/relinks/:historyId`, 모두 `access: 'APARTMENT'`)
- `admin/src/pages/apartments/ApartmentTransferPage.tsx` — (조건부 Task) 이관 결과 표 "재연결 이력 id" 를 `/transactions/matches/relinks/{id}` 링크로(render 1개만 변경)
- `admin/README.md` — "매칭 검수·재연결 (ADMIN-FE-003)" 절 추가, 명령 표·구조 한 줄 보강

신규 — API:
- `admin/src/api/transactionLinks.ts` — 타입·`getTransactionLinks`·`getLinkTransactions`(aptSeq `encodeURIComponent`)·`saveLinkReview`·`transactionLinkKeys`
- `admin/src/api/relinks.ts` — 타입·`previewRelink`·`executeRelink`·`retryRelink`·`getRelinkHistories`·`getRelinkHistory`·`getRelinkItems`·`relinkKeys` (`RelinkChange`·`RelinkCounts` 는 `apartmentTransfer.ts` 에서 type import 후 re-export)
- `admin/src/api/matchRules.ts` — `getMatchRules`·`matchRuleKeys` (목록만, 225 가 확장)

신규 — 순수 로직·테스트(`admin/src/pages/transactions/matches/`):
- `labels.ts`, `copy.ts`(+`copy.test.ts`), `linkFilters.ts`(+test), `linkReview.ts`(+test), `relinkLink.ts`(+test), `relinkForm.ts`(+test), `relinkErrors.ts`(+test)
- `relinkHistory.ts`(+`relinkHistory.test.ts`) — 스펙 Code Map 에 없는 추가 파일(이력 URL 필터·id 파싱·범위/대상 표시). 이력 화면 판단을 순수 함수로 빼려고 둠

신규 — 화면:
- `ApartmentIdLabel.tsx`, `LinkTags.tsx`(추가 파일: 상태·경고·방식·이력 상태 태그, 색은 `BRAND` 만)
- `LinkReviewListPage.tsx`
- `LinkDetailPage.tsx`, `LinkComparePanel.tsx`, `LinkTransactionsTable.tsx`, `LinkReviewPanel.tsx`
- `RelinkPage.tsx`, `RelinkScopeFields.tsx`(`RelinkCurrentState` 포함), `RelinkTargetFields.tsx`, `RelinkPreviewView.tsx`, `RelinkResultView.tsx`(`useRelinkRetry` 포함), `RelinkCountsTable.tsx`
- `RelinkHistoryListPage.tsx`(`HistoryTarget` 포함), `RelinkHistoryDetailPage.tsx`

224 공통 파일(`client.ts`·`apiErrors.ts`·공용 컴포넌트·`registerLink.ts`·`apartments.ts`·`apartmentTransfer.ts`)은 수정하지 않음.

## Task별 완료

| # | Task | 상태 |
|---|---|---|
| A1 | `transactionLinks.ts`·`relinks.ts`·`matchRules.ts` | 완료 |
| A2 | `labels.ts`·`copy.ts`·`copy.test.ts` (금지어 6패턴, 라벨 포함 검사) | 완료 |
| A3 | `linkFilters.ts`·test (`parseLinkFilters`·`toLinkFilterSearch`·`QUICK_VIEWS`·`buildLinkListUrl`·`warningNeedsScopeHint` + 의심 연결 구역 `toSuspectRequest`) | 완료 |
| A4 | `linkReview.ts`·test (`linkKey`·`buildLinkDetailUrl`·`parseLinkDetailParams`·`canSaveReview`·`toLinkReviewRequest`·`sourceSampleState`·`compareRowsForCurrent`·`compareRowsForCandidate`·`formatActor`·`pickSourceFields`) | 완료 |
| A5 | `relinkLink.ts`·test (`RELINK_PATH`·`buildRelinkUrl`·`parseRelinkParams`·`relinkPrefillFromRequest`) | 완료 |
| A6 | `relinkForm.ts`·test (`findScopeRule`·`availableTargetTypes`·`toRelinkRequest`·`validateYearMonthRange`·`relinkPreviewKey`·`canExecute`/`executeBlock`·`isNoopPreview`·`summarizeRelease`·`applyConflictSuggestion`) | 완료 |
| A7 | `relinkErrors.ts`·test (`isRelinkBlockedError`·`RELINK_ERROR_OVERRIDES`·`toRelinkFieldErrors`·`targetInvalidMessage`·`isOutcomeUnknown`·`resultKind`·`canRetry`) | 완료 |
| B1 | `ApartmentIdLabel`·`LinkReviewListPage` (의심 연결 구역 + 전체 목록, 필터·빠른 보기·URL, 빈/실패/403, 헤더 버튼) | 완료 |
| B2 | 연결 상세 4파일 | 완료 |
| B3 | 재연결 6파일 | 완료 |
| B4 | 이력 목록·상세 | 완료 |
| B5 | `routes.tsx` | 완료 |
| B6 | (조건부) `ApartmentTransferPage.tsx` 이력 링크 | 완료(파일 있음, render 1곳) |
| C1 | `admin/README.md` | 완료 |

## 명령 결과

- `cd admin && npm run typecheck` — 오류 0
- `cd admin && npm test` — 17 files / 224 tests 통과(224 기존 10 files·103 tests + 227 신규 7 files·121 tests)
- `cd admin && npm run build` — 성공(`dist/` 생성). "chunk > 500 kB" 경고는 224 때부터 있던 것(index 약 1.38 MB)
- `npx prettier --check` (변경·신규 파일 전부 + README) — 통과

## 수동 확인 (로컬 백엔드 8080 + dev 5174, headless Chrome CDP, 저장소 밖 스크립트)

데이터 사정: 로컬 `GET /apartment/transaction-links` 는 **0건**(옛 키 적재라 aptSeq 가 있는 저장 거래 연결이 없음), 재연결 이력 0건, 수동 규칙 0건.
그래서 목록·상세의 데이터 표시, 후보 비교(M2, 개포주공6·7단지), 원문 없음 연결(M3), 검수 저장 성공(M4), 해제·부분 실패·재시도 성공(M6·M9)은 **화면 미확인 — 사례 없음**. 해당 로직은 단위 테스트로만 검증.

확인한 것(요청 URL·본문은 CDP Network 로 대조):
- M1 목록 첫 진입: `GET transaction-links?page=0&size=20` + 의심 연결 `?warning=MULTIPLE_ROAD_CANDIDATES&page=0&size=10`. 의심 구역 "의심 연결 없음", 전체 목록 빈 문구 "검수할 저장 거래 연결이 없어요(aptSeq가 없는 옛 저장분은 나오지 않아요)". 콘솔 오류 0. 스크린샷 `shots/227-list.png`
- 필터 URL `?districtCode=11680&matchMethod=NAME&matcherVersion=match-v1&reviewStatus=UNREVIEWED&warning=BUILD_YEAR_GAP&sourceAvailable=false&page=2` → 요청 `…&page=1&size=20`, 빈 문구 "조건에 맞는 연결이 없어요"
- `?reviewStatus=FOO&districtCode=abc` → 두 값 없이 `page=0&size=20` 요청
- 빠른 보기 "같은 주소 후보 여러 개(충돌 의심)" → URL `?districtCode=11680&warning=MULTIPLE_ROAD_CANDIDATES`, 의심 구역 숨김 + 안내
- `?warning=ADDRESS_MISMATCH` 단독 → "경고 필터는 시군구나 aptSeq와 함께 쓰면 빨라요" (`shots/227-list-warning.png`)
- 연결 상세 `?apartmentId=abc` → API 0건 404 화면. 없는 연결 `11680-9001?aptDong=&apartmentId=501` → "이 연결의 저장 거래가 더 이상 없어요…" (`shots/227-detail-gone.png`)
- 이력 목록 `?aptSeq=11680-9001&status=PARTIAL&page=2` → `GET relinks?aptSeq=11680-9001&status=PARTIAL&page=1&size=20`, "재연결 이력이 없어요". `/relinks/abc`·`/relinks/0` → API 0건 404. `/relinks/999999` → 404 "이력을 찾을 수 없어요"
- 재연결 검수 진입 `?aptSeq=11680-9001&apartmentId=2202&from=review` → 범위 미선택, "범위를 먼저 골라 주세요.", 미리보기 버튼 disabled (`shots/227-relink-review.png`)
- M10 225 진입 URL(Acceptance 그대로, `fromYm=202401` 포함) → "미매칭 실거래 화면에서 넘어왔어요(기존 저장 거래 변경 필요)", "미매칭 화면에서 넘어온 범위", 101동 채움, 돌아가기 링크 href `/admin/transactions/unmatched?aptSeq=11680-9999`. 로컬에 규칙 #17 이 없어 "고른 목표가 지금 범위의 규칙 상태와 맞지 않아요" 표시(목표 선택지는 적용·재판정) (`shots/227-relink-unmatched.png`). `returnTo=https://evil.example` → 돌아가기 링크 없음
- M11 등록 복귀 `…&linkApartmentId=3422` → 주소에서 `linkApartmentId` 제거(replace), 대상 #3422(고덕리엔파크1단지) 미리 선택. "새 단지 등록" → `/apartments/new?returnTo=/transactions/matches/relink?…&aptSeq=11680-9001`, 등록 화면 "검수·재연결 화면에서 왔어요". 실제 등록은 하지 않음(DB 변경 회피)
- 미리보기 본문(실행 없음):
  - 규칙 적용·단지 전체: `{"aptSeq":"11680-9001","aptDong":"","target":{"type":"RULE_APPLY","apartmentId":3422},"reason":"…"}` — `fromYm`·`toYm` 키 없음. 응답 0건 → "이 범위에 저장 거래·복구할 결손이 없어요…" + 실행 disabled (`shots/227-relink-preview-apply.png`)
  - 재판정 202401~202412: 본문 `"fromYm":"202401","toYm":"202412"`, 기간 비움: 두 키 없음
  - `202413` → 칸 오류·미리보기 disabled, From>To → "끝 연월이 시작 연월보다 앞이에요.", 미리보기 뒤 기간 변경 → "입력이 바뀌었어요. 다시 미리보기해 주세요." + 실행 disabled
  - 특정 동 101 규칙 적용: `"aptDong":"101"` (`shots/227-relink-dong.png`)
  - 없는 아파트(#99999999) → 404 `APARTMENT_NOT_FOUND` → "대상 아파트 #99999999를 찾을 수 없어요…" (`shots/227-relink-apt404.png`)
- curl 로 오류 계약 확인(DB 변경 없음): 검수 저장 404 `TRANSACTION_LINK_NOT_FOUND data={aptSeq,apartmentId,aptDong}`, 규칙 적용+fromYm 400 `RELINK_SCOPE_INVALID field=fromYm`, `MATCH_RULE_NOT_FOUND data={ruleId}`, `APARTMENT_NOT_FOUND data={apartmentId}`, `target.apartmentId` 누락 400 `field=target.apartmentId`, 재시도 404 `RELINK_HISTORY_NOT_FOUND data={historyId}` — 스펙 Contracts 와 일치
- 검수 상태 저장(완료/보류/되돌리기): 검수할 연결이 0건이라 성공 저장은 **미실행**(서버가 404 를 줌). 따라서 되돌릴 DB 변경도 없음
- 재연결 실행·재시도: 지시대로 **실행하지 않음**(미리보기까지만). M5·M6·M7 실행, M8 실행 중 409, M9 부분 실패는 미재현 → `relinkErrors.test.ts`·`relinkForm.test.ts` 로 갈음
- M13 권한 없는 세션·권한 회수: 로컬에 APARTMENT 없는 계정이 없어 **미확인**. 라우트는 224 와 같은 `access: 'APARTMENT'` 문지기를 씀

스크린샷 폴더: `C:/Users/SSAFY/AppData/Local/Temp/claude/c--Users-SSAFY-Desktop-pjt3-S15P31F104/edfa2281-0f25-4ac1-ad8c-31d744d9d52a/scratchpad/shots/` (`227-*.png`)

## 스펙과 다르게(또는 스펙이 정하지 않아 정한) 결정

1. 의심 연결 구역 요청: 지금 필터(시군구·aptSeq·방식·버전·상태·원문)를 유지하고 `warning` 만 `MULTIPLE_ROAD_CANDIDATES` 로 바꿔 `size=10`, 자체 페이지는 URL `suspectPage`. 본 목록이 이미 `warning=MULTIPLE_ROAD_CANDIDATES` 이면 같은 결과라 구역을 숨기고 안내. 필터를 바꾸면 두 구역 모두 1페이지로.
2. 빠른 보기는 그 필터 1개만 바꾸고 다른 조건은 유지. 켜진 빠른 보기를 다시 누르면 그 필터를 해제.
3. 검수 메모 칸은 빈 칸으로 시작(이전 메모를 다른 상태로 옮겨 저장하는 실수를 막음). 지금 메모·STALE 이전 검수 정보는 칸 위에 표시. "검수 취소" 선택지는 미검수 연결에는 없음(STALE·완료·보류에는 있음).
4. 검수 저장 404 는 칸 안내 + 토스트(목록을 다시 불러오면 상세가 "연결 없음" 화면으로 바뀌어 칸 안내가 사라지므로).
5. 연결 상세 후보 구역에 "현재 연결" 아파트 카드(상세·지도)를 후보 카드와 나란히 둠 — 6·7단지를 좌표까지 비교하려면 현재 쪽 좌표가 필요(목록 응답에 좌표 없음).
6. 후보가 없으면(현재 연결 외 `roadCandidateIds` 없음) 경고 유무와 관계없이 "자동으로 찾은 다른 후보가 없어요…" + "아파트 검색으로 재연결"·"새 단지 등록".
7. 재연결 화면에서 범위를 바꾸면 목표·기간을 비움(목표 선택지가 달라질 수 있어서). 대상 아파트는 유지. aptSeq 를 바꾸면 사유만 남기고 처음부터.
8. 225 진입의 `type` 이 지금 규칙 상태와 맞지 않으면(예: 규칙 없음인데 RULE_UPDATE) 목표를 선택하지 않은 것으로 보고 "고른 목표가 지금 범위의 규칙 상태와 맞지 않아요" 안내. 넘어온 `ruleId` 와 지금 범위 규칙 id 가 다르면 범위 규칙 id 로 고정하고 안내.
9. 미리보기의 실행 중·바뀔 것 없음 안내는 `ImpactPreviewPanel` 의 비활성 이유로 한 번만 표시(중복 Alert 없음). 실행 막는 이유 우선순위: 미리보기 없음 → 이미 실행 → 입력 바뀜 → 실행 중 → 바뀔 것 없음.
10. 재시도 409 `RELINK_HISTORY_NOT_RETRYABLE` 이면 재시도 버튼을 숨기고 이력 상세를 무효화. 재시도가 네트워크·5xx 로 끝나면 결과 불명 안내만 하고 재시도 버튼은 유지(같은 이력 이어서 맞추기라 수동 재시도는 허용, 자동 반복은 없음).
11. 저장 거래 표의 원문 도로명은 payload `roadNm` + `roadNmBonbun`(-`roadNmBubun`), 본번·부번 앞 0 제거.
12. 이력 화면 로직을 `relinkHistory.ts` 로, 태그 컴포넌트를 `LinkTags.tsx` 로 따로 둠(Code Map 에 없는 파일 2개 + 테스트 1개).

## 다른 레이어 요청

스펙 Contracts R1~R6 그대로(이번에 새로 생긴 요청 없음). 구현 중 확인한 사실:
- R5 보강 후보: 재시도 404 `RELINK_HISTORY_NOT_FOUND` 의 `data={historyId}`, 규칙 작업+기간 400 은 `RELINK_SCOPE_INVALID`(`field=fromYm`) — API.md 표기 확인 필요.

## 남은 이슈

- 로컬 DB 에 aptSeq 가 있는 저장 거래가 없어 검수 목록·연결 상세·후보 비교·검수 저장·재연결 실행/재시도/해제 결과 화면을 실제 데이터로 보지 못함. 새 키로 적재된 로컬 복제 DB 에서 Verification M2~M9·M12 수행 필요(재연결은 되돌리기 없음).
- 권한 없는 세션(M13) 화면 미확인.
- Ask First 2~4 에 해당하는 상황은 없었음(계약 차이 없음, 224 공통 파일 수정 불필요, 테스트 도구 추가 불필요).
