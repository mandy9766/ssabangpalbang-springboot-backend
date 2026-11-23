# 05 round1 입력 — 사용자 결정 (2026-10-29, mandy9766)

백엔드 질문과 리뷰 결과에 대한 사용자 답:

1. **Q5 원장 없는 탈퇴 회원 backfill → 운영에서 사람이 SQL 1회 실행.** V83은 인덱스만 유지(CD 게이트 INSERT 차단). backfill SQL은 T10 파기 활성화 절차(F104_CD_RECOVERY_STATUS 8-1-1)의 단계로 넣는다: 스위치를 켜기 직전 백업 확보 → backfill SQL 실행 → retentioncheck로 `WITHDRAWN_MEMBERS_WITHOUT_LEDGER=0` 확인 → 스위치 켜기. 파기 기한이 이미 지나 첫 정각 실행에서 파기된다는 점을 명시.
2. **게시글 제목도 덮어쓰기.** deleteContents=true면 post.title도 고정 문구로 덮어쓴다(제약 확인 후). 이미 소프트 삭제된 글 포함.
3. **쪽지 발신자 표시 현행 유지.** 코드 변경 없음. 대신 고지 문구를 실제 동작에 맞춘다: "채팅·보낸 쪽지의 작성자는 익명화된 닉네임(탈퇴회원#…)으로 표시". API.md·웹 안내·Swagger·인벤토리 모두 같은 표현. 기존 채팅 고지 불일치도 함께 정정.
4. **MemberDataPurgeScheduler.purgeSafely에 DatabaseFailureLogging 적용.** eraseFiles 로그도 fileId·예외 클래스만 남기도록.

리뷰 지적 처리 방침: B1·M1~M4·m1~m5 전부 이번 라운드에서 수정. Comment*PostgresIntegrationTest 기존 실패, 앱 settings.tsx 문구, 웹 안내의 시작 위치 해시 누락은 범위 밖(보고만).
