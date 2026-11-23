# QA 결과 (S15P31F104-157, backend만)

환경: Windows 11, Docker 29.6.1 (Testcontainers 사용 가능), `--rerun-tasks`로 캐시 없이 재실행.

| 레이어 | 명령 | 결과 | 비고 |
|---|---|---|---|
| backend | `./gradlew dependencies --configuration runtimeClasspath` | spring-batch-core 5.2.6 (infrastructure 5.2.6) | 5.2.x 요건 충족 |
| backend | `./gradlew cleanTest test --rerun-tasks` | BUILD SUCCESSFUL. 343 클래스, 2258 tests, 통과 2221, 실패 0, 에러 0, skipped 37 | 03 보고와 일치 |
| backend | `./gradlew postgresTest --rerun-tasks` | BUILD FAILED. 38 클래스, 147 tests, 통과 146, 실패 1, 에러 0 | 실패는 Be033 1건뿐 |
| backend | HEAD(e5bfbfb) 클린 worktree에서 `postgresTest --tests '*Be033ErdV7ConstraintPostgresTest*'` | 3 tests 중 1 실패 | 기존 실패 확정(아래) |

BatchIngestSchemaPostgresTest 11개와 BatchStartupConfigurationTest 4개는 위 전체 실행에 포함되어 실패 없음.

## 실패 상세
- `Be033ErdV7ConstraintPostgresTest.현재_운영_스키마의_FK_UNIQUE_CHECK_정의가_확정_매니페스트와_일치한다`
  - 변경분 상태: AssertionError (Be033...java:450). 결과 XML에서 불일치 항목은 `member_review_tag(review_id)->member_review(id)`(FK), `uq_member_review_tag` 계열이다. V38/V39가 만든 제약은 불일치로 나타나지 않았다.
  - HEAD 클린 worktree: 동일 테스트가 AssertionError (Be033...java:409)로 실패, 결과 XML에 같은 `member_review_tag(review_id)-...` 항목이 나타난다.
  - 추정 원인: V32(member_review_tag)가 만든 FK/UNIQUE가 매니페스트에 누락됨. 157과 무관한 기존 결함.
  - 담당: backend-dev (157 범위 밖, 수정 여부는 별도 결정). 03 보고서에 제안된 3줄 추가가 해결안이라고 되어 있으나 이번 QA에서 그 수정을 재검증하지는 않았다.

## 미실행
- 스펙 Manual check(로컬 DB 복제본에 V38/V39 적용 후 apartment 3,381 / apartment_transaction 198,501 불변): 미실행. 동일 성격의 보존 검증은 BatchIngestSchemaPostgresTest(Testcontainers)가 통과.
- `dataload`/`dataload-tx` 프로필 실제 기동: 미실행(외부 API·로컬 DB 필요).
- stt-kafka-e2e 태그: 기본 제외 대상이라 미실행.

코드·테스트는 수정하지 않았다. HEAD 비교용 임시 worktree는 삭제했고 작업 트리 상태는 시작 때와 같다.
