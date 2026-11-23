# 03 backend-dev 변경 요약 — S15P31F104-207 (ADMIN-BE-002, 실거래 원본 보관·미매칭 수동 연결 API)

스펙: `docs/review/spec-admin-transaction-gap-link.md`(승인본, frozen 블록 미수정). 마이그레이션 번호 V43 재확인(작업 시점 최고 V42, 충돌 없음).
157~164·223·238 미커밋 변경은 되돌리지 않았고, 이미 수정돼 있던 파일에는 207 범위 줄만 더했다.
스펙은 "238 머지 후 착수"가 원칙이지만 238은 구현 완료·미커밋 상태이고 사용자가 2026-10-23 착수를 지시해 238 코드(별칭, 병합, 매처 별칭 후보,
`IngestJobRunner.runExclusive`)를 전제로 구현했다.

**테스트: 작성만·미실행(사용자 요청).** 실행한 것은 컴파일뿐이다(아래 "실행한 명령").

## 변경 파일

### 마이그레이션·공통 설정
- `backend/src/main/resources/db/migration/V43__add_transaction_source_and_exclusion.sql` (신규) — `transaction_source_record`(content_hash UNIQUE·형식 CHECK, seen_count ≥ 1, 인덱스 dedup_key·gap_key·(lawd_code, deal_ym)), `ingest_exclusion_rule`(scope·대상·사유·처리자·삭제 CHECK, 살아 있는 규칙 부분 UNIQUE 2개), `transaction_ingest_task.excluded_count`(+CHECK), `ingest_gap.exclusion_rule_id`(+FK, 부분 인덱스)
- `backend/src/main/java/com/ssafy/ssabangpalbang/global/error/ErrorCode.java` — 스펙 4개(`MATCH_RULE_EXISTING_TRANSACTIONS_AFFECTED`, `MATCH_RULE_NOTHING_TO_COVER`, `MATCH_RULE_CONFLICT`, `EXCLUSION_EXISTING_TRANSACTIONS_AFFECTED`) + 추가 4개(`MATCH_RULE_NOT_FOUND`, `EXCLUSION_NOT_FOUND`, `INGEST_GAP_NOT_FOUND`, `ADMIN_TRANSACTION_INGEST_RUNNING`)
- `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/AdminApartmentApiConfiguration.java` — `TRANSACTION_ADMIN_PATH_PATTERNS` 추가, 223 스위치 인터셉터(꺼지면 404)를 207 경로에도 적용
- `backend/src/main/java/com/ssafy/ssabangpalbang/auth/config/AuthSecurityConfiguration.java` — 207 경로 임시 permitAll(BE-071 전, 223과 같은 목록)
- `backend/src/main/java/com/ssafy/ssabangpalbang/demoseed/DemoSeedResetService.java` — 보존 목록에 `transaction_source_record`, `ingest_exclusion_rule`

### 원문 보관 (`batch/source`, 신규)
- `TransactionSourceRecord.java` — 원문 보관 값(content_hash = 키 정렬 JSON sha256, dedup_key/gap_key)
- `TransactionSourceRepository.java` — Chunk 트랜잭션 UPSERT(`INSERT … SELECT FROM transaction_ingest_task … ON CONFLICT (content_hash) DO UPDATE last_seen_*, seen_count+1`), dedupKey/gapKey 조회, gap_key별 원문 id

### 제외 규칙 (`batch/exclusion`, 신규)
- `IngestExclusionScope.java`, `IngestExclusionTarget.java` — 범위·대상(정규화, CHECK와 같은 모양)
- `IngestExclusionSnapshot.java` — 판정 인덱스(거래 키 → 단지+동 → 단지 전체)
- `IngestExclusionRuleRepository.java` — 스냅샷 로드, INSERT(`ON CONFLICT DO NOTHING`), 잠금 조회, 소프트 삭제, 목록, 범위 내 저장 거래 수
- `IngestExclusionService.java` — 생성(잠금 → 저장 거래 확인 → INSERT → 범위 PENDING IGNORED)·해제(소프트 삭제 → IGNORED 되돌림) 트랜잭션

### 실거래 수집(160)·재처리(161)
- `apartment/dataload/dto/AptTradeItem.java` — `jibun`, `buildYear` 컴포넌트 추가(17인자 보조 생성자 유지)
- `apartment/dataload/client/AptTradeClient.java` — `jibun`, `buildYear` 파싱
- `batch/gap/TradePayloadReader.java` — `jibun`, `buildYear` 읽기
- `batch/transaction/TradeNormalizer.java` — `payload`에 `jibun`·`buildYear` 추가, RAW 키는 기존 17필드 `keyPayload`로 계산(키 불변)
- `batch/transaction/TradeDuplicateResolver.java` — 원문 비교 필드 끝에 `jibun`·`buildYear`(결정성)
- `batch/transaction/TradeReadItem.java` (신규) — Reader 출력(원문, 쌍둥이로 바뀐 처리 값)
- `batch/transaction/TradeItemReader.java` — `ItemStreamReader<TradeReadItem>`(바꾸기 전 원문을 함께 내보냄)
- `batch/transaction/TransactionSyncItem.java` — `source` 필드, `Excluded` 타입 추가(기존 생성자 유지)
- `batch/transaction/TransactionSyncProcessor.java` — 정규화 → 제외 판정(매칭 전) → 매처, 원문 보관 값 생성, AMBIGUOUS 결손 `reason_detail` 앞에 `candidateApartmentIds=`
- `batch/transaction/TransactionSyncWriter.java` — 원문 UPSERT, 제외 건수, `WriteResult.excluded`(5인자 보조 생성자 유지)
- `batch/transaction/TransactionSyncJobConfig.java` — chunk 입력 타입, `lawdCodes` 파라미터 → Partitioner, Processor에 제외 스냅샷, Writer에 원문 저장소
- `batch/transaction/TransactionSyncJobParametersValidator.java` — 선택 `lawdCodes`(`\d{5}(,\d{5})*`) 검증·파싱·포맷
- `batch/transaction/TransactionGapReprocessTasklet.java` — ExecutionContext `gapReprocess.excluded`
- `batch/ledger/IngestTaskLedgerRepository.java` — `excluded_count` 초기화·누적(7인자), 종료 RETURNING, `TransactionTaskCounts.excluded`
- `batch/ledger/TransactionPartitionLedgerListener.java` — 종료 로그에 제외 건수
- `batch/gap/IngestGapRepository.java` — `byAptSeqAndDong` 잠금 조건, `ignoreExcluded`, `findTransactionGap`, `ignorePendingInScope`, `reopenIgnoredByExclusion`
- `batch/gap/ReprocessScope.java` — `byAptSeqAndDong(aptSeq, aptDong)`
- `batch/gap/ReprocessResult.java` — `excluded`(5인자 보조 생성자 유지)
- `batch/gap/TransactionGapReprocessor.java` — 제외 규칙 스냅샷(실행마다 1회), 결손 키 → Processor 순으로 판정, `IGNORED`(규칙 id) 기록. `@Autowired` 생성자에 `IngestExclusionRuleRepository`, 기존 생성자 유지(제외 없음)
- `batch/matching/ApartmentMatchRuleRepository.java` — `findById`, `countAttachedTransactions`(잠금 조회와 같은 조건식 공유)
- `batch/run/IngestJobRunner.java` — `startTransactionRecollect(lawdCodes, fromYm, toYm, trigger)`
- `batch/run/TransactionRecollectResult.java` (신규), `batch/run/PipelineTrigger.java`(`ADMIN_RECOLLECT`)
- `backend/src/main/resources/db/ops/batch_ingest_consistency_check.sql` — I1 `fetched = matched + gap + excluded`, I10·I11(제외 규칙 범위 PENDING·저장 거래 없음), INFO1(원문 없는 저장 거래 수, 정보용)

### 관리자 API (`apartment/admin/transaction`, 신규 패키지)
- `AdminTransactionGapController.java` — 묶음·목록·원문 조회, 재수집(202)
- `AdminMatchRuleController.java` — 미리보기, 적용(201/200), 목록, 삭제 미리보기, 삭제
- `AdminExclusionController.java` — 생성(201/200), 목록, 해제
- `AdminTransactionGapQueryService.java`, `AdminMatchRuleService.java`, `AdminExclusionService.java`, `AdminTransactionRecollectService.java`
- `AdminIngestOperations.java` — `runExclusive` 래핑(409), 즉시 재처리 래핑(예외 → `FAILED`), 처리자 `ADMIN:{id}`
- `AdminTransactionGapRepository.java` — 묶음·목록 SQL, 저장 거래 영향·연결 아파트, 규칙 잠금·INSERT·목록, 제외 규칙별 IGNORED 수
- `MatchRuleCoverageEvaluator.java` — 미리보기 covered 판정(재처리와 같은 Processor + 규칙만 넣은 매처 스냅샷)
- `TransactionGapPayloads.java`, `AdminTransactionQueryParameters.java` — payload·detail 해석, 조회 파라미터 검증
- `dto/request/` `MatchRuleRequest`, `ExclusionCreateRequest`, `TransactionRecollectRequest`
- `dto/response/` `AdminTransactionResponseCode`, `TransactionGapGroupItem`, `TransactionGapItem`, `TransactionSourceResponse`, `MatchRuleBlockReason`, `MatchRulePreviewResponse`, `MatchRuleApplyResponse`, `ReprocessSummary`, `MatchRuleItem`, `MatchRuleDeletePreviewResponse`, `MatchRuleDeleteResponse`, `ExclusionCreateResponse`, `ExclusionItem`, `ExclusionDeleteResponse`, `TransactionRecollectResponse`

### 테스트 (작성만·미실행)
신규:
- `src/test/.../batch/source/TransactionSourceRecordPostgresTest.java` (postgres) — 신규 1행/반복 seen_count 2·last_seen_run_key, 가격 정정 같은 dedup_key 2행, 쌍둥이 두 원문, 결손·제외 원문 보관과 원장 excluded, Chunk 롤백 시 원문 없음
- `src/test/.../apartment/admin/transaction/AdminMatchRulePreviewApplyPostgresTest.java` (postgres) — AC 12건(전체 12 covered, 101동 7/5), 적용 후 규칙 1행·RESOLVED ADMIN:9·MANUAL_RULE 12행, 동 규칙 재처리 범위, 비로그인 ADMIN:0, 기존 거래 5건 409(무변경), 분할 경고(후보·저장 거래), NOTHING_TO_COVER, 아파트 없음 404, 반복 적용, 다른 아파트 규칙 409, 서로 다른 인스턴스 동시 적용(규칙 1행·결손 1회), 적재 실행 중 409, 재처리 DB 오류(규칙 유지·FAILED), 삭제 미리보기·삭제·재삭제·404
- `.../IngestExclusionPostgresTest.java` (postgres) — 단지 제외(IGNORED·규칙 id), 다음 수집 결손·저장 없음·excluded·불변식, 거래 제외, 동 제외, 해제(PENDING·재처리), 같은 키 PENDING 우선, 저장 거래 409, 반복 생성, 재처리 제외 판정, 404·409, 목록
- `.../AdminTransactionGapQueryPostgresTest.java` (postgres) — 묶음(동·월·사유·지번·건축연도·후보·규칙·저장 거래, aptSeq 없는 결손 제외), 필터·페이지, 목록(기간·시도 키·원문 id), 원문 sourceAvailable false/true, 400
- `.../AdminTransactionPostgresFixtures.java` — 서비스 조립·픽스처 도우미(`@Transactional` 서비스는 TransactionTemplate 위임 mock으로 감쌈)
- `.../AdminMatchRuleControllerTest.java`, `AdminExclusionControllerTest.java`, `AdminTransactionGapControllerTest.java` (WebMvc) — 검증 400, 201/200, 404·409 매핑, 응답 형식, 토큰 회원 id
- `.../AdminTransactionControllersDisabledTest.java` (WebMvc) — 스위치 꺼짐: 12개 API 모두 404·서비스 미호출
- `.../MatchRuleCoverageEvaluatorTest.java` (단위) — 단지/동 규칙, 다른 동 규칙 우선, 형식 오류·읽기 실패·제외 규칙
- `src/test/.../batch/exclusion/IngestExclusionSnapshotTest.java` (단위)
- `src/test/.../batch/transaction/TransactionSyncProcessorSourceExclusionTest.java` (단위) — 제외가 매칭보다 먼저, RAW 키 거래 제외, 원문은 쌍둥이 전 값, 해시 결정성, PARSE_ERROR 원문 dedup_key null, jibun·buildYear가 키에 안 들어감, 후보 id detail 접두
- `src/test/.../batch/run/IngestTransactionRecollectPostgresTest.java` (postgres, SpringBootTest) — AC `recollect([11680], 202107~202112)` → runKey·11680×6 Partition만·아파트 Job 없음, 실행 중 409, 설정 밖 구·기간 400

수정:
- `.../batch/transaction/TransactionSyncJobPostgresTest.java` — 정리에 새 테이블, 원문 seen_count 2, 제외 규칙 Job(excluded·불변식), `lawdCodes` Partition, `lawdCodes` 형식 거부
- `.../batch/transaction/TradeItemReaderTest.java` — Reader 타입 변경 반영 + 원문 동반 테스트
- `.../batch/transaction/TradeItemFixture.java` — `source(jibun, buildYear)`
- `.../batch/integration/IngestConsistencyChecker.java` — `[INFO\d+]` 표시 지원(위반에서 제외), `info()`, INVARIANTS에 I10·I11·INFO1
- `.../batch/integration/IngestConsistencyCheckSqlFormatTest.java` — 목록·INFO 파싱
- `.../batch/integration/IngestConsistencyCheckerPostgresTest.java` — I1 excluded, I10·I11·INFO1
- `.../quality/Be033ErdV7ConstraintPostgresTest.java` — FK 1, UNIQUE 1, CHECK 8(+정의 조각), 인덱스 6 매니페스트, V43 위반 DML 테스트

### 문서
- `docs/API.md` — 임시 공개 경로 안내, 활성 API 목록 12행, "관리자 실거래 미매칭 연결 API 공통 정책"(+`reprocess` 객체) + 12개 상세 절
- `docs/ERD.md` — V43 목록, mermaid(새 테이블 2개·컬럼 2개·관계), "V43 실거래 원문·결손 제외 규칙" 제약 표, 데모 리셋 보존
- `docs/BATCH_INGEST.md` — 머리말·1절 표, 4절 IGNORED 전이, 5절 카운터, 10.1·10.3·10.4·10.5·10.6·10.7, 11.1·11.4(이월 반영)·11.5, 12.5, 14.1~14.3(I1·I10·I11·INFO1), **15절 신설**

## Task별 완료 여부

| Task | 상태 |
| --- | --- |
| [backend] V43, ERD 매니페스트·데모 리셋 | 완료(매니페스트 테스트 미실행) |
| [backend] AptTradeClient·AptTradeItem 필드, 원문 저장소, 160 Writer·Processor 원문·제외 연결 | 완료 |
| [backend] 제외 규칙 저장소·서비스, 160·161 제외 판정, 원장 excluded_count | 완료 |
| [backend] `lawdCodes` 파라미터, `IngestJobRunner.startTransactionRecollect` | 완료 |
| [backend] 결손 묶음 조회, 규칙 미리보기·적용·삭제, 제외 API, 재수집 API, ErrorCode | 완료 |
| [backend] 정합성 점검 SQL I1 수정 | 완료(+I10·I11·INFO1) |
| [backend] 테스트 6종 | 작성 완료(+보조: WebMvc 3·Disabled, 단위 4, 재수집 Postgres, 점검 SQL·매니페스트). **작성만·미실행(사용자 요청)** |
| [docs] API.md, BATCH_INGEST.md, ERD.md | 완료 |

### AC 대응(테스트 위치)

| AC | 테스트 |
| --- | --- |
| 같은 Partition 두 번 → 행 수 = 항목 수, seen_count=2 / 가격만 바뀌면 같은 dedup_key 2행 | `TransactionSyncJobPostgresTest`(Job), `TransactionSourceRecordPostgresTest`(Writer) |
| X 12건(101동 7, 102동 5) 묶음 → 동별 7·5, 지번·건축연도 | `AdminTransactionGapQueryPostgresTest` |
| preview(X,'',A) 12/0/true, apply → 규칙 1행, RESOLVED ADMIN:{id} 12, MANUAL_RULE 12 | `AdminMatchRulePreviewApplyPostgresTest` |
| preview(X,'101',A) covered 7, notCovered 5 | 같은 클래스 |
| X 저장 거래 5건(B) → apply(X,'',A) 409, 무변경 | 같은 클래스 |
| 동시 apply → 규칙 1행, 결손 1회 RESOLVED | 같은 클래스(서로 다른 인스턴스 2스레드) |
| Y 단지 제외 → IGNORED(규칙 id), 다음 Job에서 excluded만, 불변식 | `IngestExclusionPostgresTest`, `TransactionSyncJobPostgresTest` |
| 제외 해제 → PENDING 복귀, 재처리 결과 | `IngestExclusionPostgresTest` |
| recollect([11680], 202107, 202112) → 202·runKey, 11680×6 Partition | `IngestTransactionRecollectPostgresTest`(서비스), `AdminTransactionGapControllerTest`(202) |
| 스위치 꺼짐 → 모든 관리자 실거래 API 404, 무변경 | `AdminTransactionControllersDisabledTest` |

## 실행한 명령과 결과

- `cd backend && ./gradlew compileJava` — BUILD SUCCESSFUL(중간 확인 1회)
- `cd backend && ./gradlew compileTestJava` — 첫 실행에서 `TradeItemReaderTest` 타입 오류 1건(Reader 출력 타입 변경) → 테스트 수정 후 성공
- `cd backend && ./gradlew compileJava compileTestJava` — BUILD SUCCESSFUL(최종, 경고 Note만)
- **테스트: 작성만·미실행(사용자 요청).** `./gradlew test`, `postgresTest` 모두 돌리지 않았다. 통과 여부를 확인하지 않았다. 사용자가 돌릴 명령:
  - `cd backend && ./gradlew test --tests '*TransactionSyncProcessor*' --tests '*IngestExclusionSnapshot*' --tests '*MatchRuleCoverageEvaluator*' --tests '*AdminMatchRuleController*' --tests '*AdminExclusionController*' --tests '*AdminTransactionGapController*' --tests '*AdminTransactionControllersDisabled*' --tests '*TradeItemReader*' --tests '*TradeNormalizer*' --tests '*TradePayloadReader*' --tests '*TransactionGapReprocessor*' --tests '*TransactionGapReprocessTasklet*' --tests '*IngestConsistencyCheckSqlFormat*' --tests '*TransactionSyncJobStartup*' --tests '*IngestJobRunner*'`
  - `cd backend && ./gradlew postgresTest --tests '*TransactionSourceRecord*' --tests '*AdminMatchRule*' --tests '*IngestExclusion*' --tests '*AdminTransactionGap*' --tests '*TransactionSyncJob*' --tests '*IngestTransactionRecollect*' --tests '*IngestConsistencyChecker*' --tests '*Be033ErdV7Constraint*'` (Docker 필요)
  - 회귀 권장(Reader·Processor·Writer·재처리·원장 SQL 변경 영향): `--tests '*TransactionSyncWriter*' --tests '*TransactionGapReprocessorPostgres*' --tests '*ApartmentMatchRuleDeletionService*' --tests '*IngestPipeline*' --tests '*IngestJobRestart*' --tests '*InterruptedExecutionRecovery*' --tests '*IngestStatusQueryService*' --tests '*ApartmentReferenceCoverage*'`

## 스펙과 다르게 한 결정(근거)

1. **관리자 변경 API는 적재 Job 실행 중 409(`ADMIN_TRANSACTION_INGEST_RUNNING`).** 규칙 적용·삭제, 제외 생성·해제와 즉시 재처리를 `IngestJobRunner.runExclusive` 안에서 실행한다. 스펙은 재수집만 409를 적었지만 (a) Job은 시작 때 만든 매칭·제외 스냅샷으로 끝까지 수집해, 도중에 만든 제외 규칙 범위에 결손이 다시 생기거나 같은 실행이 새 아파트로 자동 매칭해 저장한 거래를 다음 실행이 규칙으로 조용히 바꿀 수 있고(스펙 Design Notes가 피하려는 상황), (b) 수집 Writer와 재처리가 동시에 돌면 교착이 난다(BATCH_INGEST 11.4). 11.4의 "이월(162/207): 수집 Job 실행 중 관리자 재처리 차단"을 반영한 것이다. 조회·미리보기는 막지 않고 미리보기에 `ingestRunning`을 준다.
2. **제외 판정은 Processor(매칭 전)에서 JobExecution마다 한 번 읽은 스냅샷으로.** 1번 때문에 Job 도중 규칙이 바뀌지 않아 Chunk마다 DB를 다시 볼 필요가 없다. 재처리도 실행마다 1회 읽는다.
3. **쌍둥이 원문 보관을 위해 Reader 출력 타입을 `TradeReadItem(original, item)`으로 바꿨다.** 기존 Reader는 쌍둥이를 남는 1건으로 바꿔 내보내 원문이 사라진다. chunk 입력 타입이 바뀌어 `TradeItemReaderTest` 도우미를 고쳤다(기대값 불변). `TransactionSyncProcessor.process(AptTradeItem)`은 남겨 재처리·기존 테스트가 그대로 쓴다.
4. **RAW 결손 키는 기존 17필드로만 계산.** payload에 `jibun`·`buildYear`를 넣으면 같은 거래의 RAW 키가 배포 전후로 달라져 PENDING 2행이 생긴다. `TradeNormalizer.keyPayload`로 분리했다.
5. **후보 apartment id는 새 컬럼 없이 `reason_detail` 앞에 `candidateApartmentIds=1,2 `로 남긴다**(223 `ApartmentGapReason` 형식 재사용). 159 `Unmatched.candidateIds`가 DB에 저장되지 않던 문제. 1,000자에서 잘려도 후보가 남도록 앞에 둔다. 이 형식은 207 배포 뒤 기록·재처리된 결손부터 있다.
6. **원문의 `lawd_code`·`deal_ym`·run_key는 원장 행(`task_id`)에서 가져온다**(`INSERT … SELECT FROM transaction_ingest_task`). Writer의 기존 `write(taskId, items)` 계약을 유지한다. `seen_count`는 항목 단위(같은 Partition에 완전히 같은 원문이 2건이면 2 증가, 같은 runKey 재시작 시 커밋된 Chunk 재계산)이며 BATCH_INGEST 15.1에 적었다.
7. **V43 추가 사항:** `ingest_gap.exclusion_rule_id` FK(규칙은 소프트 삭제만 해 끊기지 않음)와 부분 인덱스, CHECK(content_hash 형식, seen_count ≥ 1, 사유 1~500자, 처리자 형식, 삭제 일관성). 제외 규칙 `created_by`·`deleted_by`는 member id BIGINT가 아니라 `ingest_gap.resolved_by`와 같은 `ADMIN:{id}` 문자열(스펙 "처리자 표기 ADMIN:0"과 일치). `TRANSACTION` 규칙은 `gap_key`만 저장(apt_seq 없음, CHECK).
8. **응답 확장(추가 필드만):** 미리보기 `activeRule`(같은 키 살아 있는 규칙, 다른 아파트면 적용 409를 미리 알림)·`ingestRunning`, `reprocess.status`(`COMPLETED`/`FAILED`/`NOT_RUN`)·`excluded`, 적용·제외 생성 `created`, 재수집 응답 `jobExecutionId`·`lawdCodes`·기간. `ReprocessResult`·`WriteResult`·`TransactionTaskCounts`에 `excluded`(보조 생성자로 기존 호출 호환).
9. **상태 코드:** 규칙 적용·제외 생성은 새로 만들면 201, 같은 규칙이 이미 있으면 200(코드 `*_ALREADY_EXISTS`). `NOTHING_TO_COVER`도 409(스펙 Contracts "409(blockReason 코드)").
10. **`pendingGapsNotCovered`** 는 "다른 동"뿐 아니라 덮이지 않는 모든 결손(동 정보 없음, sggCd·umdCd 형식 오류, 제외 규칙 범위, 다른 동 규칙 우선, payload 읽기 실패)을 센다. covered는 재처리와 같은 코드로 판정해야 적용 결과와 일치하기 때문이다. `NOTHING_TO_COVER`는 동 규칙이고 covered = 0일 때.
11. **`existingTransactionsAffected`(단지 전체 규칙)** 는 살아 있는 동 규칙이 따로 있는 동의 저장 거래를 뺀다(매처가 동 규칙을 먼저 써 그 거래는 바뀌지 않는다).
12. **재수집 구 코드는 `batch.ingest.lawd-codes` 안의 값만**(400). 설정 밖 구의 공공데이터 호출을 막는다. Job 파라미터 검증은 형식만 본다.
13. **결손 묶음은 payload에 aptSeq가 있는 결손만.** 수동 규칙은 aptSeq가 필요하다. aptSeq 없는 RAW 결손은 목록·거래 제외로 다룬다.
14. **제외 해제 시 되돌린 결손의 `exclusion_rule_id`는 NULL로 비운다**(PENDING 행에 규칙 id가 남아 혼동되지 않게). 같은 키 PENDING이 있어 되돌리지 못한 IGNORED 행은 규칙 id를 유지한다.
15. **규칙 목록·제외 목록은 페이지 없이 전체**(관리자가 만든 규칙 수가 적다는 전제, Contracts에 페이지 파라미터 없음).
16. **정합성 점검 SQL:** I1 수정 외에 I10·I11(살아 있는 제외 규칙 범위에 PENDING 결손·저장 거래 없음)과 정보 쿼리 INFO1(원문 없는 저장 거래 수)을 더했다. INFO1은 위반이 아니어서 테스트 `IngestConsistencyChecker`가 `[INFO*]` 표시를 위반 검사에서 빼도록 고쳤다.
17. **규칙 적용 트랜잭션에서 대상 아파트를 `FOR SHARE`로 잠근다**(병합이 같은 순간 그 아파트를 지우지 못하게. 병합도 `runExclusive`라 단일 인스턴스에서는 이미 직렬화된다).

## Ask First 질문(고치지 않음)

1. **`jibun`·`buildYear` 실제 응답 필드명 미확인.** 공공데이터 키 승인 전이라 실제 응답으로 확인하지 못했다(160의 `cdealDay`·NODATA와 같은 상태). 필드가 없거나 이름이 다르면 원문·조회에서 빠질 뿐 적재·매칭에는 영향이 없다. 키 승인 후 1회 확인을 부탁드립니다.
2. **원문 보관 용량:** 실측 없음(스펙 추정 전체 재적재 약 24만 행 + 내용 변경분). 항목 1건 payload 약 0.4KB, 인덱스 3개. 재적재 리허설 때 `pg_total_relation_size('transaction_source_record')` 측정을 권합니다(예상보다 크면 Ask First).
3. **관리자 변경 API의 적재 중 409(결정 1)** 를 스펙 Spec Change Log에 반영할지 확인 부탁드립니다. 정기 실행 시간대(약 수십 분)에는 규칙 적용·제외가 409가 됩니다.
4. 226(기존 저장 거래 재매칭)은 아직 코드에 없어 `EXISTING_TRANSACTIONS_AFFECTED` 차단을 그대로 두었다(해당 Ask First 조건 아님).
5. 238 미머지 상태 착수는 사용자 지시(2026-10-23)로 진행했다. 238 Ask First 3번(`ingest_gap.reason_detail`의 `candidateApartmentIds=`에 흡수된 아파트 id가 남는 문제)은 207 결손 후보에도 같다(병합 후 흡수 id가 묶음·미리보기 후보에 보일 수 있음, 그 id는 아파트 없음). 238 결정에 따르겠습니다.

## 다른 레이어·문서 요청

- **frontend(225 관리자 화면):** 계약은 `docs/API.md` "관리자 실거래 미매칭 연결 API" 12개 절. 미리보기 → 확인 → 적용 순서, 적용·제외 생성의 201/200(`created`), `reprocess.status=FAILED`는 오류가 아님(규칙 유지 안내), 적재 중 409는 잠시 뒤 재시도 안내, `splitComplexWarning`이면 238 병합 화면 안내, `sourceAvailable=false`면 "원문 없음(배포 전 저장분)" 표시와 재수집 안내.
- **`docs/review/spec-admin-transaction-gap-link.md`(spec-planner 소관):** Spec Change Log에 결정 1·5·8·9·16 반영 요청. Code Map의 `AdminTransactionGapQueryService` 외 파일명(`AdminTransactionRecollectService`, `AdminIngestOperations` 등) 추가.
- **`docs/review/BATCH_INGEST_VERIFICATION.md`(담당 밖):** I1 설명을 `fetched = matched + gap + excluded`로, I10·I11·INFO1 추가 요청.
- **`.claude/skills/ssbp-backend/references/batch-ingest.md`(담당 밖):** "현재 구조"에 207 요약(`batch/source`·`batch/exclusion`, Reader `TradeReadItem`, 제외 판정 매칭 전, 원장 excluded, `lawdCodes`, `startTransactionRecollect`, 관리자 변경 API runExclusive 409)과 V41~V43 마이그레이션 목록 반영 요청.
- **infra:** 없음(운영 스위치는 223과 같이 yaml `false` 고정).

## 남은 이슈

- 모든 테스트 미실행(위 명령). 특히 `TransactionSyncJobPostgresTest`·`IngestTransactionRecollectPostgresTest`는 SpringBootTest + Testcontainers라 오래 걸린다.
- `AdminTransactionPostgresFixtures`는 `@Transactional` 서비스(D2 규칙 삭제, 제외 서비스)를 Mockito 위임 mock + `TransactionTemplate`으로 감싼다. Mockito inline mock maker(기본)가 구체 클래스를 mock할 수 있다는 전제다.
- 결손 묶음 조회는 payload JSONB 인덱스 없이 PENDING 결손을 묶는다(Deferred, 결손 수 실측 후).
- 원문 보관 정리 정책 없음(Deferred). `INFO1`로 원문 없는 저장 거래 수를 볼 수 있다.
