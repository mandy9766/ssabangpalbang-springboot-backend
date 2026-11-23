# 06 요약 — 미매칭 aptSeq 묶음 거리 추천

- 브랜치: `feature/geo-candidate-recommend`(origin/develop 365f54a5에서 생성, upstream 없음), 미커밋
- 스펙: `docs/review/spec-geo-candidate-recommend.md`(status done)
- Jira: 없음(사용자 결정)

## 변경 파일

- backend 신규: `apartment/admin/transaction/` AptSeqGeocodeBackfillService, AptSeqGeocodeCalibrationService, AptSeqGeocodeRepository, AptSeqGeocodeService,
  AptSeqGeocodeStatus, AptSeqRepresentativeAddress, GapRecommendationProperties, GapRecommendationQueryService, GapRecommendationRanker, DTO 5개,
  `batch/web/AptSeqGeocodeInternalController`, `V104__create_apt_seq_geocode.sql`, 테스트 6개
- backend 수정: AdminTransactionGapController, AdminTransactionResponseCode, KakaoGeocodingClient, GeocodingCandidate, BatchResponseCode,
  DemoSeedResetService(보존 목록), ErrorCode, 테스트 5개(Be033 매니페스트에 V104 CHECK 4개 포함)
- admin 신규: recommendation.ts, recommendation.test.ts, useGapRecommendation.ts / 수정: api/transactionGaps.ts, CandidateComparePanel.tsx,
  WorkspaceView.tsx, copy.ts, copy.test.ts, groupSummary.ts, groupSummary.test.ts, labels.ts, testFixtures.ts
- docs: API.md, BATCH_INGEST.md(17절·13.5·15.2), ERD.md, deferred-work.md, review/spec-geo-candidate-recommend.md
- git 제외(로컬만): CLAUDE.md 변경 이력, `.claude/skills/ssbp-backend/references/batch-ingest.md`

## Task

T-CAL(운영 측정, 배포 뒤) 외 20개 완료.

## 테스트 (04_qa-runner_report.md)

| 명령 | 결과 |
|---|---|
| backend compileJava·compileTestJava | 성공 |
| backend `./gradlew test` | 3,948 통과 / 실패 0 / 스킵 40 |
| backend postgresTest(AptSeqGeocode*, AdminTransactionGapQueryPostgresTest, Be033) | 31 중 30 통과. AptSeqGeocodePostgresTest 12/12, 기존 묶음 조회 14/14, Be033 4/5 |
| admin typecheck / vitest / vite build | 성공 / 576 통과(47파일) / 성공 |
| admin lint | 스크립트 없음 |
| 비밀값 grep | 새 테스트에 실제 키 없음 |
| V104 SQL 정책 점검 | 위반 0 |

Be033 실패 1건: develop 기존 BM·사진 테이블(V83·V89·V93~V95·V97) 제약 104개가 매니페스트에 없어서. `apt_seq_geocode` 항목 없음 → 이번 변경 무관(deferred 등록).

## 검토 (04_contract-reviewer_findings.md)

BLOCKER 0, MAJOR 0, MINOR 3(m1 반올림 정렬 경계, m2 결손 aptSeq 조회 인덱스, m3 address·dongName nullable 표기) — 규칙대로 미수정, deferred 등록.

## AC

모두 충족(코드·테스트 근거). 미검증: migration_guard(커밋 후), 브라우저 수동 확인(11350-120·11500-54·11500-57, 503 안내).

## 미실행·남은 일

- `python infra/cd/migration_guard.py --repo . --base origin/develop --head HEAD`(커밋 후, 병합 직전 develop 번호 재확인)
- 브라우저 수동 확인(로컬 DB에 해당 묶음 없음 → 운영 배포 후 또는 로컬 데이터 준비 필요)
- 배포 뒤 운영 백필(`/internal/v1/batch/apt-seq-geocodes/backfill`, PENDING 500씩 약 11회, 04:00 배치 시간 피함)과 T-CAL 측정 → 반경·등급 결정
- `postgresTest` 전체 미실행(지정 3개 필터만)
