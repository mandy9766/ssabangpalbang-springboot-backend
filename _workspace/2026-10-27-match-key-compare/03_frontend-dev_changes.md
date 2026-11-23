# 03 frontend-dev 변경 — 매칭 기준 값 비교 + 224 연결 실거래

스펙: `docs/review/spec-admin-match-key-compare.md` [frontend] Tasks. 담당 경로 `admin/**`만 수정(backend/·docs/API.md 손대지 않음). 커밋 없음.

## 변경 파일

수정
- `admin/src/api/apartments.ts` — `MatchKeyValue`·`MatchKeySet` 타입, `AdminApartmentDetail.matchKeys?`, `KaptAlias.matchKeys?`, `AdminApartmentListItem.linkedTransactionCount?`/`linkedAptSeqCount?`/`linkedAptSeqs?`
- `admin/src/api/transactionLinks.ts` — `TransactionLinkSourceSample.matchKeys?`, `TransactionLinkFilter.apartmentId?`(쿼리 `apartmentId` 전달)
- `admin/src/api/transactionGaps.ts` — `MatchVerdict`·`MatchKeyCompare` 타입, `TransactionGapGroup.matchKeyCompare?`
- `admin/src/pages/transactions/matches/linkReview.ts` — `compareRowsForCurrent(link, currentDetail?)`, `compareRowsForCandidate`: 키 3행은 `compareKey` 결과(텍스트·`keyTone`·툴팁), 라벨 `도로명 주소`, 주소·법정동 `differs` 제거(건축연도 행 BUILD_YEAR_GAP만). `CompareRowData`는 matchKeyCompare.ts 공용 타입 재수출
- `admin/src/pages/transactions/matches/linkReview.test.ts` — 강조 테스트를 새 규칙으로 교체, 11680-380 ↔ #159 색 테스트, 후보 색 테스트
- `admin/src/pages/transactions/matches/LinkComparePanel.tsx` — 현재 아파트 상세 항상 조회(`enabled` 제거), 키 행 `MatchKeyText`, 색 안내(원문 matchKeys 있을 때), 현재 비교 카드 아래 결과 줄, 후보 카드마다 결과 줄
- `admin/src/pages/transactions/matches/RelinkTargetFields.tsx` — 같은 `compareRowsForCandidate` 행을 `toCompareCardRows`로 그림(아래 "스펙과 다르게 한 결정" 참고)
- `admin/src/pages/transactions/unmatched/labels.ts` — `CandidateOrigin` `SAME_KEY`("같은 값 아파트")
- `admin/src/pages/transactions/unmatched/groupSummary.ts` — `collectCandidates` 순서 MATCHER → SAME_KEY(sameRoad → sameName) → STORED → DUPLICATE → SEARCH → REGISTERED, `candidateCompareRows` 키 3행(원문 `matchKeyCompare.source` ↔ `detail.matchKeys` + `detail.kaptAliases`), 키 행 `differs` 제거
- `admin/src/pages/transactions/unmatched/groupSummary.test.ts` — ADDRESS_MISMATCH 강조 테스트 교체, SAME_KEY 순서·옛 백엔드·키 행 색 테스트
- `admin/src/pages/transactions/unmatched/testFixtures.ts` — `makeKeySet`, `HANYANG_SOURCE_KEYS`/`HANYANG_APARTMENT_KEYS`(I/O 227), `SANGJI_SOURCE_KEYS`, `makeMatchKeyCompare`(I/O 225)
- `admin/src/pages/transactions/unmatched/copy.ts` — `COMPARE_COPY.candidateNote`를 "배경 강조는 … 건축연도 경고 행에만"으로(주소 행 강조 문구 제거)
- `admin/src/pages/transactions/unmatched/CandidateComparePanel.tsx` — 맨 위 판정 줄 + 캡션 + 변형 안내, 색 안내, 후보 0개일 때 원문 기준 값 카드(왼쪽 빨강, 오른쪽 "같은 값의 아파트 없음" muted), 카드별 결과 줄, SAME_KEY 태그 info 톤
- `admin/src/pages/apartments/ApartmentListPage.tsx` — "세대수" 뒤 "연결 실거래" 열(셀 링크 `/apartments/{id}#linked-transactions`, 0건 "없음" muted, 필드 없으면 "—" muted 링크 없음)
- `admin/src/pages/apartments/ApartmentDetailPage.tsx` — 별칭 카드 뒤·병합 이력 앞에 `LinkedTransactionsSection`
- `admin/README.md` — 224 화면 표·목록/상세 연결 실거래, 227 규칙에 매칭 기준 값 비교 한 항목

신규
- `admin/src/pages/transactions/matchKeyCompare.ts` — `KeyField`, `compareKey`, `compareKeys`, `keyRow`, `linkResultLines`, `candidateResultLine`, `verdictLine`, `sourceVariantNote`, `sourceKeyCells`, 문구(Contracts 그대로), 공용 `CompareRowData`
- `admin/src/pages/transactions/matchKeyCompare.test.ts` — I/O 매트릭스 227·225 값으로 42개(별칭 same, raw 같아도 key 다르면 빨강, 원문 key null, 아파트 주소 비도로명, verdict 전 분기, 금지어)
- `admin/src/components/MatchKeyText.tsx` — tone → `BRAND.primary`/`BRAND.error` 글자색 span + antd `Tooltip`(pre-line 줄바꿈), `toCompareCardRows` 매핑
- `admin/src/pages/apartments/linkedTransactions.ts`, `.test.ts` — `linkedTransactionsText`, `linkedState`, `linkedSectionUrl`, `linkedResponseState`, `LINKED_COPY`
- `admin/src/pages/apartments/LinkedTransactionsSection.tsx` — `useQuery(transactionLinkKeys.list({ apartmentId, page, size: 20 }))`, 열 aptSeq / 연결 동(`scopeLabel`) / 원문 단지명 / 거래 수 / 매칭 방식(`MatchMethodTags`) / 연결 상세(`buildLinkDetailUrl(toLinkRef(item))`), 서버 페이지네이션, 구역 `id="linked-transactions"` + 해시면 첫 로드 뒤 `scrollIntoView`, 오류는 구역 안 `QueryErrorResult`, 색 없음

## 스펙 Task 완료

| Task | 상태 |
|---|---|
| api 타입 3개 파일 + `apartmentId` 쿼리 | 완료 |
| matchKeyCompare.ts / .test.ts | 완료 |
| MatchKeyText.tsx | 완료 |
| linkReview.ts / .test.ts | 완료 |
| LinkComparePanel.tsx | 완료 |
| labels·groupSummary·test·testFixtures | 완료 |
| copy.ts·CandidateComparePanel.tsx | 완료(판정·결과 문구는 공용이라 matchKeyCompare.ts에 둠, 아래 참고) |
| LinkedTransactionsSection·ApartmentDetailPage | 완료 |
| linkedTransactions.ts/.test.ts·ApartmentListPage | 완료 |

## 검증

- `npm run typecheck` 통과
- `npm test` 31 파일 416 테스트 통과(새로 추가 약 55개)
- `npm run build` 통과(기존 청크 크기 경고만)
- 변경·신규 파일 `prettier --check` 통과
- 화면 미확인: dev 서버(5174)·백엔드(8080)는 건드리지 않았고 백엔드 새 필드가 아직 없어 실제 색 확인은 오케스트레이터가 백엔드 재시작 뒤 진행. 구조 확인은 타입·빌드·순수 함수 테스트로만 함.

## 스펙과 다르게(또는 해석해서) 한 결정

1. **옛 백엔드일 때 227 결과 줄**: 스펙은 "비교 불가 = 원문 또는 현재 아파트 matchKeys 없음 → 방식 문구만"이지만, Acceptance "새 필드 없는 응답이면 지금 화면과 같게"와 맞추려고 **원문 `sourceSample.matchKeys`가 없으면 결과 줄 자체를 숨김**. 원문 키는 있고 현재 아파트 키만 없을 때(상세 실패 등)는 스펙대로 방식 문구만 보여 줌. 현재 상세 로딩 중에는 줄을 숨겨 깜빡임을 막음.
2. **225 판정 줄**: `matchKeyCompare === undefined`(옛 백엔드, 키 없음)면 줄 없음, `null`이면 "원문을 읽지 못해…". 캡션은 `matchKeyCompare`가 객체일 때만.
3. **matched인데 모르는 matchMethod / 모르는 reasonCode**: 스펙에 없는 matched 방식은 `지금 기준으로는 {code} 방식으로 #{id}에 연결돼요. 재처리하면 연결돼요`로 둠(매처 v2에서는 나오지 않음). 미매칭 사유는 스펙대로 `미매칭({reasonCode})`.
4. **문구 위치**: 결과 줄·판정 줄·툴팁 문구는 227·225 공용이라 `matchKeyCompare.ts` 한 곳에 둠(스펙 "copy.ts·matchKeyCompare.ts" 중 후자). 금지어 검사는 `matchKeyCompare.test.ts`에서 227·225 두 `FORBIDDEN_PATTERNS`로 함. "잘못돼"는 `/잘못 (연결|붙)/`에 걸리지 않음.
5. **색 안내 한 줄 추가**: 227·225 비교 카드 위에 "단지명·도로명 주소·법정동은 매처가 비교하는 정제 값이에요. 같으면 초록, 다르면 빨강 글자예요. 글자에 마우스를 올리면 원래 값이 보여요."(muted, 키가 있을 때만). 스펙에 없는 문구라 빼려면 `MATCH_KEY_COPY.colorNote` 렌더 두 곳만 지우면 됨.
6. **227 재연결 화면 대상 비교(RelinkTargetFields)**: 같은 `compareRowsForCandidate`를 쓰므로 키가 있으면 같은 색·툴팁이 보임(227 범위 안). 224 상세에는 색 없음(스펙 준수).
7. **224 상세 구역 apartmentId 필터 확인**: 필터를 모르는 서버는 쿼리를 무시하고 전체 연결을 줄 수 있어, 응답에 다른 아파트 연결이 하나라도 있으면 표 대신 경고 "서버가 아파트 필터(apartmentId)를 지원하지 않아…"를 보여 줌(225 `resolveWorkspaceGroup`과 같은 방식). 우회가 아니라 잘못된 데이터 표시를 막는 처리.
8. **224 목록 열**: 필드가 없으면 "—"(muted, 링크 없음). `linkedAptSeqCount`가 없으면 `linkedAptSeqs.length`로 "외 n" 계산.
9. **SAME_KEY 출처 태그 톤**: 매처 후보와 같은 info.

## 다른 레이어 요청 / 남은 이슈

- backend-dev: 응답 필드 이름·형식은 스펙 Contracts 그대로 가정(`matchKeys`, `kaptAliases[].matchKeys`, `linkedTransactionCount`/`linkedAptSeqCount`/`linkedAptSeqs`, `sourceSample.matchKeys`, `matchKeyCompare{source, sourceVariantCount, sameRoadApartmentIds, sameNameApartmentIds, verdict{matched, matchMethod, apartmentId, reasonCode, candidateApartmentIds}}`). 다르면 알려 주세요.
- 실제 화면 확인 필요(백엔드 재시작 뒤): 227 11680-380(#159) 도로명 빨강·법정동/단지명 초록·결과 줄·툴팁, ROAD_ADDRESS 연결 세 행 초록, 225 11680-499 판정 줄·"같은 값의 아파트 없음" 카드, 224 목록 열 → 상세 `#linked-transactions` 스크롤·연결 상세 링크.
- 네이티브 빌드 해당 없음.
