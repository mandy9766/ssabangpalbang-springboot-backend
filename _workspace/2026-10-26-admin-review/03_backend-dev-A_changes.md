# 03 backend-dev A 변경 요약: 2026-10-26 관리자 BE 검토 반영 (223·238 + RoadAddressKey)

입력: `fix-request.md`(D1~D5 확정), `00_input_request.md`. 담당: D1(223 삭제·이관, PATCH/등록 경고, 238 MANUAL 흡수 금지), B High(RoadAddressKey),
B Medium 2건(223 runExclusive, 전환·별개 확정 409 순서), B Low(238 미완료 재연결 경고).
작업 트리(미커밋) 위에서 고쳤다. B가 같은 시간에 고친 파일(ErrorCode, RelinkCounts 등)은 되돌리지 않았고, 공유 파일은 다시 읽은 뒤 작은 범위로만 고쳤다.

**테스트는 작성만 하고 실행하지 않았다(지시).** 실행한 것은 `./gradlew compileJava compileTestJava`뿐이다(아래).

## 항목별 상태

| # | 항목 | 상태 |
| --- | --- | --- |
| 1 | D1 223 수동 단지 삭제·이관 API(미리보기·실행, V45 이력) | 완료(컴파일), 테스트 작성(단위·WebMvc·Postgres 재현) |
| 2 | D1 223 PATCH·`confirmDistinct` 등록 매칭 영향 경고 | 완료. 중복 확인 미리보기(`DUPLICATE_SUSPECTED`)에도 같은 경고 |
| 3 | D1 238 MANUAL 흡수 400 `APARTMENT_MERGE_MANUAL_NOT_ALLOWED`, 미리보기·후보 반영, 기존 테스트 수정 | 완료 |
| 4 | B High `RoadAddressKey` 시도 약칭 제거 + 카카오 픽스처 테스트, 매처·보류·중복 확인 테스트 | 완료 |
| 5 | B Medium 등록·전환·별개 확정·이관 `runExclusive` → 409 | 완료(신규 `ADMIN_APARTMENT_INGEST_RUNNING`) |
| 6 | B Medium 전환·별개 확정 `existsByComplexCode` 409를 결손 404보다 먼저 + 실제 상태 테스트 | 완료 |
| 7 | B Low 238 미리보기 경고: 흡수 아파트 대상 미완료 재연결 | 완료(`UNFINISHED_RELINK`) |

## 변경 파일

### 공통·마이그레이션
- `backend/src/main/resources/db/migration/V45__add_apartment_transfer_history.sql` (신규) — `apartment_transfer_history`(수동·대상 id FK 없음, 스냅샷·규칙/재연결 단계·relink_history_ids·이전/삭제 수·사유·처리자), CHECK 2(대상≠수동, 사유 1~500자), 인덱스 2
- `backend/src/main/java/com/ssafy/ssabangpalbang/global/error/ErrorCode.java` — 한 블록(238 블록 바로 뒤, "2026-10-26 검토 반영(223·238)") 5개: `APARTMENT_MERGE_MANUAL_NOT_ALLOWED`(400), `ADMIN_APARTMENT_INGEST_RUNNING`(409), `APARTMENT_TRANSFER_NOT_MANUAL`(409), `APARTMENT_TRANSFER_INVALID_TARGET`(400), `APARTMENT_TRANSFER_DISTRICT_MISMATCH`(400)
- `backend/src/main/java/com/ssafy/ssabangpalbang/demoseed/DemoSeedResetService.java` — 보존 목록에 `apartment_transfer_history`, Javadoc
- `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/dataload/support/RoadAddressKey.java` — 시도 정규식에 `특별자치도`와 약칭 17개(서울~제주) 추가, Javadoc

### 223 관리자 아파트
- `apartment/admin/AdminApartmentService.java` — 생성자에 `IngestJobRunner`·`ManualMatchingImpactCalculator` 추가. 등록·전환·별개 확정 트랜잭션을 `runExclusive`로 감쌈(카카오 호출은 밖) → 409 `ADMIN_APARTMENT_INGEST_RUNNING`. 전환·별개 확정에서 `existsByComplexCode` 409를 보류 결손 404보다 먼저. 중복 확인(`DUPLICATE_SUSPECTED`)·`confirmDistinct` 등록·PATCH 응답에 `matchingWarning`
- `apartment/admin/ManualMatchingImpactCalculator.java` (신규) — 변경 전·후 스냅샷(같은 시군구 아파트·흡수 별칭·전체 규칙, 이 단지만 전/후 값)으로 자동 매칭 저장 거래(수동 규칙 제외)를 최근 원문으로 다시 매칭해 연결 아파트가 달라지는 수를 셈. 원문 없는 거래는 이 단지 거래이고 그 방식 키가 바뀌면 셈. 키가 그대로면 계산 안 함
- `apartment/admin/MatchingImpactRepository.java` (신규) — 시군구 범위 아파트·별칭·규칙, 자동 매칭 거래 + `LATERAL` 최근 원문 스트리밍
- `apartment/admin/AdminApartmentRepository.java` — `findDongName(legalDongCode)`(중복 확인 요청에 동 이름이 없어 경고 계산용), 상세 매퍼에 새 필드 null
- `apartment/admin/dto/response/MatchingImpactWarning.java` (신규), `AdminApartmentDetailResponse.java`(`matchingWarning` + `withMatchingWarning`), `ApartmentDuplicateCheckResponse.java`(`matchingWarning` + `withMatchingWarning`), `AdminApartmentResponseCode.java`(이관 응답 코드 3개)

### 223 수동 단지 삭제·이관 (신규 패키지 `apartment/admin/transfer/`)
- `AdminApartmentTransferController.java` — `POST /api/v1/admin/apartments/{manualApartmentId}/transfer/preview`, `POST …/transfer`. 미완료면 HTTP 200 + `ADMIN_APARTMENT_TRANSFER_INCOMPLETE`
- `ApartmentTransferService.java` — 검증(404/409 MANUAL 아님/400 같은 id·다른 구) → 계획(아래) → (실행) 전 단계 엔진 미리보기로 사전 검사 → 단계마다 `TransactionRelinkEngine.execute`(전체 기간) → 하나라도 SUCCEEDED가 아니면 멈추고 삭제 안 함(PARTIAL/FAILED) → 한 트랜잭션에서 두 행 id순 잠금·재검증 → `ApartmentReferenceMover.move` → 수동 행 삭제 → V45 이력. 전체를 `runExclusive` 안에서(엔진은 같은 스레드 재진입)
  - 계획: aptSeq마다 단지 전체 규칙이 M을 가리키면 `RULE_UPDATE('')`, 아니고 동 없는 거래가 있으면 `RULE_APPLY('')`; 동 규칙이 M을 가리키면 그 동 `RULE_UPDATE`; 규칙 없는 동은 단지 전체 단계가 없을 때만 `RULE_APPLY(동)`(대상을 가리키는 동 규칙은 재사용 APPLY). 다른 아파트를 가리키는 같은 키 규칙은 엔진이 409 `MATCH_RULE_CONFLICT`
  - 미리보기: 총·aptSeq별 거래 수, aptSeq 없는 거래 수, 단계별 엔진 미리보기(changes 등), `mover.count`(apartment_transaction은 남아 바로 옮길 수로 대체), 경고 7종(`OTHER_APARTMENT_TRANSACTIONS_MOVED`, `TRANSACTIONS_NOT_TO_TARGET`, `TRANSACTIONS_WITHOUT_APT_SEQ`, `DELETED_MATCH_RULE_MOVED`, `REPORT_IN_PROGRESS`, `UNFINISHED_RELINK`, `INGEST_RUNNING`)
- `ApartmentTransferRepository.java` — `(apt_seq, apt_dong)`별 거래 수, 살아 있는 규칙, 이력 INSERT
- `dto/request/ApartmentTransferRequest.java`, `dto/response/ApartmentTransferPreviewResponse.java`, `ApartmentTransferResponse.java`, `TransferWarning.java`

### 238 병합
- `apartment/admin/merge/ApartmentMergeService.java` — 흡수 대상에 MANUAL이 있으면 400 `APARTMENT_MERGE_MANUAL_NOT_ALLOWED`(`data.manualApartmentIds`, `transferPath`), 검사 순서: 시군구 → MANUAL 흡수 → KAPT→MANUAL → 임대. 경고에서 도달 불가가 된 `REPRESENTATIVE_MANUAL`·`ABSORBED_MANUAL` 제거, `UNFINISHED_RELINK` 추가
- `apartment/admin/merge/ApartmentMergeRepository.java` — `countUnfinishedRelinks(ids)`(RUNNING/PARTIAL/FAILED 중 목표 JSON `apartmentId` 또는 이력 `rule_id` 규칙의 아파트가 대상), 후보 쿼리에 `a.source = 'KAPT'`
- `apartment/admin/merge/dto/response/MergeWarning.java` — 상수 정리(`UNFINISHED_RELINK` 추가, MANUAL 경고 2개 삭제)

### 테스트 (작성만, 실행 안 함)
- 신규 `apartment/admin/transfer/ApartmentTransferServiceTest.java`(단위): 계획(RULE_APPLY 단지 전체가 동을 덮음, 동 규칙 RULE_UPDATE, 단지 전체 규칙 RULE_UPDATE, 기간 null, 사유 접두), 미완료 시 삭제 안 함(PARTIAL/FAILED), 같은 id 400(잠금 안 잡음), KAPT 409·다른 구 400, 실행 중 409
- 신규 `apartment/admin/transfer/AdminApartmentTransferControllerTest.java`(WebMvc): 미리보기 형식, 완료/미완료 코드, 토큰 없이 200(permitAll)·토큰 회원 id, 검증 400, 오류 매핑
- 신규 `apartment/admin/transfer/AdminApartmentTransferControllerDisabledTest.java`: 스위치 꺼짐 404·서비스 미호출
- 신규 `apartment/admin/transfer/AdminApartmentTransferPostgresTest.java`(`@Tag("postgres")`, SpringBootTest + TransactionSyncJob): **D1 재현** — M에 NAME 저장 거래 3건 → 미리보기 → 이관(찜 이전, 이력, 규칙) → 같은 월 재수집 후 3건 모두 대상·MANUAL_RULE, PENDING 결손 0. 규칙이 M을 가리키면 RULE_UPDATE·지운 옛 규칙도 이전·재수집 유지
- 신규 `apartment/admin/ManualMatchingImpactCalculatorTest.java`(단위): 같은 도로명 신규 등록 시 원문 이름이 같은 거래만 셈, 키 불변이면 조회 없음, 원문 없는 도로명 거래만 셈, 이름 변경
- 수정 `apartment/admin/AdminApartmentServicePostgresTest.java`: 생성자 변경, 실재 K-apt 행 + 결손 없음 → 전환·별개 확정 409(404 아님), 실행 중 등록·전환·별개 확정 409·무변경, PATCH 경고(키 불변 null / 도로명 변경 2건 withoutSource), 확인 등록·중복 확인 경고(fromOther 1)
- 수정 `apartment/admin/AdminApartmentControllerTest.java`: 상세 헬퍼 인자, 수정 응답 `matchingWarning`, 별개 확정 409 2종
- 수정 `apartment/admin/ApartmentDuplicateCheckerTest.java`: 카카오 약칭 입력 ↔ 정식 주소 ROAD_ADDRESS·K-apt 적재 실패 일치
- 수정 `apartment/admin/merge/ApartmentMergeServicePostgresTest.java`: MANUAL 흡수 테스트를 400·무변경으로 교체, 수동 대표+수동 흡수 400, `UNFINISHED_RELINK` 경고(PARTIAL 1건만, SUCCEEDED·대표 대상 제외), 후보에서 수동 단지 제외, cleanup에 relink history
- 수정 `apartment/admin/merge/AdminApartmentMergeControllerTest.java`: 400 `APARTMENT_MERGE_MANUAL_NOT_ALLOWED` 매핑
- 수정 `apartment/admin/merge/ApartmentReferenceCoveragePostgresTest.java`: FK 없는 `*apartment_id*` 허용 목록에 V45 2컬럼
- 수정 `apartment/dataload/support/RoadAddressKeyTest.java`: 카카오 약칭 18쌍(Parameterized), 옛 도 이름 ↔ 특별자치도, 약칭 ↔ fromParts
- 수정 `batch/matching/ApartmentMatcherTest.java`: 약칭 주소 수동 단지 ROAD_ADDRESS, 약칭·정식 같은 도로명 키(이름으로 확정 / AMBIGUOUS)
- 수정 `batch/apartment/ApartmentSyncProcessorTest.java`: 약칭 주소 수동 단지도 도로명 키로 보류
- 수정 `quality/Be033ErdV7ConstraintPostgresTest.java`: V45 CHECK 2(+조각)·인덱스 2

### 문서 (223·238 절만)
- `docs/API.md`: 활성 API 2행, 공통 정책(삭제 예외, 동시 실행 409, 도로명 키 약칭), 상세 `matchingWarning`, 중복 확인 "매칭 영향 경고" 소절·필드, 등록·수정·전환·별개 확정 처리 순서·409, **신규 2절**(수동 단지 삭제·이관 미리보기·실행), 병합 공통 정책(MANUAL 흡수 금지), 병합 Exception·검사 순서, 경고 표(`UNFINISHED_RELINK`), 후보(수동 제외)
- `docs/ERD.md`: V45 목록, mermaid `APARTMENT_TRANSFER_HISTORY`, 데모 리셋 보존·FK 없음 문장, "V45 수동 단지 삭제·이관 이력" 절
- `docs/BATCH_INGEST.md`: 머리말·1절 표(V45), 3.2 도로명 키 시도 약칭, 8.9(409 순서, runExclusive, PATCH 경고, "수동 단지 삭제·이관" 소절), 8.10(MANUAL 흡수 금지), 12.5(223 작업도 같은 잠금)

## 실행한 명령

- `cd backend && ./gradlew compileJava compileTestJava` — **BUILD SUCCESSFUL**(경고 Note만). 중간에 B의 `RelinkCounts` 필드 추가(`recoveredTo`)로 내 테스트가 깨져 `RelinkCounts.EMPTY`로 바꿨다.
- 테스트 미실행(지시). 나중에 돌릴 명령:
  - 단위·WebMvc: `./gradlew test --tests '*RoadAddressKey*' --tests '*ApartmentMatcher*' --tests '*ApartmentSyncProcessor*' --tests '*ApartmentDuplicateChecker*' --tests '*ManualMatchingImpactCalculator*' --tests '*ApartmentTransferService*' --tests '*AdminApartmentTransferController*' --tests '*AdminApartmentController*' --tests '*AdminApartmentMergeController*'`
  - Postgres: `./gradlew postgresTest --tests '*AdminApartmentTransferPostgres*' --tests '*AdminApartmentServicePostgres*' --tests '*ApartmentMergeServicePostgres*' --tests '*ApartmentReferenceCoverage*' --tests '*Be033ErdV7Constraint*' --tests '*ApartmentSyncManualProtection*'`

## fix-request와 다르게 하거나 해석한 점

1. **이관 이력은 새 표(V45 `apartment_transfer_history`).** `apartment_merge_history`는 사유·재연결 단계 컬럼이 없고 병합 이력 API에 섞여 보이므로 쓰지 않았다. 재연결이 끝나지 않아 수동 단지를 지우지 않은 경우에는 이관 이력 행이 없다(재연결 이력만 남는다).
2. **이관은 한 트랜잭션이 아니다.** 226 엔진이 500건 묶음마다 커밋하므로, 규칙·재연결 단계는 각자 커밋하고 마지막 참조 이전·삭제·이력만 한 트랜잭션이다. 단계가 SUCCEEDED가 아니면 멈추고 HTTP 200 `status=PARTIAL|FAILED`(`ADMIN_APARTMENT_TRANSFER_INCOMPLETE`)로 돌려준다. 재실행하면 남은 거래만 다시 계획한다. 중간 단계의 규칙 충돌로 일부만 옮기지 않도록 실행 전에 모든 단계를 엔진 미리보기로 검사한다(그래도 엔진 실행이 예외를 던지면 앞 단계는 커밋된 채 예외가 전달된다).
3. **단지 전체 규칙이 동을 덮는다.** "(apt_seq, apt_dong)마다 규칙"을 그대로 하면 동 없는 거래가 있을 때 단지 전체 규칙과 동 규칙이 중복된다. 단지 전체 단계가 있으면 규칙 없는 동은 따로 만들지 않는다(엔진 범위 `aptDong=''`가 aptSeq 전체). 단지 전체 규칙은 같은 aptSeq의 다른 아파트 거래도 옮길 수 있어 미리보기 경고 `OTHER_APARTMENT_TRANSACTIONS_MOVED`로 알린다.
4. **지운 규칙 이전.** `RULE_UPDATE`가 남긴 옛 규칙(수동 단지 가리킴, 소프트 삭제)도 238 이전 규칙대로 대상 아파트로 옮겨진다(삭제하지 않으면 FK로 수동 단지를 지울 수 없음). 그 aptSeq(+동)의 살아 있는 규칙을 나중에 해제하면 대상에 자동 매칭되지 않는다 — `DELETED_MATCH_RULE_MOVED` 경고.
5. **경고 범위.** fix-request "PATCH·등록(confirmDistinct=true) 미리보기와 응답": PATCH 미리보기 API는 없어 응답에만 붙였고, 등록 미리보기는 중복 확인(`DUPLICATE_SUSPECTED`일 때)에 붙였다. `NO_CANDIDATE` 등록은 계산하지 않는다(null). 0건이면 null.
6. **경고 계산 방식.** 키 비교만으로는 "다른 단지에 이름으로 붙어 있는데 원문 도로명이 새 단지와 같은 거래"를 놓쳐서, 159 매처로 변경 전·후 스냅샷을 각각 만들어 원문을 다시 매칭한다. 원문 없는 거래(207 이전 저장분)는 이 단지 거래만 키 변경으로 센다(다른 단지의 원문 없는 거래는 셀 수 없음). 중복 확인 요청에는 동 이름이 없어 그 법정동 아파트의 최빈 `dong_name`을 쓴다.
7. **이관 409 코드.** 등록·전환·별개 확정·이관 모두 신규 `ADMIN_APARTMENT_INGEST_RUNNING`(207의 `ADMIN_TRANSACTION_INGEST_RUNNING`과 같은 문구·형식). 병합은 기존 `APARTMENT_MERGE_INGEST_RUNNING` 유지.
8. **`matcher_version` 올리지 않음.** `RoadAddressKey` 변경은 정식 시도 주소(K-apt)의 키를 바꾸지 않고, 약칭 주소의 잘못된 키만 고친다. 버전을 올리면 다른 Postgres 테스트의 `match-v2` 기대값과 226 STALE 판정이 모두 흔들려 보류했다(사용자 판단 필요 시 C/B와 협의).
9. **이관 대상 조건.** 대상은 K-apt·수동 모두 허용(fix-request "같은 시군구의 존재하는 다른 아파트"). 대상 이름에 `임대`가 있어도 막지 않았다(병합 규칙은 적용 안 함).
10. 보안 permitAll·스위치: 새 경로가 `/api/v1/admin/apartments/**` 아래라 `AuthSecurityConfiguration`·`AdminApartmentApiConfiguration`을 고치지 않았다(기존 패턴이 덮음). 토큰 없이 200(WebMvc)·스위치 꺼짐 404(Disabled) 테스트로 확인하도록 했다.

## 다른 에이전트 요청

- **C(문서·공통 보안):**
  - `docs/review/spec-admin-apartment-registry.md` Spec Change Log: 위 1~10, Code Map에 `transfer/` 패키지·`ManualMatchingImpactCalculator`·`MatchingImpactRepository`·V45 추가.
  - `docs/review/spec-apartment-merge.md`: MANUAL 흡수 금지 반영(I/O 매트릭스 "MANUAL 흡수" 행은 이제 400), 경고 `UNFINISHED_RELINK`, 후보 MANUAL 제외.
  - `docs/review/BATCH_INGEST_VERIFICATION.md` I9: 사라진 id에서 `apartment_merge_history.absorbed_apartment_ids`와 함께 `apartment_transfer_history.manual_apartment_id`도 뺀다.
  - `.claude/skills/ssbp-backend/references/batch-ingest.md`: V45, 이관 흐름, `RoadAddressKey` 약칭, `ADMIN_APARTMENT_INGEST_RUNNING` 요약.
  - permitAll 경로와 스위치 경로 공유 상수/동등성 테스트(B Low 공통)를 만들 때 이관 경로는 이미 `/api/v1/admin/apartments/**`에 포함된다.
- **B(207·226):**
  - 이관은 `TransactionRelinkEngine.preview(RelinkRequest)`·`execute(RelinkRequest, Long)`과 `RelinkRequest(aptSeq, aptDong, fromYm, toYm, Target(type, apartmentId, ruleId), reason)`, `RelinkPreviewResponse`의 `targetTransactions/changes/unchangedCount/detachCount/pendingRecoverable/skippedNoSource/ruleId`, `RelinkResultResponse(historyId, status, counts, ruleId)`, `RelinkCounts.EMPTY`에 의존한다. 이 시그니처를 바꾸면 알려 주세요. `fromYm`·`toYm`은 null로 보낸다(D2와 맞음).
  - 226 재시도 검증(목표 아파트 유효성, B Low)을 넣을 때 이관으로 지워진 수동 단지를 목표로 한 미완료 재연결은 `FAILED`가 되는 게 맞다(이관·병합 미리보기는 `UNFINISHED_RELINK`로 미리 경고한다).
- **frontend(224):** 이관 API 계약은 `docs/API.md` "수동 단지 삭제·이관 미리보기/실행". `matchingWarning`(상세·중복 확인 응답)은 null 가능.

## 남은 이슈

- 모든 테스트 미실행. 특히 `AdminApartmentTransferPostgresTest`는 SpringBootTest + TransactionSyncJob 실행이라 느리고, 엔진·Job 실제 경로를 처음 묶어 보는 테스트다.
- 매칭 영향 경고는 시군구 전체 자동 매칭 거래를 원문과 함께 읽는다(관리자 요청 1회당 강남구 수천~수만 건 예상, 실측 안 함).
- 이관 미리보기의 단계별 엔진 미리보기는 각자 현재 규칙 + 그 단계 가정 규칙으로 계산하므로, 여러 단계를 합친 최종 결과와 미세하게 다를 수 있다(동 규칙 우선이라 범위가 겹치지 않게 계획해 실제로는 같다).
- 이관 뒤 `ingest_gap.reason_detail`의 `candidateApartmentIds`·`transaction_link_review`에 수동 단지 id가 남는다(병합과 같은 처리, 옛 기록).
