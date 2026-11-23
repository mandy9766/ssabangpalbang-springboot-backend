# 03 ai-dev 변경 기록 (S15P31F104-232, BATCH-009)

## 변경 파일

| 파일 | 변경 |
|---|---|
| `ai/tests/test_rag_embedding_contract.py` | 신규. 운영 코드(`ai/app/**`)는 바꾸지 않음 |

- 계약 변경: 없음(AI 쪽에서는 계약 파일을 만들거나 고치지 않았다. 계약 파일 2벌은 backend-dev 담당).
- 프롬프트 변경: 없음.

## Task / AC 대응

스펙 Task [ai] 세 항목과 AC 22를 다룬다.

| 스펙 항목 | 테스트 | 상태 |
|---|---|---|
| (1) `ApartmentRow` 필드(`id`, `updated_at` 제외, 순서 포함) == 계약 `documentFields` | `test_document_fields_match_apartment_row_in_order`(중복 없음도 확인) | 작성 완료. 계약 파일이 없어 지금은 실패 |
| (2) 7개 필드를 하나씩 바꾸면 `normalize_apartment` 결과가 바뀐다 | `test_changing_one_document_field_changes_document[7개]` | 통과 |
| (2) None→값도 바뀐다 | `test_none_to_value_changes_document[name 뺀 6개]` | 통과 |
| (2) 변경 값 매핑이 계약 목록을 정확히 덮는다 | `test_change_values_cover_contract_fields_exactly` | 작성 완료. 계약 파일이 없어 지금은 실패 |
| (2) 보조 | `test_change_values_cover_apartment_row_document_fields_exactly`, `test_nullable_document_fields_are_all_but_name`, `test_non_document_fields_do_not_change_document`(`id`·`updated_at`만 바꾸면 문서 불변) | 통과 |
| (3) 루트 정본과 backend 복사본 SHA-256 동일 | `test_backend_copy_is_byte_identical_to_canonical`(`test_chatbot_schema.py` 관례) | 작성 완료. 계약 파일이 없어 지금은 실패 |
| Contracts 형식 | `test_contract_metadata_matches_ai_source_type`(`contract`, `targetType == SourceType.APARTMENT`, `versionColumn`), `test_canonical_contract_is_utf8_lf_with_single_trailing_newline`(UTF-8, BOM 없음, LF, 끝 개행 1개) | 작성 완료. 계약 파일이 없어 지금은 실패 |

설계 메모: 정규화 동작 테스트(2)는 계약 파일을 읽지 않고 `ApartmentRow`에서 필드를 얻는다. 그래서 계약 파일이 없거나
깨져도 정규화 회귀는 따로 드러난다. 계약 파일과의 연결은 (1)과 "변경 값 매핑 == 계약 목록" 테스트가 맡는다.

## 실행 명령과 결과

환경: 시스템 Python 3.12에 pytest가 없었다. 프로젝트를 건드리지 않으려고 scratchpad에 venv를 만들고 `pytest`,
`pytest-asyncio`만 설치해 실행했다(`ai/requirements.txt` 전체는 설치하지 않음. 이 테스트는 `app.rag.documents`만 import하고, 이 모듈은 표준 라이브러리만 쓴다).

```
cd ai && <scratchpad venv>/python -m pytest tests/test_rag_embedding_contract.py -q -p no:cacheprovider
→ 5 failed, 16 passed
```

실패 5건은 모두 `contracts/batch-009/apartment_rag_fields.json`이 아직 없어서다(실행 시점에 루트·backend 사본 모두 없음, backend-dev 병렬 작업 중). 실패 메시지는 `canonical contract missing: ...`다.
- `test_contract_metadata_matches_ai_source_type`
- `test_document_fields_match_apartment_row_in_order`
- `test_change_values_cover_contract_fields_exactly`
- `test_canonical_contract_is_utf8_lf_with_single_trailing_newline`
- `test_backend_copy_is_byte_identical_to_canonical`

**이 결과는 통과가 아니다.** 계약 파일이 생긴 뒤 다시 실행해야 한다.

보조 확인(pytest 실행 아님): 스펙 Contracts 절 JSON을 그대로 scratchpad 파일 2개(LF, 끝 개행 1개)로 만들고 위 5개 함수의
경로 상수만 바꿔 직접 호출했다. 5개 모두 통과했다. 음성 확인도 했다. CRLF 파일이면 LF 검사와 SHA-256 검사가 실패하고,
`name`/`address` 순서를 바꾸면 순서 검사가 실패한다. 정식 검증은 실제 파일로 다시 돌린 pytest 결과를 기준으로 한다.

같이 돌린 기존 `tests/test_rag_documents.py`는 통과했다(위 첫 실행에서 함께 실행, 8 passed).

## 미해결

- 계약 파일 생성 뒤 재실행: `cd ai && python -m pytest tests/test_rag_embedding_contract.py -q` (21 passed 기대).
- 스펙 Verification의 `tests/test_rag_index_api.py`는 이번 범위(이 파일만)라 돌리지 않았다. 전체 검증 단계에서 돌린다.

## 다른 레이어 요청 (backend-dev)

- `contracts/batch-009/apartment_rag_fields.json`과 `backend/src/test/resources/contracts/batch-009/apartment_rag_fields.json`을
  스펙 Contracts 절 내용 그대로, **UTF-8(BOM 없음), LF, 끝 개행 정확히 1개**로 만들어 주세요. 이 AI 테스트가 이 형식과 두 파일의 바이트 동일을 검사합니다.
- 루트 `.gitattributes`가 `* text=auto eol=lf`라 저장소에는 LF로 들어갑니다. 다만 작업 트리 파일은 편집기 설정에 따라 CRLF일 수 있고, 이 테스트는 작업 트리 바이트를 읽으므로 로컬 파일도 LF로 써 주세요.
- `documentFields` 순서는 `ApartmentRow` 선언 순서(`name, address, district_name, dong_name, household_count, completion_year_month, parking_space_count`)와 같아야 합니다.
