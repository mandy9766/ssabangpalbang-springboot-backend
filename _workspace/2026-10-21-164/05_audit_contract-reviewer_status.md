# 162·163·164 리뷰 지적 해소 상태 감사 (contract-reviewer, 2026-10-22, 오케스트레이터가 저장)

배경: 10-21 17:30~17:47 수정 라운드(세션 s15p31f104-27 측)가 세션 종료로 끊겼고 10-22 09:17~09:23 재개 후 중단됨. 05_round1 보고서 없음. 사용자 결정 D1(164 M4), D2(164-B, V40 소프트 삭제), D3(163 m4) 반영됨.
테스트(10-22 09:02~09:10): test 2,491/0, postgresTest 286/0 (04b_qa-runner_full-report.md).

## 판정 요약
지적 25건: 해소 21, 부분 해소 1(162 m8), 미해소(범위 밖·deferred) 3.
- 해소: 162 M1, m1~m7 / 164 M1~M4, m1~m4 / 164-A, 164-B(D2), 164-D
- 부분: 162 m8 — BATCH_INGEST.md:271-272, 548-549 "수동 확인(163 전): JobLauncher 직접 실행"이 12.5와 불일치
- 범위 밖: 관리자 재처리 잠금 밖(deferred), failedPartitions 합계(deferred), 하네스 batch-ingest.md 낡음(U3)
- docs/review/spec-batch-restart.md는 존재하지 않음(162 03 보고서의 잘못된 경로). 정본은 spec-ingest-job-restart.md.

## 새 문제 (끊긴 라운드 잔여)
| ID | 등급 | 내용 | 조치 |
|---|---|---|---|
| N1 | MAJOR | D3 미반영 문서: BATCH_INGEST.md:981, exec/README.md:547("비면 아파트·실거래 Partition 모두 실패"), API.md:34354-34355(전체 실패 시 실거래 미실행 누락) | 세 곳을 D3 기준으로 |
| N2 | MINOR | 규칙 삭제로 떼어낸 결손 payload에 legal_dong_code NULL이면 umdCd 없음 → 매처 umdCd 검사가 수동 규칙보다 먼저라 규칙 재생성해도 재처리 INVALID_FIELD. 문서는 "다시 저장·RESOLVED"로 단정 | 문서 예외 명시 또는 처리 결정 |
| N3 | MINOR | VERIFICATION.md 내부 참조 오류(:6 D3, :94, 5.3 I9 단계), spec-batch-ingest-verification.md:108 "12.4"→12.3 | 참조 수정 |
| N4 | MINOR | 테스트 주석의 미정의 라벨 A1·A3·D2-3(IngestPipelineIntegrationPostgresTest:121,668,702,780), 162 03 보고서 잘못된 경로 | 정의된 ID로 |
| N5 | MINOR | BatchInternalController:67 400 설명 누락(종료 중 거절·runKey 소진), PipelineResult Javadoc·API.md:34388 ALREADY_RUNNING id null 경우 일부 누락 | 설명 보강 |
| N6 | MINOR | BATCH_INGEST.md:207 V38·V39→V38~V40, ERD.md:174-175 목록에 V40 없음, :279 chunk 문구 vs application.yaml:78 | 문구 정리, chunk는 U2 |
| N7 | MINOR | deferred-work: 163 runKey 항목은 구현됨(삭제), U1·U4·207 RuleDeletionService 연결 미등록 | 갱신 |

## 사용자 결정
U1 저장 거래 + 같은 키 PARSE_ERROR(I5 위반 지속) / U2 아파트 chunk-size 1000 유지 여부 / U3 하네스 batch-ingest.md 갱신 / U4 리허설 전 V38~V40 정렬(리허설 시점 결정)

## AC
162·163 전부 충족, 164 AC1~3·5 충족, AC4(실측 리허설)는 의도된 대기.
