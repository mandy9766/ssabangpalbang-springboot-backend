# 05 backend-dev: 227 목록 연결 아파트 matchKeys (2026-10-27)

브랜치 `feature/S15P31F104-227-match-key-compare` (커밋 7a23a7a 위, 커밋하지 않음).

## 추가한 필드

`GET /api/v1/admin/apartment/transaction-links` → `data.content[].apartment.matchKeys` (`MatchKeySet`, 항상 있음, 필드 추가만)

- Java: `TransactionLinkItem.Apartment`의 마지막 컴포넌트 `MatchKeySet matchKeys`
- 계산: `MatchKeySets.ofApartment(name, address, dongName, legalDongCode, districtCode)`. 224 상세 `AdminApartmentDetailResponse.matchKeys()`와 같은 함수·같은 입력 컬럼
- N+1 없음: 목록 쿼리(`resolved` CTE)가 이미 `apartment a`를 조인하고 있어 `a.dong_name` 컬럼 하나만 SELECT에 추가. 추가 쿼리 0회

## 변경 파일

| 파일 | 설명 |
|---|---|
| `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/relink/dto/response/TransactionLinkItem.java` | `Apartment`에 `MatchKeySet matchKeys` 컴포넌트·javadoc |
| `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/relink/TransactionLinkRepository.java` | 목록 SQL에 `a.dong_name`, `LinkRow`에 `dongName`(districtCode 다음) |
| `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/relink/TransactionReviewQueryService.java` | `Apartment` 생성 시 `MatchKeySets.ofApartment(...)` |
| `backend/src/test/java/com/ssafy/ssabangpalbang/apartment/admin/relink/TransactionLinkControllerTest.java` | 생성자 갱신 + `apartment.matchKeys.*` JSON 검증 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/apartment/admin/relink/TransactionReviewQueryPostgresTest.java` | 신규 테스트 `연결_아파트에는_224_상세와_같은_정제_기준_값을_붙인다`(명시 값 + `ofApartment`와 동일, 원문 없는 연결도 값 있음) |
| `docs/API.md` | 연결 목록 응답 예시·필드 표에 `apartment.matchKeys`, "매칭 기준 값 형식" 사용처 문장 갱신 |
| `docs/review/spec-admin-match-key-compare.md` | Contracts 3번에 `content[].apartment.matchKeys`, 프론트 타입 목록에 `TransactionLinkApartment.matchKeys?`, Spec Change Log 2026-10-27 한 줄 |

## 테스트

- `./gradlew compileJava compileTestJava` 성공
- `./gradlew test --tests '...TransactionLinkControllerTest' postgresTest --tests '...TransactionReviewQueryPostgresTest' --tests '...TransactionLinkReviewPostgresTest'` BUILD SUCCESSFUL
  - TransactionLinkControllerTest 7/7, TransactionReviewQueryPostgresTest 10/10, TransactionLinkReviewPostgresTest 6/6 (실패 0)
- 로컬 백엔드(8080)는 건드리지 않음(health 200 확인). 실행 중 서버에는 재시작 전까지 반영되지 않는다.

## 다른 레이어 요청(admin, 직접 수정하지 않음)

- `admin/src/api/transactionLinks.ts` `TransactionLinkApartment`에 `matchKeys?: MatchKeySet | null` 추가 후, 227 목록 아파트 열을 `apartment.matchKeys.roadAddress.display`로, `sourceSample.matchKeys`와 `key` 비교로 색 표시.

## 스펙과 다른 결정 / 남은 이슈

- 없음. 예시 값의 단지명 키 `개포자이아파트` → `자이`는 테스트로 확인.
