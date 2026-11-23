# 관리자 BE 4종 검토 반영 — 오케스트레이터 요약 (2026-10-26)

## 흐름
1. 계약 리뷰 5종(223·238·207·226·교차) → 수정 요청서 `fix-request.md`(사용자 결정 D1~D5)
2. 구현: A(223·238·RoadAddressKey), B(207·226), C(문서·공통 보안) → `03_backend-dev-{A,B,C}_changes.md`
3. 재검토 → `04_contract-reviewer_findings.md`(BLOCKER 0, MAJOR 1 N1, MINOR 6)
4. 수정 라운드 1(N1) → `05_round1_backend-dev_changes.md`

## 반영 결과
| 항목 | 상태 |
|---|---|
| D1 수동 단지 삭제·이관(V45), 238 MANUAL 흡수 금지, matchingWarning | 완료(+N1: 이관 시 지운 규칙 삭제·이력) |
| D2 규칙 재연결 기간 금지 | 완료 |
| D3 제외 해제 시 원문으로 결손 재생성 | 완료 |
| D4 NAME_PARTIAL 정리 운영 생략(문서) | 완료 |
| D5 후보 경고 공용화(SourceWarnings) | 완료 |
| B High RoadAddressKey 시도 약칭 | 완료(회귀 정적 점검 통과) |
| B Medium 223 runExclusive / 전환 409 순서 / 재수집 tryLock | 완료 |
| B Low 재시도 검증 / 기동 정리 / 집계 / relinkRequest / 재수집 원인별 / 경로 단일 상수 / prod 강제 off / 병합 경고 | 완료 |
| C 문서(Change Log 4종, API.md 409, runbook, VERIFICATION, skill reference) | 완료 |

## 편차(문서 기록됨)
- 이관은 엔진 묶음 커밋 구조라 단일 트랜잭션 아님(사전 미리보기 검사, 실패 시 삭제 안 함, PARTIAL/FAILED).
- 기동 정리: 일부 커밋된 재연결 이력은 PARTIAL, 아니면 FAILED.
- 재시도 목표 무효 시 이력 FAILED + 409.
- MATCHER_VERSION 미변경(K-apt 전체 표기 키 불변, 변경 시 CONFIRMED 검수 전부 STALE).

## 테스트 (2026-10-26 실행)
- `./gradlew test`: 2,665건 중 실패 1 → 수정 후 해당 테스트 통과. 실패 원인: `OpenApiDocumentationTest.HomeOperationIsPublished`가 API 문서 전체에서 `"warning"`을 금지해 226 검수 API의 `warning` 조회 파라미터에 걸림 → 홈 스키마(`Home*`)만 검사하도록 수정. 로그 `07_gradle_test.log`.
- `./gradlew postgresTest`: 68개 클래스 418건 중 실패 4 → 수정 후 재실행 통과(18건).
  - `AdminTransactionGapQueryPostgresTest` 3건: **실제 버그** — 207 결손 묶음 조회 SQL 텍스트 블록이 줄 끝 공백을 잘라 `WHEREdata_type`가 됨. `AdminTransactionGapRepository.findGroupKeys` 수정.
  - `BatchIngestSchemaPostgresTest` 1건: V37 보존 비교가 `row_to_json` 전체 행이라 V41 추가 컬럼에 걸림 → V37 컬럼만 비교하도록 테스트 수정.
  - 로그 `07_gradle_postgresTest.log`.
- 미실행: 수정 후 `test`·`postgresTest` 전체 재실행(실패 클래스만 재실행함).

## 마이그레이션 실측 (2026-10-26, 로컬 DB 복제본)
- 방법: 로컬 DB를 `pg_dump`해 별도 컨테이너에 복원했다. 원본 DB와 볼륨은 건드리지 않았다. 복제본을 V37 상태로 되돌린 뒤 V38~V45를 `psql --single-transaction`으로 차례대로 적용했다. Flyway 자체가 아니라 SQL만 실행했다.
- 규모: 아파트 3,381건, 실거래 198,501건, DB 91MB.
- 결과: 8개 파일 모두 성공. 파일별 약 0.25~0.31초(docker exec 시간 포함). 무효 제약·인덱스 0.
- 보존: 아파트(V37 컬럼)는 원본과 해시가 같다. 실거래 9개 기존 컬럼도 같다. `collected_at`은 컨테이너 시간대(Asia/Seoul과 UTC) 차이로 글자 표현만 다르고, epoch로 비교하면 같다. 새 컬럼은 NULL, `updated_at`은 적용 시각, 아파트 `source`는 전부 KAPT.
- runbook 7절 사전 확인·정리 SQL: RAG 문서는 APARTMENT·REPORT만 있다. 실거래 FK는 0. `TRUNCATE`는 수 ms. 아파트 3,381건은 남는다.
- **발견: 로컬 DB에 이미 다른 V38~V40이 적용돼 있다.** SBPBP 프로젝트의 `add apartment ingest ledger`, `add spring batch schema`, `add public data quota usage`(2026-09-02~03)이다. 현재 V38~V40과 이름·체크섬이 달라서 지금 코드로 이 로컬 DB에 앱을 띄우면 Flyway validate가 실패한다. 복제본에서는 옛 객체(`apartment_ingest_gap`, `apartment_ingest_task`, `public_data_quota_usage`, `batch_*` 6개와 시퀀스 3개, `apartment_transaction.updated_at`)와 이력 3행을 지운 뒤 진행했다. 운영 DB의 `flyway_schema_history`에 같은 이력이 있는지는 확인하지 못했다(배포 전 확인 필요).
- 로컬 DB 조치(사용자 승인): 전체 덤프 `Desktop/pjt3/db-backups/ssabangpalbang_local_20261026_before_old_v38_cleanup.dump`를 뜬 뒤 옛 V38~V40 객체와 이력을 삭제했다. 앱과 같은 버전인 Flyway 11.7.2 CLI로 V38~V45를 migrate했고(0.165s) validate 45개 통과. 아파트 3,381·거래 198,501 유지. 옛 데이터(미매칭 512·작업 76·배치 실행 9)는 덤프에만 있다.

## 미해결(MINOR, 고치지 않음)
- m1 PATCH가 runExclusive 밖(동기화 중 주소 변경 경쟁).
- m2 이관 미리보기 `TRANSACTIONS_NOT_TO_TARGET` 과다 집계 가능.
- m3 MATCHER_VERSION 유지(결정, 사용자 확인 권장).
- m4 동 규칙이 다른 아파트를 가리킬 때 이관 409 안내 문구 오해 소지.
- m5 병합 Javadoc·Swagger 409 설명이 API.md와 다름.
- m6 aptSeq 없는 거래는 규칙 없이 이전(운영 조건 I7=0 이후로 사실상 차단).
- 범위 밖: 238 병합도 지운 규칙을 대표로 이전(경고 문구는 정확), ErrorCode `FIELD_VISIT_NOT_STARTED` 중복(기존).

## 다음 단계(사용자)
1. Docker 켜고 `./gradlew test` + `./gradlew postgresTest` 전체 실행(N1·D1·D3·D5 재현 테스트 포함).
2. 운영 DB `flyway_schema_history` 38~40 확인(로컬은 정리 완료). 다른 팀원 로컬 DB도 같은 상태면 같은 조치가 필요하다.
3. 커밋·MR은 요청 시.

## develop 반영·브랜치·MR (2026-10-26)
- develop에 BE-071(211) 관리자 세션이 이미 병합돼 있어 사용자 결정으로 경로를 `/api/v1/admin/apartment/**`로 옮기고 APARTMENT 권한 가드 적용, 임시 공개·스위치 제거(`08_*`).
- 마이그레이션 V41~V45 → V60~V64(develop이 V41~V59 사용).
- 스택 브랜치 4개(`09_split_report.md`): 223(V60) → 238(V61) → 207(V62) → 226(V63) + 이관 커밋(V64). 각 브랜치 컴파일 통과.
- 수정: develop 병합 때 생긴 Be033 `batch_job_instance` 중복 줄 제거(207 커밋), `test` 태스크 힙 2g(223 커밋, 기본 512m OOM), 문서의 옛 마이그레이션 파일명 정정.
- 테스트(스택 끝 브랜치): `test` 3,202건 실패 0(스킵 37). `postgresTest` 587건 중 실패 1 = Be033 FK 매니페스트에 develop 소유 FK 40개 누락(업체·분양·중개·제휴·녹취 구간·admin_member). develop 자체 문제, V60~V64는 일치.
- push 후 MR !62(223) !63(238) !64(207) !65(226), 모두 target develop, 충돌 없음.
- 남음: 운영에서 재적재·I7 확인 전 APARTMENT 권한 부여 금지(문서 안, 사용자 확인 필요), `.claude/skills/ssbp-backend/references/batch-ingest.md`의 스위치·옛 경로 언급 정리, 서비스의 행위자 null 허용 경로 제거, 컬럼 주석 `member.id` 표기.

## 2026-10-27 재정렬
- develop이 V60(property_listing)·V66~V68을 머지해 우리 V60과 충돌 → 최신 develop으로 rebase(API.md 충돌 1건), 마이그레이션 V69~V73으로 재번호.
- develop V60 `property_listing`(FK)·V68 `apartment_review_pending`(FK 없음)을 병합·이관 참조 이전 대상에 추가(238 수정 커밋 41cb754).
- 테스트: test 3,307 실패 0. postgresTest 660 중 10 실패 → 2건 수정 후 관련 39건 통과, 8건은 develop 114의 댓글 테스트 @Import 누락(develop 문제).
- force-with-lease push, MR !62~!65 설명 갱신, 4개 모두 mergeable·충돌 없음·develop 뒤처짐 0.
- 원래 작업 트리: master 변경 `stash@{0}` 백업 후 develop 전환. 로컬 DB: 백업(`db-backups/..._20261027_before_develop_v68.dump`) 후 develop V41~V68 + 우리 V69~V73 적용(V73).
