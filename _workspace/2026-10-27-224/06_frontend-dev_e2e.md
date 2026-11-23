# 06 frontend-dev 실제 API 확인(E2E) — S15P31F104-224

- 일시: 2026-10-27 12:35~12:41 KST. 로컬 백엔드(8080, 카카오 키 반영 후 재시작된 상태)와 관리자 웹 dev 서버(5174, HMR)에 붙어 확인. 둘 다 띄우거나 끄지 않음.
- 방법: 03과 같음. 설치돼 있던 Chrome 을 headless 로 띄우고 Node 24 내장 WebSocket 으로 DevTools 프로토콜을 직접 호출(스크래치 폴더의 일회용 스크립트, 저장소 밖). 지도 클릭·마커 드래그는 `Input.dispatchMouseEvent` 로 실제 마우스 이벤트를 보냄. 네트워크 요청·응답 코드·본문과 콘솔 오류를 기록. 쿠키·XSRF 값은 출력하지 않음.
- 기준: 05_round1(m1~m4)이 반영된 작업 트리.
- 시작 전 DB 기준(읽기 조회): 수동 단지 0건, `max(apartment.id)=3422`, `apartment_transfer_history` 0건, `transaction_relink_history` 0건.

## 1. 만든 데이터(전부 정리됨)

| 항목 | 값 |
|---|---|
| 테스트 수동 단지 A | #3423 `[테스트224] 등록검증단지`, `MANUAL-d079c0c6-c720-47b7-99ee-95aac8c63e83`, 등록 주소 `서울 강동구 성내로 25`(강동구청, 성내동 1174010800). 수정 2회 뒤 이관으로 삭제 |
| 테스트 수동 단지 B | #3424 `[테스트224] 미매칭복귀단지`, `MANUAL-0523ffd7-c4a4-4637-9bc0-c7b7f2c7365a`, `서울 강동구 천호대로 1017`(천호동 1174010900). 225 진입으로 등록 → 이관으로 삭제 |
| 이관 이력 | `apartment_transfer_history` #1(3423 → 3422, 12:39:22), #2(3424 → 3422, 12:39:39). 재연결 이력은 생기지 않음(`transaction_relink_history` 0건) |
| 이관 대상 | 기존 K-apt #3422 `고덕리엔파크1단지`(강동구). 옮겨진 참조 0건, 이름·주소·출처·updated_at 변화 없음 확인 |

끝난 뒤 DB(읽기 조회): 수동 단지 0건, id 3423·3424 없음, 이관 이력 2행만 남음(감사 기록이라 그대로 둠). 병합·전환·별개 확정은 실행하지 않음. 실패한 등록 요청(법정동 불일치 400)은 저장된 것이 없음.

## 2. 항목별 결과

### 과제 1 — 수동 등록 끝단(A, #3423): 통과
- 기존 단지 찾기 `[테스트224]` → `GET …/apartments?keyword=[테스트224]&page=0&size=10` 200, "검색 결과가 없어요. 표기(…)가 다를 수 있어요."
- 주소 검색 `POST …/geocode` 200 → 후보 1건 "이 주소 사용" → 주소 `서울 강동구 성내로 25`, 법정동코드 `1174010800`, 시군구 `강동구`, 법정동 `성내동`(지번 주소에서 추정), 위경도 채움, 지도 마커 표시.
- 지도 클릭 → 위경도 칸이 (37.530160973856, 127.12379233466) → (37.5294823, 127.1250987)로 바뀜. 마커 드래그 → (37.5300976, 127.1238112)로 바뀜. 위경도 칸에 값 입력 → 마커가 지도 중심으로 이동(오차 0px). 좌표 양방향 맞춤 확인.
- 중복 확인 `POST …/duplicate-check` 200 `NO_CANDIDATE` → 파랑 안내, 등록 활성.
- 등록 `POST …/apartments` **201**. 본문의 선택값 3개가 `null`, `confirmDistinct` 키 없음.
- `/apartments/3423` 이동 → "등록했어요.", 출처 "수동 등록", 단지코드 `MANUAL-…`, 세대수·준공 연월·주차 대수 "모름", 등록 근거 전문, "관리자 #1 · 2026-10-27 12:36", 버튼 "목록으로·수정·삭제·이관".
- m2: 마운트 뒤 `history.state.usr` 가 null 로 비워짐. 새로고침 뒤 "등록했어요." 다시 안 뜸.

### 과제 2 — 법정동 불일치 400: 통과
- 같은 등록 화면에서 법정동코드를 `1174011000`(다른 동)으로 바꾸고 중복 확인(200, NO_CANDIDATE) → 등록 → `POST …/apartments` **400** `APARTMENT_LEGAL_DONG_MISMATCH`.
- 법정동코드 칸 아래에 "주소 검색 결과의 법정동코드와 다릅니다." / "주소 검색 결과 법정동코드: 1174010800" 두 줄이 표시되고, 그 칸으로 스크롤. 화면·입력 유지, 저장 없음.
- 코드를 `1174010800` 으로 되돌리자 "입력이 바뀌어 다시 확인이 필요해요"와 함께 등록 비활성 → 다시 확인 후 활성(과제 1의 등록으로 이어짐).

### 과제 3 — 수정 저장(#3423): 부분 통과(매칭 경고는 로컬 데이터로 재현 불가)
- 수정 진입 시 상세 값 전체(등록 근거 포함)로 폼이 채워짐. 비어 있던 세대수는 빈 칸.
- 수정 1: 세대수 120·준공 2020-05·주차 30 → 저장 2연타 → `PATCH …/apartments/3423` **1건 200**. 상세에 "저장했어요." 표시, 세 값 반영.
- 수정 2: 세대수 칸 비우기 + 주소를 `서울 강동구 상일로 152` 로 바꿔 주소 검색 후보 선택(법정동 1174011000·강일동·좌표 갱신) → 저장 → `PATCH` **1건 200**. 본문 `"householdCount":null`, `sourceNote` 전문 유지, 나머지 선택값(2020-05·30) 유지, 주소가 바뀌어 서버가 법정동을 다시 검사했고 통과함. 상세 세대수 "모름".
- m2: 새로고침·뒤로가기→앞으로가기 뒤 "저장했어요."와 경고 모두 다시 안 뜸.
- **matchingWarning 표시: 로컬에서 재현 불가.** 서버 영향 추정(`ManualMatchingImpactCalculator`)은 원문이 있는 자동 매칭 거래를 다시 매칭해 보거나, 이 단지에 붙은 거래만 셉니다. 그런데 로컬 DB 의 `transaction_source_record` 가 0건이라 원문이 있는 거래가 없고, 테스트 단지에 붙은 거래도 0건이라 응답이 항상 `matchingWarning: null` 입니다. 그래서 기존 K-apt 단지(#3422)와 같은 도로명으로 옮겨도 경고가 없었습니다. 표시 로직(요약 문구 `matchingWarningSummary`, `detailFlash` 의 경고 읽기)은 단위 테스트로만 확인했습니다. 원문 적재가 있는 환경에서 다시 볼 항목.
- 수정 2 때문에 #3423 이 잠시 #3422 와 같은 도로명이었으나, 그사이 수집이 돌지 않았고 과제 5에서 #3423 을 #3422 로 이관해 삭제함.

### 과제 4 — 225 진입 → 등록 → 결과 창 → 복귀(B, #3424): 통과
- 진입 `/apartments/new?returnTo=/transactions/unmatched?aptSeq=11740-9999&name=[테스트224] 미매칭복귀단지&address=서울 강동구 천호대로 1017&legalDongCode=1174010900&aptSeq=11740-9999`(인코딩됨)
  - 상단 "미매칭 화면에서 왔어요(실거래 aptSeq 11740-9999). 등록하거나 기존 단지를 고르면 미매칭 화면으로 돌아가요.", 뒤로 버튼 "미매칭 화면으로"
  - 이름·주소·법정동코드 미리 채움, 시군구 "강동구" 자동
- 주소 검색 → 후보 선택 → 중복 확인 NO_CANDIDATE → 등록 **201**(#3424)
- 결과 창: "#3424 [테스트224] 미매칭복귀단지 을(를) 등록했어요 / 단지코드 MANUAL-0523ffd7-…. 미매칭 화면으로 돌아가 이 단지로 이어서 작업할 수 있어요." 버튼 "미매칭 화면으로 돌아가기"
- 확인 → `/admin/transactions/unmatched?aptSeq=11740-9999&linkApartmentId=3424`
- m1 문구(aptSeq=11740-9999 진입):

| returnTo | 상단 안내 | 뒤로 버튼 |
|---|---|---|
| `/transactions/unmatched?…` | 미매칭 화면에서 왔어요(실거래 aptSeq 11740-9999). 등록하거나 기존 단지를 고르면 미매칭 화면으로 돌아가요. | 미매칭 화면으로 |
| `/transactions/matches/relink?…` | 검수·재연결 화면에서 왔어요(…). … 검수·재연결 화면으로 돌아가요. | 검수·재연결 화면으로 |
| `/transactions/somewhere?x=1` | 이전 화면에서 왔어요(…). … 이전 화면으로 돌아가요. | 이전 화면으로 |
| 없음 | 실거래 aptSeq 11740-9999의 원문 값으로 채웠어요. | 목록으로 |
| `https://evil.example`(거부) | 실거래 aptSeq 11740-9999의 원문 값으로 채웠어요. | 목록으로 |

### 과제 5 — 이관 미리보기·실행(A·B → K-apt #3422): 통과
- 수동 단지 상세 "삭제·이관" → `/apartments/{id}/transfer`. 대상 검색은 `districtCode=11740` 으로 걸러지고 자기 자신은 빠짐. #3422 선택, 사유 입력.
- 미리보기 `POST …/{id}/transfer/preview` 200: 옮길 거래 0건, aptSeq 없는 거래 0건, 재연결 단계 없음("재연결할 단계가 없어요"), 참조 13종 이전 0 / 삭제 0, 경고 없음, `ingestRunning=false`.
- 확인 체크 전에는 실행 비활성, 체크 후 활성. 실행 2연타 → `POST …/{id}/transfer` **1건 200**. 본문은 `{targetApartmentId, reason}` 만(미리보기 결과 값 없음).
- 결과: "이관했어요 (이력 #1). 수동 단지 #3423를 지웠어요 / 거래·참조를 #3422로 옮겼어요." + "대상 단지 #3422 상세", 단계 표·참조 표. #3424 도 같은 결과(이력 #2).
- 실행 뒤 `/apartments/3423`·`/apartments/3424` → `GET` 404 → `merge-history` 200(빈 배열) → "찾을 수 없는 단지예요 / 병합·이관으로 삭제됐을 수 있어요." + 목록 버튼.
  - 참고: 병합은 이력으로 "#X는 #Y로 병합됐어요"까지 안내하지만, 이관은 id 로 이관 이력을 찾는 API 가 없어 일반 안내까지만 나옵니다(다른 레이어 요청 R7 후보).

### 과제 6 — m3(병합 409)·m4(조회 403): 지시대로 생략, 단위 테스트(05 기록)로 갈음

## 3. 이번에 고친 것(E2E 중 발견)

- `admin/src/pages/apartments/ApartmentDetailPage.tsx`: 수동 단지 상세에서 콘솔 경고 2종이 나와 고침.
  - 헤더 버튼 배열의 "목록으로" 버튼에 `key` 가 없던 것 → `key="back"` 추가.
  - Descriptions 의 `span: 2` 가 반응형 1열일 때 열 수와 안 맞던 것 → 한 줄 전체 항목을 `span: 'filled'` 로 바꿈(5곳).
  - 고친 뒤 #3422 상세·#3423 404 화면 모두 콘솔 오류 0건. 그 밖의 모든 E2E 단계에서도 콘솔 오류 0건.
- `admin/README.md` "225·227이 가져다 쓰는 것"에 `describeQueryError`·`classifyReturnTo` 를 한 줄씩 추가(내용 추가만).

## 4. 명령 결과(`admin/`)

- `npm run typecheck`: 오류 0
- `npm test`: Test Files 10 passed, Tests 103 passed
- `npm run build`: 성공(메인 청크 500 kB 초과 경고만, 기존과 같음)
- `npx prettier --check README.md src/pages/apartments/ApartmentDetailPage.tsx`: 통과

## 5. 스크린샷(저장소 밖)

`C:/Users/SSAFY/AppData/Local/Temp/claude/c--Users-SSAFY-Desktop-pjt3-S15P31F104/edfa2281-0f25-4ac1-ad8c-31d744d9d52a/scratchpad/shots/`
- `e1-legal-dong-mismatch.png`, `e1-detail-after-create.png`, `e2-edit-matching-warning.png`(경고 없음 상태), `e3-register-result-modal.png`, `e4-transfer-preview-3423.png`, `e4-transfer-result-3423.png`, `e4-transfer-preview-3424.png`, `e4-transfer-result-3424.png`

## 6. 남은 것 / 다른 레이어 요청

- matchingWarning 화면 표시(등록·수정·중복 확인): 원문(`transaction_source_record`)이 적재된 환경에서 실제 확인 필요.
- 이관 경로 중 PARTIAL/FAILED·`OTHER_APARTMENT_TRANSACTIONS_MOVED` 경고·`MATCH_RULE_CONFLICT` 는 테스트 단지에 거래가 없어 실제로 보지 못함(단위 테스트로만 확인).
- R7(제안, backend): 아파트 id 로 이관 이력을 찾는 조회(예: `GET …/{id}/transfer-history`). 있으면 삭제된 수동 단지 상세에서 "#3423은 #3422로 이관됐어요"처럼 안내할 수 있음. 지금은 일반 404 안내.
