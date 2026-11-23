# 실거래·아파트 데이터 적재 (dataload / Spring Batch)

Jira 에픽 S15P31F104-156/157(Spring Batch 적재) 작업 시 참고한다.
결정 사항은 2026-10-20 기준으로 확정된 것이다. 바뀌면 이 파일을 갱신한다.

## 현재 구조 (코드 기준, 2026-10-22 — 157~164 반영, 관리자 기능은 아래 절)

상세 정본은 [`docs/BATCH_INGEST.md`](../../../../docs/BATCH_INGEST.md)(절 번호 = 이슈: 8절 158, 9절 159,
10절 160, 11절 161, 12절 162, 13절 163, 14절 164). 이 파일은 요약만 둔다.

- 옛 `dataload`/`dataload-tx` 프로필 `ApplicationRunner` 적재기는 163에서 삭제했다. `B/apartment/dataload/`에는
  외부 API 클라이언트(`AptListClient`, `AptBasisInfoClient`, `AptTradeClient`, `KakaoGeocodingClient`,
  실패는 `ExternalApiException`)와 `DataLoadClientConfig`(`publicDataRestTemplate`), `DataLoadProperties`만 남았다.
- `B/batch/`
  - `apartment/` ApartmentSyncJob(158): 구별 Partition, K-apt 목록·기본정보·지오코딩, 원장·결손 기록.
  - `matching/` ApartmentMatcher(159): 수동 규칙 → 도로명 → 단지명 → 부분일치. JobExecution마다 스냅샷 1회.
    match-v2(226)부터 부분일치는 저장하지 않고 `REVIEW_REQUIRED` 결손(후보 id)이다. 도로명 키는 시도 약칭("서울 강남구")도 뗀다.
    수동 규칙은 소프트 삭제(V40 `deleted_at`, D2), 지운 규칙은 그 아파트로의 자동 매칭 금지 표시.
    `ApartmentMatchRuleDeletionService`는 207이 호출할 규칙 삭제 서비스.
  - `transaction/` TransactionSyncJob(160): 구×월 Partition, `TradeItemReader`(전 페이지 조회, 건수 검증),
    `TradeDuplicateResolver`(쌍둥이 거래: 해제 안 된 것 중 최고가 1건), `TradeNormalizer`(dedup_key),
    `TransactionSyncWriter`/`TransactionUpsertRepository`(다중 VALUES UPSERT, 매칭 실패 시 저장 행 삭제+결손, D2).
    마지막 Step `transactionGapReprocessStep`(161).
  - `gap/` 결손 원장과 재처리(161): `TransactionGapReprocessor`(payload만으로 재정규화·매칭, 500건 묶음,
    `FOR UPDATE OF ingest_gap SKIP LOCKED`). 자동 실행은 같은 JobExecution 수집 결손을 제외한다.
  - `ledger/` 작업 원장과 Partition 리스너. DONE 기록 실패 시 Step을 FAILED로 바꾼다(164-D).
  - `run/` 실행·재시작·스케줄(162·163): 모든 실행은 `IngestJobRunner` 경유(JobLauncher 직접 호출 금지),
    `RunKeyGenerator`(원장+메타 기준), `InterruptedExecutionRecovery`(기동 정리), `IngestScheduler`.
    아파트 Job이 전부 실패하면 실거래 Job은 실행하지 않는다(D3).
  - `web/`·`config/` 내부 배치 API(`/internal/...`, 토큰 인증), `status/` 수집 상태 조회(BE-005).
- 정합성 점검 SQL·리허설 절차: `docs/review/BATCH_INGEST_VERIFICATION.md`(164). I1은 `fetched = matched + gap + excluded`,
  I10·I11(제외 규칙), I12(`NAME_PARTIAL` 저장 0건), INFO1(원문 없는 저장 거래 수, 위반 아님).
- 사용자 결정 기록: D1(164 인수 조건 문구), D2(매칭 실패 거래 떼어내기·규칙 소프트 삭제), D3(위),
  U1(저장 거래 + 같은 키 PARSE_ERROR는 행 유지·결손 유지, 점검 I5에서 제외), U2(아파트 chunk-size 1000 유지).

## 관리자 데이터 정정 (223·238·207·226, 2026-10-26 기준)

정본은 `docs/BATCH_INGEST.md` 8.9(223)·8.10(238)·15절(207)·16절(226), API는 `docs/API.md`, 스펙은 `docs/review/spec-admin-*.md`·
`spec-apartment-merge.md`의 Spec Change Log. 코드는 `B/apartment/admin/`.

- **스위치·인증:** BE-071 전까지 관리자 API는 permitAll, 대신 `admin.apartment-api.enabled`가 꺼지면 본문 검증보다 먼저 404.
  `prod` 프로필은 설정·환경변수와 관계없이 코드에서 꺼진다. 경로 목록은 `AdminApartmentApiConfiguration.ADMIN_API_PATH_PATTERNS` 하나를
  스위치 인터셉터와 보안 체인이 함께 쓴다(새 관리자 경로는 여기에만 추가, `AdminApartmentApiConfigurationTest`가 컨트롤러 매핑과 대조).
- **공통 잠금:** 관리자 변경은 모두 `IngestJobRunner.runExclusive`(`tryLock`) 안에서 실행한다. 적재 Job·파이프라인 실행 중, 다른 관리자 변경
  중, 같은 요청의 동시 중복이면 기다리지 않고 409(`ADMIN_APARTMENT_INGEST_RUNNING`, `APARTMENT_MERGE_INGEST_RUNNING`,
  `ADMIN_TRANSACTION_INGEST_RUNNING`, `RELINK_INGEST_RUNNING`). 재수집 등록도 `tryLock`. 실행·재시작·파이프라인 등록만 `lock()`으로 기다린다.
  조회·미리보기는 잠그지 않고 `ingestRunning`으로 안내한다. 운영 조건: 재적재가 끝나 I7=0이 된 뒤에만 관리자 API를 쓴다.
- **223 수동 단지(V41, V45):** `apartment.source`(`KAPT`/`MANUAL`), 동기화는 `source='KAPT'`만 갱신하고 새 kaptCode가 수동 단지와 키가 같으면
  `MANUAL_DUPLICATE_SUSPECTED` 결손으로 보류 → 관리자 전환(같은 id로 complex_code 교체)·별개 확정. PATCH·확인 등록·중복 확인 응답에
  `matchingWarning`(다음 수집에서 매칭이 바뀔 저장 거래 수). 수동 단지 정리는 **삭제·이관**(`transfer/`): (aptSeq, 동)별 수동 규칙
  `RULE_APPLY`/`RULE_UPDATE`를 226 엔진으로 전체 기간 실행 → 238 `ApartmentReferenceMover`로 참조 이전 → 수동 행 삭제 → V45 이력.
  한 트랜잭션이 아니고 단계가 끝나지 않으면 삭제하지 않는다(HTTP 200 `PARTIAL|FAILED`).
- **238 병합(V42):** K-apt 단지끼리만(MANUAL 흡수 400). 흡수 아파트 참조를 대표로 옮기고 행 삭제, `apartment_kapt_alias`로 흡수 kaptCode를
  남겨 동기화가 다시 INSERT하지 않고 매처가 별칭 이름·주소로도 대표에 매칭한다. 세대수·주차는 별칭 합계(Chunk 끝 재계산).
  FK 없이 id를 값으로 담는 컬럼(V44 검수·재연결 이력, V45 이관 이력, 챗봇 출처, RAG `source_id`)은 옮기지 않는다.
- **207 원문·규칙·제외(V43):** `batch/source` 원문 보관(`content_hash` UPSERT, 쌍둥이 전 원문, Reader 출력 `TradeReadItem`),
  `batch/exclusion` 제외 규칙(Processor에서 매칭 전 판정, 원장 `excluded_count`). 결손 묶음·목록(후보 `candidateApartmentIds`·
  `candidateWarnings`), 수동 규칙 미리보기·적용·삭제(즉시 재처리), 제외 생성·해제(해제 시 원문으로 결손 재생성 D3), 원문 보완 재수집
  (`startTransactionRecollect`, `lawdCodes`는 설정 안 값만). 이미 저장된 거래를 바꾸는 경우는 409 + `relinkRequest`로 226에 넘긴다.
- **226 검수·재연결(V44):** match-v2 부분일치 보류(위). 검수는 `(apt_seq, 연결 동, apartment_id)` 단위, 근거(매처 버전·규칙 id·원문 최대 id)가
  바뀌면 `STALE`. 재연결 엔진 `TransactionRelinkEngine`: 0 잠금·검사·이력 → 1 규칙 변경 → 2 저장 거래 500건 묶음 재판정 → 3 결손 복구 →
  4 `SUCCEEDED`. 실패하면 `PARTIAL`/`FAILED`, 재시도는 이어서(목표가 무효면 409 `RELINK_TARGET_INVALID`), 기동 시 `RUNNING` 정리.
  `RULE_APPLY`·`RULE_UPDATE`·`RULE_RELEASE`는 기간 불가(D2), 기간은 `REMATCH`만. 경고 계산은 207과 공용 `apartment/admin/warning/SourceWarnings`.
  배포 시 `NAME_PARTIAL` 전환(16.6)은 운영 생략(226 배포 뒤 재적재라 0건, I12로 확인, D4).

## 미매칭 묶음 거리 추천 (2026-11-05, Jira 없음)

정본은 `docs/BATCH_INGEST.md` 17절, API는 `docs/API.md` "미매칭 묶음 거리 추천 조회"·"대표 주소 위치 계산"·"aptSeq 대표 주소 지오코딩 백필"·
"거리 추천 보정 측정 집계", 스펙은 `docs/review/spec-geo-candidate-recommend.md`. 코드는 `B/apartment/admin/transaction/`(내부 API 컨트롤러만
`B/batch/web/AptSeqGeocodeInternalController` — `apartment/admin` 컨트롤러는 모두 관리자 경로여야 해서 `AdminApartmentPathsTest`).

- **단위는 aptSeq 묶음, 자동 연결 없음, AI 없음.** 매처·`match_method`·결손 사유·`candidateApartmentIds` 형식은 그대로다. 관리자는 207 수동 규칙으로 확정한다.
- 대표 주소: 원문 `gap_key`별 최신 1건(없으면 PENDING 결손 payload)에서 최빈 (법정동, 지번) → 없거나 못 찾으면 최빈 도로명. 서울 25개 구는
  `"서울특별시 {구} "` 접두. 카카오(`KakaoGeocodingClient.findCandidates(q, 10)`) 결과 중 `b_code`가 대표 법정동과 같은 첫 결과만 채택(aptSeq당 최대 2회).
- 캐시 V104 `apt_seq_geocode`(aptSeq PK, 대표 주소·좌표·건물명·상태만, FK 없음, 데모 리셋 보존). 후보·근거는 **조회 때** 현재 단지·저장 거래·
  규칙·결손에서 계산한다. GET은 카카오를 부르지 않는다. 외부 호출은 관리자 POST `.../recommendations/geocode`와 내부 백필뿐.
- 후보: 같은 법정동 현재 단지(MANUAL 포함, Q5), 하버사인 반경 1,000m(Q3, `apartment.gap-recommendation.*`) 안 최대 3개. 정렬 거리(정수 m) →
  동 번호 앞자리 일치 수 → id. 1m 미만 차이는 `distanceTied`. 등급·확률 표기 없음(Q6, T-CAL 뒤 결정).
- 실패는 `FAILED`(`KAKAO_HTTP_{status}`·`KAKAO_IO`) + 관리자 POST 503 `APARTMENT_GEOCODING_UNAVAILABLE`. 로그는 `[gap-geocode] aptSeq status calls`만.
- 운영: 배포 뒤 `POST /internal/v1/batch/apt-seq-geocodes/backfill {"target":"PENDING","limit":500}`를 `remaining=0`까지(동기, `AtomicBoolean`
  409, 연속 FAILED 5건 중단) → `LINKED` 표본 → `GET .../calibration`을 17.6에 기록하고 Q3·Q6 결정. 법정동 밖 정답이 5% 넘으면 사용자에게 묻는다.

## 확정 스키마 (157)

- 상세 규칙(dedup_key·gap_key·단위·해제/정정·카운터·원장 vs Batch 메타·재적재 절차):
  [`docs/BATCH_INGEST.md`](../../../../docs/BATCH_INGEST.md). 테이블·제약 요약: `docs/ERD.md`의
  "아파트·실거래 배치 적재" 절.
- `V38__add_batch_ingest_schema.sql`: `apartment_transaction`(+`apt_seq`, `apt_dong`, `canceled_date`,
  `match_method`, `matcher_version`, `updated_at`), `apartment_ingest_task`, `transaction_ingest_task`,
  `ingest_gap`, `apartment_match_rule`.
- `V39__add_spring_batch_metadata.sql`: spring-batch-core 5.2.6 `schema-postgresql.sql` 원본 그대로.
  배치 버전을 올려 스키마가 바뀌면 새 마이그레이션으로 추가한다.
- 의존성: `spring-boot-starter-batch`, `spring-batch-test`(test). `@EnableBatchProcessing`은 쓰지 않는다.
- 설정: `spring.batch.job.enabled=false`, `spring.batch.jdbc.initialize-schema=never`(main yaml).
  `application-test.yaml`은 H2용 `initialize-schema=embedded`와 `job.enabled=false`
  (테스트 클래스패스의 `application.yaml`이 main yaml을 가린다).
- 배치는 엔티티 대신 JdbcTemplate 리포지토리로 원장·결손·규칙을 다룬다. 마이그레이션은 V38·V39(157), V40(D2 소프트 삭제).
- 스키마 매니페스트 테스트 `quality/Be033ErdV7ConstraintPostgresTest`는 FK·UNIQUE·CHECK 전체 집합을
  비교한다. 제약을 추가하면 이 매니페스트도 같이 갱신한다.

## 확정 결정

1. **dedup_key** = `aptSeq|계약일|전용면적|층|aptDong`
   - 가격·취소 여부·등기일은 키에서 뺀다. 같은 키가 오면 가격·취소 정보를 UPDATE한다.
   - 이유: 기존 키에 가격이 들어 있어 정정 거래가 중복으로 쌓였고, exists→skip이라 취소가 반영되지 않았다.
2. **매칭 키** = `lawd_code|도로명|건물본번|부번` (주소 기반, 측정 매칭률 82.5%, 강남구 2026-06 표본 기준)
   - 건물번호는 숫자로 바꿔 선행 0 제거, 부번 생략은 0으로 맞춘다(`역삼로|314|0`).
   - 후보가 여러 개면 List로 받고 단지명으로 비교한다.
   - 단지명 기반 2·3순위 규칙(+2.4%)은 159에서 다룬다. 157 범위에 넣지 않는다.
3. **미매칭(~15%)은 억지로 매칭하지 않는다.** 대부분 K-apt 미가입 단지다.
   `ingest_gap`에 기록한다. 사유는 K-apt 미등록 단지를 포함해 미매칭이면 모두 `APARTMENT_NOT_FOUND`,
   후보가 여럿이라 확정하지 못하면 `AMBIGUOUS_MATCH`다(`APARTMENT_NOT_REGISTERED`는 2026-10-20 폐지).
   K-apt에 없는 단지는 223 관리자 API로 수동 등록(`complex_code = MANUAL-{UUID v4}`, `source='MANUAL'`)한 뒤 207 수동 규칙으로
   연결하며, 수동 등록 아파트는 아파트 동기화 배치가 수정·삭제하지 않는다.
4. **자동 aptSeq 매핑 테이블은 만들지 않는다**(이전 측정에서 효과 없음).
   대신 관리자 수동 규칙 테이블 `apartment_match_rule(apt_seq, apt_dong, apartment_id)`를 둔다.
5. 관리자 페이지에서 수동 매칭·검수를 할 예정이므로
   `apartment_transaction`에 `match_method`, `matcher_version`, `ingest_gap`에 `resolved_by`를 둔다.
6. **기존 실거래 데이터**: V38 마이그레이션은 컬럼 추가만 한다. 배포 후 별도 정리 SQL을 돌리고
   `TransactionSyncJob`으로 전체 재적재한다. **정리 SQL 전에 배치를 실행하면 안 된다**
   (기존 행은 aptDong이 저장돼 있지 않아 새 키를 재계산할 수 없다).

## 구현 시 주의

- 마이그레이션 번호는 작업 시점에 다시 확인한다(배치 에픽 V38~V40, 관리자 223·238·207·226이 V41~V45를 썼다. 거리 추천은 V104.
  다른 작업이 먼저 다음 번호를 쓸 수 있다).
- 외부 API 호출 간격(`request-delay-ms`)과 공공데이터 일일 호출 한도를 지킨다. 테스트에서 실제 API를
  호출하지 않는다(클라이언트는 mock 또는 XML 픽스처).
- 서비스 키는 로그·예외 메시지·URL 로그에 남기지 않는다.
- 매칭률·gap 건수 같은 수치는 실제 dry-run 결과로만 보고한다. 추정치를 결과처럼 쓰지 않는다.
