# 05 수정 라운드 1 — backend-dev (S15P31F104-98)

기준: 브랜치 `feature/S15P31F104-98-backup-restore-verify`, 미커밋. 04_contract-reviewer_findings.md의 지적만 고쳤다.
운영 접속·실제 웹훅 전송·backend/ai 프로덕션 코드 수정·커밋·푸시 없음. m8(실행 비트)은 손대지 않음.

## 1. 변경 파일

| 파일 | 지적 | 내용 |
|---|---|---|
| `infra/monitoring/f104-health-alert` | m4 | 덤프 나이 계산에서 `ops-228/rehearsal-*/prod-*.dump`는 옆에 `<덤프>.sha256`이 있을 때만 센다. rehearsal.sh는 pg_dump 성공 + 비어 있지 않을 때만 `.sha256`을 쓰므로(rehearsal.sh:84-87) pg_dump 실패 조각이 빠진다. 머리 주석 갱신 |
| `infra/monitoring/f104-health-alert.test.sh` | m4 | 케이스 15(2 check): daily 30시간 + 새 리허설 조각(.sha256 없음) → `CHECK backup=FAIL newest_dump_age_h=30`, `.sha256` 추가 → `backup=OK newest_dump_age_h=0` |
| `infra/monitoring/README.md` | m4 | `backup` 행에 "ops 리허설 덤프는 `.sha256`이 있는 것만" 한 줄 |
| `infra/backup/f104-daily-backup` | m5 | `df -Pk` 결과(여유 KB)가 비거나 숫자가 아니면 `FAILED DISK_CHECK_FAILED <CD>` 로그 후 종료 1(폴더 만들기·pg_dump 전) |
| `infra/backup/f104-daily-backup.test.sh` | m5 | 케이스 8(2 check): 가짜 df 빈 출력+종료 1, 여유 칸 `-` → 둘 다 rc 1, 폴더 0, pg_dump 호출 0, `FAILED DISK_CHECK_FAILED` |
| `infra/scripts/tests/test_log_privacy_scan.py` | m6 | Python 호출 패턴에 `LOGGER.` 추가(docstring도). 기존 ai 테스트에 `LOGGER.error("…", member_email)` → `email` 검출 확인 추가(테스트 수는 그대로 6) |
| `docs/ops/F104_BACKUP_RESTORE_RUNBOOK.md` | M1·M2·M4·m1·m2·m7·참고 | 아래 2절 |
| `docs/review/INF-002_VERIFICATION.md` | M1·M2·M4·m1·m2·m3·m6 | 아래 2절 |
| `docs/INF-007_OPERATIONS.md` | M3 | "Deleting expired dumps": 삭제 대상에 `daily-backup-*`(보호 대상 아님), 10-29 설치판은 모름 → U5 재설치, `f104-daily-backup`·`f104-health-alert` 설명과 두 README·Runbook 링크(문서 언어대로 영어) |
| `docs/requirements/BE-031.md` | M3 | "백업" 종류 목록 아래 메모 1줄만: 정기 덤프 `daily-backup-*`는 U5 설치 시점에 목록·자동화 줄 갱신, 설치 전까지 세 종류뿐, 절차 `infra/backup/README.md` |

허용 목록 `infra/scripts/tests/log_privacy_allowlist.txt`는 바꾸지 않았다(findings 수 변화 없음).

## 2. 문서 수정 내역

Runbook(`docs/ops/F104_BACKUP_RESTORE_RUNBOOK.md`):
- M1: ② 표 덤프 행 → "최신 덤프(정기 덤프 포함) 나이가 26시간 초과(RPO 24시간 + cron 시각 여유 2시간)", 확인 위치에 알림 `backup` 항목 + monitoring README 링크, `DUMP_NEWEST_AGE_DAYS`는 일 단위로 명시. 결정 문단의 "최신 검증 덤프 나이" → "최신 덤프 나이(정기 포함, 26시간 = RPO 24h + 여유 2h, 실패한 리허설 조각 제외)", "기준값·동작은 monitoring README가 정본" 링크.
- m1: ② 설치 줄 → "설치 순서 U5 → U4" + 이유 한 줄(U4 먼저면 첫 실행에 `장애 backup` 1회) + monitoring README 링크.
- 참고: ④-2 `DUMP age_days=` → `DUMP=age_days=`(retentioncheck.sh:228 `kv DUMP "age_days=…"`).
- m2·m7: ④-3 `-RehearsalFresh` 괄호를 "이 MR이 운영에 반영된 뒤 쓸 수 있다. 그 전이라 옵션 없이 실행해 `REHEARSAL_REUSED`가 나오면 새 덤프가 아님을 기록"으로. 하위 줄 추가: 리허설은 CI 대기·이력 게이트를 거치므로, U5 뒤에는 EC2에서 `sudo /etc/cron.daily/f104-daily-backup`(infra/backup/README.md 4단계와 같은 경로)으로 지금 상태 덤프를 바로 만들 수 있음(격리 복원 없음).
- M4: ④-4 승인 줄 끝에 "**(제안, 사용자 확인 대기)** 스펙·결정에 DB 복원 승인자가 정해져 있지 않아 Q7 구조를 준용한 제안. 확정되면 이 줄과 장부 6절을 고친다".
- m2: ① 표 "(T5 병합 뒤)", ⑤ "T9 저장소 작업 중", ② "T8, 저장소 작업 중"을 "이 MR에 포함 / 이 MR이 운영에 반영된 뒤"로.
- M2: ⑤ 보존 행 → "2026-10-29 적용판은 `daily-backup-*`를 모른다. U5에서 보존 스크립트를 이 MR 판으로 바꾼 뒤부터 30일 삭제 대상, 보호 대상 아님". ⑤ 아래 문단 → "U5는 `f104-daily-backup` 설치와 함께 보존 스크립트 재설치 필수", infra/backup/README.md "정기 덤프 설치" 링크.

장부(`docs/review/INF-002_VERIFICATION.md`):
- m3: E5 측정 시각 → "#273777 2026-10-23 15:20 KST, #280298 2026-10-27 13:50 KST(원 댓글 작성 시각, Jira에서 확인)". E9 측정 시각에도 #277108 13:39·#277191 13:55(10-26), #274036 2026-10-23 16:07 기입. #273554는 장부에서 인용하지 않아 쓰지 않음.
- m6: E12 → "backend 251개(`log.`·`LOG.`)·ai 94개(`logger.`·`LOGGER.`·`logging.`)", 일치 14건 그대로.
- M1·m2: C5 근거에 덤프 기준(정기 포함 최신 덤프 26시간 = RPO 24h + 여유 2h) + monitoring README 링크, 남은 것 "이 MR 운영 반영, U5 다음 U4". C1·C6·E14·U2의 "T4/T5 병합 뒤"를 "이 MR이 운영에 반영된 뒤"로, 3절 2행 "(T9·U5)" → "(U5)".
- 4-3: "이 MR 운영 반영 뒤 정기 백업(U5, 보존 스크립트 재설치 포함) → 장애 알림(채널·수신자 결정 → U4) 순서".
- M2·m1: U4 행에 "U5 다음에(먼저 하면 첫 실행 `장애 backup` 1회)" + monitoring README 링크. U5 행에 "보존 스크립트 재설치 필수(운영 10-29판은 `daily-backup-*`를 지우지 않음)", backup README 링크, "U4보다 먼저", "설치 뒤 BE-031 '백업' 목록 갱신".
- M4: 6절 댓글 초안 2항 "승인(제안: 사고 이슈 담당 + Dani 확인, 실행은 EC2 권한자. 확정 대기)", 4항 사용자 결정 대기에 "DB 복원 승인자(제안: …)" 추가. 3항 남은 범위 순서도 U5 → U4로.

## 3. 테스트 명령과 결과 (2026-11-02, 로컬 Windows 11)

| 명령 | 결과 |
|---|---|
| `sh -n` f104-daily-backup·.test.sh·f104-health-alert·.test.sh·f104-backup-retention·.test.sh | 6개 출력 없음(OK) |
| `bash -n` rehearsal.sh·retentioncheck.sh·stub_test.sh | 3개 출력 없음(OK) |
| `docker run --rm -v "$PWD/infra/backup:/work:ro" --entrypoint sh pgvector/pgvector:0.8.5-pg17-trixie /work/f104-backup-retention.test.sh` | PASS 12, FAIL 0, rc 0(변화 없음) |
| 같은 이미지 `/work/f104-daily-backup.test.sh` | PASS 15, FAIL 0, rc 0(기존 13 + 케이스 8의 2) |
| `docker run --rm -v "$PWD/infra/monitoring:/work:ro" … /work/f104-health-alert.test.sh` | PASS 22, FAIL 0, rc 0(기존 20 + 케이스 15의 2) |
| Git Bash `sh infra/backup/f104-daily-backup.test.sh` | PASS 14, SKIP 1(mode 확인, NTFS), FAIL 0 |
| Git Bash `sh infra/monitoring/f104-health-alert.test.sh` | PASS 21, SKIP 1(케이스 11, NTFS), FAIL 0 |
| 음성 확인: scratchpad 사본에서 m4·m5 보정 줄을 되돌리고 같은 컨테이너 테스트 | `FAIL 15 rehearsal fragment without .sha256 is not a backup`, `FAIL 8 empty df output…`(실제 로그 `FAILED INSUFFICIENT_DISK free=0`), `FAIL 8 non-numeric df value…` → 새 케이스가 수정 전 동작을 잡음 |
| `python -m unittest discover -s infra/scripts/tests` (`-p "test_*.py"`도 같음) | Ran 30, OK. `LOG_PRIVACY_SCAN findings=14 failures=0` |
| 로그 호출 수(스캐너의 정규식·마스킹으로 집계) | backend 251(변화 없음), ai 89 → 94(`LOGGER.` 5곳: `ai/app/rag/db.py:260`, `index_public.py:155,165`, `index_report.py:186,198`). 5곳 모두 개인정보 토큰 일치 없음 → 멈춤 조건 해당 없음 |
| shellcheck(`koalaman/shellcheck:stable -S warning`) 수정 스크립트 4개 | 경고 0, rc 0 |
| `PYTHON=python bash infra/cd/ops/tests/stub_test.sh` (Git Bash) | **87 passed, 0 failed**, rc 0(이번 라운드는 infra/cd/ops 변경 없음, 회귀 확인) |

## 4. 결정·남은 것

- m4 기준 선택: rehearsal PASS marker(`$OPS_STATE/rehearsal/<sha>.pass`)는 sha마다 마지막 PASS 하나만 남아 이전 정상 덤프를 놓치고, 실패해도 pg_dump가 끝난 덤프는 실제 백업으로 쓸 수 있으므로 `.sha256` 존재를 기준으로 했다(rehearsal.sh가 pg_dump 성공·비어 있지 않음 뒤에만 씀). 한계: pg_dump는 끝났지만 그 뒤 `pg_restore --list`가 실패한 리허설 덤프는 여전히 센다. CD 자동 덤프(`pre-migration.dump`)·`db-rehearsal-*`는 이번 지적 범위가 아니라 그대로다. retentioncheck의 `DUMP=` 목록은 바꾸지 않았다(조각도 디스크의 덤프로 보여 주는 목록이라).
- m5 로그 이름은 기존 `DB_SIZE_READ_FAILED`와 맞춰 `FAILED DISK_CHECK_FAILED <CD 경로>`로 했다.
- BE-031은 지시대로 목록 자체는 고치지 않고 메모 1줄만 넣었다.
- m8(새 파일 4개 실행 비트)은 커밋하는 쪽에서 처리.
