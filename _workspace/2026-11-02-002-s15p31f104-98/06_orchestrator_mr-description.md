## 📌 관련 작업

- Jira: S15P31F104-98 [INF-002] 선행 운영 기반·GPS/후속 BM 배포 백업·복구 검증
- 관련 이슈: 228(OPS-CICD-002 CI/CD·앱 롤백), 174(BE-042, V97 운영 반영 검토), 230(BE-031 30일 보존), 97/199(공지·출시 관문)

## 📝 작업 요약

98 인수 조건의 증빙이 228 댓글, BE-031, CD 문서에 흩어져 있어서 증빙 장부 하나로 모았습니다. 이미 있는 증빙은 다시 만들지 않고 출처와 시각만 붙였습니다. 빈 곳은 저장소에서 할 수 있는 만큼 채웠습니다: 정기 백업, 장애 알림, 로그 개인정보 점검, 리허설 새 덤프 옵션, 백업·복원 Runbook입니다. 운영에서 해야 하는 일은 사용자 실행 단계(U1~U5)로 분리했습니다. 이번 MR은 core 단계의 저장소 작업이며, 운영 실측 결과(T10)와 98 완료 판정은 아직 남아 있습니다.

## 🔧 주요 변경 사항

- **증빙 장부** `docs/review/INF-002_VERIFICATION.md`
  - Jira 인수 조건과 Dani 10-23 4항목의 판정표(출처·시각 포함, "인용, 재확인 안 함")
  - core 체크리스트 C1~C7과 후속 BM 표
  - U1~U5 결과 기입란(현재 모두 NOT_VERIFIED)
  - 98 댓글 초안: DB 릴리즈 결론을 V96 반영 / V97 보류(174) / V98 대기로 나눠 적었습니다
- **백업·복원 Runbook** `docs/ops/F104_BACKUP_RESTORE_RUNBOOK.md` (신규)
  - 가동 담당과 점검 주기, 장애 판정과 알림, 장애 대응 순서
  - DB 복구 결정 절차, RPO 24h / RTO 앱 30분·DB 4h, 복원 리허설 주기, 97/199 연결
- **INF-006·INF-007·BE-031**: INF-006 §6~§8에 현행 CD 경로 안내를 넣었고, INF-007에는 보존 대상 `daily-backup-*`와 새 도구 링크를 넣었습니다. 기존 명령은 바꾸지 않았습니다.
- **`infra/cd/ops`**
  - `rehearsal -RehearsalFresh`: 같은 SHA로 이미 통과한 기록이 있어도 새 덤프를 만듭니다
  - `retentioncheck`: nginx 접근 로그의 쿼리 기록 여부와, app·ai 로그에서 개인정보 패턴이 몇 건인지(건수만)를 봅니다. 덤프 목록에 `daily-backup-*`를 추가했습니다
- **`infra/backup/f104-daily-backup`** (신규, 일 1회 cron)
  - pg_dump 결과에 sha256을 쓰고 `pg_restore --list`가 통과해야 확정합니다
  - 파일 600, 폴더 700이고, 디스크 여유를 검사하며, 실패하면 폴더를 지웁니다
  - 보존 스크립트가 `daily-backup-*`를 30일 정리합니다. 복원 검증본이 아니므로 보호(KEEP) 대상은 아닙니다
- **`infra/monitoring/f104-health-alert`** (신규, 5분 cron)
  - 공개 health, app/ai health, 디스크 85%, 최신 덤프 나이 26시간(RPO 24h + 여유 2h)을 봅니다
  - 상태가 바뀔 때만 웹훅으로 보내고, CD 자동 배포 중에는 health 판정을 보류합니다
  - 웹훅 URL은 root 600 파일에서 stdin으로만 읽고 출력하지 않습니다. 채널과 무관하게 동작합니다
- **`infra/scripts/tests/test_log_privacy_scan.py`** (신규): backend·ai 로그 호출에서 개인정보 토큰을 정적으로 점검합니다. 허용 목록 14건은 각 항목에 이유를 적었습니다.

## 🧩 변경 범위

- [ ] Frontend
- [ ] Backend
- [ ] AI
- [ ] Database
- [x] Infra / CI/CD
- [x] 문서
- [ ] 기타

## ✅ 테스트 결과

### 테스트 수행 여부

- [x] 변경 범위에 맞는 테스트를 완료했습니다.
- [ ] 테스트를 수행하지 못했습니다.

### 수행한 테스트

- 테스트 방법: 아래 명령을 모두 stub과 로컬 컨테이너에서 실행했습니다. 운영 접속과 실제 웹훅 전송은 없었습니다.
  - `bash infra/cd/ops/tests/stub_test.sh`
  - `f104-backup-retention.test.sh`, `f104-daily-backup.test.sh`, `f104-health-alert.test.sh` (pgvector pg17 컨테이너)
  - `python -m unittest discover -s infra/scripts/tests`
  - `pytest infra/cd` (python 컨테이너)
  - `Invoke-F104Ops.ps1 -Step rehearsal -RehearsalFresh -PrintOnly`
  - `bash -n`/`sh -n`, shellcheck
  - 후속 BM·gps 회귀 postgresTest/test(T7)
- 테스트 환경: 로컬 Windows(Git Bash), Docker
- 테스트 결과:
  - stub 87/87
  - retention 12/12, daily-backup 15/15, health-alert 22/22
  - 로그 점검 30/30(findings 14, failures 0)
  - infra/cd 50 passed, 23 skipped
  - shellcheck: 새 스크립트·수정 스크립트 경고 0. 남은 경고는 원래 있던 `stub_test.sh` 3건
  - BM·gps 회귀 138/138
  - 수정 전 최초 결과는 별도 qa 에이전트가 독립 재실행해 같은 수치를 확인했습니다
  - develop(2026-11-03) 병합 뒤 다시 확인했습니다: stub 87/87, 로그 점검 30/30(findings 14), `Invoke-F104Ops.ps1 -PrintOnly`에서 `-RehearsalFresh`와 develop의 새 `reportenable` 단계가 함께 동작

### 테스트하지 못한 항목

- 미수행 항목:
  - 운영 서버 점검 U1~U5(snapshot, retentioncheck, rehearsal, 정기 백업·알림 설치)
  - Jenkins(Linux)에서의 BM 회귀
- 사유: 운영 SSH·DB 접근은 사용자가 직접 실행해야 합니다. Jenkins는 develop 병합 후에만 동작합니다.
- 추후 확인 계획: 이 MR이 운영에 반영된 뒤 U1 → U2 → U3 → U5 → U4 순서로 실행하고, 결과를 장부에 반영합니다(T10). 그 뒤 98 댓글을 게시합니다.

## 📸 실행 결과 또는 화면

해당 없음(운영 실행 결과는 T10에서 장부에 반영)

## 🗄️ DB 및 API 변경

- [ ] DB 스키마 변경
- [ ] Flyway 마이그레이션 추가
- [ ] API 요청 또는 응답 변경
- [ ] Swagger 또는 API 명세 수정
- [x] 해당 없음

변경 내용: 없음. 운영 점검 출력에 키만 추가했고(`REHEARSAL_FRESH`, `NGINX_ACCESS_LOG_*`, `LOG_PII_LIKE`), 기존 키는 그대로입니다.

## ⚠️ 리뷰 시 확인할 부분

- 운영 설치 순서는 U5 → U4입니다.
  - U5에서는 보존 스크립트를 반드시 다시 설치해야 합니다. 10-29판은 `daily-backup-*`를 몰라서 30일이 지나도 지우지 않습니다.
  - U4를 먼저 설치하면 첫 실행에 backup 장애 알림이 한 번 갑니다.
- 아직 정해지지 않은 것: 알림 채널·수신자, 가동 주 담당 실명, DB 복원 승인자. 승인자는 "사고 이슈 담당 + Dani 확인, 실행 EC2 권한자"를 제안으로만 적었습니다.
- 앱 롤백 리허설은 98에서 하지 않고 228 AC3 결과를 인용합니다. V97 승인 판정도 98에서 하지 않습니다(174).
- 알림 판정의 한계는 deferred-work.md에 적었습니다. 수동 재시도 배포 중 health 보류가 적용되지 않는 점, 웹훅이 실패하는 동안 회복된 짧은 장애는 알림이 가지 않는 점입니다.

## ☑️ 최종 체크리스트

- [x] 최신 develop 내용을 현재 브랜치에 반영했습니다.
- [x] 로컬 빌드 또는 실행에 성공했습니다.
- [x] 변경 범위에 맞는 테스트를 수행했습니다.
- [x] 불필요한 디버깅 코드와 주석을 제거했습니다.
- [x] 비밀번호, 토큰, 인증서 등 비밀정보를 포함하지 않았습니다.
- [x] 필요한 문서와 API 명세를 함께 수정했습니다.
- [x] MR 제목과 커밋 메시지가 팀 컨벤션에 맞습니다.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
