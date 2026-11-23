# 09 브랜치 분할 결과: 관리자 BE 4종(223·238·207·226) 스택 브랜치

작업: 2026-10-26. 입력 `09_split-request.md`, FINAL = `3c71edd`(wt-admin HEAD). 작업 worktree `C:/Users/SSAFY/Desktop/pjt3/wt-split2`(끝난 뒤 삭제).
원래 작업 트리(master)·wt-admin은 건드리지 않았다(git 객체·브랜치 생성만). push·MR 없음. 임시 브랜치 없음(커밋은 `git commit-tree`로 만듦).

## 0. 기준에 관한 사전 판단(중요)

- `origin/develop`(`751f33a`)이 FINAL이 병합한 develop(`e3403ff`)보다 앞서 있다(148 채팅 차단, 119·120 AI 내용 신고, 210 리뷰 결정표 등 16파일).
  이 16파일 중 우리 변경과 겹치는 것은 `docs/API.md` 하나이고 자동 병합이 깨끗하다.
- 요청대로 브랜치는 `origin/develop` 위에서 시작했다. 그래서 브랜치 4 트리는 FINAL 트리에 develop 진척분을 더한 트리
  (`git merge-tree --write-tree 3c71edd origin/develop` = `25ec774…`)와 같게 만들었다.
- **확인 결과:** 브랜치 4 트리 = `25ec77485af97975b74c680a2ace201d0baeb3c9` = merge-tree 결과. `git diff 3c71edd feature/...-226-...`는 비어 있지 않고
  16파일(368+/53-)인데, 이 diff의 `git patch-id`가 `git diff e3403ff origin/develop`(FINAL 이후 develop 진척분)과 같다
  (`801779cb…`). 즉 우리 변경분은 FINAL과 완전히 같고, 남는 차이는 develop 진척분뿐이다. FINAL 트리 그대로를 원하면 브랜치를 `e3403ff`
  위에 다시 쌓아야 한다(요청 기준과 충돌해 그렇게 하지 않음).

## 1. 브랜치·커밋

| 순서 | 브랜치 | 커밋 | 제목 | 파일 | +/- | 마이그레이션 |
|---|---|---|---|---|---|---|
| 1 | `feature/S15P31F104-223-admin-apartment-registry` | `a804b23` | ✨ feat(S15P31F104-223): 관리자 아파트 수동 등록·중복 확인·K-apt 전환 API와 동기화 수동 단지 보호 추가 | 54 | +4929/-43 | V60 |
| 2 | `feature/S15P31F104-238-apartment-merge` | `1619622` | ✨ feat(S15P31F104-238): K-apt 분할 단지 병합 API와 동기화·매처 별칭 처리 추가 | 54 | +4644/-131 | V61 |
| 3 | `feature/S15P31F104-207-admin-transaction-gap-link` | `91de8cb` | ✨ feat(S15P31F104-207): 실거래 원문 보관·결손 제외 규칙·미매칭 수동 연결·재수집 API 추가 | 94 | +8882/-157 | V62 |
| 4 | `feature/S15P31F104-226-admin-transaction-relink` | `92ea822` | ✨ feat(S15P31F104-226): 기존 매칭 검수·재연결 API와 부분일치 보류(match-v2) 추가 | 88 | +8178/-119 | V63 |
| 4' | (같은 브랜치 4) | `47a2cd7` | ✨ feat(S15P31F104-223): 수동 단지 삭제·이관 API와 매칭 영향 경고 추가 | 34 | +2864/-59 | V64 |

스택: `origin/develop(751f33a) → a804b23 → 1619622 → 91de8cb → 92ea822 → 47a2cd7`. 작성자 `최태선 <mandy9766@gmail.com>`, 본문 불릿 + Co-Authored-By.

## 2. 컴파일

각 커밋을 worktree에 체크아웃해 `backend/./gradlew compileJava compileTestJava -q --offline` 실행: **5개 모두 EXIT 0**(출력은 deprecation/unchecked Note뿐).
전체 test·postgresTest는 실행하지 않았다(요청).

## 3. 나눈 방법

뒤에서부터 벗겨냈다: FINAL+develop 트리 → 이관(4') 제거 → 226 제거 → 207 제거 → 238 제거. 단계마다 컴파일 후 `git write-tree`, 마지막에 앞에서부터
`commit-tree`로 쌓았다. 순수 기능 파일은 통째로, 공유 파일은 hunk·줄 단위로 나눴다(필요하면 develop 원본으로 되돌린 뒤 앞 기능 hunk만 다시 넣음).

| 공유 파일 | 나눈 방식 |
|---|---|
| `ErrorCode` | 223 블록 → 1, 238 블록 + "검토 반영(223·238)" 블록(`APARTMENT_MERGE_MANUAL_NOT_ALLOWED`, `ADMIN_APARTMENT_INGEST_RUNNING`) → 2, 207 블록 + `ADMIN_TRANSACTION_RECOLLECT_REJECTED` → 3, 226 블록·`RELINK_TARGET_INVALID`·207 문구의 relink 안내(`MATCH_RULE_EXISTING_*`, `MATCH_RULE_CONFLICT`) → 4, `APARTMENT_TRANSFER_*` 3개 → 4' |
| `DemoSeedResetService` | 보존 테이블·Javadoc을 V60/V61/V62/V63/V64 단위로 |
| Be033 매니페스트 | FK·UNIQUE·CHECK·인덱스·조각 줄을 테이블명으로 나누고 V43/V44 위반 DML 테스트는 207/226으로 |
| 배치 Writer/Processor/Item/Snapshot(아파트) | 수동 단지 보호·`Gap.detail` → 1, 별칭(`AliasUpdate`, 합계 재계산, `findAbsorbedAlias`) → 2. Writer는 develop 원본 + 223 hunk 3개로 다시 만듦 |
| 매처(`ApartmentMatchSnapshot`·`Loader`·`Matcher`) | 별칭 인덱스·쿼리 3회·distinct id → 2, match-v2·`matchByRule`·`roadCandidateIds`·`load(UnaryOperator)` → 4 |
| 실거래 배치(Reader/Processor/Writer/JobConfig/재처리/원장/결손 저장소 등) | 207 전용 → 3(브랜치 2까지는 develop 원본), `REVIEW_REQUIRED`·`detail` public·`payload` public → 4 |
| `IngestJobRunner` | `runExclusive`·`isIngestActive` → 2, `startTransactionRecollect` → 3, Javadoc의 226 재연결 언급 → 4 |
| `InterruptedExecutionRecovery`, `OpenApiDocumentationTest` | 226 전용 → 4(앞 브랜치는 develop 원본) |
| 223 관리자 클래스(서비스·저장소·중복 확인·DTO·응답 코드) | 별칭(`kaptAliases`, 흡수 별칭 비교, 별칭 409) → 2, `runExclusive` 래핑 → 2, `matchingWarning`·`findDongName` → 4' |
| `AdminApartmentPaths`·`AdminApartmentPathsTest`·`AdminApartmentAccessGuardTest` | 경로 상수·대표 경로·컨트롤러를 기능별로 추가. 가드 통합 테스트는 아래 4절 |
| 207 서비스·DTO | D5 `candidateWarnings`(`CandidateWarning`, 후보 아파트 조회, 스냅샷 로더 의존)·relink 안내 → 4, D3(해제 시 원문 재생성)·재수집 원인별 응답 → 3 |
| `ApartmentMergeService`·`MergeWarning` | `UNFINISHED_RELINK`(V63 조회) → 4, MANUAL 흡수 400의 `transferPath` → 4' |
| 정합성 점검 SQL·`IngestConsistencyChecker*` | I1 excluded·I10·I11·INFO1 → 3, I12 → 4 |
| `docs/API.md` | 활성 API 목록 행·절 단위. 223 절 안의 별칭·잠금 409·`matchingWarning` 문단, 207 절 안의 D5·relink 안내·`REVIEW_REQUIRED`를 해당 브랜치로 |
| `docs/ERD.md` | 목록 줄·mermaid 관계/엔티티/컬럼·V6x 절·데모/행위자 문단을 마이그레이션별로(행위자 문단은 단계마다 다시 씀) |
| `docs/BATCH_INGEST.md` | `-U0` hunk 번호로 기능별 되돌림 + 섞인 hunk(머리말, 1절 표, 7절 배포, 8.9, 12.5, 13.7)만 손으로 |
| `BATCH_INGEST_VERIFICATION.md` | I9 병합 → 2, I1 excluded·INFO1 → 3, 이관 id 제외 → 4' |
| 스펙 문서 4종 | 각 기능 브랜치에 통째로. 223 스펙의 이관·`matchingWarning`·N1 줄 → 4', 잠금 409 줄 → 2. 238 스펙의 `UNFINISHED_RELINK`·V63 줄, 207 스펙의 D5·relinkRequest 줄 → 4 |

## 4. 깔끔히 못 나눈 부분(보고)

1. **`runExclusive`의 `tryLock`(226 결정)을 238 브랜치에 넣었다.** 문서(API.md 223·238·207 절, BATCH_INGEST 12.5·15.5, ErrorCode 문구)가 모두
   "기다리지 않음·다른 관리자 변경 중 409" 기준으로 쓰여 있어, 238에 옛 `lock()`을 되살리면 브랜치 2·3 문서를 대량으로 다시 써야 했다.
   그래서 238의 `runExclusive`는 처음부터 `tryLock`이고 `IngestJobRunnerExclusiveTest`의 tryLock·재진입 테스트(주석 "S15P31F104-226")도 238에 있다.
   226 커밋에서는 Javadoc 한 줄(226 재연결 언급)만 바뀐다.
2. **223 등록·전환·별개 확정의 `runExclusive` 래핑(검토 B Medium)과 `ADMIN_APARTMENT_INGEST_RUNNING`은 238 브랜치에 있다.** `runExclusive`가 238 소속이라
   223 브랜치에서는 잠금 없이 동작한다(관련 Postgres 테스트·WebMvc 409 테스트·API.md 409 행도 238에서 추가).
3. **`ManualMatchingImpactCalculator`(`matchingWarning`, 결정 D1-3)는 4'(이관 커밋)에 넣었다.** `transaction_source_record`(V62)를 읽어 207보다 앞에 둘 수 없다.
   223 수정·등록·중복 확인 응답의 `matchingWarning`은 브랜치 1~4에 없다.
4. **D5 후보 경고(207 결손 묶음·목록 `candidateWarnings`)는 226 브랜치에 있다**(요청 표의 "공용 후보 경고(SourceWarnings)" = 226). 207 브랜치의 결손 API에는 이 필드가 없다.
5. **`AdminApartmentAccessGuardTest`는 238 브랜치에서 시작한다.** 223만 있을 때는 변경 대표 경로가 없어 의미가 없었다. 223 가드는
   `AdminApartmentControllerTest`(세션 없음 401·앱 토큰 401·권한 403·XSRF 403)와 `AdminApartmentPathsTest`가 맡는다.
6. **`ApartmentAdminSessionIntegrationTest`(관리자 세션 실제 로그인 통합)는 207 브랜치에 있다.** 207 엔드포인트(`/match-rules`, `/transaction-gaps/groups`)로
   작성돼 있어 컴파일되는 가장 이른 브랜치에 넣었다.
7. **Be033의 `"batch_job_instance(job_name,job_key)"` 중복 줄**(FINAL에 이미 있음)은 207 hunk에 붙여 207 브랜치에서 생긴다.
8. **문구 차원의 앞 참조가 남는다(동작 영향 없음):** 238 `APARTMENT_MERGE_MANUAL_NOT_ALLOWED` 메시지 "수동 단지 삭제·이관을 이용해 주세요"(이관은 4'),
   `IngestExclusionPostgresTest` 픽스처 값 `'match-v2'`(207 브랜치, 단순 문자열), 스펙 문서 본문·Change Log의 다른 이슈 언급 일부(결정 기록이라 유지),
   BATCH_INGEST 머리말·ERD 목록의 옛 파일명(`V41__…`~`V45__…`, FINAL부터 있던 표기).
9. 브랜치 1·2의 BATCH_INGEST 13.7 "재적재와 관리자 API" 소절은 그 시점 기능에 맞게 일부 문장을 줄였다(로컬 잔존 테이블 표는 238부터, 원문 TRUNCATE 안내는 207부터).

## 5. 확인한 것

- 각 단계 사이 diff: 앞 브랜치에 뒤 기능 파일·심볼이 없는지 grep(`transfer`, `matchingWarning`, `relink`, `REVIEW_REQUIRED`, `candidateWarning`,
  `exclusion`, `transaction_source`, `alias`, `merge`, `runExclusive` 등)으로 확인. 미사용 import는 FINAL에 원래 있던 3건(`isNull`)만 남음.
- 최종: 브랜치 4 트리 = `merge-tree(FINAL, origin/develop)`. FINAL 대비 차이는 develop 진척분과 patch-id 일치(0절).
- 새 worktree `wt-split2`는 삭제했고 브랜치 4개만 남겼다.
