# 요청 원문

S15P31F104-226 [ADMIN-BE-003] 진행. 사용자가 스펙을 승인함(2026-10-23).
- 부분일치(NAME_PARTIAL)는 저장하지 않고 REVIEW_REQUIRED 결손으로 보류(159·160·161 공통, matcher_version match-v2). 관리자 확정 시 수동 규칙으로 저장.
- 검수 단위는 연결(apt_seq, apt_dong, apartment_id). 상태 UNREVIEWED/CONFIRMED/ON_HOLD, 근거 비교로 STALE 표시.
- 배치·결손 재처리·관리자 변경(207 규칙 적용·제외, 238 병합, 226 재연결)은 IngestJobRunner 잠금(runExclusive)으로 한 번에 하나만. 실행 중이면 409.
- 배포 시 이미 저장된 NAME_PARTIAL 거래를 재연결 엔진으로 1회 정리해 REVIEW_REQUIRED 결손으로 옮김(운영 재적재를 226 이후에 하면 0건).
- 인증: 223과 같은 방식. 마이그레이션 V44(223 V41, 238 V42, 207 V43).
- 선행: 207 머지(원문·규칙·제외 구조 재사용). Postgres 테스트는 작성만, 실행은 일괄.
