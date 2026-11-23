# 라운드 2 입력: 오케스트레이터 검토 반영 (2026-10-21, 사용자 지시 "수정할 것 수정")

| ID | 지적 | 수정 | 담당 |
|---|---|---|---|
| R1 | Job 마지막 Step이 방금 같은 Job의 수집 Partition이 기록·재관측한 결손까지 거의 같은 스냅샷으로 다시 매칭 → 바뀐 것이 없어도 PENDING 결손 전부 retry_count+1·UPDATE(재적재 후 약 3만 건/실행). retry_count 의미가 흐려지고 bloat | 자동 재처리(Tasklet)는 "이번 JobExecution의 transaction_ingest_task가 기록한 결손"을 대상에서 뺀다: `NOT (task_type='TRANSACTION_INGEST' AND task_id IN (SELECT id FROM transaction_ingest_task WHERE job_execution_id = ?))`. upsertPending이 재관측 시 task_id를 갱신하므로 시계 비교 없이 정확하다. 관리자 호출(207)은 제외 없음(기존 동작). 실행 중 추가된 규칙은 다음 실행에서 반영된다는 한계를 문서화 | backend-dev |

제약: 160 후속 작업 세션이 docs/BATCH_INGEST.md, docs/API.md, docs/deferred-work.md, TransactionSyncWriter, TradeItemReader, TradeDuplicateResolver, TransactionSyncWriterPostgresTest, TransactionSyncJobPostgresTest, TradeItemReaderTest를 수정 중이다. 1단계에서는 이 파일들을 건드리지 않고 gradle도 실행하지 않는다. 문서(11절)·JobPostgresTest 조정·테스트 실행은 그 세션이 끝난 뒤 2단계에서 한다.
