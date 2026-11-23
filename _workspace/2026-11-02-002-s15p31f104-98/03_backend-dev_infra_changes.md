# 03 backend-dev — S15P31F104-98 infra 스크립트 (T4·T5·T8·T9)

기준: `feature/S15P31F104-98-backup-restore-verify`, origin/develop d818b66, 미커밋. 운영 SSH·운영 DB 접근·실제 웹훅 전송 없음.
다른 에이전트 담당(`docs/**`, `infra/scripts/**`)은 건드리지 않았다.

## 1. 변경 파일

| 파일 | 구분 | 내용 |
|---|---|---|
| `infra/cd/ops/rehearsal.sh` | 수정 | `F104_REHEARSAL_FRESH=yes`이면 marker 재사용을 건너뛰고 `REHEARSAL_FRESH=yes` 출력 후 새 pg_dump → 격리 복원 → Flyway → 행 수 비교. marker는 PASS일 때만 다시 씀(기존 흐름 그대로). 옵션 없으면 동작 동일 |
| `infra/cd/ops/Invoke-F104Ops.ps1` | 수정 | `[switch]$RehearsalFresh` → 원격 `F104_REHEARSAL_FRESH='yes'|''`, 도움말 rehearsal에 한 줄 |
| `infra/cd/ops/retentioncheck.sh` | 수정 | 4절: `NGINX_ACCESS_LOG_FORMATS`·`NGINX_ACCESS_LOG_QUERY`(nginx -T 파싱, 이름·yes/no/UNKNOWN만 출력), `LOG_PII_LIKE <c>=email=N phone=N bearer=N signed_url=N password_kv=N`(app·ai, `docker logs --since 168h` → `grep -a -c -E` 파이프, 저장 없음). 3절 덤프 목록에 `daily-backup-*/prod.dump` 추가. 기존 키 이름·의미 변경 없음 |
| `infra/cd/ops/tests/stub_test.sh` | 수정 | 가짜 docker에 pg_dump·`pg_database_size`·`pg_restore --list`·임시 PG(`f104-rehearsal-*`)·`docker run`·`docker logs`, 가짜 nginx에 `-T` 추가. `retention_env`에 기본 `$uri` 형식 설정. 케이스 79~87 추가(9개) |
| `infra/backup/f104-daily-backup` | 신규 | 일 1회 `pg_dump -Fc --no-owner --no-acl` → `$CD/daily-backup-<UTC>/prod.dump`(+`.sha256`, 600, 폴더 700). 디스크 DB×2+1GiB 확인, `pg_restore --list` 성공·항목>0 확인 후에만 `prod.dump` 이름 부여, 실패 시 폴더 삭제. 로그는 요약(bytes, sha256 앞 12자, TOC 수)·실패 단계만, 오류 줄은 200자·이메일 마스킹 |
| `infra/backup/f104-daily-backup.test.sh` | 신규 | 가짜 docker로 7개 시나리오(13 check) |
| `infra/backup/f104-backup-retention` | 수정 | `backup_dirs`에 `daily-backup-*` 추가. `verified()`는 그대로라 daily는 KEEP 대상 아님 |
| `infra/backup/f104-backup-retention.test.sh` | 수정 | 케이스 6(30일 지난 daily 삭제·daily는 KEEP 아님), 7(daily만 있고 검증본 없음 → 삭제 없음). 스크립트 경로를 `$0` 기준으로 바꿔 컨테이너(`/work`)·Git Bash 둘 다 실행 가능 |
| `infra/backup/README.md` | 신규 | 두 도구 설명, U5 설치·확인·되돌리기 절차 |
| `infra/monitoring/f104-health-alert` | 신규 | 5분 점검: 공개 health, app/ai Docker health, 루트 디스크 85%, 최신 덤프 나이 26h. 상태 전환 시에만 웹훅 1회, 실패 시 상태 미갱신 → 다음 주기 재시도. `--dry-run`·`--test`. URL은 root 600 파일에서만, curl에는 `-K -`(stdin)로 전달 |
| `infra/monitoring/f104-health-alert.test.sh` | 신규 | 가짜 curl·docker·df·systemctl로 14개 시나리오(20 check) |
| `infra/monitoring/f104-health-alert.cron` | 신규 | `/etc/cron.d/f104-health-alert`용(`*/5`, `flock -n`) |
| `infra/monitoring/README.md` | 신규 | 동작·설정값, U4 설치·확인·끄기 절차 |

## 2. Task별 완료

| Task | 상태 | Acceptance 확인 |
|---|---|---|
| T4 `-RehearsalFresh` | 완료 | stub 79: marker 있음 + FRESH → `REHEARSAL_FRESH=yes`, `BACKUP_SHA256=<64hex>`, pg_dump stub 1회, `REHEARSAL_REUSED` 없음, marker의 `backup_sha256` 갱신, PASS. stub 80: 옵션 없음 → `REHEARSAL_REUSED=`, pg_dump 0회. `-PrintOnly`에 `F104_REHEARSAL_FRESH='yes'` 1줄(스위치 없으면 `''`) |
| T5 nginx 형식·로그 PII 건수 | 완료 | stub 81 `$uri`만 → `no`, 82 `$request`(+`buffer=`, `access_log off` 혼재) → `yes`, 83 format 없음 → `default`/`yes`, 84 `nginx -T` 실패 → `UNKNOWN` + `REQUIRED_FAIL=NGINX_CONFIG_UNREADABLE` + FAIL, 85 가짜 이메일 2·전화 2(+서명 URL·bearer·password 각 1) → `email=2 phone=2 …`, 출력에 `example.test`·`0000-0000`·`01000000000`·토큰·비밀번호 값 없음, 86 로그 읽기 실패 → 모든 N `UNREADABLE` + `REQUIRED_FAIL=LOG_SAMPLE <c>` + FAIL |
| T8 장애 알림 | 완료(설치는 U4, 채널 미정) | 전환 시 1회(2), 같은 상태 0회(3), 회복 1회(4), 웹훅 실패 → `SEND_FAILED` 로그·상태 미갱신 → 다음 주기 재전송 후 멈춤(5), 출력·로그에 URL 없음(14), 그 밖에 디스크·덤프 나이(6·7), 배포 중 보류(8), dry-run(9), --test(10), 권한 600 아님 거부(11), URL 아닌 내용 거부(12), payload 키 `content`(13) |
| T9 일일 덤프 | 완료(설치는 U5) | daily 테스트 13 check, retention 케이스 6·7, retentioncheck stub 87(`daily-backup-*/prod.dump`가 `DUMP=` 목록·`DUMPS_TOTAL`·`DUMP_NEWEST_AGE_DAYS`에 들어감) |

## 3. 테스트 명령과 결과 (2026-11-02, 로컬 Windows)

| 명령 | 결과 |
|---|---|
| `PYTHON=python bash infra/cd/ops/tests/stub_test.sh` (변경 전, 복사본) | 78 passed, 0 failed |
| `PYTHON=python bash infra/cd/ops/tests/stub_test.sh` (변경 후, Git Bash) | **87 passed, 0 failed** (기존 78 + T4 2 + T5 6 + T9 1). 약 9분 |
| `docker run --rm -v "$PWD/infra/backup:/work:ro" --entrypoint sh pgvector/pgvector:0.8.5-pg17-trixie /work/f104-backup-retention.test.sh` | PASS 12, FAIL 0, 종료 0 (기존 9 + 새 3) |
| 같은 이미지 `/work/f104-daily-backup.test.sh` | PASS 13, FAIL 0, 종료 0 |
| `docker run --rm -v "$PWD/infra/monitoring:/work:ro" --entrypoint sh pgvector/pgvector:0.8.5-pg17-trixie /work/f104-health-alert.test.sh` | PASS 20, FAIL 0, 종료 0 |
| `sh infra/monitoring/f104-health-alert.test.sh` (Git Bash) | PASS 19, SKIP 1(케이스 11 권한 거부: NTFS가 POSIX mode를 일정하게 못 보여 줌, 리눅스에서 PASS) |
| `sh infra/backup/f104-daily-backup.test.sh` (Git Bash) | PASS 12, SKIP 1(mode 600/700 확인, 같은 이유) |
| `sh infra/backup/f104-backup-retention.test.sh` (Git Bash) | 미실행(환경): Git Bash에 `logger`가 없어 `tee | logger`가 끊겨 로그 기반 check가 실패한다(변경 전에도 같음). 정본은 위 컨테이너 결과 |
| `python -m pytest infra/cd -q` | 로컬에 pytest 없음 → `python:3.12-alpine` 일회용 컨테이너(저장소 ro 마운트, pip pytest)에서 50 passed, 23 skipped, 0 failed(스펙 기준값과 같음) |
| `powershell -ExecutionPolicy Bypass -File infra/cd/ops/Invoke-F104Ops.ps1 -Step rehearsal -RehearsalFresh -PrintOnly \| Select-String "F104_REHEARSAL_FRESH='yes'"` | 1줄 일치. 스위치 없이는 `F104_REHEARSAL_FRESH=''` |
| `bash -n` rehearsal.sh·retentioncheck.sh·stub_test.sh, `sh -n` 새 스크립트·테스트 | 출력 없음 |
| shellcheck(`koalaman/shellcheck`, `-S warning`) 새/수정 스크립트 | rehearsal.sh·retentioncheck.sh·새 스크립트 경고 0(새 테스트 파일의 eval 안 변수 SC2034만 파일 단위 disable). stub_test.sh에는 원래 있던 줄(245·532·637)의 SC2155·SC2337 경고 3개만 남음(이번 변경 아님) |

참고: shellcheck 이미지는 로컬에 없어 Docker Hub에서 받았다(개발 도구, 운영과 무관). stub_test.sh를 pgvector 컨테이너에서도 돌려 봤으나 그 이미지에 python3가 없어 변경 전·후 모두 대량 실패한다(환경, 무효 결과). stub_test의 정본 실행 환경은 Git Bash + `PYTHON=python`이다.

## 4. 스펙과 다르게 한 결정

1. **로그 PII 건수**: 스펙대로 `grep -c -E` 다섯 번(패턴마다 `docker logs` 1회, 컨테이너당 5회)이다. 종료 코드는 `PIPESTATUS[0]`(docker 쪽)로 판정해 0건(`grep` 종료 1)과 읽기 실패를 구분한다. `docker logs`는 `< /dev/null`로 실행한다.
2. **nginx 쿼리 판정**: 스펙 네 변수에 `$arg_<name>`(쿼리 값 하나를 그대로 씀)도 `yes`로 친다. `access_log off`만 있으면 `FORMATS=off`, `QUERY=no`. `access_log`이 하나도 없으면 nginx 기본값(combined)으로 보고 `default`/`yes`. 쓰인 format 중 하나라도 쿼리를 쓰면 `yes`. http 블록의 기본 `access_log`을 모든 server가 덮어쓰는지는 판정하지 않아 보수적으로 `yes`가 나올 수 있다(`NGINX_ACCESS_LOG_FORMATS`의 이름 목록으로 사람이 해석).
3. **알림 덤프 나이 기준**: "최신 검증 덤프"를 retentioncheck와 같은 네 종류 중 **가장 최신 덤프**로 정했다(정기 덤프 포함). 복원 검증본만 보면 마이그레이션이 없을 때 항상 장애가 되기 때문이다. 정기 덤프는 `pg_restore --list` 통과 뒤에만 `prod.dump` 이름을 얻는다. 기준은 26시간(RPO 24h + cron 여유 2h, `F104_ALERT_MAX_DUMP_AGE_HOURS`)으로, 24시간 그대로면 매일 cron 직전에 흔들린다. docs 담당은 Runbook ②의 "최신 검증 덤프 나이"를 "최신 덤프 나이(정기 덤프 포함, 26시간)"로 맞추는 것이 좋다.
4. **배포 중 보류**: 스펙에 없지만 `f104-auto-deploy.service`가 active/activating이면 public_health·app·ai는 이전 상태를 유지한다(timer 자동 배포 때마다 장애·회복 알림 쌍이 가는 것을 막음). 배포 뒤에도 비정상이면 다음 주기에 보낸다(테스트 8).
5. **스케줄 방식**: systemd timer 대신 `/etc/cron.d/f104-health-alert`(`*/5`, `flock -n`)를 썼다. 보존 스크립트(cron.daily)와 같은 방식이다.
6. **daily 테스트 파일 추가**: 스펙 T9는 retention 테스트 2케이스만 요구하지만 `f104-daily-backup.test.sh`를 따로 만들었다(mode 600, sha256, 실패 시 폴더 미잔존 확인).
7. **retention test 경로**: `S=/work/...` 고정을 `$(dirname "$0")` 기준으로 바꿨다. 스펙의 컨테이너 명령은 그대로 동작한다.

## 5. 사용자 실행 단계 요약 (Claude는 실행하지 않음)

### U5 정기 덤프 (먼저 권장, Q3=B)

`infra/backup/README.md` "정기 덤프 설치". 위험도 중간(매일 운영 DB pg_dump 읽기, 디스크 약 12MB×30).

1. PC에서 `scp`로 `f104-daily-backup`·`f104-backup-retention`을 `/tmp`에 올리고 `Get-FileHash`와 호스트 `sha256sum`을 비교한다.
2. 기존 보존 스크립트를 `/root/f104-backup-retention.before-98`로 백업하고 두 파일을 `/etc/cron.daily/`에 `install -o root -g root -m 755`로 설치한다. **보존 스크립트도 바꿔야 `daily-backup-*`가 30일 뒤 지워진다.**
3. `sudo DRY_RUN=1 /etc/cron.daily/f104-backup-retention` → `KEEP latest verified …`, `DONE … failed=0`.
4. `sudo /etc/cron.daily/f104-daily-backup` → 로그 `DONE dir=… bytes=… sha256_12=… toc_entries=…`, `sha256sum -c` OK, 폴더 root 700·덤프 root 600.
5. 다음 날·그다음 날 U2에서 `DUMP_NEWEST_AGE_DAYS` ≤ 1, `daily-backup-*` 새 폴더 이틀 연속. 장부에는 UTC 시각·`sha256_12`·`bytes`만.

### U4 장애 알림 (채널·수신자 결정 + 채널 소유자 webhook 승인 뒤)

`infra/monitoring/README.md` "설치". 위험도 낮음~중간(스크립트 1, cron 1줄, root 600 비밀 파일 1).

1. PC에서 `f104-health-alert`·`.cron`을 `/tmp`에 올리고 해시 비교, `/usr/local/sbin/f104-health-alert`(root 755) 설치, `/etc/f104-health-alert`(root 700) 생성.
2. `sudo sh -c 'umask 077; cat > /etc/f104-health-alert/webhook.url'`로 URL을 붙여 넣고(명령 줄에 쓰지 않음) `stat` → `root 600`.
3. `sudo /usr/local/sbin/f104-health-alert --dry-run` → `CHECK … =OK` 다섯 줄, `RESULT=DRY_RUN`.
4. `sudo /usr/local/sbin/f104-health-alert --test` → 채널에 테스트 메시지, 로그 마지막 줄 `SENT test http=2xx`.
5. `/etc/cron.d/f104-health-alert`(root 644) 설치. 다음 주기 뒤 `/var/lib/f104-health-alert/state`에 다섯 항목 `OK`.
6. Discord처럼 `content` 키를 쓰면 cron 파일의 `F104_ALERT_PAYLOAD_KEY=content` 주석을 푼다.

U5 없이 U4만 설치하면 마지막 덤프가 26시간보다 오래돼 첫 실행에 `장애 backup`이 한 번 간다.

## 6. 남은 문제·다른 레이어 요청

- **git 실행 비트**: 새 파일 `infra/backup/f104-daily-backup`, `f104-daily-backup.test.sh`, `infra/monitoring/f104-health-alert`, `f104-health-alert.test.sh`는 Windows에서 만들어 index mode가 100644로 들어간다. 커밋하는 쪽에서 `git add --chmod=+x`를 권장한다(설치는 `install -m 755`라 운영 동작에는 영향 없음, 기존 retention 파일은 100755).
- **daily만 있고 복원 검증본이 없을 때**: 보존 스크립트가 아무것도 지우지 않으므로 daily 폴더가 30일을 넘어 쌓인다(스펙의 의도된 동작). 지금은 10-29 검증본이 있어 해당 없음.
- **웹훅 전송 실패 중 상태가 다시 정상으로 돌아오면** 그 짧은 장애는 알림이 가지 않는다(상태 파일 기준 변화 없음). 호스트 로그에 `SEND_FAILED`는 남는다.
- **retentioncheck 실행 시간**: 로그 PII 건수에 `docker logs` 7일치를 컨테이너당 5번 읽는다(json-file 10m×5 상한이면 최대 약 50MB×10). 주 1회 점검이라 허용했지만, 느리면 한 번 읽어 다섯 패턴을 세는 방식으로 바꿀 수 있다.
- docs 담당(T1·T2) 요청: Runbook ②·장부 C5의 알림 기준 표현을 4-3과 맞추기, Runbook ⑤/U5에 "보존 스크립트도 함께 재설치" 한 줄, U4 순서(U5 먼저 권장). 설치 절차 본문은 `infra/monitoring/README.md`, `infra/backup/README.md`를 링크하면 된다.
