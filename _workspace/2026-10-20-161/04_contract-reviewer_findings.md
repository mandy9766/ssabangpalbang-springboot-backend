# 계약·스펙 검토 (S15P31F104-161) — contract-reviewer 보고 요약 (오케스트레이터가 저장)

BLOCKER 0 / MAJOR 1 / MINOR 4. Writer UPSERT 공용화 동작 불변, 잠금·원자성, afterId·재실패 불변 결정, 마지막 Step 구성, APARTMENT 제외, resolved_by CHECK, 금지 항목(외부 호출·세 번째 Job·REST·마이그레이션) 준수 확인. AC 8개 충족(코드·테스트 기준, 테스트는 직접 실행하지 않음).

## MAJOR
- M1 207 호출 계약 누락: 재처리 묶음이 REQUIRES_NEW라, 호출자가 아직 커밋하지 않은 수동 규칙은 스냅샷(새 커넥션)에서 보이지 않아 오류 없이 "해결 0건"으로 끝남(TransactionGapReprocessor.java:81-82, 143-145; BATCH_INGEST 11.1). 호출자가 같은 트랜잭션에서 ingest_gap 행을 잠갔다면 SKIP LOCKED로 조용히 건너뜀. 수정: Javadoc·11.1에 "호출자 트랜잭션 밖에서, 규칙을 커밋한 뒤 호출" 조건 명시 + (선택) 활성 트랜잭션이면 IllegalStateException 가드(Tasklet 경로는 ResourcelessTransactionManager라 영향 없음).

## MINOR
- m1 수집 Writer와 관리자 재처리가 동시에 돌면 잠금 순서 반대로 교착 가능(재처리: ingest_gap → apartment_transaction, Writer: apartment_transaction → ingest_gap). 문서 11.4 "그 쪽이 잠금을 기다린다"는 부정확. 정정 + 162/207에 "수집 Job 실행 중 재처리 차단" 이월.
- m2 BATCH_INGEST 4절 GAP_REPROCESS 설명이 실제와 다름(161은 task_type·task_id를 바꾸지 않음), ADMIN:n 설명에 "관리자 재처리" 추가.
- m3 오류 로그에 PSQLException 서버 Detail(Failing row ...)로 payload가 찍힐 수 있음(TransactionGapReprocessor.java:106-107). 예외 클래스·SQLState만 남기거나 문서 문구 수정.
- m4 160 테스트 이름 `…last_seen_at만_갱신된다`가 실제 단언보다 좁음.

## 범위 밖
- 스킬 참조 문서 batch-ingest.md 160·161 미반영(git 미추적).
- 스펙 Deferred 항목이 docs/deferred-work.md에 없음(오케스트레이터가 기록).
- 재처리 Step 실패 시 Job FAILED → 163 재실행 정책이 Step 이름으로 구분해야 불필요한 공공 API 재호출 방지.
- 매 실행 PENDING 결손 전체 UPDATE(retry_count) → 테이블 bloat·WAL을 164에서 측정.
