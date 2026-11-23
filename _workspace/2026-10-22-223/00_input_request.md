# 요청 원문

S15P31F104-223 [ADMIN-BE-001] 진행. 사용자가 스펙을 승인함(2026-10-22).
- 결정 1: K-apt 신규 kaptCode가 수동 단지와 같아 보이면 ApartmentSyncJob이 INSERT하지 않고 MANUAL_DUPLICATE_SUSPECTED 결손으로 보류. 관리자가 전환(같은 apartment.id의 complex_code를 kaptCode로) 또는 별개 확정.
- 결정 2: source=KAPT 단지는 관리자 API로 수정 불가(409). MANUAL만 수정.
- 결정 3: K-apt 적재 실패 결손(BASIC_INFO_NOT_FOUND·GEOCODING_FAILED)과 키가 맞으면 수동 등록 거부(confirmDistinct로도 우회 불가).
- complex_code = MANUAL-{UUID v4}(Jira 결정).
- 마이그레이션 V41(번호 재확인).
- 158 배치 코드(수동 단지 보호·보류) 일부 수정 포함.
- 결정 4(2026-10-22): 관리자 인증 없이 먼저 구현. /api/v1/admin/apartments/** permitAll, 대신 admin.apartment-api.enabled 스위치(로컬·테스트 true, 운영 기본 false, 꺼지면 404). BE-071 완료 후 가드 적용(Deferred 필수 항목). BE-071 선행 대기 없이 착수.
