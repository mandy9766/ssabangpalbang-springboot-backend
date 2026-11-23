# 분할 요청: 관리자 BE 최종 상태를 Jira별 브랜치 4개(스택)로 나누기

## 입력
- 저장소: `C:/Users/SSAFY/Desktop/pjt3/S15P31F104` (git 명령은 여기서 해도 되지만 **이 작업 트리 파일은 수정·checkout 금지**. master에 미커밋 변경이 많다.)
- 최종 상태: worktree `C:/Users/SSAFY/Desktop/pjt3/wt-admin`의 현재 작업 트리(임시 커밋 위 + 미커밋 수정). 오케스트레이터가 이 상태를
  `FINAL` 커밋으로 만들어 해시를 프롬프트에 준다. FINAL의 부모 계열에 `origin/develop`이 병합돼 있다.
- 작업별 변경 기록: `_workspace/2026-10-22-223/03_backend-dev_changes.md`, `_workspace/2026-10-22-238/03_*`, `_workspace/2026-10-22-207/03_*`,
  `_workspace/2026-10-23-226/03_*`, 검토 반영 `_workspace/2026-10-26-admin-review/fix-request.md`·`03_backend-dev-{A,B,C}_changes.md`·
  `05_round1_backend-dev_changes.md`, 가드 적용 `08_backend-dev_admin-guard_changes.md`.

## 목표
`origin/develop`에서 시작하는 스택 브랜치 4개를 만든다(각 브랜치는 앞 브랜치 위).

| 순서 | 브랜치 | 내용 | 마이그레이션 |
|---|---|---|---|
| 1 | `feature/S15P31F104-223-admin-apartment-registry` | 수동 단지 등록·조회·수정·중복 확인·지오코딩·K-apt 전환/별개 확정, 동기화 수동 단지 보호, 관리자 가드 적용 기반 | V60 |
| 2 | `feature/S15P31F104-238-apartment-merge` | K-apt 분할 단지 병합(별칭·이력·참조 이전), 동기화·매처 별칭, `runExclusive` | V61 |
| 3 | `feature/S15P31F104-207-admin-transaction-gap-link` | 실거래 원문 보관·제외 규칙·미매칭 연결·재수집 API, 수집(160)·재처리(161) 연동 | V62 |
| 4 | `feature/S15P31F104-226-admin-transaction-relink` | 기존 매칭 검수·재연결, match-v2, 공용 후보 경고(SourceWarnings) | V63 |
| 4' | (같은 브랜치 4에 별도 커밋) | 수동 단지 삭제·이관(2026-10-26 결정 D1, 226 재연결 엔진 사용) | V64 |

2026-10-26 검토 반영분(D1~D5, B 버그, 문서)과 관리자 가드 적용분은 **해당 기능이 속한 브랜치에** 녹인다
(예: RoadAddressKey 약칭 → 223, 병합 MANUAL 금지 → 238, 제외 해제 결손 재생성 → 207, 재연결 기간 금지 → 226, 이관 → 4').

## 필수 조건
1. **브랜치 4(이관 커밋까지)의 트리는 FINAL 트리와 완전히 같아야 한다**(`git diff FINAL feature/...-226-... --stat`이 비어야 함).
2. 각 브랜치 끝에서 `backend`의 `./gradlew compileJava compileTestJava`가 성공해야 한다. 브랜치 1~3에 아직 없는 기능의 테스트·코드가
   들어가지 않게 한다. 공유 파일(ErrorCode, API.md, ERD.md, BATCH_INGEST.md, Be033 매니페스트, DemoSeedResetService, 배치 Writer/Processor/
   Matcher 등)은 **변경 덩어리(hunk) 단위로** 해당 작업 브랜치에 나눈다. 덩어리를 깔끔히 못 나누면 컴파일이 되는 가장 이른 브랜치에 넣고
   그 사실을 보고서에 적는다.
3. 커밋은 develop 컨벤션을 따른다(작성자는 저장소 git 설정 그대로 `최태선 <mandy9766@gmail.com>`):
   - 제목: `✨ feat(S15P31F104-223): <한국어 요약>` (238·207·226도 같은 형식). 4' 커밋은 `✨ feat(S15P31F104-223): 수동 단지 삭제·이관 API 추가` 계열.
   - 본문: `- ` 불릿 3~6줄(주요 변경, 마이그레이션 번호, 테스트·문서). 예시는 `git log -1 b3cc333`.
   - 마지막 줄: 빈 줄 뒤 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
   - 브랜치당 기능 커밋 1개(브랜치 4는 2개)를 기본으로 한다. 필요하면 `📝 docs(...)` 커밋을 따로 둬도 된다.
4. 작업은 **새 worktree**에서 한다: 짧은 경로(예: `C:/Users/SSAFY/Desktop/pjt3/wt-split2`, Windows 경로 길이 제한 주의). 기존 worktree·
   원래 작업 트리는 건드리지 않는다. 끝나면 새로 만든 worktree는 지운다(브랜치는 남긴다).
5. push·MR 생성 금지. 임시 브랜치를 만들었다면 지운다. 비밀값을 남기지 않는다.

## 산출물
`_workspace/2026-10-26-admin-review/09_split_report.md`: 브랜치별 커밋 해시·제목·파일 수·`+/-`, 공유 파일을 어떻게 나눴는지(특히 깔끔히 못 나눈 것),
각 브랜치 컴파일 결과, FINAL 대비 diff 비어 있음 확인 결과.
