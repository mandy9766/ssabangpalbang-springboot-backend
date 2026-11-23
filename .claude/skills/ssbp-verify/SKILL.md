---
name: ssbp-verify
description: 싸방팔방 변경분 검증 명령 매트릭스(backend gradlew, frontend typecheck/lint/node test, ai pytest, postgres·E2E 조건). "테스트 돌려줘", "검증해줘", "MR 올리기 전에 확인" 같은 요청이나 qa-runner 에이전트가 사용한다.
---

# 검증 명령 매트릭스

변경된 레이어만 돌린다. 좁은 범위(변경 관련 테스트) → 넓은 범위(레이어 기본 테스트) 순서.

## 변경 레이어 파악

```bash
git status --porcelain
git diff --stat HEAD
```

`backend/` → backend, `frontend/` → frontend, `ai/` → ai, `contracts/` → ai + backend 계약 테스트,
`backend/src/main/resources/db/migration/` → backend + postgres.

## backend (`cd backend`)

| 상황 | 명령 |
|---|---|
| 빠른 컴파일 | `./gradlew compileJava compileTestJava` |
| 도메인 테스트 | `./gradlew test --tests 'com.ssafy.ssabangpalbang.<domain>.*'` |
| 기본 전체 | `./gradlew test` (postgres, stt-kafka-e2e 태그 제외) |
| 마이그레이션·네이티브 쿼리·PostGIS 변경 | `./gradlew postgresTest` (Docker 필요) |
| AI 계약 픽스처 변경 | `./gradlew test --tests '*ContractFixtureTest'` |

실패 시 리포트: `backend/build/reports/tests/test/index.html`, 원인은
`backend/build/test-results/test/*.xml`에서 `<failure` 주변을 읽는다.

## frontend (`cd frontend`)

| 상황 | 명령 |
|---|---|
| 타입 | `npm run typecheck` |
| 린트 | `npm run lint` |
| 단위 테스트 | `npm run test` 또는 관련 `npm run test:<area>` |
| 새 `*.test.mjs` 추가 | `package.json`의 `test:*` 스크립트에 등록됐는지 먼저 확인(미등록이면 실행되지 않음) |
| 화면 확인 | 에뮬레이터가 떠 있으면 `run-ssabangpalbang-frontend` 스킬 절차로 스크린샷 |

## ai (`cd ai`)

| 상황 | 명령 |
|---|---|
| 관련 테스트 | `python -m pytest tests/test_<feature>*.py -q` |
| 전체 | `python -m pytest -q` |
| E2E(요청 시만) | `RUN_REPORT_KAFKA_E2E=1 python -m pytest tests/test_report_kafka_e2e.py -q` 등. Docker 필요 |

실제 LLM/GMS를 호출하는 평가 CLI는 사용자가 요청했을 때만 실행한다.

## 환경 문제 판정

다음은 코드 결함이 아니라 "미실행(환경)"으로 보고한다.
- Docker 데몬 없음(`Cannot connect to the Docker daemon`, Testcontainers `Could not find a valid Docker environment`)
- Python 모듈 없음(`ModuleNotFoundError`) — `pip install -r requirements.txt` 필요를 안내
- `node_modules` 없음 — `npm ci` 필요를 안내
- 네트워크 차단으로 Gradle 의존성 다운로드 실패

## 보고 원칙

- 통과/실패 수를 숫자로 적는다. 실행하지 않은 것은 "통과"로 쓰지 않는다.
- 실패는 테스트명 + 핵심 에러 몇 줄 + 담당 레이어.
- MR 템플릿(`.gitlab/merge_request_templates/Default.md`)의 "테스트 결과" 섹션에 바로 옮길 수 있게
  테스트 방법 / 환경 / 결과 / 미수행 항목·사유를 정리한다.
