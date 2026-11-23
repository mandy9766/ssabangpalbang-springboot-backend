## 📌 관련 작업

- Jira: S15P31F104-158
- 관련 이슈: 157(선행), 163(후속)

## 📝 작업 요약

ApartmentSyncJob을 구현했습니다. 구(lawd_code)별 Partition으로 K-apt 목록·기본정보·좌표를 조회해 apartment를 UPSERT하고, 실패는 작업 원장과 ingest_gap에 기록합니다. 기존 dataload 동작은 유지합니다.

## 🔧 주요 변경 사항

- 공공데이터·카카오 클라이언트를 프로필 비의존 공용 RestTemplate(타임아웃 5s/15s)로 정리, 키가 없는 ExternalApiException 도입
- batch/apartment(Partitioner·Reader·Processor·Writer·JobConfig), batch/ledger, batch/gap
- 외부 호출 단위 재시도(retry-limit=3, 첫 호출 포함), chunk 1000
- AptTradeClient 실패 로그에서 serviceKey 노출 제거
- docs/BATCH_INGEST.md 8절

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

- 테스트 방법: ./gradlew test, ./gradlew postgresTest
- 테스트 환경: 로컬, Docker
- 테스트 결과: test 2293건 실패 0, postgresTest 167건 실패 0(마지막 수정 전 실행)

### 테스트하지 못한 항목

- 미수행 항목: 실제 공공데이터·카카오 API 실행, local 프로필 실기동, 마지막 수정 후 postgresTest 재실행
- 사유: 외부 API 호출 금지, 수정이 스키마·쿼리와 무관
- 추후 확인 계획: 163에서 운영 설정 후 실데이터로 확인

## 📸 실행 결과 또는 화면

해당 없음

## 🗄️ DB 및 API 변경

- [ ] DB 스키마 변경
- [ ] Flyway 마이그레이션 추가
- [ ] API 요청 또는 응답 변경
- [ ] Swagger 또는 API 명세 수정
- [x] 해당 없음

## ⚠️ 리뷰 시 확인할 부분

- retry-limit 의미, kaptCode·kaptName 빈 값 처리(미결정)
- 기존 단지는 현재 좌표를 넘겨 UPSERT(Postgres NOT NULL 선검사 때문)
- 157 변경과 같은 작업 트리에서 작업됨
