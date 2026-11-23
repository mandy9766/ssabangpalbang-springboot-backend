# 04 contract-reviewer: 관리자 BE 검토 반영(2026-10-26) 확인 결과

(리뷰 에이전트가 파일 작성 제한으로 본문만 반환해 오케스트레이터가 저장함. 요지만 기록.)

## 요약
- fix-request A(D1~D5), B 12건, C 문서: 모두 작업 트리에 구현됨(일부 편차는 문서에 근거 있음).
- 빌드: `gradlew.bat compileJava compileTestJava` 오류 없음. 마이그레이션 V38~V44 불변, V45 신규, 번호 연속.
- BLOCKER 0, MAJOR 1(N1), MINOR 6(m1~m6).

## MAJOR
- **N1 (담당 A):** 이관 finish의 `ApartmentReferenceMover`가 수동 단지 M을 가리키던 "지운 규칙"(V40 소프트 삭제, 자동 매칭 금지 표시)을 대상 T로 옮긴다. 살아 있는 규칙이 없는 키(예: Z)에서는 T로의 자동 매칭이 즉시 막혀(`ApartmentMatcher` blocked), 다음 정기 수집이 T의 최근 Z 거래를 D2로 떼어낸다(`TransactionSyncWriter:130-134`). D1이 막으려던 결함과 같은 결과. 경고 `DELETED_MATCH_RULE_MOVED`는 즉시 영향을 알리지 않음.
  - 선택지: (a) M을 가리키던 지운 규칙은 이전하지 않고 삭제(이력에 스냅샷) / (b) 미리보기 경고로 영향 건수 표시.

## MINOR
- m1 PATCH가 runExclusive 밖(동기화 중 주소 변경 경쟁). fix-request 범위 밖.
- m2 이관 미리보기 `TRANSACTIONS_NOT_TO_TARGET`이 다른 아파트 결손까지 더해 부풀 수 있음.
- m3 RoadAddressKey 변경에도 MATCHER_VERSION 유지(오케스트레이터 결정, 스펙 기록됨).
- m4 동 규칙이 다른 아파트 X를 가리키는 경우 이관 409 MATCH_RULE_CONFLICT + relinkRequest 안내가 오해 소지.
- m5 병합 Javadoc·Swagger 409 설명이 API.md와 다름.
- m6 aptSeq 없는 거래는 규칙 없이 이전(운영 조건 I7=0 이후로 사실상 차단, 경고 있음).

## 범위 밖
- 238 병합도 흡수 아파트의 지운 규칙을 대표로 이전(경고 문구는 즉시 영향을 정확히 기재).
- ErrorCode `FIELD_VISIT_NOT_STARTED` 코드 문자열 중복(기존 결함).

## RoadAddressKey 회귀 점검
광주광역시/광주, 경기도 성남시 분당구/경기 광주시, 세종특별자치시/세종, 전북특별자치도, 강원도 정상. "광주시 오포로", "세종대로 110", "중구 세종대로 110" 오인 없음. DB 저장 키 없음(메모리 계산)이라 데이터 이전 불필요.

## 나중에 실행할 테스트
단위·WebMvc 및 Postgres 목록은 03_backend-dev-A/B/C_changes.md와 리뷰 보고 참조. 추가: N1 재현(지운 규칙 (Z,'',M) + T에 ROAD 저장된 Z 거래 → M→T 이관 → 같은 월 수집 후 T의 Z 거래 유지), RelinkCounts 옛 JSON 역직렬화, V37 복제본에 V38~V45 실측.
