# 수정 라운드 1 — backend-dev 변경 (S15P31F104-158)

대상: `04_contract-reviewer_findings.md` M1만. MINOR(m1~m6)와 범위 밖 항목은 건드리지 않았다.

## 변경 파일

| 경로 | 설명 |
|---|---|
| `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/dataload/client/AptTradeClient.java` | `RestClientException` 로그를 `ExternalApiException.from(EXTERNAL_API_FAILED, "실거래 API", e).getMessage()`로 교체(예외 클래스명·HTTP 상태·root cause 클래스명만 남음). XML 파싱 실패 로그는 `ExternalApiException.invalidResponse(...)`로 감싸 예외 클래스명만 남김. 실패 시 `null` 반환 → `find()` 빈 리스트 반환 동작은 그대로(예외를 던지지 않음). `API_NAME` 상수와 `ErrorCode` import 추가 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/apartment/dataload/client/AptTradeClientTest.java` | 테스트 2개 추가(Logback `ListAppender`, `KafkaReportRequestAdapterTest`와 같은 방식) |

### 추가 테스트

- `doesNotLogServiceKeyWhenRequestFails`: 가짜 키 `fake-trade-service-key-0000`으로 클라이언트를 만들고, 요청 URL에 키가 있는지 `requestTo`로 확인한 뒤 응답 생성 단계에서 `SocketTimeoutException`을 던진다. RestTemplate이 이를 키가 든 URL 메시지의 `ResourceAccessException`으로 감싸는 실제 경로를 탄다. 확인: 결과는 빈 리스트, 로그 1건, 메시지에 `ResourceAccessException`·`SocketTimeoutException`이 있고 키 값과 `serviceKey` 문자열은 없으며, throwable도 붙지 않는다.
- `logsOnlyExceptionTypeWhenXmlParsingFails`: 깨진 XML 응답. 결과는 빈 리스트, 로그에 `SAXParseException` 클래스명만 있고 키는 없으며 throwable도 없다.

변경 전 코드였다면 첫 테스트의 메시지는 `I/O error on GET request for "...serviceKey=fake-trade-service-key-0000...": Read timed out` 형태라서 `doesNotContain` 단계에서 실패한다.

## 실행한 테스트

- `cd backend && ./gradlew test --tests 'com.ssafy.ssabangpalbang.apartment.dataload.client.AptTradeClientTest'`
  → BUILD SUCCESSFUL, 8개 테스트(기존 6 + 신규 2), 실패 0, 에러 0, 스킵 0
- `cd backend && ./gradlew test` (기본, postgres·stt-kafka-e2e 태그 제외)
  → BUILD SUCCESSFUL, 348개 suite, 2293개 테스트, 실패 0, 에러 0, 스킵 37

`postgresTest`는 돌리지 않았다(이번 변경에 스키마·쿼리 변경 없음).

## 스펙과 다르게 한 결정

없음. `ExternalApiException`은 로그 메시지를 안전하게 만드는 데만 쓰고 던지지 않는다. dataload-tx 동작(실패하면 빈 결과)을 유지하라는 지시를 따랐다.

## 다른 레이어 요청 / 남은 이슈

- 없음. 리뷰에서 범위 밖으로 둔 `ApartmentDataLoadService:68,119` / `ApartmentTransactionDataLoadService:73,143`의 `getMessage()` 로그는 지시대로 손대지 않았다(163에서 처리).
