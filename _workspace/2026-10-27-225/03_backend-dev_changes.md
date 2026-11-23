# 03 backend-dev changes — 결손 묶음 조회 aptSeq 필터 (S15P31F104-225 화면 요청, 2026-10-27 사용자 승인)

작업 위치: worktree `C:/Users/SSAFY/Desktop/pjt3/wt-be225` (브랜치 `feature/S15P31F104-225-gap-group-aptseq-filter`, origin/develop 기준). 커밋하지 않음. 마이그레이션 추가 없음.

## 변경 파일

| 경로 | 설명 |
|---|---|
| `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/transaction/AdminTransactionGapRepository.java` | `GroupFilter`에 `aptSeq`(첫 필드) 추가. `groupWhere`에 `  AND payload ->> 'aptSeq' = ?\n` 추가 → `countGroups`·`findGroupKeys`·`findGroupGaps` 셋 다 같은 조건 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/transaction/AdminTransactionGapQueryService.java` | `getGroups(aptSeq, districtCode, reasonCode, page, size)`. 검증은 기존 `AdminTransactionQueryParameters.aptSeq` 재사용 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/transaction/AdminTransactionGapController.java` | `@RequestParam(required = false) String aptSeq` + Swagger 설명·400 설명 갱신 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/apartment/admin/transaction/AdminTransactionGapControllerTest.java` | 기존 호출 시그니처 갱신, 테스트 2개 추가(aptSeq + 다른 필터 바인딩·빈 페이지 응답, 400 `COMMON_INVALID_REQUEST`·`data.field=aptSeq`) |
| `backend/src/test/java/com/ssafy/ssabangpalbang/apartment/admin/transaction/AdminTransactionGapQueryPostgresTest.java` | 기존 호출에 aptSeq `null` 추가, 테스트 2개 추가(정확 일치·필터 AND·trim·빈 값, 없는/접두어/대소문자 다른 aptSeq 빈 페이지, 범위 밖 페이지), 21자 aptSeq 400 단언 추가 |
| `docs/API.md` | "미매칭 실거래 묶음 조회" 절: Request 예시 한 줄, Query 표 `aptSeq` 행, Exception 400 설명에 `aptSeq` 20자 초과 |
| `docs/review/spec-admin-transaction-gap-link.md` | Spec Change Log 2026-10-27 한 줄 |

## 요구 항목별

1. 선택 쿼리 `aptSeq` 정확 일치, 다른 필터와 AND — 완료. 묶음 키가 aptSeq이므로 결과는 0 또는 1행.
2. 응답 형식·정렬(`gap_count DESC, apt_seq`)·페이지 규칙 그대로. 없으면 `content=[]`, `totalElements=0`, `totalPages=0` — 완료.
3. 텍스트 블록 줄 끝 공백 — `groupWhere`는 `StringBuilder`로 각 조건을 `"  AND ...\n"` 형태로 이어 붙여 앞뒤 구분이 보장된다. `findGroupKeys`의 `WHERE""" + " " + where + """` 경계와 `findGroupGaps`의 `where + "  AND ... = ANY (?)"` 경계도 기존대로 공백/개행이 있다. Postgres 테스트로 세 쿼리 모두 실행 확인.
4. 테스트 — 완료(아래).
5. 문서 — 완료.

## 검증 규칙 결정 (기존 관례 따름)

목록 조회 `GET /transaction-gaps`의 기존 `aptSeq` 규칙(`AdminTransactionQueryParameters.aptSeq`)을 그대로 쓴다.
- 앞뒤 공백 trim 후 비교.
- 빈 문자열·공백만 → 필터 없음(400 아님). 요청서의 "공백 거부"는 "기존 규칙이 없으면"의 조건이었고 기존 규칙이 있어 그것을 따랐다.
- 20자 초과 → 400 `COMMON_INVALID_REQUEST`(`ErrorCode.INVALID_INPUT_VALUE`), `data.field=aptSeq`.
- 대소문자 구분(정확 일치).

## 실행한 명령과 결과 (worktree `backend/`)

- `./gradlew compileJava compileTestJava` — 성공.
- `./gradlew test --tests '*AdminTransactionGap*'` — `AdminTransactionGapControllerTest` 7/7 통과(기존 5 + 신규 2).
- `./gradlew postgresTest --tests '*AdminTransactionGap*'` — Docker 29.9.1 기동 상태, `AdminTransactionGapQueryPostgresTest` 8/8 통과(기존 6 + 신규 2).
- `git diff --check` — 공백 문제 없음.
- 전체 스위트는 지시대로 실행하지 않음.

## 참고 / 남은 이슈

- WebMvc 테스트는 서비스가 mock이라 400 테스트는 서비스가 던지는 `BusinessException`의 HTTP 매핑(400·code·field)만 확인한다. 실제 길이 검증은 Postgres 테스트(`잘못된_조회_값은_400이다`)에서 서비스로 확인했다(검증이 서비스 계층에 있는 기존 구조).
- 서비스 `getGroups` 시그니처가 바뀌었다(aptSeq가 첫 인자). 저장소 안 다른 호출처는 없다(grep 확인).
- 성능: `ingest_gap`에 `payload ->> 'aptSeq'` 표현식 인덱스는 없다(기존 목록 조회 aptSeq 필터와 같은 상태). 스펙 Deferred "결손 묶음 조회 성능(payload JSONB 인덱스) → 결손 수 실측 후"와 같은 범위로 두었고 마이그레이션은 추가하지 않았다.
- 다른 레이어 요청: 관리자 웹(225)에서 `aptSeq` 쿼리를 보내면 된다. 응답 형식 변경 없음.
