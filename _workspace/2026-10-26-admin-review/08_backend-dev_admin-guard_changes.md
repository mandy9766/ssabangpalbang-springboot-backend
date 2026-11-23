# 08 backend-dev: 관리자 아파트 API에 BE-071 가드 적용 (2026-10-26)

작업 위치: worktree `C:/Users/SSAFY/Desktop/pjt3/wt-admin` (HEAD `049c8d6 tmp: renumber V60-V64`, 커밋 안 함, 인덱스도 건드리지 않은 상태로 둠).
원래 저장소 작업 트리는 수정하지 않았다(이 파일만 `_workspace`에 씀). 마이그레이션 파일 수정 없음.

## 0. 사전 확인

- develop 코드에 `/api/v1/admin/apartment/`를 쓰는 곳: `docs/API.md` "관리자 웹 인증 정책" 표의 `| /api/v1/admin/apartment/** | APARTMENT |`
  한 줄과 `AdminPermission.APARTMENT("apartment")`뿐이다. 이미 있는 컨트롤러·경로 충돌은 없었다(관리자 웹 `admin/src`도 이 API를 아직 부르지 않는다).
- develop 관리자 컨트롤러(BM)는 `@RequestMapping("/api/v1/admin/bm/...")`로 경로 묶음에 맞추고 컨트롤러에 권한 코드를 따로 붙이지 않는다. 같은 방식을 따랐다.

## 1. 경로 대응표 (이전 → 이후)

모든 하위 경로 이름은 그대로이고 접두만 `/api/v1/admin/apartment`가 붙는다. 상수는 `AdminApartmentPaths`.

| 이전 | 이후 |
| --- | --- |
| `/api/v1/admin/apartments` (목록·등록) | `/api/v1/admin/apartment/apartments` |
| `/api/v1/admin/apartments/{apartmentId}` (상세·수정) | `/api/v1/admin/apartment/apartments/{apartmentId}` |
| `/api/v1/admin/apartments/duplicate-check`, `/geocode` | `/api/v1/admin/apartment/apartments/duplicate-check`, `/geocode` |
| `/api/v1/admin/apartments/kapt-duplicates`, `/kapt-duplicates/{kaptCode}/distinct` | `/api/v1/admin/apartment/apartments/kapt-duplicates`, `.../{kaptCode}/distinct` |
| `/api/v1/admin/apartments/{manualApartmentId}/convert` | `/api/v1/admin/apartment/apartments/{manualApartmentId}/convert` |
| `/api/v1/admin/apartments/{manualApartmentId}/transfer[/preview]` (이관) | `/api/v1/admin/apartment/apartments/{manualApartmentId}/transfer[/preview]` |
| `/api/v1/admin/apartments/merge[/preview]`, `/merge-candidates`, `/{apartmentId}/merge-history` (병합) | `/api/v1/admin/apartment/apartments/merge[/preview]`, `/merge-candidates`, `/{apartmentId}/merge-history` |
| `/api/v1/admin/transaction-gaps`, `/transaction-gaps/groups` | `/api/v1/admin/apartment/transaction-gaps`, `/transaction-gaps/groups` |
| `/api/v1/admin/transaction-sources` | `/api/v1/admin/apartment/transaction-sources` |
| `/api/v1/admin/transactions/recollect` | `/api/v1/admin/apartment/transactions/recollect` |
| `/api/v1/admin/match-rules[/preview, /{ruleId}, /{ruleId}/delete-preview]` | `/api/v1/admin/apartment/match-rules[...]` |
| `/api/v1/admin/exclusions[/{exclusionId}]` | `/api/v1/admin/apartment/exclusions[...]` |
| `/api/v1/admin/transaction-links[/{aptSeq}/transactions, /review]` | `/api/v1/admin/apartment/transaction-links[...]` |
| `/api/v1/admin/relinks[/preview, /{historyId}, /{historyId}/retry, /{historyId}/items, /name-partial-conversion[/preview]]` | `/api/v1/admin/apartment/relinks[...]` |
| 오류 `data.relinkPreviewPath` `/api/v1/admin/relinks/preview` (207 규칙 409, 226 엔진) | `/api/v1/admin/apartment/relinks/preview` |
| 오류 `data.transferPath` `/api/v1/admin/apartments/{manualId}/transfer/preview` (238 병합 400) | `/api/v1/admin/apartment/apartments/{manualId}/transfer/preview` |

옛 경로는 관리자 체인(`/api/v1/admin/**`)의 `denyAll`에 걸려 APARTMENT 관리자여도 `403`이다(`AdminApartmentAccessGuardTest`로 고정).

## 2. 변경 파일

### main (backend)
- `apartment/admin/AdminApartmentPaths.java` (신규): 경로 상수 `BASE=/api/v1/admin/apartment`와 하위 묶음 8개. `AdminApartmentApiConfiguration.BASE_PATH`·`ADMIN_API_PATH_PATTERNS`를 대신한다.
- `apartment/admin/AdminApartmentController.java`, `merge/AdminApartmentMergeController.java`, `transfer/AdminApartmentTransferController.java`,
  `transaction/AdminTransactionGapController.java`, `transaction/AdminMatchRuleController.java`, `transaction/AdminExclusionController.java`,
  `relink/TransactionLinkController.java`, `relink/TransactionRelinkController.java`: 매핑을 `AdminApartmentPaths` 상수로, `@AuthenticationPrincipal AuthenticatedMember` →
  `@AuthenticationPrincipal AdminPrincipal admin`, 행위자 `admin.adminId()`, `memberId(...)` 헬퍼 삭제, 클래스 주석·`@Tag` 설명에서 임시 공개·스위치 문구를
  "BE-071 관리자 웹 세션과 APARTMENT 권한 필수"로, `@ApiResponses`에서 "관리자 API가 꺼져 있음" 404 제거하고 401(`AUTH_ACCESS_TOKEN_INVALID`)·403(`COMMON_FORBIDDEN`) 추가.
- `merge/ApartmentMergeService.java`(`transferPath`), `transaction/AdminMatchRuleService.java`(`RELINK_PREVIEW_PATH`): 안내 경로를 상수로.
- 행위자 주석만 정리(동작 변경 없음): `AdminApartmentService`, `merge/ApartmentMergeService`, `transfer/ApartmentTransferService`,
  `relink/TransactionLinkReviewService`, `relink/TransactionRelinkEngine`, `transaction/AdminMatchRuleService`, `transaction/AdminIngestOperations`,
  `transaction/AdminTransactionGapRepository`, DTO `AdminApartmentDetailResponse`·`KaptLinkDecisionResponse`·`ApartmentMergeHistoryItem`·`ExclusionItem`·`MatchRuleItem`
  ("관리자 member id / 비로그인" → "관리자 계정(admin_account) id").
- `auth/config/AuthSecurityConfiguration.java`: develop(e3403ff) 원본으로 되돌림(`TEMPORARY_PUBLIC_ADMIN_PATHS`·주석·import 삭제). develop과 diff 0.
- `batch/run/PipelineTrigger.java`(javadoc 경로), `resources/db/ops/batch_ingest_consistency_check.sql`(주석 경로 2곳, 마이그레이션 아님).
- `resources/application.yaml`·`application-local.yaml`·`application-prod.yaml`·`application-test.yaml`: `admin.apartment-api.*` 블록과 주석 삭제. 네 파일 모두 develop과 diff 0.

### 삭제
- `apartment/admin/AdminApartmentApiConfiguration.java` (스위치 인터셉터, prod 강제 off, 경로 목록)
- `apartment/admin/AdminApartmentApiProperties.java`
- 테스트: `AdminApartmentApiConfigurationTest`, `AdminApartmentControllerDisabledTest`, `merge/AdminApartmentMergeControllerDisabledTest`,
  `relink/TransactionRelinkControllersDisabledTest`, `transaction/AdminTransactionControllersDisabledTest`, `transfer/AdminApartmentTransferControllerDisabledTest`
- 환경변수 `ADMIN_APARTMENT_API_ENABLED`: infra·`.env`류에는 원래 없었다(yaml 기본값으로만 존재). yaml에서 지워져 이제 어디에도 없다.

### test (backend)
- `apartment/admin/AdminApartmentWebMvcTestSupport.java` (신규, 추상): `AdminSecurityPolicyTest` 방식 그대로 `AdminSessionStore`·`AdminAccountRepository`·
  `JwtTokenProvider`를 `@MockitoBean`으로 두고 기본으로 APARTMENT 관리자(id 7) 로그인 상태. `performAsAdmin(...)`은 세션 쿠키 + `XSRF-TOKEN` 쿠키·`X-XSRF-TOKEN` 헤더를 붙인다.
  `signedIn(권한...)`, `xsrfWithoutSession()`, `sessionWithoutXsrf()` 제공.
- 컨트롤러 테스트 8개: `@Import`에 `AdminSecurityConfiguration` 추가(스위치 설정·`@TestPropertySource` 제거), 지원 클래스 상속, 경로 새 접두,
  행위자 기대값 `isNull()`·회원 토큰 → `eq(ADMIN_ID)`. "토큰 없으면 null / 토큰 있으면 회원 id" 테스트는 "관리자 계정 id 전달"과 "앱 토큰만 보내면 401"로 바꿨다.
  `AdminApartmentControllerTest`에는 세션 없음 401(조회·변경), 앱 토큰 401(토큰 해석도 안 함), 권한 없음 403, XSRF 없음 403을 넣었다.
- `apartment/admin/AdminApartmentAccessGuardTest.java` (신규): 8개 컨트롤러를 한 `@WebMvcTest`로 올려 대표 조회 7경로·변경 6경로에 대해 세션 없음 401,
  앱 토큰 401, APARTMENT 없는 관리자(BM·COMMUNITY·REVIEW·AI_OPS) 403, XSRF 없음 403, 옛 경로 403, APARTMENT 관리자 통과(401·403 아님). 거부 시 서비스 11개 무호출.
- `apartment/admin/AdminApartmentPathsTest.java` (신규, 옛 `AdminApartmentApiConfigurationTest`의 매핑 대조 부분 대체): `AdminPermission.APARTMENT.pathPattern()`
  == `AdminApartmentPaths.BASE + "/**"`, 그리고 `apartment.admin` 패키지 모든 `@RestController` 매핑이 그 패턴 안에 있는지 스캔.
- `admin/integration/ApartmentAdminSessionIntegrationTest.java` (신규): `BmAdminSessionIntegrationTest`와 같은 방식(H2 + 메모리 Redis 전송, 실제 `AdminAuthService` 로그인).
  실제 로그인 → 세션·XSRF로 `POST /api/v1/admin/apartment/match-rules` 201 + 서비스가 받은 행위자 == 로그인한 `admin_account.id`, `GET .../transaction-gaps/groups` 200;
  XSRF 없는 변경 403, BM 권한만 있는 관리자 403(조회·변경), 앱 토큰 401. 서비스는 mock.
- `relink/TransactionRelinkEnginePostgresTest.java`: 기대 `relinkPreviewPath` 문자열을 새 경로로(1줄). `batch/run/IngestTransactionRecollectPostgresTest.java`: javadoc 경로.

### docs
- `docs/API.md`: 경로 108곳을 새 접두로. "인증 없이 호출 가능한 경로" 절의 임시 공개 문단 삭제. "관리자 아파트 기준정보 API 공통 정책"의 인증·스위치 항목을
  "관리자 웹 인증 정책" 참조 + APARTMENT 권한 + XSRF + 행위자(admin_account.id) 설명으로 교체, 옛 경로 403 명시. 공통 Exception 3곳에서 404 스위치 행 삭제,
  401을 관리자 세션 기준으로, 403 `COMMON_FORBIDDEN` 추가. 207·226 공통 정책의 "인증·스위치" → "인증·권한". 응답 필드 설명(`createdBy`·`updatedBy`·
  `decidedBy`·`mergedBy`·`transferredBy`·규칙 `createdBy`·`resolved_by`)에서 "회원 id / 비로그인 null·ADMIN:0" 제거. 활성 API 목록의 "(BE-071 전 임시 공개)" → "(APARTMENT 권한)".
- `docs/BATCH_INGEST.md`: 경로 6곳, "운영은 스위치로 꺼져 404" 문단 2곳을 BE-071 가드 기준으로 교체, 행위자 `ADMIN:{memberId}`(비로그인 `ADMIN:0`) 3곳 정리.
- `docs/ERD.md`: 우리 쪽 mermaid·표·목록의 행위자 표기를 `admin_account.id`/`ADMIN:{admin_account_id}`로. develop 문단(V38 `apartment_match_rule.created_by` 설명)은
  그대로 두고 바로 뒤에 "관리자 행위자 컬럼(2026-10-26 BE-071 반영)" 문단을 추가(아래 3절 내용).
- 스펙 4종(`docs/review/spec-admin-apartment-registry.md`, `spec-apartment-merge.md`, `spec-admin-transaction-gap-link.md`, `spec-admin-transaction-relink.md`)의
  Spec Change Log 끝에 2026-10-26 항목 추가(요청 문구 + 하위 경로 유지, 행위자, 삭제·대체 클래스, 이 파일 출처). 본문(Intent의 "인증 없이 먼저 구현" 등)은
  승인 당시 기록이라 고치지 않았다.

## 3. 행위자 처리 방식

- 이전: 컨트롤러가 `@AuthenticationPrincipal AuthenticatedMember`(앱 JWT)를 받아 있으면 `memberId`, 없으면 null을 서비스에 넘겼다. 서비스는 숫자 컬럼에 그대로
  (null 허용), 문자열 컬럼에 `ADMIN:{id}`(null이면 `ADMIN:0`)를 썼다. 다만 develop 병합 후에는 Order(2) 관리자 체인이 먼저 잡아 이 경로 자체가 도달 불가였다.
- 이후: 컨트롤러가 `@AuthenticationPrincipal AdminPrincipal admin`(BE-071 세션 필터가 만든 주체, API.md "관리자 웹 인증 정책"이 지정한 방식)을 받아
  `admin.adminId()`를 넘긴다. 가드가 앞에서 막으므로 HTTP 경로에서는 항상 양수 id다.
  - 숫자 컬럼: `apartment.created_by`·`updated_by`, `apartment_kapt_link_decision.decided_by`, `apartment_merge_history.merged_by`,
    `apartment_transfer_history.transferred_by`, `apartment_match_rule.created_by` ← `admin_account.id`
  - 문자열 컬럼 `ADMIN:{id}`: `ingest_gap.resolved_by`, `ingest_exclusion_rule.created_by`·`deleted_by`, `transaction_link_review.reviewed_by`,
    `transaction_relink_history.requested_by` ← `ADMIN:{admin_account.id}`. CHECK(`^ADMIN:[0-9]+$`, `^(BATCH|ADMIN:[0-9]+)$`) 형식 그대로.
- 서비스 시그니처(`Long actorId`/`Long memberId`)와 null → NULL/`ADMIN:0` 처리 로직은 바꾸지 않았다. 이유: postgres 서비스 테스트 다수가 null 행위자로 호출하고
  (`AdminApartmentServicePostgresTest`, `ApartmentMergeServicePostgresTest`, `TransactionLinkReviewPostgresTest` 등, `ADMIN:0` 기대 포함) 이번 범위에서
  `postgresTest`를 돌릴 수 없어서 바꾸면 검증 없이 깨뜨릴 위험이 있다. HTTP로는 null이 들어올 수 없으므로 동작상 차이는 없다(아래 남은 문제 2).
- **관리자 id와 회원 id는 다른 테이블이다.** 관리자 = `admin_account.id`(V48, BIGSERIAL), 앱 회원 = `member.id`. 같은 숫자라도 다른 사람이다.
  - 위 컬럼은 FK가 없어 그대로 담을 수 있지만, V38·V60~V64의 컬럼 COMMENT는 "관리자 member.id", "ADMIN:{member_id}(비로그인 ADMIN:0)"라고 적혀 있다.
    마이그레이션 수정 금지라 COMMENT는 그대로 두고 ERD.md에 의미가 바뀌었음을 적었다. 필요하면 새 마이그레이션(`COMMENT ON COLUMN`만)으로 고칠 수 있다.
  - develop의 BM 쪽(V55)은 `created_by_admin_id` 등 `admin_account` FK 컬럼을 따로 두는 방식이다. 우리 쪽은 컬럼을 늘리지 않고 기존 컬럼의 의미를 관리자 계정 id로 바꿨다(요청대로 형식 유지).
  - 가드 적용 전(로컬·테스트에서만 스위치가 켜졌던 시기) 쌓인 값은 회원 id이거나 NULL·`ADMIN:0`이다. 운영은 스위치가 강제 off였으므로 해당 없다.
- develop의 `AdminWebSessionVerifier`/`AdminBmAccessService`(서비스 안에서 `FOR UPDATE`로 계정·권한 재확인) 방식은 쓰지 않았다. BM은 감사 원장 무결성 때문에
  트랜잭션 안 재확인이 필요했지만, 이 API는 요청마다 필터가 DB에서 상태·권한을 다시 읽는 것(BE-071 기본 보장)으로 충분하다고 판단했다.

## 4. "경로 단일 상수 + 매핑 대조 테스트" 판단

유지·수정했다. 가드 기준에서도 의미가 있다: 관리자 체인은 경로로 권한을 정하고 그 밖은 `denyAll`이므로, 컨트롤러 매핑이 `/api/v1/admin/apartment/**` 밖으로
나가면 조용히 403이 되거나(오타·옛 접두) 다른 권한 묶음(`/bm/**` 등)에 들어간다. 그래서 상수는 `AdminApartmentPaths`로 남기고, 테스트는 "스위치 목록에 포함"이 아니라
"`AdminPermission.APARTMENT.pathPattern()` 안에 포함"을 확인하도록 `AdminApartmentPathsTest`로 바꿨다. permitAll·인터셉터와 공유하던 목록(`ADMIN_API_PATH_PATTERNS`)은 쓰는 곳이 없어 삭제.

## 5. 실행한 명령과 결과 (worktree `backend/`)

- `./gradlew compileJava compileTestJava` → 성공(경고만: 기존 deprecation note).
- `./gradlew test --tests 'com.ssafy.ssabangpalbang.apartment.admin.*' --tests 'com.ssafy.ssabangpalbang.admin.*' --tests '*OpenApi*' --tests '*AuthSecurity*'`
  → BUILD SUCCESSFUL. 29개 클래스, 211개 테스트, 실패 0, 오류 0, 건너뜀 0.
  (포함: `AdminSecurityPolicyTest` 9, `AuthSecurityPolicyTest` 5, `OpenApiDocumentationTest` 41, `BmAdminSessionIntegrationTest` 7,
  `ApartmentAdminSessionIntegrationTest` 2, `AdminApartmentAccessGuardTest` 6, `AdminApartmentPathsTest` 2, `AdminApartmentControllerTest` 20,
  나머지 apartment.admin 컨트롤러·단위 테스트.)
- 이 중간에 `apartment.admin.*`만 돌린 1회차에서 3건 실패: 세션·XSRF 없이 POST/PUT하면 CSRF 필터가 인가보다 먼저라 401이 아니라 403이 나온다.
  테스트 쪽 기대를 바로잡았다(변경 요청의 "세션 없음 401"은 XSRF를 맞게 보내고 확인, `xsrfWithoutSession()`). 제품 코드 문제 아님.
- 전체 `test`·`postgresTest`는 요청대로 실행하지 않았다. postgres 테스트 파일 2곳(`TransactionRelinkEnginePostgresTest` 기대 경로 문자열, 다른 1곳은 주석)만
  바꿨고 컴파일만 확인했다.

## 6. develop 소유 코드 수정

- `auth/config/AuthSecurityConfiguration.java`: 우리가 넣었던 임시 공개를 빼서 develop 원본과 같아졌다(develop 코드 자체 변경은 없음).
- develop 소유 main·test 코드는 그 밖에 수정하지 않았다. `admin/integration/` 패키지에 새 테스트 파일 1개를 추가했다(패키지 전용 픽스처 `InMemoryRedisFixture`·`MutableClock` 재사용 때문).
- `docs/ERD.md`의 develop 문단은 고치지 않고 뒤에 문단만 추가했다.

## 7. 남은 문제·요청

1. **`.claude/skills/ssbp-backend/references/batch-ingest.md` 미반영.** worktree에는 이 파일이 없다(`.claude`에서 git 추적되는 건 `skills/run-ssabangpalbang-frontend/SKILL.md`뿐).
   원래 저장소 작업 트리는 수정 금지라 손대지 않았다. 오케스트레이터가 원래 저장소 쪽에서 스위치·운영 off·옛 경로 언급을 정리해야 한다.
2. **서비스의 null 행위자 경로가 남아 있다.** HTTP로는 도달하지 않지만 `AdminIngestOperations.actor(null)` → `ADMIN:0`, 숫자 컬럼 NULL 처리가 그대로다.
   완전히 막으려면 서비스에서 `Objects.requireNonNull`/양수 검사로 바꾸고 null을 넘기는 postgres 테스트(최소 `AdminApartmentServicePostgresTest` 176·416·419행,
   `ApartmentMergeServicePostgresTest` 여러 곳, `TransactionLinkReviewPostgresTest` 142·144행)를 고쳐 `postgresTest`로 확인해야 한다. 별도 라운드 권장.
3. **운영 안전장치가 바뀌었다.** 이전엔 prod에서 스위치가 강제 off였지만 이제 APARTMENT 권한이 있는 관리자는 운영에서 바로 쓸 수 있다. BATCH_INGEST 13.7의
   "관리자 API는 재적재·I7 0행 확인 뒤에만" 조건은 절차로 지켜야 한다. 문서에는 "안: 재적재·I7 확인 전에는 APARTMENT 권한을 부여하지 않음, 확정 필요"로 적어 뒀다. 사용자 확인 필요.
4. 컬럼 COMMENT의 `member.id` 표기(3절). 고치려면 새 마이그레이션(V65 등, `COMMENT ON COLUMN`만)이 필요하다. 이번 범위에서는 만들지 않았다.
5. 스펙 4종 본문(Intent·I/O 표의 permitAll·스위치 문구, Tasks 체크리스트)은 승인 기록으로 두고 Change Log로만 갱신했다. 본문까지 고칠지는 오케스트레이터 판단.
6. 관리자 웹(`admin/`)·앱 프론트는 아직 이 API를 부르지 않아 바꿀 곳이 없었다. 224·225·227 화면 구현 때 새 경로와 세션·XSRF 클라이언트(`admin/src/api/client.ts`)를 써야 한다.
