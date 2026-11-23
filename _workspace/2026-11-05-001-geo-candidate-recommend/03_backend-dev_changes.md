# 03 backend-dev 변경 기록 — 미매칭 aptSeq 묶음 거리 추천

- 스펙: `docs/review/spec-geo-candidate-recommend.md`(approved, Q1=A, Q2=A, Q3=A, Q4=B, Q5=A, Q6=A, Q7)
- 브랜치: `feature/geo-candidate-recommend`(365f54a5 기준). 커밋·푸시 안 함.
- 마이그레이션 번호 재확인(작업 시작 시 `git fetch origin develop` 후 전체 원격 브랜치 조회): develop 최고 V102, V103은
  `origin/feature/S15P31F104-127-location-usage-ledger`만 사용, V104는 어느 원격 브랜치에도 없음 → 스펙대로 **V104**.

## 변경 파일

### 백엔드 main (`backend/src/main/java/com/ssafy/ssabangpalbang/`)

| 파일 | 내용 |
| --- | --- |
| `resources/db/migration/V104__create_apt_seq_geocode.sql` (신규) | Contracts DDL 그대로 + 컬럼 COMMENT(단순 `COMMENT ON TABLE/COLUMN ... IS '...'`). `infra/cd/migration_sql_policy.inspect_sql` 로컬 실행 결과 지적 0건 |
| `apartment/dataload/dto/GeocodingCandidate.java` | 6번째 필드 `buildingName` + 기존 5인자 생성자 유지 |
| `apartment/dataload/client/KakaoGeocodingClient.java` | `findCandidates`가 `road_address.building_name` 읽음(빈 값·`road_address` null → null). 호출 간격·키·예외 변환 그대로 |
| `apartment/admin/transaction/AptSeqGeocodeStatus.java` (신규) | 캐시 상태 enum 5개 + 응답 전용 `NOT_GEOCODED` 상수 |
| `apartment/admin/transaction/AptSeqRepresentativeAddress.java` (신규) | 원문 → 대표 주소(최빈 지번/도로명, 사전순 동수, 서울 접두, 대표 법정동, 최빈 buildYear, 숫자 동 앞자리 건수). 상태 없음 |
| `apartment/admin/transaction/GapRecommendationRanker.java` (신규) | 하버사인·반경·정렬·동률·`hiddenTiedCount`·`complexNumber`·`dongSeriesMatchCount`·`buildYearDiff`. 상태 없음 |
| `apartment/admin/transaction/GapRecommendationProperties.java` (신규) | `apartment.gap-recommendation.max-distance-meters`(기본 1000), `include-manual`(기본 true). yaml·환경변수 추가 없음 |
| `apartment/admin/transaction/AptSeqGeocodeRepository.java` (신규) | 캐시 조회·UPSERT(`attempt_count` 규칙)·`source_max_id` 갱신, aptSeq 원문 `DISTINCT ON (gap_key)`, 원문 최대 id, PENDING 결손, 법정동 단지, 저장 거래 수, 삭제 규칙, 백필 PENDING/LINKED 대상·남은 수, 보정 표본 |
| `apartment/admin/transaction/AptSeqGeocodeService.java` (신규) | `refresh(aptSeq, force)`(POST·백필 공용) + 관리자 `geocode()`(FAILED → 503). 로그 `[gap-geocode] aptSeq= status= calls=`만 |
| `apartment/admin/transaction/GapRecommendationQueryService.java` (신규) | GET 조립(외부 호출·쓰기 없음), `stale` 판정, 후보 근거 결합 |
| `apartment/admin/transaction/AptSeqGeocodeBackfillService.java` (신규) | 동기 백필, `AtomicBoolean` 409, 연속 FAILED 5건 중단, 상태별 집계·`remaining` |
| `apartment/admin/transaction/AptSeqGeocodeCalibrationService.java` (신규) | T-CAL 집계(주소·단지명 없음, nearest-rank 백분위) |
| `apartment/admin/transaction/dto/request/GeocodeRefreshRequest.java`, `GeocodeBackfillRequest.java` (신규) | POST 본문(`force`), 백필 본문(`target` PENDING/LINKED, `limit` 1~1000 기본 200, `retryFailed`) |
| `apartment/admin/transaction/dto/response/GapRecommendationResponse.java`, `GeocodeBackfillResponse.java`, `GeocodeCalibrationResponse.java` (신규) | Contracts 필드명 그대로 |
| `apartment/admin/transaction/AdminTransactionGapController.java` | `GET {TRANSACTION_GAPS}/groups/{aptSeq}/recommendations`, `POST .../recommendations/geocode` + Swagger |
| `apartment/admin/transaction/dto/response/AdminTransactionResponseCode.java` | `ADMIN_TRANSACTION_GAP_RECOMMENDATIONS_SUCCESS`, `ADMIN_TRANSACTION_GAP_RECOMMENDATIONS_GEOCODED` |
| `batch/web/AptSeqGeocodeInternalController.java` (신규) | `POST /internal/v1/batch/apt-seq-geocodes/backfill`, `GET .../calibration`(기존 내부 Token 체인, `no-store`) |
| `batch/web/dto/BatchResponseCode.java` | `BATCH_APT_SEQ_GEOCODE_BACKFILL_DONE`, `BATCH_APT_SEQ_GEOCODE_CALIBRATION_SUCCESS` |
| `global/error/ErrorCode.java` | `BATCH_APT_SEQ_GEOCODE_ALREADY_RUNNING`(409). 503은 기존 `APARTMENT_GEOCODING_UNAVAILABLE` 재사용 |
| `demoseed/DemoSeedResetService.java` | `PRESERVED_TABLES`에 `apt_seq_geocode` 추가(아래 "스펙과 다른 결정" 2) |

### 백엔드 test (`backend/src/test/java/com/ssafy/ssabangpalbang/`)

| 파일 | 내용 |
| --- | --- |
| `apartment/dataload/client/KakaoGeocodingClientTest.java` | 건물명 있음/빈 값/`road_address` null, 5인자 생성자 |
| `apartment/admin/transaction/AptSeqRepresentativeAddressTest.java` (신규) | AC 2(380/380/10 → 502-1, 770), 지번 없음 → 도로명 `동일로207길 17`, 서울 밖 접두 없음, 주소 없음, 동 앞자리 |
| `apartment/admin/transaction/GapRecommendationRankerTest.java` (신규) | AC 1(111m·89m), 단지 번호 AC, 동률·동 번호 1위(55m), 5개(50·120·300·300.4·900) → 3개·`hiddenTiedCount=1`·상한 250m 2개, 1,420m `NONE_WITHIN_RADIUS` |
| `apartment/admin/transaction/AptSeqGeocodeServiceTest.java` (신규) | b_code 둘째 결과 채택, 도로명 대체, NOT_FOUND, 지번 없음 1회, SKIPPED 0회, NO_ADDRESS, 결손 payload 대체, 대표 주소 그대로 0회·force, FAILED 재호출, 503·`KAKAO_HTTP_503`, `KAKAO_IO`, **실제 클라이언트(MockRestServiceServer 503) 로그·예외에 `KakaoAK`·키·`dapi.kakao.com`·주소 없음** |
| `apartment/admin/transaction/AptSeqGeocodeBackfillServiceTest.java` (신규) | 상태별 집계, 연속 FAILED 5건 중단(6번째 미호출), 성공 시 연속 수 초기화, LINKED, 동시 실행 409 |
| `apartment/admin/transaction/AdminTransactionGapControllerTest.java` | 추천 GET 200(계약 필드), 400 `aptSeq`, POST 본문 없음/`{}`/`null`/`true`, 400 `force`, 503(data null), 401·403(권한)·403(XSRF), 서비스 미호출 |
| `batch/web/AptSeqGeocodeInternalControllerTest.java` (신규) | Token 401, 백필 200, `limit` 0/1001·`target` 오류 400(`field=limit`), 409, 보정 200 |
| `apartment/admin/transaction/AptSeqGeocodePostgresTest.java` (신규, `@Tag("postgres")`) | I/O 매트릭스: 큰 단지(지번 성공·linked 3·지운 규칙·MANUAL 포함/제외·GET 3회 호출 0·캐시 불변·병합 삭제 반영), 동률·동 번호·matcherCandidate, 도로명 대체·NOT_FOUND·지번 없음, SKIPPED → 단지 생기면 stale → 재계산, 반경 밖, FAILED 1→2→성공 1, stale·unchanged(source_max_id)·force, NO_ADDRESS(무행/결손 payload), PENDING 백필 순서·`remaining`·unchangedRefreshed, retryFailed, LINKED 표본·보정 집계(rank1=1·rank2=1·법정동 밖=1, 응답에 이름·주소 없음), 표본 0 |
| `apartment/admin/AdminApartmentAccessGuardTest.java` | 새 서비스 mock 2개, 대표 경로(추천 GET·geocode POST) 추가 |
| `admin/integration/ApartmentAdminSessionIntegrationTest.java` | 컨트롤러 생성자 의존성 때문에 새 서비스 mock 2개 추가 |
| `quality/Be033ErdV7ConstraintPostgresTest.java` | `laterCheckFragments`에 V104 CHECK 4개 |

### 문서

| 파일 | 내용 |
| --- | --- |
| `docs/API.md` | 인덱스 4행, 관리자 공통 정책 "카카오는 추천 지오코딩 POST·내부 백필에서만" 한 줄, 관리자 2절(추천 조회·위치 계산, 매트릭스 1·2행 예시, **관리자 웹 자동 호출 정책 한 줄 — 오케스트레이터 추가 요청 반영**), 내부 공통 정책 한 줄, 내부 2절(백필·보정) |
| `docs/BATCH_INGEST.md` | 서두 V104, 1절 표 1행, 13.5 표 2행, 15.2 "추천은 17절" 한 줄, **17절 신규**(17.1~17.7, 17.6 측정 결과 표는 빈 표로 둠) |
| `docs/ERD.md` | V104 목록 줄, mermaid `APT_SEQ_GEOCODE`, 데모 리셋 보존 목록, "V104 미매칭 묶음 거리 추천 좌표 캐시" 절(PK·CHECK 4개) |
| `.claude/skills/ssbp-backend/references/batch-ingest.md` | "미매칭 묶음 거리 추천" 요약 절 + 마이그레이션 번호 메모 |
| `CLAUDE.md` | 변경 이력 표 1행(2026-11-05) |

`CLAUDE.md`와 `.claude/skills/ssbp-*/`는 이 저장소의 `.git/info/exclude`에 있어 **git에 잡히지 않는다**(로컬 파일만 갱신됨). MR에 넣으려면
별도 처리가 필요하다(오케스트레이터 판단).

## Task별 완료 여부

| Task | 상태 |
| --- | --- |
| [backend] GeocodingCandidate·KakaoGeocodingClient `buildingName` + 테스트 | 완료 |
| [backend] V104 + postgresTest 적용 확인 | 완료(postgresTest로 Flyway 전체 적용·매트릭스 통과). `migration_guard.py`는 커밋 후 명령이라 **미실행**(SQL 정책 함수만 로컬로 돌려 지적 0건) |
| [backend] AptSeqRepresentativeAddress + 단위 테스트 | 완료 |
| [backend] GapRecommendationRanker + 단위 테스트 | 완료 |
| [backend] AptSeqGeocodeRepository | 완료 |
| [backend] AptSeqGeocodeService | 완료 |
| [backend] GapRecommendationQueryService·Properties | 완료 |
| [backend] AdminTransactionGapController·응답 코드·컨트롤러 테스트 | 완료 |
| [backend] 내부 컨트롤러·보정 서비스·응답/에러 코드·401/409 테스트 | 완료(컨트롤러 위치는 아래 결정 1) |
| [backend] AptSeqGeocodePostgresTest | 완료(12개 통과) |
| [backend] T-CAL 운영 측정 | **하지 않음**(배포 뒤 작업, 지시대로). 17.6에 절차·빈 결과 표만 둠 |
| [docs] API.md / BATCH_INGEST.md / ERD.md / skill reference / CLAUDE.md | 완료 |

## Acceptance Criteria 확인 방법

| AC | 확인 |
| --- | --- |
| 하버사인 111m·89m | `GapRecommendationRankerTest.하버사인_거리` |
| 502-1/502-2/503 → `서울특별시 노원구 중계동 502-1`, 380, 770 | `AptSeqRepresentativeAddressTest.최빈_지번을_고르고_동수면_지번_사전순이다` |
| 지번 모두 빈 값 → `서울특별시 노원구 동일로207길 17`, 도로명 1회 | `AptSeqRepresentativeAddressTest.지번이_모두_비면_...`, `AptSeqGeocodeServiceTest.지번이_없으면_도로명만_1회_묻는다`, Postgres `지번_실패면_..._지번이_없으면_도로명만_묻는다` |
| b_code 둘째 결과 채택·도로명 대체·NOT_FOUND | `AptSeqGeocodeServiceTest` 앞 3개, Postgres 같은 테스트 |
| 법정동 단지 0 → 호출 0·SKIPPED, 단지 넣으면 stale | Postgres `법정동에_단지가_없으면_SKIPPED이고_단지가_생기면_stale이다` |
| 등촌 동률(55m·tied·#2 rank1 117/#1 rank2 0·numericDongCount 117) | `GapRecommendationRankerTest.같은_좌표_...`, Postgres `같은_좌표_두_단지는_...`(matcherCandidate 포함) |
| 단지명·동 값 파싱 | `GapRecommendationRankerTest.단지_번호_추출`, `AptSeqRepresentativeAddressTest.동_번호_앞자리` |
| 5개 단지 → 3개·tied·hidden 1 / 250m 2개 / 1,420m | `GapRecommendationRankerTest` 2개 + Postgres `반경_밖만_있으면_...` |
| linkedTransactionCount·removedRule·matcherCandidate | Postgres 첫 테스트(linked 3, 지운 규칙 true·살아 있는 규칙 false), 동률 테스트(matcherCandidate) |
| 503 → FAILED·`KAKAO_HTTP_503`·attempt 1→2, 로그·응답에 키·URL 없음 | `AptSeqGeocodeServiceTest.카카오_장애면_...`·`실제_클라이언트_실패_로그와_예외에_키_헤더_URL이_없다`, Postgres `카카오_장애면_...`, 컨트롤러 503 data null |
| source_max_id 100→101 호출 0·`geocodeCalled=false`, 대표 주소 바뀌면 stale·호출, force 호출 | Postgres `원문이_늘어도_...`, `AptSeqGeocodeServiceTest.대표_주소가_그대로면_...` |
| GET 3회 호출 0·캐시 불변, 기존 groups 응답 키 동일 | Postgres 첫 테스트(`kakaoCalls`·`apt_seq_geocode` 전체 행 비교). 기존 묶음 응답 DTO(`TransactionGapGroupItem`)·서비스는 수정하지 않았고 `AdminTransactionGapQueryPostgresTest` 14개·기존 컨트롤러 테스트 통과 |
| 백필 limit=2(10·5·5) → 10건·사전순 앞 5건, remaining=1 / 409 / 연속 FAILED 5 abort / limit 0·1001 400 / Token 401 | Postgres `PENDING_백필은_...`, `AptSeqGeocodeBackfillServiceTest`(409·abort), `AptSeqGeocodeInternalControllerTest`(400·401·409) |
| LINKED 3개(1위·2위·법정동 밖) → 3/1/1/1, 이름·주소 없음 | Postgres `LINKED_표본과_보정_집계` |
| 관리자 웹 AC(자동 POST 1회·FAILED 버튼·Q4-B 표·금지어) | 프론트 범위. 백엔드는 응답 문자열에 `확률` 없음만 컨트롤러 테스트로 확인 |

## 실행한 명령과 결과 (`cd backend`)

| 명령 | 결과 |
| --- | --- |
| `./gradlew compileJava compileTestJava` | 성공 |
| `./gradlew test --tests 'com.ssafy.ssabangpalbang.apartment.admin.transaction.*' --tests 'com.ssafy.ssabangpalbang.apartment.dataload.*' --tests 'com.ssafy.ssabangpalbang.batch.web.*' --tests 'com.ssafy.ssabangpalbang.apartment.admin.AdminApartment*' --tests 'com.ssafy.ssabangpalbang.admin.integration.ApartmentAdminSessionIntegrationTest'` | 24 클래스 210 테스트, 실패 0·스킵 0 |
| `./gradlew postgresTest --tests '*AptSeqGeocode*' --tests '*AdminTransactionGapQueryPostgresTest' --tests '*Be033ErdV7ConstraintPostgresTest'` | 31 테스트 중 30 통과, 1 실패(아래). `AptSeqGeocodePostgresTest` 12/12, `AdminTransactionGapQueryPostgresTest` 14/14, `Be033ErdV7ConstraintPostgresTest` 4/5 |
| `./gradlew test`(기본 전체, postgres·stt-kafka-e2e 태그 제외) | BUILD SUCCESSFUL(8m 2s): 518 클래스 3,948 테스트, 실패 0·오류 0·스킵 40. 이 실행은 `DemoSeedResetService` 보존 목록 수정 **전** 컴파일본이다. 수정 뒤 `compileJava compileTestJava` 성공을 다시 확인했고, demoseed 패키지에는 테스트가 없다(`--tests 'com.ssafy.ssabangpalbang.demoseed.*'` → No tests found) |
| `python -I -c "... migration_sql_policy.inspect_sql(V104, False)"`(infra/cd) | `[]`(지적 없음). 참고용이며 가드 PASS를 뜻하지 않음 |
| `grep -rn "KakaoAK\|rest-api-key" backend/src/test` | 새 테스트는 `doesNotContain("KakaoAK")` 부정 검사 1건뿐. 키 값 없음(기존 테스트의 가짜 키 헤더 검사는 그대로) |

### `Be033ErdV7ConstraintPostgresTest` 실패(기존 실패로 판단, 이 변경과 무관)

`현재_운영_스키마의_FK_UNIQUE_CHECK_정의가_확정_매니페스트와_일치한다` 1건 실패. 실패 내용은 FK·cascade FK·UNIQUE·CHECK 네 묶음의
"unexpected" 목록(BM 영역 `bm_billing_*`·`business_metric_*`·`bm_inquiry*`·`field_photo_draft` 등 develop에 이미 있는 테이블)이며,
**`apt_seq_geocode`는 어느 목록에도 없다**(V104 CHECK 4개는 매니페스트와 일치, "could not find" 목록 없음). develop 기준선에서 같은 테스트를
돌려 확인하려 했으나 worktree 생성이 Windows 경로 길이 제한(`Filename too long`)으로 실패해 **기준선 재현은 하지 못했다.** 매니페스트 보강은
BM 담당 범위라 손대지 않았다.

### 미실행

- `python infra/cd/migration_guard.py --repo . --base origin/develop --head HEAD`: 커밋 후 명령이라 실행하지 않음(지시대로).
- `./gradlew postgresTest` 전체: 관련 클래스만 실행.
- T-CAL 운영 측정, 수동 화면 확인(카카오 실제 호출): 배포·로컬 키 필요, 범위 밖.

## 스펙과 다르게 한 결정(근거)

1. **내부 컨트롤러 위치**: Code Map은 `apartment/admin/transaction/AptSeqGeocodeInternalController.java`였으나 `batch/web/`에 뒀다.
   `AdminApartmentPathsTest`가 `com.ssafy.ssabangpalbang.apartment.admin` 아래 모든 `@RestController` 경로가 `/api/v1/admin/apartment/**` 안에 있어야
   한다고 검사하므로 `/internal/v1/batch/**` 컨트롤러를 그 패키지에 두면 실패한다. 경로·보안 체인·계약은 같다(서비스·DTO는 스펙 위치 그대로).
2. **데모 리셋 보존**: Contracts의 "apartment FK 없음(병합·이관·데모 리셋과 무관)"에 맞춰 `DemoSeedResetService.PRESERVED_TABLES`에 `apt_seq_geocode`를
   넣었다. 넣지 않으면 데모 리셋이 `pg_tables` 기준으로 새 테이블도 TRUNCATE해 aptSeq 수천 개를 다시 지오코딩해야 한다. (ingest_gap 등 적재 테이블과 같은 취급)
3. **`emptyReason` for SKIPPED**: Contracts 표는 "`GEOCODED`이고 후보 0개일 때"이지만 I/O 매트릭스 SKIPPED 행이 `emptyReason=NO_APARTMENT_IN_LEGAL_DONG`을
   요구해 `SKIPPED_NO_APARTMENT`에도 같은 값을 넣었다(상위집합, API.md 표에 명시). 프론트는 `status`로 분기해도 동작이 같다.
4. **재사용 가능한 캐시 상태**: 스펙 서비스 순서는 "캐시가 있고 force 아님·대표 주소 같음·상태가 FAILED 아님 → source_max_id만 갱신"이지만, 그대로면
   `SKIPPED_NO_APARTMENT`인데 법정동에 단지가 생긴 경우(매트릭스: stale → POST로 다시 계산)에 POST가 다시 계산하지 않는다. 그래서 갱신만 하는
   경로를 캐시가 `GEOCODED`·`NOT_FOUND`일 때로 한정했다(`FAILED`·`SKIPPED`·`NO_ADDRESS`는 다시 계산).
5. **정렬 1순위 거리**: "거리(m) 오름차순"을 반올림 정수 m로 비교한다(`distanceMeters`와 같은 값). 동률 판정(`distanceTied`·`hiddenTiedCount`)은 스펙대로 반올림 전
   거리 차 1m 미만이다.
6. **LINKED 백필 대상**: 스펙 "캐시 없는 것"에 더해 (a) 원문(`transaction_source_record`)이 있는 aptSeq만, (b) `retryFailed=true`면 `FAILED`도 포함했다.
   (a)가 없으면 원문·결손이 없는 aptSeq는 캐시를 쓰지 않아(`NO_ADDRESS` 무저장) 매번 다시 대상이 되고 `remaining`이 0이 되지 않는다.
7. **`stale` 판정에서 원문·결손이 하나도 없으면 false**: 다시 계산할 대표 주소가 없어 POST도 아무것도 쓰지 않으므로, true면 화면이 의미 없는 자동 POST를 한다.
8. **POST 본문 `force` 검증**: `{field:"force"}` 400을 주기 위해 본문을 `JsonNode`로 받아 `GeocodeRefreshRequest.from()`으로 검사한다(본문 없음·`{}`·`null` = false,
   불리언 아님·객체 아님 = 400 `field=force`). 깨진 JSON은 기존 전역 처리대로 400(data null).
9. 백필 대상 SQL은 `char_length(aptSeq) <= 20`만 대상으로 한다(PK `VARCHAR(20)`, 관리자 API도 20자 이하만 받음).

## 다른 레이어 요청·알림 (frontend-dev, 관리자 웹)

- 계약 필드명·enum·코드는 스펙 그대로다. 추가 사항 2개: `status=SKIPPED_NO_APARTMENT`일 때도 `emptyReason="NO_APARTMENT_IN_LEGAL_DONG"`이 온다.
  원문·결손이 없는 aptSeq는 GET에서도 `status="NO_ADDRESS"`, `representative=null`이다(캐시 없음이어도 `NOT_GEOCODED`가 아님) → 자동 POST 대상 아님.
- POST 본문은 없어도 되고 `{"force":true|false|null}`만 받는다. 503은 `data=null`.
- `CLAUDE.md`·`.claude/skills/ssbp-backend/references/batch-ingest.md`가 `.git/info/exclude`로 추적되지 않아 이번 MR에 들어가지 않는다(오케스트레이터 판단 필요).

## 남은 이슈

- `Be033ErdV7ConstraintPostgresTest` 기존 실패(BM 매니페스트 누락). 이 변경과 무관하나 `postgresTest` 전체를 돌리면 계속 실패한다.
- 병합 직전 develop 최신 마이그레이션 번호를 다시 확인해 V104가 겹치면 최신+1로 옮기고 `migration_guard.py`를 커밋 후 실행해야 한다.
- T-CAL(배포 뒤 1회) 결과로 Q3 반경·Q6 등급 결정, 법정동 밖 5% 초과 시 멈춤 조건 확인.
