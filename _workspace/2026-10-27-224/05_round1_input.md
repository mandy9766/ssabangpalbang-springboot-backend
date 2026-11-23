# 05 round1 수정 요청 — S15P31F104-224 (2026-10-27 사용자 승인: 작은 문제 함께 수정)

출처: 04_contract-reviewer_findings.md(m1~m4), 04_qa-runner_report.md(README prettier 불일치).

- m1: 등록 화면 진입 문맥·복귀 문구가 225 전용 하드코딩. returnTo 경로 접두로 화면 이름을 고르거나("/transactions/unmatched" → 미매칭 화면, "/transactions/matches" → 검수·재연결 화면) 중립 문구("이전 화면")를 쓴다. returnTo가 허용 밖이라 무시된 경우 "돌아가요" 안내를 띄우지 않는다. 227 스펙(docs/review/spec-admin-transaction-link-review-web.md)이 재연결 화면에서 buildApartmentRegisterUrl로 진입하는 경우를 반드시 맞춘다.
- m2: 상세의 등록·저장 안내와 matchingWarning이 location.state로만 전달돼 새로고침·뒤로가기 후 다시 뜸 → 표시 후 state를 비운다(replace).
- m3: 병합 실행 409 APARTMENT_MERGE_INGEST_RUNNING 문구와 실행 버튼 상태 불일치 → 이관(I/O "미리보기 유지")과 일관되게 문구를 "잠시 뒤 다시 실행"으로 맞추거나 미리보기를 지운다.
- m4: 조회 GET 403에 변경용 문구 → isForbiddenError면 "권한이 없어요"(재시도 없음).
- README: `npx prettier --write admin/README.md`(내용 변경 없이 형식만).
