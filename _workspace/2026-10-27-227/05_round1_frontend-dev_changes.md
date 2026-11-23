# 05 round1 frontend-dev 변경 — S15P31F104-227 수정 라운드 1

- 입력: `04_contract-reviewer_findings.md` M1(필수) + m1~m5
- 브랜치: `feature/S15P31F104-227-admin-transaction-link-review` (미커밋, commit 안 함)
- 범위: `admin/src/pages/transactions/matches/**` 만. 224 공통 파일·`src/api/**`·routes·README 는 이번 라운드에서 손대지 않음.
- 225 가 import 할 export(`RelinkPrefill`, `RelinkScopeChoice`, `buildLinkListUrl`, `isOutcomeUnknown`, `formatActor`, `buildRelinkUrl`, `relinkPrefillFromRequest` 등) 이름·시그니처 변경 없음(추가만).

## 지적별 수정

| # | 수정 | 파일 | 테스트 |
|---|---|---|---|
| M1 | `summarizeRelease(counts, progress?)` 에 `status`·`recoveryDone` 을 받아 `settled` 추가. `recoveredTo=null` 이거나 `status!=='SUCCEEDED'`·`recoveryDone=false` 면 `settled=false`, `remainingDetached=null`. 결과 카드·이력 상세는 미확정이면 미매칭 링크 없이 `releasePendingCopy`("규칙 해제로 N건을 떼어냈어요. 결손 복구 단계가 끝나지 않아 … 아직 정해지지 않았어요.") info 안내만, 확정일 때만 "N건은 … 미매칭(결손)으로 남아 …" + 미매칭 링크 | `relinkForm.ts`, `copy.ts`, `RelinkResultView.tsx`, `RelinkHistoryDetailPage.tsx` | `relinkForm.test.ts` 270행 기대값 수정(null → `remainingDetached:null, settled:false`) + PARTIAL·recoveredTo=null, 복구 오류 PARTIAL/FAILED/RUNNING/recoveryDone=false 케이스 추가, `copy.test.ts` 문구 검사 |
| m1 | `RelinkCurrentState` 에 `linksState/linksError/onRetryLinks`, `rulesState/rulesError/onRetryRules` 추가. 받은 값 없이 실패면 표 대신 경고 Alert(`describeQueryError`, 403 이면 다시 시도 버튼 없음). 판단은 `fetchedTableState` | `relinkForm.ts`, `RelinkScopeFields.tsx`, `RelinkPage.tsx`, `copy.ts`(`linksLoadFailed`, `rulesTableLoadFailed`) | `fetchedTableState` 4케이스 |
| m2 | `useRelinkRetry(onResult, { onLatest? })`: 409 `RELINK_HISTORY_NOT_RETRYABLE` 이면 `statusUnknown=true` 후 `fetchQuery(relinkKeys.detail)` 로 최신 이력을 받아 `resultFromHistory` 로 `onLatest` 호출(성공 시 `statusUnknown=false`). 재연결 화면은 결과 카드를 최신 상태로 교체, 못 받으면 제목 "상태를 확인하지 못했어요". 이력 상세는 `onLatest` 로 이전 재시도 안내를 지워 새 이력 상태 안내로 돌아감. 제목 계산을 `relinkStatusTitle` 하나로 모음 | `RelinkResultView.tsx`, `RelinkPage.tsx`, `RelinkHistoryDetailPage.tsx`, `relinkErrors.ts`, `relinkHistory.ts` | `relinkStatusTitle(…, {statusUnknown:true})`, `resultFromHistory` |
| m3 | `failedWithoutChanges(counts, ruleChanged?)` = `ruleChanged!==true && scanned=0 && ruleDetached=0 && recovery.resolved=0`. FAILED 이고 이 조건일 때만 "바뀐 것이 없어요", 아니면 `RESULT_COPY.failedAfterChanges`("…실패 전에 반영된 단계가 있을 수 있어요. 아래 단계·건수를 확인해 주세요."). 이력 상세 상단·재시도 안내·결과 카드 모두 `relinkStatusTitle` 사용 | `relinkErrors.ts`, `copy.ts`, `RelinkHistoryDetailPage.tsx`, `RelinkResultView.tsx` | ruleChanged·scanned·ruleDetached·recovery 각각, SUCCEEDED/PARTIAL/RUNNING |
| m4 | `showTypeMismatch({rulesReady,type,available,executed})`: 실행 뒤(새 미리보기 전) 경고 숨김 | `relinkForm.ts`, `RelinkPage.tsx` | 실행 전 경고/실행 뒤 없음/규칙 미수신·목표 없음·맞는 목표 |
| m5 | `isSameScope`·`isPrefilledScope(entry, {aptSeq, scope})`: 진입 aptSeq·범위와 지금 aptSeq·범위가 모두 같을 때만 "미매칭 화면에서 넘어온 범위" 태그 | `relinkForm.ts`, `RelinkPage.tsx` | 동 trim, 범위 변경·지움, 다른 aptSeq 에서 같은 범위, 범위 없이 진입 |

## 판단 메모

- M1 `settled` 판단: 서버 `TransactionRelinkEngine` 은 복구 단계에서 오류가 나면 `recoveredTo` 를 채운 채 PARTIAL 로 끝내고, 재시도 때 복구를 다시 한다(`recoveryDone=false`). 그래서 `recoveredTo !== null` 만으로는 부족해 `status==='SUCCEEDED'`(이력은 `recoveryDone` 도) 를 함께 본다. `summarizeRelease` 는 225 계약 export 가 아니고 admin 안 호출처는 두 화면뿐이라 반환 모양(`remainingDetached: number | null`, `settled` 추가)을 바꿨다.
- m3 실행·재시도 응답의 FAILED 는 서버상 커밋이 없을 때만 나오지만(`committed=false`), 응답에는 `ruleChanged` 가 없어 건수로만 판단하도록 같은 함수를 썼다.
- m2 NOT_RETRYABLE 은 SUCCEEDED 뿐 아니라 다른 실행이 잡은 경우(`markRetrying=0`)에도 오므로 고정 문구 대신 최신 이력 상태로 제목을 정한다(RUNNING 이면 "상태를 확인하지 못했어요"). 오류 문구 "이미 완료된 이력이에요."(`relinkErrors.ts` 의 `RELINK_ERROR_OVERRIDES`) 는 지적 범위 밖이라 그대로 둠.

## 명령 결과

- `cd admin && npm run typecheck` — 오류 0
- `cd admin && npm test` — 17 files / 238 tests 통과(이전 224 → +14)
- `cd admin && npm run build` — 성공("chunk > 500 kB" 경고는 기존과 같음)
- `npx prettier --check src/pages/transactions/matches src/api/{relinks,transactionLinks,matchRules}.ts src/routes.tsx src/pages/apartments/ApartmentTransferPage.tsx README.md` — 통과
- 로컬 백엔드·dev 서버는 띄우거나 끄지 않음. 화면 확인은 이번 라운드에서 하지 않음(화면 미확인 — 로컬 DB 에 해제·PARTIAL 이력 사례가 없어 단위 테스트로 갈음).

## 남은 이슈

- 범위 밖으로 남긴 것: API.md R5 보강(재시도 409 `data={historyId,status}`, `RELINK_HISTORY_NOT_FOUND data={historyId}`), `from=history` 호출처 없음.
- `RELINK_ERROR_OVERRIDES` 의 "이미 완료된 이력이에요."는 다른 실행이 잡은 409 에도 쓰임 — 이번엔 최신 상태로 제목을 바로잡는 것까지만 함.
