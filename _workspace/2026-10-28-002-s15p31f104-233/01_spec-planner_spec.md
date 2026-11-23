---
title: 'RAG 아파트 문서 증분 색인 내부 API (BATCH-010)'
type: 'feature'
created: '2026-10-28'
status: 'draft'
baseline_commit: '91b2f3a72b17bd9f6fd909090aaab3fcc84c9fb3'
jira: 'S15P31F104-233'
context: ['docs/review/spec-rag-embedding-ledger.md', 'contracts/batch-009/apartment_rag_fields.json', 'ai/app/api/rag_index.py', 'ai/app/rag/db.py', 'ai/app/rag/documents.py', 'ai/app/rag/index_public.py', 'infra/cd/flyway_history_gate.py', 'docs/BATCH_INGEST.md', 'docs/ERD.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** 아파트 RAG 문서(`apartment_rag_document`, `reindex_key='APARTMENT:{id}'`)는 수동 CLI `python -m app.rag.index_public`만 만든다. CLI는 매번 전 대상을 임베딩하고, 저장 행에는 내용 해시·문서 버전·임베딩 모델·형식 버전이 없다. 그래서 바뀐 단지만 다시 임베딩할 수 없고, 같은 대상에 늦게 도착한 이전 요청이 최신 문서·벡터를 덮어도 막을 근거가 없다. 232가 만든 원장(`rag_embedding_ledger`)과 `apartment.rag_version`을 소비할 AI 쪽 입구도 아직 없다.

**Approach:** AI(FastAPI)에 대상 1건을 받는 내부 색인 API를 추가한다. AI는 현재 `apartment` 행과 `rag_version`을 읽어 정규화 문서를 만들고 SHA-256 해시를 계산한다. 저장 행의 해시·임베딩 모델·문서 형식 버전이 모두 같으면 임베더를 부르지 않는다. 다르면 1회 임베딩한다. 저장은 `reindex_key` 단일 행 UPSERT 한 문장이고, "저장된 `source_version` ≤ 이번 버전"일 때만 덮어쓴다. `apartment_rag_document`에 메타데이터 4개 컬럼을 추가형 DDL(V82)로 더한다. 요청·응답 계약은 232가 정한 것을 그대로 구현하고, 233은 경로·인증·오류 코드만 정한다.

**확정 결정(2026-10-28 사용자 확정, 재논의하지 않음):**
1. 대상은 `APARTMENT`만이다. 실거래 임베딩은 금지한다. 리포트 색인 흐름(`POST /internal/v1/rag/reports/{reportId}`, `ReportRagIndexListener`)에는 영향을 주지 않는다.
2. 버전은 BE의 `apartment.rag_version`(정수)이다. AI는 이 값으로 순서를 판단해 이전 버전 요청이 최신 문서를 덮지 못하게 한다.
3. 해시는 AI가 정규화 문서 텍스트로 계산해 임베딩을 생략할지 판단한다. BE는 해시를 만들지 않는다. 비교에는 임베딩 모델과 문서 형식 버전도 포함한다.
4. 원장은 BE 쪽(232)에 있다. AI는 원장을 읽지도 쓰지도 않는다.
5. 관리자 단지 삭제·병합 때의 RAG 문서 정리는 별도 이슈(범위 밖)다. 단, `TARGET_NOT_FOUND` 응답은 이번에 정의한다.

## Boundaries & Constraints

**Always:**
- **232 계약을 그대로 따른다:** 요청 `{targetType, targetId, version}`, 응답 최소 필드 `targetType`, `targetId`, `outcome`(`INDEXED`/`UNCHANGED`/`TARGET_NOT_FOUND`), `indexedVersion`. 문서는 요청 `version`의 내용이 아니라 **현재 `apartment` 행**으로 만든다. 저장·반환하는 버전은 그때 읽은 `apartment.rag_version`이다. 오류 분류는 HTTP 5xx·타임아웃·연결 실패가 재시도 가능, 4xx가 영구다.
- **문서 필드:** `normalize_apartment` / `build_apartment_document` 결과를 그대로 쓴다(`contracts/batch-009/apartment_rag_fields.json`의 7개 필드). 문서 내용·형식을 바꾸지 않는다.
- **해시:** `content_hash = sha256(content.encode("utf-8")).hexdigest()`(소문자 hex 64자). `content`는 DB에 저장하는 문자열이다(`passage: ` 접두사는 넣지 않는다).
- **임베딩 생략 조건:** 저장 행이 있고 `content_hash`, `embedding_model`, `doc_format_version`이 이번 값과 모두 같고 `embedding IS NOT NULL`이면 임베더를 호출하지 않는다. 하나라도 다르거나 메타데이터가 NULL(기존 행)이면 1회 임베딩한다.
- **모델 이름:** 비교·저장에는 `RagSettings.embedding_model`을 쓴다. 임베딩할 때 공유 임베더의 `model_name`이 이 값과 다르면 저장하지 않고 503 `RAG_EMBEDDING_FAILED`를 반환한다(`get_shared_embedder_for`는 처음 로드한 모델을 공유하므로 둘이 다를 수 있다).
- **형식 버전:** `ai/app/rag/documents.py`의 상수 `APARTMENT_DOC_FORMAT_VERSION = 1`. `normalize_apartment` 출력 규칙이나 임베딩 입력 구성(`PASSAGE_PREFIX`)이 바뀌면 +1 한다(상수 옆 주석으로 명시).
- **이전 버전 차단:** 저장은 단일 SQL 문 조건(`WHERE d.source_version IS NULL OR d.source_version <= EXCLUDED.source_version`)으로 한다. 같은 버전은 덮어쓸 수 있다(모델·형식 변경, 앱 밖 SQL 보정). 더 작은 버전은 덮어쓰지 않는다.
- **원자적 저장:** 내용·해시·버전·모델·형식·벡터·`source_at`은 한 문장으로 함께 바뀐다. 문장이나 commit이 실패하면 아무것도 바뀌지 않고 5xx를 반환한다.
- **동일 키:** 저장 키는 기존 `apartment_reindex_key(id)` = `APARTMENT:{id}`다. 대상당 행 1개를 유지한다.
- **트랜잭션 경계:** 읽기(아파트·저장 메타) 뒤 commit해 스냅샷을 닫고, 그다음 임베딩한다. 임베딩 중에는 DB 트랜잭션·잠금을 잡고 있지 않는다.
- **리포트 무영향:** `upsert_batch`, `_UPSERT_DOCUMENT`, `report_indexer.py`, `index_report.py`, `search.py`, `app/api/rag_index.py`는 바꾸지 않는다. 리포트 행의 새 컬럼은 NULL로 남는다.
- **마이그레이션:** `V82`, 추가형 DDL(`ALTER TABLE ... ADD COLUMN`(NULL 허용), `ADD CONSTRAINT`, `COMMENT ON`)만 쓴다. `flyway_history_gate.classify()` 결과가 빈 목록이어야 한다.
- 오류 응답 본문은 기존 리포트 API처럼 `{"detail": {"code": "...", "message": "..."}}`이다.

**Ask First:**
- **승인 필요 결정(Q1~Q5, 추천안 표시):**
  - **Q1 (내부 인증):** 지금 BE→AI 호출(챗봇·체크리스트·리포트 색인)에는 앱 인증이 없다. 운영 Compose에서 `ai`가 포트를 열지 않는 것(네트워크 격리)에만 기대고 있다. 반대 방향 AI→BE는 `Authorization: Bearer {REPORT_INTERNAL_TOKEN}`을 쓰고, BE `/internal/v1/batch/**`는 `BATCH_INTERNAL_TOKEN`을 쓴다(SHA-256 다이제스트 상수 시간 비교). 선택지:
    - (A, 추천) 새 공유 비밀 `RAG_INDEX_INTERNAL_TOKEN`을 둔다. 새 경로에만 `Authorization: Bearer` 검사를 붙인다(`hmac.compare_digest`로 SHA-256 다이제스트 비교). AI에 값이 비어 있으면 503 `RAG_INDEX_AUTH_NOT_CONFIGURED`(재시도 가능, 요청 처리 안 함). 헤더가 없거나 틀리면 401 `RAG_INDEX_UNAUTHORIZED`.
    - (B) 기존 `REPORT_INTERNAL_TOKEN`을 재사용한다. 두 컨테이너에 이미 있어 운영 설정이 줄지만, 한 비밀이 양방향 인증에 쓰여 용도가 섞인다.
    - (C) 앱 인증 없이 네트워크 격리만 쓴다. Jira "내부 인증을 적용한다"와 맞지 않는다.
    - 참고: 232 분류상 401은 영구 오류다. 그래서 BE 쪽 토큰이 틀리면 234가 선점한 행이 모두 FAILED가 될 수 있다. 이 위험은 234가 다룬다(Deferred).
  - **Q2 (요청 버전이 현재보다 클 때):** 232는 "항상 `apartment.rag_version ≥ version`"이라고 했다. 그런데 DB 복원이나 앱 밖 SQL로 이 불변식이 깨지면 문서를 저장해도 234가 계속 PENDING으로 되돌린다. 추천: 쓰기 없이 409 `RAG_VERSION_AHEAD`(영구 오류)를 반환한다. 대안: 현재 행으로 색인하고 읽은 버전을 반환한다(234가 무한 재요청할 수 있음).
  - **Q3 (이미 더 새 버전이 저장된 경우의 outcome):** 동시 요청이나 CLI가 더 높은 `source_version`을 먼저 저장했으면, 이번 요청은 쓰지 않고 `UNCHANGED`와 함께 저장된 버전(`indexedVersion` = 저장된 `source_version` > 이번에 읽은 버전)을 반환한다(추천). 232는 `UNCHANGED`를 "해시·모델·형식 동일해 생략"으로 적었다. 추천안은 그 의미를 "이번 요청이 벡터를 쓰지 않았고 저장 문서가 `indexedVersion` 이상"으로 넓힌다. 대안은 새 값 `SUPERSEDED`를 추가하는 것인데, 232 frozen 계약(outcome 3종)을 바꾸게 된다.
  - **Q4 (`index_public` CLI):** (A, 추천) CLI도 같은 4개 메타 컬럼을 채우고 같은 버전 조건으로 저장한다. 더 새 버전이 저장돼 있으면 덮지 않고 "건너뜀"으로 센다. 해시가 같아도 항상 임베딩한다(강제 재색인·보정 도구 성격 유지). (B) A에 더해 해시가 같으면 생략한다. (C) CLI를 바꾸지 않는다. 이 경우 CLI가 내용·벡터만 바꾸고 해시·버전은 옛 값으로 남아 "일관 저장"이 깨질 수 있다.
  - **Q5 (DB 제약·기존 행):** (A, 추천) 4개 컬럼은 NULL 허용이다. "4개 모두 NULL" 또는 "4개 모두 유효 + `embedding IS NOT NULL`"을 강제하는 CHECK 1개를 둔다. 기존 행(아파트·리포트)은 백필하지 않는다(게이트가 DML을 막는다). 메타가 NULL인 아파트 행은 첫 증분 요청 때 1회 재임베딩된다. (B) CHECK를 두지 않는다. 나중에 제약을 바꿀 때 `DROP CONSTRAINT`가 필요 없어지는 대신 불일치 행을 DB가 막지 못한다.
- **구현 중 멈출 상황:**
  - `V82`가 다른 브랜치·MR에서 이미 쓰였을 때(로컬 브랜치·원격 ref 전체에서 V81 이상은 작업 트리의 232 `V81`만 있음을 확인했다. 열린 MR ref는 확인하지 못함).
  - 232 최종 구현이 승인 스펙과 다를 때(`apartment.rag_version` 이름·타입, 계약 JSON, `ApartmentRow` 필드).
  - 운영 AI DB 계정(`AI_REPORT_DB_USER` = `RAG_DB_USER`)이 컬럼 단위 권한이라 새 컬럼 UPDATE나 `apartment.rag_version` SELECT가 막힐 때(저장소에 GRANT 정의가 없어 확인하지 못함).
  - 기존 리포트 RAG 테스트(`test_rag_index_api.py`, `test_rag_index_report.py`, `test_rag_search.py`, `test_rag_db_cleanup.py`)의 기대값을 바꿔야 할 때.
  - `normalize_apartment` 출력을 바꿔야 할 것 같을 때.

**Never:**
- 실거래 원문·가격, 리포트를 이 API로 색인하지 않는다. 문서에 7개 필드 밖의 값을 더하지 않는다.
- `rag_embedding_ledger`를 읽거나 쓰지 않는다.
- `ApartmentRow`, `RagDocument`에 필드를 추가하지 않는다(232 계약 테스트가 `ApartmentRow` 필드를 고정한다). `rag_version`은 별도 타입으로 들고 다닌다.
- `UNCHANGED`, `TARGET_NOT_FOUND`, 409, 401, 422, 503(설정·비활성) 경로에서 임베더를 호출하거나 임베딩 모델을 로드하지 않는다.
- `TARGET_NOT_FOUND`일 때 기존 문서를 지우지 않는다(정리는 별도 이슈).
- API 경로에서 DB 오류를 삼키지 않는다. `upsert_batch`의 SAVEPOINT 후 실패 건수만 세는 방식을 쓰지 않는다. 실패는 5xx로 드러낸다.
- 토큰 값, `Authorization` 헤더, 문서 내용, DB 예외 메시지(계정·행 값 포함 가능)를 로그·응답·픽스처에 넣지 않는다. 로그에는 예외 타입 이름, `targetId`, 버전, outcome만 남긴다.
- 마이그레이션에 DML(`UPDATE`·`INSERT`·`DELETE`), 트리거, `$` 본문, `DROP`, 타입 변경을 넣지 않는다. 기존 행을 백필하지 않는다.
- 기존 리포트 경로(`/internal/v1/rag/reports/{reportId}`)에 인증이나 동작 변경을 넣지 않는다.
- 234 범위(BE 클라이언트, 스케줄러, 선점·완료 처리, BE 쪽 토큰 설정)를 구현하지 않는다.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| 신규 문서 | 아파트 15, `rag_version=1`, 문서 행 없음. 요청 v1 | 임베더 1회(문서 1개). 행 INSERT: `content`, `embedding`, `content_hash`, `source_version=1`, `embedding_model`, `doc_format_version=1`. 200 `INDEXED`, `indexedVersion=1` | - |
| 동일 재호출 | 위 상태에서 같은 요청 반복 | 임베더 0회. 행 수 1, `content`·`embedding`·`content_hash` 불변. 200 `UNCHANGED`, `indexedVersion=1` | - |
| 내용 변경 | `name` 변경, `rag_version=2`, 저장 v1. 요청 v2 | 임베더 1회. 같은 행 UPDATE(`content`·해시·벡터·`source_version=2`). 행 수 1. 200 `INDEXED`, `indexedVersion=2` | - |
| 내용 되돌림 | A→B→A로 `rag_version=3`, 저장 v2(B). 요청 v3 | 해시가 저장값(B)과 달라 임베더 1회, 200 `INDEXED` v3 | - |
| 버전만 증가·내용 동일 | 저장 v1(해시 H), `rag_version=2`인데 정규화 결과 해시도 H(앱 밖 SQL 등) | 임베더 0회. `source_version=2`, `source_at` 갱신. 200 `UNCHANGED`, `indexedVersion=2` | - |
| 이전 버전 요청(정상) | `rag_version=3`, 저장 v3. 요청 v2(늦게 온 재시도) | 현재 행(v3)으로 해시 비교 → 임베더 0회, 200 `UNCHANGED`, `indexedVersion=3`. 문서 역행 없음 | - |
| 요청 버전이 현재보다 큼(Q2) | `rag_version=2`, 요청 v5 | 쓰기 없음, 임베더 0회 | 409 `RAG_VERSION_AHEAD`(영구) |
| 더 새 버전이 이미 저장(사전 확인, Q3) | 이번 읽기 `rag_version=2`, 저장 `source_version=3` | 쓰기 없음, 임베더 0회. 200 `UNCHANGED`, `indexedVersion=3` | - |
| 임베딩 중 더 새 버전이 저장됨(경합, Q3) | 읽기 v2 → 임베딩 중 다른 요청이 v3 저장 → 이번 UPSERT | 조건 불충족으로 0행. v3 행 그대로. 저장값 재조회 후 200 `UNCHANGED`, `indexedVersion=3`(임베더는 1회 호출됨) | 재조회에서 행이 없으면 503 `RAG_INDEX_CONFLICT` |
| 동시 동일 버전 | 같은 v2 요청 2건 동시 | 둘 다 성공(`<=` 허용). 최종 행 1개, 내용 v2. 응답은 각각 `INDEXED` 또는 `UNCHANGED`, 둘 다 `indexedVersion=2` | - |
| 모델 변경 | 저장 행 `embedding_model=M1`, 설정 M2, 같은 버전·해시 | 임베더 1회, 같은 버전으로 덮어씀, `embedding_model=M2`. 200 `INDEXED` | - |
| 형식 버전 변경 | 저장 `doc_format_version=1`, 상수 2 | 임베더 1회, 200 `INDEXED` | - |
| 기존 행(메타 NULL) | `index_public`이 233 전에 만든 행(메타 4개 NULL) | 임베더 1회, 메타 채움, 200 `INDEXED` | - |
| 대상 없음 | `apartment` 행 없음(삭제·흡수) | 쓰기·삭제 없음, 임베더 0회. 200 `TARGET_NOT_FOUND`, `indexedVersion=null` | - |
| 대상 유형 오류 | `targetType="REPORT"` 또는 기타 | 처리 안 함 | 422(FastAPI 검증, 영구) |
| 값 범위 오류 | `targetId<1`, `version<1`, `version>2147483647`, 필드 누락, 정수 아닌 값(문자열·불리언·실수) | 처리 안 함 | 422(영구) |
| 인증 없음·불일치(Q1-A) | `Authorization` 없음·`Bearer` 아님·토큰 다름 | 처리 안 함, DB 접속 없음 | 401 `RAG_INDEX_UNAUTHORIZED`(영구) |
| AI 토큰 미설정(Q1-A) | `RAG_INDEX_INTERNAL_TOKEN` 빈 값 | 처리 안 함 | 503 `RAG_INDEX_AUTH_NOT_CONFIGURED`(재시도) |
| RAG 비활성 | `RAG_ENABLED=false`(인증 통과 후) | 처리 안 함 | 503 `RAG_DISABLED`(재시도, 기존 코드) |
| 설정·DB 연결 실패 | `RagSettings.from_env()` 실패, 접속 실패, 읽기 실패 | 쓰기 없음 | 502 `RAG_DB_FAILED`(재시도, 기존 코드). 본문·로그에 DB 문구 없음 |
| DB 저장 실패 | UPSERT 문 예외 또는 commit 실패 | rollback. 행은 이전 상태 그대로(새 행 없음, 버전 역행 없음) | 502 `RAG_DB_FAILED`(재시도). 재호출하면 정상 저장, 행 수 1 |
| FK 위반 | 저장 직전 아파트 삭제 | rollback | 502 `RAG_DB_FAILED`. 다음 시도는 `TARGET_NOT_FOUND` |
| 임베딩 실패 | 모델 로드·인코딩 예외, 차원 불일치, 모델 이름 불일치 | 쓰기 없음 | 503 `RAG_EMBEDDING_FAILED`(재시도) |
| 예기치 않은 예외 | 그 밖의 예외 | 쓰기 없음 또는 rollback | 500(FastAPI 기본, 재시도) |
| 리포트 무영향 | 같은 아파트에 `REPORT:73:0` 행 있음 → 아파트 색인 | 리포트 행의 `content`·`embedding`·메타(NULL) 불변. 리포트 API 응답·검색 결과 불변 | - |
| CLI 전체 색인(Q4-A) | `index_public --all`, 저장 행 메타 NULL 또는 같은·낮은 버전 | 항상 임베딩. 4개 메타를 채워 저장 | 기존처럼 건별 실패는 `실패` 카운트, 종료 코드 1 |
| CLI·더 새 버전 저장 | CLI가 v2를 읽음, 저장 행 v3 | 덮지 않음, `건너뜀` +1 | 종료 코드는 실패가 없으면 0 |

</frozen-after-approval>

## Code Map

- `ai/app/api/rag_target_index.py` -- (신규) 라우터 `APIRouter(prefix="/internal/v1/rag", tags=["rag"])`, `POST /index`. 요청·응답 Pydantic 모델, 인증 의존성(Q1), 오류 매핑. 리포트 라우트(`rag_index.py`)와 파일을 나눠 리포트 경로를 건드리지 않는다.
- `ai/app/main.py` -- 86~90행 `include_router` 목록에 새 라우터를 추가한다.
- `ai/app/rag/config.py` -- `rag_index_internal_token() -> str`(`load_ai_env()` 뒤 `RAG_INDEX_INTERNAL_TOKEN`을 strip해 반환, 없으면 `""`). `is_rag_enabled`(19~22행) 옆에 둔다.
- `ai/app/rag/documents.py` -- `APARTMENT_DOC_FORMAT_VERSION = 1`(변경 규칙 주석 포함), `content_hash(content: str) -> str`, `@dataclass(frozen=True) ApartmentSnapshot(row: ApartmentRow, rag_version: int)`. `ApartmentRow`·`RagDocument`·`normalize_apartment`는 바꾸지 않는다.
- `ai/app/rag/db.py` -- (1) `_SELECT_APARTMENTS`(19~25행)에 `rag_version`을 마지막 열로 추가한다. `stream_apartment_batches`(144~152행)가 `list[ApartmentSnapshot]`을 내도록 바꾼다(`ApartmentRow(*row[:9])`, `int(row[9])`). (2) 신규 SQL·함수: `find_apartment_snapshot`, `find_apartment_document_meta`, `upsert_apartment_document`, `touch_unchanged_apartment_document`, `upsert_apartment_documents`(CLI용, 건별 SAVEPOINT 유지). `_UPSERT_DOCUMENT`와 `upsert_batch`(33~43행, 229~267행)는 리포트용으로 그대로 둔다.
- `ai/app/rag/apartment_indexer.py` -- (신규) `index_apartment(apartment_id, version, settings, embedder_provider) -> ApartmentIndexResult`. 결정 흐름은 Design Notes D1. 예외 `ApartmentRagDatabaseError`, `ApartmentRagEmbeddingError`, `ApartmentRagVersionAheadError`, `ApartmentRagConflictError`. 구조는 `report_indexer.py`(DB 예외를 감싸는 `_connect`/`_find` 헬퍼)를 따른다. 임베더는 필요할 때만 `embedder_provider()`로 가져온다(지연 로드).
- `ai/app/rag/index_public.py` -- (Q4-A) `run`(55~133행)이 `ApartmentSnapshot`을 받아 `upsert_apartment_documents(connection, snapshots, documents, vectors, model, format_version)`를 호출한다. 진행·완료 출력에 `건너뜀`을 추가한다(`신규 a, 갱신 b, 건너뜀 c, 실패 d`). dry-run 경로는 `snapshot.row`만 쓰고 동작은 그대로다.
- `ai/.env.example` -- `RAG_INDEX_INTERNAL_TOKEN=`과 주석("Backend와 같은 값, 실제 값 커밋 금지, 비면 233 API는 503")을 RAG 블록(126~138행)에 추가한다.
- `contracts/batch-010/rag_index_request.json`, `rag_index_response_indexed.json`, `rag_index_response_unchanged.json`, `rag_index_response_target_not_found.json`, `rag_index_error_version_ahead.json` -- (신규) 계약 픽스처(내용은 Contracts). UTF-8, LF, 끝 개행 1개.
- `backend/src/test/resources/contracts/batch-010/*.json` -- (신규) 위 5개의 바이트 동일 복사본(234 BE 클라이언트 테스트가 classpath로 읽는다. 232·ai-009 관례).
- `backend/src/main/resources/db/migration/V82__add_apartment_rag_document_index_meta.sql` -- (신규) Contracts DB 절.
- `backend/src/test/java/com/ssafy/ssabangpalbang/quality/Be033ErdV7ConstraintPostgresTest.java` -- `laterCheckFragments()`(723행~)에 `apartment_rag_document.ck_apartment_rag_document_index_meta`를 추가한다. 새 인덱스·UNIQUE·FK는 없다.
- `infra/docker-compose.local.yml`, `infra/docker-compose.prod.yml` -- `ai` 서비스 environment의 `REPORT_INTERNAL_TOKEN` 옆에 `RAG_INDEX_INTERNAL_TOKEN: ${RAG_INDEX_INTERNAL_TOKEN:-}`를 추가한다. `app` 서비스 쪽은 234가 추가한다.
- `infra/.env.example`, `infra/.env.prod.example` -- `RAG_INDEX_INTERNAL_TOKEN=` 키와 주석을 추가한다.
- `ai/tests/test_rag_target_index_api.py` -- (신규) Fake 저장소·임베더로 API 전 시나리오를 검사한다(Tasks).
- `ai/tests/test_rag_apartment_index_db.py` -- (신규) Fake cursor로 새 SQL의 조건절·파라미터를 검사한다(`test_rag_db_cleanup.py` 관례).
- `ai/tests/test_rag_index_public.py` -- (신규) CLI가 메타를 넘기고 건너뜀을 세는지 검사한다.
- `ai/tests/test_rag_apartment_index_postgres.py` -- (신규, opt-in) `RUN_RAG_INDEX_POSTGRES_E2E=1`일 때만 실제 PostgreSQL로 저장 결과와 경합을 검증한다(`test_report_input_repository_postgres.py` 관례).
- `ai/tests/test_rag_index_contract.py` -- (신규) 픽스처가 요청·응답 모델로 파싱되고 backend 복사본과 SHA-256이 같은지 확인한다(`test_chatbot_schema.py` 33행 관례).
- `docs/ERD.md` -- 232가 추가하는 `### V81 RAG 임베딩 원장` 뒤에 `### V82 RAG 문서 색인 메타데이터 (S15P31F104-233)`를 둔다.
- `docs/BATCH_INGEST.md` -- 232의 `## 17` 뒤에 `## 18. RAG 증분 색인 API (S15P31F104-233)`를 둔다(경로·인증·요청·응답·오류 표, 저장 규칙, 234가 볼 분류). 머리말 정본 목록에 V82를 추가한다.

변경하지 않는 것(확인함): `ai/app/api/rag_index.py`, `ai/app/rag/report_indexer.py`, `ai/app/rag/index_report.py`, `ai/app/rag/report_documents.py`, `ai/app/rag/search.py`(REPORT만 조회), `ai/app/rag/embedder.py`, `ReportRagIndexListener`·`RestReportRagIndexClient`, `ApartmentReferenceMover`(새 컬럼은 행과 함께 옮겨진다), `DemoSeedResetService`(APARTMENT 문서 보존, REPORT 문서 삭제 규칙 그대로), `rag_embedding_ledger` 관련 BE 코드.

## Contracts

### 내부 HTTP: `POST /internal/v1/rag/index` (AI FastAPI, 233 구현 · 234 호출)

**헤더(Q1-A 기준):** `Authorization: Bearer {RAG_INDEX_INTERNAL_TOKEN}`, `Content-Type: application/json`.

**요청 본문(232 확정, 변경 없음):**

| 필드 | 타입 | NULL | 검증 |
|---|---|---|---|
| `targetType` | string | N | `Literal["APARTMENT"]`. 그 밖의 값은 422 |
| `targetId` | integer(int64) | N | `strict`, `1 ≤ x ≤ 9223372036854775807` |
| `version` | integer(int32) | N | `strict`, `1 ≤ x ≤ 2147483647`. 234가 선점할 때 읽은 원장 `requested_version` |

알 수 없는 추가 필드는 무시한다(Pydantic 기본, 234가 필드를 더해도 깨지지 않게).

**응답 200(232 최소 필드 그대로, 추가 필드 없음):**

| 필드 | 타입 | NULL | 의미 |
|---|---|---|---|
| `targetType` | string | N | 요청 값 |
| `targetId` | int64 | N | 요청 값 |
| `outcome` | string | N | `INDEXED`: 이번 요청이 임베딩해 저장함. `UNCHANGED`: 이번 요청은 벡터를 쓰지 않았고 저장 문서가 `indexedVersion` 기준 최신임(해시·모델·형식 동일, 또는 Q3 더 새 버전 저장). `TARGET_NOT_FOUND`: `apartment` 행 없음 |
| `indexedVersion` | int32 | Y | 저장 문서의 `source_version`. `INDEXED`면 이번에 읽은 `apartment.rag_version`. `UNCHANGED`면 그 값 또는 더 큰 저장 버전. `TARGET_NOT_FOUND`면 null |

- 보장: outcome이 `INDEXED`/`UNCHANGED`이면 `indexedVersion ≥ 요청 version`이다(409 규칙과 "현재 행으로 색인" 규칙의 결과). 234는 232 상태 전이 표대로 현재 `requested_version`과 비교해 DONE/PENDING을 정한다.

**오류(본문 `{"detail": {"code", "message"}}`, 422는 FastAPI 기본 형식):**

| HTTP | code | 재시도(234) | 조건 |
|---|---|---|---|
| 401 | `RAG_INDEX_UNAUTHORIZED` | 영구 | 헤더 없음·형식 오류·토큰 불일치. 응답 헤더 `WWW-Authenticate: Bearer` |
| 409 | `RAG_VERSION_AHEAD` | 영구 | 요청 `version` > 현재 `apartment.rag_version`(Q2) |
| 422 | (FastAPI) | 영구 | 본문 검증 실패 |
| 500 | (FastAPI) | 재시도 | 예기치 않은 예외 |
| 502 | `RAG_DB_FAILED` | 재시도 | 설정·접속·조회·저장·commit 실패(기존 리포트 API와 같은 코드) |
| 503 | `RAG_DISABLED` | 재시도 | `RAG_ENABLED=false`(기존 코드) |
| 503 | `RAG_INDEX_AUTH_NOT_CONFIGURED` | 재시도 | AI의 `RAG_INDEX_INTERNAL_TOKEN`이 비어 있음 |
| 503 | `RAG_EMBEDDING_FAILED` | 재시도 | 모델 로드·인코딩 실패, 차원 불일치, 모델 이름 불일치 |
| 503 | `RAG_INDEX_CONFLICT` | 재시도 | 조건부 쓰기가 0행인데 재조회로 더 새 저장 버전을 확인하지 못함 |

검사 순서: 인증 → 본문 검증(FastAPI) → `RAG_ENABLED` → 설정 → DB 읽기 → 409 → 해시 비교 → (필요 시) 임베딩 → 저장.

### 공유 계약 픽스처 `contracts/batch-010/`(backend 복사본과 바이트 동일)

- `rag_index_request.json`: `{"targetType": "APARTMENT", "targetId": 15, "version": 3}`
- `rag_index_response_indexed.json`: `{"targetType": "APARTMENT", "targetId": 15, "outcome": "INDEXED", "indexedVersion": 3}`
- `rag_index_response_unchanged.json`: `{"targetType": "APARTMENT", "targetId": 15, "outcome": "UNCHANGED", "indexedVersion": 4}`
- `rag_index_response_target_not_found.json`: `{"targetType": "APARTMENT", "targetId": 15, "outcome": "TARGET_NOT_FOUND", "indexedVersion": null}`
- `rag_index_error_version_ahead.json`: `{"detail": {"code": "RAG_VERSION_AHEAD", "message": "Requested RAG version is newer than the source row"}}`

### DB: `V82__add_apartment_rag_document_index_meta.sql`

`apartment_rag_document`에 추가(모두 NULL 허용, 기본값 없음):

| 컬럼 | 타입 | 의미 / 누가 쓰나 |
|---|---|---|
| `content_hash` | `VARCHAR(64)` | `content`의 UTF-8 SHA-256 소문자 hex. 233 API·`index_public`이 쓴다 |
| `source_version` | `INTEGER` | 문서를 만들 때 읽은 원본 버전. `APARTMENT`는 `apartment.rag_version`. 이 값보다 작은 버전으로는 덮어쓰지 않는다 |
| `embedding_model` | `VARCHAR(200)` | 벡터를 만든 모델 이름(`RAG_EMBEDDING_MODEL`) |
| `doc_format_version` | `INTEGER` | 문서 정규화·임베딩 입력 형식 버전(`APARTMENT_DOC_FORMAT_VERSION`) |

제약(Q5-A):
```sql
ALTER TABLE apartment_rag_document
    ADD COLUMN content_hash VARCHAR(64),
    ADD COLUMN source_version INTEGER,
    ADD COLUMN embedding_model VARCHAR(200),
    ADD COLUMN doc_format_version INTEGER,
    ADD CONSTRAINT ck_apartment_rag_document_index_meta CHECK (
        (content_hash IS NULL AND source_version IS NULL
            AND embedding_model IS NULL AND doc_format_version IS NULL)
        OR (content_hash IS NOT NULL AND content_hash ~ '^[0-9a-f]{64}$'
            AND source_version IS NOT NULL AND source_version >= 1
            AND embedding_model IS NOT NULL AND length(embedding_model) > 0
            AND doc_format_version IS NOT NULL AND doc_format_version >= 1
            AND embedding IS NOT NULL)
    );
```
- 둘째 분기의 `IS NOT NULL`은 빼지 않는다(CHECK는 NULL 결과를 통과시키므로, 없으면 일부만 NULL인 행이 통과한다).
- 컬럼마다 `COMMENT ON COLUMN`(위 "의미" 열, 이슈 키 포함).
- 기존 행: 아파트·리포트 행 모두 4개 NULL(첫 분기 충족, 테이블 재작성 없음). 백필하지 않는다. 리포트 행은 계속 NULL이다(리포트 색인 SQL은 새 컬럼을 쓰지 않는다).
- 새 인덱스 없음(조회·충돌 키는 기존 UNIQUE `reindex_key`).
- 게이트: `ALTER TABLE` 동작 5개가 모두 `ADD COLUMN`/`ADD CONSTRAINT`라 `classify()` 결과는 `[]`다.

### 저장 SQL(`ai/app/rag/db.py`)

읽기:
```sql
-- find_apartment_snapshot
SELECT id, name, address, district_name, dong_name,
       household_count, completion_year_month, parking_space_count, updated_at,
       rag_version
FROM apartment WHERE id = %(id)s

-- find_apartment_document_meta
SELECT source_version, content_hash, embedding_model, doc_format_version,
       (embedding IS NOT NULL) AS has_embedding
FROM apartment_rag_document WHERE reindex_key = %(key)s
```

임베딩 후 저장(`upsert_apartment_document`, 반환: 저장된 `source_version` 또는 0행이면 `None`):
```sql
INSERT INTO apartment_rag_document AS d
    (apartment_id, source_type, source_id, content, embedding, source_at, reindex_key,
     content_hash, source_version, embedding_model, doc_format_version)
VALUES (%(apartment_id)s, 'APARTMENT', %(apartment_id)s, %(content)s, %(embedding)s,
        %(source_at)s, %(key)s, %(hash)s, %(version)s, %(model)s, %(format)s)
ON CONFLICT (reindex_key) DO UPDATE SET
    content = EXCLUDED.content,
    embedding = EXCLUDED.embedding,
    source_at = EXCLUDED.source_at,
    content_hash = EXCLUDED.content_hash,
    source_version = EXCLUDED.source_version,
    embedding_model = EXCLUDED.embedding_model,
    doc_format_version = EXCLUDED.doc_format_version
WHERE d.source_version IS NULL OR d.source_version <= EXCLUDED.source_version
RETURNING d.source_version
```
- `apartment_id`, `source_type`, `source_id`는 충돌 시 바꾸지 않는다(기존 `_UPSERT_DOCUMENT`와 같음).

해시 동일 시 버전만 올림(`touch_unchanged_apartment_document`, 반환: `source_version` 또는 `None`):
```sql
UPDATE apartment_rag_document
SET source_version = %(version)s, source_at = %(source_at)s
WHERE reindex_key = %(key)s
  AND content_hash = %(hash)s
  AND embedding_model = %(model)s
  AND doc_format_version = %(format)s
  AND embedding IS NOT NULL
  AND source_version <= %(version)s
RETURNING source_version
```

CLI용 `upsert_apartment_documents`: 위 UPSERT를 건별 SAVEPOINT로 실행한다(기존 `upsert_batch` 패턴). 반환 `(inserted, updated, skipped, failed)`. `RETURNING d.source_version, (xmax = 0) AS inserted`가 0행이면 `skipped`다.

### 환경 변수

- AI: `RAG_INDEX_INTERNAL_TOKEN`(Q1-A). 비밀값. `repr`·로그 금지. 운영 값은 `/run/secrets/ssabangpalbang.env`에 넣는다.
- BE(234): 같은 값을 받는 속성을 234가 정한다(예: `ssabangpalbang.rag.index.internal-token`).

### 레이어별 맞출 곳

- **ai-dev(233):** 위 API·SQL·CLI 변경·테스트·`.env.example`, 계약 픽스처 루트본.
- **backend-dev(233):** `V82` 마이그레이션, Be033 매니페스트, 계약 픽스처 backend 복사본. Java 운영 코드 변경 없음.
- **backend-dev(234, 참고):** 요청 헤더·본문, outcome 3종, `indexedVersion` 보장, 오류 표의 재시도 분류를 그대로 쓴다. 401을 행별 FAILED로 처리할지는 234가 정한다(Deferred).
- **infra:** `ai` 서비스 env 1줄씩, `.env*.example` 키.
- **frontend-dev:** 변경 없음. 공개 REST(`docs/API.md`) 변경 없음.

## Tasks & Acceptance

**Execution:**
- [ ] [backend] `backend/src/main/resources/db/migration/V82__add_apartment_rag_document_index_meta.sql` -- Contracts DB 절대로 작성한다. 작성 직전 V82 미사용을 다시 확인한다.
- [ ] [backend] `quality/Be033ErdV7ConstraintPostgresTest.java` -- `laterCheckFragments()`에 `apartment_rag_document.ck_apartment_rag_document_index_meta` → `List.of("content_hash", "source_version >= 1", "embedding_model", "doc_format_version >= 1", "embedding is not null")`(실제 `pg_get_constraintdef` 표기에 맞춰 조각을 조정).
- [ ] [backend] `backend/src/test/resources/contracts/batch-010/*.json` -- 루트 픽스처 5개를 바이트 그대로 복사한다.
- [ ] [ai] `ai/app/rag/documents.py` -- `APARTMENT_DOC_FORMAT_VERSION`, `content_hash`, `ApartmentSnapshot`.
- [ ] [ai] `ai/app/rag/config.py` -- `rag_index_internal_token()`.
- [ ] [ai] `ai/app/rag/db.py` -- `_SELECT_APARTMENTS`·`stream_apartment_batches` 변경, 신규 SQL·함수 5개(Contracts 저장 SQL).
- [ ] [ai] `ai/app/rag/apartment_indexer.py` -- 신규. Design Notes D1 흐름. 읽기 뒤 commit, 저장 뒤 commit, 예외 시 rollback·close.
- [ ] [ai] `ai/app/api/rag_target_index.py` -- 신규. 인증 의존성(`hmac.compare_digest(sha256(expected), sha256(candidate))`, `Bearer` 접두사는 대소문자 무시, 후보 strip, 빈 후보는 거절). Contracts 오류 표대로 매핑. 응답은 `response_model`. 로그는 `targetId`·`version`·outcome·예외 타입만.
- [ ] [ai] `ai/app/main.py` -- 라우터 등록.
- [ ] [ai] `ai/app/rag/index_public.py` -- Q4-A. 출력에 `건너뜀`.
- [ ] [ai] `ai/.env.example` -- 키 추가.
- [ ] [ai] `contracts/batch-010/*.json` -- 루트 픽스처 5개.
- [ ] [ai] `ai/tests/test_rag_target_index_api.py` -- AC 1~16, 18. Fake 저장소는 조건부 쓰기 의미(`<=`, 해시·모델·형식 비교)를 흉내 내고, Fake 임베더는 `encode_documents` 호출 횟수와 입력 개수를 센다. 임베더 팩토리 호출 횟수(모델 로드)도 센다.
- [ ] [ai] `ai/tests/test_rag_apartment_index_db.py` -- AC 19.
- [ ] [ai] `ai/tests/test_rag_index_public.py` -- AC 20.
- [ ] [ai] `ai/tests/test_rag_index_contract.py` -- AC 21.
- [ ] [ai] `ai/tests/test_rag_apartment_index_postgres.py` -- opt-in AC 22~25. `pytestmark = skipif(os.getenv("RUN_RAG_INDEX_POSTGRES_E2E") != "1")`. `RagSettings.from_env()`로 접속하고 Fake 임베더(384차원 고정 벡터)를 주입한다(모델 다운로드 없음). 픽스처 아파트는 `complex_code LIKE 'T233-%'`(필수 컬럼: `complex_code`, `name`, `longitude`, `latitude`)로 넣는다. `finally`에서 해당 `reindex_key` 문서 → 아파트 순으로 지운다.
- [ ] [infra] `infra/docker-compose.local.yml`, `infra/docker-compose.prod.yml`, `infra/.env.example`, `infra/.env.prod.example` -- `RAG_INDEX_INTERNAL_TOKEN`.
- [ ] [docs] `docs/ERD.md`, `docs/BATCH_INGEST.md` -- Code Map 설명대로.

**Acceptance Criteria:**
1. Given 아파트 15(`rag_version=1`), 문서 없음, when 올바른 토큰으로 `{"targetType":"APARTMENT","targetId":15,"version":1}`, then 200 `{"targetType":"APARTMENT","targetId":15,"outcome":"INDEXED","indexedVersion":1}`이고 임베더 `encode_documents` 1회(입력 1개)다. 저장 문서는 `content=normalize_apartment(row)`, `content_hash=sha256(content)`, `source_version=1`, `embedding_model=settings.embedding_model`, `doc_format_version=1`이다.
2. Given 1번 직후, when 같은 요청을 2번 더 보냄, then 둘 다 200 `UNCHANGED`, `indexedVersion=1`, 임베더 추가 호출 0회, 임베더 팩토리 추가 호출 0회, `APARTMENT:15` 행 수 1이다.
3. Given 1번 상태에서 `name` 변경·`rag_version=2`, when 요청 v2, then `INDEXED` v2, 임베더 1회, 저장 `content`에 새 이름이 있고 `content_hash`가 바뀌며 행 수 1이다.
4. Given 저장 v3(해시 H3), `rag_version=3`, when 요청 v2, then `UNCHANGED` v3, 임베더 0회, 저장 행 불변이다.
5. Given 저장 v1(해시 H), 아파트 `rag_version=2`인데 내용 동일, when 요청 v2, then `UNCHANGED` v2, 임베더 0회, 저장 `source_version=2`이고 `content`·`embedding`은 그대로다.
6. Given `rag_version=2`, when 요청 v5, then 409 `detail.code="RAG_VERSION_AHEAD"`, 임베더 0회, 저장 행 불변이다.
7. Given 저장 `source_version=3`, 이번 읽기 `rag_version=2`, when 요청 v2, then `UNCHANGED` `indexedVersion=3`, 임베더 0회, 행 불변이다.
8. Given 저장 v2, 이번 읽기 v2인데 해시가 다르고, 임베딩 도중 저장소가 v3으로 바뀜(Fake 임베더 콜백), when 요청 v2, then 저장 행은 v3 그대로이고 응답은 `UNCHANGED` `indexedVersion=3`이다(임베더 1회).
9. Given 저장 행 `embedding_model="old-model"`(그 밖에 동일), when 요청, then `INDEXED`, 임베더 1회, 저장 `embedding_model=settings.embedding_model`, `source_version` 동일하다. `APARTMENT_DOC_FORMAT_VERSION`을 2로 패치하면 같은 결과다.
10. Given 메타 4개 NULL인 기존 행, when 요청, then `INDEXED`, 메타 4개가 채워진다.
11. Given 아파트 없음, when 요청, then 200 `TARGET_NOT_FOUND`, `indexedVersion=null`, 임베더 0회, 기존 `APARTMENT:{id}` 문서가 있어도 지워지지 않는다.
12. Given `targetType="REPORT"`, `targetId=0`, `version=0`, `version=2147483648`, `version="3"`, `version=true`, `version` 누락, when 요청, then 각각 422, 임베더 0회, DB 접속 0회다.
13. Given 토큰 설정됨, when 헤더 없음·`Basic x`·`Bearer wrong`, then 401 `RAG_INDEX_UNAUTHORIZED`이고 DB 접속 0회, 응답 본문에 토큰 문자열이 없다. When 토큰 미설정, then 503 `RAG_INDEX_AUTH_NOT_CONFIGURED`이다.
14. Given 인증 통과·`RAG_ENABLED=false`, then 503 `RAG_DISABLED`이다.
15. Given UPSERT가 `RuntimeError('... user "rag_writer" ...')`를 던짐, when 요청, then 502 `RAG_DB_FAILED`, 본문에 `rag_writer`가 없고, 저장소에 새 행이 없다. 같은 요청을 다시 보내면(정상 저장소) `INDEXED`, 행 수 1이다. commit이 실패할 때도 502이고 저장소는 이전 상태다.
16. Given 임베더가 예외를 던지거나 `model_name`이 설정과 다름, when 요청, then 503 `RAG_EMBEDDING_FAILED`, 저장 쓰기 0회다.
17. Given 기존 리포트 테스트(`test_rag_index_api.py`, `test_rag_index_report.py`, `test_rag_search.py`, `test_rag_db_cleanup.py`, `test_rag_embedding_contract.py`), then 수정 없이 통과한다.
18. Given 같은 아파트에 REPORT 문서가 Fake 저장소에 있음, when 아파트 색인, then REPORT 문서 객체가 그대로이고 `POST /internal/v1/rag/reports/{id}`는 인증 헤더 없이 기존처럼 200이다.
19. Given Fake cursor, then `upsert_apartment_document` SQL에 `ON CONFLICT (reindex_key)`와 `d.source_version IS NULL OR d.source_version <= EXCLUDED.source_version`이 있고, 파라미터에 `hash`(64자 hex), `version`, `model`, `format`이 있다. `touch_unchanged_apartment_document` SQL에 `content_hash =`, `embedding_model =`, `doc_format_version =`, `source_version <=` 조건이 있다. `RETURNING`이 0행이면 `None`을 반환한다.
20. Given Fake 연결의 CLI 실행(스냅샷 2건, 그중 1건은 저장 버전이 더 큼), then 임베더는 2건 모두 인코딩하고, 저장 파라미터에 메타 4개가 있으며, 출력 완료 줄에 `건너뜀 1`이 있고 종료 코드는 0이다.
21. Given `contracts/batch-010/` 5개, then 요청 픽스처가 요청 모델로, 응답 3개가 응답 모델로 파싱되고, 오류 픽스처 `detail.code`가 `RAG_VERSION_AHEAD`이며, backend 복사본과 SHA-256이 같다.
22. (opt-in PG) Given V82가 적용된 로컬 DB와 픽스처 아파트(`T233-1`), when API로 AC 1→2→3 순서로 요청, then 실제 행은 `count(*)=1`, `source_version`이 1→1→2, `content_hash`가 `sha256(content)`와 같고, `embedding`이 NULL이 아니며, Fake 임베더 호출은 2회다.
23. (opt-in PG) Given 저장 v3 행(직접 SQL로 `source_version=3`, `content='v3'`), when 아파트 `rag_version=2`로 `upsert_apartment_document(version=2)`를 직접 호출, then 반환 `None`, 행은 `content='v3'`, `source_version=3` 그대로다.
24. (opt-in PG) Given 같은 대상 행, when 임베딩 콜백에서 다른 연결이 v3을 commit한 뒤 v2 저장 시도, then 응답 `UNCHANGED` 3, 행 v3 유지다.
25. (opt-in PG) Given `content_hash='x'` 또는 메타 일부만 채운 직접 INSERT/UPDATE, then SQLState 23514다. 같은 아파트의 REPORT 행(메타 NULL)은 아파트 색인 전후로 `content`·`embedding`이 같다.
26. Given V82 파일, when `flyway_history_gate.classify()`, then `[]`다.
27. Given `./gradlew postgresTest --tests '*Be033ErdV7Constraint*'`, then 통과한다(새 CHECK가 매니페스트와 일치).

## Spec Change Log

## Design Notes

**코드 확인 결과(요청 1~6):**

1. **경로·응답 일관성:** 기존 `ai/app/api/rag_index.py`는 `prefix="/internal/v1/rag"`, 경로 변수 `Path(ge=1)`(위반 시 422), 대상 없음은 200 + `skipReason="NOT_FOUND"`, `RAG_ENABLED` 꺼짐은 503 `RAG_DISABLED`, DB 실패는 502 `RAG_DB_FAILED`(예외 타입만 로그)다. 233도 같은 접두사, 대상 없음은 200 + outcome, 같은 두 코드를 쓴다. 232가 본문 기반 요청을 정했으므로 경로 변수 대신 `POST /internal/v1/rag/index` + JSON 본문을 쓴다. 파일은 따로 둔다(리포트 라우트 무변경).
2. **내부 인증 현황:** BE→AI 호출(`RestReportRagIndexClient`, `RestChatbotAiClient`, `RestChecklistAiClient`)에는 인증 헤더가 없다. FastAPI에도 인증 의존성이 없다. 운영 Compose의 `ai` 서비스에는 `ports`가 없고(`app`만 `127.0.0.1:8080`), 로컬은 `127.0.0.1:8000`으로 연다. Bearer 토큰 패턴은 AI→BE(`REPORT_INTERNAL_TOKEN`, `report_backend_http.py` 52행)와 BE `BatchInternalAuthenticationFilter`(SHA-256 다이제스트 + `MessageDigest.isEqual`, 빈 설정이면 전부 거절)에 있다. Q1-A는 이 패턴을 AI 쪽에 그대로 옮긴 것이다. 빈 설정을 401이 아닌 503으로 둔 이유는 232 분류에서 4xx가 영구라서다. 배포 설정 누락이 원장 FAILED로 굳지 않게 한다.
3. **스키마:** `apartment_rag_document`(V1 514행)는 `id, apartment_id FK, source_type, source_id, content, embedding vector(384)(V35), source_at, reindex_key UNIQUE, created_at`뿐이다. 최신 마이그레이션은 작업 트리의 232 `V81`이다. 모든 로컬·원격 ref에 V81 이상 파일이 없다 → `V82`. 게이트는 `ADD COLUMN`(NOT NULL이면 DEFAULT 필요)·`ADD CONSTRAINT`·`COMMENT ON`을 허용하고, `UPDATE`·`DROP`·`$` 본문을 막는다. 그래서 백필 없이 NULL 허용 컬럼으로 둔다. BE `ApartmentMergeServicePostgresTest` 553행이 메타 없이 문서를 INSERT한다. 첫 분기(모두 NULL)라 통과한다.
4. **버전·해시 규칙과 경합:** PostgreSQL `INSERT ... ON CONFLICT DO UPDATE ... WHERE`는 충돌 행을 잠그고, READ COMMITTED에서 최신 커밋 버전으로 WHERE를 다시 평가한다. 동시 INSERT도 두 번째 문장이 첫 번째 커밋을 기다린 뒤 충돌 경로로 간다. 그래서 "저장 버전 ≤ 이번 버전" 비교가 한 문장 안에서 원자적이다. `UPDATE ... WHERE source_version <= %s`도 같은 방식(EvalPlanQual)으로 재평가된다. `<`가 아니라 `<=`인 이유: 같은 버전에서 모델·형식이 바뀌었거나 앱 밖 SQL로 내용만 바뀐 경우(232 D1의 알려진 한계)를 다시 쓸 수 있어야 한다. 같은 버전의 두 요청은 같은 행을 읽었으므로 같은 내용을 쓴다(232: 같은 버전이면 7개 필드 값이 같다).
5. **`index_public`:** 지금은 `upsert_batch`로 `content/embedding/source_at`만 갱신한다. 그대로 두면 API가 쓴 해시·버전과 CLI가 쓴 내용이 어긋날 수 있다. 그래서 Q4-A로 메타를 함께 쓰게 한다. `upsert_batch`는 리포트 색인(`report_indexer.py` 124행, `index_report.py` 152행)도 쓰므로 바꾸지 않고, 아파트 전용 함수를 새로 둔다.
6. **테스트 관례:** `ai/pytest.ini`는 `asyncio_mode=auto`, `pythonpath=.`뿐이고 Testcontainers가 없다. 실제 PG가 필요한 테스트는 `RUN_*_POSTGRES_E2E=1` opt-in으로 건너뛴다(`test_report_input_repository_postgres.py`). 기본 실행은 `test_rag_index_api.py`처럼 `monkeypatch`로 `connect`·DB 함수·`RagEmbedder`를 Fake로 바꾼다. 조건부 SQL의 실제 의미(AC 22~25)는 opt-in으로만 증명된다. 그래서 MR 전 수동 실행을 Verification에 넣는다.

**D1. `index_apartment` 결정 흐름**
```
conn = connect(settings)                                  # 실패 → DatabaseError(502)
snap = find_apartment_snapshot(conn, id)                  # 실패 → 502
if snap is None: rollback; return TARGET_NOT_FOUND(None)
if version > snap.rag_version: rollback; raise VersionAhead(409)
doc  = build_apartment_document(snap.row); h = content_hash(doc.content)
meta = find_apartment_document_meta(conn, doc.reindex_key)
conn.commit()                                             # 읽기 스냅샷 종료
if meta and meta.source_version is not None and meta.source_version > snap.rag_version:
    return UNCHANGED(meta.source_version)                 # Q3, 임베더 0회
if meta and meta.matches(h, settings.embedding_model, FORMAT) and meta.has_embedding:
    v = touch_unchanged(..., version=snap.rag_version); conn.commit()
    if v is not None: return UNCHANGED(v)
    return _resolve_rejected(conn, snap)                  # 재조회: 저장 > 읽은 버전이면 UNCHANGED, 아니면 Conflict(503)
embedder = embedder_provider()                            # 실패 → EmbeddingError(503)
if embedder.model_name != settings.embedding_model: raise EmbeddingError
vector = embedder.encode_documents([doc.content], settings.embedding_batch_size)[0]
v = upsert_apartment_document(..., version=snap.rag_version); conn.commit()
if v is not None: return INDEXED(v)
return _resolve_rejected(conn, snap)
finally: conn.close()                                     # 예외 경로는 rollback 후 close
```

**D2. 해시를 모델·형식과 섞지 않고 따로 저장하는 이유.** 셋을 한 해시로 합치면 왜 재임베딩했는지 DB에서 알 수 없다. 235 운영 점검(모델 교체 뒤 남은 옛 모델 행 수 등)도 컬럼별 조회가 쉽다.

**D3. 기존 행을 백필하지 않는 이유(Q5-A).** 게이트가 DML을 막고, 해시는 AI만 계산한다(결정 3). 메타가 NULL인 행은 첫 요청에서 한 번 재임베딩된다. 232 Q2-A로 원장 백필이 없으므로, 그 요청은 7개 필드가 실제로 바뀐 단지에만 생긴다. 전량 정리가 필요하면 `index_public --all` 1회로 메타를 채운다.

**D4. 참고(범위 밖, 판단에 영향 없음).** 현재 챗봇 검색(`ai/app/rag/search.py`)은 `source_type='REPORT'` 문서만 조회한다. 아파트 기본 정보는 `SELECT_APARTMENT_PROFILE`로 `apartment`를 직접 읽는다. 따라서 `APARTMENT` RAG 문서를 읽는 운영 경로는 지금 없다(평가 스크립트 `chatbot_e2e_benchmark_v3.py`만 조인한다). 233은 Jira 범위대로 문서 최신성만 보장하고 검색 경로는 바꾸지 않는다.

**D5. 단일 AI 프로세스 가정.** 서로 다른 모델 설정을 가진 AI 프로세스 둘이 동시에 같은 버전을 쓰면 `<=` 규칙 때문에 마지막 쓰기가 이긴다. 운영 Compose의 `ai`는 1개이고 모델은 환경 변수 하나라 실제 위험은 없다고 본다.

## Verification

**Commands:**
- `cd ai && python -m pytest tests/test_rag_target_index_api.py tests/test_rag_apartment_index_db.py tests/test_rag_index_public.py tests/test_rag_index_contract.py -q` -- 통과.
- `cd ai && python -m pytest tests/test_rag_index_api.py tests/test_rag_index_report.py tests/test_rag_search.py tests/test_rag_db_cleanup.py tests/test_rag_documents.py tests/test_rag_reindex_key.py tests/test_rag_embedding_contract.py -q` -- 수정 없이 통과(리포트·232 무영향).
- `cd ai && python -m pytest -q` -- 전체 통과(opt-in은 skip).
- `cd ai && RUN_RAG_INDEX_POSTGRES_E2E=1 RAG_DB_HOST=127.0.0.1 RAG_DB_PORT=5432 RAG_DB_NAME=... RAG_DB_USER=... RAG_DB_PASSWORD=... python -m pytest tests/test_rag_apartment_index_postgres.py -q` -- 로컬 DB(`docs/LOCAL_DEVELOPMENT.md`, 백엔드 기동으로 V82 적용)에서 통과. MR 설명에 실행 결과를 남긴다.
- `python -c "import sys; sys.path.insert(0, 'infra/cd'); import flyway_history_gate as g; print(g.classify(open('backend/src/main/resources/db/migration/V82__add_apartment_rag_document_index_meta.sql', encoding='utf-8').read()))"`(저장소 루트) -- `[]`.
- `cd infra/cd && python -m pytest test_flyway_history_gate.py -q` -- 통과.
- `cd backend && ./gradlew postgresTest --tests '*Be033ErdV7Constraint*' --tests '*ApartmentMergeService*' --tests '*ApartmentReferenceCoverage*'` -- Docker 필요. 통과.

**Manual checks (if no CLI):**
- 로컬 Compose에서 `RAG_ENABLED=true`, `RAG_INDEX_INTERNAL_TOKEN=local-test`로 `ai`를 띄운다. 그다음 `curl -s -X POST http://127.0.0.1:8000/internal/v1/rag/index -H 'Authorization: Bearer local-test' -H 'Content-Type: application/json' -d '{"targetType":"APARTMENT","targetId":<id>,"version":1}'`를 두 번 실행한다. 첫 번째는 `INDEXED`, 두 번째는 `UNCHANGED`이고 `SELECT count(*), max(source_version) FROM apartment_rag_document WHERE reindex_key='APARTMENT:<id>'`가 `1, 1`이다.
- `python -m app.rag.index_public --apartment-ids <id>` 실행 뒤 같은 행의 메타 4개가 채워져 있다.
- 운영 반영 전: `/run/secrets/ssabangpalbang.env`에 `RAG_INDEX_INTERNAL_TOKEN`을 등록한다(234 BE와 같은 값). 운영 AI DB 계정이 `apartment_rag_document` 새 컬럼을 UPDATE하고 `apartment.rag_version`을 SELECT할 수 있는지 확인한다(테이블 단위 권한이면 자동 포함).
- 병합 직전 develop·열린 MR의 `db/migration` 최고 번호를 다시 확인한다(V82 충돌 없음).

## Deferred

- 234: 401(`RAG_INDEX_UNAUTHORIZED`)을 행별 FAILED로 처리하면 토큰 설정 오류 하나로 원장 전체가 FAILED가 될 수 있다. 실행 단위로 중단하거나 별도 코드로 기록하는 처리를 234에서 정한다.
- 234: BE 쪽 `RAG_INDEX_INTERNAL_TOKEN` 속성·`app` 서비스 env, 호출 타임아웃(임베딩 포함 응답 시간), `TARGET_NOT_FOUND` 원장 상태(232 추천: FAILED + `last_error_code='TARGET_NOT_FOUND'`).
- 삭제·병합(흡수)된 아파트의 `APARTMENT:{id}` 문서 정리(확정 결정 5). `ApartmentReferenceMover`가 흡수 단지 문서를 대표 `apartment_id`로 옮기므로, 대표 단지에 옛 `APARTMENT:{흡수id}` 문서가 남는다.
- 기존 BE→AI 호출(챗봇·체크리스트·리포트 색인)에는 앱 인증이 없다. 233은 새 경로에만 인증을 적용한다. 다른 경로로 넓히는 것은 별도 이슈다.
- 챗봇 검색에서 `APARTMENT` 문서를 쓸지(D4)는 별도 이슈다.
- 235: 운영 점검 SQL에 "메타 NULL인 APARTMENT 행 수", "`source_version < apartment.rag_version`인 행 수", "옛 `embedding_model` 행 수"를 추가한다.
