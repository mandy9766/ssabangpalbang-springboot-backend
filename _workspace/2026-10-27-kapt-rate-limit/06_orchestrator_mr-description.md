## 📌 관련 작업

- Jira: S15P31F104-158 [BATCH-002] 아파트 단지 적재 Job(ApartmentSyncJob) 후속 수정
- 관련 이슈: S15P31F104-164(실측 리허설에서 발견), S15P31F104-156(배치 에픽)

## 📝 작업 요약

develop의 아파트 동기화가 폐기된 K-apt API(`AptListService3`·`AptBasisInfoServiceV4`)를 불러 운영에서 항상 실패하는 문제를 고쳤습니다. 10/23 리허설에서 만든 V4·V5 교체 커밋이 push·MR 없이 남아 있던 것을 최신 develop에 옮기고, K-apt V5가 빠른 연속 호출을 게이트웨이 오류(04)로 거부하는 문제를 호출 간격 분리(기본 2초)로 해결했습니다.

## 🔧 주요 변경 사항

- (커밋 1, 10/23 작성분 이전) K-apt 단지목록 `AptListService4/getSigunguAptList4`, 기본·상세정보 `AptBasisInfoServiceV5/getAphus{Bass,Dtl}InfoV5`로 교체, API 주소를 `dataload.kapt-*-url`·`apt-trade-url` 설정으로 분리
- (커밋 1) HTTP 200 게이트웨이 오류 봉투(`OpenAPI_ServiceResponse`)를 외부 API 오류로 처리: 01·02·04·05 재시도, 그 밖은 즉시 실패. "단지 없음" 결손은 정상 헤더에 단지 정보가 비었을 때만
- (커밋 2) `dataload.kapt-request-delay-ms`(`DATALOAD_KAPT_REQUEST_DELAY_MS`, 기본 2000) 추가: K-apt 단지목록·기본정보 클라이언트만 사용, 실거래·카카오는 기존 `dataload.request-delay-ms`(120) 유지
- 문서: BATCH_INGEST.md 8.2(설정·근거·서울 전체 소요), 검증 문서 원인 재판정, exec/README 환경변수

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

- 테스트 방법: `./gradlew compileJava compileTestJava`, `./gradlew test --tests '*DataLoadProperties*' --tests '*AptListClient*' --tests '*AptBasisInfoClient*' --tests '*AptTradeClient*' --tests '*ApartmentSyncProcessor*'`, 로컬 실제 공공데이터 API로 강남구(11680) 파이프라인 실행
- 테스트 환경: 로컬 Windows, JDK 17, 로컬 PostgreSQL·Redis·Kafka, 공공데이터포털 개발 키
- 테스트 결과: 컴파일 성공, 관련 단위 테스트 80건 통과. 실측: V4·V5 + K-apt 간격 2초로 강남구(11680) 파이프라인 runKey 20261027_005 성공(API 재시도 0회). 아파트 Job 15:22~15:38(16분): K-apt 단지 235건, 신규 2·갱신 6·결손 2(BASIC_INFO_NOT_FOUND 1, GEOCODING_FAILED 1). 실거래 Job 2026-07~10(9초): 수신 442, 저장 383(ROAD_ADDRESS 376·NAME 7), 미매칭 55(APARTMENT_NOT_FOUND 48·REVIEW_REQUIRED 7), 원문 442. 실거래 API는 0.12초 간격 30회 연속 호출 모두 정상(간격 유지 근거)

### 실측 근거 (2026-10-27)

| 상황 | 결과 |
|---|---|
| develop 그대로(V3 단지목록) | 400 `NO_OPENAPI_SERVICE_ERROR`(폐기) |
| V4·V5 + 간격 0.12초 | V5 기본·상세에서 게이트웨이 04가 이어져 재시도 3회·10회 모두 소진, 아파트 Job FAILED(3회) |
| 직접 호출 간격 0.15초 | 강남구 231건 전부 04 |
| 간격 약 1초 | 약 70% 성공 |
| 간격 3초 | 10/10 성공(앞서 "계속 실패"로 분류된 단지 포함) |
| 배치 간격 2초(강남구 전체) | 단지 235건 × 기본·상세 호출, 게이트웨이 04 0회 |
| 실거래 API 0.12초 30회 연속 | 30/30 정상 |
| 같은 시각 실거래 API(RTMS) | 정상 |

### 테스트하지 못한 항목

- 미수행 항목: 전체 `test`·`postgresTest` 스위트, 서울 25개 구 전체 실행
- 사유: 변경이 공공데이터 클라이언트·설정에 한정되고, 서울 전체는 약 3~4시간 소요
- 추후 확인 계획: CI 전체 실행, 운영 재적재 시 원장으로 확인

## 📸 실행 결과 또는 화면

해당 없음

## 🗄️ DB 및 API 변경

- [ ] DB 스키마 변경
- [ ] Flyway 마이그레이션 추가
- [ ] API 요청 또는 응답 변경
- [ ] Swagger 또는 API 명세 수정
- [x] 해당 없음

변경 내용: 외부 공공데이터 API 주소·호출 간격 설정만 변경. 새 환경변수 `DATALOAD_KAPT_REQUEST_DELAY_MS`(선택, 기본 2000).

## ⚠️ 리뷰 시 확인할 부분

- 서울 전체 아파트 동기화가 약 6,800회 × 2초 ≈ 3~4시간으로 늘어납니다. 아파트 Chunk가 구 하나당 최대 약 15분 DB 커넥션을 잡습니다(U2 결정의 "수 분 점유" 전제보다 김 — 재판단 필요 시 의견 주세요).
- `DATALOAD_KAPT_REQUEST_DELAY_MS`에 빈 값을 넣으면 바인딩 오류로 기동하지 않습니다. 운영 compose에 추가할 때는 `${DATALOAD_KAPT_REQUEST_DELAY_MS:-2000}` 형태로 넣어야 합니다(지금은 전달하지 않아 기본값 사용).
- K-apt 쪽 제한 규칙은 공개돼 있지 않아 2초는 실측값입니다. 운영에서 04가 다시 보이면 환경변수로 올립니다.

## ☑️ 최종 체크리스트

- [x] 최신 develop 내용을 현재 브랜치에 반영했습니다.
- [x] 로컬 빌드 또는 실행에 성공했습니다.
- [x] 변경 범위에 맞는 테스트를 수행했습니다.
- [x] 불필요한 디버깅 코드와 주석을 제거했습니다.
- [x] 비밀번호, 토큰, 인증서 등 비밀정보를 포함하지 않았습니다.
- [x] 필요한 문서와 API 명세를 함께 수정했습니다.
- [x] MR 제목과 커밋 메시지가 팀 컨벤션에 맞습니다.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
