---
name: ssbp-contract-check
description: 싸방팔방 레이어 간 계약 검토 체크리스트 — REST(docs/API.md↔백엔드 DTO↔프론트 타입), Kafka 메시지(docs/contracts), AI 요청/응답(contracts/ai-0xx와 백엔드 사본), Flyway 스키마, 비밀값·로그 규칙. 변경분 리뷰, "계약 맞는지 봐줘", MR 전 교차 검증에 사용한다. contract-reviewer 에이전트가 읽는다.
---

# 계약 검토 체크리스트

변경분(`git diff`, `git diff --cached`, 새 파일은 `git status --porcelain`)에서 아래 항목 중 해당하는 것만 본다.
각 항목은 "어디와 어디를 대조하는가"로 적었다. 대조 대상 양쪽을 모두 Read로 확인한 뒤 판정한다.

## 1. REST API

| 대조 | 확인할 것 |
|---|---|
| 백엔드 DTO ↔ `docs/API.md` | 필드명, 타입, nullable, 성공 code, 에러 code·HTTP status가 문서와 같은가. 문서가 갱신됐는가 |
| 백엔드 DTO ↔ `frontend/src/features/*/api/types.ts` | 프론트 타입이 실제 응답과 같은가(필드 누락, `| null` 누락, enum 값 철자) |
| 백엔드 `ErrorCode` ↔ 프론트 분기 | 프론트가 `body.code`로 분기하는 값이 실제 존재하는가 |
| 쿼리 키 | 회원별 데이터에 `sessionVersion`이 들어갔는가, mutation 후 invalidate 대상이 맞는가 |

## 2. Kafka / 내부 HTTP

- 토픽명·key·페이로드가 `docs/contracts/report-requested-v1.md` 등 고정 계약과 같은가.
  v1 페이로드에 필드를 추가·삭제했다면 BLOCKER(새 버전이 필요).
- 백엔드 `application.yaml` 토픽 설정 ↔ AI `app/config.py` 기본 토픽이 같은가.
- 리포트 워커 HTTP(`docs/contracts/report-worker-backend-v1.md`): 쓰기 204, lease, 409 코드가 유지되는가.
- 컨슈머가 중복 전달에 멱등한가(같은 메시지 두 번 → 결과 한 번).

## 3. AI 계약 JSON

- `contracts/ai-0xx/*.json`을 고쳤으면 `backend/src/test/resources/contracts/` 사본도 같은 내용인가
  (불일치 시 Python SHA-256 테스트가 실패한다).
- Pydantic 스키마(`extra="forbid"`) ↔ 백엔드 요청 DTO: 백엔드가 보내는 필드가 AI 스키마에 다 있는가.
  하나라도 없으면 422로 깨진다.
- AI 도메인 실패는 502 + `{code, message}` 형태를 유지하는가(백엔드 fallback 전제).

## 4. DB / Flyway

- 기존 `V*.sql` 파일이 수정됐는가 → BLOCKER.
- 새 번호가 중복되거나 건너뛰지 않았는가(`ls backend/src/main/resources/db/migration`).
- 엔티티 매핑(컬럼명, 타입, nullable) ↔ 마이그레이션 DDL이 일치하는가(postgres 테스트는 `ddl-auto=validate`).
- 기존 행에 대해 안전한가: NOT NULL 추가 시 default/백필, 유니크 제약 추가 시 기존 중복 처리.
- `docs/ERD.md` 갱신이 필요한 변경인가.

## 5. 보안·비밀값

- 키·토큰·서비스 계정 경로가 코드, yaml, 테스트 픽스처, 로그 문자열에 들어갔는가 → BLOCKER.
- 로그에 Authorization, 내부 토큰, `processingToken`, 요청/응답 본문, STT/텍스트 원문이 남는가.
- 새 엔드포인트의 인증·권한(스터디 멤버 여부 등) 검사가 기존 유사 엔드포인트와 같은 수준인가.

## 6. 스펙 대조

- 스펙 `<frozen-after-approval>` 블록의 Always/Never를 어긴 곳이 있는가.
- I/O 매트릭스의 각 행이 코드에 구현되고 테스트됐는가.
- Acceptance Criteria 각각을 충족/미충족/확인불가로 판정한다(근거 파일:라인 또는 테스트명).
