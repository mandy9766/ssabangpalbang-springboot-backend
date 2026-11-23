---
name: ssbp-spec
description: 싸방팔방 구현 스펙 문서 형식(frozen Intent, Boundaries Always/Ask First/Never, I/O 매트릭스, Code Map, Tasks & Acceptance, Verification)과 작성 규칙. 기능·버그·Jira 이슈를 구현 전에 스펙으로 정리하거나 기존 docs/review/spec-*.md를 갱신할 때 사용한다. spec-planner 에이전트가 읽는다.
---

# 싸방팔방 스펙 형식

기존 스펙 `docs/review/spec-field-visit-walking-route.md`, `docs/review/spec-generation-spinner-progress.md`와
같은 형식을 쓴다. 형식이 헷갈리면 이 두 파일을 직접 읽는다.

## 왜 이 형식인가

- `<frozen-after-approval>` 블록(Intent, 경계, I/O 매트릭스)은 **사람이 승인한 의도**다. 구현 중 막혀도
  에이전트가 이 블록을 바꿔서 문제를 "해결"하지 못하게 한다. 바꾸려면 사용자와 재협상한다.
- Code Map과 Tasks는 구현자가 탐색 없이 바로 손댈 곳을 알게 한다.
- I/O 매트릭스의 Error Handling 열과 Acceptance가 리뷰어(contract-reviewer)의 판정 기준이 된다.

## 템플릿

````markdown
---
title: '<한국어 한 줄 제목>'
type: 'feature' | 'bugfix' | 'refactor' | 'chore'
created: 'YYYY-MM-DD'
status: 'draft'            # draft → approved → in-progress → done
baseline_commit: '<git rev-parse HEAD>'
jira: '<S15P31F104-NNN 또는 생략>'
context: ['<관련 문서 경로>']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** 지금 무엇이 어떻게 잘못/부족한가 (2~3문장, 사용자·데이터 관점)

**Approach:** 무엇을 바꿔서 해결하는가 (2~3문장)

## Boundaries & Constraints

**Always:** 반드시 지킬 규칙(계약 값, 유지할 기존 동작, 사용할 설정)

**Ask First:** 구현 중 이런 상황이면 멈추고 사용자에게 묻는다

**Never:** 하면 안 되는 것(fallback 금지, 로그 금지 항목 등)

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|

</frozen-after-approval>

## Code Map

- `경로` -- 이 파일에서 무엇을 바꾸는가 (신규 파일은 "(신규)")

## Contracts

변경되는 계약만 적는다. 없으면 "변경 없음".
- REST: `METHOD /api/v1/...` 요청/응답 필드(이름·타입·nullable), 성공/에러 코드
- Kafka/내부 HTTP: 토픽 또는 경로, 페이로드, 버전
- DB: `V{n}__...sql` — 추가/변경 컬럼, 기존 행 처리
- 레이어별 맞출 곳: backend-dev / frontend-dev / ai-dev 각각

## Tasks & Acceptance

**Execution:**
- [ ] [backend] `경로` -- 할 일
- [ ] [frontend] `경로` -- 할 일
- [ ] [ai] `경로` -- 할 일

**Acceptance Criteria:**
- Given ..., when ..., then ...

## Spec Change Log

## Design Notes

## Verification

**Commands:**
- `명령` -- 기대 결과

**Manual checks (if no CLI):**
- 확인 방법

## Deferred

- 범위 밖으로 미룬 인접 문제(완료 시 `docs/deferred-work.md`로 옮길 후보)
````

## 작성 규칙

- Tasks 각 줄 앞에 `[backend]` `[frontend]` `[ai]` `[infra]` `[docs]` 레이어 태그를 붙인다.
  오케스트레이터가 이 태그로 구현 에이전트를 나눈다.
- Acceptance는 테스트로 옮길 수 있게 구체 값으로 쓴다("정상 동작한다" 금지).
- 비밀값을 다루면 Never에 "로그·응답·픽스처에 포함하지 않는다"를 넣는다.
- 작은 변경이면 Design Notes, Spec Change Log는 비워 둔다. 섹션 제목은 유지한다.

## 저장 위치

- 작업 중: `_workspace/{run}/01_spec-planner_spec.md`
- 사용자 승인 후 정본: `docs/review/spec-<kebab-slug>.md` (status를 `approved`로).
  구현 완료 시 `status: 'done'`, Tasks 체크, Spec Change Log에 구현 중 바뀐 점을 기록한다.
- Deferred 항목은 완료 시 `docs/deferred-work.md`에 아래 형식으로 추가한다.
  ```
  - source_spec: `docs/review/spec-<slug>.md`
    summary: <미룬 수정 한 문장>
    evidence: <현재 코드에서 왜 문제인지>
  ```
