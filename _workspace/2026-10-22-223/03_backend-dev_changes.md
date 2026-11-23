# 03 backend-dev 변경 요약 — S15P31F104-223 (ADMIN-BE-001)

스펙: `01_spec-planner_spec.md`(승인본). 마이그레이션 번호 V41 재확인(작업 시점 최고 V40, 충돌 없음).
157~164 미커밋 변경은 되돌리지 않았고, 이미 수정돼 있던 파일(ErrorCode, DemoSeedResetService, application*.yaml,
Be033 매니페스트, KakaoGeocodingClient(+Test), API.md, ERD.md, BATCH_INGEST.md, batch/apartment/*)에는 스펙 범위 줄만 더했다.

## 변경 파일

### 마이그레이션·설정
- `backend/src/main/resources/db/migration/V41__add_apartment_manual_registration.sql` (신규) — `apartment.source`(NOT NULL DEFAULT 'KAPT')·`source_note`·`created_by`·`updated_by`(FK 없음), CHECK `ck_apartment_source`·`ck_apartment_source_complex_code`(`(source='MANUAL') = (complex_code LIKE 'MANUAL-%')`), `apartment_kapt_link_decision`(PK kapt_code, CHECK 3개, FK apartment), 인덱스 `idx_apartment_district_source`
- `backend/src/main/resources/application.yaml` — `admin.apartment-api.enabled: ${ADMIN_APARTMENT_API_ENABLED:false}`
- `backend/src/main/resources/application-local.yaml`, `application-test.yaml` — 스위치 `true`
- `backend/src/main/resources/application-prod.yaml` — 스위치 `false` 고정(환경변수로 켜지 않도록 파일 값)
- `backend/src/main/java/com/ssafy/ssabangpalbang/auth/config/AuthSecurityConfiguration.java` — `/api/v1/admin/apartments`, `/**` permitAll(BE-071 전 임시, 주석으로 제거 시점 명시)
- `backend/src/main/java/com/ssafy/ssabangpalbang/demoseed/DemoSeedResetService.java` — 보존 목록에 `apartment_kapt_link_decision` 추가, Javadoc 갱신
- `backend/src/main/java/com/ssafy/ssabangpalbang/global/error/ErrorCode.java` — 스펙 6개(`APARTMENT_COORDINATE_INVALID`, `APARTMENT_LEGAL_DONG_MISMATCH`, `APARTMENT_DUPLICATE_SUSPECTED`, `APARTMENT_KAPT_LOAD_FAILED`, `APARTMENT_SOURCE_READ_ONLY`, `APARTMENT_KAPT_CODE_CONFLICT`) + 추가 2개(아래 "스펙과 다르게 한 결정")

### 관리자 API (`backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/`, 신규 패키지)
- `AdminApartmentController.java` — Contracts 9개 엔드포인트. 토큰이 있으면 회원 id, 없으면 null 전달
- `AdminApartmentService.java` — 조회·중복 확인·지오코딩·등록(서버측 중복 재확인, advisory lock)·수정(MANUAL만)·전환·별개 확정. 카카오 호출은 트랜잭션 밖, 변경은 `TransactionTemplate`
- `ApartmentDuplicateChecker.java` — 159 `RoadAddressKey`·`ApartmentNameKey` 재사용, 기존 단지 후보(ROAD_ADDRESS/NAME/NAME_PARTIAL) + K-apt 적재 실패 결손 일치
- `AdminGeocodingService.java` — 후보 최대 5건, 등록·수정 시 법정동 일치 검증, 카카오 실패 → 503
- `AdminApartmentRepository.java` — apartment·ingest_gap JDBC(JPA 엔티티는 V41 컬럼 미매핑, 아래 결정 참고)
- `ApartmentKaptLinkDecisionRepository.java` — 결정 UPSERT·조회(JdbcTemplate)
- `AdminApartmentApiProperties.java`, `AdminApartmentApiConfiguration.java` — 스위치와 404 인터셉터(본문 검증보다 먼저)
- `domain/` `ApartmentSource`, `KaptLinkDecision`, `DuplicateVerdict`, `DuplicateMatchedBy`
- `dto/request/` `AdminApartmentCreateRequest`, `AdminApartmentUpdateRequest`, `ManualApartmentInput`, `ApartmentDuplicateCheckRequest`, `ApartmentGeocodeRequest`, `ApartmentConvertRequest`, `KaptDistinctRequest`, `KaptCodes`, `AdminApartmentSearchCondition`
- `dto/response/` `AdminApartmentResponseCode`, `AdminApartmentDetailResponse`, `AdminApartmentListItem`, `ApartmentDuplicateCheckResponse`, `ApartmentGeocodeResponse`, `KaptDuplicateItem`, `KaptLinkDecisionResponse`

### 카카오 클라이언트
- `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/dataload/client/KakaoGeocodingClient.java` — `findCandidates(address, limit)` 추가(size 파라미터, `address.b_code`). 기존 `find`는 요청 URL·동작 동일(공통 요청부만 private 메서드로 분리)
- `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/dataload/dto/GeocodingCandidate.java` (신규)

### 동기화(158) 수동 단지 보호
- `batch/gap/ApartmentGapReason.java` — `MANUAL_DUPLICATE_SUSPECTED` + `reason_detail` 후보 id 표기/파서(`candidateApartmentIds=12,15`)
- `batch/apartment/ApartmentSyncItem.java` — `Gap`에 `detail` 컴포넌트 추가(기존 3인자 생성자 유지)
- `batch/apartment/ApartmentSyncWriter.java` — UPSERT `WHERE a.source = 'KAPT' AND (...) IS DISTINCT FROM (...)`, 결손 `reason_detail`은 `gap.detail()`
- `batch/apartment/ApartmentSnapshotRepository.java` — `findByComplexCode`에 `source='KAPT'`, `findManualApartments(districtCode)`, `hasDistinctDecision(kaptCode)`
- `batch/apartment/ApartmentSyncProcessor.java` — 신규 kaptCode면 기본정보 조회 뒤·좌표 조회 전에 같은 시군구 수동 단지와 도로명 키/법정동+단지명 키 비교, 일치하고 DISTINCT 없으면 `MANUAL_DUPLICATE_SUSPECTED` 결손(카운터 gap)

### 테스트
- `backend/src/test/java/com/ssafy/ssabangpalbang/apartment/admin/ApartmentDuplicateCheckerTest.java` (신규, 단위) — 개포주공6·7 ROAD_ADDRESS, NAME, NAME_PARTIAL·다른 법정동 제외, 1글자 부분일치 제외, K-apt 실패 결손(이름·도로명) 우선, 실패 결손은 부분일치 제외, 지번 입력
- `.../apartment/admin/AdminApartmentControllerTest.java` (신규, WebMvc) — 토큰 없음 201·createdBy null, 토큰 있으면 회원 id, 잘못된 토큰 401, 세대수 0·근거 누락·법정동 9자리·준공 형식 400, 좌표 400, 중복 409+후보, KAPT 수정 409, MANUAL- kaptCode 400, 본문 없는 distinct, source 값 400, `/kapt-duplicates` 경로 우선
- `.../apartment/admin/AdminApartmentControllerDisabledTest.java` (신규, WebMvc) — 스위치 꺼짐: 9개 API 모두 404·서비스 미호출, 잘못된 본문도 404, 토큰 있어도 404
- `.../apartment/admin/AdminApartmentServicePostgresTest.java` (신규, `@Tag("postgres")`) — 등록(MANUAL-UUIDv4, NULL 선택값, created_by/NULL), 개포주공6·7(409 → confirm 후 별개 행), 확인 후보 부족 409, KAPT_LOAD_FAILED(중복 확인·등록 거부), 법정동 불일치 400, 검색 결과 없음 허용, 좌표 범위 400·카카오 미호출, MANUAL 수정·KAPT 수정 409(행 불변), 전환(같은 id·KAPT·결손 RESOLVED ADMIN:9·결정·찜/스터디/실거래 유지), 전환 충돌 409(불변), 결손 없는 전환 404, KAPT 단지 전환 409, 별개 확정(ADMIN:0)·보류 목록, 목록 필터
- `.../batch/apartment/ApartmentSyncManualProtectionPostgresTest.java` (신규, `@Tag("postgres")`, SpringBootTest) — 수동 행·참조 불변, 도로명 키 일치 보류(INSERT 없음·결손 1건·후보 id·gap_count 1·카카오 미호출), 전환 후 재동기화가 같은 id를 K-apt 값으로 갱신(updated 1·참조 유지), 별개 확정 후 새 행 INSERT
- `.../batch/apartment/ApartmentSyncProcessorTest.java` — 보류 단위 테스트 6개 추가(도로명·이름 보류, DISTINCT면 저장, 다른 법정동 비보류, 기존 단지는 판정 안 함, 후보 id 표기 왕복)
- `.../apartment/dataload/client/KakaoGeocodingClientTest.java` — `findCandidates` 3개 추가(size·b_code 해석·좌표 불가 제외, 빈 주소 미호출, 실패 시 키 미노출)
- `.../quality/Be033ErdV7ConstraintPostgresTest.java` — FK 1, CHECK 5(+정의 조각), 인덱스 1 매니페스트 추가

### 문서
- `docs/API.md` — JWT 정책에 임시 공개 경로 안내, 활성 API 목록 9행, "관리자 아파트 기준정보 API 공통 정책" + 9개 상세 절(요청·처리 기준·응답·예외)
- `docs/ERD.md` — V41 목록, mermaid(APARTMENT 컬럼·결정 테이블), "V41 아파트 수동 등록·K-apt 연결 결정" 제약 표, 데모 리셋 보존·FK 없음 설명
- `docs/BATCH_INGEST.md` — 머리말·1절 표에 V41, 4절 사유 `MANUAL_DUPLICATE_SUSPECTED`와 `MANUAL-{UUID v4}`(옛 `MANUAL-{aptSeq}` 예 정정), 8.4 `source='KAPT'` 조건, 8.5 오류 표 1행, 8.9 신설(보호·보류·전환·별개 확정·수동 등록 규칙)

## Task별 완료 여부

| Task | 상태 |
| --- | --- |
| [backend] V41, ERD 매니페스트 테스트, 데모 리셋 보존 목록 | 완료(테스트 미실행) |
| [backend] ApartmentDuplicateChecker, AdminGeocodingService, KakaoGeocodingClient.findCandidates | 완료(테스트 미실행) |
| [backend] AdminApartmentService·Controller·DTO·ErrorCode, permitAll + 스위치 | 완료(테스트 미실행) |
| [backend] ApartmentSyncJob 수동 단지 보호·보류·DISTINCT | 완료(테스트 미실행) |
| [backend] 테스트 4종 | 작성 완료(+보조 3: Disabled 컨트롤러, Processor·Kakao 단위 추가). 실행 안 함 |
| [docs] API.md, ERD.md, BATCH_INGEST.md | 완료 |

## 실행한 검증 / 미실행

- 실행: `cd backend && ./gradlew compileJava compileTestJava` — 성공(경고 Note만: deprecated/unchecked, 기존 코드 포함).
- **미실행(지시에 따라 사용자 확인 필요):**
  - `./gradlew test --tests '*ApartmentDuplicateChecker*' --tests '*AdminApartmentController*' --tests '*ApartmentSyncProcessor*' --tests '*KakaoGeocodingClient*'`
  - `./gradlew postgresTest --tests '*AdminApartmentService*' --tests '*ApartmentSyncManualProtection*' --tests '*Be033ErdV7Constraint*'` (Docker 필요)
  - 회귀 확인 권장: `./gradlew postgresTest --tests '*ApartmentSyncJob*' --tests '*ApartmentSyncWriter*' --tests '*IngestPipeline*'`(Writer UPSERT WHERE·Processor 조회 추가 영향), 그리고 기존 `@WebMvcTest` 전체(새 `WebMvcConfigurer`가 슬라이스에 포함됨 — 관리자 경로에만 걸리지만 확인 필요)
- 테스트 통과 여부는 확인하지 않았다. 통과했다고 보고하지 않는다.

## 스펙과 다르게 한 결정(근거)

1. **JPA `Apartment` 엔티티를 바꾸지 않음.** H2 `@Sql CREATE TABLE apartment`로 엔티티를 쓰는 테스트 4개(ScheduleRepositoryTest, QuerydslConfigurationTest, PostQueryRepositoryTest, ApartmentFavoriteServiceTest)가 새 컬럼이 없어 깨진다. 관리자 API는 배치와 같은 JdbcTemplate(`AdminApartmentRepository`)으로만 새 컬럼을 다룬다. 다른 JPA INSERT는 DB 기본값으로 `source='KAPT'`.
2. **ErrorCode 2개 추가:** `APARTMENT_KAPT_DUPLICATE_NOT_FOUND`(404, 전환·별개 확정 대상 보류 결손 없음), `APARTMENT_GEOCODING_UNAVAILABLE`(503, 카카오 실패). 스펙 목록에 없지만 계약상 필요한 오류.
3. **전환·별개 확정은 PENDING `MANUAL_DUPLICATE_SUSPECTED` 결손이 있어야 함(없으면 404).** 오타 kaptCode로 전환하면 다음 동기화가 엉뚱한 K-apt 값으로 덮을 수 있어 막았다. 전환 대상 수동 단지가 결손 후보 목록에 꼭 있어야 하지는 않다(관리자 판단).
4. **법정동 검증 방식:** 등록·수정 시 서버가 `address`를 카카오로 다시 검색해, 결과가 있으면 그중 하나의 `b_code`가 `legalDongCode`와 같아야 한다(400). 결과가 없으면 수동 좌표로 보고 통과. 카카오 실패는 503(검증 없이 저장하지 않음). 로컬에 카카오 키가 없으면 등록이 503이 된다.
5. **등록 시 확인 후보 기록 위치:** 별도 컬럼이 스펙 V41에 없어 `source_note` 끝에 `\n[중복 확인] 별개 단지로 확인한 후보 apartmentId=…`를 덧붙인다(합쳐 500자 초과면 400). 또 `confirmedCandidateIds`가 서버가 다시 찾은 후보를 모두 포함해야 등록한다(확인 뒤 후보가 늘면 409).
6. **PATCH는 전체 교체 의미.** 생략한 선택값은 NULL이 된다(모르면 NULL 규칙과 일치, null/미전송 구분 불가 문제 회피). `sourceNote`도 교체되므로 화면(224)은 기존 값을 채워 보내야 한다. 수정 시 중복 재확인은 하지 않는다.
7. **convert 요청에 선택 `note` 추가**(결정 테이블 `note` 기록용, 하위 호환).
8. **DISTINCT 결정의 `apartment_id`는 NULL.** CONVERTED만 NOT NULL(CHECK). 같은 kaptCode 결정은 마지막 결정으로 덮는다(DISTINCT → 동기화 전 CONVERTED 변경 가능).
9. **K-apt 적재 실패 결손 일치는 정확 키만**(도로명·법정동+단지명). 등록을 무조건 막으므로 부분일치는 쓰지 않는다. 그 kaptCode 행이 이미 있으면 제외(기존 후보로 보인다). 동기화 보류도 정확 키만 쓴다.
10. **AdminApartmentControllerTest의 401/403:** 가드가 없어 403은 없다. 잘못된 토큰 401만 넣었고 권한 테스트는 Deferred(BE-071).
11. 같은 시군구 수동 등록은 `pg_advisory_xact_lock(hashtext('admin-apartment-register:'||districtCode))`로 직렬화(중복 확인과 INSERT 사이 경쟁 방지).

## 다른 레이어·스펙 관련 요청

- **frontend(224):** 계약은 `docs/API.md` "관리자 아파트 기준정보 API". 특히 PATCH 전체 교체, 409 `data` 형식(`verdict/candidates/kaptLoadFailures`), `confirmedCandidateIds` 필요, distinct 본문 생략 가능, 스위치 꺼짐 404.
- **`.claude/skills/ssbp-backend/references/batch-ingest.md`(담당 밖):** 확정 결정 3의 "`MANUAL-{aptSeq}`"가 낡았다. `MANUAL-{UUID v4}`(223)와 V41·8.9 요약으로 갱신 요청.
- **BE-071 후속(Deferred 필수):** `AuthSecurityConfiguration.TEMPORARY_PUBLIC_ADMIN_PATHS` 제거, 관리자 가드·401/403 테스트, `application-prod.yaml` 스위치 켜기.
- **infra:** 운영은 yaml에 `false` 고정이라 `.env.prod` 변경 불필요.
- **207:** 수동 연결 대상은 이 API로 만든 `apartment.id`. 수동 단지는 매칭 스냅샷에 그대로 포함된다.

## 남은 이슈

- 모든 테스트 미실행(위 명령). 특히 `ApartmentSyncManualProtectionPostgresTest`는 SpringBootTest + Testcontainers라 시간이 걸린다.
- 전환 직후 다음 동기화 전까지 그 행의 이름·주소는 수동 값이다(동기화가 K-apt 값으로 갱신).
- 보류 판정(Processor)과 결손 기록(Writer) 사이에 관리자가 결정하면 PENDING 결손이 다시 생길 수 있으나 다음 동기화가 저장하며 `BATCH`로 닫는다(BATCH_INGEST.md 8.9에 기록).
