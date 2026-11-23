# 계약·스펙 검토 (S15P31F104-158) — contract-reviewer 보고 요약 (오케스트레이터가 저장)

BLOCKER 0 / MAJOR 1 / MINOR 6. Acceptance 9개 충족(기본 프로필 기동 AC는 test 프로필 H2로 간접 확인). 기존 V*.sql 미수정, 픽스처 키는 가짜 값, ExternalApiException·원장 last_error_message·exit_message에 키 없음, 원장 카운터 등식·gap upsert·상태 전이 스펙 일치.

## MAJOR
- M1 AptTradeClient.java:115 가 `log.warn("... 실거래 API 조회 실패: {}", exception.getMessage())`로 ResourceAccessException 메시지(요청 URL의 serviceKey 포함)를 그대로 로그에 남김. 158이 공용 RestTemplate에 15s read 타임아웃을 적용해 dataload-tx에서 이 경로가 이전보다 쉽게 발생. 스펙 Never "서비스 키를 로그에 남기지 않는다" 위반. 수정: 예외 클래스명만 남기도록(ExternalApiException 변환 등), 118행 XML 파싱 쪽도 정리.

## MINOR
- m1 retry-limit=3을 총 3회 시도로 해석(스펙 문구 "재시도 3회"와 모호). 사람이 확정 후 Spec Change Log 기록. 간격이 request-delay-ms(120ms)뿐이라 429 재시도 효과 미미.
- m2 기본정보 API가 200+빈 본문이면 Optional.empty → 구 전체 BASIC_INFO_NOT_FOUND Gap 후 DONE(목록 클라이언트는 LIST_FETCH_FAILED). resultCode 없는 오류 JSON도 0건 DONE/Gap. (AptBasisInfoClient.java:93-95, AptListClient.java:63-80,120-122)
- m3 kaptCode 없는 목록 항목을 조용히 버려 fetched가 목록 건수와 달라짐. APARTMENT용 reason_code가 없어 Ask First. (ApartmentListItemReader.java:68-71)
- m4 kaptName이 비면 기존 단지도 파티션 전체 DB_ERROR(문서는 신규 단지만 기술). 처리 규칙은 Ask First. (ApartmentSyncWriter.java:53, BATCH_INGEST.md:356)
- m5 BATCH_INGEST.md 8.3(279, 284행)이 구현·8.4와 불일치.
- m6 "상세 없음 → 기존 값 유지"를 Processor 단위로 검증하는 테스트 없음.

## 해석 결정
2번(retry-limit)만 사람 확인 필요, 7번은 m3. 5번(gap 재관측 시 task_type·matcher_version 갱신)은 문제 없고 Spec Change Log 메모 권장. 나머지 충돌 없음.

## 범위 밖
- 주소 변경 단지의 좌표 재조회 실패 시 좌표가 영구히 오래된 값으로 남음(스펙 허용, Deferred "좌표 재조회 주기 강제"에 근거 추가 권장).
- 기존 ApartmentDataLoadService:68,119 / ApartmentTransactionDataLoadService:73,143의 getMessage() 로그(163에서 제거).
- 운영 환경 public-data.service-key·kakao.rest-api-key 매핑 없음(163/infra).
- Chunk 트랜잭션 동안 외부 호출로 커넥션 점유(스펙 허용, 163에서 재판단).
