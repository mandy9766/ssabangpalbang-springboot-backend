# 05 round1 frontend-dev changes — S15P31F104-225 (B1·m1~m3)

범위: 04 findings의 B1(필수)과 m1~m3. m4(BE Swagger)는 범위 밖. 224·227 파일은 건드리지 않았고 커밋하지 않음.

## 변경 파일 (모두 `admin/`)

- `src/pages/transactions/unmatched/groupSummary.ts` — `resolveWorkspaceGroup(content, aptSeq)` 추가(found / empty / mismatch). `registerPrefill(group, aptSeq)`: aptSeq를 화면 값으로 받음
- `src/pages/transactions/unmatched/WorkspaceView.tsx` — 묶음을 resolver로 판정. mismatch면 요약·판정·후보·연결·제외·결손표 없이 오류 Result("서버가 aptSeq 필터를 지원하지 않아요" + 요청/응답 aptSeq + 다시 불러오기·목록으로). `LinkRulePanel`·`ExclusionModal`·`registerPrefill`에 URL aptSeq 전달. `useMatchRuleApply`에 `linkedApartments` 전달
- `src/pages/transactions/unmatched/LinkRulePanel.tsx` — `aptSeq` prop 추가, `group.aptSeq` 제거(미리보기·적용 본문·같은 범위 규칙 찾기·재연결 URL 모두 화면 값)
- `src/pages/transactions/unmatched/ExclusionModal.tsx` — `aptSeq` prop 추가. 단지 제외 본문, 409 재연결 URL, 제외 목록 링크, 검수 링크 모두 화면 값
- `src/pages/transactions/unmatched/useMatchRuleApply.ts` — outcome(result·unknown)에 적용 직전 `linkedApartments` 스냅샷 보관(m3)
- `src/pages/transactions/unmatched/ReprocessResultView.tsx` — `group` prop 제거, "바뀌지 않은 저장 거래" 안내를 outcome 스냅샷으로 계산(m3)
- `src/pages/transactions/unmatched/linkForm.ts` — `linkedSnapshot(current, previous)`(m3), `deleteDetachedNotice(result)`(m2)
- `src/pages/transactions/unmatched/ActiveRulesTable.tsx` — 삭제 응답 `detachedTransactions>0`이면 성공 토스트 대신 닫을 수 있는 경고 Alert + 227 검수 화면 링크(m2)
- `src/pages/transactions/unmatched/exclusionForm.ts` — `releaseOutcome(result)`(m1)
- `src/pages/transactions/unmatched/ExclusionListPage.tsx` — 해제 결과: FAILED·stillFailed>0·failedWithError>0이면 Result `warning`, 제목은 `releaseTitle`(중단·여전히 실패·오류 건수), 오류 건수 덧붙임(m1)
- `src/pages/transactions/unmatched/copy.ts` — `WORKSPACE_COPY.filterUnsupported`·`retry`, `filterUnsupportedDetail`, `detachedAfterDeleteCopy`, `releaseTitle`
- 테스트: `groupSummary.test.ts`(B1 4건 + registerPrefill 시그니처), `linkForm.test.ts`(m3 3건, m2 2건), `exclusionForm.test.ts`(m1 3건), `copy.test.ts`(새 문구 금지어 검사 대상에 추가)
- `README.md` — 작업 화면 절에 mismatch 동작·요청 aptSeq는 주소 값·"BE aptSeq 필터 MR 먼저 머지" 선행 조건

## 지적별 처리

- **B1 완료.** (1) `group.aptSeq.trim() !== aptSeq.trim()`이면 묶음 미사용 + 오류 화면. 이 상태에서는 group이 null이라 결손 표본·중복 확인 쿼리도 꺼지고 헤더의 원문 재수집·단지 제외 버튼도 나오지 않음. (2) 서버로 aptSeq를 보내는 경로 전수 확인 결과 `group.aptSeq`를 쓰던 곳은 `LinkRulePanel`(미리보기·적용·규칙 찾기·재연결), `ExclusionModal` 4곳(본문·재연결·제외 목록·검수 링크), `registerPrefill`(224 등록 prefill) 3군데였고 모두 URL aptSeq로 바꿈. 지금 `group.aptSeq`가 남은 곳은 묶음 목록 `GroupTable`(목록 화면이라 필터 없음, 행의 aptSeq로 작업 화면 진입, 맞음)과 표시용 `summaryFromGroup.aptSeq`(요청에 안 씀)뿐. `GapTable`·`AptSeqExclusions`·규칙 조회·헤더 링크는 원래부터 URL aptSeq. 원문 재수집은 aptSeq를 보내지 않음(lawdCodes), 결과 "다시 처리"는 outcome.request(URL aptSeq로 만든 본문). (3) MR 설명 선행 조건은 README에 적었고, MR 초안에도 "BE aptSeq 필터 MR(c54e796) 머지 후 머지"를 넣어 달라는 요청.
- **m1 완료.** 해제 결과가 재처리 FAILED·stillFailed>0·failedWithError>0이면 warning + 중단/실패/오류 건수.
- **m2 완료.** 미리보기 0건이었어도 삭제 응답 `detachedTransactions>0`이면 경고("…저장 거래 N건이 단지에서 떼어져 미매칭으로 돌아갔어요…") + 검수 화면(`buildLinkListUrl({aptSeq: rule.aptSeq})`) 링크. 0건이면 기존처럼 성공 토스트, ALREADY_DELETED면 info.
- **m3 완료.** 적용 직전 묶음의 `linkedApartments`를 outcome에 보관. 전부 해결돼 묶음이 사라진 뒤 "다시 처리"를 해도 이전 스냅샷을 이어받아 안내가 남음.

## 명령 결과 (`admin/`)

- `npm run typecheck` 통과
- `npm test` 24 files, 338 tests 통과(이전 326 → +12)
- `npm run build` 통과(기존 chunk size 경고만)
- `npx prettier --check src/pages/transactions/unmatched src/api/{matchRules,transactionGaps,exclusions}.ts src/routes.tsx README.md` 통과
- 화면 미확인: 로컬 백엔드는 필터가 있는 브랜치라 mismatch 상황은 단위 테스트(`resolveWorkspaceGroup`)로만 확인. 백엔드·dev 서버는 띄우거나 끄지 않음

## 스펙과 다르게 한 결정

- mismatch 판정은 aptSeq 비교만 함(`totalElements>1` 같은 추가 신호는 쓰지 않음). 필터 없는 서버가 우연히 같은 aptSeq 1위 묶음을 주면 그 값은 같은 aptSeq 서버 집계라 그대로 씀.
- m2의 "227 링크"는 재연결이 아니라 검수 화면으로 연결함. 삭제 뒤에는 규칙이 없어 RULE_RELEASE 재연결 대상이 아니고, 떼어진 거래는 이 화면 결손 목록에 다시 나오기 때문.

## 다른 레이어 요청

- MR 설명(오케스트레이터): "BE aptSeq 필터 MR 머지 후 머지" 선행 조건.
- m4(BE Swagger 띄어쓰기)는 backend-dev 몫.

## 남은 이슈

없음(이번 라운드 범위 기준).
