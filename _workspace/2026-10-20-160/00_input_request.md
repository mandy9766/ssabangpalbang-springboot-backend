# 요청 원문

S15P31F104-160 진행. 사용자가 스펙을 승인함(2026-10-20).
- dedup_key 전용면적은 소수 2자리 HALF_UP(157 확정값). 반올림 충돌로 드물게 거래가 합쳐지는 한계는 수용.
- 정리 전 실행 차단 장치는 넣지 않는다. 재적재 순서(정리 SQL → Job)는 운영 절차로 지킨다.
- 선행: 157(V38/V39·batch 의존성), 158(원장·결손 리포지토리·재시도 템플릿·ExternalApiException), 159(ApartmentMatcher) 머지 후 착수.
- cdealDay 형식·NODATA resultCode는 실제 응답 확인 전 가정이다. 다르면 멈추고 보고.
