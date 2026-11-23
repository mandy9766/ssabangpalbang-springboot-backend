# 라운드 3: 사용자 결정 U1 반영 + 13.3 절차 수정 (backend-dev, 2026-10-22)

커밋하지 않음. Writer·`TradeNormalizer`·Job 코드 변경 없음. 바뀐 동작은 점검 SQL I5 조건 하나뿐.

## U1 (저장 거래 + 같은 키 PARSE_ERROR, A안)

| 파일:행 | 변경 |
|---|---|
| backend/src/main/resources/db/ops/batch_ingest_consistency_check.sql:116-128 | I5에 `AND g.reason_code <> 'PARSE_ERROR'` 추가(조건: PENDING + PARSE_ERROR + 같은 키 저장 행만 제외), 앞 주석 2줄에 U1 근거. 형식 규칙(쿼리 앞 주석 여러 줄 허용, 문자열 안 `;`·`--` 없음) 유지 |
| backend/src/test/.../batch/integration/IngestConsistencyCheckerPostgresTest.java:194, 204 | 새 테스트 2건: 저장 행 + 같은 키 `PARSE_ERROR` PENDING → I5 0행 / 저장 행 + 같은 키 `APARTMENT_NOT_FOUND` PENDING → I5 위반 1행(detail `reason_code=APARTMENT_NOT_FOUND`). `pendingGap(gapKey, reasonCode)` 오버로드 추가(기존 1인자 메서드는 그것을 호출) |
| backend/src/test/.../batch/integration/IngestPipelineIntegrationPostgresTest.java:695 | 새 테스트 `u1_…`: 정상 수집으로 저장 → 같은 키 PARSE_ERROR만 오는 재수집(행 값 그대로, PARSE_ERROR PENDING, 원장 matched 0·gap 1, 점검 위반 0) → 정상 값 재수집(결손 RESOLVED·`BATCH`, PENDING 0, 실거래 1행, 위반 0). 클래스 Javadoc :122에 `u1_*` 한 줄 |
| docs/BATCH_INGEST.md:676-681 (10.7) | "결정 필요" 항목을 "사용자 결정 U1(2026-10-22)"로 교체: 행 유지, PENDING 유지(응답 깨짐 신호), Writer·Normalizer 그대로, D2 떼어내기는 매칭 실패만, 정상 값이 오면 기존 UPSERT 경로로 RESOLVED, I5 예외 |
| docs/BATCH_INGEST.md:651 (10.5) | "(10.7 한계)" → "(10.7, 사용자 결정 U1)" |
| docs/BATCH_INGEST.md:1115 (14.2 I5) | "남은 알려진 경우" 문장을 PARSE_ERROR 예외(U1) 설명으로 교체 |
| docs/review/BATCH_INGEST_VERIFICATION.md:7, 24, 70, 78, 100-103, 124-128, 318 | 상태 줄에 U1, 1절 I5 비고에 예외, 2.1 표에 `u1_…` 행, 2.2 표에 I5 U1 예외, 2.3에 이번 재실행 결과(전체 회귀 표는 변경 전 결과임을 명시), 4절 끝 "남은 알려진 경우(결정 필요)" → "사용자 결정 U1(2026-10-22, A안)", 6절 끝 정리. 6행 "같은 날 결정 D3" → "2026-10-21 결정 D3"(U1 추가로 날짜가 모호해짐) |
| docs/review/spec-batch-ingest-verification.md:109 | Spec Change Log에 U1 항목(오케스트레이터 지시 목록 밖, 164 스펙의 I5 정의가 바뀌어 추가) |

## 13.3 절차 (아파트 Partition 모두 실패한 날)

| 파일:행 | 변경 |
|---|---|
| docs/BATCH_INGEST.md:965-970 (13.3) | 조치를 "원인(키 등)을 고친 뒤 `restart` 없이 새 파이프라인만 실행"으로. restart 후 새 파이프라인이면 아파트 Job 2회로 일 한도 초과 위험 명시, 실패 runKey의 아파트 원장·실행은 FAILED로 남는 게 정상(I3·I4 위반 아님) |
| docs/BATCH_INGEST.md:997 (13.4 표), 1062 (13.7 1단계) | 같은 조치로 맞춤 |
| docs/BATCH_INGEST.md:1047-1048 (13.6 `/status` 해석) | "failedPartitions > 0이면 restart" 앞에 D3 경우는 restart 하지 않고 새 파이프라인만이라는 항목 추가 |
| docs/BATCH_INGEST.md:1069-1071 (13.7 5단계) | `apartmentStatus=FAILED`·`transactionStatus=null`이면 restart 대신 4단계 파이프라인 새로 실행 |
| exec/README.md:547 | 라운드 2 문구(restart + 새 파이프라인/정기 실행) → restart 없이 새 파이프라인만, 이유 한 줄 |
| docs/API.md:34356-34360 | 같은 조치로 교체, 마지막 문장(STOPPED 등)은 별도 bullet로 분리 |

## 실행한 명령

- 시작 전 java 프로세스 확인: GradleDaemon 2, Gradle Worker Daemon(컴파일러) 2, Gradle Test Executor 없음. Docker 29.9.1 응답.
- `cd backend && ./gradlew compileJava compileTestJava test --tests '...IngestConsistencyCheckSqlFormatTest' postgresTest --tests '...IngestConsistencyCheckerPostgresTest' --tests '...IngestPipelineIntegrationPostgresTest'` → BUILD SUCCESSFUL(1m 47s), 2026-10-22 09:50 KST
  - IngestConsistencyCheckSqlFormatTest 3건 / 실패 0 / 건너뜀 0
  - IngestConsistencyCheckerPostgresTest 12건 / 실패 0 / 건너뜀 0(새 I5 2건 포함)
  - IngestPipelineIntegrationPostgresTest 17건 / 실패 0 / 건너뜀 0(새 `u1_…` 포함)
- 테스트 클래스 Javadoc 한 줄 추가 후 `./gradlew compileTestJava` → BUILD SUCCESSFUL.
- 전체 회귀(`test`, `postgresTest` 전체)는 돌리지 않음(오케스트레이터 몫).

## 결정·참고

- 통합 테스트에 U1 재현 테스트는 원래 없었다(askFirst* 중 해당 없음, 4절·10.7은 문서 기술뿐). 그래서 긍정 테스트 `u1_…`를 새로 추가했다. 이 테스트의 중간 `assertNoViolations`는 이전 I5 SQL이었다면 실패하므로 예외 조건이 실제로 필요함을 함께 확인한다.
- BATCH_INGEST_VERIFICATION.md는 I5 SQL 원문을 싣지 않고 설명만 있어, 설명과 4절에 SQL 조건(`AND g.reason_code <> 'PARSE_ERROR'`)을 그대로 적었다. SQL 정본은 ops 파일 하나다.
- 160 스펙(spec-transaction-sync-job.md) Change Log에는 U1을 적지 않았다. 동작 변경이 없어서다. 필요하면 오케스트레이터가 판단.
- 범위 밖이라 그대로 둔 낡은 문구: IngestConsistencyCheckerPostgresTest 클래스 Javadoc "Flyway(V39까지)"(실제로는 전체 마이그레이션, V40 포함).
