# 입력: S15P31F104-233 [BATCH-010] RAG 증분 임베딩 API 구현

- Jira: https://ssafy.atlassian.net/browse/S15P31F104-233 (상위 에픽 S15P31F104-156, 상태 진행 중, 댓글 없음)
- 브랜치(예정): `feature/S15P31F104-233-rag-incremental-index` — 232 브랜치 위에 쌓는다. 232는 현재 구현 중(미커밋)이다.
- 진행 방식: 232 → 233 → 234 → 235를 이슈마다 스펙 → 승인 → 구현으로 진행하고, 4개가 끝난 뒤 검증을 한 번에 한다.

## Jira 233 원문

### 목적
원장에 기록된 신규·변경 대상만 임베딩하고, 동일 내용의 재요청에는 기존 벡터를 재사용한다.

### 구현 범위
* 대상 유형·ID·버전을 받는 내부 AI 색인 API와 요청·응답 계약을 구현한다.
* 정규화한 문서 내용의 해시와 임베딩 모델·문서 형식 버전을 비교해 신규·변경 문서만 임베딩한다.
* 기존 안정적인 문서 키를 사용해 upsert하고 동일 요청 반복에도 중복 문서가 생기지 않게 한다.
* 늦게 도착한 이전 버전 요청이 최신 문서·벡터를 덮어쓰지 않게 한다.
* 내용·해시·버전·벡터를 일관되게 저장하고 성공·변경 없음·대상 없음·재시도 가능 오류를 구분해 반환한다.
* 내부 인증을 적용하고 기존 리포트 색인·검색 흐름에 영향을 주지 않는다.

### 완료 조건
* 신규 문서는 추가되고 내용이 바뀐 문서는 갱신되며 동일 문서는 임베더를 호출하지 않는다.
* 재호출·이전 버전 요청·DB 저장 실패 시 중복 생성이나 최신 데이터 역행이 없다.
* 실제 저장 결과와 API 응답을 검증한다.

### 범위
RAG 자동 동기화 4개 태스크 중 2번이다. 현재 아파트 문서에 없는 실거래 원문·가격 임베딩을 암묵적으로 추가하지 않는다. 최신 실거래가 챗봇 DB 직접 조회는 별도 범위다.

## 선행 계약(232 승인 스펙 — 정본으로 따른다)
`docs/review/spec-rag-embedding-ledger.md` (status approved). 특히 Contracts의
- "AI 색인 요청 식별자·버전(233이 구현하고 234가 호출. 232에서 확정)" 절: 요청 `{targetType:"APARTMENT", targetId:int64, version:int32}`, AI는 현재 `apartment` 행으로 문서를 만들고 그때 읽은 `rag_version`을 돌려줌, 응답 최소 필드 `outcome`(INDEXED/UNCHANGED/TARGET_NOT_FOUND)·`indexedVersion`, 오류 분류(5xx·타임아웃·연결 실패 재시도 / 4xx 영구). 경로·인증은 233에서 정한다.
- 공유 계약 파일 `contracts/batch-009/apartment_rag_fields.json`(7개 문서 필드 정본).
- `apartment.rag_version`(V81, 232에서 추가).
232 구현 코드는 지금 작업 트리에서 진행 중이므로, 코드가 아니라 승인 스펙의 계약을 기준으로 설계한다.

## 사용자 확정 결정 (2026-10-28)
1. 대상은 APARTMENT만. 실거래 임베딩 금지, 리포트 색인 흐름(`POST /internal/v1/rag/reports/{reportId}`, ReportRagIndexListener) 무영향.
2. 버전은 BE의 `apartment.rag_version`(정수). AI는 이 버전으로 순서를 판단해 이전 버전 요청이 최신 문서를 덮지 못하게 한다.
3. 해시는 AI가 정규화 문서 텍스트로 계산해 임베딩 생략 여부를 판단한다(BE는 해시를 만들지 않는다). 해시 비교에는 임베딩 모델·문서 형식 버전도 포함(Jira).
4. 원장은 BE 쪽(232). AI는 원장을 읽거나 쓰지 않는다.
5. 관리자 단지 삭제·병합 시 RAG 문서 정리는 별도 이슈(범위 밖). 단 `TARGET_NOT_FOUND` 응답은 이번에 정의한다.

## 코드 사전 조사
- `ai/app/rag/documents.py`(ApartmentRow, normalize_apartment, build_apartment_document, reindex_key `APARTMENT:{id}`), `ai/app/rag/db.py`(upsert_batch: `ON CONFLICT (reindex_key) DO UPDATE`), `ai/app/rag/index_public.py`(전체 색인 CLI), `ai/app/rag/embedder.py`(get_shared_embedder), `ai/app/rag/config.py`(RagSettings, is_rag_enabled), `ai/app/api/rag_index.py`(리포트 내부 API 패턴, 503 RAG_DISABLED, 502 RAG_DB_FAILED).
- `apartment_rag_document`: id, apartment_id, source_type, source_id, content, embedding vector(384), source_at, reindex_key UNIQUE, created_at. 해시·버전·모델 컬럼 없음 → backend Flyway 추가 필요(232가 V81 사용, 233은 그다음 번호). CD 게이트 `infra/cd/flyway_history_gate.py`는 마이그레이션 DML·트리거·DROP을 막는다.
- 기존 내부 API 인증 방식이 있는지 확인 필요(백엔드 `RestReportRagIndexClient`, ai 쪽 내부 인증 의존성).
- 리포트 문서도 같은 테이블을 쓰므로 새 컬럼은 nullable 또는 기본값이 있어야 하고 리포트 색인·검색이 그대로여야 한다.
