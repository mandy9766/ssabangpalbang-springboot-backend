# 계약·스펙 재검토 (S15P31F104-157, 수정 라운드 2) — contract-reviewer 보고 요약 (오케스트레이터가 저장)

검토 범위: 격리 worktree `wt157`(HEAD e5bfbfb + 157 변경분). BLOCKER 0 / MAJOR 1 / MINOR 3.

## 이전 지적 해소
M1·M2·M3·m1·m3·m5와 APARTMENT_NOT_REGISTERED 폐지 모두 해소. m2·m4는 docs/deferred-work.md로 이월.
문서 일관성(created_by FK 없음, reason_code 목록, RAW: 키): V38 COMMENT, ERD.md, BATCH_INGEST.md, 스펙 Contracts가 일치한다. 예외는 rm1.
DemoSeedResetService: 새로 보존하는 테이블 중 FK는 apartment_match_rule→apartment(보존 대상)뿐이라 CASCADE가 퍼지지 않는다. batch_* 시퀀스는 OWNED BY가 없어 RESTART IDENTITY로 초기화되지 않는다.

## MAJOR
- RM1 `docs/BATCH_INGEST.md:243-357`(8절 ApartmentSyncJob, 158)과 `:170`의 "(8.6)" 참조가 157 사본에 섞여 있다. 설명 대상 코드·설정(batch.ingest.*, dataload.*-timeout, apartmentSyncJob 등)이 157 트리에 없다. 157 커밋에서 8절을 빼고 158 MR로 옮긴다. 담당: orchestrator(커밋 분리).

## MINOR
- rm1 `V38:38` dedup_key COMMENT에 "aptSeq 필수(빈 값이면 INVALID_FIELD 결손)" 예외가 없다.
- rm2 `DemoSeedResetService.java:90` RESTART IDENTITY로 member id가 재사용되는데, 보존된 `apartment_match_rule.created_by`와 `ingest_gap.resolved_by='ADMIN:n'`이 재시딩된 다른 회원을 가리킬 수 있다(데모 한정). 문서화를 권장한다.
- rm3 스펙 frontmatter:8, Code Map, Tasks가 `.claude/skills/ssbp-backend/references/batch-ingest.md`를 참조하는데, 이 파일은 `.git/info/exclude`로 제외돼 MR에 없다.

## 범위 밖
- 163 runKey: 데모 리셋은 batch_job_instance를 비우고 *_ingest_task는 보존한다. runKey를 Batch 메타 기준으로 만들면 리셋 후 값이 겹쳐 이전 원장 행이 재사용된다. 원장 기준으로 생성할 것.
- 메인 트리의 H2 실패(AptListClientTest)는 158의 apartment/dataload 변경 때문이다.

## AC
AC 1~8 충족(BatchIngestSchemaPostgresTest). AC 9는 보고 당시 격리 트리 실행 기록이 없었다. 이후 qa-runner가 wt157에서 test 2258건 실패 0을 확인해 충족(05_round2_qa-runner_report.md).
