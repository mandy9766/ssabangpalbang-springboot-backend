# 03 backend-dev changes — K-apt 호출 간격 분리 (S15P31F104-158 후속, 2026-10-27)

작업 위치: worktree `C:/Users/SSAFY/Desktop/pjt3/wt-kapt` (브랜치 `feature/S15P31F104-158-kapt-api-v5-rate-limit`, eca71e0 위). 커밋 안 함.

## 변경 파일

| 경로 | 설명 |
|---|---|
| `backend/src/main/java/.../apartment/dataload/DataLoadProperties.java` | `kaptRequestDelayMs`(기본 2000) 필드·getter/setter, 클래스 javadoc에 두 간격의 용도와 실측 근거 |
| `backend/src/main/java/.../apartment/dataload/client/AptListClient.java` | Spring 생성자가 `getKaptRequestDelayMs()` 사용, javadoc, 테스트용 package-private `delayMs()` |
| `backend/src/main/java/.../apartment/dataload/client/AptBasisInfoClient.java` | 위와 같음 |
| `backend/src/main/java/.../apartment/dataload/client/AptTradeClient.java` | 동작 변경 없음(`request-delay-ms` 유지). package-private `delayMs()`만 추가 |
| `backend/src/main/resources/application.yaml` | `dataload.kapt-request-delay-ms: ${DATALOAD_KAPT_REQUEST_DELAY_MS:2000}` + 주석 |
| `backend/src/main/resources/application-local.yaml` | `request-delay-ms: 120` 위에 "실거래·카카오용, K-apt는 application.yaml 값" 주석만. kapt 값은 넣지 않음(넣으면 환경변수 오버라이드가 막힘) |
| `backend/src/test/java/.../dataload/DataLoadPropertiesTest.java` | 기본값(120/2000), 두 값 독립 바인딩 테스트 2개 |
| `backend/src/test/java/.../dataload/client/AptListClientTest.java` | `usesKaptRequestDelayNotTradeDelay` (properties 생성자 → 2500) |
| `backend/src/test/java/.../dataload/client/AptBasisInfoClientTest.java` | 같은 테스트 |
| `backend/src/test/java/.../dataload/client/AptTradeClientTest.java` | `호출_간격은_K_apt_간격이_아니라_request_delay_ms를_쓴다` (→ 7) |
| `docs/BATCH_INGEST.md` | 8.2 표에 새 행, `request-delay-ms` 설명을 "실거래·카카오"로, 실측 근거·서울 전체 소요(약 6,800회 × 2초 ≈ 3~4시간) 글머리표 추가. chunk-size 행의 "수 분간"을 "≈ 15분(강남 231단지 기준)"으로, 12절 "수 분"을 "최대 십수 분"으로 |
| `docs/review/BATCH_INGEST_VERIFICATION.md` | 5.3 결함 3번(약 40% `04`) 아래 "2026-10-27 원인 재판정: 호출 간격(rate limit) — 간격 2초에서 해소" |
| `exec/README.md` | 5.1 환경변수 표에 `DATALOAD_KAPT_REQUEST_DELAY_MS` 행 |

## Task 완료

1. 설정 분리·기본 2000·환경변수 노출: 완료. 0 이하면 sleep 생략(기존 `delay()` 그대로).
2. 테스트: 완료. 기존 `delayMs` 생성자(`new AptListClient(rt, key, 0)` 등)는 시그니처 그대로라 영향 없음.
3. 문서: 완료.
4. 확인: 완료(아래).

## 실행한 검증

- `./gradlew compileJava compileTestJava` — 성공
- `./gradlew test --tests '*DataLoadProperties*' --tests '*AptListClient*' --tests '*AptBasisInfoClient*' --tests '*AptTradeClient*' --tests '*ApartmentSyncProcessor*'` — BUILD SUCCESSFUL, 80개 통과 / 실패 0
  (AptBasisInfoClient 16, AptListClient 15, AptTradeClient 21, DataLoadProperties 4, ApartmentSyncProcessor 24)
- 전체 스위트·postgresTest는 지시대로 안 돌림.
- 임시 확인(테스트에 넣지 않고 되돌림): `dataload.kapt-request-delay-ms=""` 바인딩은 `BindException`(기동 실패). 문서에 "숫자만, 빈 값 불가"로 적음.

## 결정·메모

- 카카오 지오코딩(`KakaoGeocodingClient`)은 기존대로 `request-delay-ms`를 쓴다(요구 범위 밖, 문서에 "실거래·카카오"로 명시).
- 간격 확인용으로 세 클라이언트에 package-private `long delayMs()` 접근자를 추가했다. 시간 측정 테스트보다 안정적이라 이 방식을 택함.
- `@SpringBootTest` postgres 테스트들은 `dataload.request-delay-ms=0`만 주지만 K-apt 클라이언트를 모두 `@MockitoBean`으로 대체하고,
  실제 클라이언트를 쓰는 곳(`ApartmentSyncJobPostgresTest` 299행, `IngestFixtures`, `ApartmentSyncProcessorTest`)은 `delayMs=0` 생성자라
  2초 기본값이 테스트 시간을 늘리지 않는다. 그래서 그 속성 목록은 건드리지 않았다.
- 소요 계산: 요청 문구는 "6,800단지 × 2호출 × 2초 ≈ 3~4시간"이었으나 그 식이면 약 7.6시간이다. `BATCH_INGEST.md` 13.4의 기존 수치가
  "기본·상세 합계 약 6,800회"(≈ 3,400단지)라 "약 6,800회 × 2초 ≈ 3.8시간"으로 적었다. 실제 서울 K-apt 단지 수가 6,800이면 문서를 7~8시간으로 고쳐야 한다(확인 필요).

## 다른 레이어 요청 / 남은 이슈

- infra: 운영 `infra/docker-compose.prod.yml`의 `app`에는 `DATALOAD_KAPT_REQUEST_DELAY_MS`를 전달하지 않는다(URL 변수와 같은 상태, 기본 2000 사용).
  운영에서 바꾸려면 compose에 추가해야 한다. 추가할 때 `${VAR:-}` 빈 값 전달은 기동 실패를 일으키므로 `${DATALOAD_KAPT_REQUEST_DELAY_MS:-2000}` 형태로.
- 아파트 Chunk가 구당 최대 약 15분 커넥션을 점유한다(U2 결정 "점유 감수"의 전제가 "수 분"이었음). 문제되면 별도 결정 필요.
