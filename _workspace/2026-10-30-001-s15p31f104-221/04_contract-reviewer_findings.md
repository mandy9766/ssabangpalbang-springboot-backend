# 04 contract-reviewer 결과 (오케스트레이터가 반환 메시지를 옮겨 적음)

집계: BLOCKER 0, MAJOR 0, MINOR 8, 범위 밖 5.

## MINOR
- m1 (backend) `ResidenceEvidenceFile.markStored`(123-133)·`scheduleDestroy`(141-152): PENDING에서 `scheduleRetention`을 먼저 부르면 사유가 UPLOAD_ABANDONED로 남고, 이후 `confirmUpload`가 예약을 지워 STORED 원본이 영구 보관된다(218 호출 순서 의존).
- m2 (backend) `ResidenceEvidenceFileService.deleteQuietly`(100-113): confirm 중 경합으로 DESTROYED 처리된 뒤 최종 키 삭제가 실패하면 고아 객체. prefix 대조(D9)에 포함해 문서화.
- m3 (backend/docs) 탈퇴 파기 사유 규칙(`MemberDataPurgeRepository` 148-166)은 "더 이른 시각으로 당기면 MEMBER_PURGED"인데 스펙·인벤토리 문구는 "사유 없으면". 문서 문구 맞춤.
- m4 (infra) `admin-web-smoke.sh`(48, 117-123): `/ws` 101 응답 시 curl 타임아웃 exit 28로 코드가 000으로 덮여 비교 의미 상실.
- m5 (infra) `install-admin-web.sh` rollback(310-311) 두 rename 사이 중단 시 current=previous. status에서 경고 정도.
- m6 (infra/docs) 첫 릴리즈 설치 전에 include하면 `/admin/` 500(try_files 순환). 3-3 앞 사전 확인 필요.
- m7 (infra, 하드닝) 관리자 API 프록시가 클라이언트 `Forwarded`·`X-Forwarded-Host/Port/Prefix`를 지우지 않음. X-Real-IP는 덮어써 Q3 목적은 충족, 회귀 아님.
- m8 (spec) 승인 스펙 본문 B-3·AC가 Q6 이전(admin_audit_log) 기준으로 남음. Change Log로 처리.

## 범위 밖
- D1 기능 off 시 파기도 멈춤 → 파기 전용 모드. 현재 MR·운영(한 번도 켜지 않음)에서는 남을 원본 0건. 218에서 운영에 켜기 전 필수.
- D2 저장소 고아 대조 절차(Dani), D3 실저장소 E2E, D4 접근 기록 1년 정리(2027-10 전), D5 CSP·HSTS·/api 전체 X-Real-IP·m7.

## 판정 요약
보안(미디어 경로 격리, 토큰 동일 시 기동 실패, 비밀값 비노출, allowlist, 응답 검증) 문제 없음. REST 계약 일치. V88·ERD·인벤토리·retentioncheck 일치, 게이트 ADDITIVE. nginx 스니펫 기존 경로 비침범, 전역 이름 없음. install 스크립트 A-1 충족. 55 탈퇴 파기 동작 회귀 없음. AC 13개 충족.
