# 03 docs·infra 변경 (S15P31F104-55 / BE-016)

담당: T1, T8, T9, T10(문서만). 브랜치 `feature/S15P31F104-55-data-retention`, 커밋·푸시 안 함.
운영 서버에 접속하지 않았고 운영 명령도 실행하지 않았다. `envapply.sh`, backend/, ai/, frontend/, admin/, docs/API.md는 건드리지 않았다.

## 변경 파일

| 파일 | 내용 |
|---|---|
| `docs/privacy/DATA_RETENTION_INVENTORY.md` (신규) | 인벤토리 정본. 0 표기, 1 범위·단계, 2 자료 인벤토리(2-1 DB, 2-2 저장소·캐시·메시지, 2-3 이번 MR 이후 탈퇴 파기 범위 요약), 3 외부 전송·수탁, 4 로그·백업·잔존 사본, 5 계약(5-1 124, 5-2 127, 5-3 172, 5-4 221), 6 후속 체크리스트, 7 미정 결정 Q1~Q12, 8 근거 파일 색인 |
| `docs/requirements/PM-010.md` | 인벤토리 링크 한 줄(5-4절) |
| `docs/requirements/BM-INQUIRY-FOUNDATION.md` | 인벤토리 링크 한 줄(5-3절, 6절 체크리스트) |
| `docs/GPS_LOCATION_DECLARATION.md` | 4-3절에 인벤토리 링크 한 줄(5-2절, Q9) |
| `docs/ERD.md` | BM 문의 절에 인벤토리 링크 한 줄 |
| `docs/INF-007_OPERATIONS.md` | Purpose에 링크, Log locations에 30일 잠정(Q2) 메모, 새 절 "Backup retention·복원 후 재파기"(덤프 정리 도구, 복원 후 7단계 절차) |
| `docs/ops/F104_CD_RECOVERY_STATUS.md` | 8-1-1 "BE-016 이후 활성화 절차"(선행 조건 5개, 켜는 단계 미구현 명시, 켠 뒤 확인 값, 되돌리기). 5절 덤프 문장과 7절 남은 일을 Q1 확정으로 갱신 |
| `infra/cd/ops/retentioncheck.sh` (신규) | 읽기 전용 점검 단계. 파기 플래그(true/false만), 원장 상태별 건수, 원장 없는 탈퇴 회원, BE-016 대상(actor 알림·신청 소개글은 원장 상태별, 보낸 쪽지는 deleteContents 원장), 만료 STT 음성, `COMPLETED_REPURGE_DECISION`, 덤프 목록·나이, Docker LogConfig, nginx logrotate 지시어, PG 로그 설정, Kafka STT 토픽 `retention.ms`, Redis appendonly |
| `infra/cd/ops/Invoke-F104Ops.ps1` | `retentioncheck` 단계 ValidateSet·설명 등록 |
| `infra/cd/ops/tests/stub_test.sh` | stub에 kafka·redis 컨테이너, `docker info`, LogConfig·Cmd inspect, PG SHOW·건수 응답 추가. 케이스 66~70 추가 |
| `infra/scripts/prune-db-dumps.sh` (신규) | 덤프 정리. 기본 dry-run, `--apply`만 삭제, 7일 초과만, 최신 1개 항상 유지, 두 패턴과 `.sha256`만, 심볼릭 링크 무시, 금지 경로 exit 1 |
| `infra/scripts/backup-postgres.sh` | source 가드 4줄 추가(source하면 함수만 정의하고 return). prune이 `is_forbidden_path`를 재사용하기 위함. 직접 실행 동작은 그대로 |
| `infra/scripts/tests/test_backup_restore_guards.py` | `PruneDumpsTest` 7개 + 정적 검사 1개 추가 |

## Task별 완료 여부

| Task | 상태 | 비고 |
|---|---|---|
| T1 인벤토리 + 링크 5곳 | 완료 | 근거 줄 번호는 `5423209` 기준. 새 코드(V83, `SttAudioExpiryScheduler`, `retentioncheck`, prune)는 "(BE-016 이번 MR)"로 표시. 게시글 본문 처리는 backend가 API.md에 쓴 실제 구현(고정 문구로 대체, 댓글은 빈 문자열)에 맞춤 |
| T8 retentioncheck | 완료 | 운영 실행은 안 함(NOT_VERIFIED) |
| T9 prune + 테스트 + INF-007 절 | 완료 | |
| T10 활성화 절차 문서 | 완료(문서만) | `envapply` 코드 변경 없음. 켜는 단계가 아직 없다는 사실과 필요한 것을 명시 |

## 실행한 검증

| 명령 | 결과 |
|---|---|
| `PYTHON=python bash infra/cd/ops/tests/stub_test.sh` | 70 passed, 0 failed(기존 65 + 신규 5). 이 PC는 `python3`가 Windows Store 스텁이라 `PYTHON=python`로 실행했고, 기본값으로 돌리면 python3 의존 케이스가 환경 문제로 실패한다 |
| `python -m unittest test_backup_restore_guards`(`infra/scripts/tests`에서) | 32 passed. `-k prune`은 8 passed |
| `python -m pytest infra/scripts/tests/test_backup_restore_guards.py` | **미실행**: 로컬 어떤 인터프리터에도 pytest가 없다. 같은 파일이 unittest 기반이라 위 unittest로 같은 테스트를 돌렸다 |
| `powershell -File Invoke-F104Ops.ps1 -Step retentioncheck -PrintOnly` 출력에 `bash -n` | PASS(연결 없음) |
| `bash -n` retentioncheck.sh, prune-db-dumps.sh, backup-postgres.sh, stub_test.sh | PASS |
| `rg -n "모든 백업에서 즉시" docs/privacy` | 0건 |
| `rg -n "모든 백업에서 즉시" docs` | 0건으로 나오지만 rg가 ignore 규칙으로 `docs/review/`를 건너뛴 결과다. `grep -rn`으로 보면 스펙 파일 `docs/review/spec-s15p31f104-55.md`(규칙을 인용한 34·145·146·365행)에만 있고 이번에 바꾼 파일에는 없다 |
| 인벤토리 백틱 경로 존재 확인(`backend|ai|infra|frontend/...` 72개) | 모두 존재 |
| 바뀐 줄의 이메일·전화·서명 URL·JWT 패턴 검사 | 마스킹 테스트용 가짜 주소 `someone@example.org` 1건만(기존 `mask_samples.txt`와 같은 예약 도메인) |

## 스펙과 다르게 한 결정

1. **PostgreSQL 로그 회전:** 스펙 A-3은 PG를 10MB×5로 적었지만 `docker-compose.prod.yml` postgres 서비스(4~32행)에는 `logging`이 없다. 인벤토리에는 "Docker 데몬 기본값, 확인 필요"로 적었고, `retentioncheck`가 실제 LogConfig를 출력한다.
2. **보낸 쪽지 건수:** `retentioncheck`는 `deleteContents=true` 원장의 쪽지만 센다(`SENT_MESSAGES_{PENDING,COMPLETED}_DELETE_CONTENTS`). false 쪽지는 설계상 남으므로 0이 될 수 없어서다.
3. **COMPLETED 재파기 판단:** `COMPLETED_REPURGE_DECISION`은 COMPLETED 건수가 아니라 남은 대상(COMPLETED 원장의 actor 알림 + 소개글 + deleteContents 쪽지)으로 판정한다. 플래그를 켠 뒤에는 COMPLETED가 정상적으로 늘어나기 때문이다. 플래그를 켜기 전에는 결과가 같다.
4. **없는 Kafka 토픽:** STT DLT처럼 아직 없는 토픽은 `ABSENT`로 적고 실패로 보지 않는다(처음 쓸 때 브로커 기본값으로 생긴다). 있는 토픽의 설정을 읽지 못하면 FAIL이다.
5. **Redis appendonly:** AUTH 없이 컨테이너 명령(`docker inspect .Config.Cmd`)에서 읽는다. 런타임 `CONFIG GET`은 비밀번호가 필요해서 쓰지 않았다.
6. **인벤토리 근거 표기:** 표 안에서는 `파일명:줄`로 줄이고, 전체 경로는 8절 색인에 모았다(경로 검증 명령이 색인을 대상으로 동작한다).
7. **임장 참여·체크리스트 행 추가:** 스펙 A표에 없는 기존 테이블(`field_participant`, `checklist*`)을 "남김, 확인 필요"로 넣었다. 파기 범위는 바꾸지 않았다.

## 다른 레이어 요청

- **backend:** 탈퇴 접수 시 `memberId`·`withdrawalId`·`channel`만 담은 INFO 로그 한 줄이 필요하다. 지금은 접수 로그가 없어서, 덤프 시점 이후의 탈퇴를 다시 적용하려면 복원 전 DB를 읽을 수 있어야만 한다(INF-007 복원 절차 4단계).
- **backend:** 병합 후 `V83__add_member_purge_actor_index.sql`과 `SttAudioExpiryScheduler.java`의 전체 경로와 줄 번호를 인벤토리 8절 색인과 "(BE-016 이번 MR)" 표기에 반영해야 한다(T11 때 docs 담당과 함께).
- **ops/infra 후속:** 파기 플래그 전용 승인 단계(예: `envapply` 확장). Q6 결정대로 이번에는 만들지 않았고 F104 8-1-1에 "현재 없음"으로 적었다. 만들기 전에 담당자 확인이 필요하다.
- **frontend(Deferred, 변경 없음):** 앱 `settings.tsx` 탈퇴 안내를 쪽지·신청 소개글·공동 기록 문구와 맞추는 일.

## 남은 이슈

- "덤프 최대 7일"은 정리가 매일 돌아야 지켜진다. 정리 자동 실행(timer)이 없어서 인벤토리 4-2와 INF-007에 "124 문구 게시 전에 운영 방식 확정"이라고 적었다.
- `backup-postgres.sh`가 만든 `BACKUP_DIR` 덤프는 prune 대상 패턴이 아니다. 같은 7일 규칙을 손으로 지킨다고 문서화했다.
- 운영 `retentioncheck` 실행 결과와 T11(`docs/review/BE-016_VERIFICATION.md`)은 아직 없다(NOT_VERIFIED).
- 기존 `docs/INF-007_OPERATIONS.md` "Host Nginx" 절의 "Repository has no Nginx config file"은 낡은 문장이다(`infra/nginx/ssabangpalbang.conf`가 있다). 범위 밖이라 고치지 않았다.
