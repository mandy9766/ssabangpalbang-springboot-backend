# 요청 원문

S15P31F104-161 진행. 사용자가 스펙을 승인함(2026-10-21).
- 재처리 실행 시점: TransactionSyncJob 마지막 Step(transactionGapReprocessStep)으로 자동 실행 + 관리자(207)가 호출할 서비스 메서드 제공. 세 번째 수집 Job은 만들지 않는다.
- 아파트 결손(data_type=APARTMENT)은 재처리 대상에서 제외. 다음 ApartmentSyncJob 성공 시 158 자동 해결로 닫힌다.
- 선행: 157·158·159·160 머지 후 착수. 160 Writer의 UPSERT를 공용 컴포넌트로 분리해 재사용(동작 불변, 160 테스트 유지).
- 공공데이터 API 호출 금지. 관리자 REST API·화면은 만들지 않는다(207).
