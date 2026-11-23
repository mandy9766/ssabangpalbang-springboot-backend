# 03 ai-dev changes — S15P31F104-55 (BE-016) T7

기준 스펙: `docs/review/spec-s15p31f104-55.md` T7, Design Notes C절 L1~L3.
브랜치 `feature/S15P31F104-55-data-retention`, 커밋하지 않음. **계약 변경 없음**(contracts JSON, 요청/응답, Kafka 메시지 그대로).

## 변경 파일

| 파일 | 내용 |
|---|---|
| `ai/app/main.py:31-46` | `logging.basicConfig`를 `configure_logging()`으로 묶고, basicConfig 직후 `httpx`·`httpcore` 로거를 `logging.WARNING`으로 고정(`:33` 대상 튜플, `:41-42` setLevel, `:46` 모듈 로드 시 호출). 두 로거에 직접 레벨을 주므로 `LOG_LEVEL=DEBUG`(루트 레벨)로는 내려가지 않는다. 테스트에서 부를 수 있게 함수로 뺐다. 기동 경로(`uvicorn app.main:app`)는 그대로 |
| `ai/app/services/chatbot_answer_service.py:294-295` | `"Chatbot web search query: %s", query` → `"Chatbot web search query length=%d", len(query)` |
| `ai/tests/test_logging_hygiene.py` (신규) | 아래 테스트 4개 |

## Task 완료 여부

- [x] T7 httpx·httpcore WARNING 고정 (L1 S3 서명 URL, L2 Kakao `?query=` 노출 경로 차단)
- [x] T7 챗봇 검색어 원문 로그 → 길이 (L3)
- [x] 같은 패턴 grep 확인 (아래)
- [x] 테스트 `test_httpx_logger_is_warning_or_higher`, `test_audio_download_does_not_log_signed_url`, `test_chatbot_web_query_is_not_logged` + 추가 `test_photo_download_does_not_log_signed_url`

## 같은 패턴 grep 결과 (`ai/app`, evaluation CLI 제외)

`logger.(info|warning|debug|error|exception)` 호출 전부를 인자까지 확인했다. 추가로 고칠 곳은 **없음**.

| 위치 | 판단 |
|---|---|
| `app/services/chatbot_answer_service.py:295` | 질문 파생 검색어 원문. **이번에 수정**(L3) |
| `app/providers/audio_store.py:70-76`, `app/providers/photo_store.py:74-78` | 자체 로그 없음. 서명 URL은 httpx INFO 로그로만 나갔음. main.py 고정으로 해결(L1) |
| `app/providers/web_search_provider.py:120-124, 141-146, 152-154` | collection명·상태코드·예외 클래스명만. `?query=`는 httpx INFO로만 나갔음. 고정으로 해결(L2) |
| `app/services/chatbot_answer_service.py:246-249` | `usedProfile` 필드명만(기존 테스트 `test_profile_signal_log_contains_only_valid_field_names`가 값 미노출 보장). 허용 |
| `app/services/chatbot_answer_service.py:353-356, 368` | 예외 클래스명만. 허용 |
| `app/api/chatbot.py:69-72, 156-162` | messageId·코드·예외 클래스명·status. 허용 |
| `app/providers/llm_provider.py:269-275` | `str(last_error)`지만 재시도 대상 오류 문구는 고정 문자열(timeout/invalid JSON/empty content/server error status=N)뿐. 프롬프트·응답 본문 없음. 허용 |
| `app/providers/llm_provider.py:105-121` | 응답 길이만. 허용 |
| `app/messaging/kafka_stt.py`, `kafka_photo_job.py`, `kafka_report.py`, `report_message_handler.py`, `report_dlt.py` | topic/partition/offset, sttId·jobId·reportId, 상태·코드. 허용. `kafka_photo_job.py:248` `key`는 `jobId:attemptNo` |
| `app/services/stt_segments.py:38-47` | 건수·바이트 수만(L15와 일치). 허용 |
| `app/services/report_*`, `app/adapters/*` | reportId·method·path·status·코드만. 허용 |
| `kafka_stt.py:100`, `kafka_photo_job.py:111` `logger.exception` | traceback 출력. 다운로드 실패는 `stt_service.py:165-176`, `photo_job_service.py:88-95`에서 코드로 변환되어 여기까지 오지 않음(httpx 예외 메시지의 URL이 traceback으로 나갈 경로 없음). 이번 범위에서 변경하지 않음 |
| 정확 좌표·JWT/Refresh/FCM 토큰 | `ai/app` 로그 인자에 없음 |

## 테스트

로컬에 ai용 가상환경이 없어 scratchpad에 venv를 새로 만들고 `ai/requirements.txt`에서 `sentence-transformers`, `faster-whisper`만 빼고 설치했다(둘 다 앱 코드에서 지연 import, 이번 테스트와 무관). Python 3.12.10. Docker ai 컨테이너는 건드리지 않음.

- `cd ai && python -m pytest -q tests/test_logging_hygiene.py tests/test_chatbot_search_rewrite.py tests/test_media_gateway_audio_store.py tests/test_media_gateway_photo_store.py` → **19 passed**
- 위 + `tests/test_web_search_provider.py` → **40 passed**
- 회귀 확인: main.py setLevel을 `pass`로, 검색어 로그를 원문 포함으로 일시 되돌리자 신규 4개 모두 FAILED. 원복 후 통과(원복 diff 확인함)
- `test_audio_download_does_not_log_signed_url`은 먼저 고정 없이 내려받아 httpx가 실제로 `X-Amz-Signature`를 찍는지 확인(대조)한 뒤, 고정 후 0건을 검사한다. 챗봇 테스트는 실제 `KakaoWebSearchProvider` + `httpx.MockTransport`로 돌려 L2(`query=`)와 L3(원문)를 함께 본다. 외부 API 호출 없음, 키는 가짜 문자열
- ai 전체 `python -m pytest -q` → **2 failed, 1030 passed, 13 skipped**
  - 실패 2건 `tests/test_report_evidence.py::test_feature_missing_participant_is_missing_evidence`, `::test_exception_tracebacks_do_not_leak_secrets`는 **변경 전 기준선에서도 같은 2건 실패**(기준선 2 failed, 1026 passed). 원인은 traceback에 `"P3"`가 없어야 한다는 단언인데, 로컬 체크아웃 경로 `...\S15P31F104\...`에 `P3`가 들어 있어서 걸린다. 경로 의존 문제로 이번 변경과 무관(컨테이너 `/app` 경로에서는 해당 없음). 손대지 않음

## 프롬프트 변경

없음.

## 다른 레이어 요청

- 없음. T11(검증 문서) 작성 시 C표 L1~L3 판정 근거로 위 테스트 이름과 `LOG_LEVEL=DEBUG` 컨테이너에서 STT 1건 후 `docker logs ai | grep -c X-Amz-Signature` = 0 확인을 쓰면 된다(컨테이너 재빌드 필요, 이번에 미실행).

## 남은 이슈

- 실제 ai 컨테이너(`LOG_LEVEL=DEBUG`)에서의 로그 0건 확인은 미실행(이미지 재빌드 필요, 지시상 컨테이너 미접촉). T11 범위.
- `test_report_evidence.py` 경로 의존 실패 2건은 별도 정리 필요(이번 범위 밖).
