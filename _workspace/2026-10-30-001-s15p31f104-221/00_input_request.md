# 00 입력 — S15P31F104-221 [INF-007] 관리자 웹 배포·인증 증빙 비공개 저장·파기 기반

- 실행일: 2026-10-30
- 요청자: mandy9766(최태선, 담당자)
- 사용자 지시: "221 스펙써봐" — 스펙 작성 단계까지. 사용자 승인 전 구현 금지.
- 기준: 브랜치 `feature/S15P31F104-221-admin-deploy-evidence`, base `origin/develop` 77f740e (S15P31F104-55 머지 포함)
- 일정: 11/17 18:00 KST 마감, 11/18 발표. S05 신규 기능 금지. 221은 S02(이미 지남), SP 5.
- 주의: 작업 트리 `admin/` 아래 미커밋 변경은 사용자 본인 작업이다. 읽기만 하고 건드리지 않는다.

## Jira 원문 요약 (S15P31F104-221)

상태 해야 할 일 / High / 에픽 S15P31F104-14 / blocks 218(BE-075 거주 증빙 제출·심사 API, 이상민, To Do)
선행: 211 BE-071 관리자 로그인·세션(완료), 130 INF-003 운영 API/도메인(완료), 55 BE-016 데이터 보존(완료, 이번 주 머지), 116 PM-010 신고·증빙·보존 기준(완료)

### 목적·요구사항
* 관리자 웹 배포 경로·HTTPS·환경/비밀키 분리·세션 설정을 기존 운영 기반과 통합한다.
* 거주 증빙의 비공개 저장소·접근 만료·암호화·열람 로그·보존 만료 파기 작업을 준비한다.
* 운영 장애 시 복구/증빙 유출 방지·삭제 검증 절차를 기존 백업/복구 체계에 추가한다.

### 처리·권한·예외
* 일반 사진/CDN 공개 경로와 분리하고 증빙 원본을 로그/분석 도구/공개 백업에 노출하지 않는다.
* 보존기간 미정 상태에서 실사용자 민감 증빙 수집을 시작하지 않는다. 로컬/검증에는 합성 자료만 사용한다.

### 인수 조건
- 일반·비로그인·만료 URL 접근 거부와 허용 관리자의 최소 접근이 검증된다.
- 배포·롤백·세션/비밀키·파기 작업의 검증 기록이 있으며 기존 앱 서비스가 유지된다.

### 완료 증빙
변경 MR/커밋, 화면/API 계약, 적용/롤백 계획, 정상·권한·오류·경계 테스트. 운영 공개와 테스트 완료 구분. 미정 정책·외부 계약이 남으면 해당 운영 기능 비활성. 개인정보·인증값·증빙 원본은 로그·공개 화면·테스트 첨부 금지.

### Dani 댓글 (2026-10-23) — 관리자 웹 CD 인수 조건
Jenkins #6에서 admin/ npm ci → typecheck → Vite build → Vitest PASS, dist 산출물 생성 확인. 현재 Nginx에 관리자 웹 정적 서비스 경로 없음, 공개 운영 배포 미실행.
1. 관리자 정적 웹 배포 대상 도메인/경로, Nginx HTTPS 라우팅·SPA fallback 확정. 기존 API·WebSocket·/apartment-images 경로를 방해하지 않게 분리.
2. Jenkins가 산출한 admin/dist를 원자적 릴리즈 디렉터리 교체(이전 정적 파일로 복귀 가능)하는 인수 계약을 Dani에게 제공. 빌드 시 브라우저 공개 가능한 API base URL/세션 설정과 Secret 비노출 확인.
3. 비로그인·관리자 외 접근 차단은 서버 API 권한으로 검증, 직접 URL/세션 만료/로그아웃 및 기능 회귀는 박효정과 확인. 거주 증빙 원본은 기존 공개 이미지 경로에 두지 않고, 보존 정책 전에는 합성 자료만.
4. 구성 파일 경로, 배포·복구 명령, 테스트 URL·결과를 #221에 남기고 CI/CD #228에 전달.
관리자 웹 정적 배포가 미완료여도 기존 운영 앱/DB 임의 변경 금지. "증빙 저장·파기 전체 기능 완료"와 "admin 정적 배포 기반 확보"를 구분해 기록.
후속 댓글: Jenkins CI/CD 구조·정적 아티팩트 관리·비공개 배포 리허설은 Dani가 먼저 구축 가능. 위 요청은 관리자 웹 실제 외부 공개/기능 릴리즈 인수 조건.

## 관련 이슈

| 키 | 요약 | 담당 | 상태 | 221과의 관계 |
|---|---|---|---|---|
| 218 [BE-075] | 거주 증빙 제출·수동 심사·배지 생명주기 API | 이상민 | To Do (S04) | 221의 비공개 저장·접근 만료·열람 로그·파기 기반 위에 증빙 업로드/심사를 구현. 원본은 제한된 관리자만 열람, 공개 URL/AI/외부 분석 전달 금지 |
| 211 [BE-071] | 관리자 웹 전용 로그인·세션·서버 권한 분리 | 이상민 | 완료 | 관리자 세션(쿠키) 재사용. 계약: docs/contracts/admin-session-be071.md |
| 212 [FE-035] | 관리자 웹 로그인·공통 레이아웃·권한별 메뉴 | 박효정 | 진행 중 | admin/ SPA 뼈대(base /admin/, Vite, 쿠키 세션) |
| 116 [PM-010] | 신고·거주 증빙 심사·접근 기록·보존 기준 | 이상민 | 완료 | docs/requirements/PM-010.md — 증빙 원본 확정 후 30일, 관리자 접근 기록 1년, "DB 백업엔 메타데이터만, 원본은 저장소 수명주기"(#10) |
| 55 [BE-016] | 데이터 보존·삭제·로그 정책 | 최태선 | 완료 | docs/privacy/DATA_RETENTION_INVENTORY.md 5-4절(221 계약), 백업 30일(BE-031) |
| 130 [INF-003] | 운영 API/도메인·WS·딥링크 | 이상민 | 완료 | 운영 도메인(ssabangpalbang.kr / k15f104.p.ssafy.io), nginx |
| 228 | CI/CD (Jenkins) | Dani | — | 배포 산출물 전달 대상 |

## 참고 코드·문서 단서 (검증 필요)
- admin/README.md (운영 주소 예정 `https://ssabangpalbang.kr/admin/`, API와 같은 주소로 쿠키 세션 단순화, nginx /admin 슬래시 처리 언급), admin/vite.config.ts(base `/admin/`)
- infra/nginx/, infra/docker-compose.prod.yml, infra/cd/ (Jenkins·ops 스크립트), docs/INF-007_OPERATIONS.md, docs/INF-006_DEPLOYMENT_RUNBOOK.md, docs/ops/F104_CD_RECOVERY_STATUS.md
- 미디어 게이트웨이(S3·Lambda)·`file_meta`·`MediaMutationService`·`FileUsage`(FIELD_PHOTO, STT_AUDIO, BM 사진 등) — 증빙용 비공개 용도 추가 가능성
- backend 관리자 인증: admin 패키지, docs/contracts/admin-session-be071.md, admin_audit_log(V82 target)
- docs/requirements/PM-010.md, docs/privacy/DATA_RETENTION_INVENTORY.md, docs/requirements/BE-031.md
