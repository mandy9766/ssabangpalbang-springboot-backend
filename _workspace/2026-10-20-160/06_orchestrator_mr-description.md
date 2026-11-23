## 📌 관련 작업

- Jira: S15P31F104-160
- 관련 이슈: 157, 158, 159(선행), 161(후속)

## 📝 작업 요약

실거래 TransactionSyncJob을 구현했습니다. 시군구·계약월 Partition으로 국토부 실거래 API를 수집하고, 159 매처로 아파트를 연결해 apartment_transaction에 UPSERT하며, 실패는 실거래 원장과 ingest_gap에 기록합니다.

## 🔧 주요 변경 사항

- AptTradeClient: 프로필 제거, fetch() 결과 객체, 장애·오류·건수 불일치 예외화, NODATA 처리, aptDong·cdealDay·umdNm 파싱
- TradeNormalizer: 새 dedup_key(aptSeq|계약일|면적 소수2자리 HALF_UP|층|aptDong), 해제일, 결손 분류
- batch/transaction: Partitioner·Reader·Processor·Writer(다중 VALUES UPSERT)·JobConfig, 실거래 원장 리스너
- 같은 키 쌍둥이는 Partition 단위로 해제 안 된 최고가 1건으로 고정
- docs/BATCH_INGEST.md 10절, docs/API.md 실거래 중복·정정 문구

## 🧩 변경 범위

- [ ] Frontend
- [x] Backend
- [ ] AI
- [ ] Database
- [ ] Infra / CI/CD
- [x] 문서
- [ ] 기타

## ✅ 테스트 결과

### 테스트 수행 여부

- [x] 변경 범위에 맞는 테스트를 완료했습니다.
- [ ] 테스트를 수행하지 못했습니다.

### 수행한 테스트

- 테스트 방법: ./gradlew test, ./gradlew postgresTest (Testcontainers)
- 테스트 환경: 로컬, Docker
- 테스트 결과: test 2,448건 실패 0, postgresTest 213건 실패 0

### 테스트하지 못한 항목

- 미수행 항목: 실제 공공데이터 API 응답 확인(cdealDay yy.MM.dd, NODATA 03, aptDong)
- 사유: 키 사용 승인 전, 실제 API 호출 금지
- 추후 확인 계획: 키 승인 후 실제 응답 1건으로 확인

## 📸 실행 결과 또는 화면

해당 없음

## 🗄️ DB 및 API 변경

- [ ] DB 스키마 변경
- [ ] Flyway 마이그레이션 추가
- [ ] API 요청 또는 응답 변경
- [x] Swagger 또는 API 명세 수정
- [ ] 해당 없음

변경 내용: API.md 실거래 목록 문구만(응답 계약 불변, 재적재 이후 적용).

## ⚠️ 리뷰 시 확인할 부분

- 쌍둥이 거래 고정 규칙(해제 안 된 최고가)
- 실제 응답 가정 3개(cdealDay, NODATA 03, aptDong)
- 재적재 전 dataload-tx 실행 금지(BATCH_INGEST 7절)
- 157~161이 같은 파일을 고쳐 커밋 분리 필요
