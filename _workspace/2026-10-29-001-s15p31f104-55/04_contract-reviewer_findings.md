# 04 contract-reviewer 결과 (오케스트레이터가 반환 메시지를 옮겨 적음)

요약: BLOCKER 1, MAJOR 4, MINOR 5.

## BLOCKER
- **B1** 문서·운영 절차는 "V83이 원장 없는 탈퇴 회원 backfill"이라고 쓰지만 V83은 인덱스만 있음(`V83__add_member_purge_actor_index.sql:4-6`, CD 게이트 INSERT 차단 `infra/cd/flyway_history_gate.py:47-50`). 고칠 곳: 인벤토리 `:54`, `:112`, `:270`, `F104_CD_RECOVERY_STATUS.md:164`, `:173`(선행 조건 2 도달 불가), `INF-007_OPERATIONS.md:412`, `retentioncheck.sh:90` 주석.

## MAJOR
- **M1** 쪽지·채팅 발신자 고지 "탈퇴한 회원" ↔ 실제 `탈퇴회원#<12자>`(`NotificationService.java:226`, `Member.java:147`). 고지 위치: `API.md:3311`(같은 문서 `:3361`과 모순), `AccountDeletionPageController.java:50`, `MemberWithdrawalRequest.java:22`, 인벤토리 `:52`, `:110`, `:188`.
- **M2** "덤프 최대 7일"(`prune-db-dumps.sh:91-95`는 최신 1개 무기한 유지, timer 없음), "로그 30일"(실제 크기 기준 회전) 표현이 실제 동작보다 강함. 인벤토리 `:161`, `:173`, `:176`, 5-1 `:216`. 웹 안내 `AccountDeletionPageController.java:56`.
- **M3** ERD.md에 V83 인덱스 절 없음(V81·V82처럼 기록 필요).
- **M4** T11 `docs/review/BE-016_VERIFICATION.md` 없음.

## MINOR
- **m1** 인벤토리에 "이미 삭제된 글·댓글·리뷰 본문도 비움", "기존 deleted_reason 유지", 게시글 제목 처리 누락.
- **m2** 인벤토리 줄 번호가 5423209 기준이라 현재와 다름. 8절 색인에 새 파일(V83, SttAudioExpiryScheduler, SttAudioExpiryQueryRepository, DatabaseFailureLogging) 없음.
- **m3** `INF-007_OPERATIONS.md:406` "앱은 탈퇴 접수를 로그로 남기지 않는다"가 낡음 + 로그가 크기 회전으로 덤프보다 먼저 사라질 수 있다는 단서 필요.
- **m4** 인벤토리 4-1 `:141` DB 제약 위반 로그 마스킹 적용 범위 과장(두 처리기만).
- **m5** `retentioncheck.sh:147`, `:164` `sudo -n test` 권한 실패가 ABSENT로 처리됨.

## 범위 밖
- `MemberDataPurgeScheduler.purgeSafely`(64-74) 예외 전체 로그 → 행 값 노출 가능(사실 확인). `eraseFiles`(55-59)도 예외 객체 전달.
- 앱 `settings.tsx:870` 체크박스 문구(Deferred, 출시 순서 확인).
- 채팅 발신자 고지 불일치는 기존 문제.
- 웹 안내에 임장 시작 위치 해시 파기 누락(기존).
- 신고 기록 1년 정리 작업 없음(G9 Deferred).
- Comment*PostgresIntegrationTest 8건 기존 실패.

## 확인 결과
- `MemberWithdrawalRequest.java`는 `@Schema` description만 변경, REST 계약 변경 없음.
- V83 게이트 classify 문제 없음.
- 새 로그(탈퇴 접수 INFO, DatabaseFailureLogging, SttAudioExpiryScheduler, retentioncheck) 개인정보 없음.
- prune·retentioncheck·backup-postgres.sh 가드 준수.
- Q7~Q10 미정 유지, 과장 고지 문구 0건(M2 제외).
- AC: AC1·AC2·AC3(단위)·AC5 충족, AC4 두 처리기 충족, T4 backfill 미충족(B1), T11 미충족(M4).
