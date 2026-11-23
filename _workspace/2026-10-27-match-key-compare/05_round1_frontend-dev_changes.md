# 05 round1 frontend-dev: 관리자 웹 후속 수정 4건 (2026-10-27)

브랜치 `feature/S15P31F104-227-match-key-compare`, 기존 미커밋 변경(카카오 지도 등록·백엔드 link-list matchKeys) 위에 이어서 작업. 커밋하지 않음. 담당 `admin/**`만 수정.

## 변경 파일

| 파일 | 내용 |
|---|---|
| `admin/src/api/transactionLinks.ts` | `TransactionLinkApartment.matchKeys?: MatchKeySet \| null` |
| `admin/src/pages/transactions/matches/linkReview.ts` | `listAddressTexts(link)`, `ListAddressText`: 227 목록 주소 두 칸(정제 display·tone·툴팁, 키 없으면 원래 값) |
| `admin/src/pages/transactions/matches/LinkReviewListPage.tsx` | 열 제목 "도로명 주소(원문 → 아파트) · 준공", 두 칸을 `MatchKeyText`로 렌더, 준공은 "1983 → 1983-10" 그대로 |
| `admin/src/pages/transactions/matchKeyCompare.ts` | m1: `compareKey`의 법정동·단지명을 행 조합 판정으로 변경(도로명은 칸 독립 그대로), 파일 머리 설명 갱신 |
| `admin/src/pages/transactions/matchKeyCompare.test.ts` | m1 테스트 5개(아래) |
| `admin/src/pages/transactions/matches/linkReview.test.ts` | `listAddressTexts` 테스트 4개 |
| `admin/src/pages/apartments/placeSearch.ts` | `checksRegistered(item)`(서울·`kind !== 'OTHER'`), `registeredLookupFor(item)` |
| `admin/src/pages/apartments/PlaceSearchPanel.tsx` | 등록 여부 조회 검색어를 `registeredLookupFor(item)`로(조회·태그 모두) |
| `admin/src/pages/apartments/placeSearch.test.ts` | 태그 대상 테스트 3개 + prettier 정리 |
| `admin/README.md` | 로컬 확인 주소 문장: `http://localhost:5174/admin/apartments/new`, 127.0.0.1로는 안 열리거나 카카오 도메인 불일치 |

## Task별 완료

1. 227 목록 도로명 열: 완료. 원문 `sourceSample.matchKeys`와 아파트 `apartment.matchKeys`가 모두 있으면 `compareKey(…, [], 'roadAddress')`로 두 칸 모두 `roadAddress.display`(없으면 raw), key 같으면 초록·다르면 빨강, 툴팁 "원래 값: …". 한쪽이라도 없으면(옛 백엔드) 지금처럼 원문 `roadAddress`·아파트 `address`를 색 없이. 원문 표본이 없으면 기존 `SampleMissing` 그대로.
2. m1: 완료. 법정동·단지명은 아파트 행 또는 같은 흡수 별칭 한 행이 두 칸 모두 원문과 같을 때만 그 행 값으로 same(별칭이면 툴팁에 별칭 안내). 그런 행이 없으면 아파트 행과만 칸별 비교(별칭 안 봄). 원문 법정동·단지명 key 중 하나라도 null이면 조합 일치 없음. 도로명은 행 또는 아무 별칭 도로명 key 일치(기존과 같음). 테스트: 리뷰 예시(아파트 (L,M)+별칭 (L2,N), 원문 (L,N) → 단지명 빨강, 결과 "도로명 주소도, 법정동·단지명도 달라요"), 별칭 (L,N) 조합 일치 → 두 칸 초록·별칭 안내, 아파트 행 우선, 원문 법정동 key null, 도로명 칸 독립.
3. 카카오 결과 태그: 완료. `classifyPlace` 분류(APARTMENT·RESIDENTIAL)이면서 서울인 결과만 목록 API 조회 → "이미 등록됨"·"같은 주소 단지 있음" 태그와 기존 단지 링크·[이 단지 쓰기]도 그 결과에만 나옴. OTHER(출입구·관리사무소·중개업소·의원 등)는 조회 자체를 하지 않음.
4. README: 완료(기존 README는 이미 localhost 주소였고 127.0.0.1은 경고 문장에만 있어, 로컬 확인 주소를 localhost 전체 경로로 명시하고 127.0.0.1로는 안 열린다는 내용으로 바꿈).

## 검증

- `npm run typecheck` 통과
- `npm test` 33 files / 455 tests 통과
- `npm run build` 성공(기존 청크 크기 경고만)
- 변경 파일 10개 `prettier --check` 통과
- 화면 미확인(백엔드 재시작 전이라 목록의 `apartment.matchKeys`가 아직 안 내려옴. dev 서버·백엔드는 건드리지 않음)

## 스펙과 다르게 한 결정 / 남은 이슈

- 227 목록에는 흡수 별칭 정보가 없어 도로명 색은 아파트 행 key만 본다. 별칭 도로명으로 연결된 행은 목록에선 빨강, 상세에선 초록일 수 있음(로컬 별칭 0건).
- 원문 표본이 없는 행은 아파트 칸도 원래 주소(색 없음)로 보여 준다("키 없으면 원래 값" 규칙을 칸 짝 단위로 적용).
- 스펙 `docs/review/spec-admin-match-key-compare.md` 35행 색 규칙("흡수 별칭 중 같은 필드 키")은 m1 반영으로 법정동·단지명이 행 조합 판정으로 바뀌었음. 스펙 문장 갱신은 담당 밖이라 오케스트레이터/spec-planner에 요청.
- 장소 분류는 카카오 `category_name` 기준이라, 관리사무소 등이 카카오에서 "… > 아파트" 하위 분류로 오면 APARTMENT로 분류돼 태그가 붙는다. 로컬 REST 키가 없어 실제 카테고리 문자열은 확인하지 못함(테스트는 추정 카테고리 문자열 사용). 화면 확인 때 확인 필요.
- 옛 스펙 `docs/review/spec-admin-transaction-link-review-web.md`에 옛 열 제목이 남아 있음(담당 밖, 기록용 문서).
