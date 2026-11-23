# 요청 원문

S15P31F104-159 진행. 사용자가 스펙을 승인함(2026-10-20).
- 미매칭 사유: APARTMENT_NOT_REGISTERED 폐지. 연결 못 한 거래는 K-apt 미등록 단지 포함 모두 APARTMENT_NOT_FOUND, 후보 다수 확정 불가는 AMBIGUOUS_MATCH. (K-apt 미등록 단지도 관리자가 아파트를 수동 등록 후 수동 규칙으로 연결 — S15P31F104-207)
- 실제 API 응답 기반 평가 픽스처는 키 사용 승인 전까지 만들지 않는다. 평가 테스트는 골격만, `matching-eval` 태그로 기본 제외.
- 선행: S15P31F104-157(docs/review/spec-batch-ingest-schema.md) 머지 후 착수. 158과 병렬 가능. GapReasonCode는 158이 먼저 만들었으면 재사용.
