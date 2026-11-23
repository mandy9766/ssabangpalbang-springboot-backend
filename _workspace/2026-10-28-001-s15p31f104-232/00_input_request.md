# 입력: S15P31F104-232 [BATCH-009] RAG 임베딩 원장·변경 대상 기록

- Jira: https://ssafy.atlassian.net/browse/S15P31F104-232 (상위 에픽 S15P31F104-156, 상태 진행 중, 댓글 없음)
- 브랜치: `feature/S15P31F104-232-rag-embedding-ledger` (develop 91b2f3a 기준)
- 진행 방식: RAG 자동 동기화 4개 태스크(232 → 233 → 234 → 235)를 이슈마다 스펙 → 승인 → 구현 순으로 진행하고,
  4개가 끝난 뒤 검증(qa-runner, contract-reviewer)을 한 번에 한다. 이번 실행은 232만 다룬다.
  브랜치는 Jira 단위이며 233은 232 브랜치 위에 쌓는다.

## Jira 232 원문

### 목적
배치로 아파트 데이터가 신규 생성되거나 실제 내용이 변경되면 임베딩 요청을 원장에 남겨 RAG 갱신 누락을 방지한다.

### 구현 범위
* 기존 적재 작업·결손 원장과 별도의 RAG 임베딩 원장을 설계하고 DB 마이그레이션을 작성한다.
* 대상 유형·ID·문서 버전, 처리 상태(PENDING/PROCESSING/DONE/FAILED), 시도 횟수, 다음 재시도 시각, 마지막 오류, 생성·갱신·완료 시각을 관리한다.
* 원본 데이터 변경과 임베딩 대기 기록을 동일 DB 트랜잭션으로 저장한다. 원본 롤백 시 대기 기록도 롤백한다.
* 실행 시각이나 updated_at만 바뀐 경우를 실제 문서 변경과 구분한다. 동일 대상·버전의 요청은 중복 생성하지 않는다.
* 후속 AI API·실행 작업이 사용할 대상 식별자와 버전 계약을 정의한다.

### 완료 조건
* 신규·실제 수정은 대기로 기록되고, 동일 데이터 재수집에는 불필요한 요청이 생기지 않는다.
* 데이터만 커밋되고 요청이 누락되는 경우와 요청만 남는 경우를 테스트한다.
* 적재 성공 여부와 임베딩 성공 여부를 독립적으로 확인할 수 있다.

### 범위
기존 Batch 에픽의 후속 작업이며 RAG 자동 동기화 4개 태스크 중 1번이다. 최신 실거래가 챗봇 DB 직접 조회 기능은 별도 범위다.

## 후속 태스크 요약(계약 설계 시 참고, 이번 구현 범위 아님)
- **233 [BATCH-010] RAG 증분 임베딩 API**: 대상 유형·ID·버전을 받는 내부 AI 색인 API. 정규화 문서 해시 + 임베딩 모델·문서 형식 버전 비교로 신규·변경만 임베딩, 기존 안정 문서 키(reindex_key)로 upsert, 늦게 온 이전 버전 요청이 최신을 덮어쓰지 않음, 성공·변경 없음·대상 없음·재시도 가능 오류 구분 반환, 내부 인증, 기존 리포트 색인 흐름 무영향. 실거래 원문·가격 임베딩 추가 금지.
- **234 [BATCH-011] 임베딩 작업 실행·실패 재시도**: 원장 대기·재시도 대상을 주기 조회해 AI API 호출. 다중 실행 시 한 실행기만 선점(처리 임대 시간·시도 식별자로 오래된 응답의 상태 덮어쓰기 방지), 성공·변경 없음은 완료, 실패는 원인·횟수·다음 재시도 시각 기록, 타임아웃·일시 장애 재시도 간격·상한, 상한 초과·영구 오류 구분, 임대 만료 후 복구, 공공데이터 적재 재실행 없음.
- **235 [BATCH-012] 통합 검증·운영 조회**: 신규/수정/동일 재실행 통합 시나리오, 장애 시나리오, 원장 상태별 건수 등 관리자/내부 조회 API, 운영 문서.

## 사용자 확정 결정 (2026-10-28, 추천안 승인)
1. **대상**: 아파트 문서(APARTMENT)만. 실거래는 챗봇이 DB를 직접 조회(ai/app/repositories/transaction_evidence_repository.py)하므로 임베딩하지 않는다. 리포트는 기존 완료 시 색인 흐름(ReportRagIndexListener)을 유지하고 이번 원장에 태우지 않는다. 단, 원장의 대상 유형 컬럼은 이후 REPORT 등을 받을 수 있게 둔다.
2. **버전**: 공공데이터(K-apt) API에는 버전 값이 없다. `apartment`에 우리 정수 버전(예: `rag_version`)을 두고, RAG 문서를 구성하는 7개 필드(name, address, district_name, dong_name, household_count, completion_year_month, parking_space_count — ai/app/rag/documents.py `normalize_apartment` 참조)가 실제로 바뀔 때만 +1 한다. 좌표·updated_at 등 문서와 무관한 변경은 올리지 않는다. 신규 단지는 버전 1로 기록한다.
3. **해시**: 정규화 문서 텍스트 해시는 AI(233)가 계산한다. BE는 문서 텍스트나 해시를 만들지 않는다(정규화 로직 Java/Python 중복 금지).
4. **원장 구조**: 대상(유형+ID)당 1행. 새 변경이 오면 같은 행의 요청 버전을 올리고 PENDING으로 되돌린다. 처리 중(PROCESSING)에 새 버전이 오면 요청 버전만 올려 두고, 처리 완료 시 "요청 버전 > 처리 완료 버전"이면 DONE이 아니라 PENDING으로 남긴다(이 완료 처리 규칙 자체는 234에서 구현하되 컬럼·계약은 232에서 정의).
5. **관리자 단지 수정**: 관리자가 7개 필드를 바꾸는 수정도 이번 범위에 포함해 원장에 기록한다(관리자 수정 기능이 실제로 해당 필드를 바꾸는지 코드로 확인 필요). 관리자 단지 삭제·병합 시 RAG 문서 정리는 별도 이슈(범위 밖).
6. 별도 이슈 후보(범위 밖, deferred): 삭제·병합 단지 RAG 문서 정리, 리포트 색인 실패 재시도 없음, 챗봇 "최근 N건 목록" 답변(현재 요약만).

## 코드 사전 조사(오케스트레이터 확인 사항)
- 아파트 배치 저장: `backend/src/main/java/com/ssafy/ssabangpalbang/batch/apartment/ApartmentSyncWriter.java` — 이미 inserted/updated/변경없음을 구분해 센다(401행 주석). 병합 대표·흡수 단지코드(AliasUpdate, S15P31F104-238) 경로도 있음.
- `apartment_rag_document`(V1, V15, V35): id, apartment_id, source_type, source_id, content, embedding vector(384), source_at, reindex_key UNIQUE, created_at. 해시·버전 컬럼 없음(233에서 추가 예정).
- AI 문서 정규화: `ai/app/rag/documents.py`, 전체 색인 CLI `ai/app/rag/index_public.py`, 리포트 내부 API `ai/app/api/rag_index.py`(`POST /internal/v1/rag/reports/{reportId}`).
- 기존 outbox/임대 패턴 참고: `fieldvisit/stt/service/SttDispatchOutboxScheduler.java`, `aiexecution/AiExecutionRecorder.java`.
- 최신 Flyway: V80 (V75 결번). 배치 결정 참고: `.claude/skills/ssbp-backend/references/batch-ingest.md`.
