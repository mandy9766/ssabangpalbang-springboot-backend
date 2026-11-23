# 00 입력 — S15P31F104-55 [BE-016] core·GPS/후속 데이터 보존·삭제·로그 정책

- 실행일: 2026-10-29
- 요청자: mandy9766 (담당자)
- 사용자 지시: "스펙써봐" — 이번 실행은 **스펙 작성 단계까지**. 사용자 승인 전 구현 금지.
- 기준 커밋: develop 91b2f3a72b17bd9f6fd909090aaab3fcc84c9fb3
- 일정 제약: 11/17 18:00 KST 마감, 11/18 발표. S05는 신규 기능 금지(안정화).

## Jira 원문 (S15P31F104-55)

상태: 해야 할 일 / 우선순위 Highest / 에픽 S15P31F104-14 [F104-E14] AI 운영 기반·보안·현행 계약 검증 / 스프린트 F104 S02
라벨: area-platform, nonfunctional, play-launch, release-common, req-be-016, required-scope
링크: blocks 64(BE-018 지표 수집, jaemyungp47, To Do), blocks 172(BE-040 상담·견적 문의, jaemyungp47, To Do), blocks 221(INF-007 관리자 웹 배포·증빙 비공개 저장, mandy9766, To Do); relates 29, 57, 64, 93(보류 구BM), 267
댓글: 없음

### 목적·기대 결과
출시 버전에서 실제 처리하는 자료별 보존·파기·로그 범위를 정하고 구현과 일치시킨다.

### 처리 범위
* core는 계정·관심·세션·실제 서버/SDK 로그를 목록화하고 보존·삭제·접근 주체를 정한다.
* gps/후속은 좌표·원본/비식별 사진·OCR/캡션·임시 음성·RAG/파생본·업체 문의/동의 자료를 실제 활성 범위별로 확장한다.
* 비채택 금융/대출 입력 등 미사용 기능은 현재 수집 대상으로 기재하지 않는다.
* 정확 좌표·질문/음성 원문·소득·토큰·서명 URL 등을 일반 로그에 불필요하게 남기지 않는다. 123/124/127/150과 계약을 맞춘다.

### 인수 조건
* 단계별 데이터 인벤토리·기간/예외/처리주체와 실제 삭제/로그 검증이 있다.
* 계정 삭제·철회·후속 기능 변경 때 저장소/파생본/캐시/백업 처리와 고지가 일치한다.

### 단계 정의 (2026-10-15 Play 단계별 출시 계획)
core=GPS 없는 최소 실사용 버전 제출·테스트. gps=국내 위치 요건·동의·권한·실기기 검증을 갖춘 후속 버전. common=공통 기반/추적.
선행 최소 버전에 미포함인 GPS·AI·UGC·BM 전체를 첫 제출의 일률적 선행 조건으로 두지 않는다. 기능 추가 시 정책·동의·선언·테스트를 함께 갱신. 심사관/일반 사용자에 다른 숨겨진 동작 금지. 원스토어 145, 소비자 결제 140/152는 범위 밖.
비기능 Y / 담당 영역 BE·INFRA. 법률/마켓 정책은 최신 근거로 재확인.

## 관련 이슈 요약 (메인 세션이 Jira에서 조회)

| 키 | 요약 | 담당 | 상태 | 55와의 관계 |
|---|---|---|---|---|
| 123 [BE-031] | core·GPS 단계별 회원 데이터 파기·익명화·보존 | 이상민 | **완료** | 탈퇴 시 실제 파기 구현. core 인벤토리화·백업 보존/파기·"모든 백업에서 즉시 삭제됐다고 표시하지 않는다" |
| 150 [BE-037] | core 계정 삭제·후속 문의/사업자 기록 정합성 | 이상민 | **완료** | 활동/문의가 있어도 삭제 접수, 사업자 기록 보존 검토 |
| 124 [PM-011] | core·GPS 버전별 개인정보처리방침·데이터 보안 정합성 | Dani | To Do | **55의 인벤토리를 받아** 개인정보 문구·Play 데이터 보안 선언을 맞춘다 (55 산출물의 소비자) |
| 127 [BE-032] | GPS 실제 이용·제공 확인자료 기록·보존·파기 | mandy9766 | To Do | GPS 단계 기록. 144(Dani, 위치사업 적용성) 미완 |
| 125 [FE-015] | GPS 고지·동의·권한·철회 이력 | 박효정 | 진행 중 | 동의 버전·철회를 127/123/124와 연결 |
| 142 [FE-019] | 문의·삭제 지원·웹 삭제 링크 | 박효정 | 진행 중 | 계정 삭제 진입점 |
| 172 [BE-040] | 상담·견적 문의 동의·전달 | jaemyungp47 | To Do | "BE-016 데이터·삭제·백업 계약과 실제 구현 검증 후 실제 개인정보 접수 개방". 미처리 문의 30일 상한, 불필요 원본 삭제 |
| 267 [BE-077] | BM 문의 동의·수동 중계 상태 계약(개인정보 없는 기반) | jaemyungp47 | 완료 | 증빙 보존 항목/기간 미정 → BE-016과 수명주기 계약 맞춤 |
| 221 [INF-007] | 관리자 웹 배포·거주 증빙 비공개 저장·파기 | mandy9766 | To Do | 증빙 보존 만료 파기·열람 로그. 55가 blocker |
| 116 [PM-010] | 운영 신고·거주 증빙 심사·접근 기록·보존 기준 | 이상민 | 완료 | 증빙 보존 기준 정본 후보(docs/requirements/PM-010.md) |
| 64 [BE-018] | 서비스 이용·3대 BM 전환 지표 수집 | jaemyungp47 | To Do | 지표 수집 시 보존·로그 기준 필요 |
| 29 [BE-009] | 사진 원본·공개 사본 저장 분리 | 박진우 | 완료 | 원본/비식별 사본 저장소 |
| 57 [QA-001] | 공개 사진·리포트 권한 검증 | 이상민 | To Do | 삭제/탈퇴 시나리오 포함 |
| 93 [FE-034] | 구BM 맞춤 광고 동의 | — | 보류 | 범위 밖 |

## 메인 세션이 확인한 코드 단서 (검증 필요)

- 탈퇴/파기: backend `member/service/MemberDataPurgeService`, `MemberDataPurgeScheduler`, `MemberWithdrawalService`, `MemberWithdrawalRecoveryService`, `WebAccountDeletionService`, `member/repository/MemberDataPurgeRepository`
- 임시 자료 정리: `fieldvisit/stt/service/SttAudioCleanupScheduler`, `bmphoto/service/BmPhotoCleanupScheduler`
- 관련 문서: docs/ERD.md:8, docs/API.md:35, docs/requirements/BM-INQUIRY-FOUNDATION.md, docs/requirements/PM-010.md, docs/INF-007_OPERATIONS.md, docs/INF-006_DEPLOYMENT_RUNBOOK.md, docs/GPS_LOCATION_DECLARATION.md, docs/PLAY_CORE_SCOPE_DRAFT.md, docs/privacy/BE-010_PUBLIC_TEXT_AUDIT.md
- 주의: 코드 주석의 "BE-016"(FieldRecordController, ErrorCode, V10 마이그레이션 등)은 **구 요구사항 번호 체계의 STT 기능**이며 이 Jira BE-016과 무관하다.

## 메모리 결정 참고

- RAG 아파트 재임베딩(232~235)은 폐기됨. 챗봇 벡터 검색은 source_type='REPORT'만 사용. 리포트 RAG 색인은 실패 시 재시도 없음.
