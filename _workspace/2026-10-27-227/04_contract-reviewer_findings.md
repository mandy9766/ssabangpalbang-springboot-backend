# 04 contract-reviewer — S15P31F104-227 (오케스트레이터가 반환 본문 요약 저장)

요약: BLOCKER 0, MAJOR 1(M1), MINOR 5(m1~m5). 모두 frontend-dev.

## MAJOR
- **M1** 해제 요약이 `recoveredTo=null`(복구 단계 전)을 "다시 붙은 것 0건"으로 취급해 미완료 상태에서 결손이 남았다고 단정 — `relinkForm.ts:258-268`(`summarizeRelease`: `counts.recoveredTo ?? []`), `RelinkResultView.tsx:100,142-155`, `RelinkHistoryDetailPage.tsx:103,228-239`, 테스트 `relinkForm.test.ts:270`이 이 동작을 고정. DTO `RelinkCounts.java:133-134` "복구 단계 전이면 null", `TransactionRelinkEngine.finishFailure`는 규칙 변경 커밋 뒤 실패 시 PARTIAL+그때까지 counts. 시나리오: RULE_RELEASE PARTIAL `{ruleDetached:12, recoveredTo:null}` → "12건은 다른 후보가 없어 미매칭으로 남아 …" + 미매칭 링크가 뜨지만 재시도 복구 단계가 일부를 다시 붙임. 고칠 방향: `recoveredTo === null`(또는 `recoveryDone=false`·`status!=='SUCCEEDED'`)이면 남은 결손 문구·링크를 숨기거나 "복구 단계 전이라 아직 정해지지 않았어요"로, 테스트 270행 기대값 수정.

## MINOR
- **m1** 재연결 화면 "현재 상태" 표가 조회 실패를 빈 결과로 표시 — `RelinkScopeFields.tsx:18-38,80-87`(error prop 없음), `RelinkPage.tsx:377-382`(isError 미전달). links 5xx/403에 "연결된 저장 거래가 없어요", 규칙 조회 실패 시 목표 칸과 규칙 표 문구 모순.
- **m2** 실행 화면에서 재시도 409 `RELINK_HISTORY_NOT_RETRYABLE` 후에도 결과 카드 제목이 "일부만 반영"으로 남음 — `RelinkResultView.tsx:60-63`(relinkKeys.detail만 무효화, 화면은 outcome.result 고정), 124-131(제목은 result.status).
- **m3** 이력 상세가 FAILED면 항상 "바뀐 것이 없어요" — `RelinkHistoryDetailPage.tsx:148-160`, `copy.ts:133`. 서버 retry는 규칙 변경·일부 묶음 커밋된 PARTIAL도 목표 무효면 FAILED. "바뀐 것 없음"은 `ruleChanged=false && scanned=0`일 때만, 그 밖은 단계·건수를 보라고 안내.
- **m4** 실행 성공 후 쿼리 무효화로 match-rules가 다시 조회돼 "고른 목표가 지금 범위의 규칙 상태와 맞지 않아요" 경고가 결과 위에 뜸 — `RelinkPage.tsx:153,289`, `RelinkTargetFields.tsx:106`. 실행 후(EXECUTED)에는 경고 숨김.
- **m5** 범위를 바꿔도 "미매칭 화면에서 넘어온 범위" 태그 유지 — `RelinkScopeFields.tsx:148-150`, `RelinkPage.tsx:399`. 진입 범위와 현재 범위가 같을 때만 표시.

## 범위 밖
- API.md R5 보강: 재시도 409 `data={historyId,status}`, `RELINK_HISTORY_NOT_FOUND` `data={historyId}`.
- `from=history` 진입값은 계약에만 있고 호출처 없음(편의 개선 후보).

## 결함 없음으로 확인
타입↔DTO 전 항목, 오류 코드·data 키, D2 기간 금지, 미리보기→실행 일관성·중복 실행 방지·결과 판정, 225 진입 계약(buildRelinkUrl 순서·relinkPrefillFromRequest·returnTo), 224 공통 파일 미수정(routes·ApartmentTransferPage 1곳·README만), 금지 문구·비밀값.
