# 03 backend-dev 변경 요약 — S15P31F104-238 (ADMIN-BE-004, 분할 단지 병합)

스펙: `docs/review/spec-apartment-merge.md`(승인본, frozen 블록 미수정). 마이그레이션 번호 V42 재확인(V41 다음, 충돌 없음 → 207은 V43).
223·157~164 미커밋 변경은 되돌리지 않았고, 이미 수정돼 있던 파일에는 238 범위 줄만 더했다.

**경위:** 이전 세션이 2026-10-23 14:28~15:11에 코드·테스트·문서를 대부분 작성하고 changes 파일 없이 끊겼다(파일 수정 시각 기준,
호출자가 알던 14:44 이후에도 `ApartmentMergeService`·Postgres 테스트 2종·Loader Postgres 테스트·문서 3종이 15:11까지 작성됨).
이번 세션은 그 산출물을 스펙(Boundaries·I/O 매트릭스·Contracts·AC)과 스키마에 대조해 검토하고, 컴파일·단위 테스트를 돌리고,
문서 1곳을 보완하고, 이 파일을 썼다. 검토에서 코드 결함은 찾지 못해 코드는 고치지 않았다.

## 변경 파일

### 마이그레이션·설정·공통
- `backend/src/main/resources/db/migration/V42__add_apartment_merge.sql` (신규) — `apartment_kapt_alias`(PK kapt_code, FK apartment, CHECK role·`MANUAL-` 금지·수 0 이상, 부분 UNIQUE 아파트당 PRIMARY 1개, 인덱스), `apartment_merge_history`(BIGINT[]·JSONB 3개, CHECK 흡수 1~5개, FK 없음, 인덱스)
- `backend/src/main/java/com/ssafy/ssabangpalbang/global/error/ErrorCode.java` — `APARTMENT_MERGE_INVALID_TARGET`·`_DISTRICT_MISMATCH`·`_KAPT_INTO_MANUAL`·`_RENTAL_NOT_ALLOWED`(400), `_INGEST_RUNNING`(409)
- `backend/src/main/java/com/ssafy/ssabangpalbang/demoseed/DemoSeedResetService.java` — 보존 목록에 `apartment_kapt_alias`·`apartment_merge_history`(별칭이 지워지면 흡수 단지가 다음 동기화에서 되살아남)
- `backend/src/main/java/com/ssafy/ssabangpalbang/batch/run/IngestJobRunner.java` — `runExclusive(Supplier)`(실행·재시작과 같은 `ReentrantLock` 안에서 실행 중 Job·파이프라인 검사 후 실행), `isIngestActive()`(미리보기 경고용)
- `backend/src/main/java/com/ssafy/ssabangpalbang/batch/run/IngestJobRunningException.java` (신규)

### 병합 API (`backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/merge/`, 신규 패키지)
- `AdminApartmentMergeController.java` — `POST /merge/preview`, `POST /merge`, `GET /{id}/merge-history`, `GET /merge-candidates`(223 `BASE_PATH`·스위치 인터셉터·permitAll 재사용)
- `ApartmentMergeService.java` — 요청 검증 → `runExclusive`(409) → `TransactionTemplate` 안에서 id 순 `FOR UPDATE` → 존재(404)·시군구·KAPT→MANUAL·임대(400) → 별칭 생성 → 참조 이전 → 흡수 행 삭제(건수 불일치 시 예외로 롤백) → 별칭 합계 → 이력. 미리보기는 같은 검증·계산(잠금 없음)+경고 5종. 후보 추천
- `ApartmentReferenceMover.java` — 이전 대상 11개(`PLAIN_TABLES` 8 + 찜·이미지·별칭), 찜/이미지 충돌 규칙, `count`(미리보기)와 `move`가 같은 조건식 공유, `referenceColumns()`(전수 대조 테스트용)
- `ApartmentMergeRepository.java` — 대상 조회/잠금/삭제, 진행 중 리포트·지운 규칙 수, 이력 INSERT·조회(대표 또는 흡수 id), 후보 쿼리(임대 이름 먼저 제외 → 같은 apt_seq·시군구 2개 이상)
- `ApartmentKaptAliasRepository.java` — 별칭 조회·INSERT, 대표 합계 UPDATE(`SUM`, 값이 달라질 때만)
- `MergeStatements.java` — `bigint[]` 바인딩 도우미
- `dto/request/ApartmentMergeRequest.java`, `dto/response/` `ApartmentMergePreviewResponse`, `ApartmentMergeResponse`, `ApartmentMergeHistoryItem`, `AbsorbedApartmentSnapshot`, `ApartmentMergeCandidate`, `MergeWarning`

### 223 관리자 API 연계
- `apartment/admin/domain/KaptAliasRole.java`, `dto/response/KaptAliasItem.java` (신규)
- `apartment/admin/dto/response/AdminApartmentDetailResponse.java` — `kaptAliases`(PRIMARY 먼저, 단지코드 오름차순, 없으면 빈 배열)
- `apartment/admin/dto/response/AdminApartmentResponseCode.java` — 병합 응답 코드 4개
- `apartment/admin/AdminApartmentService.java` — 상세에 별칭 첨부
- `apartment/admin/AdminApartmentRepository.java` — `findKaptAliases`, `findAbsorbedAliasesInDistrict`, K-apt 적재 실패 결손에서 별칭 kaptCode 제외, `existsByComplexCode`가 별칭도 "이미 있음"으로 봄(전환·별개 확정 409)
- `apartment/admin/ApartmentDuplicateChecker.java` — ABSORBED 별칭 이름·주소도 같은 규칙으로 비교, 맞으면 대표 1건(더 강한 키)

### 동기화(158)
- `batch/apartment/ApartmentSyncItem.java` — `AliasUpdate` 추가
- `batch/apartment/ApartmentSnapshotRepository.java` — `findAbsorbedAlias(kaptCode)`
- `batch/apartment/ApartmentSyncProcessor.java` — ABSORBED 단지코드는 기본·상세정보만 읽어 `AliasUpdate`(좌표·수동 보류 없음, 이름 비면 별칭 이름, 기본정보 없으면 `BASIC_INFO_NOT_FOUND`)
- `batch/apartment/ApartmentSyncWriter.java` — Chunk 단지코드의 별칭 1회 조회, 별칭 행 null 유지·변경 시만 UPDATE, ABSORBED는 apartment INSERT 안 함, PRIMARY는 세대수·주차를 뺀 UPSERT, Chunk 끝 대표 합계 재계산, 별칭 코드 결손 `BATCH` 해결, `updated` 카운트(값이 바뀐 단지코드)

### 매칭(159)
- `batch/matching/ApartmentMatchSnapshotLoader.java` — 쿼리 +1(ABSORBED 별칭 + 대표 `district_code`)
- `batch/matching/ApartmentMatchSnapshot.java` — 별칭을 대표 id 후보로 3개 인덱스에 추가(같은 후보 중복 제거, id 오름차순 재정렬), `aliasCount()`
- `batch/matching/ApartmentMatcher.java` — 후보 수를 아파트 id 기준(distinct)으로 셈(대표·별칭이 같은 도로명이어도 모호하지 않음). `MATCHER_VERSION`은 그대로(규칙 불변, 인덱스 내용만 추가)

### 테스트
- `.../quality/Be033ErdV7ConstraintPostgresTest.java` — FK 1, CHECK 4(+정의 조각), 인덱스 3 매니페스트
- `.../apartment/admin/merge/ApartmentReferenceCoveragePostgresTest.java` (신규, postgres) — `pg_constraint`의 `REFERENCES apartment` 전수 = `referenceColumns()`, FK 없는 `*apartment_id*` 컬럼은 병합 이력 2개뿐
- `.../apartment/admin/merge/ApartmentMergeServicePostgresTest.java` (신규, postgres) — AC 수치(실거래 34·스터디 1·리포트 2 이전, 찜 2 이전·1 삭제, 이미지 1 삭제·대표 이미지 유지, 2108 삭제, 별칭 2행, 500세대, 이력 1행·흡수 id로도 조회), 미리보기=실행 건수·무변경, 찜/이미지 이전, MANUAL 흡수(별칭 없음·대표 값 유지·경고), 세대수 NULL 규칙, 이전 대표 흡수(별칭 3개 합), 다른 구·KAPT→MANUAL·임대(양방향) 400 무변경, 없는 id 404, 배치 실행 중 409 무변경+미리보기 경고, 이전 중 예외 주입 롤백(아파트·참조·별칭·이력), 서로 다른 인스턴스 동시 요청 1회 반영·나머지 404, 후보 추천(`11500-49`만, 임대 쌍 제외, 시군구 필터, 무변경), 후보 시군구 형식 400
- `.../batch/apartment/ApartmentSyncAliasPostgresTest.java` (신규, postgres, SpringBootTest) — 병합 후 Job: 흡수 코드 행 없음, PRIMARY 대표값(이름) 갱신, 별칭 2행 갱신, 합계 520·280, 원장 fetched 2·inserted 0·updated 2·gap 0, 카카오 미호출, 재실행 updated 0; 흡수 코드 기본정보 없음 → 결손·행 없음; 병합 후 102동 도로명 거래 → `Matched(대표, ROAD_ADDRESS)`(AC 3)
- `.../batch/matching/ApartmentMatchSnapshotLoaderPostgresTest.java` — 쿼리 3회로 갱신
- `.../batch/matching/ApartmentMatcherAliasTest.java` (신규, 단위 7) — 흡수 도로명 ROAD_ADDRESS, 별칭 없으면 불일치, 같은 도로명 비모호, NAME, 단지 전체 규칙, 별칭 수 집계
- `.../batch/matching/ApartmentMatcherTest.java` — 로더 쿼리 수 3
- `.../apartment/admin/merge/AdminApartmentMergeControllerTest.java` (신규, WebMvc 8), `AdminApartmentMergeControllerDisabledTest.java` (신규, 스위치 꺼짐 404)
- `.../batch/run/IngestJobRunnerExclusiveTest.java` (신규, 단위 2)
- `.../apartment/admin/AdminApartmentControllerTest.java`(상세 별칭 2), `ApartmentDuplicateCheckerTest.java`(별칭 2), `.../batch/apartment/ApartmentSyncProcessorTest.java`(흡수 코드 2)

### 문서
- `docs/API.md` — 활성 API 목록 4행, 223 상세 `kaptAliases`(예·필드 표, 세대수·주차 합계 설명), 중복 확인·전환 절의 별칭 언급, "분할 단지 병합 공통 정책"·Exception 표·검사 순서, 미리보기·실행·이력·후보 4개 절
- `docs/ERD.md` — V42 목록, mermaid 2 테이블, "V42 분할 단지 병합" 제약 표·설명, 데모 리셋 보존·FK 없음 설명
- `docs/BATCH_INGEST.md` — 머리말·1절 표, 8.1 Processor/Writer, 8.6 카운터, 8.9 별칭 연계, **8.10 신설**, 9.1 로더, **9.8 신설**, 12.5 `runExclusive`
  - 이번 세션 보완: 14.2 불변식 9 절차에 "그 사이 병합이 있었으면 `apartment_merge_history.absorbed_apartment_ids`를 빼고 비교" 1문장

## Task별 완료 여부

| Task | 상태 |
| --- | --- |
| [backend] V42, ERD 매니페스트·데모 리셋 | 완료(매니페스트 테스트 미실행) |
| [backend] 참조 이전기·충돌 규칙·스키마 전수 대조 테스트 | 완료(전수 대조 테스트 미실행). 마이그레이션 grep으로 FK 11개 = 이전기 11개 확인 |
| [backend] 병합 서비스·미리보기·이력·API·ErrorCode, `IngestJobRunner.runExclusive` | 완료, 단위·WebMvc 통과 |
| [backend] ApartmentSyncJob 별칭 처리·합계 재계산 | 완료(Processor 단위 통과, Postgres 미실행) |
| [backend] 매처 스냅샷·223 중복 확인 별칭 반영 | 완료, 단위 통과 |
| [backend] 테스트 5종 | 작성 완료(+보조: Disabled 컨트롤러, Exclusive 단위, Loader Postgres 갱신). **Postgres 테스트는 작성만·미실행(사용자 요청)** |
| [docs] API.md, ERD.md, BATCH_INGEST.md | 완료 |

### 스펙 체크 항목별 검토 결과

| 항목 | 결과 |
| --- | --- |
| 이전 대상 전수 | V1(7)·V23·V38·V41·V42 `REFERENCES apartment` 11개 = `referenceColumns()`. UNIQUE에 `apartment_id`가 들어간 것은 찜(UNIQUE)·이미지(PK)·별칭(부분 UNIQUE)뿐이라 나머지는 단순 이전으로 충돌 없음(`apartment_match_rule` 부분 UNIQUE는 `(apt_seq, apt_dong)`만) |
| 찜/이미지 충돌 | 찜: 대표도 찜했거나 다른 흡수 아파트에 더 작은 id 찜이 있으면 삭제, 나머지 이전. 이미지: 대표에 있으면 흡수 쪽 삭제, 없으면 흡수 중 최소 id 1건 이전·나머지 삭제. 객체 파일 미삭제 |
| 임대·다른 구·KAPT→MANUAL 400 | 대표·흡수 모두 `name.contains("임대")` 검사. 대표 `district_code` NULL이면 전부 불일치로 400 |
| 409 배치 차단 | `runExclusive`가 잠금 → 실행 중 Job/파이프라인 → 409. 트랜잭션 커밋까지 잠금 유지 |
| 동시 요청 | id 오름차순 `FOR UPDATE`. 뒤 요청은 앞 커밋 후 흡수 행을 못 봐 404(다중 인스턴스 기준, 단일 JVM이면 `runExclusive`로도 직렬화) |
| 합계 NULL 규칙 | 병합·동기화 모두 SQL `SUM`(값 있는 것만, 모두 NULL이면 NULL), 미리보기는 같은 의미의 Java `sum` |
| 동기화 | ABSORBED INSERT 금지(Processor·Writer 이중), PRIMARY 대표값 갱신(세대수·주차 제외), 합계 재계산, 원장 `updated` = 값이 바뀐 단지코드 |
| 매처 ABSORBED 후보 | 스냅샷 쿼리 +1, 후보 distinct id |
| 후보 추천 임대 제외 | 임대 이름 아파트를 먼저 빼고 같은 apt_seq·시군구 2개 이상만 |
| 캐시 무효화 | Caffeine 캐시 3개 중 아파트 id 키는 `RoutePoiCacheKey(apartmentId, …)`뿐. 대표 좌표는 그대로라 대표 항목은 유효, 흡수 id 항목은 그 id 요청이 404라 쓰이지 않고 TTL로 사라짐 → 무효화 불필요(서비스 Javadoc·API.md에 명시) |
| 223 상세 kaptAliases | 완료 |

## 실행한 명령과 결과

- `cd backend && ./gradlew compileJava compileTestJava` — BUILD SUCCESSFUL(3 tasks up-to-date, 15:13 빌드 산출물 재사용. Postgres 테스트 포함 test 소스 전체 컴파일됨)
- `cd backend && ./gradlew test --tests '*ApartmentMatcher*' --tests '*AdminApartmentMerge*' --tests '*AdminApartmentController*' --tests '*ApartmentSyncProcessor*' --tests '*ApartmentDuplicateChecker*'` — BUILD SUCCESSFUL, **100건 통과, 실패 0, 오류 0, 건너뜀 0**
  - AdminApartmentControllerDisabledTest 2, AdminApartmentControllerTest 16, ApartmentDuplicateCheckerTest 11, AdminApartmentMergeControllerDisabledTest 1, AdminApartmentMergeControllerTest 8, ApartmentSyncProcessorTest 21, ApartmentMatcherAliasTest 7, ApartmentMatcherTest 34
- 추가: `./gradlew test --tests '*IngestJobRunner*'` — **7건 통과**(IngestJobRunnerExclusiveTest 2, IngestJobRunnerPipelineTest 5), 실패 0
- **Postgres 테스트: 작성만·미실행(사용자 요청).** 대신 픽스처 SQL을 V1~V42 스키마(NOT NULL·CHECK·UNIQUE: member, study, field_session, report(V16 `field_session_id` NOT NULL·UNIQUE), post(V6 CHECK), chatbot_conversation, apartment_image(sha256 형식·confidence), match_rule(V40 부분 UNIQUE), link_decision(V41 CHECK))와 대조했고 위반을 찾지 못했다. 사용자가 돌릴 명령:
  - `cd backend && ./gradlew postgresTest --tests '*ApartmentReferenceCoverage*' --tests '*ApartmentMergeService*' --tests '*ApartmentSyncAlias*' --tests '*ApartmentMatchSnapshotLoader*' --tests '*Be033ErdV7Constraint*'`
  - 회귀 권장: `--tests '*ApartmentSyncManualProtection*' --tests '*ApartmentSyncJob*' --tests '*ApartmentSyncWriter*' --tests '*AdminApartmentService*' --tests '*IngestPipeline*'`(Writer·Processor·로더 변경 영향)
- 테스트 통과 여부는 위 단위/WebMvc 107건만 확인했다. Postgres 테스트는 통과했다고 보고하지 않는다.

## 스펙과 다르게 한 결정(근거)

1. **`apartment_kapt_alias.dong_name` 컬럼 추가(유지).** 매처 이름키(`ApartmentNameKey.of(name, dongName)`)와 223 중복 확인이 동 이름 접두사를 떼는 데 동 이름이 필요하다. 없으면 별칭 이름키가 아파트 행 이름키와 다르게 계산돼 NAME 단계 매칭이 어긋난다. 대표 `dong_name`을 쓰면 되지만 같은 시군구 다른 법정동 별칭이 가능해 단지코드별 값으로 둔다. nullable이라 기존 계약에 영향 없음.
2. **`created_at` 컬럼 추가**(별칭). 감사용, 스펙 목록 밖이나 무해.
3. **합계 재계산 시점: Partition 끝 → Chunk 끝.** 같은 Chunk 트랜잭션에서 별칭 갱신과 합계를 함께 커밋하고, 매번 별칭 표 전체로 계산하므로 Partition 종료 시 결과는 같다. Chunk 간 상태·재시작 처리가 필요 없다(BATCH_INGEST 8.10 명시).
4. **흡수 대상이 모두 MANUAL이면 대표 PRIMARY 별칭도 만들지 않고 대표 값을 유지.** I/O 매트릭스 "MANUAL 흡수: 별칭 행 없음"을 따른 해석. 대표가 MANUAL이면 별칭·합계 없음(경고 `REPRESENTATIVE_MANUAL`).
5. **이전 병합의 대표를 흡수하는 경우**: 그 별칭을 모두 새 대표로 옮기고 `ABSORBED`로 바꾼다(스펙에 없던 연쇄 병합 규칙, 이전 대상 표에 `apartment_kapt_alias` 포함).
6. **이미지가 여러 흡수 아파트에 있고 대표에 없으면** 흡수 중 최소 id 1건만 이전, 나머지 삭제(PK 1개 제약).
7. **찜: 같은 회원이 흡수 아파트 여러 개를 찜했으면** 가장 작은 찜 id만 남긴다(UNIQUE).
8. **응답 `moves`에 `apartment_kapt_alias` 키 포함(11개 고정 키).** 새로 만드는 별칭은 세지 않고 기존 별칭 이전만 센다.
9. **미리보기 경고 5종**: `REPRESENTATIVE_MANUAL`, `ABSORBED_MANUAL`, `REPORT_IN_PROGRESS`(흡수 아파트 PENDING·IN_PROGRESS 리포트 — 워커 acquire가 흡수 id로 오면 충돌 가능), `DELETED_MATCH_RULE_MOVED`, `INGEST_RUNNING`.
10. **이력 조회는 흡수 id로도 가능**(`? = ANY(absorbed_apartment_ids)`), 이력 테이블 FK 없음(대표가 이후 흡수돼 지워져도 보존).
11. **`ErrorCode` 404는 기존 `APARTMENT_NOT_FOUND` 재사용**(`data.missingApartmentIds`). 형식 오류는 `COMMON_INVALID_REQUEST`(Bean Validation)·`APARTMENT_MERGE_INVALID_TARGET`(중복·대표 포함).
12. **후보 추천 `districtCode` 생략 시 전체**, 형식 오류 400.
13. **`updated_at`은 참조 이전 시 바꾸지 않음**(게시글·스터디 "수정됨" 표시 보호). 별칭 이동 행만 갱신.
14. **223 연계:** 별칭에 있는 kaptCode로 전환·별개 확정하면 409, K-apt 적재 실패 결손 일치에서 별칭 kaptCode 제외.

## Ask First 질문(고치지 않음)

스키마 FK 전수는 목록과 같아 해당 없음. 다음은 FK가 아니라 **값으로 아파트 id를 담는 곳**이라 이전하지 않았다. 처리 방침을 정해 주세요.

1. **`chatbot_message.sources_json`(JSONB)** — `Source{sourceType, sourceId, …}`에서 `sourceType=APARTMENT`이면 `sourceId`가 apartment id다. 병합 후 흡수 id를 가리키는 과거 답변 출처가 남는다(표시용 링크면 404). 이전할까요, 그대로 둘까요?
2. **`apartment_rag_document`의 `source_id`·`reindex_key`(`APARTMENT:{id}`)** — `apartment_id`는 대표로 옮겼지만 흡수 아파트의 APARTMENT 문서는 `source_id`·`reindex_key`가 흡수 id로 남아, 대표에 APARTMENT 문서가 2개가 된다. 스펙 Deferred "병합 후 RAG 재색인"과 연결된 문제라 손대지 않았다. 병합 시 흡수 APARTMENT 문서를 지울지(재색인 전까지 대표 정보 공백 없음), 남길지, AI 재색인 요청을 보낼지 정해 주세요.
3. **`ingest_gap.reason_detail`의 `candidateApartmentIds=`(223 `MANUAL_DUPLICATE_SUSPECTED`)** — 흡수된 수동 단지 id가 PENDING 결손 후보 목록에 남을 수 있다(관리자 화면에서 그 후보는 404). 병합 때 대표 id로 치환할지, 화면에서 없는 id를 걸러낼지 정해 주세요.
4. `report.result_json`·Kafka `report.requested.v1` 페이로드의 `apartmentId`: 계약상 결과 JSON에는 apartmentId가 없고(요청만), 진행 중 리포트는 미리보기 경고로 안내한다. 이 처리로 충분한지 확인 부탁드립니다.

## 다른 레이어·문서 요청

- **frontend(224 병합 UI):** 계약은 `docs/API.md` "분할 단지 병합" 4개 절 + 223 상세 `kaptAliases`. 미리보기 → 확인 → 실행, 성공 후 흡수 id 화면·캐시 제거(그 id는 404), 409는 "적재 실행 중" 안내 후 재시도.
- **ai(RAG):** 위 Ask First 2. 병합 후 대표 아파트 재색인 정책(스펙 Deferred).
- **`docs/review/BATCH_INGEST_VERIFICATION.md`(담당 밖):** I9 절차(5.2 6·8단계)에 "그 사이 병합이 있었으면 `apartment_merge_history.absorbed_apartment_ids`를 빼고 비교" 문구 추가 요청(BATCH_INGEST.md 14.2에는 반영함).
- **`.claude/skills/ssbp-backend/references/batch-ingest.md`(담당 밖):** "현재 구조"에 238 요약(V42 별칭·병합 이력, 동기화 별칭 처리, 매처 쿼리 3회, `runExclusive`) 추가 요청. 마이그레이션 목록에 V41·V42 반영.
- **207:** 마이그레이션은 V43. 수동 규칙 이전 대상에 지운 규칙도 포함되므로 207 규칙 목록 화면은 대표 id로 보인다. 207에서 수동 재처리 API를 만들면 `runExclusive` 밖이라 병합과 겹칠 수 있다(겹치면 FK 위반으로 그 묶음만 실패) — 필요하면 같은 잠금 사용 검토.

## 남은 이슈

- Postgres 테스트 4종(+매니페스트·Loader) 미실행. 특히 `ApartmentSyncAliasPostgresTest`는 SpringBootTest + Testcontainers라 오래 걸린다.
- 병합 중 다른 요청이 흡수 아파트에 찜·게시글 등을 INSERT하면 `FOR UPDATE`에 막혔다가 커밋 후 FK 위반(500 계열)으로 실패한다. 드문 경쟁이라 별도 처리 안 함.
- 수동 단지(MANUAL)를 흡수하면 그 단지의 세대수는 합계에 들어가지 않는다(K-apt 코드가 없어 별칭이 없음). 미리보기 경고로만 알린다.
