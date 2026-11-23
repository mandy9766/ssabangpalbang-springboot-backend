# 05 round1 docs·infra 변경 (S15P31F104-55 / BE-016)

입력: `05_round1_input_decisions.md`(결정 1~4), `04_contract-reviewer_findings.md`, `04_qa-runner_report.md`, `03_backend-dev_changes.md`, `05_round1_backend-dev_changes.md`(코디네이터 추가 지시).
커밋하지 않음. backend/, docs/API.md, ai/, admin/, `envapply.sh`는 건드리지 않음. 운영 서버 접속·운영 명령 없음.

## 지적별 처리

| # | 처리 | 파일 |
|---|---|---|
| B1 (결정1) | "V83이 backfill"을 모두 정정. V83은 인덱스만이고, backfill은 플래그를 켜기 직전 사람이 SQL 1회 실행. 8-1-1을 7단계 순서로 다시 씀: 배포 → E2E → 승인(11/10 14:06 KST 전) → 백업 → backfill SQL 1회(SQL 본문을 문서에 넣고, 대상 수와 INSERT 행 수가 같을 때만 COMMIT) → `retentioncheck`의 `WITHDRAWN_MEMBERS_WITHOUT_LEDGER=0` → 스위치. 기한이 이미 지나 첫 정각 실행에서 파기된다는 점 명시. INF-007 복원 6단계는 "복원 DB에 원장 없는 탈퇴 회원이 있으면 같은 SQL을 다시 실행"으로 바꿈. `retentioncheck.sh` 90행 주석 정정 | 인벤토리 2-1 탈퇴 원장 행·2-3·7절 Q5·Q6, `F104_CD_RECOVERY_STATUS.md` 8-1-1, `INF-007_OPERATIONS.md`, `retentioncheck.sh` |
| M1 (결정3) | 게시글·댓글·아파트 리뷰는 "탈퇴한 회원", 채팅·보낸 쪽지는 파기 뒤 익명화된 닉네임(`탈퇴회원#…`, 유예 14일 동안은 기존 닉네임), 스터디원 평가는 작성자 비노출 | 인벤토리 2-1 쪽지·채팅·평가 행, 2-3, 5절, 7절 Q3 |
| M2 | 덤프: "7일 보존. 단 가장 최근 복구용 덤프 1개는 다음 덤프가 생길 때까지 유지. 정리 스크립트 정기 실행 미설정(124 게시 전 확정)". 로그: "30일은 잠정 목표, 현재 크기 기준 회전(10MB×5)이라 기간 보장 아님". 4-1·4-3에서 nginx(IP·UA)를 "내부 ID만"에서 분리. 5-1 백업·로그 문구 안도 이에 맞춤. INF-007 영문 문장도 같게 | 인벤토리 2-3·4-1·4-2·4-3·5·5-1·5-3·7, `INF-007_OPERATIONS.md` |
| M3 | ERD에 "V83 탈퇴 파기용 알림 actor 인덱스" 절(V81·V82 형식): 인덱스 정의, 목적, backfill이 없는 이유, 롤백 | `docs/ERD.md` |
| M4 | `docs/review/BE-016_VERIFICATION.md` 신규: backend·ai·infra 테스트 숫자(qa-runner, 03 changes, 백엔드 라운드1 491개 0 실패·Postgres 28개 통과), C표 L1~L15 판정, 운영 칸 NOT_VERIFIED, 로컬 E2E 미실행 | 신규 파일 |
| m1 (결정2) | 게시글 제목 "삭제된 글"·본문 고정 문구로 덮어씀(V6 제약 이름 명시), 이미 소프트 삭제된 글·댓글·리뷰도 비움, 삭제된 리뷰의 기존 `deleted_reason` 유지 | 인벤토리 2-1 게시글·리뷰 행, 2-3, 5절 |
| m2 | 근거 표기를 메서드·상수 이름 + 백엔드 라운드1 최종 줄 번호로. 8-1절 "BE-016이 바꾼 파일의 줄" 표 신설. 8절 색인에 V83, SttAudioExpiryScheduler, SttAudioExpiryQueryRepository, DatabaseFailureLogging, GlobalExceptionHandler, ChatMessageExceptionHandler, flyway_history_gate.py 추가 | 인벤토리 머리말·0절·2절·8절 |
| m3 | INF-007 복원 4단계: 탈퇴 접수 로그(`MemberWithdrawalService.logAcceptedAfterCommit`, memberId·withdrawalId·channel)가 생겼음을 반영. 크기 회전으로 덤프보다 먼저 사라질 수 있으니 가장 오래된 로그가 덤프 시각보다 앞서는지 확인하라는 단서 추가 | `INF-007_OPERATIONS.md` |
| m4 (결정4) | DB 예외 로그 마스킹 범위 = 전역 예외 처리기, 채팅 예외 처리기, `MemberDataPurgeScheduler.purgeSafely`(65·70). `eraseFiles`(51·57)는 fileId·예외 클래스만. 그 밖의 경로에는 적용되지 않는다고 명시 | 인벤토리 4-1 |
| m5 | `sudo -n test`를 `host_path`(sudo 안에서 PRESENT/ABSENT/WRONG_TYPE을 출력, sudo가 실패하면 출력 없음)로 바꿈. 출력이 없으면 `NGINX_LOGROTATE_UNREADABLE`·`NGINX_LOG_DIR_UNREADABLE`로 FAIL. 단계 앞에 `sudo -n true` 확인 추가. stub sudo에 `sudo_deny`(특정 명령 거부) 추가, 케이스 71~73(logrotate 거부, 로그 디렉터리 거부, 실제 부재는 ABSENT+PASS) | `retentioncheck.sh`, `tests/stub_test.sh` |

## 검증

| 명령 | 결과 |
|---|---|
| `PYTHON=python bash infra/cd/ops/tests/stub_test.sh` | 73 passed, 0 failed |
| `python -m unittest test_backup_restore_guards`(`infra/scripts/tests`) | 32 passed (pytest 미설치로 unittest) |
| `bash -n` retentioncheck.sh, stub_test.sh | PASS |
| `grep -rn "모든 백업에서 즉시" docs`(스펙 파일 제외) | 0건 |
| "최대 7일"·"at most" 잔존 검사 | AI STT 결과 캐시(TTL 7일, 실제 동작과 일치)에만 남음 |
| "V83 … backfill" 잔존 검사 | 남은 언급은 모두 "V83에는 backfill이 없다"는 정정 문장 |
| 인벤토리 백틱 경로 존재 확인 | 79개 모두 존재 |
| 백엔드 라운드1 줄 번호 대조 | `MemberDataPurgeRepository` 26·27·31·59·63~70·73·143·149·169·182·187·201·222·250, `MemberDataPurgeScheduler` 51·57·65·70, `AccountDeletionPageController` 44·50·54·59·62, API.md 3311·3360·3361·3367을 현재 트리에서 확인 |
| BE-016_VERIFICATION 인용 확인 | `FcmTokenMasker` 존재, ai 테스트 4개 이름 존재, L13·L14 grep 0건 |

## 남은 이슈·요청

- 8-1-1 5단계 SQL은 운영 쓰기라 승인 뒤 사람이 실행한다(NOT_VERIFIED). 백필 원장의 `channel='APP'`, `delete_contents=FALSE`는 기록이 없어 정한 기본값이라고 문서에 적었다.
- 플래그를 켜는 검증된 단계(`envapply` 확장 등)는 여전히 없다(라운드0과 같음).
- BE-016_VERIFICATION의 L6~L10 판정은 스펙 분석을 옮긴 것이고 이번에 코드를 다시 보지는 않았다(문서에 표시). L5는 코드로 확인했지만 Firebase 예외 메시지의 실제 내용은 운영 로그가 필요하다.
- 라운드1 이후 backend 전체 `test`·`postgresTest`는 다시 돌리지 않았다(검증 문서에 미실행으로 기재).
