# 05 round1 — 사용자 추가 요청 (2026-11-06, 로컬 화면 확인 후)

관리자 웹(`admin/`)만 수정. 백엔드·API 계약 변경 없음.

## 1. 추천 표: 근거 열 삭제, 거리만 초록 박스

- "근거" 열을 없앤다(근거 태그 전부 표시 안 함: 거리 추천·준공 차·거리 같음·동 번호·연결 수·매처 후보·지운 연결).
- "거리" 열 값은 근거 태그와 같은 초록 박스(`ToneTag tone="success"`)로 `66m` 표시. 거리 추천이 아닌 행(검색으로 고름·방금 등록)은 `—`.
- 같은 거리면 같은 숫자가 나오는 것으로 충분(동률 표시 따로 없음, 사용자 결정).

## 2. 지도: 항상 표시 + 여러 마커 + 선택 단지 중심

- 미매칭 묶음 작업 화면의 추천 표 아래에 지도를 **항상** 보여 준다(지금은 대상 선택 시에만).
- 마커: 실거래 대표 위치(추천 응답 `geocode.latitude/longitude`, 다른 색·"실거래 위치"), 추천 단지(응답 `candidates[].latitude/longitude`, 순위 번호 + 단지명·거리 라벨),
  검색으로 고른/방금 등록한 단지(상세 좌표가 있으면).
- 처음에는 대표 위치와 후보가 모두 보이게 범위를 맞추고, "이 단지로"로 대상을 고르면 그 단지를 중심으로 이동·강조.
- 좌표가 완전히 같은 단지(등촌 7·8단지)는 마커 하나에 이름을 함께("등촌8단지주공아파트 · 등촌주공7단지").
- 추천 응답이 없거나(NOT_GEOCODED 등) 좌표가 하나도 없으면 지도 대신 기존처럼 안내만.

## 3. 실거래 관리자 화면 지도를 카카오 지도로

- 범위: `admin/src/pages/transactions/` 아래 지도만 — 미매칭 `unmatched/CandidateComparePanel.tsx`, 매칭 검수 `matches/LinkComparePanel.tsx`.
- **건드리지 말 것**: `pages/apartments/*`(ApartmentDetailPage, ManualApartmentForm, KakaoPlaceMap 등), 공용 `components/apartment/CoordinateMap*.tsx`,
  `components/apartment/kakao/*`(로더·타입은 import 해서 재사용만, 수정 금지). 다른 사람 관할.
- 카카오 지도는 기존 `kakaoMapsLoader`와 `VITE_KAKAO_MAP_APP_KEY`(JavaScript 키)를 쓴다. 키가 없거나 로드 실패면 기존 Leaflet `CoordinateMap`(읽기 전용)으로 대체해 화면이 깨지지 않게.
- 새 지도 컴포넌트는 `pages/transactions/` 아래 공용 위치(예: `pages/transactions/TransactionKakaoMap.tsx`)에 둔다.

## 4. 추가 요청 (같은 날, 스크린샷 확인 후)

- 추천 표 위 문장 전부 삭제: "거리 추천: 대표 주소 위치에서 …" 설명, "대표 주소(지번): … · n건 중 n건" 줄, "(참고) 카카오 건물명: …" 줄.
- "주소로 다시 찾기"(force) 버튼 삭제. (FAILED일 때 "다시 시도" 버튼은 지오코딩 실패 복구용이라 유지)
- 가로 스크롤 제거: 현재 아파트·추천 아파트 두 표가 화면 너비 안에 들어오게 배치(최소 너비 1320 등 강제 너비 제거, 열 너비 재조정, 주소는 줄바꿈 허용).
- "출처" 열 삭제(현재 아파트 행의 "국토부", 추천 행의 "K-apt"·"수동" 모두).

## 5. 추가 요청 — 아파트 기준정보 지도도 카카오로 (2026-11-06, 사용자가 범위 확장 승인)

- 대상: `admin/src/pages/apartments/ApartmentDetailPage.tsx`(읽기 전용 지도), `ManualApartmentForm.tsx`(편집 지도: 클릭·드래그로 좌표 지정, onChange).
- 카카오 지도로 바꾸되 기존 동작 유지: 상세는 읽기 전용 마커, 수동 등록은 지도 클릭·마커 드래그로 위도·경도 갱신(기존 CoordinateMap의 onChange 계약 그대로).
- 키 없음·로드 실패 시 기존 Leaflet `CoordinateMap`으로 대체(실거래 화면과 같은 정책).
- `KakaoPlaceMap`(장소 검색) 등 기존 카카오 기능 동작은 바꾸지 않는다.
