# 158 요약
Task: 스펙 [backend]·[docs] 전부 완료(클라이언트 공용화·ExternalApiException, batch/apartment·ledger·gap·support, 설정, 테스트, BATCH_INGEST.md 8절). AC 9개 충족(기본 프로필 기동 AC는 test 프로필 H2로 간접 확인).
테스트: qa-runner ./gradlew test 2291 실패 0, postgresTest 167 실패 0. M1 수정 후 dev 보고: test 2293 실패 0(postgresTest 재실행 안 함, 스키마·쿼리 변경 없음).
리뷰: BLOCKER 0, MAJOR 1(AptTradeClient serviceKey 로그 노출) 수정 완료, MINOR 6 미수정.
미해결(사람 결정): m1 retry-limit 의미(총 3회 vs 추가 3회), m3 kaptCode 없는 항목 처리, m4 kaptName 빈 값 처리(둘 다 Ask First). m2/m5/m6 보완 후보.
미실행: 실제 API 수동 실행, local 프로필 실기동.
후속: 163에서 운영 설정(service-key, kakao key)과 커넥션 점유 재판단.
