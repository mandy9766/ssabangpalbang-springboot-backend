# 04 계약·스펙 검토 (S15P31F104-127 / BE-032)

contract-reviewer 반환 보고를 오케스트레이터가 저장(리뷰어는 읽기 전용이라 파일 미작성). 2026-11-04.

## BLOCKER
- [B1] V101 `location_usage_ledger_no_truncate`(BEFORE TRUNCATE, statement)가 무조건 23514 → `DemoSeedResetService.reset`의 `TRUNCATE … RESTART IDENTITY CASCADE`(PRESERVED_TABLES에 원장 없음, 빼도 member CASCADE로 도달)가 항상 실패. 0행이어도 실패. 리셋 경로 테스트 없음. 오케스트레이터가 V101:42-52, DemoSeedResetService.java:44-65,104-106,119-133 직접 확인함.
  - 수정안: (a) 가드가 플래그 on이면 TRUNCATE도 허용 + 리셋 트랜잭션이 `SET LOCAL ssabangpalbang.location_ledger_purge='on'` / (b) 리셋이 DISABLE/ENABLE TRIGGER / (c) 리셋 불가 문서화. frozen Boundary("UPDATE·TRUNCATE를 항상 막는다") 변경이라 사용자 결정 필요.

## MAJOR
없음.

## MINOR
- [m1] Swagger `@ApiResponses`에 503 `LOCATION_LEDGER_UNAVAILABLE` 누락: FieldVisitController.java:223-300, ApartmentController.java:118-123. API.md는 갱신됨.
- [m2] 원장 REQUIRES_NEW로 요청당 커넥션 2개 점유(운영 풀 10, 대기 30s). timeout 뒤 503으로 회복, 데이터 무결. 기존에도 같은 패턴 다수. PR 위험 항목으로 기재.
- [m3] `viewer-admin-ids` 형식 오류 시 Spring 바인딩 실패 로그에 값 원문 노출(운영자 오타 시). 문자열로 받아 직접 파싱 권장.

## 범위 밖(deferred 후보)
- 탈퇴 안내 "보존 기간 동안 남았다가 지워져요"와 파기 플래그 기본 false의 괴리 → 124/125 고지에서 "보존 기간 미정" 정합.
- Be033ErdV7ConstraintPostgresTest 1건 실패는 develop 기존 실패(BM·사진 초안 매니페스트 누락) — qa-runner 독립 확인 대기.
- admin_audit_log·원장 열람 기록 1년 정리 작업 없음(스펙 Deferred).

## 판정 요약
- Never(좌표·해시·거리 등) 위반 없음. 기록 시점·범위·실패 처리 Boundaries 일치. CHECK 교체 기존 5값 유지. 권한(본인 토큰·REVIEW+지정 ID·빈 목록 전원 거부·허용/거부 감사) 일치. API.md↔DTO↔ErrorCode 일치, 기존 성공 응답 불변. 파기 기본 꺼짐, retention 검증, Q8 30일 조건 일치. infra count만 출력. 문서 법정 기간 단정 없음.
- backend-dev "스펙과 다르게 한 점" 전부 의도 유지.
- AC 20개 중 19개 테스트로 충족, core/gps 문구 1개는 코드 확인만.
- PR 필수 안내: flyway_history_gate가 V101(함수2·트리거3·DROP CONSTRAINT1)을 수동 검토로 분류, compose env 3개 운영 수동 반영, 적용 전 백업.
