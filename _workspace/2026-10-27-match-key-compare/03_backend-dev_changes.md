# 03 backend-dev 변경 — 매칭 기준 값 비교 + 아파트 연결 실거래 (S15P31F104-227 후속)

스펙: `docs/review/spec-admin-match-key-compare.md`(승인본). 범위: [backend]·[docs] Task 전부. `admin/**`는 건드리지 않음. 커밋 없음.

## Task별 완료 여부

| Task | 상태 |
|---|---|
| `ApartmentMatchKeys` 신규(`Keys trade(TradeMatchInput)`, `Keys apartment(...)`) | 완료 |
| `ApartmentMatchSnapshot.nameCandidateIds(legalDongCode, normalizedName)` | 완료(공개 조회 추가만, 인덱스·기존 메서드 불변) |
| `matchkey/MatchKeySet`, `MatchKeyCompare`(+`Verdict`), `MatchKeySets` | 완료 |
| `AdminApartmentDetailResponse.matchKeys()` 파생 필드 | 완료(생성자·`with*` 불변) |
| `KaptAliasItem.matchKeys` + `findKaptAliases` JOIN | 완료(ABSORBED만 값, PRIMARY null) |
| `AdminApartmentListItem` 연결 3필드 + `search` grouped 쿼리 1회 | 완료 |
| transaction-links `apartmentId` 필터 + `sourceSample.matchKeys` | 완료(경고 필터 경로 포함) |
| `TransactionGapGroupItem.matchKeyCompare` + 대표 선택·판정 | 완료(스냅샷은 `CandidateWarnings`와 공유, lazy 1회) |
| 테스트 | 완료(아래) |
| `docs/API.md` 4개 절 | 완료 |

## 변경 파일 (`backend/src/main/java/com/ssafy/ssabangpalbang/` = `B/`)

main
- `B/batch/matching/ApartmentMatchKeys.java` (신규) — 매처 `match()`·스냅샷 `index()`와 같은 원시 함수 조합으로 거래·아파트의 (roadKey, legalDongCode, nameKey) 계산. 5자리 숫자 검사 실패 시 세 키 null.
- `B/batch/matching/ApartmentMatchSnapshot.java` — `public List<Long> nameCandidateIds(String, String)` 추가.
- `B/apartment/admin/matchkey/MatchKeySet.java` (신규) — `MatchKeySet(roadAddress, legalDong, name)` + `MatchKeyValue(key, display, raw)`.
- `B/apartment/admin/matchkey/MatchKeyCompare.java` (신규) — `source, sourceVariantCount, sameRoadApartmentIds, sameNameApartmentIds, verdict` + `Verdict.of(MatchResult)`.
- `B/apartment/admin/matchkey/MatchKeySets.java` (신규) — `tradeInput(AptTradeItem)`(TransactionSyncProcessor와 같은 매핑), `ofTrade`, `ofApartment`, `compare(item, variantCount, snapshot)`, display(`SeoulDistrict` 구 이름)·raw 규칙.
- `B/apartment/admin/dto/response/AdminApartmentDetailResponse.java` — `@JsonProperty("matchKeys") public MatchKeySet matchKeys()`.
- `B/apartment/admin/dto/response/KaptAliasItem.java` — 마지막 컴포넌트 `MatchKeySet matchKeys`.
- `B/apartment/admin/dto/response/AdminApartmentListItem.java` — `long linkedTransactionCount, int linkedAptSeqCount, List<String> linkedAptSeqs` + `withLinkedTransactions`.
- `B/apartment/admin/AdminApartmentRepository.java` — `search`: 페이지 조회 뒤 `apartment_id = ANY(?) GROUP BY apartment_id, apt_seq` 1회(페이지 비면 생략), 상위 5 aptSeq(거래 수↓, aptSeq↑), apt_seq null 그룹은 총 거래 수에만. `findKaptAliases`: `apartment` JOIN으로 `legal_dong_code, dong_name, district_code` 읽어 ABSORBED만 matchKeys(정렬 불변).
- `B/apartment/admin/relink/RelinkQueryParameters.java` — `apartmentId(Long)`(null 허용, 1 미만 400 field `apartmentId`). `getLinkTransactions`의 기존 인라인 검사도 이 메서드로 대체(같은 메시지).
- `B/apartment/admin/relink/TransactionLinkRepository.java` — `LinkFilter`에 `Long apartmentId`(aptSeq 다음), `link` CTE에 `AND t.apartment_id = ?`.
- `B/apartment/admin/relink/TransactionReviewQueryService.java` — `getLinks(..., Long apartmentId, ...)` 10인자 추가, 기존 9인자는 `apartmentId=null` 위임(기존 테스트 호출부 유지). `SourceSample.matchKeys = MatchKeySets.ofTrade(source)`.
- `B/apartment/admin/relink/TransactionLinkController.java` — `@RequestParam(required=false) Long apartmentId`.
- `B/apartment/admin/relink/dto/response/TransactionLinkItem.java` — `SourceSample` 마지막 컴포넌트 `MatchKeySet matchKeys`.
- `B/apartment/admin/transaction/dto/response/TransactionGapGroupItem.java` — 마지막 컴포넌트 `MatchKeyCompare matchKeyCompare`.
- `B/apartment/admin/transaction/AdminTransactionGapQueryService.java` — 묶음 결손을 `ApartmentMatchKeys.trade` 조합으로 묶어 대표 선택(건수 최대 → 동수면 최대 결손 id 조합, 그 조합의 최대 id payload), `MatchKeySets.compare`. `CandidateWarnings.snapshot()`으로 스냅샷 lazy 1회 공유. 읽을 payload 없으면 null(스냅샷 미로드).

test
- `batch/matching/ApartmentMatchKeysTest.java` (신규, 7) — 빈 스냅샷 매처 `keys=[..]`의 `road=`·`name=`와 `trade()` 일치(상지리츠빌 예 + 4개 원문), `sggCd="1168"` → 전부 null·INVALID_FIELD, 압구정한양3단지 → `11680|압구정로|401|0`·`한양3`, 키 같음 ⇒ 매처 ROAD_ADDRESS/NAME 연결, `nameCandidateIds`(별칭 포함 중복 없음).
- `apartment/admin/matchkey/MatchKeySetsTest.java` (신규, 15) — display "강남구 압구정로 321"·"강남구 도곡로18길 34"·"-2", raw "압구정로 00321-00000", 미등록 구 코드 그대로, 비도로명 주소, 코드 오류, compare 판정 NOT_FOUND/ROAD_ADDRESS/AMBIGUOUS/별칭 NAME/지운 규칙 차단/MANUAL_RULE/REVIEW_REQUIRED/INVALID_FIELD, tradeInput 매핑.
- `AdminApartmentControllerTest` — `KaptAliasItem` 생성자 갱신, 상세 `matchKeys` JSON, 별칭 matchKeys(PRIMARY null), 목록 연결 3필드 JSON.
- `TransactionLinkControllerTest` — `SourceSample` 생성자·`getLinks` 10인자 mock 갱신, `sourceSample.matchKeys` JSON, `apartmentId=0`·`abc` → 400 field `apartmentId`.
- `AdminTransactionGapControllerTest` — `TransactionGapGroupItem` 생성자 갱신, `matchKeyCompare` JSON.
- `TransactionReviewQueryPostgresTest` — sourceSample.matchKeys 값, `apartmentId` 필터(단독·aptSeq AND·경고 필터 경로·없는 id), `apartmentId=0` 400.
- `AdminTransactionGapQueryPostgresTest` — NOT_FOUND(빈 same 목록), 같은 도로명 아파트 추가 → ROAD_ADDRESS matched, AMBIGUOUS, 대표 선택(2:1 → 다수 조합, 1:1 → 최근 id 조합, variantCount 2), INVALID_FIELD(세 key null), payload 못 읽음 → null.
- `AdminApartmentServicePostgresTest` — 목록 3필드(옛 행 포함 7건, 7 aptSeq 40건 → 상위 5 정렬, 0건 → `0,0,[]`), SQL 실행 수(페이지+집계+count = 3, 빈 페이지 = 1, 연결 프록시 DataSource로 계수), 상세 matchKeys·흡수 별칭 matchKeys(대표 district_code). cleanup에 `apartment_kapt_alias` 삭제 추가.

docs
- `docs/API.md` — "관리자 아파트 목록 조회"(예시·필드 표·집계 설명), "관리자 아파트 상세 조회"(예시, `matchKeys`·`kaptAliases[].matchKeys` 행, 공통 "매칭 기준 값(`matchKeys`) 형식" 소절), "미매칭 실거래 묶음 조회"(예시 2개, `matchKeyCompare` 필드 표), "실거래 연결 검수 목록 조회"(`apartmentId` 쿼리 행·예시, `sourceSample.matchKeys`, 400 field).
- `docs/ERD.md` — 변경 없음(DB 변경 없음).

## 실행한 테스트

| 명령 (`cd backend`) | 결과 |
|---|---|
| `./gradlew compileJava compileTestJava` | 성공 |
| `./gradlew test --tests "*ApartmentMatchKeysTest" --tests "*MatchKeySetsTest" --tests "*ApartmentMatcher*" --tests "*ApartmentNameKeyTest" --tests "*TransactionLinkControllerTest" --tests "*AdminTransactionGapControllerTest" --tests "*AdminApartmentControllerTest"` | 135 통과 / 0 실패 |
| `./gradlew test --tests 'com.ssafy.ssabangpalbang.apartment.admin.*' --tests 'com.ssafy.ssabangpalbang.batch.*'` (회귀, postgres 태그 제외) | 44 클래스 390 통과 / 0 실패 |
| `./gradlew postgresTest --tests "*TransactionReviewQueryPostgresTest" --tests "*AdminTransactionGapQueryPostgresTest" --tests "*AdminApartmentServicePostgresTest" --tests "*TransactionLinkReviewPostgresTest"` | 9 + 14 + 22 + 6 = 51 통과 / 0 실패 |
| `./gradlew postgresTest --tests "*ApartmentMergeServicePostgresTest" --tests "*ApartmentSyncAliasPostgresTest"` (findKaptAliases·getDetail 회귀) | 17 + 3 = 20 통과 / 0 실패 |

전체 스위트(`./gradlew test` 전체)는 지시대로 돌리지 않았다. 로컬 백엔드(8080)는 끄거나 재시작하지 않았다(새 필드는 재시작 후 반영).

## 스펙과 다르게 한 결정·보충

- 매처·`MATCHER_VERSION`·스냅샷 인덱스 생성 변경 없음, 마이그레이션 없음, 계약 필드명 변경 없음 → Ask First 해당 없음.
- `TransactionReviewQueryService.getLinks`: 스펙은 "apartmentId 인자 추가". 기존 9인자 시그니처를 남기고 10인자(aptSeq 다음 `Long apartmentId`) 오버로드를 추가했다. 기존 postgres 테스트 호출부 19곳을 바꾸지 않기 위해서이며 동작은 같다.
- 원문 `raw` 도로명: 본번이 비고 부번만 있는 이상 케이스는 `"{roadNm} {부번}"`(숫자 조각을 `-`로 이은 뒤 공백 하나로 붙임)으로 했다. 계약 "빈 조각과 그 구분자 생략"의 해석.
- 원문 `legalDong.raw`: 이름은 있고 코드 조각이 모두 비면 이름만 준다(계약에 이 경우 명시 없음). sggCd가 잘못된 경우에도 raw는 `trim(sggCd)+trim(umdCd)` 그대로(예 "역삼동 (116810100)").
- `matchKeyCompare` 대표 선택은 `getGroups`가 이미 aptSeq별로 모은 필터 적용 결손(`findGroupGaps(aptSeqs, filter)`) 기준이다.
- 상세 `matchKeys`는 레코드 파생 메서드라 등록·수정·전환 응답(`AdminApartmentDetailResponse`를 돌려주는 모든 API)에도 자동으로 붙는다.

## 다른 레이어 요청

- frontend-dev: 계약은 스펙 그대로다. 참고로 실제 값 예: 상세 #개포주공6단지(개포동) `name.key = "주공6"`(동 접두 "개포" 제거), 개포자이르네 원문 `name.key = "자이르네"`. 화면은 key 문자열 비교만 하면 된다.
- 오케스트레이터: 로컬 백엔드 재시작해야 새 필드가 나온다.

## 남은 이슈

- 없음. (Deferred 항목은 스펙 그대로: 시군구 범위 스냅샷 로더, 결손 목록 행별 비교, 검수 목록 요약 열, 매처가 `ApartmentMatchKeys`를 직접 쓰는 리팩터링.)
