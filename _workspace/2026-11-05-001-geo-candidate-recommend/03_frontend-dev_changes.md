# 03 frontend-dev 변경 기록 — 관리자 웹 거리 추천(geo-candidate-recommend)

- 대상: `admin/`(Vite + React + antd). `frontend/`(Expo 앱)는 수정하지 않음.
- 기준 스펙: `docs/review/spec-geo-candidate-recommend.md`(approved, Q4=B 완전 대체)
- 브랜치 `feature/geo-candidate-recommend`, 커밋·푸시 안 함.

## 변경 파일

| 파일 | 상태 | 내용 |
|---|---|---|
| `admin/src/api/transactionGaps.ts` | 수정 | 타입 `GapRecommendation`·`GapRecommendationCandidate`·`GapRecommendationRepresentative`·`GapRecommendationGeocode`, `GapRecommendationStatus`·`GapRecommendationEmptyReason`(문자열 유니온 + `string & {}`로 모르는 값 허용), `getGapRecommendations(aptSeq)`, `geocodeGapRecommendations(aptSeq, {force})`(POST, 본문 `{force}`, XSRF는 `client.ts`가 붙임), `GEOCODING_UNAVAILABLE_CODE`, 쿼리 키 `transactionGapKeys.recommendations(aptSeq)` |
| `admin/src/pages/transactions/unmatched/useGapRecommendation.ts` | 신규 | GET → `NOT_GEOCODED` 또는 `stale`이면 POST(force 없음) 마운트·aptSeq당 1회 자동 → 성공하면 응답을 캐시에 넣고 GET 무효화(다시 조회). FAILED·503은 자동 재시도 없음. `retry()`(POST force=false)·`forceRefresh()`(force=true)·`reload()`(GET). 404면 `unsupported`. 남은 결손 묶음이 없으면(`enabled=false`) GET·POST 모두 안 부름. 연타는 기존 `useSingleFlight` |
| `admin/src/pages/transactions/unmatched/recommendation.ts` | 신규 | 순수 함수: `evidenceTags`(순서 고정 근거 태그), `representativeText`(대표 주소 줄), `buildingNameText`, `shouldAutoGeocode`, `recommendationNotice`(상태별 안내 1개 + 버튼 종류), `recommendationNotes`(잘린 동률 수·낡은 캐시), `canForceRefresh` |
| `admin/src/pages/transactions/unmatched/labels.ts` | 수정 | `CandidateOrigin` = `'GEO' \| 'SEARCH' \| 'REGISTERED'`(GEO → "거리 추천"). `MATCHER`·`SAME_KEY`·`STORED`·`DUPLICATE` 출처·라벨 삭제. `ADDRESS_KIND_LABELS`(JIBUN 지번·ROAD 도로명) 추가. 쓰지 않게 된 `MATCHED_BY_LABELS` 재수출 삭제(원본 `pages/apartments/copy.ts`는 224 `DuplicateCheckPanel`이 계속 씀, 그대로) |
| `admin/src/pages/transactions/unmatched/groupSummary.ts` | 수정 | `collectCandidates({group, geo, searchedId, registeredId})`: 행 = GEO(rank 순, 최대 3) → SEARCH → REGISTERED. 매처 후보·같은 값·저장 거래 연결·중복 확인 후보로는 행을 만들지 않음. 같은 id는 한 행·출처 합침. `CandidateEntry`에서 `storedCount`·`matchedBy` 삭제, `geo` 추가. 묶음 `candidateWarnings`는 그 단지가 GEO 행일 때만 `matcherWarning`으로 붙음. `candidateCompareRows`는 상세가 없을 때 거리 추천 응답(원래 단지명·주소·법정동·준공연월)으로 채움 |
| `admin/src/pages/transactions/unmatched/CandidateComparePanel.tsx` | 수정 | 추천 표 위: 설명 한 줄, 대표 주소 줄(`대표 주소(지번): … · 542건 중 380건`), `(참고) 카카오 건물명: …`, 상태 안내(스피너/Alert + "다시 시도"·"다시 불러오기"), 보조 안내, 거리 추천이 0개면 검색 안내. 오른쪽 위 "주소로 다시 찾기"(force). 열 "거리"(GEO 아니면 "—")·"근거"(출처 태그 + 근거 태그) 추가. 출처 열은 상세 없으면 응답 `source`로, 모르는 값은 원래 이름. "다른 근거 후보" 접힘 표 없음(Q4-B). `duplicateCandidates` prop 삭제, `recommendation` prop 추가 |
| `admin/src/pages/transactions/unmatched/WorkspaceView.tsx` | 수정 | `useGapRecommendation(aptSeq, group !== null)` 연결, 패널에 전달. 224 중복 확인 쿼리는 K-apt 수집 실패 안내(`kaptLoadFailed`)에만 사용(후보 행으로 넘기지 않음) |
| `admin/src/pages/transactions/unmatched/copy.ts` | 수정 | `RECOMMEND_COPY`와 문구 함수(`representativeAddressCopy`, `kakaoBuildingNameCopy`, `noneWithinRadiusCopy`, `geocodeFailedCopy`, `hiddenTiedCopy`, `unknownRecommendationCopy`, 태그 `distanceTag`·`dongSeriesTag`·`buildYearDiffTag`·`linkedCountTag`), `COMPARE_COPY.distanceColumn`·`evidenceColumn`. `FORBIDDEN_PATTERNS`에 `/확률/`, `/%\s*(일치|가능)/` 추가(총 8개) |
| `admin/src/pages/transactions/unmatched/testFixtures.ts` | 수정 | `makeGeoCandidate`, `makeRecommendation`(11500-54 동률 사례: #2058 55m·2단지·117/117, #4746 55m·1단지·0), `makeDeungchonGroup`(매처 후보 2058·4746·9000, 저장 연결 9001) |
| `admin/src/pages/transactions/unmatched/groupSummary.test.ts` | 수정 | 옛 "후보 비교"(MATCHER·SAME_KEY·STORED·DUPLICATE 순서) 테스트를 Q4-B 테스트로 교체 |
| `admin/src/pages/transactions/unmatched/copy.test.ts` | 수정 | 거리 추천 모든 상태 안내·근거 태그·대표 주소 줄을 금지어 검사 대상에 추가, 패턴 8개 확인, `%` 기호 자체 없음 확인 |
| `admin/src/pages/transactions/unmatched/recommendation.test.ts` | 신규 | 근거 태그·대표 주소 줄·자동 지오코딩 판단·상태 안내 + 실제 `client.ts`·`QueryClient` 경계 흐름 테스트 |

새 테스트 파일은 admin `vitest`(`include: src/**/*.test.ts`)가 자동으로 잡으므로 package.json 등록이 필요 없음.

## Task별 완료

| 스펙 Task [frontend] | 상태 |
|---|---|
| `transactionGaps.ts` 타입·호출·쿼리 키 | 완료(필드명은 Contracts 그대로, 백엔드 `GapRecommendationResponse` 레코드와 이름 대조함) |
| `useGapRecommendation.ts` | 완료 |
| `recommendation.ts` + `labels.ts` | 완료 |
| `groupSummary.ts` Q4-B | 완료 |
| `CandidateComparePanel.tsx`, `WorkspaceView.tsx`, `copy.ts` | 완료 |
| 테스트(`recommendation.test.ts`, `groupSummary.test.ts`, `copy.test.ts`, `testFixtures.ts`) | 완료 |

## AC(관리자 웹)별 확인 방법

| AC | 확인 |
|---|---|
| `NOT_GEOCODED` → POST 정확히 1회, 성공 뒤 GET 재호출 | `recommendation.test.ts` "자동 지오코딩 흐름": fetch 대역 + `QueryObserver`로 GET 1 → `shouldAutoGeocode` true → `refreshGapRecommendations` → POST 1회(URL·`X-XSRF-TOKEN`·`{force:false}`), GET 2회, 이후 `shouldAutoGeocode(…, tried)` false. 훅의 마운트당 1회는 `autoTried` ref로 보장(렌더 테스트 도구가 없어 훅 자체는 화면 미확인) |
| `FAILED`면 자동 POST 없음 + "다시 시도" | `shouldAutoGeocode` FAILED(+stale) false 테스트, `recommendationNotice` FAILED → `action:'retry'`, 503 → `unavailable`·retry 테스트, 503 뒤 GET 재호출 없음 테스트 |
| Q4-B: 거리 추천 [#2058,#4746] + 매처 후보 [#2058,#4746,#9000] → 행 2개뿐, 55m·"거리 같음"·"매처 후보" | `groupSummary.test.ts` "추천 행은 거리 추천뿐"(9000·9001·9100·9101 없음), `recommendation.test.ts` #2058 태그 `55m`·`거리 같음`·`동 2xx 117/117건`·`준공 차 0년`·`매처 후보` |
| `NOT_FOUND`면 추천 행 0 + 상태 안내 + 검색 안내, 검색 선택은 행으로 붙음 | `groupSummary.test.ts` "거리 추천이 비면…"(행 0개, SEARCH·REGISTERED 행), `recommendationNotice` NOT_FOUND 문구. 검색 안내는 패널이 GEO 행 0개이고 계산 중이 아닐 때 `RECOMMEND_COPY.searchHint`를 표시(화면 미확인) |
| 새 문구가 `FORBIDDEN_PATTERNS`(`/확률/` 포함)에 안 걸림 | `copy.test.ts`(모든 상태 안내·태그·대표 주소 줄 포함, 8개 패턴 각각) |

## 실행 명령·결과

- `cd admin && npm run typecheck` — 통과(오류 0)
- `cd admin && npm run lint` — **스크립트 없음**(`Missing script: "lint"`). admin `package.json`에는 `dev`·`build`·`preview`·`typecheck`·`test`·`format`만 있고 ESLint 의존성도 없음. 대신 `npx prettier --check "src/**/*.{ts,tsx}"` 실행: 이번 변경 파일은 모두 통과, 기존 파일 3개(`features/bm/operations/operationModel.ts`, `features/bm/photos/api.test.ts`, `pages/ai/AiRunsPage.tsx`)만 경고(이번 변경과 무관, 손대지 않음)
- `cd admin && npm run test` — 47 files / 576 tests 모두 통과(unmatched 폴더만: 8 files / 127 tests)
- `cd admin && npx vite build` — 성공(기존 500kB chunk 크기 경고만). `dist/`는 gitignore

## 미실행·화면 미확인

- 브라우저 화면 확인 안 함(로컬 백엔드·카카오 키 상태 미확인, 백엔드 병렬 구현 중). 스펙 Manual checks(11350-120·11500-54·11500-57 화면, 새로고침 시 POST 재발생 없음, 키 비운 상태 503 안내)는 백엔드 완료 뒤 필요.
- 훅(`useGapRecommendation`) 렌더 테스트 없음(admin에 React 렌더 테스트 도구가 없음). 핵심 판단은 순수 함수·client 경계 테스트로 대신함.

## 스펙과 다르거나 해석한 부분

1. **근거 열에서 거리 태그 제외.** 스펙은 근거 태그 순서를 거리 `"111m"`부터 고정하고 별도 "거리" 열도 둠. `evidenceTags`는 스펙대로 거리부터 만들고(테스트로 순서 고정), 화면은 거리를 "거리" 열에만 보이고 "근거" 열에서는 거리 태그를 빼 같은 값이 두 번 나오지 않게 함.
2. **근거 열 맨 앞에 행 출처 태그.** "거리 추천"(GEO)·"검색으로 고름"·"방금 등록"을 근거 열 앞에 태그로 보임(같은 id가 합쳐진 행에서 출처 구분용). 스펙의 `CandidateOrigin 'GEO' → "거리 추천"` 라벨을 여기서 씀.
3. **동 번호 태그 생략 조건.** `complexNumber`·`dongSeriesMatchCount`가 있어도 `representative.numericDongCount`가 0(또는 대표 값 없음)이면 "동 2xx 0/0건" 대신 태그를 만들지 않음. 일치 0건이고 숫자 동이 있으면 스펙대로 neutral.
4. **224 중복 확인 쿼리 유지.** Q4-B로 중복 확인 후보를 행으로 쓰지 않지만, 같은 응답의 `KAPT_LOAD_FAILED` 안내(새 단지 등록 대신 동기화 재실행 요청)는 후보 행이 아니라서 남김. 따라서 `needsDuplicateCheck`·`duplicateCheckInput`·`transactionGapKeys.duplicateCheck`는 그대로 쓰임. 중복 확인 자체를 없애려면 별도 결정 필요.
5. **남은 결손 묶음이 없으면 추천 조회 안 함.** `group === null`(남은 미매칭 없음 화면)일 때 GET·자동 POST를 부르지 않음(카카오 호출 절약). 스펙에 반대 조건 없음.
6. **POST 성공 처리.** 스펙의 "성공 시 GET 무효화"에 더해 POST 응답(같은 형식)을 먼저 캐시에 넣어 재조회 동안 빈 화면이 깜빡이지 않게 함. GET은 그대로 다시 불림(테스트로 확인).
7. **`source` 타입.** 응답 `source`는 `ApartmentSource | string`로 받고, 모르는 값은 `ApartmentSourceTag` 대신 원래 이름 태그로 보임(모르는 enum 허용).
8. 스펙 Task 테스트 설명의 "primary/otherBasis 분리"는 Q4-A 시절 문구라 Q4-B에 맞게 "GEO만 행, 다른 근거는 행 없음·합침" 테스트로 작성.

## 정리한 코드(사용처 grep 확인)

- 삭제: `CandidateOrigin`의 `MATCHER`·`SAME_KEY`·`STORED`·`DUPLICATE`와 라벨, `CandidateEntry.storedCount`·`matchedBy`, 패널 `duplicateCandidates` prop, `unmatched/labels.ts`의 `MATCHED_BY_LABELS` 재수출, 옛 출처 순서 테스트.
- 유지(다른 곳에서 사용): `pages/apartments/copy.ts`의 `MATCHED_BY_LABELS`(224 `DuplicateCheckPanel`), `TransactionGapGroup.candidateApartmentIds`·`candidateWarnings`·`matchKeyCompare` 타입(목록 "후보 n개"·분할 의심 태그·키 비교 색), `isSplitSuspect`·`needsDuplicateCheck`·`duplicateCheckInput`, 227 검수 화면 `pages/transactions/matches/*`(손대지 않음).

## 다른 레이어 요청

- backend: 없음(응답 필드명은 작업 중인 `GapRecommendationResponse` 레코드와 일치 확인). POST 본문은 항상 `{"force": false|true}`로 보냄.
- docs(`docs/API.md`): 관리자 2개 절에 "관리자 웹은 `NOT_GEOCODED`·`stale`일 때 마운트당 1회 POST, FAILED·503은 자동 재시도 없음"을 적으면 화면 동작과 맞음(담당 레이어에서 판단).
