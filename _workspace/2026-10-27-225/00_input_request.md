# 00 입력 — S15P31F104-225 [ADMIN-FE-002] 미매칭 실거래 관리 화면

- 요청일: 2026-10-27
- 기준 커밋: develop `d234e94ec179cfb4276cc79569c10f0c73472b59` (짝 BE 207·226 머지 완료)
- 요청자 지시: "승인, 수정하면서 동시에 225 스펙 작성"
- 구현 순서: 224 → 227 → 225 (225는 마지막, 224·227 화면을 이어 씀)
- 선행 스펙(승인): 224 `docs/review/spec-admin-apartment-web.md`(공통 기반·등록 화면 진입/복귀 계약 registerLink: `/apartments/new?returnTo=&name=&address=&legalDongCode=&dongName=&aptSeq=`, 복귀 시 `linkApartmentId`), 227 `docs/review/spec-admin-transaction-link-review-web.md`(225 → 227 재연결 진입 계약 `relinkPrefillFromRequest`·`buildRelinkUrl`, `/transactions/matches/relink?...&from=unmatched&returnTo=`, 227이 `api/matchRules.ts`를 규칙 목록만 만들고 225가 확장).
- 224 구현은 브랜치 `feature/S15P31F104-224-admin-apartment-web`(미커밋, round1 수정 중). 227은 아직 구현 전.

## Jira 원문 요약 (S15P31F104-225, 담당 mandy9766, 진행 중, 8SP, S04)

### 목적
관리자가 미매칭 원본과 후보 아파트를 비교하고 적용 범위를 확인한 뒤 연결·재처리·제외할 수 있게 한다.

### 처리 범위 — FE
- 관리자 웹에서 aptSeq별 미매칭 묶음, 거래 건수·동·기간·사유·처리 상태와 페이지 조회·필터를 제공한다.
- 실거래 원본 단지명·도로명·지번·건축연도와 후보 아파트 정보를 나란히 보여 준다. 수집 실패·미등재 의심·후보 다수·원본 미확보를 구분한다.
- 기존 단지 검색·선택 및 아파트 수동 등록 화면 진입·복귀를 연결한다.
- 단지 전체/특정 동 적용 범위를 명시적으로 선택하고 변경 대상·영향 건수를 먼저 표시한다. 동 미입력을 단지 전체 선택으로 간주하지 않는다.
- 수동 연결·선택 결손 재처리, 개별/단지 제외·제외 해제와 사유 입력을 연결한다. 기존 저장 거래 변경이 필요하면 검수·재매칭 흐름과 연결해 누락을 알린다.
- 진행 중·성공·일부 실패·건너뜀·재시도 결과를 표시하고 중복 제출을 막는다.

### 인수 조건
- 목록 → 원본·후보 비교 → 범위 확인 → 실제 연결·재처리 결과 확인까지 실제 BE API로 동작한다.
- 수동 등록한 단지를 돌아와 선택할 수 있다.
- 제외·해제와 새로고침 후 상태가 서버와 일치한다.
- 원본 없음, 후보 없음/다수, 동 정보 없음, 빈 목록·권한·통신 오류를 구분한다.

### 범위 경계·연계
- 아파트 등록 폼은 224, 이미 매칭된 거래의 검수·이력·재매칭 화면은 227을 재사용한다.
- 짝 BE: 207(실거래 원본 보관·미매칭 수동 연결 API). 목업만으로 완료하지 않고 실제 API 연동까지 확인한다.
- 공통: 관리자 전용 서버 권한(BE-071), 관리자 웹 공통(FE-035).
- 미매칭을 모두 K-apt 미등재라고 단정하지 않는다. 강남구 검토 수치를 전수 결과로 표현하지 않는다. 마감 11/17.

## 오케스트레이터 확인 사실
- 짝 BE 계약: `docs/API.md` 207 절(결손 묶음·목록·원문 조회, 수동 매칭 규칙 미리보기·적용·삭제, 결손 제외 규칙 생성·해제, 원문 보완 재수집), 226이 추가한 `candidateWarnings`·409 `relinkRequest`, match-v2 `REVIEW_REQUIRED` 결손. BE 스펙 `docs/review/spec-admin-transaction-gap-link.md`(D3 제외 해제 시 원문으로 결손 재생성, D5 후보 경고 공용, 재수집 tryLock 409·원인별), `docs/review/spec-admin-transaction-relink.md`(D2 규칙 작업 기간 지정 금지).
- 경로 `/api/v1/admin/apartment/**`, APARTMENT 권한, 쓰기 CSRF. 실행 중 409 코드는 `ADMIN_TRANSACTION_INGEST_RUNNING` 등(224 스펙 계약 문제 3).
- 사용자 의견(227 논의 중): "미매칭된 것들을 제일 먼저 보여 주고, 실거래는 단지(aptSeq) 단위로 합쳐서 보여 준다." 207 묶음 API가 이미 aptSeq 단위다.
- 224·227 결정 승계: 지도 Leaflet+OSM(224 컴포넌트 재사용), 새 테스트 도구 미도입(순수 로직 단위 테스트 + 실제 백엔드 수동 시나리오).
