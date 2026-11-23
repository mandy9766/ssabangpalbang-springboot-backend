# 05 round2 docs·infra 변경 (S15P31F104-55 / BE-016) — 백업 30일 정합

사용자 결정: Q1을 7일에서 develop S15P31F104-230의 30일로 바꾸고, BE-016 덤프 정리 스크립트는 중복이라 제거한다.
기준: HEAD `aa5048c`(origin/develop 머지). 커밋하지 않음. admin/·backend/·ai/·frontend/와 docs/API.md는 건드리지 않음. 운영 접속 없음.

## 할 일별 처리

| # | 처리 | 파일 |
|---|---|---|
| 1 | 덤프 정리 스크립트 삭제(`git rm`). 백업 가드 테스트와 `backup-postgres.sh`는 `git checkout origin/develop --`로 develop 원본 복원. 결과적으로 prune 케이스와 source 가드 4줄이 빠짐. **이 세 파일 변경은 staged 상태다** | `infra/scripts/**` |
| 2 | 덤프 기간을 30일로 바꿈(`DUMPS_OLDER_THAN_30D`). 덤프 종류에 `db-rehearsal-*/production.dump`를 추가해 230과 같은 세 종류로 맞춤. 안내 문구는 `f104-backup-retention`을 가리킴. 새 출력 `RETENTION_CRON`(`/etc/cron.daily/f104-backup-retention` 있음/없음)과 `RETENTION_LAST_RUN`(로그의 마지막 DONE/SKIP 요약만, 폴더 경로는 출력하지 않음) 추가. sudo가 거부하면 FAIL, 실제로 없으면 ABSENT. stub: 66번 기대값 갱신, 74(cron·로그 없음→ABSENT, PASS), 75(로그 sudo 거부→FAIL) 추가 | `infra/cd/ops/retentioncheck.sh`, `tests/stub_test.sh` |
| 3 | 인벤토리: "덤프 7일" 칸 전부 30일로 바꿈. 복원 검증된 최신 덤프 1개는 다음 백업이 생길 때까지 보호. 정리 주체는 `f104-backup-retention`(cron.daily), 운영 적용 근거는 BE-031.md 백업 절. Q1을 "확정 30일 (S15P31F104-230 develop 기준, 2026-10-29)"로. 정리 스크립트 언급과 색인 행은 지우고 `f104-backup-retention`을 넣음. 5-1 백업 문구는 웹·앱 고지 문구(BE-031)를 기준으로 함. 머리말에 BE-031.md를 탈퇴 데이터 기준 문서로 연결. Kafka·STT 캐시 등 다른 7일은 그대로 둠. 변경 이력 추가 | `docs/privacy/DATA_RETENTION_INVENTORY.md` |
| 4 | INF-007 백업 절을 30일·`f104-backup-retention`·BE-031 기준으로 다시 씀. 복원 절은 BE-031 "복원 뒤 다시 파기"를 주 절차로 가리킴. `backup-postgres.sh` 권고도 30일로 맞춤. F104 5절 백업 문장과 7절 남은 일을 30일·230으로 갱신. VERIFICATION의 prune 테스트 언급을 지우고 stub 75개, 운영 확인 칸(플래그 상태, 덤프 30일 정리)을 추가. 스펙 Spec Change Log에 "Q1 7일→30일(develop 230 정합), T9 철회" 한 줄을 넣고, Code Map·T9에 철회 표시를 함(파일명 grep 0건을 맞추려고 파일명은 지움) | `docs/INF-007_OPERATIONS.md`, `docs/ops/F104_CD_RECOVERY_STATUS.md`, `docs/review/BE-016_VERIFICATION.md`, `docs/review/spec-s15p31f104-55.md` |
| 5 | BE-031.md를 이번 MR 동작에 맞춰 최소 수정(아래 표) | `docs/requirements/BE-031.md` |

### BE-031.md 수정 내역(이번 MR 실제 동작과의 모순)

| 위치(수정 전) | 모순 | 수정 |
|---|---|---|
| 21행 계정 | "작성자를 '탈퇴한 회원'으로 표시"는 채팅·쪽지에 맞지 않음(실제는 `탈퇴회원#…`) | 게시글·댓글·아파트 리뷰는 "탈퇴한 회원", 채팅·쪽지는 `탈퇴회원#…` |
| "항상 지움" 표 | 신청 소개글 NULL이 빠짐 | 행 추가: `study_application.intro` 비움, 신청 행·상태는 남김 |
| 33행 절 제목 | "기본은 '탈퇴한 회원'으로 남김"은 채팅·쪽지·평가에 맞지 않음 | 게시글·댓글·리뷰는 "탈퇴한 회원", 채팅·쪽지는 `탈퇴회원#…`, 쓴 평가는 작성자 비노출 |
| 39행 게시글·댓글 | "소프트 삭제"만 적힘 | DB 본문도 비움, 게시글 제목 "삭제된 글"·본문 고정 문구, 댓글 빈 문자열, 이미 삭제된 글·댓글 포함 |
| 43행 아파트 리뷰 | 본문 처리가 빠짐 | 본문 NULL, 이미 삭제된 리뷰도 비우고 기존 삭제 사유 유지 |
| 55행 "내용 없는 작업·관계 행" | `study_application`은 소개글(내용)이 있었음 | "(소개글은 위처럼 비움)" |
| 127행 후속 | "`notification.actor_id` 인덱스 … 추가"가 할 일로 남아 있음 | 이번 MR이 부분 인덱스를 추가한다고 표시(번호는 병합 때 조정) |

## 검증

| 명령 | 결과 |
|---|---|
| `PYTHON=python bash infra/cd/ops/tests/stub_test.sh` | 75 passed, 0 failed(두 번 실행, 둘 다 통과) |
| `python -m unittest test_backup_restore_guards`(`infra/scripts/tests`) | 24 passed(develop 원본). pytest는 없어서 미실행 |
| `git diff origin/develop -- infra/scripts` | 비어 있음 |
| `grep -rn "prune-db-dumps" .`(`_workspace`·`.git`·`node_modules` 제외) | 0건 |
| `grep -rn "모든 백업에서 즉시" docs`(스펙 파일 제외) | 0건 |
| 인벤토리 백틱 경로 존재 확인 | 79개 모두 존재 |
| `bash -n` retentioncheck.sh, stub_test.sh | PASS |

## 꼭 확인할 것 (결정 필요)

1. **운영 파기 플래그는 이미 켜져 있다(BE-031.md "검증" 122행: 2026-10-28 `true`, `PURGE_ENABLE_RESULT=PASS`).** BE-016 문서는 10-27 확인 기준으로 "꺼져 있음, 켜기 전 승인·스위치"를 전제했다. 이번에는 사실만 바로잡았다.
   - 인벤토리 0절: 켜짐 기록을 반영했다.
   - F104 8-1-1: 머리말에 갱신 안내를 넣었다. 3단계는 승인 대상을 backfill로 바꿨고, 6단계는 "false 요구"를 값 기록으로 바꿨다. 7단계와 "켜는 단계"는 "꺼져 있을 때만"으로 한정했다.
   - VERIFICATION: 플래그 상태 칸을 추가했다.
   - 절차 자체를 다시 설계하지는 않았다.
   - 영향 1: 10-28 이후 BE-016 배포 전에 파기된 회원은 확장 전 규칙으로 처리된다. `COMPLETED_REPURGE_DECISION`이 `NEEDED`일 수 있다.
   - 영향 2: 이 경우 backfill SQL을 커밋하면 3명이 다음 정각에 바로 파기된다.
   - 담당자 확인이 필요하다. 운영에서 다시 확인하지는 않았다.
2. **Flyway 번호 충돌(backend 범위, 수정 안 함).** HEAD에는 `V83__add_member_purge_actor_index.sql`이 있다. 지금 로컬 `origin/develop`(`44f39c1`, 머지 뒤 더 진행됨)에는 `V83__create_field_photo_draft.sql`과 `V84__add_chatbot_message_photo_refs.sql`이 있다. 다시 머지하면 V83이 중복된다. 스펙 규칙(병합 직전 최고 번호 +1)대로 BE-016 인덱스를 V85 이상으로 옮겨야 한다. 그때 인벤토리·ERD·VERIFICATION·F104·retentioncheck 주석의 "V83" 표기도 함께 바꿔야 한다.
3. develop의 `7a21ecb`(S15P31F104-230)도 actor 알림·쪽지 삭제를 넣었다. HEAD에는 이미 머지돼 있다. 두 구현이 겹치지 않는지는 backend 쪽 확인 사항이다(이번에 보지 않음).

## 남은 이슈

- `backup-postgres.sh`가 만든 `BACKUP_DIR` 덤프는 `f104-backup-retention` 대상이 아니다. 문서에는 "30일, 손으로 정리"로 적었다.
- `retentioncheck`의 운영 실행은 여전히 NOT_VERIFIED다.
