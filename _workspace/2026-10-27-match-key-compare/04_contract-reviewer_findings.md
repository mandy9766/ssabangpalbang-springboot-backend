# 04 contract-reviewer — 매칭 기준 값 비교 + 연결 실거래 (커밋 7a23a7a, 오케스트레이터가 반환 본문 요약 저장)

결과: BLOCKER 0 / MAJOR 0 / MINOR 2. AC 1~10·12 충족, AC 11(해시 스크롤)은 코드로만 확인.

## MINOR
- **m1** 흡수 별칭이 있으면 225 후보 카드가 매처와 다른 결론 — `matchKeyCompare.ts` `compareKey`가 별칭을 칸마다 따로 비교. 매처 name 키는 한 행의 `legalDong|nameKey` 조합. 아파트 행 (L, M) + ABSORBED 별칭 (L2, N), 원문 (L, N)이면 화면은 법정동·단지명 모두 초록 "법정동·단지명이 같아요", 서버는 sameNameApartmentIds=[]·미매칭. 스펙 색 규칙을 그대로 따른 스펙 수준 한계(로컬 별칭 0건). 담당 frontend-dev(스펙 재협의 시 spec-planner).
- **m2** 스펙에 없는 문구 2개: `MATCH_KEY_COPY.colorNote`(227·225 렌더), `VERDICT_COPY.otherMatched`. 금지어 없음. 승인 또는 삭제.

## 범위 밖
- 225 판정 대표 원문이 aptDong을 고려하지 않음(동 규칙만 있는 경우 판정과 재처리 결과 차이) — 스펙 대표 선택 규칙대로.
- 225 묶음 목록 요청마다 스냅샷 1회 로드 — Deferred(시군구 범위 로더).
- API.md 목록 예시 데이터 짝(개포 MANUAL ↔ 압구정 aptSeq) 부자연스러움 — 형식은 맞음.

## 확인(문제 없음)
키 계산 = 매처와 같은 함수·순서(triedKeys 대조 테스트), 필드·nullable·API.md·프론트 타입 일치, 224 목록 묶음 쿼리 1회·정렬 불변·SQL 수 테스트, 227 apartmentId 필터 검증·바인딩 순서, 225 verdict = 매처 재실행·스냅샷 memoize, 화면 색은 key 비교만·툴팁·결과 줄 스펙 문자열·구 백엔드 호환, 금지 문구·비밀값·마이그레이션 없음.
