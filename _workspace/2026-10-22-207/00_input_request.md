# 요청 원문

S15P31F104-207 [ADMIN-BE-002] 진행. 사용자가 스펙을 승인함(2026-10-22).
- 원문 보관: content_hash 기준, 내용이 다를 때만 새 행(같으면 last_seen·seen_count 갱신).
- 기존 저장 거래 영향(existingTransactionsAffected>0)이면 규칙 적용·제외 생성 409(226 경로 필요).
- 분할 단지 차단 없음. S15P31F104-238(단지 병합)을 먼저 하고, 207은 미리보기 splitComplexWarning 경고만.
- 제외 규칙: 매칭 전 판정, 저장·결손 없이 원장 excluded_count, 불변식 fetched=matched+gap+excluded(164 점검 SQL I1 수정). 원문은 보관.
- 인증: 223과 같은 방식(permitAll + admin.apartment-api.enabled 스위치). 마이그레이션 V43(223 V41, 238 V42).
- 선행: 238 머지 후 착수.
