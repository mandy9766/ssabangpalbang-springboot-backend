# 00 입력 — 수동 등록을 카카오 지도 장소 검색으로 간소화 (S15P31F104-224 후속)

- 요청일: 2026-10-27, 기준: develop `a4755f4` + 진행 중 작업(같은 작업 트리 브랜치 feature/S15P31F104-227-match-key-compare에서 매칭 키 비교·224 목록 연결 열·224 상세 연결 구역을 backend-dev·frontend-dev가 구현 중 — admin/src/pages/apartments/ApartmentListPage·ApartmentDetailPage, admin/src/api/apartments.ts가 바뀔 수 있음. 이 기능 구현은 그 작업 뒤에 이어서 한다)
- 요청자: "spec 써. 키 내가 가져올게" (카카오 JavaScript 키·도메인 등록은 사용자가 준비)

## 요청 원문(대화 요지)
- "수동 등록하는데 좌표를 내가 알 수가 없잖아. 입력할 게 너무 많아. 카카오지도나 네이버지도를 연결해서 그 아파트 이름을 검색해서 딱 그거 누르면 그 아파트 정보가 쫙 입력되고, 수정 가능하게. 지도(검색 결과)를 다시 누르면 수정했어도 그 값이 자동으로 다시 입력되도록. 그렇게 한 다음에 그냥 등록만 할 수 있으면 돼. K-apt 등록만 안 되어 있지 지도에는 있을 거란 말이야."
- "지도랑 지도 검색창이 제일 위에 와야 해(지도 검색창이 제일 위)."
- 결정(대화): **카카오 지도(웹 JavaScript SDK)로 하고 지도 안에서 검색**한다. 검색 결과 아파트를 누르면 입력 칸이 채워진다.

## 확정 동작
1. 등록 화면 맨 위: 지도 검색창(아파트 이름) → 바로 아래 검색 결과 목록 + 카카오 지도.
2. 결과 클릭 → 지도 이동·핀, 자동 채움: 단지명(place_name), 도로명 주소, 지번 주소, 법정동(코드·이름 — SDK 주소 검색 `address.b_code`/`region_3depth_h_name` 등으로), 좌표(핀 위치; 숫자 칸은 숨기고 핀 드래그로 조정), 등록 근거 기본값 "카카오맵: {이름} ({place_url})".
3. 채워진 값은 모두 수정 가능. 다른 결과나 같은 결과를 다시 누르면 수정했어도 그 장소 값으로 다시 덮어쓴다(선택 항목 세대수·준공년월·주차는 장소 정보에 없으므로 건드리지 않음).
4. 선택하는 순간 서버 중복 확인 자동 실행(기존 규칙 유지: DUPLICATE_SUSPECTED 후보 확인 체크, KAPT_LOAD_FAILED 차단, NO_CANDIDATE는 "확정할 수 없어요" 문구). 문제 없으면 [등록]만.
5. 선택 항목(세대수·준공년월·주차 대수)은 접어 둔 "선택 항목"에. 모르는 값은 비워 둔 채 등록 가능.
6. 검색 결과 중 이미 우리 DB에 있는 단지로 보이는 것은 "이미 등록됨" 표시 + 그 단지 링크(가능한 범위에서 — 판단은 스펙).
7. 225 미매칭 화면에서 "새 아파트 등록"으로 진입하면(registerLink: name·address·legalDongCode·dongName·aptSeq·returnTo) 실거래 단지명(+동 이름)으로 검색을 자동 실행. 등록 후 복귀(linkApartmentId) 유지.

## 확인 사실·제약
- 관리자 웹 지도는 현재 Leaflet+OSM(224, `admin/src/components/apartment/CoordinateMap*.tsx`, 상세·이관 등에서도 사용). 앱 지도는 Mapbox. 카카오는 백엔드 REST 키(주소 검색)만 있다. 카카오 지도 JS SDK는 **JavaScript 키**(같은 카카오 앱에 이미 있음, 사용자가 콘솔에서 가져옴)와 **Web 플랫폼 사이트 도메인 등록**(`http://localhost:5174`, 운영 `https://ssabangpalbang.kr`)이 필요하다. JS 키는 브라우저 노출 키(도메인 제한) — Vite env(예: `VITE_KAKAO_MAP_APP_KEY`)로 받고 `.env.example`엔 이름만.
- SDK 로드: `//dapi.kakao.com/v2/maps/sdk.js?appkey=…&libraries=services&autoload=false`. services의 `Places.keywordSearch`, `Geocoder.addressSearch`(b_code). 키 없으면 화면이 깨지지 않게(직접 입력·기존 주소 검색 경로 유지 또는 안내).
- 서버 등록 검증: 등록 시 서버가 주소를 다시 지오코딩해 법정동 일치 검증(APARTMENT_LEGAL_DONG_MISMATCH), 좌표 범위 검증 — 카카오 SDK 값과 서버 카카오 REST 결과가 같은 출처라 일치할 것이나 불일치 시 처리 정의.
- 다른 화면(상세·이관·227·225)의 지도는 이번 범위에서 바꿀지 판단(권장: 등록 화면만 카카오, 나머지는 기존 유지 — 키 없는 환경 대비). 기존 `CoordinateMap` 계약 변경 시 225·227 영향 확인.
- 하네스: admin 규칙(README), 새 테스트 도구 미도입(순수 로직 단위 테스트 + 실제 화면 확인). 백엔드 변경은 필요할 때만(가능하면 없음).
