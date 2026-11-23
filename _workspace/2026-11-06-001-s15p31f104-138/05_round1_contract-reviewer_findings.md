# 05 라운드1 재검토 (contract-reviewer 반환 메시지 요약)

결과: BLOCKER 0, MAJOR 1(신규), MINOR 4. 비밀값 노출 없음.
지난 지적: M2·M3·m1~m7 해결, M1·m8 일부(아래 신규 항목으로 이어짐).

- N-M1 3-4 재생성 명령에 이미지 지정 누락 → `envapply.sh:71`처럼 현재 이미지 기록 후 `BACKEND_IMAGE=… AI_IMAGE=… HOME=/home/ubuntu f104-compose up -d --no-deps --no-build`, 재생성 뒤 이미지 ID 비교 — **반영**
- N-m1 V7 사전 확인은 상태 폴더 쓰기(`OPS_STATE_NOT_WRITABLE`) → sudo → Docker 순서(`lib.sh:79-82`) — **반영**
- N-m2 `ADMIN_BOOTSTRAP_*`, `RESIDENCE_EVIDENCE_REVIEWER_ADMIN_IDS`는 운영 compose 미연결 → 표·3-6 수정 — **반영**
- N-m3 Firebase 공급원은 기본 compose에서 환경변수 `FCM_SERVICE_ACCOUNT_JSON` → "override가 정하는 공급원, 확인 필요" — **반영**
- N-m4 ops 재시도 유닛은 타이머 정지로 막히지 않음 → `pgrep` 확인과 release lock 언급 추가 — **반영**

오케스트레이터 확인: `envapply.sh:71`, compose 미연결 0건·`LOCATION_LEDGER_VIEWER` 269행 연결, compose 503-505, `lib.sh:79-82,211`.
라운드 한도(2) 도달로 3차 재검토는 하지 않음. 수정은 지적 문구를 그대로 반영한 범위.
