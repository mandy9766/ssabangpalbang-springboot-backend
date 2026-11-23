# 03 backend-dev 변경 요약: S15P31F104-226 (ADMIN-BE-003, 기존 매칭 검수·재연결 API)

스펙: `docs/review/spec-admin-transaction-relink.md`(승인본, frozen 블록 수정 안 함). 마이그레이션 번호 V44를 다시 확인했다(작업 시점 최고 번호 V43, 충돌 없음).
157~164·223·238·207의 미커밋 변경은 되돌리지 않았고, 이미 수정돼 있던 파일에는 226 범위 줄만 더했다.
스펙 원칙은 "207 머지 후 착수"지만 207은 구현을 마치고 커밋하지 않은 상태다. 사용자가 2026-10-23 착수를 지시해 207·238 코드(원문 보관, 규칙·제외 서비스,
`AdminIngestOperations`, `IngestJobRunner.runExclusive`)를 전제로 구현했다.

**테스트는 작성만 하고 실행하지 않았다(사용자 요청).** 실행한 것은 컴파일뿐이다(아래 "실행한 명령").

## 변경 파일

### 마이그레이션·공통
- `backend/src/main/resources/db/migration/V44__add_transaction_link_review_and_relink.sql` (신규)
  - `transaction_link_review`: UNIQUE(apt_seq, apt_dong, apartment_id), 상태·검수자 CHECK, 근거 3컬럼
  - `transaction_relink_history`: operation·status·scope·reason·requested_by·progress·finished CHECK와 `succeeded` CHECK(규칙만 바뀌고 거래 갱신이 끝나지 않으면 SUCCEEDED 불가), 진행 위치 컬럼, 인덱스 2개
  - `transaction_relink_item`: FK history, result·detached CHECK, 인덱스 (history_id, id)·(dedup_key)
  - `transaction_source_record`에 표현식 인덱스 `((payload ->> 'aptSeq'), id)` 추가
- `backend/src/main/resources/db/ops/batch_ingest_consistency_check.sql`: I12(`match_method = 'NAME_PARTIAL'` 저장 거래 0건, 요약 1행) 추가
- `backend/src/main/java/com/ssafy/ssabangpalbang/global/error/ErrorCode.java`
  - 스펙 3개: `RELINK_INGEST_RUNNING`(409), `RELINK_SCOPE_INVALID`(400), `RELINK_HISTORY_NOT_RETRYABLE`(409)
  - 추가 2개: `RELINK_HISTORY_NOT_FOUND`(404), `TRANSACTION_LINK_NOT_FOUND`(404)
  - 문구만 수정: `ADMIN_TRANSACTION_INGEST_RUNNING`·`APARTMENT_MERGE_INGEST_RUNNING`에 "다른 관리자 변경" 추가, `MATCH_RULE_EXISTING_TRANSACTIONS_AFFECTED`에 relinkPreviewPath 안내 추가
- `backend/src/main/java/com/ssafy/ssabangpalbang/auth/config/AuthSecurityConfiguration.java`: `/api/v1/admin/transaction-links(/**)`, `/api/v1/admin/relinks(/**)`를 임시 permitAll에 추가(BE-071 전, 223과 같음)
- `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/AdminApartmentApiConfiguration.java`: 같은 경로에 스위치 인터셉터 적용(꺼지면 404)
- `backend/src/main/java/com/ssafy/ssabangpalbang/demoseed/DemoSeedResetService.java`: V44 테이블 3개를 보존 목록에 추가

### 매처 정책 (match-v2)
- `batch/gap/GapReasonCode.java`: `REVIEW_REQUIRED` 추가
- `batch/matching/ApartmentMatcher.java`: `MATCHER_VERSION = "match-v2"`. 부분일치 단계에서 후보가 있으면 후보 수와 관계없이 `Unmatched(REVIEW_REQUIRED, 후보 id)`를 돌려준다. 지운 규칙의 아파트는 후보에서 빼고, 남는 후보가 없으면 `APARTMENT_NOT_FOUND`(D2 문구)다. `matchByRule(aptSeq, aptDong)`(재연결 규칙 판정용)와 `snapshot()`을 추가했다
- `batch/matching/ApartmentMatchSnapshot.java`: `roadCandidateIds(sggCd, roadNm, bonbun, bubun)` 공개 메서드(검수 경고용)
- `batch/matching/ApartmentMatchSnapshotLoader.java`: `load(UnaryOperator<List<MatchRuleRow>>)` 추가. "규칙을 저장했다면" 기준의 미리보기 스냅샷을 만든다. 쿼리 수는 그대로다
- `batch/matching/ApartmentMatchRuleDeletionService.java`: `payload(AttachedTransaction)`를 public으로 바꿨다(원문 없이 떼어낼 때 같은 형식을 쓴다)
- `batch/transaction/TransactionSyncItem.java`: `Gap.matchingFailure()`가 `REVIEW_REQUIRED`도 true로 본다. 이미 저장된 같은 키 거래는 D2처럼 떼어낸다
- `batch/transaction/TransactionSyncProcessor.java`: `detail(Unmatched)`를 public으로 바꿨다(후보 id 접두 형식 공유). Javadoc 갱신
- 160 Writer·161 재처리는 같은 매처·Processor를 공유하므로 따로 고칠 코드가 없었다(위 `matchingFailure`로 반영된다)

### 동시 실행 차단
- `batch/run/IngestJobRunner.java`: `runExclusive`가 `lock()` 대신 `tryLock()`을 쓴다. 다른 스레드가 잠금을 쥐고 있으면 기다리지 않고 `IngestJobRunningException`을 던진다(jobExecutionId null). 관리자 변경끼리도 한 번에 하나만 실행되고 뒤 요청은 409다. 같은 스레드 안에서 중첩 호출하면 재진입한다
- 207 `AdminMatchRuleService`·`AdminExclusionService`(이미 `AdminIngestOperations.exclusive`로 runExclusive 사용)와 238 `ApartmentMergeService`(runExclusive 사용)는 잠금 코드를 고치지 않았다. 확인만 했다
- `apartment/admin/transaction/AdminIngestOperations.java`: Javadoc만 수정

### 207 연동
- `apartment/admin/transaction/AdminMatchRuleService.java`
  - `EXISTING_TRANSACTIONS_AFFECTED` 409의 `data`에 `relinkPreviewPath`(`/api/v1/admin/relinks/preview`)와 `relinkRequest`(aptSeq, aptDong, target RULE_APPLY) 추가
  - `MATCH_RULE_CONFLICT` 409에도 `relinkPreviewPath`·`relinkRequest`(target RULE_UPDATE) 추가
  - 상수 `RELINK_PREVIEW_PATH` 추가
- `AdminTransactionQueryParameters.java`, `AdminTransactionGapController.java`: reasonCode 안내 문구에 `REVIEW_REQUIRED` 추가

### 검수·재연결 API (`apartment/admin/relink/`, 신규 패키지)
- `domain/`: `RelinkOperation`(RULE_APPLY·RULE_UPDATE·RULE_RELEASE·REMATCH·NAME_PARTIAL_CONVERSION), `RelinkStatus`, `RelinkItemResult`, `LinkReviewStatus`(STALE은 표시 전용), `LinkWarning`
- `dto/request/`: `RelinkRequest`(+`Target`), `NamePartialConversionRequest`, `LinkReviewRequest`
- `dto/response/`: `RelinkResponseCode`, `RelinkPreviewResponse`, `RelinkResultResponse`, `RelinkCounts`(+`Recovery`), `RelinkHistoryItem`, `RelinkItemResponse`, `TransactionLinkItem`, `LinkTransactionItem`, `LinkReviewResponse`
- `RelinkCommand.java`: 입력 검증·정규화(목표별 필수 값, 기간, 해제 기간 금지). 이력 JSON에서 다시 만들 수 있다
- `RelinkJudge.java`: 저장 거래 1건 판정(규칙 → 원문 매처 → 원문 없음). 미리보기와 실행이 같은 코드를 쓴다
- `TransactionRelinkEngine.java`: 미리보기, 실행(규칙 변경 → 500건 묶음 재판정 → 범위 안 PENDING 161 재처리), 재시도, 배포 시 NAME_PARTIAL 전환, 실패 시 PARTIAL·FAILED 기록
- `TransactionRelinkRepository.java`: 범위 거래 조회·잠금, 최근 원문, 연결 갱신, 범위 결손, 결손 payload 교체, 이력·항목
- `TransactionLinkRepository.java`: 연결 목록(연결 동, STALE 판정 SQL, 필터), 원문 표본, 연결 거래, 검수 UPSERT·근거 조회
- `TransactionReviewQueryService.java`, `LinkWarnings.java`: 검수 목록(경고 계산, 경고 필터는 메모리에서 거름), 연결 거래 조회
- `TransactionLinkReviewService.java`: 검수 저장(연결 존재 확인 404, 근거 저장)
- `TransactionRelinkHistoryService.java`: 이력 목록·상세·항목
- `RelinkQueryParameters.java`: 조회 파라미터 검증(400 `COMMON_INVALID_REQUEST`)
- `TransactionLinkController.java`: `GET /api/v1/admin/transaction-links`, `GET /{aptSeq}/transactions`, `PUT /review`
- `TransactionRelinkController.java`: `POST /api/v1/admin/relinks/preview`, `POST /api/v1/admin/relinks`, `POST /{historyId}/retry`, `POST /name-partial-conversion/preview`, `POST /name-partial-conversion`, `GET /api/v1/admin/relinks`, `GET /{historyId}`, `GET /{historyId}/items`

### 테스트 (작성만 함, 실행 안 함)
신규
- `src/test/.../batch/matching/ApartmentMatcherReviewRequiredTest.java` (단위)
  - 개포자이르네 → REVIEW_REQUIRED[개포자이아파트], Processor 결손의 후보 접두와 matchingFailure, 수동 규칙 확정 시 MANUAL_RULE·`matchByRule`
  - 지운 규칙만 후보면 APARTMENT_NOT_FOUND
  - 개포주공6·7은 같은 도로명 키에서 이름으로 6단지(ROAD_ADDRESS), 이름까지 같으면 AMBIGUOUS
- `src/test/.../apartment/admin/relink/LinkWarningsTest.java` (단위): 개포 사례에서 ADDRESS_MISMATCH·BUILD_YEAR_GAP, 경고 없음, 법정동 차이, 후보 2개, 원문 없음
- `TransactionRelinkControllerTest`, `TransactionLinkControllerTest` (WebMvc): 응답 형식, PARTIAL·FAILED 응답 코드, 409·404·400 매핑, 토큰 회원 id
- `TransactionRelinkControllersDisabledTest` (WebMvc): 스위치가 꺼지면 API 11개 모두 404, 서비스 미호출
- `RelinkPostgresFixtures.java`: 서비스 조립과 픽스처(원문·결손·규칙)
- `TransactionRelinkEnginePostgresTest` (postgres)
  - 규칙 적용 100건 전체(미리보기 A→B 100, 결손 1건 복구, 항목 100, 범위 밖 불변)
  - `fromYm=202401`, 동 범위, 같은 키 다른 아파트 409(이력 없음)
  - 규칙 수정, 규칙 해제(원문 없음 3·B 주소 2는 PENDING, C 주소 1은 C로 복구, B 거래 0, 원문 유지, 항목 6)
  - 해제 기간·키 불일치 400
  - 원문 없음(skippedNoSource 5)
  - 3번째 묶음 실패 → PARTIAL(8건만) → 재시도 SUCCEEDED(10건, 항목 중복 없음, attempt 2) → 다시 재시도 409, 없는 이력 404
  - NAME_PARTIAL 20건 전환(원문 15 + 원문 없음 5 → REVIEW_REQUIRED 20, I12 0건, 이력 1건, 재실행해도 대상 0)
- `TransactionLinkReviewPostgresTest` (postgres)
  - 확인 시 근거 저장
  - 원문 추가 → STALE → 다시 확인하면 CONFIRMED(행 1개 유지)
  - 규칙 변경·매처 버전 차이 → STALE
  - 보류·취소, STALE 저장 거부 400, 연결 없음 404
- `TransactionReviewQueryPostgresTest` (postgres): 정렬(부분일치 → 이름 일치), 원문 표본·경고, 필터(방식·버전·원문 유무·경고 2종·검수 상태·STALE), 동 규칙 연결 분리, 연결 거래 원문, 400
- `AdminChangeExclusivityTest` (postgres)
  - TransactionSyncJob 실행 중: 재연결·전환·207 규칙 적용·207 제외·238 병합이 모두 409이고 변경 없음, 미리보기는 `ingestRunning`
  - 재연결 실행 중(묶음 안에서 대기): 207 적용·238 병합·다른 재연결이 기다리지 않고 409, 앞 재연결은 SUCCEEDED

수정
- `batch/matching/ApartmentMatcherTest.java`: 부분일치 테스트 3개를 REVIEW_REQUIRED 기대로 바꿨다(단일·여럿·1자 규칙)
- `batch/matching/ApartmentMatcherAliasTest.java`: 별칭이 없으면 부분일치가 REVIEW_REQUIRED가 되도록 기대값 수정
- `batch/gap/TransactionGapReprocessorTest.java`, `TransactionGapReprocessorPostgresTest.java`, `integration/IngestPipelineIntegrationPostgresTest.java`, `transaction/TransactionSyncJobPostgresTest.java`: 매처 출력 기대값 `match-v1` → `match-v2`(픽스처 INSERT 값은 그대로)
- `batch/run/IngestJobRunnerExclusiveTest.java`: 잠금을 쥔 다른 스레드가 있으면 바로 예외, 같은 스레드 중첩은 재진입하는 테스트 추가
- `batch/integration/IngestConsistencyChecker.java`(INVARIANTS에 I12), `IngestConsistencyCheckSqlFormatTest.java`, `IngestConsistencyCheckerPostgresTest.java`(I12 위반 주입)
- `quality/Be033ErdV7ConstraintPostgresTest.java`: 매니페스트에 FK 1, UNIQUE 1, CHECK 12(+정의 조각), 인덱스 5 추가. V44 위반 DML 테스트 추가
- `apartment/admin/merge/ApartmentReferenceCoveragePostgresTest.java`: FK 없는 `*apartment_id*` 허용 목록에 재연결 항목 2컬럼과 검수 1컬럼 추가

### 문서
- `docs/API.md`
  - 임시 공개 경로 안내, 활성 API 목록 11행 추가
  - 207 공통 정책의 저장 거래·배타 항목 수정, 207 reasonCode·후보 설명 수정, 207 적용 Exception 표에 `relinkPreviewPath`·`relinkRequest` 추가
  - 신규 절: "관리자 기존 매칭 검수·재연결 API 공통 정책"(+`counts`)과 상세 9개 절(이력 상세는 목록 절에 함께)
- `docs/ERD.md`: V44 목록, mermaid(새 테이블 3개와 관계), "V44 기존 매칭 검수·재연결" 제약 표·설명, 데모 리셋 보존·FK 없음 설명
- `docs/BATCH_INGEST.md`
  - 머리말·1절 표, 3.2·4절 사유(`REVIEW_REQUIRED`), 9.2·9.3·9.4·9.5(match-v2), 10.4·10.5, 11.2
  - 12.5(`tryLock`), 14.2 I12, 15.4·15.5
  - **16절 신설**(부분일치 정책, 검수, 엔진, 실패·재시도, 동시 실행, 배포 시 전환 절차, 한계)

## Task별 완료 여부

| Task | 상태 |
| --- | --- |
| [backend] V44, ERD 매니페스트, 데모 리셋 | 완료(매니페스트 테스트 실행 안 함) |
| [backend] 매처 정책 변경(`REVIEW_REQUIRED`, `match-v2`), 160·161 반영 확인 | 완료. 160·161은 같은 매처·`matchingFailure`를 공유해 코드 공유만으로 반영됨을 확인했다 |
| [backend] 재연결 엔진(미리보기·실행·재시도·이력), 검수 상태, 검수 조회 | 완료 |
| [backend] 207·238 변경 작업에 `runExclusive` 적용, 207 409 응답 안내 | 207·238은 이미 적용돼 있어 확인만 했다. 관리자 변경끼리 409가 되도록 runner를 `tryLock`으로 바꿨다(아래 결정 1). 207 409 안내 추가 완료 |
| [backend] 배포 시 `NAME_PARTIAL` 전환 실행 경로 | 완료(전용 API 2개, 엔진 `REMATCH` 경로, 범위 = `match_method='NAME_PARTIAL'`) |
| [backend] 정합성 점검 SQL 항목 추가 | 완료(I12) |
| [backend] 테스트 6종 | 작성 완료(단위 2, WebMvc 3, Postgres 4 + 기존 테스트 기대값 수정). **작성만 하고 실행 안 함(사용자 요청)** |
| [docs] BATCH_INGEST.md, API.md, ERD.md | 완료 |

### AC별 테스트 위치

| AC | 테스트 |
| --- | --- |
| 개포자이르네 → 저장 안 함, REVIEW_REQUIRED 결손에 후보 id, 검수 조회에 주소·연도 경고(확정 수치 아님) | `ApartmentMatcherReviewRequiredTest`, `LinkWarningsTest`, `TransactionReviewQueryPostgresTest`(match-v1 저장분 기준) |
| 개포주공6·7 같은 도로명 키 → 6단지 | `ApartmentMatcherReviewRequiredTest` |
| X 100건 A → ruleApply(B) 전체: 미리보기 A→B 100, 실행 후 B·MANUAL_RULE, SUCCEEDED, 항목 100 / fromYm=202401 | `TransactionRelinkEnginePostgresTest` |
| ruleRelease → 실거래에서 빠짐, PENDING, B 조회 없음, 원문·이력 유지 | 같은 클래스 |
| 3묶음 중 3번째 오류 → 1·2만 반영, PARTIAL → 재시도 SUCCEEDED, 중복 없음 | 같은 클래스(묶음 크기 4, 10건) |
| TransactionSyncJob 실행 중 재연결·207·238 → 409, 변경 없음 | `AdminChangeExclusivityTest` |
| (X,'',B) 확인 후 원문 추가 → STALE | `TransactionLinkReviewPostgresTest` |
| NAME_PARTIAL 20건 전환 → REVIEW_REQUIRED, I12 0건 | `TransactionRelinkEnginePostgresTest`, `IngestConsistencyCheckerPostgresTest`(I12) |
| 스위치 꺼짐 404 | `TransactionRelinkControllersDisabledTest` |

## 실행한 명령과 결과

- `cd backend && ./gradlew compileJava`: 성공(중간 확인 2회)
- `cd backend && ./gradlew compileJava compileTestJava`: 성공(최종. 출력은 경고 Note뿐)
- **테스트는 작성만 하고 실행하지 않았다(사용자 요청).** `./gradlew test`, `postgresTest`, `--tests` 지정 실행 모두 돌리지 않아 통과 여부를 모른다.

## 나중에 돌릴 테스트 명령

- 단위·WebMvc(Docker 불필요):
  `cd backend && ./gradlew test --tests '*ApartmentMatcherReviewRequired*' --tests '*Relink*Controller*' --tests '*TransactionLinkController*' --tests '*LinkWarnings*' --tests '*ApartmentMatcher*' --tests '*IngestJobRunner*' --tests '*TransactionGapReprocessorTest*' --tests '*IngestConsistencyCheckSqlFormat*' --tests '*AdminMatchRuleController*' --tests '*AdminTransactionControllersDisabled*' --tests '*TransactionSyncProcessor*'`
- Postgres(Docker 필요):
  `cd backend && ./gradlew postgresTest --tests '*TransactionRelink*' --tests '*TransactionLinkReview*' --tests '*TransactionReviewQuery*' --tests '*AdminChangeExclusivity*' --tests '*Be033ErdV7Constraint*' --tests '*ApartmentReferenceCoverage*' --tests '*IngestConsistencyChecker*'`
- 회귀 권장(매처 v2, `matchingFailure`, runner `tryLock`, 207 409 data 변경의 영향):
  `cd backend && ./gradlew postgresTest --tests '*TransactionGapReprocessorPostgres*' --tests '*TransactionSyncJob*' --tests '*TransactionSyncWriter*' --tests '*IngestPipelineIntegration*' --tests '*AdminMatchRule*' --tests '*IngestExclusion*' --tests '*ApartmentMergeService*' --tests '*ApartmentSyncAlias*' --tests '*IngestJobRestart*' --tests '*IngestTransactionRecollect*'`
  부분일치로 저장되던 픽스처가 다른 Postgres 테스트에 있으면 이제 결손이 된다. grep으로 확인한 범위에서는 매처 단위 테스트에만 있었다.

## 스펙과 다르게 한 결정(근거)

1. **`IngestJobRunner.runExclusive`를 `tryLock`으로 바꿨다(162·238 코드 변경).** 스펙은 "다른 관리자 변경이 실행 중이면 409"인데, 기존 `lock()`은 뒤 요청을 기다리게 했다(AC "재연결 실행 중 207 규칙 적용 → 409"를 만족하지 못함).
   - 동작 변화 1: 관리자 변경끼리는 대기하지 않고 409가 된다.
   - 동작 변화 2: Job 등록 순간(밀리초)에 겹친 관리자 변경도 409가 된다.
   - 실행·재시작·파이프라인 등록은 여전히 `lock()`이라, 관리자 변경이 끝날 때까지 기다린다.
   - 238·207 테스트의 "서로 다른 인스턴스 동시 요청"은 runner 인스턴스가 각각 달라 영향이 없다.
2. **부분일치 후보가 여러 개여도 `REVIEW_REQUIRED`로 했다**(이전에는 AMBIGUOUS_MATCH). 스펙 "부분일치 단계에서 후보를 찾으면 … (후보 1개여도)"를 단계 전체에 적용한 해석이다. 기존 테스트 기대값을 바꿨다.
3. **배포 시 전환에서 원문 없는 `NAME_PARTIAL` 거래도 결손으로 옮긴다.** 저장 행 값으로 payload를 만들고 `REVIEW_REQUIRED`, 후보 = 붙어 있던 아파트로 둔다.
   - 근거: 일반 재판정은 원문이 없으면 `SKIPPED_NO_SOURCE`라서 AC "20건 → I12 0건"과 Never "부분일치를 정상 거래로 저장·노출하지 않는다"를 지킬 수 없다.
   - 한계: payload에 단지명·도로명이 없어, 다음 결손 재처리(Job 마지막 Step)에서 `APARTMENT_NOT_FOUND`로 바뀌고 후보 id가 빠질 수 있다. 결손은 PENDING으로 남는다(BATCH_INGEST 16.7).
4. **RULE_UPDATE = 옛 규칙 소프트 삭제 + 새 규칙 INSERT.** 행을 직접 UPDATE하지 않았다. 지운 규칙이 "옛 아파트로 자동 매칭하지 않는다" 표시(D2)로 남게 하기 위해서다.
5. **RULE_RELEASE 관련**
   - 기간을 둘 수 없다(400). D2 서비스가 그 규칙으로 붙은 거래를 기간과 관계없이 떼어내기 때문이다.
   - 규칙의 (aptSeq, 동)이 범위와 같아야 한다(수정도 같다, 400).
   - D2가 만든 결손 payload를 원문이 있으면 원문으로 바꾼 뒤 복구 단계(161)를 돌린다. 스펙 "다른 유효 후보가 없으면 결손"의 반대 경우(다른 후보 있음)를 처리하기 위해서다.
6. **연결 동 정의:** 거래 동에 살아 있는 동 규칙이 있으면 그 동, 아니면 `''`다(같은 근거로 붙은 거래를 한 연결로 묶음). 검수 PUT은 목록과 같은 기준으로 연결이 있어야 하고, 없으면 404 `TRANSACTION_LINK_NOT_FOUND`(추가 ErrorCode)다.
7. **검수·이력의 apartment id에는 FK가 없다.** 병합해도 옮기지 않는다. 흡수 아파트의 검수 행은 현재 연결과 맞지 않아 목록에 보이지 않고, 대표 연결은 미검수가 된다. 238 참조 전수 테스트의 "FK 없는 `*apartment_id*`" 허용 목록에 3컬럼을 추가했다.
8. **응답 상태 코드:** 실행·재시도는 동기 실행이라 결과 상태(SUCCEEDED·PARTIAL·FAILED)와 관계없이 HTTP 200이고 응답 `code`(`ADMIN_RELINK_SUCCESS`/`_PARTIAL`/`_FAILED`)로 구분한다. 스펙은 "202/200"이었다.
9. **스펙 Contracts에 없는 엔드포인트를 추가했다:** `GET /relinks/{historyId}`, 전환 미리보기·실행(`/relinks/name-partial-conversion[/preview]`). 스펙은 전환 경로의 API 형태를 정하지 않았다.
10. **재시도 대상:** `PARTIAL`·`FAILED`와, 서버 중단으로 남은 `RUNNING`(잠금을 잡았다는 것은 실행이 끝났다는 뜻, 인스턴스 1개 전제)이다. `SUCCEEDED`만 409다.
11. **항목에 `UNCHANGED`·`SKIPPED_NO_SOURCE`도 기록한다.** `RELINKED`는 아파트가 바뀐 경우만이다. 같은 아파트에서 매칭 방식·버전만 바뀐 경우는 행을 갱신하지만 `UNCHANGED`로 센다.
12. **복구 범위:** payload의 aptSeq(+동)과 계약월이 기간 안인 PENDING 결손이다(`byGapIds`). 방금 2단계에서 떼어낸 결손도 포함돼 `retry_count`가 1 오를 수 있다(값은 같다).
13. **`sourceAvailable` 의미:** true는 연결의 모든 거래에 원문이 있음, 필터 false는 원문 없는 거래가 하나라도 있음이다. 응답에 `sourceMissingCount`를 함께 준다.
14. **`ADDRESS_MISMATCH` 기준**
    - 아파트에 지번 주소 컬럼이 없어 원문 `jibun`은 비교하지 않는다(표본으로만 노출).
    - 도로명은 매처 스냅샷의 도로명 키 후보(흡수 별칭 포함)에 그 아파트가 있는지로 본다.
    - 원문 법정동 ≠ 아파트 법정동이어도 경고한다.
15. **미리보기 응답에 필드를 더했다:** `targetTransactions`, `unchangedCount`, `detachReasons`, `ruleId`, `ingestRunning`(스펙 4필드 외).
16. 207 제외 생성의 저장 거래 409에는 재연결 안내를 붙이지 않았다. 스펙은 규칙 적용만 언급했고, 제외는 재연결 목표가 아니다.

## Ask First 질문(고치지 않았거나 보고만 함)

1. **[207·238 코드 변경 보고]** 잠금 적용을 위해 207 서비스 코드는 고치지 않았다(이미 runExclusive 사용). 고친 것은 공통 `IngestJobRunner.runExclusive`(결정 1)와 207 409 응답 data 추가, 에러 문구다.
   - 동작 변경: 207·238 변경 API가 다른 관리자 변경 중이면 대기하지 않고 409다.
   - 이 동작을 스펙 Spec Change Log에 남길지 확인 부탁드립니다.
2. **[배포 시 NAME_PARTIAL 건수]** 운영 DB에서 실측하지 못했다. 전환 미리보기 API로 확인할 수 있다. 운영 재적재를 226 배포 뒤에 하면 0건이다. 수천 건 이상이면 동기 실행 시간이 길어지므로 실행 전에 알려 주세요.
3. **[원문 없는 저장 거래와 rematch]** 207 배포 전 저장분은 원문이 없어 규칙 없는 재판정이 모두 `skippedNoSource`다. 재적재 또는 207 `recollect`를 먼저 할지 운영 순서를 정해 주세요. 미리보기의 `skippedNoSource`, 검수의 `sourceAvailable`로 볼 수 있다.
4. **[결정 3 확인]** 원문 없는 `NAME_PARTIAL`을 저장 행 값으로 결손 처리하는 방식이 괜찮은지 확인 부탁드립니다. 후보 id가 다음 재처리에서 빠질 수 있다. 대안: 전환 전에 그 월을 recollect해서 원문을 먼저 채운다.
5. **[결정 7]** 병합 후 흡수 아파트 검수 행을 대표로 옮기지 않고 다시 검수하게 둔 방침이 괜찮은지 확인 부탁드립니다.
6. BE-071은 아직 머지되지 않아 해당 없다(가드 적용 범위는 223·207·238과 함께 Deferred).

## 다른 레이어·문서 요청

- **frontend(227 검수·재연결 화면):** 계약은 `docs/API.md` "관리자 기존 매칭 검수·재연결 API". 확인할 점:
  - 경고는 "확인 필요"로만 표시하고 건수를 오매칭 수로 쓰지 않는다
  - `STALE`이면 재검수를 안내한다
  - 미리보기 → 확인 → 실행 순서. `PARTIAL`·`FAILED`(HTTP 200, code로 구분)에는 재시도 버튼을 둔다
  - 409 `RELINK_INGEST_RUNNING`이면 잠시 뒤 재시도를 안내한다
  - `skippedNoSource > 0`이면 재수집을 안내한다
  - 207 화면은 409 `relinkPreviewPath`·`relinkRequest`로 재연결 화면에 연결한다
  - 결손 사유 `REVIEW_REQUIRED`의 후보 id는 207 묶음·목록 화면에 나온다
- **`docs/review/spec-admin-transaction-relink.md`(spec-planner 소관):** Spec Change Log에 결정 1·2·3·5·8·9를 반영하고, Code Map에 `TransactionLinkController`·`TransactionRelinkHistoryService`·`RelinkJudge`·`LinkWarnings`를 추가해 주세요.
- **`docs/review/BATCH_INGEST_VERIFICATION.md`(담당 밖):** I12 항목과 배포 시 전환 절차(BATCH_INGEST 16.6) 추가 요청.
- **`.claude/skills/ssbp-backend/references/batch-ingest.md`(담당 밖):** "현재 구조"에 226 요약 추가와 마이그레이션 목록 V41~V44 갱신 요청. 요약에 넣을 것: match-v2 부분일치 보류, `apartment/admin/relink/` 엔진, `runExclusive` tryLock, I12.
- **infra:** 없음(스위치는 223과 같다).

## 남은 이슈

- 모든 테스트를 실행하지 않았다(위 명령). Postgres 4종은 Testcontainers라 Docker가 필요하다.
- 검수 목록 성능: 저장 거래 전체를 연결로 묶고 거래마다 원문 키를 확인한다. 실측하지 않았다. 운영 데이터(약 24만 건)에서 느리면 시군구 필터를 필수로 하거나 집계 테이블이 필요하다(Deferred).
- 재연결은 동기 실행이라 큰 범위(전환 대상이 많을 때)는 HTTP 요청 시간이 길어질 수 있다(스펙 Deferred: 비동기·진행률).
- `RelinkPostgresFixtures`는 D2 삭제 서비스를 프록시 없이 만든다. 엔진의 규칙 트랜잭션(TransactionTemplate) 안에서 불려 같은 트랜잭션에 참여한다는 전제다.
