# 계약·스펙 검토 (S15P31F104-160) — contract-reviewer 보고 요약 (오케스트레이터가 저장)

BLOCKER 0 / MAJOR 0 / MINOR 4. dedup_key·필수값·길이 결손·UPSERT SQL·chunk 내 중복 합치기·해제 처리·원장 카운터·AptTradeClient 예외화·GapReasonCode·비밀값 모두 스펙과 일치. Postgres 전용 동작은 한 번도 실행되지 않아 AC가 "확인불가(정적 충족)". 머지 전에 postgresTest 필수.

## MINOR
- m1 중복 합치기가 Chunk 단위라, 같은 키 쌍둥이가 Chunk 경계에 걸리면 재수집마다 updated가 생김(TransactionSyncWriter.java:102-109). Partition 단위로 합치거나 BATCH_INGEST 10.7에 한계 명시.
- m2 같은 Chunk에서 한 키가 저장과 결손으로 함께 나오면 PENDING 결손이 계속 남음(Writer.java:134-138). 우선순위 결정 기록.
- m3 롤백 테스트가 실제 롤백을 검증하지 못함(TransactionSyncWriterPostgresTest.java:248-270): FK 위반이 첫 UPSERT 문 안에 있어 후속 단계가 실행되지 않음. 문장을 둘로 나눠 두 번째에서 실패시키도록 보완.
- m4 스킬 참조 문서(.claude/skills/ssbp-backend/references/batch-ingest.md)가 160 이전 상태(git 미추적).

## 범위 밖
- 동시 실행·같은 runKey 재시작·고립 RUNNING은 162. @JobScope Processor는 SyncTaskExecutor(순차)에서만 안전, 비동기로 바꾸면 재확인.
- 159 m8 영향(스냅샷 생성 실패 → 거래 있는 파티션 UNKNOWN 실패), 옛 dataload-tx 장애 동작 변경(163에서 제거).

## 정적 점검(Postgres)
다중 VALUES 타입, 바인드 12,000개(<32,767), ON CONFLICT 대상, xmax 비교, COALESCE(CAST(? AS INTEGER)), setObject(LocalDate), @JobScope CGLIB 프록시 모두 실패 지점 없음.
