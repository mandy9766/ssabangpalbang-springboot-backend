# 입력: S15P31F104-98

- 요청(2026-11-02): "98 스펙 써" — 스펙까지만 작성, 승인 전 구현하지 않는다.
- 담당: mandy9766(최태선). 에픽 E13 [F104-E13] Google Play core 선행·GPS 최종 출시·개인정보/운영 준비. Highest. 마감 2026-11-17, 발표 11/18.
- 브랜치(준비됨): `feature/S15P31F104-98-backup-restore-verify` (origin/develop d818b66).
- 관련 이슈 원문(228·230·199·130·99·97·94 설명 제외, 댓글 전문): `00_related_jira.md` (같은 폴더). 특히 228 2026-11-02 댓글들이 현재 운영 상태의 최신 기록이다.

## Jira 원문: [INF-002] 선행 운영 기반·GPS/후속 BM 배포 백업·복구 검증

### 목적·기대 결과
테스트 기간 서버 가동과 후속 스키마/기능 배포에서 기존 데이터·동의·상태를 보전한다.

### 처리 범위
- core 제출 전: 운영 API 가동 담당·장애 알림·DB 백업·격리 복원·개인정보 로그 제한과 복구 절차를 준비한다.
- gps/후속: 기존 임장·미디어·리포트와 광고·문의·매물·계약/청구 데이터의 스키마 이행·재처리를 검증한다.
- 운영 DB를 초기화하지 않고 공개 상태·동의·연락처 전달·계약/청구 내역을 보전한다. 미활성 BM 전체 이행을 core 제출 선행으로 두지 않는다.
- 장애 발생 시 배포/운영 조치·수정 버전·공지와 운영 점검을 97/199와 연결한다.

### 인수 조건
- core 기반의 실제 백업·복원·가동/장애 절차 증빙이 있다.
- 후속 활성 기능별 마이그레이션·재처리·중복 전달/청구 방지 회귀를 별도 기록한다.
- 단계별 완료와 남은 범위를 구분해 전체 완료를 앞당겨 표시하지 않는다.

### 단계·일정
2026-10-15 Google Play 단계별 출시 계획: core=GPS 없는 최소 실사용 버전, gps=위치 요건 후속 버전, common=공통 기반. 착수 F104 S01. 외부 처리 완료일 보장 없음. MR/커밋·빌드 버전/권한·콘솔/기관 상태·실기기 결과와 남은 조건을 연결. 제출·접수·검토·접근 권한·최종 공개를 구분. 전체 추적 95 / 테스트 136 / 국내 위치 144.

### 선행·후속 범위 원칙
선행 최소 버전에 미포함인 GPS·AI·UGC·BM 전체를 첫 제출의 일률 선행 조건으로 두지 않는다. 원스토어 145, 보류 결제 140/152는 분리.

### 이슈 링크
- relates: 73·68(보류·구BM), 94 QA-004(To Do), 130 INF-003(완료)
- is blocked by: 172 BE-040(완료), 174 BE-042 사업자 계약·청구(develop 머지됨, 운영 V97 배포는 검토 대기), 94 QA-004
- blocks: 99 QA-005 분양 광고 E2E

## Jira 98 댓글 요약 (Dani)
- 2026-10-22: 운영 DB/배포 가동 확인 실행 책임은 98 담당(mandy9766)과 승인된 EC2 접근 담당자가 협력. 업무: 운영 PostgreSQL 사전 백업(복원 가능성 검증), 격리 환경 migration 테스트/기존 파일 checksum 보존, Firebase/OAuth/STT-paused override 유지, 백엔드 이미지 버전 고정 배포, 적용 성공/실패·복구 절차·데이터 보존 증빙. **운영 SSH/DB 명령은 사용자 직접 실행 또는 정식 승인된 운영 절차만 허용, 가드 우회 금지. 무인 배포/데이터 초기화 금지.**
- 2026-10-23: 운영 PG17 custom pg_dump 11,549,968 bytes(SHA256 1f3c42…bb74) → `--network none` 임시 PG에서 pg_restore PASS, V37·apartment 2,873건 → 격리 Flyway migrate V47 PASS. 경로 `/home/ubuntu/.config/ssabangpalbang-f104/cd/db-rehearsal-20261023-061806`. 아파트 건수만 검증, 전체 테이블·인덱스·정합성·기능 회귀는 미검증.
- 2026-10-23 [긴급 인수 요청] 98 담당이 회신할 것: (1) 마이그레이션 SQL·checksum/이력·정합성·배포 영향, (2) 최신 백업·격리 복원·실패 시 복구 범위/절차/복구 지점, (3) 적용 영향·유지보수 창·실행자·승인자, (4) 완료 증빙/잔여 위험과 "DB 릴리즈 가능/보류" 결론을 98 댓글로. 승인 파일 임의 생성·prod DB 선행 변경 금지.

## 228 최신 상태 (2026-11-02, 00_related_jira.md 148~299행)
- 운영은 현재 Flyway **V96**, app·ai `503b19b`, timer 자동 배포 동작(pollSCM 5분 → Jenkins → CD 큐 → `f104-auto-deploy.timer`). 공개 health 200.
- 최신 develop의 `V97__add_test_business_billing_ledger.sql`은 달러 인용 SQL이라 컨트롤러가 sha256 검토 기록(`/etc/f104-reviewed-migrations.sha256`, `migreview`) 없이는 `DOLLAR_QUOTED_SQL_REQUIRES_REVIEW`로 배포를 멈춤(의도된 안전장치). 운영은 직전 버전 Healthy 유지. V97 검토·승인은 174 과제로 분리.
- 격리 DB 복원·이행 리허설 PASS(#273777·#280298), 데이터 보호 `PRESERVED_TABLES_WITH_EXACT_COUNTS=95`(10-27 watch).
- **백엔드 앱 롤백 리허설 부족**: 10-26 실제 자동 롤백은 PASS 직후 502 관찰(#277108·#277191). 앱 롤백 시뮬레이션 12건은 서버 원본 스크립트(`f104-auto-deploy`, `f104-deploy-app`) 사본이 없어 건너뜀.
- 운영 점검 도구: `infra/cd/ops/Invoke-F104Ops.ps1` (snapshot·diagnose·watch 등 단계, 사용자 직접 실행).
- Claude는 운영 SSH·Jenkins 자격증명이 없고 운영 접근 금지.

## 저장소에 이미 있는 것 (origin/develop에서 확인)
- `infra/scripts/backup-postgres.sh`, `infra/scripts/restore-postgres-isolated.sh`, `infra/scripts/tests/test_backup_restore_guards.py`
- `infra/backup/f104-backup-retention`(+ `.test.sh`): 230(이상민, 10-29)에서 30일 보존, 복원 검증된 최신 덤프 보호
- `docs/INF-006_DEPLOYMENT_RUNBOOK.md`: 배포·실패 진단·최근 정상 이미지 수동 복구·Volume 유지 증빙
- `infra/cd/` (flyway_history_gate.py, patch_controller.py, ops/, sim/ 등)

## 오케스트레이터 메모
- 98은 대부분 "이미 있는 도구로 운영 증빙을 만들고 빈 곳을 메우는" 일이다. 스펙은 (a) 저장소에서 할 수 있는 일(스크립트·테스트·문서·체크리스트·증빙 템플릿·Runbook 보강)과 (b) 사용자가 운영에서 직접 실행할 단계(명령·기대 출력·판정 기준)를 분리할 것. Claude가 운영에 접속하는 단계는 넣지 말 것.
- 인수 조건 "단계별 완료와 남은 범위 구분"에 따라 core 범위(백업·복원·가동/장애·로그 제한)와 후속 BM(광고·문의·매물·계약/청구) 마이그레이션 회귀를 나눠 이번 완료 범위를 제안할 것.
- 이미 끝난 증빙(10-23 리허설, 10-27 watch 등)은 "재생성했다"고 주장하지 않고 출처와 시각을 남기는 방식으로.
- 장애 알림·개인정보 로그 제한이 실제로 무엇이 있는지(코드/설정) 실측할 것.
