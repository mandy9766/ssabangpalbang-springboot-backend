# 05 round1 frontend-dev 변경 기록 — 관리자 웹 추천 표·지도 정리(요청 1~4)

- 대상: `admin/`만 수정했다. `frontend/`, 백엔드, API 계약은 바꾸지 않았다.
- 기준: `05_round1_input_request.md` 1~4절(4절은 작업 중 coordinator 메시지로 받은 추가 요청), 스펙 Contracts의 추천 응답 필드(`geocode.latitude/longitude`, `candidates[].latitude/longitude/distanceMeters/rank/name`).
- 브랜치 `feature/geo-candidate-recommend`. 커밋·푸시는 하지 않았다. 로컬 dev 서버(5174)·백엔드(8080)는 건드리지 않았다(HMR로 반영).
- 금지 경로(`pages/apartments/*`, `components/apartment/CoordinateMap*.tsx`, `components/apartment/kakao/*`)는 수정하지 않았다. 카카오 쪽은 `useKakaoMaps`(로더·`VITE_KAKAO_MAP_APP_KEY`)와 `kakaoTypes`를 import만 했고, 대체 지도는 `CoordinateMap`을 import만 했다.

## 변경 파일

| 파일 | 상태 | 내용 |
|---|---|---|
| `admin/src/pages/transactions/transactionMap.ts` | 신규 | 지도 순수 로직(SDK import 없음). `isValidPosition`, `positionKey`(소수 7자리), `groupMapPoints`(같은 좌표의 단지를 마커 하나로 묶음: 순서 번호 "1·2", 이름 " · ", 둘째 줄은 중복 없이 이어 붙임. 실거래 위치는 단지와 묶지 않음. 고른 단지가 들어 있는 마커를 강조), `boundsOf`, `mapViewOf`(강조→focus / 2곳 이상→fit / 1곳→single / 없음→default), `mapViewKey`(같은 화면이면 같은 키라 지도를 다시 맞추지 않음), `fallbackPosition`(대체 지도 위치: 강조 → 실거래 위치 → 첫 마커), `singlePointMarkers`(검수 화면용 라벨 없는 점 하나) |
| `admin/src/pages/transactions/transactionMap.test.ts` | 신규 | 위 함수 테스트 13개(등촌 7·8단지 같은 좌표 묶기, 부동소수 오차, 실거래 위치 미병합, 강조, 범위, 화면 키, 대체 위치, 점 마커) |
| `admin/src/pages/transactions/TransactionKakaoMap.tsx` | 신규 | 읽기 전용 카카오 지도. `useKakaoMaps()` 재사용. 마커는 `CustomOverlay`(말풍선: 순서 번호 배지 + 이름, 둘째 줄 거리·출처 + 꼬리 + 점). 글자는 `textContent`로만 넣는다. 색: 실거래 위치 `BRAND.warning`(주황), 거리 추천 `BRAND.primary`(초록), 검색·등록 `BRAND.info`(파랑). 강조 마커는 연초록 배경·굵은 테두리·zIndex 최상위. 라벨 없는 마커는 기존 Leaflet 점과 같은 22px 점. 확대·축소 버튼(ZoomControl). `ResizeObserver`로 relayout. 화면 이동은 `mapViewKey`가 바뀔 때만. `kakaoTypes`에 없는 `CustomOverlay`·`ZoomControl`·`addControl`은 이 파일 안에서만 최소 타입으로 선언(공용 타입 미수정). `CustomOverlay`가 없으면 기본 Marker + title로 대체 |
| `admin/src/pages/transactions/unmatched/gapMap.ts` | 신규 | `gapMapMarkers({geocode, entries, pickedDetail, targetId})`: 실거래 위치(응답 `geocode`, "실거래 위치") + 거리 추천 행(응답 `candidates[].latitude/longitude`, 표 순서 번호·`name`·`distanceTag(distanceMeters)`) + 검색으로 고름·방금 등록 행(단지 상세 좌표가 있을 때만, 둘째 줄은 `CANDIDATE_ORIGIN_LABELS`) → `groupMapPoints` |
| `admin/src/pages/transactions/unmatched/gapMap.test.ts` | 신규 | 테스트 5개(실거래 위치 + 후보 번호·이름·거리, 등촌8단지주공아파트 · 등촌주공7단지 한 마커 + 강조, 검색 단지 좌표 있을 때만, 좌표 0개 → 빈 목록, 이름 없으면 `#id`) |
| `admin/src/pages/transactions/unmatched/CandidateComparePanel.tsx` | 수정 | 요청 1~4 반영(아래). 지도는 항상 `TransactionKakaoMap`(높이 360), 마커가 0개면 그리지 않음 |
| `admin/src/pages/transactions/matches/LinkComparePanel.tsx` | 수정 | 후보 카드 지도를 `CoordinateMap`에서 `TransactionKakaoMap markers={singlePointMarkers(lat,lng)} height={200}`로 바꿨다. 표시 조건(카드마다 항상)·마커(라벨 없는 초록 점 하나)·좌표 없을 때(서울 기본 화면, 마커 없음)는 그대로 |
| `admin/src/pages/transactions/unmatched/recommendation.ts` | 수정 | 안 쓰게 된 `evidenceTags`·`EvidenceKey`·`EvidenceTag`·`BUILD_YEAR_WARNING_DIFF`·`representativeText`·`buildingNameText`·`canForceRefresh`를 삭제했다. 상태 안내·보조 안내·자동 지오코딩 판단은 그대로 |
| `admin/src/pages/transactions/unmatched/copy.ts` | 수정 | 삭제: `COMPARE_COPY.evidenceColumn`·`sourceTag`, `RECOMMEND_COPY.caption`·`forceRefresh`·`noRepresentative`·`tied`·`matcherCandidate`·`removedRule`, `representativeAddressCopy`, `kakaoBuildingNameCopy`, `dongSeriesTag`, `buildYearDiffTag`, `linkedCountTag`. 추가: `MAP_COPY.origin = '실거래 위치'`. 변경: `RECOMMEND_COPY.stale`이 지운 버튼을 가리키지 않게 "…이 화면을 다시 열면 지금 원문 기준으로 다시 찾아요."로 고쳤다(stale이면 마운트할 때 자동 POST를 1회 하므로 사실과 맞음). `distanceTag`는 거리 열·지도에서 계속 쓴다 |
| `admin/src/pages/transactions/unmatched/labels.ts` | 수정 | `ADDRESS_KIND_LABELS`를 삭제했다(대표 주소 줄 전용). `CANDIDATE_ORIGIN_LABELS`는 지도 마커 둘째 줄에서 쓰므로 남겼다 |
| `admin/src/pages/transactions/unmatched/useGapRecommendation.ts` | 수정 | `GapRecommendationApi.forceRefresh`를 삭제했다. `retry`(force=false)·`reload`는 유지. `refreshGapRecommendations(queryClient, aptSeq, force)`의 force 인자와 API 함수 `geocodeGapRecommendations({force})`는 계약 그대로 둠(테스트도 씀) |
| `admin/src/pages/transactions/unmatched/groupSummary.ts` | 수정 | 주석만 고침(근거 태그 언급 정리) |
| `admin/src/pages/transactions/unmatched/recommendation.test.ts` | 수정 | "근거 태그"(5개)·"대표 주소 줄"(4개) describe와 `canForceRefresh` 단언을 삭제했다. stale 문구 기대값을 바꿨다 |
| `admin/src/pages/transactions/unmatched/copy.test.ts` | 수정 | 금지어 검사 대상에서 지운 근거 태그·대표 주소 줄·건물명을 빼고, `distanceTag(1420)`·`MAP_COPY.origin`을 넣었다. 금지 패턴 8개 검사, `%` 없음 검사, 문구 120개 초과 검사는 그대로 통과 |

## 요청별 처리

### 1. 근거 열 삭제, 거리만 초록 박스
- `COLUMNS`에서 "근거" 열을 지우고 `EvidenceCell` 컴포넌트도 삭제했다(출처 태그 "거리 추천"·"검색으로 고름"·"방금 등록"과 근거 태그 모두 표시하지 않음).
- "거리" 열: 거리 추천 행은 `<ToneTag tone="success">66m</ToneTag>`, 그 밖의 행(검색·등록, 현재 아파트 행)은 `—`(`EMPTY_LABEL`). 동률 표시는 따로 없다.

### 2. 지도 항상 표시 + 여러 마커 + 선택 단지 중심
- 추천 표 아래에 `TransactionKakaoMap`을 항상 둔다. 이전에는 대상을 골랐을 때만 보였다. 마커가 0개(추천 응답 없음·NOT_GEOCODED·좌표 없음이고 고른 단지 좌표도 없음)면 지도를 그리지 않고 표 위 상태 안내만 남는다.
- 마커 종류: 실거래 위치(주황, "실거래 위치"), 거리 추천(초록, 표 순서 번호 + 단지명, 둘째 줄 거리), 검색으로 고름·방금 등록(파랑, 상세 좌표가 있을 때만, 둘째 줄 출처).
- 순서 번호는 표의 "순서" 열(행 번호)과 같다. 거리 추천 행이 앞에 rank 순으로 오므로 거리 추천은 rank와 같다.
- 처음 화면은 모든 마커가 보이게 `setBounds`(라벨이 잘리지 않게 위 90px 여백, 레벨 2 미만으로는 확대하지 않음). "이 단지로"로 대상을 고르면 그 마커를 강조하고 레벨 3에서 그 위치를 중심으로 둔다. 검색으로 고른 단지도 대상이 되므로 같은 방식으로 이동한다.
- 좌표가 같은 단지는 마커 하나로 묶는다. 예: "1·2 등촌8단지주공아파트 · 등촌주공7단지 / 66m". 묶인 단지 중 하나만 대상이어도 그 마커를 강조한다.
- 지도를 다시 맞추는 시점은 `mapViewKey`가 바뀔 때뿐이다(마커 구성이나 대상이 바뀔 때). 리렌더나 상세 조회 완료만으로는 사용자가 옮긴 지도를 되돌리지 않는다. 다만 검색 단지 상세가 늦게 와서 마커가 추가되면 범위가 바뀌므로 다시 맞춘다.

### 3. 실거래 화면 지도를 카카오로
- 미매칭 `CandidateComparePanel`과 매칭 검수 `LinkComparePanel` 두 곳이다. 둘 다 새 공용 컴포넌트 `pages/transactions/TransactionKakaoMap.tsx`를 쓴다.
- 검수 화면은 엔진만 바꿨다. 카드마다 항상 지도를 표시하고, 좌표가 있으면 라벨 없는 초록 점 하나, 좌표가 없으면 서울 기본 화면에 마커를 두지 않는다. 높이 200도 그대로다.

### 4. 추가 요청(작업 중 받음)
- 표 위 문장 3개를 삭제했다: 거리 추천 설명(`RECOMMEND_COPY.caption`), 대표 주소 줄(`representativeText`), 카카오 건물명 줄(`buildingNameText`). 표 위에는 상태 안내(스피너·Alert)와 보조 안내(잘린 동률 수·낡은 캐시), 거리 추천 0개일 때 검색 안내만 남는다.
- "주소로 다시 찾기"(force) 버튼을 삭제했다. FAILED·503의 "다시 시도"(force=false)와 조회 실패의 "다시 불러오기"는 유지한다.
- 가로 스크롤을 없앴다. `COMPARE_TABLE_MIN_WIDTH`(1320)와 `scroll={{x}}`를 지우고 `tableLayout="fixed"`는 유지했다. 열 너비는 순서 64, 단지명·도로명 주소 자동(남은 너비를 나눠 씀), 법정동 150, 준공연도 88, 세대수 76, 거리 92, 버튼 112다. 단지명·주소·법정동 셀은 `wordBreak: keep-all` + `overflowWrap: anywhere`로 줄바꿈된다. 두 표가 같은 `COLUMNS`를 써서 열 정렬이 맞는다.
- "출처" 열을 삭제했다. 현재 행의 "국토부" 태그(`COMPARE_COPY.sourceTag`), 추천 행의 K-apt·수동 태그(`SourceCell`·`KNOWN_SOURCES`·`ApartmentSourceTag` import)를 모두 지웠다.

## 대체 동작(카카오 키 없음·로드 실패)

| 상태 | 화면 |
|---|---|
| 로딩 중 | 지도 높이만큼 `Skeleton.Node` |
| `no-key`(`VITE_KAKAO_MAP_APP_KEY` 비어 있음, 스크립트 요청 없음) | Leaflet `CoordinateMap readOnly`. 위치는 `fallbackPosition`: 강조(고른 대상) → 실거래 위치 → 첫 마커. 마커가 2개 이상이면 "카카오 지도를 불러오지 못해 한 위치만 보여요." 회색 안내 |
| `failed`(스크립트 오류·타임아웃·SDK 없음) | 위와 같고 링크 버튼 "카카오 지도 다시 불러오기"(`useKakaoMaps().retry`)를 더 둔다 |
| 검수 화면(마커 0~1개) | 대체 시 이전과 똑같은 `CoordinateMap`(안내 문구 없음, 실패일 때만 다시 불러오기 링크) |

## 정리 여부(grep 확인)

`grep -rn` 대상은 `admin/src` 전체다.

| 대상 | 사용처(정리 전) | 처리 |
|---|---|---|
| `EvidenceCell`, `SourceCell`, `KNOWN_SOURCES`, `COMPARE_TABLE_MIN_WIDTH` | 패널 안 | 삭제 |
| `evidenceTags`·`EvidenceTag`·`EvidenceKey`·`BUILD_YEAR_WARNING_DIFF` | 패널(EvidenceCell) + `recommendation.test.ts`·`copy.test.ts` | 운영 코드 사용처가 없어져 함수와 테스트를 함께 삭제 |
| `representativeText`·`buildingNameText`·`canForceRefresh` | 패널 + 테스트 | 삭제(테스트도) |
| `representativeAddressCopy`·`kakaoBuildingNameCopy`·`dongSeriesTag`·`buildYearDiffTag`·`linkedCountTag`, `RECOMMEND_COPY.caption/forceRefresh/noRepresentative/tied/matcherCandidate/removedRule`, `COMPARE_COPY.evidenceColumn/sourceTag` | `recommendation.ts`·패널·`copy.test.ts`만 | 삭제 |
| `ADDRESS_KIND_LABELS` | `recommendation.ts`(representativeText)만 | 삭제 |
| `GapRecommendationApi.forceRefresh` | 패널만 | 삭제 |
| `distanceTag` | 거리 열·지도 | 유지 |
| `CANDIDATE_ORIGIN_LABELS` | 원래 EvidenceCell | 유지, 지도 마커 둘째 줄로 사용처를 옮김 |
| `pages/apartments/copy.ts`의 `retryByAddress: '주소로 다시 찾기'` | 다른 사람 관할 등록 화면 | 손대지 않음(이름만 같은 다른 문구) |
| API 타입 `GapRecommendationCandidate`의 근거 필드(`distanceTied`·`dongSeriesMatchCount`·`matcherCandidate`·`removedRule` 등), `GapRecommendationRepresentative`, `geocode.buildingName`, `geocodeGapRecommendations({force})` | `api/transactionGaps.ts`·fixtures | 유지(서버 계약. 화면에서 안 쓸 뿐이다) |
| `testFixtures.makeGeoCandidate`·`makeRecommendation` | `groupSummary.test.ts`·`gapMap.test.ts`·`recommendation.test.ts`·`copy.test.ts` | 유지 |

## 실행 명령·결과

- `cd admin && npm run typecheck`: 통과(오류 0, `tsc --noEmit` 두 설정 모두)
- `cd admin && npm run test`: **49 files / 584 tests 모두 통과**. 이전 47/576에서 새 파일 2개(+18 tests)가 늘고 삭제한 근거·대표 주소 테스트(−10)가 빠졌다. `src/pages/transactions`만 보면 18 files / 329 tests, `unmatched`만 보면 9 files / 123 tests다.
- `cd admin && npx vite build`: 성공(built in 14.6s). 기존 500kB chunk 크기 경고만 있다.
- `npx prettier --check "src/pages/transactions/**/*.{ts,tsx}"`: 모두 통과
- lint: admin에 `lint` 스크립트·ESLint가 없다(이전 기록과 같음).
- dev 서버(5174) 모듈 변환 확인: `TransactionKakaoMap.tsx`·`CandidateComparePanel.tsx`·`LinkComparePanel.tsx`를 요청하면 모두 200이 온다(컴파일 오류 없음). 서버는 재시작하지 않았다.

## 미확인 항목

- **브라우저 화면은 확인하지 않았다**(스크린샷 도구를 쓰지 않음). 다음은 화면에서 확인해야 한다.
  - 카카오 `CustomOverlay` 말풍선 위치(점 중심이 좌표에 오게 `translateY(7px)`), 강조 스타일, 마커가 몰렸을 때 라벨 겹침
  - `setBounds` 여백(위 90px)으로 위쪽 마커 라벨이 잘리지 않는지
  - 1280px 안팎 화면에서 두 표가 가로 스크롤 없이 들어가는지, 단지명·주소 줄바꿈 모양
  - 11500-54(등촌 1·2단지)와 등촌 7·8단지 같은 좌표 묶음 실제 표시, "이 단지로" 뒤 중심 이동
  - 키를 비웠을 때 Leaflet 대체와 안내 문구, 검수 화면 카드 지도(카드 여러 개면 카카오 지도가 여러 개 뜸)
- 카카오 지도 휠 확대는 SDK 기본값(켜짐)을 따른다. 페이지 스크롤 중 지도 위에서 휠을 굴리면 지도가 확대된다. 등록 화면 `KakaoPlaceMap`과 같은 동작이다. 이전 Leaflet 읽기 전용 지도는 휠 확대가 꺼져 있었으므로, 불편하면 `setZoomable(false)` 여부를 결정해야 한다.
- 컴포넌트 렌더 테스트는 없다(admin에 React 렌더 테스트 도구가 없음). 마커 만들기·묶기·범위·화면 결정은 순수 함수 테스트로 대신했다.

## 스펙과 다르거나 해석한 부분

1. 마커 순서 번호는 서버 `rank`가 아니라 표의 "순서" 열(행 번호)을 쓴다. 표와 지도가 같은 번호를 보이게 하려는 것이고, 거리 추천 행에서는 두 값이 같다.
2. 실거래 위치는 단지와 좌표가 같아도 따로 그린다(색이 달라야 해서).
3. 지도에 단지 마커가 하나도 없어도 실거래 위치만 있으면 지도를 보인다(NONE_WITHIN_RADIUS 등). "좌표가 하나도 없으면 안내만" 조건을 그대로 따른 것이다.
4. 마커를 눌러 대상을 고르는 기능은 넣지 않았다(요청에 없음). 대상 고르기는 표의 "이 단지로"·검색으로만 한다.
5. stale 보조 안내 문구가 지운 "주소로 다시 찾기" 버튼을 가리켜서, 실제 동작(다시 열면 자동으로 다시 찾음)에 맞게 바꿨다.

## 다른 레이어 요청

- 없음. 백엔드 응답·API 계약은 바꾸지 않았다.
