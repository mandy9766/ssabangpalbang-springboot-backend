# 03 backend-dev 변경 내역 — S15P31F104-159 아파트 메모리 매칭 모듈

스펙: `docs/review/spec-apartment-matcher.md`(approved, frozen 블록 수정 안 함)
작업 트리: 157·158 미커밋 변경 위에서 작업. 157·158 파일은 `backend/build.gradle`(스펙 Task)과
`docs/BATCH_INGEST.md`(스펙 Task) 외에는 수정하지 않았다. `ApartmentTransactionDataLoadService`는 변경 없음.

## 1. 변경 파일

### main (신규)
| 경로 | 설명 |
|---|---|
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/matching/MatchMethod.java` | `MANUAL_RULE, ROAD_ADDRESS, NAME, NAME_PARTIAL`(V38 CHECK와 같은 값, 선언 순서 = 매칭 순서) |
| `.../batch/matching/TradeMatchInput.java` | record `sggCd, umdCd, umdNm, aptNm, aptSeq, aptDong, roadNm, roadNmBonbun, roadNmBubun` |
| `.../batch/matching/MatchResult.java` | sealed `Matched(apartmentId, method, matcherVersion)`, `Unmatched(reasonCode, detail, candidateIds, matcherVersion)`. Unmatched 생성 시 detail 1,000자 절단, candidateIds 최대 5개·불변 |
| `.../batch/matching/ApartmentNameKey.java` | `Get-NameKey` 8단계 이식(정적 `of(name, dongName)`) |
| `.../batch/matching/ApartmentMatchSnapshot.java` | 불변 인덱스 4개(수동 규칙, 도로명 키, `법정동|이름키`, 법정동). `of(apartments, rules)`, 후보 id 오름차순, `Map.copyOf`/`List.copyOf` |
| `.../batch/matching/ApartmentMatchSnapshotLoader.java` | `@Component`, JdbcTemplate 쿼리 2회(`apartment`, `apartment_match_rule`) → 스냅샷 |
| `.../batch/matching/ApartmentMatcher.java` | POJO, `MATCHER_VERSION = "match-v1"`, 4단계 + 후보 좁히기 + 실패 사유 판정 |
| `.../batch/gap/GapReasonCode.java` | 실거래(data_type=TRANSACTION) 결손 사유 enum: `APARTMENT_NOT_FOUND, AMBIGUOUS_MATCH, INVALID_FIELD, PARSE_ERROR` |

### test (신규)
| 경로 | 설명 |
|---|---|
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/matching/ApartmentNameKeyTest.java` | 정규화 8단계 표 기반(`@CsvSource`) 25행 + 예시·null 처리 |
| `.../batch/matching/ApartmentMatcherTest.java` | I/O 매트릭스 전 행 + Acceptance(AMBIGUOUS 후 NAME으로 안 바뀜, 수동 규칙 101/102, mock JdbcTemplate 10,000건 2회 조회, 3,381건×200,000건 10초) + 결정성·불변성·detail 길이·후보 5개 제한 |
| `.../batch/matching/ApartmentMatchSnapshotLoaderPostgresTest.java` | `@Tag("postgres")` Testcontainers + Flyway. 실제 스키마에서 쿼리 2회(spy) 확인, 이후 매칭 중 JdbcTemplate 상호작용 0회 |
| `.../batch/matching/ApartmentMatcherEvaluationTest.java` | `@Tag("matching-eval")` 골격. 픽스처 없으면 `Assumptions`로 건너뜀. 단계별·사유별 건수·비율 출력, 도로명 비율 82.5% ±1%p 검증 |

### 수정
| 경로 | 설명 |
|---|---|
| `backend/build.gradle` | `test` 태스크 `excludeTags`에 `matching-eval` 추가. `matchingEvalTest` 태스크 신규(`-PmatchingEvalDir`로 픽스처 폴더 지정, 기본 `src/test/resources/matching-eval`) |
| `docs/BATCH_INGEST.md` | 3.2 매칭 순서 문구를 9절로 연결. **9절 신설**: 구성·사용법, 매칭 순서·후보 처리, 이름 정규화, 실패 사유, `matcher_version` 규칙, 평가 테스트 실행·픽스처 형식 |

픽스처 파일은 만들지 않았다(실제 API 호출·키 사용 없음). `docs/API.md`, `docs/ERD.md`, 마이그레이션 변경 없음(스키마 변경 없음).

## 2. Task별 완료 여부

| Task | 상태 |
|---|---|
| [backend] `ApartmentNameKey` + 표 기반 단위 테스트 | 완료 |
| [backend] `MatchMethod`, `TradeMatchInput`, `MatchResult`, `GapReasonCode` | 완료(`GapReasonCode` 신규, 아래 결정 1) |
| [backend] `ApartmentMatchSnapshot`, `ApartmentMatchSnapshotLoader` | 완료 |
| [backend] `ApartmentMatcher` | 완료 |
| [backend] 테스트(매트릭스 전 행, 로더 Postgres, 평가 골격) | 완료. 평가 테스트는 골격만(픽스처 없음) |
| [backend] `build.gradle` `matching-eval` 기본 제외 | 완료 |
| [docs] `docs/BATCH_INGEST.md` 매칭 규칙 절 | 완료(9절) |

## 3. 실행 명령과 결과

실행 전 다른 세션의 Gradle 테스트 실행 여부를 확인했다(유휴 데몬·컴파일 워커만 있고 Test Executor 없음). 로컬 Postgres 컨테이너에는 접속하지 않았다.

| 명령(`cd backend`) | 결과 |
|---|---|
| `./gradlew test --tests '*ApartmentNameKey*' --tests '*ApartmentMatcher*'` | 56 tests, 0 failures (ApartmentMatcherTest 29, ApartmentNameKeyTest 27). 첫 실행에서 내 테스트 기대값 오류 1건(“미등록단지”의 끝 `단지` 제거를 빠뜨림) → 테스트 수정 후 통과. 성능 테스트(3,381×200,000) 약 2.6초 |
| `./gradlew matchingEvalTest` | 1 test, 1 skipped(픽스처 없음, 의도대로) |
| `./gradlew test` (전체) | 350 클래스, 2,353 tests, 0 failures, 0 errors, 37 skipped(기존 skip, 신규 클래스 skip 0). `ApartmentMatcherEvaluationTest`는 실행 대상에서 제외됨 확인. BUILD SUCCESSFUL 4m 29s |
| `./gradlew postgresTest` (전체, Docker 29.6.1, Testcontainers) | 41 클래스, 168 tests, 0 failures, 0 errors, 0 skipped. `ApartmentMatchSnapshotLoaderPostgresTest` 1/1 통과. BUILD SUCCESSFUL 8m 8s |

참고: 평가 골격의 JSON 파싱·출력 경로를 확인하려고 scratchpad에 **합성** 픽스처(아파트 1, 거래 40, 실제 API 응답 아님)를 만들어
`./gradlew matchingEvalTest -PmatchingEvalDir=<scratchpad>`로 1회 돌렸다(출력 정상, 도로명 82.50% 통과). 파일은 삭제했고 저장소에 남기지 않았다.
이 수치는 매칭률 실측이 아니다.

## 4. 스펙 해석 결정

1. **`GapReasonCode` 신규(재사용 안 함).** 158의 `batch/gap/ApartmentGapReason`은 javadoc상 `data_type = APARTMENT` 전용이고
   값도 `INVALID_FIELD, BASIC_INFO_NOT_FOUND, GEOCODING_FAILED`뿐이다. `IngestGapRepository.PendingGap`도 reasonCode를
   "data_type별 enum 이름"으로 정의한다. 즉 158은 실거래 사유 enum을 만들지 않았으므로 Code Map의 "없으면 신규"에 해당한다고 판단했다.
   `ApartmentGapReason`에 실거래 사유를 넣으면 data_type이 섞이므로 재사용하지 않았다. Ask First("158이 GapReasonCode 같은 사유 enum을
   다른 이름·위치로 이미 만들었을 때")는 실거래 사유 enum이 없으므로 해당하지 않는다고 보았다. 이름은 스펙 Code Map대로 `GapReasonCode`,
   위치는 `batch/gap`. 값은 V38 `ingest_gap.reason_code` COMMENT·BATCH_INGEST 4절의 실거래 4개(`PARSE_ERROR`는 160용으로 포함).
   158 파일(`ApartmentGapReason`, `IngestGapRepository`)은 수정하지 않았다.
   - 남는 점: 158 명명(`ApartmentGapReason`)과 비대칭이다. 팀이 `TransactionGapReason`을 원하면 160에서 이름만 바꾸면 된다(참조처는 159 모듈뿐).
2. **매트릭스 "부분일치 단일" 행.** 정규화 8단계(동 접두 제거) 때문에 `역삼개나리푸르지오`(umdNm `역삼동`)와 `개나리푸르지오`(dong_name `역삼동`)는
   같은 키 `개나리푸르지오`가 되어 3단계 `NAME`에서 먼저 매칭된다. 규칙을 바꾸지 않고(Ask First 회피), 같은 이름 쌍을 umdNm `도곡동`
   (동 접두가 아닌 경우)으로 넣어 `NAME_PARTIAL`을 검증했고, umdNm `역삼동`이면 `NAME`이 되는 것을 별도 테스트로 고정했다. BATCH_INGEST 9.3에 명시.
   리뷰어 확인 필요.
3. **`INVALID_FIELD` 검사가 수동 규칙보다 먼저.** 스펙이 `sggCd`·`umdCd`를 필수로 정의하므로 형식 오류면 수동 규칙이 있어도 `INVALID_FIELD`다(테스트 고정).
   `sggCd`·`umdCd`는 앞뒤 공백 제거 후 `[0-9]{5}` 검사.
4. **공백 처리.** 실거래 `aptSeq`·`aptDong`과 규칙 `apt_seq`·`apt_dong` 모두 trim 후 비교. trim 후 같은 키가 서로 다른 apartment를 가리키면
   임의로 고르지 않고 스냅샷 생성 시 `IllegalStateException`(fail-fast). DB UNIQUE는 원문 기준이라 공백만 다른 규칙이 가능하기 때문.
   207 관리자 화면은 trim해서 저장하는 것을 권장.
5. **`AMBIGUOUS_MATCH`의 `candidateIds`**는 그 단계의 전체 후보(이름으로 좁히기 전) id 오름차순 최대 5개. detail에 `stage`, 전체 후보 수,
   같은 이름 후보 수, 거래 이름키, 시도한 키를 남긴다. `APARTMENT_NOT_FOUND`·`INVALID_FIELD`는 빈 목록.
6. **도로명 인덱스의 lawd**는 아파트 `district_code`만 쓴다(`legal_dong_code` 앞 5자리 대체 없음). 스펙에 대체 규칙이 없어서다.
   `ApartmentDataLoadService`·158 Job 모두 `district_code = bjdCode 앞 5자리`라 실제 데이터에서는 같다.
7. 거래 이름키가 비면 `NAME`·`NAME_PARTIAL`을 건너뛴다(빈 키로 조회하지 않음). 이름키가 빈 아파트는 `NAME` 인덱스에 넣지 않는다.
8. **로더 트랜잭션 없음.** 두 쿼리를 별도로 실행한다. 규칙의 apartment_id는 FK로 존재가 보장되므로 그 사이 아파트가 추가돼도 결과가 틀리지 않는다.
9. **평가 테스트 실행 방법 확정.** 스펙 예시의 `-DincludeTags=...`는 Gradle 데몬 JVM 속성이라 테스트 태그 필터에 전달되지 않는다.
   기존 `sttKafkaE2eTest` 패턴대로 `matchingEvalTest` 태스크를 추가했다(`./gradlew matchingEvalTest [-PmatchingEvalDir=...]`).
   픽스처 형식(`apartments.json`, `trades.json`, 선택 `match-rules.json`)은 BATCH_INGEST 9.6에 정의.
10. 스냅샷 조회 메서드(`manualRule`, `byRoadKey` 등)는 package-private로 두고, 공개 계약은 스펙대로 `ApartmentMatchSnapshotLoader.load()`,
    `ApartmentMatchSnapshot.of(...)`, `new ApartmentMatcher(snapshot).match(...)`, `apartmentCount()/ruleCount()`만 열었다.

## 5. 다른 레이어·담당 요청

- **하네스/스킬 담당**: `.claude/skills/ssbp-backend/references/batch-ingest.md` 46행 "단지명 기반 2·3순위 규칙(+2.4%)은 159에서 다룬다"를
  "`docs/BATCH_INGEST.md` 9절(159 매칭 모듈)" 안내로 갱신 요청. 34행 "엔티티 ... 158·160·161·207에서 추가" 근처에 `batch/matching` 모듈 위치 한 줄 추가 권장.
- **spec-planner**: 스펙 Spec Change Log에 결정 2(부분일치 행 해석)와 결정 9(`matchingEvalTest` 실행 방법) 기록 요청. Verification의 Manual check 명령을
  `./gradlew matchingEvalTest -PmatchingEvalDir=<폴더>`로 바꾸는 것도 함께.
- **160(TransactionSyncJob) 참고**: 현재 `AptTradeItem`/`AptTradeClient`는 `umdNm`, `aptDong`을 파싱하지 않고 `umdCd`를 `legalDongCode` 필드에 담는다.
  `TradeMatchInput`으로 매핑하려면 160에서 클라이언트 파싱 확장이 필요하다. `Unmatched.reasonCode().name()`을 `PendingGap.reasonCode`에 넣으면 된다.

## 6. 미실행·남은 이슈

- **실제 픽스처 기반 평가 미실행**: Ask First(공공데이터 키 사용 승인 필요) 조건이라 수집하지 않았다. 도로명 단계 82.5% 비교·강남구 실측은 승인 후.
  따라서 Acceptance의 마지막 항목(평가 픽스처 결과)은 미검증 상태다.
- 실제 공공데이터·카카오 API 호출 없음, 서비스 키를 코드·로그·문서·픽스처에 넣지 않음.
- 로컬 DB(ssabangpalbang-postgres)에는 접속하지 않았다. 매트릭스의 "로컬 DB 26건 지번 주소"·"`11500-49` 실제 사례"는 스펙 기술값을 단위·Postgres 테스트
  합성 데이터로 재현해 검증했다.
- `11305-13` 미아벽산임대 오매칭 의심은 스펙 Deferred(160 재적재 후 164/207).
