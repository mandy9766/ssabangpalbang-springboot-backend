# 04 contract-reviewer — S15P31F104-225 (오케스트레이터가 반환 본문 요약 저장)

요약: BLOCKER 1(B1), MAJOR 0, MINOR 4(m1~m3 frontend-dev, m4 backend-dev). qa: typecheck·326 tests·build·prettier 통과.

## BLOCKER
- **B1** 작업 화면이 응답 묶음의 aptSeq를 확인하지 않음 + 필요한 BE 필터(c54e796)는 develop에 없음 — `WorkspaceView.tsx:84-89`(`group = groupQuery.data?.content[0] ?? null`), `LinkRulePanel.tsx:222`(`aptSeq = group.aptSeq`), `ExclusionModal.tsx:197·233`. 필터를 모르는 백엔드는 쿼리를 무시하고 전체 1위 묶음을 돌려줌 → 화면은 URL aptSeq(예 11500-2222)를 보이지만 요약·판정·후보·규칙 적용·단지 제외는 다른 aptSeq(11680-9999)로 실행 → 다른 단지 결손 전체가 IGNORED가 될 수 있음. 고칠 것: (1) `group && group.aptSeq !== aptSeq`면 요약 미사용·오류("서버가 aptSeq 필터를 지원하지 않아요") (2) `LinkRulePanel`·`ExclusionModal`은 URL aptSeq를 넘겨받음 (3) MR 설명에 "BE aptSeq 필터 MR 머지 후 머지" 선행 조건.

## MINOR
- **m1** 제외 해제 결과가 재처리 실패여도 성공 표시 — `ExclusionListPage.tsx:276-295`. `reprocess.status==='FAILED'` 또는 `stillFailed>0`이면 warning + 오류 건수.
- **m2** 규칙 삭제 응답 `detachedTransactions` 무시 — `ActiveRulesTable.tsx:93-96`. 미리보기 0건이었어도 응답 >0이면 경고 + 227 링크.
- **m3** 전부 해결 뒤 "바뀌지 않은 저장 거래" 안내 사라짐 — `ReprocessResultView.tsx:143`. 적용 직전 `linkedApartments`를 outcome에 보관.
- **m4**(BE) Swagger 설명 띄어쓰기 "묶음마다단지명" — `wt-be225 AdminTransactionGapController.java:48`.

## 범위 밖
원문 미보관 결손 수 필드, R3~R9 그대로. `COMPLETED + failedWithError>0` 분기는 BE상 도달 불가 방어 코드(결함 아님).

## 확인한 계약(문제 없음)
타입↔DTO 전 항목, 오류 코드·data 키, 실행 중 409 유지, 401/403, 결과 불명, 범위 미선택·빈 동 요청 없음·미리보기 stale 차단·적용 본문 = preview.request, 같은 아파트 규칙 시 적용 허용(BE 안전), 중복 제출 전 경로, 224 등록 진입·복귀, 227 재연결 진입(기간·사유 미전달), 금지 문구·비밀값, BE c54e796 조건·검증.
