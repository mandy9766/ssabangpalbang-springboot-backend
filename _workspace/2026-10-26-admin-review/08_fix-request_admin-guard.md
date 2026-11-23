# 수정 요청: 관리자 API에 BE-071 관리자 가드 적용 (2026-10-26 사용자 결정)

## 배경
- 관리자 BE 4종(223·238·207·226)과 검토 반영분을 develop 위로 옮기는 중이다. 작업 위치는 **worktree `C:/Users/SSAFY/Desktop/pjt3/wt-admin`**
  (detached HEAD, 임시 커밋 위). 원래 저장소 `C:/Users/SSAFY/Desktop/pjt3/S15P31F104`의 작업 트리는 **절대 수정하지 않는다**.
- develop에 BE-071(S15P31F104-211) 관리자 웹 세션이 이미 병합돼 있다. `admin/config/AdminSecurityConfiguration`이
  `/api/v1/admin/**`를 Order(2) 체인으로 먼저 잡고, `AdminPermission`의 경로 묶음(`/api/v1/admin/{community|bm|apartment|review|ai-ops}/**`)만
  해당 권한으로 허용하며 나머지는 denyAll이다. 그래서 지금 관리자 아파트 API(`/api/v1/admin/apartments/**` 등)는 전부 거부된다.
- 마이그레이션은 이미 V60~V64로 번호를 바꿨다(V60 수동 등록, V61 병합, V62 원문·제외, V63 검수·재연결, V64 이관). 번호는 건드리지 않는다.

## 사용자 결정 (확정)
권장안: **경로를 `/api/v1/admin/apartment/**` 아래로 옮기고 BE-071 가드(APARTMENT 권한)를 적용한다. 임시 공개(permitAll)와
`admin.apartment-api.enabled` 스위치는 없앤다.**

## 할 일
1. 경로 이동: `apartment/admin/**` 컨트롤러의 모든 경로를 `/api/v1/admin/apartment/` 접두 아래로 옮긴다. 하위 경로 이름은 유지한다.
   예: `/api/v1/admin/apartments` → `/api/v1/admin/apartment/apartments`, `/api/v1/admin/transaction-gaps/**` →
   `/api/v1/admin/apartment/transaction-gaps/**`, `transaction-sources`, `match-rules`, `exclusions`, `transactions/recollect`,
   `transaction-links`, `relinks`, 이관(`apartments/{id}/transfer[/preview]`), 병합 등 전부. 먼저 develop 코드에서 `/api/v1/admin/apartment/`를
   이미 쓰는 곳이 있는지 확인하고 충돌하면 멈추고 보고한다.
2. 임시 공개 제거: `auth/config/AuthSecurityConfiguration`의 `TEMPORARY_PUBLIC_ADMIN_PATHS`와 관련 주석을 지운다.
   `AdminApartmentApiConfiguration`(스위치 인터셉터·prod 강제 off), `AdminApartmentApiProperties`, yaml의 `admin.apartment-api.*`,
   환경변수 `ADMIN_APARTMENT_API_ENABLED`(infra·문서 포함), 스위치 전용 테스트(`AdminApartmentControllerDisabledTest`,
   `AdminApartmentApiConfigurationTest` 등)를 정리한다. "경로 단일 상수 + 매핑 대조 테스트"는 가드 기준으로 의미가 있으면
   유지·수정하고, 없으면 지운다(판단 근거를 changes에 적는다).
3. 행위자 기록: 지금까지 관리자 행위자(`created_by`, `resolved_by`의 `admin:{id}`, `requested_by`, `reviewed_by` 등)를 어떻게 채웠는지
   확인하고, 가드가 생겼으니 인증된 관리자(`AdminPrincipal` 등 develop의 방식)에서 얻도록 바꾼다. 기존 컬럼·CHECK 제약 형식은
   바꾸지 않는다(마이그레이션 수정 금지). 관리자 id와 회원 id가 다른 테이블이면 그 차이를 changes에 적는다.
4. 테스트: develop의 관리자 테스트 방식(`admin/config/AdminSecurityPolicyTest`, `admin/integration/BmAdmin*` 등)을 따라
   컨트롤러·통합 테스트에 관리자 세션·CSRF를 넣는다. 최소한 대표 경로로 401(세션 없음), 403(APARTMENT 권한 없음), 앱 JWT로 거부,
   정상(APARTMENT 권한) 케이스를 둔다.
5. 문서: `docs/API.md`(관리자 아파트 기준정보 API 공통 정책의 임시 공개 문단 → 관리자 웹 인증 정책 참조·APARTMENT 권한·401/403,
   모든 경로 표기), `docs/BATCH_INGEST.md`(스위치·운영 off 언급), `.claude/skills/ssbp-backend/references/batch-ingest.md`의 해당 언급,
   스펙 4종(`docs/review/spec-admin-apartment-registry.md`, `spec-apartment-merge.md`, `spec-admin-transaction-gap-link.md`,
   `spec-admin-transaction-relink.md`)의 Spec Change Log에 2026-10-26 항목 추가: "develop 병합 시 BE-071 반영 — 경로
   `/api/v1/admin/apartment/**`, APARTMENT 권한, 임시 공개·스위치 제거, 마이그레이션 V41~V45 → V60~V64".
6. 확인: `cd backend && ./gradlew compileJava compileTestJava`와 관리자 관련 테스트
   (`./gradlew test --tests 'com.ssafy.ssabangpalbang.apartment.admin.*' --tests 'com.ssafy.ssabangpalbang.admin.*' --tests '*OpenApi*' --tests '*AuthSecurity*'`)를
   실행한다. 전체 `test`·`postgresTest`는 실행하지 않는다(오케스트레이터가 이후 일괄 실행).

## 금지
- git commit·branch·push·merge 금지(작업 트리 수정만). 원래 저장소 작업 트리 수정 금지.
- 마이그레이션 파일(V38~V64) 수정 금지. develop 소유 기능 코드 수정은 꼭 필요한 최소한만 하고 changes에 적는다.
- 비밀값을 파일·로그에 남기지 않는다.

## 산출물
`C:/Users/SSAFY/Desktop/pjt3/S15P31F104/_workspace/2026-10-26-admin-review/08_backend-dev_admin-guard_changes.md`:
변경 파일 목록, 경로 대응표(이전→이후), 행위자 처리 방식, 삭제한 것, 실행한 명령과 결과(숫자), 남은 문제.
