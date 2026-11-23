# 계약·스펙 검토 (S15P31F104-164) — contract-reviewer 보고 요약 (오케스트레이터가 저장)

BLOCKER 0 / MAJOR 4 / MINOR 4 / 범위 밖(157~163 결함) 3. Spring Batch 동작은 spring-batch-core-5.2.6 소스로 확인.
확인됨: 점검 SQL I1~I8이 스펙 불변식 1~8과 1:1, 위반 주입 테스트로 탐지 확인, 읽기 전용, AccessShareLock만, 규모상 문제 없음. I3·I4 해석 타당. 픽스처에 키 없음.

## MAJOR
- M1 리허설 절차가 로컬 DB의 다른 V38~V40을 다루지 않음(BATCH_INGEST_VERIFICATION.md:128-143). 복제본 기동 시 Flyway validate 실패, 같은 이름 테이블로 저장소 V38 CREATE 실패. history 확인 단계 + 정렬 방법(Ask First, 사용자 승인) 필요. 다른 브랜치 원장·ingest_gap·BATCH_* 데이터 정리 범위 포함.
- M2 복제본 대상 보장이 약해 원본 로컬 DB를 TRUNCATE할 경로가 있음(VERIFICATION.md:140-147, BATCH_INGEST.md:225-229). 모든 psql에 -h/-p/-d 명시 + current_database()/inet_server_port() 확인, 앱에 SPRING_DATASOURCE_URL 통째 지정, 덤프 후 원본 컨테이너 docker stop, 키는 두 줄만 추출해 export, 정리는 docker rm -fv.
- M3 보고서가 실제 결과와 불일치("자동 테스트 미실행") — postgresTest 270/실패0/skip4로 갱신(AC5).
- M4 AC2 "Step writeCount = 원장 inserted+updated"는 현 설계상 불가(237 vs 231, 반복 수집 시 237 vs 0) — 스펙 문구 문제. "readCount = writeCount = fetched, filterCount = 0, inserted+updated = 231"로 변경 제안(사용자 결정). askFirstC를 m02 긍정 단언으로.

## MINOR
- m1 I9(apartment.id 불감소) 테스트가 빈 집합/빈 목록이라 사실상 검증 안 함(IntegrationPostgresTest.java:233,262,602,632). m01에 기존 단지 시드 후 UPDATE 경로 확인.
- m2 m08이 실패를 결손 기록 SQL 자체에 주입해 "부분 결손 없음" 증명 안 됨(:454-458). 원장 카운터 단계에서 실패시키기.
- m3 askFirstD 기대값과 4절 수정 제안("예외로 전환")이 맞는 수정을 막음 — AbstractStep이 afterStep 예외를 삼킴. 테스트를 Job FAILED → 제약 제거 → restart → COMPLETED → I3·I4 0행으로.
- m4 askFirstA~D 재현 테스트를 한 번도 실행하지 않음 — 결정 자료로 쓰려면 실측.

## 범위 밖(157~163 결함)
- 164-D 실제 결함(MAJOR급): Apartment/TransactionPartitionLedgerListener가 DONE 기록 DB 오류 시 ExitStatus.FAILED만 반환 → BatchStatus COMPLETED 유지 → Job COMPLETED → restart ALREADY_COMPLETED, 162 기동 정리도 대상 아님 → RUNNING 원장 영구 잔존. 수정: catch에서 stepExecution.setStatus(FAILED) + addFailureException + 가능하면 FAILED로 재기록.
- 164-A 경미한 실제 결함: PARSE_ERROR 쌍둥이가 정상 거래와 같은 gap_key → Chunk 순서 따라 RESOLVED/PENDING이 갈리고 재수집마다 거짓 RESOLVED 이력 누적. 권장: Resolver에서 생존자와 같은 키의 PARSE_ERROR를 쌍둥이로 흡수.
- 164-B 설계 미정의(사용자 결정): 저장된 거래가 이후 매칭 실패 → 옛 apartment_id 유지 + 같은 키 PENDING. 선택지: 별도 사유로 기록·I5 제외 / 기존 행 있으면 결손 안 만듦 / 행 삭제.
