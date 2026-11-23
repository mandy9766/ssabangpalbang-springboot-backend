---
name: ssbp-dev
description: 싸방팔방 기능 개발 하네스 오케스트레이터. 요청이나 Jira 이슈(S15P31F104-NNN)를 받아 스펙 작성 → 사용자 승인 → 레이어별(백엔드·프론트·AI) 병렬 구현 → 테스트·계약 교차 검증 → 수정 루프 → MR 설명 초안까지 진행한다. "S15P31F104-157 진행해줘", "이 기능 구현해줘", "스펙 짜고 구현까지", "하네스로 돌려줘" 같은 요청에 사용한다. 이전 실행의 "재실행", "수정", "보완", "리뷰 반영"도 이 스킬로 이어서 한다. 한 파일 오타 수정·질문 답변·코드 설명처럼 구현 파이프라인이 필요 없는 요청에는 쓰지 않는다.
---

# 싸방팔방 기능 개발 오케스트레이터

메인 세션이 오케스트레이터다. 각 단계는 `.claude/agents/`의 에이전트를 `Agent` 도구로 호출한다
(서브에이전트 위임 모드). 서로 독립인 호출은 한 메시지에 묶어 병렬로 보낸다.

| 에이전트 | 모델 | 역할 |
|---|---|---|
| `spec-planner` | opus | 요청 → 스펙 |
| `backend-dev` | opus | `backend/`, `docs/API.md`, `docs/ERD.md`, `docs/contracts/` |
| `frontend-dev` | opus | `frontend/` |
| `ai-dev` | opus | `ai/`, `contracts/`(+백엔드 사본) |
| `qa-runner` | sonnet | 테스트·정적 검사 실행(읽기 전용) |
| `contract-reviewer` | opus | 레이어 간 계약·스펙 교차 검토(읽기 전용) |

## 데이터 전달

모든 중간 산출물은 실행 폴더에 파일로 남긴다. 에이전트 반환 메시지는 요약만 받고 상세는 파일로 읽는다.

- 실행 폴더: `_workspace/{YYYY-MM-DD}-{NNN}-{slug}/` (NNN은 같은 날 순번, slug는 Jira 키 또는 영문 요약)
- 파일명: `{단계}_{에이전트}_{산출물}.md`
  - `00_input_request.md` — 요청 원문, Jira 내용, 사용자 추가 지시
  - `01_spec-planner_spec.md`
  - `03_{backend|frontend|ai}-dev_changes.md`
  - `04_qa-runner_report.md`, `04_contract-reviewer_findings.md`
  - `05_round{n}_*` — 수정 라운드 산출물
  - `06_orchestrator_summary.md`, `06_orchestrator_mr-description.md`
- 에이전트를 부를 때 프롬프트에 실행 폴더 절대경로와 읽어야 할 파일 경로를 반드시 넣는다
  (서브에이전트는 이 대화를 보지 못한다).

## Step 0. 상황 판별

1. `_workspace/`에서 같은 Jira 키·slug의 실행 폴더를 찾는다.
   - 없음 → **신규 실행**. 새 폴더를 만든다.
   - 있고 사용자가 "수정/보완/리뷰 반영/재실행"을 말함 → **후속 실행**. 그 폴더를 이어 쓰고,
     사용자가 지목한 단계부터 시작한다(예: 리뷰 반영 → Phase 5).
   - 있지만 다른 요청 → 기존 폴더를 건드리지 말고 새 순번으로 만든다.
2. `git status --porcelain`으로 작업 트리를 확인한다. 관련 없는 미커밋 변경이 많으면 사용자에게 알리고
   계속할지 묻는다(검증 단계에서 섞이기 때문).
3. 규모 판단: 한 레이어·파일 몇 개·계약 변화 없음이면 **경량 경로**를 쓴다:
   Phase 1~2를 생략하고 해당 dev 에이전트 1개 → qa-runner만 돌린다. 판단 근거를 사용자에게 한 줄로 알린다.

## Phase 1. 스펙 작성

1. Jira 키가 있으면 메인 세션이 Atlassian MCP로 이슈(요약, 설명, 하위 작업, 댓글)를 읽어
   `00_input_request.md`에 저장한다(서브에이전트는 MCP 접근이 없다). 조회 실패 시 사용자에게
   이슈 내용을 붙여 달라고 요청한다.
2. `spec-planner`를 호출한다. 프롬프트: 실행 폴더 경로, `00_input_request.md`, 오늘 날짜,
   `git rev-parse HEAD` 값.
3. 결과 `01_spec-planner_spec.md`를 읽고 Tasks 레이어 태그로 필요한 dev 에이전트를 정한다.

## Phase 2. 사용자 승인 (게이트)

스펙의 Intent, Boundaries(Always/Ask First/Never), Contracts, Tasks 요약을 사용자에게 보여 주고 승인받는다.
Ask First 질문이 있으면 이때 함께 묻는다. **승인 전에는 구현을 시작하지 않는다**: frozen 블록은
사람이 소유한 의도라서다.

- 승인 → 스펙을 `docs/review/spec-<slug>.md`로 복사하고 `status: 'approved'`.
- 수정 요청 → spec-planner를 피드백과 함께 다시 호출(같은 파일 갱신) 후 재확인.

## Phase 3. 구현 (팬아웃)

필요한 dev 에이전트를 **한 메시지에서 병렬로** 호출한다. 스펙에 계약이 확정돼 있으므로 순서 의존이 없다.
각 프롬프트에 포함할 것: 실행 폴더, 승인된 스펙 경로, 담당 Tasks(레이어 태그로 추린 목록),
"담당 경로 밖은 수정하지 말고 요청으로 남길 것".

예외: 스펙이 "백엔드 API 응답을 먼저 확정한 뒤 프론트"처럼 순서를 명시했거나 계약이 Ask First로 미정이면
순차로 돌린다.

결과 수집: 각 `03_*_changes.md`를 읽고 "다른 레이어 요청"이 있으면 해당 에이전트에 전달할지,
사용자에게 물을지 판단한다(계약을 바꾸는 요청이면 사용자에게 묻는다).

## Phase 4. 검증 (병렬)

`qa-runner`와 `contract-reviewer`를 한 메시지에서 병렬로 호출한다. 프롬프트에 실행 폴더와 changes 파일 목록.

## Phase 5. 수정 루프 (최대 2라운드)

1. 실패 테스트와 BLOCKER/MAJOR를 담당 에이전트별로 묶는다. MINOR와 "범위 밖"은 고치지 않고 보고서로 넘긴다.
2. 담당 dev 에이전트를 병렬로 다시 호출한다. 프롬프트: 고칠 항목 ID와 원문, 관련 04 파일 경로,
   "지적 항목만 수정". 산출물은 `05_round{n}_{agent}_changes.md`.
3. 바뀐 레이어만 Phase 4를 다시 돌린다(`05_round{n}_qa-runner_report.md` 등).
4. 2라운드 후에도 남은 항목은 고치지 않고 Phase 6 보고에 "미해결"로 넣는다. 같은 결함이 두 라운드
   연속 그대로면 그 즉시 멈추고 사용자에게 판단을 요청한다(스펙 문제일 가능성이 높다).

## Phase 6. 마무리

1. `06_orchestrator_summary.md`: 변경 파일, Task 완료 여부, AC 판정표, 테스트 결과, 미해결·미실행 항목.
2. `06_orchestrator_mr-description.md`: `.gitlab/merge_request_templates/Default.md`의 섹션 그대로
   채운다(Jira, 작업 요약, 주요 변경, 변경 범위 체크, 테스트 결과/미수행 사유).
3. 스펙 정본(`docs/review/spec-<slug>.md`)의 Tasks 체크, `status: 'done'`, Spec Change Log 갱신.
   Deferred 항목과 리뷰의 "범위 밖" 항목은 `docs/deferred-work.md` 형식으로 추가한다.
4. 사용자에게 요약을 보고한다: 무엇을 했는지, 테스트 결과(숫자), 미해결, MR 설명 파일 경로.
5. **커밋·푸시·MR 생성·Jira 상태 변경은 사용자가 요청할 때만** 한다.

## 에러 핸들링

- 에이전트 호출 실패나 빈 결과: 같은 프롬프트로 1회 재시도. 다시 실패하면 그 결과 없이 진행하고
  최종 보고에 누락으로 적는다. 구현 에이전트가 실패하면 그 레이어는 미완료로 둔다(메인이 대신 구현하지 않는다).
- 사용량 한도·인증·권한 거부는 재시도하지 않는다. 부분 산출물을 확인해 무엇이 빠졌는지 보고한다.
- 에이전트의 판단 공백을 추측으로 메우지 않는다. 직접 확인한 사실만 채운다.
- 에이전트 간 결론이 충돌하면(예: qa는 통과, reviewer는 BLOCKER) 둘 다 출처와 함께 남기고 근거를 직접 확인한다.
- 환경 문제(Docker, Python 패키지)로 검증을 못 하면 미실행으로 보고하고, 사용자가 환경을 준비하면
  Phase 4만 재실행할 수 있다고 안내한다.

## 테스트 시나리오

**정상 흐름:** "S15P31F104-157 진행해줘"
→ Step 0 신규, `_workspace/2026-10-20-001-s15p31f104-157/` 생성 → Jira 조회 저장 → spec-planner가
`references/batch-ingest.md` 결정을 반영한 스펙(V38 컬럼 추가, dedup_key, ingest_gap) 작성 →
사용자 승인 → backend-dev 단독 구현(레이어 태그가 backend뿐) → qa-runner(`./gradlew test` + `postgresTest`)와
contract-reviewer 병렬 → 지적 없음 → MR 설명 초안과 요약 보고.

**에러 흐름:** 리포트 화면에 필드 추가(백엔드+프론트)에서 qa는 통과했지만 contract-reviewer가 BLOCKER
"프론트 타입에 `| null` 누락, 백엔드는 null 반환" 보고 → Phase 5 라운드1에서 frontend-dev만 재호출 →
프론트만 재검증 → 해결. 만약 Docker가 꺼져 `postgresTest` 미실행이면 "미실행(환경)"으로 보고하고
통과로 쓰지 않는다.

**후속 흐름:** "157 리뷰 반영해줘" + 리뷰 코멘트 → Step 0에서 기존 폴더 발견 → 코멘트를
`05_round{n}_input_review.md`로 저장 → Phase 5부터 시작.
