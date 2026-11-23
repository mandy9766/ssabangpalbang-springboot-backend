# 계약·스펙 검토 (S15P31F104-162 + 163) — contract-reviewer 보고 요약 (오케스트레이터가 저장)

BLOCKER 0 / MAJOR 1 / MINOR 8. 162·163 AC 전부 충족(테스트 근거). 확인됨: 재시작 판정 순서, 같은 JobParameters 재시작, 동시 실행 차단(STARTING 커밋 시점 소스 확인 → 경쟁 구간 없음), 기동 정리 범위, runKey 생성, 운영 경로 전부 IngestJobRunner 경유(JobLauncher 직접 호출 없음), 내부 API 인증(SHA-256 + MessageDigest.isEqual 상수 시간, 토큰 로그 없음, toString 가림), /internal 외부 미노출(nginx location / 404, app 127.0.0.1), 202/409/404/400/401과 API.md 일치, BatchRunProperties 바인딩 충돌 없음, .env.prod.example 값 비어 있음.

## MAJOR
- M1 exec/README.md:547이 PUBLIC_DATA_SERVICE_KEY를 "운영 미주입·dataload 전용"으로 적고, 5.1 표(538-556)에 BATCH_INTERNAL_TOKEN·BATCH_SCHEDULE_* 행이 없음. 운영자가 문서대로 채우면 내부 API 401, 키 비면 아파트·실거래 Partition 전부 실패.

## MINOR
- m1 파이프라인 폴링(jobExplorer.getJobExecution) 중 일시 DB 오류 한 번이면 실거래 단계가 조용히 빠짐(IngestJobRunner.java:294-296, 335-345). 실거래 JobInstance가 없어 restart NOT_FOUND → 파이프라인 재실행 시 아파트 Job(~6,800회) 반복, 일 한도 초과 위험. 폴링 재시도 권장.
- m2 메타가 STARTED로 고착되면(기동 정리 실패, 마지막 update 실패) 재기동 외 해소 방법 없음, awaitFinished 무한 대기, 정리 실패 로그에 SQLState 없음. 문서화 + SQLState 로그.
- m3 BATCH_SCHEDULE_CRON=(빈 값) + 스케줄 켜면 @Scheduled placeholder가 ""라 기동 실패(IngestScheduler.java:31,50). 운영 compose는 :- 기본값이라 영향 없음.
- m4 스펙 해석 확인: 아파트 Job 전체 실패(키 누락 등)여도 실거래 실행(IngestJobRunner.java:275-283). 스펙은 "일부 Partition 실패"만 명시.
- m5 실행기 등록 거절(TaskRejectedException, 종료 중) 시에도 STARTED(202) 반환(IngestJobRunner.java:162-170).
- m6 ALREADY_RUNNING의 jobExecutionId가 null일 수 있는데 RunResult javadoc·BATCH_INGEST.md:745는 항상 있다고 기술(API.md는 맞음).
- m7 /status latestRun이 "가장 최근 등록 실행" 기준이라 어제 runKey restart 후 오늘 결과가 가려짐(IngestStatusQueryRepository.java:66-81).
- m8 낡은 문서·주석: BATCH_INGEST.md:725(startNew), :734(삭제된 dataload 예), :198,207,252,375,474-475("163에서 제거될 때까지"), ERD.md:324, DemoSeedRunner.java:20, DemoSeedProperties.java:11.

## 범위 밖
- 관리자 재처리(161, 207)가 IngestJobRunner 잠금 밖(deferred 있음).
- /status failedPartitions가 아파트+실거래 합계라 재처리 Step 실패와 구분 불가.
- 하네스 문서 batch-ingest.md 낡음. 저장소 밖 배포(Jenkins, 서버 .env.prod) 확인 불가.
