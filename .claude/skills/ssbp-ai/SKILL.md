---
name: ssbp-ai
description: 싸방팔방 AI 서버(Python FastAPI, Pydantic v2, aiokafka 워커, RAG/pgvector, Whisper STT, GMS Gemini 등 LLM provider) 코드 작성 규칙. 체크리스트·리포트·챗봇·STT 기능, 프롬프트, contracts JSON, pytest를 이 프로젝트 방식으로 맞출 때 사용한다. ai-dev 에이전트가 구현 전에 읽는다.
---

# 싸방팔방 AI 서버 규칙

## 구조 (`ai/app/`)

| 패키지 | 역할 |
|---|---|
| `api/` | 라우터. `APIRouter(prefix="/internal/v1/<feature>")`. `main.py`에서 `include_router` |
| `schemas/` | Pydantic v2 요청/응답 모델, `model_config = ConfigDict(extra="forbid")`, camelCase 필드 |
| `services/` | 비즈니스 로직(체크리스트, 챗봇 답변, 리포트 생성·근거·워커, STT, 입력 정규화) |
| `adapters/` | Spring 백엔드로 가는 HTTP 클라이언트 |
| `messaging/` | aiokafka 런타임, 멱등성, DLT 정책 |
| `providers/` | LLM·STT·웹검색·오디오 저장소 |
| `prompts/` | 한국어 프롬프트 모듈: `SYSTEM_PROMPT = """..."""` + `build_user_prompt(...)` |
| `rag/` | pgvector + sentence-transformers 색인·검색 |
| `evaluation/` | 오프라인/라이브 모델 벤치마크 CLI |

- 설정은 `app/config.py`의 `load_ai_env()`: `ai/.env.local` → `ai/.env`, 프로세스 환경변수가 우선.
- STT·리포트 워커는 `STT_ENABLED`, `REPORT_WORKER_ENABLED`가 true일 때만 lifespan에서 기동한다(기본 false).

## LLM 호출

- `create_llm_provider(response_schema, purpose=...)`(`app/providers/llm_provider.py`)만 쓴다.
  `{PURPOSE}_AI_PROVIDER` → `AI_PROVIDER`(기본 `gms-gemini`) 순으로 선택된다. 공급자 SDK를 직접 부르지 않는다.
- 도메인 실패는 `HTTPException(502, detail={"code", "message"})`. 백엔드는 5xx를 AI 실패로 보고 fallback한다.
  이 계약을 바꾸지 않는다.
- 프롬프트 출력은 JSON 스키마를 프롬프트 안에 명시하고 응답 스키마로 검증한다.

## Kafka 워커

- `enable_auto_commit=False`, `max_poll_records=1`, 레코드별 수동 커밋(`CommitDecision`).
- 중복 전달을 전제로 멱등하게 처리한다(`docs/contracts/report-requested-v1.md`).
- 기본 토픽: `field-visit.report.request.v1`, `field-visit.stt.request.v1`, `field-visit.stt.result.v1`,
  `field-visit.stt.request.dlq.v1`. 리포트 DLT 토픽은 요청 토픽과 달라야 한다.

## 계약 (contracts)

- 정본: 저장소 루트 `contracts/ai-0xx/*.json`.
- **백엔드 사본** `backend/src/test/resources/contracts/{ai-002,ai-009}`가 있고, Python 테스트가 SHA-256으로
  두 사본이 같은지 확인한다. 픽스처를 고치면 **두 사본을 함께** 고친다(이 사본 갱신은 ai-dev 담당으로 허용).
- 리포트 입력 정규화는 `docs/AI_REPORT_INPUT_CONTRACT.md`(schemaVersion 1). 깨지는 변경은 새 schemaVersion.
- 리포트 워커↔백엔드 HTTP는 `docs/contracts/report-worker-backend-v1.md`(쓰기 204, lease, 409 코드).

## 테스트

- `ai/tests/test_*.py` 평면 구조, `asyncio_mode = auto`, 픽스처는 `tests/fixtures/`, 헬퍼는 `tests/support/`.
- LLM은 `FakeLlmProvider` 또는 `httpx.MockTransport`로 대체, 환경은 `monkeypatch.setenv`.
- E2E는 환경 플래그가 있을 때만 돈다(`RUN_REPORT_BACKEND_E2E`, `RUN_REPORT_KAFKA_E2E`,
  `RUN_STT_KAFKA_E2E`, `RUN_REPORT_INPUT_POSTGRES_E2E` = `1`). 새 E2E도 같은 방식으로 skip 처리한다.
- 실제 GMS 호출은 `python -m app.evaluation.<benchmark> --env-file ../infra/.env.local` CLI로만,
  사용자가 요청했을 때만 실행한다(`docs/MODEL_EVALUATION.md`).
- 실행: `cd ai && python -m pytest -q` 또는 `python -m pytest tests/test_x.py -q`.

## 비밀값·로그

- 키·토큰은 env 파일로만 주입한다. 코드·픽스처·명령 인자에 넣지 않는다.
- 로그에 Authorization 헤더, 내부 토큰, `processingToken`, 요청/응답 본문, TEXT/STT 원문, traceback을 남기지 않는다.
