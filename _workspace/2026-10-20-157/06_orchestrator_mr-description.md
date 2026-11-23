## 📌 관련 작업

- Jira: S15P31F104-157
- 관련 이슈: 158~161, 163(후속)

## 📝 작업 요약

배치 적재를 위한 DB 스키마와 Spring Batch 기반을 추가했습니다. 실거래 컬럼, 작업 원장 2개, 결손 원장, 수동 매칭 규칙 테이블(V38)과 Spring Batch 5.2.6 메타 스키마(V39)를 만들고, 기동 시 Job 미실행·스키마 자동 생성 금지 설정을 넣었습니다. 엔티티·Job 구현은 158~161에서 합니다.

## 🔧 주요 변경 사항

- V38: apartment_transaction 컬럼 6개, apartment_ingest_task, transaction_ingest_task, ingest_gap, apartment_match_rule와 제약·인덱스
- V39: spring-batch-core 5.2.6 schema-postgresql.sql 그대로
- spring-boot-starter-batch 추가, job.enabled=false, initialize-schema=never
- docs/BATCH_INGEST.md 신규(키·카운터 규칙, 정리·재적재 절차), docs/ERD.md 갱신
- 데모 초기화(DemoSeedResetService) 보존 목록에 V38 테이블 4개 추가. 이를 위해 apartment_match_rule.created_by는 member FK 없이 둠(ingest_gap.resolved_by와 같은 방식)
- 결손 사유에서 APARTMENT_NOT_REGISTERED 폐지(미매칭은 모두 APARTMENT_NOT_FOUND), aptSeq 빈 값·길이 초과 시 INVALID_FIELD 결손 규칙 문서화
- Be033 제약 매니페스트에 157 제약 추가
- (157 무관) Be033 매니페스트에 V32 member_review_tag 누락 3줄 보완. HEAD부터 실패하던 postgresTest 1건이 해결됨

## 🧩 변경 범위

- [ ] Frontend
- [x] Backend
- [ ] AI
- [x] Database
- [ ] Infra / CI/CD
- [x] 문서
- [ ] 기타

## ✅ 테스트 결과

### 테스트 수행 여부

- [x] 변경 범위에 맞는 테스트를 완료했습니다.
- [ ] 테스트를 수행하지 못했습니다.

### 수행한 테스트

- 테스트 방법: ./gradlew test, ./gradlew postgresTest (Testcontainers)
- 테스트 환경: 로컬, Docker 29.6.1
- 테스트 결과: 157 변경분만 담은 트리에서 test 2258건 실패 0(스킵 37), postgresTest 147건 실패 0. BatchIngestSchemaPostgresTest 11/11, BatchStartupConfigurationTest 4/4, Be033 3/3. spring-batch-core 5.2.6

### 테스트하지 못한 항목

- 미수행 항목: 로컬 DB 복제본 수동 점검, dataload 프로필 실기동
- 사유: 원본 DB 보호, 외부 API 필요
- 추후 확인 계획: 데이터 보존은 Testcontainers 테스트로 대체. 배포 전 복제본 점검

## 📸 실행 결과 또는 화면

해당 없음

## 🗄️ DB 및 API 변경

- [x] DB 스키마 변경
- [x] Flyway 마이그레이션 추가
- [ ] API 요청 또는 응답 변경
- [ ] Swagger 또는 API 명세 수정
- [ ] 해당 없음

변경 내용: V38, V39. 기존 행 삭제·변환 없음.

## ⚠️ 리뷰 시 확인할 부분

- apartment_match_rule.created_by에 FK가 없는 이유(데모 리셋의 TRUNCATE member CASCADE 보호)
- V38 배포 후 dataload-tx 실행 금지(163에서 제거). 정리 SQL 전 TransactionSyncJob 실행 금지
- docs/API.md 실거래 중복·정정 문구는 160·재적재 이후 갱신(이번 MR에서는 변경 없음)
