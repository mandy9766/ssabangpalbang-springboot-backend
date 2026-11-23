# 관리자 BE 4종(223·238·207·226) 검토 후 수정 요청

작성: 2026-10-26. 근거: 계약 리뷰 5종(이슈별 4 + 교차 1, 읽기 전용, 테스트 미실행).
치명적 결함(BLOCKER)은 없다. 아래 사용자 결정 5건과 버그·문서 수정을 반영한다.
gradle 테스트 실행 시점은 사용자와 확인한다(작성은 계속).

---

## A. 사용자 결정 (2026-10-26)

### D1. 수동 단지 정리는 "삭제·이관"으로 하고, 238 병합에서 수동 단지 흡수를 막는다 — 담당 223(+238)
- **문제(교차 H1):** 수동 단지를 병합·수정하면 매칭 키가 사라지거나 바뀐다. 다음 정기 수집(최근 3개월)이 그 단지에 붙어 있던 저장 거래를 D2 규칙(매칭 실패 → 행 삭제 + 결손)으로 조용히 떼어낸다.
- **결정:**
  1. **238:** 흡수 대상에 `MANUAL` 아파트를 허용하지 않는다. 400 `APARTMENT_MERGE_MANUAL_NOT_ALLOWED`(신규). 238 병합은 K-apt 단지끼리만(K-apt 분할 등록 단지용).
  2. **223 신규 기능 "수동 단지 삭제·이관":**
     - `POST /api/v1/admin/apartments/{manualId}/transfer/preview {targetApartmentId, reason}`
     - `POST /api/v1/admin/apartments/{manualId}/transfer`
     - 대상: `source='MANUAL'` 아파트만. 이관 대상은 같은 시군구의 존재하는 다른 아파트.
     - `runExclusive` 안에서 실행:
       - ① 그 수동 단지에 붙은 저장 거래의 `(apt_seq, apt_dong)`마다 수동 규칙 → 대상 아파트를 저장하고, 226 재연결 엔진 `RULE_APPLY`(전체 기간)로 과거 거래까지 옮긴다. 기존 규칙이 그 수동 단지를 가리키면 `RULE_UPDATE`.
       - ② 실거래 외 참조(찜·스터디·리포트·게시글·챗봇·RAG·이미지·결정 기록 등)는 238 `ApartmentReferenceMover`를 재사용해 옮긴다(충돌 규칙 동일).
       - ③ 수동 단지 행을 삭제한다.
       - ④ 이력을 남긴다(재연결 이력 + 이관 이력).
     - 미리보기는 옮길 거래 수(aptSeq별), 만들거나 바꿀 규칙, 테이블별 이전·삭제 수를 반환한다.
  3. **223 수정(PATCH)·등록(`confirmDistinct=true`) 미리보기와 응답에 경고 추가:** "이 변경으로 다음 수집에서 매칭이 바뀔 수 있는 저장 거래 N건". 매칭 키(도로명 키·법정동+단지명 키)가 바뀌거나 같은 키 후보가 생기는 거래 수를 센다. 경고만 하고 막지는 않는다.
  4. **재현 테스트:** 수동 단지 M에 NAME으로 저장된 거래가 있을 때 이관 → 같은 월 TransactionSyncJob 실행 후 거래 행 수와 연결 아파트가 유지되는지 확인.

### D2. 규칙을 만들거나 바꾸는 재연결은 기간 선택 불가 — 담당 226
- **문제(226 M2):** `RULE_APPLY`·`RULE_UPDATE`를 기간 제한으로 실행해도 저장되는 규칙은 (aptSeq, 동) 전체에 걸린다. 다음 수집이 기간 밖 거래를 이력 없이 바꾼다.
- **결정:** `RULE_APPLY`·`RULE_UPDATE`·`RULE_RELEASE`는 `fromYm`/`toYm`을 받지 않는다(값이 오면 400 `RELINK_SCOPE_INVALID`). 기간 선택은 `REMATCH`에만 허용한다. API.md·BATCH_INGEST 16.3의 "기간 밖은 그대로" 문구를 고친다.

### D3. 제외 해제 시 원문으로 결손을 다시 만든다 — 담당 207
- **문제(207 M1):** 제외 규칙이 살아 있는 동안 처음 들어온 거래는 결손 없이 `excluded`로만 세어진다. 해제해도 되돌릴 IGNORED 결손이 없어 복구되지 않고, 최근 3개월 밖이면 영영 빠진다.
- **결정:** 제외 해제 시 범위 안 `transaction_source_record`에서 gap_key별 최신 원문 1건으로 PENDING 결손을 만든다. 이미 저장된 키, 이미 PENDING인 키, 다른 살아 있는 제외에 걸리는 키는 뺀다. 기존 IGNORED 복원과 합쳐 즉시 재처리한다. 응답에 `recreatedFromSource` 건수를 추가한다.

### D4. 배포 시 NAME_PARTIAL 정리는 운영에서 생략 — 담당 226(문서)
- **문제(226 M1, 교차 M3):** 전환 API가 운영 스위치(꺼짐) 뒤에 있어 실행할 수 없다.
- **결정:** 코드는 그대로 둔다. `docs/BATCH_INGEST.md` 16.6과 재적재 runbook에 다음을 명시한다.
  - "운영은 226 배포 뒤 재적재하므로 NAME_PARTIAL 저장 거래가 0건이라 생략한다. 로컬·스위치가 켜진 환경에서만 실행한다."
  - "점검 I12로 0건을 확인한다."

### D5. 검토 필요 결손에 후보 비교 경고 표시 — 담당 207(+226)
- **문제(226 M3):** match-v2에서 부분일치는 `REVIEW_REQUIRED` 결손이 되어 검수 조회(저장 거래 대상)에 나오지 않는다. 주소·연도 차이 경고가 어디에도 보이지 않는다.
- **결정:** 207 결손 묶음·목록 API에서 후보 아파트(`candidateApartmentIds`)마다 원문과 비교해 경고를 붙인다.
  - 원문 도로명 키 ↔ 후보 주소 키 불일치
  - 원문 `buildYear` ↔ 후보 준공연도 3년 이상 차이
  - 경고 계산은 226 `TransactionReviewQueryService` 규칙을 공용으로 빼서 재사용한다.
- AC1(개포자이르네)은 이 경로로 검증한다.

---

## B. 결정 없이 고칠 버그

| 우선 | 담당 | 내용 | 근거 |
|---|---|---|---|
| **High** | 223(+159) | 카카오 약칭 주소("서울 강남구 …")가 도로명 키에서 시도 접두를 떼지 못해, 중복 확인·적재 실패 차단·동기화 보류·실거래 매칭이 모두 놓친다. `RoadAddressKey`가 시도 약칭(서울·부산·대구·인천·광주·대전·울산·세종·경기·강원·충북·충남·전북·전남·경북·경남·제주, "~특별자치도"·"전북특별자치도" 포함)도 떼게 한다. 매처 영향 테스트와 약칭 픽스처 테스트를 추가한다. | 223 리뷰 H1 |
| Medium | 223 | 223 등록·전환·별개 확정·이관을 `runExclusive`로 감싼다. 적재 실행 중이면 409(동기화와의 중복 단지 경쟁 방지). | 교차 M1, 223 L2 |
| Medium | 223 | 전환·별개 확정에서 `existsByComplexCode` → 409 검사를 결손(404) 검사보다 먼저 한다. 정상 상태(K-apt 행 있음·결손 없음) 테스트를 추가한다. | 223 M1 |
| Medium | 207 | 재수집 `startTransactionRecollect`를 `tryLock`으로 바꾸고, 실행 중이면 409 `ADMIN_TRANSACTION_INGEST_RUNNING`. | 교차 M2 |
| Low | 226 | 재시도 시 목표 규칙·아파트가 아직 유효한지 확인하고, 무효면 `FAILED`와 사유를 남긴다. | 226 m3 |
| Low | 226 | 기동 시 정리(`InterruptedExecutionRecovery`)에서 `RUNNING` 재연결 이력을 `FAILED`(interrupted)로 바꾼다. | 226 m4 |
| Low | 226 | 해제 미리보기와 실행 결과의 집계 기준을 맞추거나, 응답에 `recoveredTo` 항목을 추가한다. | 226 m2 |
| Low | 207·226 | `MATCH_RULE_CONFLICT` 응답 키를 하나로 통일하고(`relinkRequest`), 오류 문구를 `RULE_UPDATE` 안내로 고친다. | 226 m1 |
| Low | 207 | 재수집 실패 원인별로 field/코드를 구분한다(기간 오류만 `fromYm`). | 207 m3 |
| Low | 공통 | permitAll 경로와 404 스위치 경로를 상수 하나로 공유하거나 동등성 테스트를 둔다. | 교차 L2 |
| Low | 공통 | 운영 스위치 고정: 운영 프로필에서는 환경변수와 상관없이 꺼지도록 조건을 추가한다(예: `@Profile("prod")`에서 강제 false). 문서의 "환경변수로 못 켬" 문구를 사실에 맞춘다. | 223 L4, 교차 L1 |
| Low | 238 | 미리보기 경고: 흡수 대상을 목표로 한 미완료 재연결(RUNNING/PARTIAL/FAILED)이 있으면 경고한다. | 238 m2 |

---

## C. 문서·기록

- **각 스펙 Spec Change Log에 구현 편차와 위 결정을 기록한다(누락이 많음):**
  - `spec-admin-apartment-registry.md`(223): 03 문서 편차 #1~#11, D1, B의 223 항목
  - `spec-apartment-merge.md`(238): dong_name·created_at, Chunk 끝 재계산, 연쇄 병합, MANUAL 흡수 금지(D1), V44 FK 없는 apartment id 비이전 결정(238 m1), tryLock 409
  - `spec-admin-transaction-gap-link.md`(207): 03 문서 편차 16건, D3, D5
  - `spec-admin-transaction-relink.md`(226): 03 문서 결정 1~16, D2, D4, tryLock(관리자 변경끼리도 409)
- **API.md:**
  - 동시 요청·다른 관리자 변경 중 응답이 409(`tryLock`)라는 점을 반영한다. 238 병합의 404/409 서술(238 M1)과 207 절을 맞춘다.
  - D1 이관 API, D2 기간 제한, D3 응답 필드, D5 경고를 반영한다.
- **`docs/BATCH_INGEST.md`:**
  - 재적재 runbook에 V38~V44·match-v2 동시 배포와 로컬 재실행 시 남는 테이블 안내를 넣는다(교차 M3).
  - 16.6 운영 생략을 명시한다(D4).
  - "I7=0(재적재 완료) 이후에만 관리자 API 사용" 운영 조건을 넣는다(교차 L5).
- **`docs/review/BATCH_INGEST_VERIFICATION.md`:** I1을 `fetched = matched + gap + excluded`로 고친다. I9 절차에서 병합·이관으로 사라진 id를 뺀다(207 m2, 238 m3).
- **`.claude/skills/ssbp-backend/references/batch-ingest.md`:** 223·238·207·226 요약을 추가한다.
- `TradeDuplicateResolver` javadoc의 옛 불변식 표기를 고친다.

---

## D. 검증 (사용자 확인 후 일괄)

- Docker를 켜고 `./gradlew test`와 `./gradlew postgresTest` 전체를 실행한다.
- 특히 확인할 테스트:
  - `Be033ErdV7ConstraintPostgresTest`
  - `ApartmentReferenceCoveragePostgresTest`
  - `IngestConsistencyCheckerPostgresTest`(I1~I12)
  - 잠금·재시작·파이프라인 계열
  - 병합·동기화 별칭
  - 재연결·검수
  - D1·D3 재현 테스트
- 로컬 DB 복제본(V37 상태, 아파트 3,381·거래 약 19.8만)에 Flyway V38~V44를 적용해 성공 여부와 소요 시간을 실측한다.
- 동시성 테스트는 서로 다른 Runner 인스턴스뿐 아니라 같은 JVM(같은 Runner)의 409 경로도 검증한다(207 M3, 238 M1).
