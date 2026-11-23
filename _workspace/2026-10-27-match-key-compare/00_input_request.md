# 00 입력 — 매칭 기준 값 비교 표시(초록/빨강) — S15P31F104-227·225 후속

- 요청일: 2026-10-27, 기준 커밋 develop `a4755f4` (224·225·227 화면, 226·207 BE, K-apt V5 수정 머지됨)
- 브랜치: `feature/S15P31F104-227-match-key-compare` (원래 저장소 작업 트리)
- 요청자 지시: "스펙 쓰고 쭉 그거대로 구현까지" (스펙 승인 게이트 생략 승인, 단 새 결정이 필요하면 멈추고 질문)

## 요청 원문 요지
- "아파트 쪽에서 어떤 기준으로 어떻게 비교해서 이렇게 매칭했습니다! 이거랑 미매칭일 때도 비교 기준이 원래 이런데 이래서 매칭 안 돼 있음! 이게 잘 보이도록."
- 매칭 기준은 도로명 주소 + 법정동 + 단지명(정제한 후). 각 값이 실거래와 우리 아파트에서 어떻게 돼 있는지 나란히 보여 주고, **같으면 값 글자를 초록, 다르면 빨강**으로 칠한다(별도 아이콘·칸 없이 글자색).
- 비교는 매처와 같은 정제 규칙의 값으로 해야 한다(원래 값끼리 비교하면 "서울특별시 강남구" vs "서울 강남구"처럼 같은데 빨강이 됨). 그래서 **백엔드가 정제 값을 응답에 내려 주고**, 화면은 정제 값의 문자열 동일 여부로 색을 정한다. 화면에 보여 주는 글자는 정제 값(원래 값은 마우스 오버로).

## 오케스트레이터 확인 사실
- 매처 `backend/.../batch/matching/ApartmentMatcher.java`(match-v2): 순서 수동 규칙(aptSeq|aptDong → aptSeq|"") → 도로명 키(`ApartmentMatchSnapshot.roadKey(sggCd, RoadAddressKey.fromParts(roadNm, bonbun, bubun))`) → 법정동+단지명 키(`ApartmentNameKey.of(aptNm, umdNm)`, 스냅샷은 법정동코드 기준 name key) → 같은 법정동 부분일치(보류 REVIEW_REQUIRED). 후보 여러 개면 정규화 단지명 같은 후보만 남기고 그래도 여럿이면 AMBIGUOUS_MATCH. 결과 `match_method`(MANUAL_RULE/ROAD_ADDRESS/NAME/NAME_PARTIAL 레거시)만 거래에 저장된다.
- 미매칭 결손 `ingest_gap.reason_detail`에 `keys=[rule=11680-499|, road=11680|언주로|320|0, name=1168010100|상지리츠빌, partial=…]` 형태로 매처가 시도한 정제 키가 남고, 207 API가 `triedKeys`로 내려 준다(docs/API.md 37835행 근처).
- 아파트 쪽 정제 키는 API로 노출되지 않는다(`ApartmentMatchSnapshot`/`ApartmentMatchSnapshotLoader`가 apartment.address·name·legal_dong_code 등으로 계산).
- 관련 화면: 227 연결 상세 비교(`admin/src/pages/transactions/matches/LinkComparePanel.tsx` 등, 원문·현재 연결 아파트·같은 주소 후보), 225 작업 화면 후보 비교(`admin/src/pages/transactions/unmatched/CandidateComparePanel.tsx` 등).
- 로컬 데이터: 강남구 새 적재 거래 383건(ROAD_ADDRESS 376·NAME 7), 미매칭 55건(APARTMENT_NOT_FOUND 48·REVIEW_REQUIRED 7), 아파트 233개. 로컬 백엔드(8080, develop)·관리자 웹(5174)이 떠 있다.
- 하네스 결정 승계: 관리자 웹은 admin/ 규칙(README), 새 테스트 도구 미도입, 백엔드는 ssbp-backend 규칙.
