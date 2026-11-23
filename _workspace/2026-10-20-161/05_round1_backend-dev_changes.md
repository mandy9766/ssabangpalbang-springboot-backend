# S15P31F104-161 수정 라운드 1 — backend-dev 변경 내역

입력: `04_contract-reviewer_findings.md`(MAJOR 1 / MINOR 4). 지적 항목만 수정했다. `.claude/` 하위는 건드리지 않았다.
스키마·마이그레이션·REST 계약 변경 없음(`docs/API.md`·`docs/ERD.md` 무변경).

## 변경 파일

| 파일 | 내용 |
| --- | --- |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/gap/TransactionGapReprocessor.java` | (M1) 클래스·`reprocess()` Javadoc에 호출 조건(호출자 트랜잭션 밖, 규칙 커밋 후, 미커밋 규칙은 보이지 않아 오류 없이 해결 0건, 호출자가 잠근 행은 SKIP LOCKED로 건너뜀)과 가드를 두지 않은 이유 명시. (m3) 묶음 오류 로그를 `오류={예외 FQCN}, sqlState={SQLState 또는 -}`로 바꾸고 예외 객체(메시지·스택) 인자 제거. 원인 사슬에서 첫 SQLState를 찾는 `static String sqlState(Throwable)`(깊이 16 제한) 추가 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/gap/TransactionGapReprocessorTest.java` | (m3) 신규 2건: 오류 로그에 throwable 없음·클래스명·`sqlState=23514` 포함·`Failing row`/가짜 값 미포함(Logback `ListAppender`, 기존 `KafkaReportRequestAdapterTest` 방식), `sqlState` 원인 사슬 탐색·없으면 `-` |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncJobPostgresTest.java` | (m4) 테스트 이름만 변경: `같은_응답을_새_runKey로_재수집하면_변경이_없고_결손은_last_seen_at만_갱신된다` → `같은_응답을_새_runKey로_재수집하면_실거래는_변경이_없고_결손은_PENDING_그대로_last_seen_at이_갱신된다`. 단언 무변경 |
| `docs/BATCH_INGEST.md` | (m2) 4절 상태 표 `RESOLVED` 전이에 "관리자 재처리(`ADMIN:n`)" 추가, `task_type` 설명을 "`GAP_REPROCESS`는 현재 미사용(재처리 실행 원장이 생기면 사용), 161 재처리는 `task_type`·`task_id`를 바꾸지 않는다"로 정정. (M1) 11.1에 호출 조건 굵게 명시 + 가드를 두지 않은 이유. (m1) 11.4의 "그 쪽이 잠금을 기다린다" 삭제 → 잠금 순서 반대로 교착 가능, PostgreSQL이 한쪽 롤백(`40P01`), 롤백 단위가 Chunk·묶음 전체라 데이터 손상 없음, 겹치는 경우는 수집 Job 실행 중 관리자 재처리. 이월 문장 "(162/207) 수집 Job 실행 중 관리자 재처리 차단, 161에서는 차단 장치 없음" 추가. (m3) 11.4에 묶음 오류 로그 내용(범위·afterId·묶음 크기·예외 클래스명·SQLState만, 메시지·스택 없음, 이유는 PostgreSQL Detail의 행 값) 추가 |

## 지적별 처리

| 지적 | 처리 |
| --- | --- |
| M1 | **문서·Javadoc만 반영, 가드는 넣지 않음**(아래 결정 1). 가드 테스트도 추가하지 않음 |
| m1 | 완료(11.4 정정 + 162/207 이월 문장) |
| m2 | 완료(4절 두 곳) |
| m3 | 완료(코드 + 11.4 문구 + 단위 테스트 2건). 이 경로를 타는 기존 테스트(단위 `잠금_조회가_실패하면…`, `묶음_기록이_실패하면…`, `해결_행_수가_다르면…`; Postgres `UPSERT가_DB_오류면…`, `UPSERT_뒤_결손_RESOLVED_갱신이_실패하면…`, `재시도_기록이_실패하면…`, Job `재처리 DB 오류 시 Step·Job FAILED`) 모두 통과 |
| m4 | 완료(이름만) |

## 결정과 이유

1. **M1 가드 미도입(지시의 대안 경로)**: 지시된 가드(`TransactionSynchronizationManager.isActualTransactionActive()`이면
   `IllegalStateException`)가 Tasklet 경로를 깨는지 먼저 확인했다. 임시 테스트(`StepBuilder.tasklet(…, new
   ResourcelessTransactionManager())`로 만든 `TaskletStep`을 실행하고 Tasklet 안에서 값 출력, 확인 후 파일 삭제) 결과:
   `actual=true, sync=true, resources=[ResourcelessTransactionManager@…]`. TaskletStep이 Resourceless 관리자로도
   `AbstractPlatformTransactionManager` 트랜잭션을 열기 때문에 실제 트랜잭션 활성으로 보인다. 따라서 그 가드를 넣으면
   정상 경로인 `transactionGapReprocessStep`이 항상 실패한다. 지시대로 가드 대신 문서·Javadoc만 적었다.
   - 참고(적용하지 않음, 판단 요청): 같은 프로브에서 바인딩된 리소스 키가 `ResourcelessTransactionManager`뿐이었으므로,
     "호출 스레드에 **DataSource** 리소스(`ConnectionHolder`)가 바인딩돼 있으면 거부"(`TransactionSynchronizationManager
     .hasResource(dataSource)`)하는 가드는 Tasklet 경로를 깨지 않고 DataSource·JPA 트랜잭션(JpaTransactionManager도
     DataSource에 ConnectionHolder를 바인딩)을 잡을 수 있다. 생성자에 `DataSource` 주입이 필요해 시그니처가 바뀌고,
     OSIV·동기화 활성 상태에서 DataSourceUtils가 트랜잭션 없이 바인딩하는 경우 등 경계 확인이 필요해 이번 라운드
     범위(지시: 깨지면 문서만)를 넘는다고 보고 넣지 않았다. 207 착수 시 결정하면 된다.
2. **m3 로그 형식**: 예외 클래스는 FQCN(`org.springframework.dao.DataIntegrityViolationException`)으로 남긴다(단순 이름보다
   원인 분류가 쉽다). SQLState가 없으면 `-`. 자체 `IllegalStateException`(행 수 불일치)의 expected/actual도 메시지라 이제
   로그에 안 남는다 — 대신 클래스명으로 그 경로임은 구분된다.
3. **m1 문서 위치**: 이월 문장은 `docs/BATCH_INGEST.md` 11.4에 "이월(162/207)"로 적었다. `docs/deferred-work.md` 기록은
   리뷰 "범위 밖"에서 오케스트레이터 몫으로 분류돼 건드리지 않았다.

## 실행한 테스트

다른 세션의 Gradle 테스트 실행기를 먼저 확인했다(실행 중인 Test Executor 없음, 보인 GradleWorkerMain은 이 세션 데몬의
컴파일 워커). Testcontainers가 띄운 컨테이너만 사용했고 로컬 Postgres 컨테이너에는 붙지 않았다.

| 명령 (`cd backend`) | 결과 |
| --- | --- |
| `./gradlew test --tests 'com.ssafy.ssabangpalbang.batch.*'` | BUILD SUCCESSFUL. `TransactionGapReprocessorTest` 19건(기존 17 + 신규 2), 실패 0 |
| `./gradlew test` (전체 기본) | **BUILD SUCCESSFUL**(2m 5s). 358개 클래스 **2,442건, 실패 0 · 오류 0 · 건너뜀 37**(`build/test-results/test` XML 집계). 라운드 0의 2,440건 대비 +2(신규 단위 테스트) |
| `./gradlew postgresTest` (전체) | **BUILD SUCCESSFUL**(5m 30s). 44개 클래스 **212건, 실패 0 · 오류 0 · 건너뜀 0**. `TransactionGapReprocessorPostgresTest` 18, `TransactionSyncJobPostgresTest` 16(이름 바뀐 테스트 포함) |

실제 PostgreSQL 오류 경로 로그 확인(`build/test-results/postgresTest/TEST-…TransactionGapReprocessorPostgresTest.xml`):
`결손 재처리 묶음 실패로 중단합니다: scope=all, afterId=0, 묶음 2건, 오류=org.springframework.dao.DataIntegrityViolationException, sqlState=23514`
형식 3줄, 같은 파일에서 `Failing row` 0건.

## 다른 레이어·오케스트레이터 요청

- 207(관리자 재처리 API) 구현 시: 규칙 저장 트랜잭션 커밋 후 재처리 호출, 수집 Job 실행 중 재처리 차단(162와 함께). 위 결정 1의
  DataSource 바인딩 가드 도입 여부도 그때 판단.
- `docs/deferred-work.md`에 "수집 Job 실행 중 관리자 재처리 차단(162/207)" 추가 필요(오케스트레이터 몫).

## 남은 이슈

- 없음(이번 라운드 지적 범위 기준). 리뷰 "범위 밖" 항목(163 재실행 정책, 164 bloat·WAL 측정, 스킬 참조 문서)은 손대지 않았다.
