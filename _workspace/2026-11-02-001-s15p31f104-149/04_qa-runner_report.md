# QA 결과 (S15P31F104-149)

qa-runner 반환 본문을 오케스트레이터가 저장. 기준: 브랜치 base 503b19b + 미커밋 변경(Flyway V97 시점, V98 변경 전).

| 레이어 | 명령 | 결과 | 비고 |
|---|---|---|---|
| backend | `./gradlew test --tests "*MemberReview*" "*ContentReport*" "*AdminModeration*" "*MemberServiceTest" "*StudyMember*"` | 163 통과 / 실패 0 | |
| backend | `./gradlew postgresTest` (MemberReview*Postgres*, ContentReport*Postgres*, AdminModerationPostgresTest, MemberBlockPostgresTest, Be033ErdV7ConstraintPostgresTest) | 49 중 48 통과 / 실패 1 | 실패: `Be033ErdV7ConstraintPostgresTest.현재_운영_스키마의_FK_UNIQUE_CHECK_정의가_확정_매니페스트와_일치한다` |
| backend | `./gradlew test` (전체, postgres 제외) | 3832, 실패 0, 스킵 37 | 9분 11초 |
| frontend | `npm run test:content-report` | 13 통과 / 실패 0 | |
| frontend | `npm run typecheck` | 통과 | |
| frontend | `npm run lint` | 실패: 오류 2, 경고 2 | `SponsoredCard.tsx` 69·179행 react-hooks/refs(기존), 경고는 community.tsx·home.tsx |
| frontend | `npx prettier --check` (변경 2파일) | 통과 | |
| CD 게이트 | `infra/cd/flyway_history_gate.py` | PASS, 종료 0 | `PENDING_MIGRATION=97:V97__add_member_review_status.sql:ADDITIVE`, 비가산 0. 운영 이력 TSV 없이 V1~V96 가짜 이력 사용 |

## Be033 base 비교
- base 503b19b worktree에서 같은 테스트: 같은 1건 실패, 같은 4개 항목(FK·cascade FK·unique·check).
- 매니페스트에 없는 실제 제약: FK 25, cascade FK 2, unique 8, check 34 = 67(12개 테이블: bm_inquiry*, business_metric_*, business_performance_event, field_photo_draft*, field_record, photo_job, service_metric_* 등). base와 차집합 0. V97 항목은 목록에 없음.
- → 이번 변경과 무관한 기존 문제.

## 미실행
없음(Docker·Testcontainers 정상).
