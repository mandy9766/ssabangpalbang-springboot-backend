# 162·163·164 감사 잔여 수정 라운드 2 (backend-dev, 2026-10-22)

입력: 05_audit_contract-reviewer_status.md, 04_contract-reviewer_findings.md, ../2026-10-21-162/04_contract-reviewer_findings.md.
커밋하지 않음. 동작 코드 변경 없음(Swagger 설명 문자열·Javadoc·테스트 주석만).

## 항목별 변경 (파일:행은 수정 후 기준)

| 항목 | 파일:행 | 변경 |
|---|---|---|
| N1 | docs/BATCH_INGEST.md:992 | 13.4 표 `PUBLIC_DATA_SERVICE_KEY`: "아파트·실거래 Partition 모두 실패" → 아파트 Partition 모두 실패·실거래 미실행(13.3 D3), `/status` 모양(13.6), 조치는 13.3 |
| N1 | docs/BATCH_INGEST.md:1056 | 13.7 1단계 키 누락 문장에 "13.3 D3, 조치도 13.3" |
| N1 | exec/README.md:547 | 5.1 표: D3 기준 + `/status` 모양 + 13.3 조치(아파트 같은 runKey restart, 실거래는 새 파이프라인/다음 정기 실행) |
| N1 | docs/API.md:34354-34359 | 파이프라인 처리 기준: 일부 실패면 실행 / 모든 Partition 실패·Partition 전 실패면 미실행(D3), `/status` 모양, BATCH_INGEST 13.3·13.6 조치 |
| N2 | docs/BATCH_INGEST.md:517-521 | 9.7에 "예외(재처리로 풀리지 않음)" 항목: legal_dong_code NULL/비정상 → umdCd 없음 → 규칙 재생성해도 INVALID_FIELD(retry_count+1), 그 월 재수집으로만 해소. 코드 변경 없음 |
| N2 | docs/BATCH_INGEST.md:727-728 | 11.2 같은 결손 설명에 예외 한 줄(9.7 예외 참조) |
| N2 | backend/.../batch/matching/ApartmentMatchRuleDeletionService.java:43-46 | 클래스 Javadoc에 예외 문단 |
| N2 | docs/review/spec-ingest-gap-reprocess.md:116 | Change Log D2 문장 끝에 예외 한 줄 |
| N3 | docs/review/BATCH_INGEST_VERIFICATION.md:6-9 | "D1·D2·D3" → "D1·D2, 결함 수정 164-A·164-D", D3는 163 결정이라 BATCH_INGEST 13.3에 있다고 명시 |
| N3 | docs/review/BATCH_INGEST_VERIFICATION.md:95-98 | 없는 위치("5절 회귀 결과 표 아래 메모") 참조 삭제, 회귀 이후 바뀐 Java 텍스트 목록(이번 라운드 포함)과 compile 확인만 했다는 사실로 교체 |
| N3 | docs/review/BATCH_INGEST_VERIFICATION.md:252 | 5.3 I9 행 "5.2-5" → "5.2 6단계 스냅샷, 8단계 비교" |
| N3 | docs/review/BATCH_INGEST_VERIFICATION.md:23,26,217,307,308,310 | 이 문서에 없는 절 번호(7절·12.4)를 "BATCH_INGEST 7절/12.4"로 한정, 310 "결함 수정 164-A·164-D" |
| N3 | docs/review/spec-batch-ingest-verification.md:108 | "BATCH_INGEST 10.5·9.2·12.4" → "10.5·9.2·9.7·12.3"(164-D는 12.3) |
| N4 | backend/src/test/.../batch/integration/IngestPipelineIntegrationPostgresTest.java:121,668 | "결함 수정 A1·A3" → "결함 수정 164-A·164-D" |
| N4 | 같은 파일:702 | "(D2-3)" → "(D2, BATCH_INGEST 10.5 재수집 떼어내기)" |
| N4 | 같은 파일:780 | "// A1:" → "// 164-D:" |
| N5 | backend/.../batch/web/BatchInternalController.java:67-69 | pipelines 400 Swagger 설명: 기간 오류 + 그날 runKey(999개) 소진 + 서버 종료 중 실행기 거절(data.status=INVALID, 아무것도 실행 안 함) |
| N5 | backend/.../batch/run/PipelineResult.java:10-13 | jobExecutionId Javadoc: ALREADY_RUNNING null 경우에 아파트 Job 등록 단계 `JobExecutionAlreadyRunningException`(IngestJobRunner.java:192-193) 추가 |
| N5 | docs/API.md:34392 | pipelines 409 행: jobExecutionId 없음 경우에 `JobExecutionAlreadyRunningException` 추가 |
| N5 | docs/BATCH_INGEST.md:1001 | 13.5 요약 표 pipelines 400에 runKey 소진 추가(API.md·Swagger와 일치) |
| N6 | docs/BATCH_INGEST.md:207 | "V38·V39" → "V38~V40" |
| N6 | docs/ERD.md:176 | 배치 적재 마이그레이션 목록에 V40 추가 |
| N6 | docs/BATCH_INGEST.md:282 | "API 서버 안에서 실행하게 되면(163) 낮춘다" 삭제 → "app 안에서 돌지만 1000 유지(2026-10-22 사용자 결정, 커넥션 점유는 감수)". application.yaml:78 값은 그대로 |
| 162 m8 | docs/BATCH_INGEST.md:271-275 (8.1) | "수동 확인(163 전): JobLauncher 직접 실행" → 복제본 + 내부 API 파이프라인, 실패는 같은 runKey restart, JobLauncher 직접 실행 금지(12.5). 아파트 단독 실행 경로가 없고 파이프라인이 실거래까지 돌므로 7절 정리 전 DB 금지 명시 |
| 162 m8 | docs/BATCH_INGEST.md:556-559 (10.1) | 같은 방식으로 파이프라인(한 달)·restart 기준으로 교체 |
| 162 m8 | docs/BATCH_INGEST.md:903-904 (12.6) | "(162 미실시, 163 이후)" → 163 이후 내부 API로 가능, 아직 미실시 |

## 반쯤 된 문서 점검

- docs/BATCH_INGEST.md(1,114행) 전체 읽음: 깨진 문장·끊긴 표·중복 절 없음(제목 중복 검사 0건, CR 0). 낡은 문구만 위 표대로 고침.
- docs/review/BATCH_INGEST_VERIFICATION.md(307행) 전체 읽음: 표·코드 블록 모두 닫혀 있고 중복 절 없음. 깨진 것은 N3의 참조 오류와 6-9행 줄바꿈(긴 줄 재정렬)뿐이었음.

## 실행한 명령

- Gradle Test Executor 실행 여부 확인(Get-CimInstance java.exe): GradleDaemon 2개·컴파일러 GradleWorkerMain 1개만 있고 Test Executor 없음.
- `cd backend && ./gradlew compileJava compileTestJava` → BUILD SUCCESSFUL(16s). 테스트는 실행하지 않음(문자열·Javadoc·주석만 변경).

## 손대지 않은 것

- U1(저장 거래 + 같은 키 PARSE_ERROR) 관련 문구(BATCH_INGEST 10.7, VERIFICATION 4절 끝), docs/deferred-work.md(N7), .claude/, CLAUDE.md, 다른 _workspace 파일.

## 남은 이슈 / 오케스트레이터 확인 요청

- BATCH_INGEST 13.3의 키 누락 조치("아파트 Job 같은 runKey restart, 실거래는 새 파이프라인 또는 다음 정기 실행")를 같은 날 그대로 따르면 restart와 새 파이프라인 양쪽에서 아파트 Job이 돌아 기본정보·상세 API 약 6,800회 × 2가 되어 일 한도(10,000)를 넘을 수 있다. 이번 라운드는 지시대로 13.3 문구에 맞추기만 했다. "같은 날이면 새 파이프라인만 실행(아파트도 다시 돈다), restart는 실거래를 다음 정기 실행에 맡길 때만" 같은 정리가 필요한지 사용자·오케스트레이터 결정 필요.
- N7(deferred-work 갱신)은 오케스트레이터 몫이라 손대지 않음.
