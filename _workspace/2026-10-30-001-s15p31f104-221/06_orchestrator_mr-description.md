## 📌 관련 작업

- Jira: S15P31F104-221 [INF-007] 관리자 웹 배포·인증 증빙 비공개 저장·파기 기반
- 관련 이슈: 218(BE-075 거주 증빙 제출·심사, 이 기반 위에 구현), 212(FE-035 관리자 웹), 211(BE-071 관리자 세션), 116(PM-010 보존 기준), 55(BE-016 보존 인벤토리), 228(CI/CD)

## 📝 작업 요약

관리자 웹을 `https://ssabangpalbang.kr/admin/`에 정적으로 배포할 nginx 설정·원자 교체/롤백 스크립트·리허설 테스트·Dani 인수 문서를 만들었습니다(운영 적용은 Dani 승인 후 사람이 실행). 218 거주 증빙이 올라탈 비공개 저장·열람·파기 기반을 회원 미디어 경로와 분리해 만들었고, 기능 스위치는 기본 꺼짐입니다. Jira에는 "A. admin 정적 배포 기반"과 "B. 증빙 저장·파기 기반(운영 비활성)"을 구분해 기록합니다.

## 🔧 주요 변경 사항

- A. 관리자 웹 정적 배포 기반
  - `infra/nginx/snippets/ssabangpalbang-admin-web.conf`: `/admin/` 정적·SPA fallback·보안 헤더, 다른 호스트는 308으로 `ssabangpalbang.kr`, `/api/v1/admin/` 프록시에서 `X-Real-IP`·`X-Forwarded-For`를 `$remote_addr`로 덮어씀. 전역 이름 정의 없음, 운영 사이트 파일에 include 한 줄로 붙임
  - `infra/nginx/install-admin-web.sh`: `check|install|rollback|status`, `releases/<id>` + `current`/`previous` 원자 교체, 비밀값·소스맵·`.env`·허용 밖 `VITE_*` 점검
  - `infra/scripts/admin-web-smoke.sh`, 컨테이너 리허설 테스트(`infra/nginx/tests/`), `docs/ops/ADMIN_WEB_RELEASE.md`(인수 계약·적용/롤백 명령·212 체크리스트)
  - `AdminSecurityPolicyTest`: XSRF 쿠키 Path=/·Secure·SameSite=Strict 확인
- B. 거주 증빙 비공개 저장·파기 기반 (`residenceevidence` 패키지, 기본 꺼짐)
  - `V88__create_residence_evidence_file.sql`: `residence_evidence_file`, `residence_evidence_access_log`(CREATE만, CD 게이트 ADDITIVE). `admin_audit_log`는 변경 없음
  - 전용 게이트웨이 어댑터(전용 토큰, 기존 `MEDIA_GATEWAY_INTERNAL_TOKEN`과 같으면 기동 실패), 응답 검증(만료 5분 초과·HTTPS 아님·허용 호스트 밖 → 503)
  - 218용 서비스: 업로드 예약·확인, 보존 확정(STORED 뒤에만), 취소·즉시 파기
  - `POST /api/v1/admin/review/residence-evidence-files/{fileId}/view-url`: REVIEW 권한 + 설정 allowlist 관리자만, 5분 서명 URL, 열람·거부 기록
  - 파기 스케줄러(보존 만료·취소·업로드 미완료), 탈퇴 파기 연결(`MemberDataPurgeRepository`)
  - 회원 미디어 API(`FileUsage`, `/api/v1/media`)에 증빙 경로 없음을 회귀 테스트로 확인
- 문서·운영: `contracts/residence-evidence-storage-v1.md`(게이트웨이 요청 항목), API.md, ERD V88, 인벤토리, INF-007(관리자 웹·증빙·복원 절차), `retentioncheck` 증빙 건수, 배포 로그 마스킹에 새 토큰 추가

## 🧩 변경 범위

- [x] Frontend (admin/README.md 배포 절만)
- [x] Backend
- [ ] AI
- [x] Database
- [x] Infra / CI/CD
- [x] 문서
- [ ] 기타

## ✅ 테스트 결과

### 테스트 수행 여부

- [x] 변경 범위에 맞는 테스트를 완료했습니다.
- [ ] 테스트를 수행하지 못했습니다.

### 수행한 테스트

- 테스트 방법: `./gradlew test`, `./gradlew postgresTest`(증빙·탈퇴), `infra/nginx/tests/*.test.sh`(Docker), `stub_test.sh`, shellcheck, `flyway_history_gate.classify(V88)`
- 테스트 환경: Windows 로컬, Docker(Testcontainers, nginx:stable, alpine:3)
- 테스트 결과:
  - backend 전체 `test`: 3736개, 실패 0 (구현 직후)
  - 증빙·관리자 보안 단위 41개, Postgres(증빙 8·탈퇴 15) 23개 통과(리뷰 수정 반영 후)
  - 배포 스크립트 테스트 96 PASS(실제 admin 빌드 마운트), nginx 리허설 34 PASS, stub 78 통과, shellcheck 0건
  - V88 게이트 `[]`, origin/develop 최고 V87과 충돌 없음
  - 계약 검토: BLOCKER 0, MAJOR 0, MINOR 8(코드·문서로 처리 또는 Deferred 기록)

### 테스트하지 못한 항목

- 미수행 항목: 운영 nginx 적용(A7), 실저장소(게이트웨이) E2E — 만료 URL 거부·SSE-KMS·버전 만료
- 사유: 운영 적용은 Dani 승인·실행 대상(Q11), 게이트웨이는 저장소 밖(Lambda)이라 계약 문서로 요청만 함
- 추후 확인 계획: Dani가 `docs/ops/ADMIN_WEB_RELEASE.md` 3절로 적용 후 smoke 결과를 #221·#228에 기록. 증빙은 218 운영 활성화 전 게이트웨이 E2E

## 📸 실행 결과 또는 화면

해당 없음

## 🗄️ DB 및 API 변경

- [x] DB 스키마 변경
- [x] Flyway 마이그레이션 추가
- [x] API 요청 또는 응답 변경
- [x] Swagger 또는 API 명세 수정
- [ ] 해당 없음

변경 내용: V88 테이블 2개 추가(데이터 변경 없음). 관리자 API `POST /api/v1/admin/review/residence-evidence-files/{fileId}/view-url` 신규(기능 꺼짐 시 503). 기존 API 변경 없음.

## ⚠️ 리뷰 시 확인할 부분

- 증빙 기능을 끄면 파기 스케줄러도 멈춤: 이번 MR·운영에서는 저장된 원본 0건이라 영향 없음. **218에서 운영에 켜기 전에 파기 전용 모드 필요**(Deferred D1). 끄는 절차는 INF-007에 문서화
- 218 호출 순서: 보존 확정(`scheduleRetention`)은 업로드 확인(STORED) 뒤에만 가능, PENDING이면 예외
- 운영 nginx 실제 파일이 fixture(`infra/cd/ops/tests/domain_site.conf`)와 같은지, `ssabangpalbang.kr` 적용 여부는 운영에서만 확인 가능 — 릴리즈 문서 3-1 사전 점검
- Dani 확인 요청: 관리자 웹 빌드 산출물 위치(스크립트는 경로 인자), 게이트웨이 전용 purpose·prefix·토큰·KMS 키

## ☑️ 최종 체크리스트

- [x] 최신 develop 내용을 현재 브랜치에 반영했습니다.
- [x] 로컬 빌드 또는 실행에 성공했습니다.
- [x] 변경 범위에 맞는 테스트를 수행했습니다.
- [x] 불필요한 디버깅 코드와 주석을 제거했습니다.
- [x] 비밀번호, 토큰, 인증서 등 비밀정보를 포함하지 않았습니다.
- [x] 필요한 문서와 API 명세를 함께 수정했습니다.
- [x] MR 제목과 커밋 메시지가 팀 컨벤션에 맞습니다.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
