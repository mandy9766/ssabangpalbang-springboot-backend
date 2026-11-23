# 계약·스펙 검토 (S15P31F104-98)

contract-reviewer 반환 본문을 오케스트레이터가 저장. 요약: BLOCKER 0 / MAJOR 4 / MINOR 8. 리뷰어는 테스트를 재실행하지 않음(03 기록 기준).

## BLOCKER
없음. 확인: 웹훅 URL은 출력·로그·인자에 없음(`f104-health-alert:79-80` stdin, 픽스처 `.invalid`), `LOG_PII_LIKE`는 `docker logs | grep -c` 건수만(`retentioncheck.sh:370-382`), 덤프 600/폴더 700·`.partial`·실패 시 폴더 삭제(`f104-daily-backup:12,33-38,51,65`), 디스크 여유 검사(`:47-49`), 운영 DB 쓰기 명령 없음.

## MAJOR (모두 docs)
- [M1] 알림 덤프 나이 기준 불일치 — Runbook `docs/ops/F104_BACKUP_RESTORE_RUNBOOK.md:36,40`은 "RPO 24h / 최신 검증 덤프", 스크립트는 "정기 덤프 포함 최신 덤프 26h"(`f104-health-alert:7-8,32,136-144`, `infra/monitoring/README.md:11`). 고칠 것: ② 표·결정 문단을 "최신 덤프(정기 포함) 26시간 = RPO 24h + 여유 2h"로, monitoring README 링크.
- [M2] U5에 "보존 스크립트 재설치" 누락, 보존 대상 설명이 현재 사실처럼 잘못됨 — Runbook `:105-106,109`, 장부 `docs/review/INF-002_VERIFICATION.md:129`. 운영의 10-29판 보존 스크립트는 `daily-backup-*`를 모름(`f104-backup-retention:21`, `infra/backup/README.md:24-25,39-40`). 고칠 것: ⑤·장부 U5에 "보존 스크립트 재설치 필수, 절차는 infra/backup/README.md" + 링크, :106은 "U5에서 보존 스크립트를 바꾼 뒤부터".
- [M3] 보존 도구 설명 문서 미갱신 — `docs/INF-007_OPERATIONS.md:479-483`(삭제 대상 3종만), `docs/requirements/BE-031.md:100-102`. INF-007에 `f104-daily-backup`·`f104-health-alert` 언급 없음. 고칠 것: :481 목록에 `daily-backup-*`(KEEP 아님), 두 README 링크, BE-031 백업 종류 목록은 U5 설치 시점 갱신 메모.
- [M4] 미확정 DB 복원 승인자를 확정값처럼 기재 — Runbook `:86`, 장부 `:155,164`. 고칠 것: Runbook :86 "(제안, 사용자 확인 대기)", 장부 :164 결정 대기 목록에 추가, :155 "제안"으로. 내용(Q7 구조 따름, 실행 EC2 권한자)은 타당.

## MINOR
- [m1] 설치 순서 U5 → U4 미반영(장부 `:128-129`, Runbook `:43` README 링크 없음). U4 먼저면 첫 실행에 "장애 backup" 알림(`infra/monitoring/README.md:27-29`). — docs
- [m2] 같은 MR인데 "저장소 작업 중 / 병합 뒤 / 병합 전에는 -RehearsalFresh 없이" 표현 잔존(Runbook `:40,43,79,105`, 장부 `:70,115,126-129`). — docs
- [m3] 장부 E5 행 측정 시각 없음(`:40`). #273777·#280298 작성일 확인해 기입 권장. — docs (오케스트레이터가 00_related_jira.md에서 확인 가능)
- [m4] 알림이 실패한 리허설 덤프 조각(`prod-<TS>.dump`)을 최신 백업으로 셈(`f104-health-alert:136-138`, `rehearsal.sh:86-88`). — infra
- [m5] `df` 실패 시 산술 오류로 `FAILED` 로그 없이 종료(`f104-daily-backup:47`). — infra
- [m6] T6 스캐너가 Python `LOGGER.` 호출 누락(`test_log_privacy_scan.py:46-49`; ai에 5곳: `ai/app/rag/db.py:260`, `index_public.py:155,165`, `index_report.py:186,198`). 장부 E12 "ai 89개" 숫자도 영향. — docs(T6)
- [m7] 사고 시 "현재 상태 덤프"를 리허설로만 안내(Runbook `:79`). 리허설은 CI 대기·이력 게이트를 거침. U5 이후 `sudo /etc/cron.daily/f104-daily-backup` 대안 한 줄. — docs
- [m8] 새 실행 파일 4개가 100644(`core.filemode=false`): `infra/backup/f104-daily-backup`, `.test.sh`, `infra/monitoring/f104-health-alert`, `.test.sh`. 커밋 시 `git add --chmod=+x`. — 커밋하는 사람
- 참고: Runbook `:72` "`DUMP age_days=…`"는 실제 `DUMP=age_days=…`(`retentioncheck.sh:228`).

## 범위 밖(deferred 후보)
- 정기 덤프는 검증본이 아니라 마이그레이션·리허설이 없으면 마지막 검증본이 30일 넘게 보호됨. BE-031 안내 문구 재검토 후보(Q4 주 1회 리허설이면 해소).
- daily만 있고 검증본 0이면 아무것도 지우지 않음(스펙대로).
- 배포 중 보류가 `f104-auto-deploy-retry-<TS>.service`(수동 재시도)에는 미적용(`deploy.sh:120`).
- T6 허용 목록 파일+토큰 단위 한계(푸시 리스너 6파일 token 통째 허용).
- 웹훅 실패 중 회복된 짧은 장애는 알림 없음(SEND_FAILED만).
- `restore-postgres-isolated.sh` 사후 확인 6개 테이블(스펙 Deferred).

## 담당자 결정 타당성
infra (1)~(5) 모두 타당(1은 문서 반영 필요 M1, 4는 스펙 허용 범위). T6 리터럴 무시·f-string 식 검사·`LOG.` 포함·maskTokenForLog 인자 제외 타당(`LOGGER.` 누락 m6). 허용 목록 형식은 스펙대로. 승인자는 표기 문제(M4). "미충족"→PARTIAL 타당(표기 6종 제한).

## 회귀·정직성
rehearsal 옵션 없을 때 기존 분기 유지(`rehearsal.sh:68-75`, marker는 PASS 때만 :151). retention은 daily를 KEEP 안 함(`f104-backup-retention:39`, 케이스 6·7). retentioncheck 기존 키 이름·의미 유지. 장부 "전체 완료"·"재생성" 0건, V96/V97/V98 구분, 64자 해시 0건, core PASS 0건.

## Acceptance
전 항목 충족(기록 기준). 약점: T1 E5 시각(m3), T6 `LOGGER.`(m6), T2 승인자 표기(M4), T9 문서 연계(M2·M3).
