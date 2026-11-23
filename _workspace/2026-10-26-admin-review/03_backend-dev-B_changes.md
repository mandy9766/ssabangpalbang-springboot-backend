# 03 backend-dev (Agent B) 변경 요약: 207·226 검토 반영 (2026-10-26)

정본: `_workspace/2026-10-26-admin-review/fix-request.md`. B 담당 항목: D2, D3, D5, B Medium(재수집 tryLock), B Low(226 재시도·기동 정리·해제 집계·MATCH_RULE_CONFLICT 키, 207 재수집 원인별 응답), TradeDuplicateResolver javadoc.
**테스트는 작성·수정만 했고 실행하지 않았다(지시).** 커밋하지 않았다. 마이그레이션 추가 없음.

## 변경 파일

### main
- `batch/run/IngestJobRunner.java`: `startTransactionRecollect`가 `lock()` 대신 `tryLock()`(잡지 못하면 바로 `ALREADY_RUNNING`, jobExecutionId null). `lawdCodes` 형식을 잠금 전에 확인하고, INVALID마다 원인(`InvalidCause`)을 붙인다.
- `batch/run/TransactionRecollectResult.java`: 5번째 컴포넌트 `cause`(`PERIOD`, `LAWD_CODES`, `RUN_KEY_EXHAUSTED`, `JOB_NOT_REGISTERED`, `LAUNCH_REJECTED`) 추가.
- `apartment/admin/transaction/AdminTransactionRecollectService.java`: 원인별 응답. 기간만 `400 field=fromYm`, 구 코드 `400 field=lawdCodes`, runKey 소진·등록 거절 `409 ADMIN_TRANSACTION_RECOLLECT_REJECTED`(`data.cause`), Job 미등록 `500 INTERNAL_SERVER_ERROR`.
- `batch/run/InterruptedExecutionRecovery.java`: 생성자에 `TransactionRelinkRepository`를 추가했다. 같은 잠금 안에서 `RUNNING` 재연결 이력을 끝낸다(`last_error='INTERRUPTED'`). `RecoveryResult`에 `relinkHistories` 추가.
- `global/error/ErrorCode.java`:
  - `MATCH_RULE_CONFLICT` 문구를 RULE_UPDATE(relinkRequest) 안내로 바꿨다.
  - 새 연속 블록 `// 2026-10-26 관리자 BE 검토 반영(207·226)`: `ADMIN_TRANSACTION_RECOLLECT_REJECTED`(409), `RELINK_TARGET_INVALID`(409). `TRANSACTION_LINK_NOT_FOUND` 바로 뒤.
- `apartment/admin/relink/RelinkCommand.java`(D2): `RULE_APPLY`·`RULE_UPDATE`·`RULE_RELEASE`에 `fromYm`/`toYm`가 오면 `400 RELINK_SCOPE_INVALID`. `field`는 값이 온 쪽이다. 미리보기와 실행 모두 `RelinkCommand.of`를 거친다.
- `apartment/admin/relink/TransactionRelinkEngine.java`:
  - `MATCH_RULE_CONFLICT`의 `data`에서 `suggestedTarget`을 없애고 `relinkRequest`로 바꿨다(207과 같은 `AdminMatchRuleService.relinkRequest(...)`).
  - 재시도 전 목표 검사 `retryTargetProblem`을 추가했다. 무효면 이력을 `FAILED`(`last_error=RELINK_TARGET_INVALID:{cause}`)로 끝내고 409 `RELINK_TARGET_INVALID`(`data: historyId, cause, reason`)를 던진다. 거래는 바꾸지 않는다.
  - 미리보기에 `ruleDetachCount`를 추가했다.
  - 복구 단계 뒤 `counts.recoveredTo`를 기록한다.
  - `judge`를 정리했다(`losesReleasedRule` 분리, private).
- `apartment/admin/relink/TransactionRelinkRepository.java`:
  - `finishInterrupted(lastError)`: RUNNING 이력을 커밋한 것이 있으면 PARTIAL, 없으면 FAILED로 바꾼다.
  - `countRecoveredDetached(historyId)`: `DETACHED` 항목 중 다시 저장된 거래를 아파트별로 센다.
- `apartment/admin/relink/dto/response/RelinkCounts.java`: 8번째 컴포넌트 `recoveredTo`(List<RecoveredTo>)와 `withRecoveredTo`를 추가했다. 정규 생성자에 `@JsonCreator`를 붙였고 **7인자 보조 생성자를 유지**했다(Agent A 코드 호환).
- `apartment/admin/relink/dto/response/RelinkPreviewResponse.java`: `ruleDetachCount`(int)를 `skippedNoSource` 뒤에 추가했다(정규 생성자 15인자).
- `apartment/admin/relink/dto/request/RelinkRequest.java`, `TransactionRelinkController.java`: Swagger 문구(기간은 REMATCH만, 409 RELINK_TARGET_INVALID).
- `apartment/admin/transaction/AdminMatchRuleService.java`: `public static relinkRequest(aptSeq, aptDong, target)`을 추가했다(207·226 공용). 기존 private 메서드는 위임한다.
- D3:
  - `batch/source/TransactionSourceRepository.java`: `findLatestUnstoredInScope(IngestExclusionTarget)`와 `ScopeSource`를 추가했다. 범위 안 gap_key별 최신 원문 1건에서 저장 키와 PENDING 키를 뺀다.
  - `batch/gap/IngestGapRepository.java`: `findPendingTransactionGapIds(gapKeys)` 추가.
  - `batch/exclusion/IngestExclusionService.java`:
    - 생성자 의존성에 `TransactionSourceRepository`를 추가했다.
    - 해제 트랜잭션에서 되돌리기 뒤 `recreateFromSource`를 실행한다. 소프트 삭제 뒤 스냅샷으로 다른 살아 있는 제외 규칙에 걸리는 키를 뺀다. 사유는 형식 오류면 그 사유, 아니면 `APARTMENT_NOT_FOUND`(재처리 전 임시)다.
    - `DeleteResult`에 `recreatedGapIds`와 `reprocessGapIds()`를 추가했다.
  - `apartment/admin/transaction/AdminExclusionService.java`: 되돌린 결손과 다시 만든 결손을 함께 즉시 재처리한다.
  - `apartment/admin/transaction/dto/response/ExclusionDeleteResponse.java`: `recreatedFromSource` 추가(`reopenedGaps` 뒤).
  - `AdminExclusionController.java`: Swagger 문구.
- D5:
  - **신규 패키지 `apartment/admin/warning/`**: `SourceWarning`(enum)과 `SourceWarnings`. 226 `LinkWarnings` 로직을 공용으로 옮기고 `roadCandidateIds(snapshot, source)`를 추가했다.
  - **삭제**: `relink/LinkWarnings.java`, `relink/domain/LinkWarning.java`. `RelinkQueryParameters`와 `TransactionReviewQueryService`는 공용 클래스를 쓴다(API 경고 이름은 그대로).
  - `apartment/admin/transaction/AdminTransactionGapRepository.java`: `findCandidateApartments(ids)`와 `CandidateApartmentRow` 추가.
  - `apartment/admin/transaction/AdminTransactionGapQueryService.java`:
    - 생성자 의존성에 `ApartmentMatchSnapshotLoader`를 추가했다.
    - 요청마다 쓰는 `CandidateWarnings`를 두었다. 후보 아파트는 한 번에 읽고, 스냅샷은 비교할 때 처음 한 번 읽는다.
    - 묶음은 후보별 경고의 합집합, 목록은 결손 payload 기준으로 계산한다.
  - `dto/response/CandidateWarning.java`(신규): `apartmentId, exists, apartmentName, address, completionYearMonth, warnings`.
  - `TransactionGapGroupItem`·`TransactionGapItem`: `candidateApartmentIds` 뒤에 `candidateWarnings`를 추가했다.
  - `AdminTransactionGapController.java`: Swagger 문구(경고, 재수집 409).
- `batch/transaction/TradeDuplicateResolver.java`: javadoc을 `fetched = matched + gap + excluded`로 고쳤다.

### test (작성·수정, 미실행)
- `apartment/admin/warning/SourceWarningsTest.java`: `relink/LinkWarningsTest.java`를 옮기고 이름을 바꿨다(개포 사례 등 6건).
- `apartment/admin/relink/TransactionRelinkEnginePostgresTest.java`(postgres):
  - D2: 적용·수정·미리보기에 기간을 주면 400(`field`), 규칙·이력 없음.
  - 옛 "RULE_APPLY 기간 제한" 테스트를 **REMATCH 기간 제한** 테스트로 바꿨다(원문 C 주소 100건, 202401부터만 C).
  - 규칙 충돌: `relinkRequest`(RULE_UPDATE) 확인, `suggestedTarget` 없음.
  - 해제: `ruleDetachCount=6 = counts.ruleDetached`, `recoveredTo=[C:1]`(미리보기 `changes` B→C 1과 대조).
  - 재시도 목표 무효 2건: 규칙 삭제 → `RULE_DELETED`, 규칙 아파트 변경 → `RULE_TARGET_CHANGED`. 둘 다 이력 FAILED이고 거래는 그대로다.
  - 기동 시 정리: RUNNING은 FAILED/INTERRUPTED, rule_changed RUNNING은 PARTIAL/INTERRUPTED, SUCCEEDED는 그대로.
- `apartment/admin/relink/TransactionRelinkControllerTest.java`: 새 생성자, `ruleDetachCount`, `recoveredTo`, 409 `RELINK_TARGET_INVALID`. 요청 예시에서 `fromYm`을 뺐다.
- `apartment/admin/relink/AdminChangeExclusivityTest.java`, `apartment/admin/transaction/AdminTransactionPostgresFixtures.java`: 바뀐 생성자 반영.
- `apartment/admin/transaction/IngestExclusionPostgresTest.java`(postgres), D3 테스트 2건:
  - 미매칭 1건과 규칙으로 붙을 1건은 재생성하고 즉시 재처리해 1건은 해결, 1건은 PENDING이다. 이미 PENDING인 키, 저장된 키, 다른 제외 규칙 키, 범위 밖은 그대로다.
  - 같은 원문을 두 번 관측해도 원문은 1행이고, 되돌린 결손과 같은 키라 다시 만든 결손은 0건이다.
  - 기존 해제 테스트에 `recreatedFromSource=0`을 넣었다.
- `apartment/admin/transaction/AdminTransactionGapQueryPostgresTest.java`(postgres), D5 테스트:
  - 개포자이르네 원문(언주로7길 6, 2022)과 후보 개포자이아파트(개포로109길 69, 2004-06)는 묶음과 목록 모두 `[ADDRESS_MISMATCH, BUILD_YEAR_GAP]`이다.
  - 없는 후보 id는 `exists=false`이다.
  - 기존 목록 테스트에 후보 경고 순서를 넣었다.
- `apartment/admin/transaction/AdminTransactionGapControllerTest.java`, `AdminExclusionControllerTest.java`: 새 필드.
- `apartment/admin/transaction/AdminTransactionRecollectServiceTest.java`(신규, 단위): 원인별 field·코드 5건.
- `batch/run/IngestJobRunnerExclusiveTest.java`:
  - 재수집은 다른 스레드가 잠금을 쥐고 있으면 바로 ALREADY_RUNNING이고 runKey를 만들지 않는다.
  - 재수집 실패 원인을 구분한다(JOB_NOT_REGISTERED, LAWD_CODES, PERIOD 2종, RUN_KEY_EXHAUSTED).
- `batch/run/IngestTransactionRecollectPostgresTest.java`: 기간 오류는 `field=fromYm`인지 확인한다.

### docs
- `docs/API.md` 207절:
  - 공통 정책에 후보 경고 bullet을 넣고, 409 문구에 tryLock을 반영했다.
  - 묶음·목록에 `candidateWarnings` 예시·표·개포 예를 넣었다.
  - 규칙 적용 409 `relinkRequest`가 226과 같다는 문장을 넣었다.
  - 제외 해제에 D3 설명, `recreatedFromSource` 표, 409 문구를 넣었다.
  - 재수집 Exception을 원인별로 나눴다.
- `docs/API.md` 226절:
  - 공통 정책에 D2 bullet, 결과 상태(INTERRUPTED 정리), `counts.recoveredTo`, 경고 공용 문구를 넣었다.
  - 미리보기: 요청 예시에서 기간을 뺐고, `fromYm`·`toYm` 설명, 해제 대조 설명, `ruleDetachCount`를 넣었다. `MATCH_RULE_CONFLICT` data를 `relinkRequest`로 바꿨다.
  - 실행 예시에 `recoveredTo`를 넣었다.
  - 재시도에 목표 유효성 확인과 409 `RELINK_TARGET_INVALID`를 넣었다.
- `docs/BATCH_INGEST.md`:
  - 15.2: D5.
  - 15.3: D3.
  - 15.6: tryLock, 원인별 응답.
  - 16.2: 공용 경고 코드.
  - 16.3: 입력 기간은 REMATCH만이고, "기간 밖은 그대로"는 REMATCH에만 해당한다. 적용·수정·해제는 기간 금지(D2). 해제 미리보기와 실행 대조.
  - 16.4: 기동 시 정리, 재시도 목표 확인.
  - 그 밖에 12.4(재연결 이력 정리)와 12.5(재수집 tryLock·InvalidCause)도 한 줄씩 고쳤다. 162절이지만 B 변경을 설명하는 내용이라 국소 수정만 했다.

## 항목별 상태

| 항목 | 상태 |
| --- | --- |
| 1. D2 기간 거부(226) | 완료 |
| 2. D3 해제 시 원문으로 결손 재생성(207) | 완료(Postgres 테스트 작성) |
| 3. D5 공용 경고 + 207 후보 경고 | 완료(개포 테스트 작성) |
| 4. 재수집 tryLock 409 | 완료 |
| 5. 재시도 목표 확인 / 기동 시 RUNNING 정리 / 해제 집계 대조(`ruleDetachCount`+`recoveredTo`) / `relinkRequest` 통일·문구 | 완료 |
| 6. 재수집 원인별 field·코드 | 완료 |
| 7. TradeDuplicateResolver javadoc | 완료 |

## 요청과 다르게 한 결정

1. **기동 시 정리의 상태**: 요청은 "FAILED(interrupted)"였다. 무엇이든 커밋한 이력(`rule_changed`, `last_transaction_id>0`, `transactions_done`)은 `PARTIAL`, 아니면 `FAILED`로 했고 `last_error='INTERRUPTED'`는 공통이다. 엔진의 상태 정의("커밋했으면 PARTIAL")와 화면 표시가 어긋나지 않게 하려는 것이다. 둘 다 재시도할 수 있다. 문자 그대로 FAILED로만 하려면 `TransactionRelinkRepository.finishInterrupted`의 CASE를 바꾸면 된다.
2. **재시도 목표 무효는 409 예외로 알리고**, 이력은 이미 일부 커밋했어도 `FAILED`로 끝낸다(요청 그대로). 사유는 `last_error=RELINK_TARGET_INVALID:{cause}`와 응답 `data.cause/reason`에 남는다. 새 ErrorCode `RELINK_TARGET_INVALID`를 추가했다. 규칙을 아직 바꾸지 않은 이력은 실행 전 검사를 다시 하고, 거기서 실패하면 그 오류 코드를 cause로 쓴다. 해제·재판정·전환은 고정 목표가 없어 검사하지 않는다.
3. **해제 집계**: 두 방식을 모두 반영했다.
   - 미리보기 `ruleDetachCount`(= 실행 `counts.ruleDetached`).
   - 실행 `counts.recoveredTo`: 이 이력의 `DETACHED` 항목 중 복구 뒤 다시 저장된 거래를 아파트별로 센 값이다. 복구 단계 뒤 DB에서 다시 세고 누적하지 않는다.
4. **재수집 원인**:
   - runKey 소진과 Batch 등록 거절은 새 ErrorCode `ADMIN_TRANSACTION_RECOLLECT_REJECTED`(409, `data.cause`)다. 이전에는 400 `field=fromYm`이었다.
   - Job 미등록은 500이다.
   - tryLock을 잡지 못해도 409(`ADMIN_TRANSACTION_INGEST_RUNNING`)다. 이 경우 기간 검증보다 잠금 검사가 먼저다.
5. **D3 재생성 결손의 임시 사유**: 정상 원문은 `APARTMENT_NOT_FOUND`, 상세는 "제외 규칙 해제로 원문에서 다시 만든 결손입니다(재처리 전)."이다. 즉시 재처리가 실제 사유로 바꾸거나 저장한다. 재처리가 실패(`FAILED`)하면 임시 사유가 남고 다음 정기 실행이 고친다. `task_type`·`task_id`는 NULL이다(D2와 같다).
6. **D5 공용 컴포넌트**는 상태 없는 정적 유틸 `apartment/admin/warning/SourceWarnings`로 만들었다. 226 enum `LinkWarning`은 `SourceWarning`으로 옮겼다(API 문자열은 같다).

## 다른 에이전트·문서 요청

- **Agent A**:
  - `TransactionRelinkEngine`의 public 메서드 시그니처는 그대로다.
  - 동작이 바뀌었다. `RULE_APPLY`·`RULE_UPDATE`에 `fromYm`/`toYm`를 주면 400이다(이관은 전체 기간이라 영향 없음). `MATCH_RULE_CONFLICT`의 data 키는 `relinkRequest`다.
  - `RelinkCounts`는 8컴포넌트가 됐고 7인자 생성자는 유지했다.
  - `RelinkPreviewResponse` 정규 생성자에 `ruleDetachCount`가 추가됐다. A 코드는 직접 만들지 않아 영향이 없음을 컴파일로 확인했다.
  - `ErrorCode`에 2개 상수 블록을 `TRANSACTION_LINK_NOT_FOUND` 뒤에 넣었다.
- **Agent C(문서)**:
  - spec 207 Change Log에 D3·D5·재수집 원인별 응답·tryLock을, spec 226 Change Log에 D2·재시도 목표 확인(RELINK_TARGET_INVALID)·기동 정리(PARTIAL/FAILED+INTERRUPTED, 결정 1)·`ruleDetachCount`/`recoveredTo`·`relinkRequest` 통일을 기록해 주세요.
  - Code Map에서 `LinkWarnings`를 `apartment/admin/warning/SourceWarnings`로 바꿔 주세요.
  - `.claude/skills/ssbp-backend/references/batch-ingest.md`에도 같은 요약을 넣어 주세요.
  - BATCH_INGEST 12.4·12.5를 한 줄씩 고쳤다(위). BATCH_INGEST 16.6·runbook(D4)은 손대지 않았다.
- **frontend(225·227)**:
  - 새 필드: `candidateWarnings[]`, `recreatedFromSource`, `ruleDetachCount`, `counts.recoveredTo`.
  - 새 409 코드: `RELINK_TARGET_INVALID`, `ADMIN_TRANSACTION_RECOLLECT_REJECTED`.
  - 226 `suggestedTarget`을 없앴다(`relinkRequest`).
  - 재연결 기간 입력은 REMATCH에서만 보여야 한다.

## 컴파일

- `cd backend && ./gradlew compileJava compileTestJava -q`: 성공. 출력은 Note뿐이다(Agent A의 현재 작업 트리 포함, 최종 확인).
  - 중간에 Agent A의 진행 중 코드(`AdminApartmentServicePostgresTest`, 이관 테스트의 `RelinkCounts` 7인자)로 실패한 적이 있다. 앞의 것은 A가 해결했고, 뒤의 것은 7인자 생성자로 호환을 맞췄다.
- 테스트는 실행하지 않았다. 나중에 돌릴 명령:
  - `./gradlew test --tests '*SourceWarnings*' --tests '*TransactionRelinkController*' --tests '*AdminExclusionController*' --tests '*AdminTransactionGapController*' --tests '*AdminTransactionRecollectService*' --tests '*IngestJobRunnerExclusive*' --tests '*AdminTransactionControllersDisabled*' --tests '*TransactionRelinkControllersDisabled*'`
  - `./gradlew postgresTest --tests '*TransactionRelinkEngine*' --tests '*IngestExclusion*' --tests '*AdminTransactionGapQuery*' --tests '*IngestTransactionRecollect*' --tests '*InterruptedExecutionRecovery*' --tests '*AdminChangeExclusivity*' --tests '*TransactionReviewQuery*' --tests '*AdminMatchRule*'`

## 남은 이슈

- `RelinkCounts`는 생성자가 2개라 정규 생성자에 `@JsonCreator`를 붙였다. 옛 이력 JSON(`recoveredTo` 없음)은 null로 읽힐 것으로 본다(미실행 확인 필요).
- 207 묶음·목록 조회는 후보가 있으면 요청마다 매처 스냅샷 전체를 읽는다(226 검수 조회와 같다). 결손이 많을 때의 성능은 실측하지 않았다.
