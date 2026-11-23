# 03 backend-dev 변경 기록 — S15P31F104-98 문서·로그 점검·회귀 (T3, T6, T7, T2, T1)

- 기준: 브랜치 `feature/S15P31F104-98-backup-restore-verify`, develop `d818b66`. 미커밋, 커밋·푸시 안 함.
- 운영 서버·DB·Jenkins 접근 없음. backend/ai 프로덕션 코드 수정 없음. `infra/cd/ops/**`, `infra/monitoring/**`, `infra/backup/**`는 건드리지 않음(T4·T5·T8·T9는 다른 에이전트).

## 변경 파일

| 경로 | Task | 내용 |
|---|---|---|
| `docs/INF-006_DEPLOYMENT_RUNBOOK.md` | T3 | §6·§7·§8 첫머리에 "현행 CD 경로 안내" 인용 블록 추가(§8: "이전 Jenkins 직접 배포 경로 기준이며, 현행 CD는 `docs/ops/F104_CD_RECOVERY_STATUS.md` §3~§5"). 기존 본문·명령 블록은 그대로 둠 |
| `docs/INF-007_OPERATIONS.md` | T3 | "PostgreSQL backup tooling"·"Isolated restore tooling"·"Incident check order"에 새 Runbook 링크와 "운영 기준 도구는 ops `rehearsal`·컨트롤러 자동 백업, 단독 스크립트는 운영 실행 기록 없음" 한 줄(문서 언어에 맞춰 영어) |
| `infra/scripts/backup-postgres.sh` | T3 | 마지막 주석 "retain 7 days" → 30일(BE-031, 230) 참조 + BACKUP_DIR 덤프는 retention cron 대상 아님. 주석만, 동작 변경 없음, ASCII 유지, `bash -n` OK |
| `infra/scripts/tests/test_log_privacy_scan.py` (신규) | T6 | backend `log`/`LOG`.(trace…error)( 와 ai `logger.`/`logging.` 호출을 괄호 짝까지(여러 행) 읽어 개인정보 토큰 검사. 출력은 `경로:행 토큰`만. 허용 목록 미사용 항목 `STALE_ALLOWLIST`, 이유 없는 항목 `ALLOWLIST_REASON_MISSING` FAIL. 테스트 6개 |
| `infra/scripts/tests/log_privacy_allowlist.txt` (신규) | T6 | 13개 항목(`경로|토큰|이유`) |
| `docs/ops/F104_BACKUP_RESTORE_RUNBOOK.md` (신규) | T2 | ①~⑦ 절. 확정값(Q2~Q10) 반영, "미정"은 Q1 채널·수신자와 Q6 주 담당 실명만 |
| `docs/review/INF-002_VERIFICATION.md` (신규) | T1 | 1~6절. 증빙 E1~E14, Dani 4항목, C1~C7, F표 + T7 결과표, U1~U5 기입란(모두 NOT_VERIFIED), 98 댓글 초안 |

## Task별 완료

| Task | 상태 | 비고 |
|---|---|---|
| T3 | 완료 | Acceptance(§8 첫 문단 안내 + 기존 명령 블록 유지) 충족 |
| T6 | 완료 | HEAD에서 PASS. 운영 프로필 실제 값 노출 위반 0건 → 멈춤 조건 해당 없음 |
| T7 | 완료(실행·기록) | 코드 변경 없음. 결과는 T1 4-2절 |
| T2 | 완료 | 아래 "스펙과 다르게/추가로 한 결정" 참고 |
| T1 | 완료(초안) | T10(사용자 U1~U5 결과 반영)·U6 게시는 남음 |

## T6 실행 결과

- 명령: `python -m unittest discover -s infra/scripts/tests -p "test_*.py"`(이 PC에 pytest 없음 → unittest로 실행. 두 테스트 파일 모두 unittest 형식이라 pytest에서도 수집됨)
- 결과: 30 tests OK(`test_backup_restore_guards.py` 24 + `test_log_privacy_scan.py` 6), 출력 `LOG_PRIVACY_SCAN findings=14 failures=0`
- 검사 범위: backend 로그 호출 251개(`log` 249 + `LOG` 2), ai 89개
- 일치 14건 판정(모두 허용 목록, 운영 실제 값 노출 아님):
  - `AdminBootstrapRunner` password 1: 상수 `MIN_PASSWORD_LENGTH`만
  - `LoggingEmailSender` email 1: `@Profile({"local","test"})`
  - 푸시 리스너 6개 token 6: `token.getDeviceId()`(기기 ID)만, FCM 토큰 원문 아님
  - `DemoSeedService` latitude·longitude·email·nickname 5: `@Profile("demoseed")`, 아파트 좌표·고정 데모 계정
  - ai `chatbot_answer_service.py` query 1: `len(query)`만
- 가짜 소스 `log.info("x {}", member.getEmail())` → `backend/src/main/java/fake/Fake.java:3 email`로 FAIL 확인(테스트 `test_detects_member_email_in_fake_backend_source`)

## T7 실행 결과(로컬 Windows 11, Docker Desktop 29.9.1, Testcontainers)

| 명령 | 클래스 | 실행/통과/실패/건너뜀 |
|---|---|---|
| `./gradlew postgresTest --tests …`(8개) 15:46~15:50 KST, BUILD SUCCESSFUL 3m 49s | Billing 23, InquiryWorkflowPostgres 26, BusinessPerformance 12, PresaleCampaign 10, CampaignFeed 15, PropertyListing 18, AdminBusiness 14, BmPhotoUploadService 12 | 130/130/0/0 |
| `./gradlew test --tests …`(3개) 15:51 KST, 19s | BusinessMigrationVersion 1, InquiryWorkflowHttp 3, InquiryQualificationJdbc 4 | 8/8/0/0 |
| 합계 | 11개 클래스 | 138/138/0/0 |

- 8개 postgres 클래스 모두 `@Tag("postgres")` 확인. 나머지 3개는 태그 없음(기본 `test`).
- Testcontainers가 V1~V98 적용(`now at version v98`). `Bad address` 0건 → 단독 재실행 불필요. Jenkins(Linux) 판정은 NOT_VERIFIED로 기록.

## 스펙과 다르게/추가로 한 결정

1. T6 문자열 리터럴: 스펙은 "첫 문자열 리터럴 제외"인데, 모든 문자열 리터럴 내용과 주석을 제외했다(상수는 실행 값이 될 수 없어 오탐만 생김). 대신 Python f-string의 `{...}` 식은 검사한다(첫 리터럴이 f-string이면 스펙 문구대로는 놓침).
2. T6 호출 이름: 스펙의 `log.` 외에 `LOG.`도 포함(`BmPhotoCleanupScheduler` 2건, 239에서 추가됨). 일치 0건.
3. T6 `token` 제외: `tokenId` 문자열과 `maskTokenForLog(...)` 호출 전체(인자 포함)를 `token` 검사에서만 제외. 다른 토큰은 그 안에서도 검사.
4. T6 허용 목록 단위는 스펙 형식대로 `경로|토큰`(행 번호 없음). 같은 파일에 같은 토큰의 새 위반이 생기면 놓친다 — 리뷰 참고.
5. T2 ④ 승인 경로: 스펙/결정에 DB 복원 승인자가 명시돼 있지 않아 "사고 이슈 담당 + Dani 확인 승인, 실행은 EC2 권한자(주 담당)"로 Q7의 비추가형 migration 승인 구조를 준용해 적었다. 사용자 확인 필요.
6. T2 ④ 지정 과거 덤프의 격리 복원: 현재 ops 단계에 "지정 덤프 복원" 옵션이 없어 "사고 때 검토된 스크립트로 별도 승인"으로 적었다(새 도구 안 만듦).
7. T1 AC2·AC3: 스펙 B절의 "미충족"은 허용 표기 6종이 아니라서 각각 `PARTIAL`로 적었다(AC2는 T7 로컬 회귀 기록이 생김, AC3는 장부 작성·게시 전). 계약/청구 F표 행은 `NOT_REQUIRED`(98 현재 범위, 174 반영 뒤 갱신).
8. T1 E13: 스펙 A절은 `test_backup_restore_guards.py`를 NOT_RUN으로 두었으나 이번에 실행했으므로 24 OK로 적었다.
9. E1 해시: 원문(98 Dani 10-23)에 앞 6자 `1f3c42`만 있어 그대로 적었다(12자 미만).

## 다른 레이어·에이전트 참고

- Runbook·장부는 T4(`-RehearsalFresh`, `REHEARSAL_FRESH`), T5(`NGINX_ACCESS_LOG_FORMATS`, `NGINX_ACCESS_LOG_QUERY`, `LOG_PII_LIKE`), T8(`infra/monitoring/f104-health-alert`, `--test`/`--dry-run`), T9(`infra/backup/f104-daily-backup`, `daily-backup-*`)를 스펙 Contracts 이름으로만 참조한다. 실제 이름이 바뀌면 두 문서를 같이 고쳐야 한다.
- 문서들은 T4·T8·T9를 "저장소 작업 중/병합 뒤"로 적었다. 병합되면 Runbook ②⑤의 "작업 중" 문구만 갱신하면 된다.

## 남은 문제

- U1~U6 미실행(사용자 단계). T10에서 장부 갱신.
- C1~C7 중 PASS 0개(C5 NOT_VERIFIED, 나머지 PARTIAL).
- 푸시 리스너 실패 로그는 `exception` 객체 전체를 남긴다. 예외 메시지에 FCM 응답 내용이 들어가는지는 정적 점검으로 판단할 수 없음(BE-016 L5 운영 확인 NOT_VERIFIED와 같은 항목, 장부 C6에 기록).
- 정적 점검 한계: `log.info("{}", request)`처럼 객체 `toString()`으로 개인정보가 나가는 경우는 잡지 못함.
- `_workspace/` 사본 행 번호는 git 제외 파일이라 장부에 "정본은 Jira 댓글"로 명시했다.
