# 03 backend-dev (Agent C) 변경 요약: 문서 + 공통 보안 (2026-10-26)

입력: `fix-request.md`(B Low 공통 2건, C 문서), `03_backend-dev-A_changes.md`, `03_backend-dev-B_changes.md`, 이전 실행의 03 문서 4개
(`2026-10-22-223`, `2026-10-22-238`, `2026-10-22-207`, `2026-10-23-226`). A·B 기능 로직은 바꾸지 않았다. 커밋하지 않았다.
**테스트는 작성만 하고 실행하지 않았다(지시).** 실행한 것은 `gradlew.bat compileJava compileTestJava`뿐이다.

## 항목별 상태

| # | 항목 | 상태 |
| --- | --- | --- |
| 1a | 운영(`prod`) 프로필에서 스위치 강제 꺼짐 + 문구 정정 + 단위 테스트 | 완료 |
| 1b | permitAll 경로와 404 스위치 경로 단일 상수 + 컨트롤러 매핑 대조 테스트(이관 경로 포함) | 완료 |
| 2 | Spec Change Log 4종(223·238·207·226) | 완료(frozen 블록 미수정, Code Map에 2026-10-26 줄 추가) |
| 3 | BATCH_INGEST.md runbook(V38~V45+match-v2, 로컬 재실행 시 남는 표, I7=0 운영 조건, D4) | 완료 |
| 4 | BATCH_INGEST_VERIFICATION.md I1·I9 | 완료 |
| 5 | skill reference batch-ingest.md 요약 | 완료 |
| 6 | API.md 409(tryLock) 문구 통일, 238 "동시 요청 404" 수정 | 완료 |

## 변경 파일

### 코드(공통 보안)
- `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/AdminApartmentApiConfiguration.java`
  - 관리자 경로 단일 정본 `public static final List<String> ADMIN_API_PATH_PATTERNS`(223 `/apartments`·`/**`(이관·병합 포함) + 207·226 경로 12개)와 배열 복사본 `adminApiPathPatterns()`. 옛 `TRANSACTION_ADMIN_PATH_PATTERNS`는 다른 곳에서 쓰지 않아 이 목록으로 합쳤다.
  - 생성자에 `Environment` 추가. `effectiveEnabled`: 설정이 `true`여도 `prod` 프로필이 활성이면 `false`이고 경고 로그 1회(`[admin-api]`). 인터셉터는 계산된 boolean만 본다. `isEnabled()` 추가.
- `backend/src/main/java/com/ssafy/ssabangpalbang/auth/config/AuthSecurityConfiguration.java` — `TEMPORARY_PUBLIC_ADMIN_PATHS = AdminApartmentApiConfiguration.adminApiPathPatterns()`(하드코딩 목록 제거), 주석 갱신
- `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/AdminApartmentApiProperties.java` — Javadoc(prod 강제 꺼짐)
- `backend/src/main/resources/application-prod.yaml`, `application.yaml` — "환경변수가 아니라 이 파일을 바꿔…" 문구를 사실대로 고침(환경변수 `ADMIN_APARTMENT_API_ENABLED`가 파일보다 우선하지만 prod는 코드에서 끔)
- 신규 테스트 `backend/src/test/java/com/ssafy/ssabangpalbang/apartment/admin/AdminApartmentApiConfigurationTest.java`(단위, Spring 컨텍스트 없음)
  - prod + enabled=true → 꺼짐, 인터셉터 `RESOURCE_NOT_FOUND`
  - prod가 다른 프로필과 함께여도 꺼짐
  - prod가 아니면 설정값을 따름
  - 배열 복사본
  - `apartment.admin` 패키지의 `@RestController` 매핑 전부(클래스+메서드 경로, `{변수}`는 값으로 치환)가 `ADMIN_API_PATH_PATTERNS`의 `PathPattern`에 맞는지. 이관 2경로 등 대표 경로가 스캔되는지도 확인한다

### 문서
- `docs/review/spec-admin-apartment-registry.md`(223) — Change Log: 2026-10-22 구현 편차 #1~#11, A 편차(V45 이관 이력 표, 한 트랜잭션 아님 + 엔진 미리보기 사전 검사 + `PARTIAL|FAILED`, 단지 전체 규칙이 동을 덮음 + `OTHER_APARTMENT_TRANSACTIONS_MOVED`, 지운 규칙 이전 + `DELETED_MATCH_RULE_MOVED`, PATCH 미리보기 엔드포인트 없음·`matchingWarning` 위치·계산, `ADMIN_APARTMENT_INGEST_RUNNING`·tryLock·409 순서, 이관 대상 조건), `MATCHER_VERSION` 미변경(오케스트레이터 결정·이유), 공통 보안. Code Map에 V45·`transfer/`·계산기·스위치 줄
- `docs/review/spec-apartment-merge.md`(238) — Change Log: `dong_name`·`created_at`, Chunk 끝 재계산, 연쇄 병합, 기타 편차, MANUAL 흡수 금지(검사 순서, 매트릭스 행 도달 불가, 경고 2개 삭제, 후보 KAPT만), `UNFINISHED_RELINK`, tryLock 409 의미, V44(+V45) FK 없는 apartment id 비이전 결정
- `docs/review/spec-admin-transaction-gap-link.md`(207) — Change Log: 구현 편차 16건(runExclusive 규칙 삭제 포함, 제외 스냅샷, `TradeReadItem`, RAW 키, `candidateApartmentIds` in `reason_detail`, 원문 run 정보, V43 추가 제약·`ADMIN:{id}` 처리자, 추가 응답 필드, 201/200, `pendingGapsNotCovered`, `existingTransactionsAffected`, 재수집 구 제한 + 재처리 Step 실행, aptSeq 있는 결손만 묶음, `exclusion_rule_id` 비움, I10·I11·INFO1, `FOR SHARE`), B의 D3·D5·재수집 tryLock·원인별 응답·`relinkRequest`. Code Map에 `warning/` 줄
- `docs/review/spec-admin-transaction-relink.md`(226) — Change Log: 구현 결정 1~16, B의 D2, D4, 재시도 목표 확인(409 `RELINK_TARGET_INVALID`, cause 목록), 기동 정리 PARTIAL/FAILED + `INTERRUPTED`, `ruleDetachCount`/`recoveredTo`, `relinkRequest` 통일, `LinkWarnings` → `SourceWarnings`, 잠금 409. Code Map에 `SourceWarnings`(옛 `LinkWarnings`) 줄
- `docs/BATCH_INGEST.md`
  - 7절 1단계·13.7 1단계: V38~V45와 match-v2 함께 배포 후 재적재
  - 13.7 끝: "재적재와 관리자 API" 소절. I7=0 이후에만 관리자 API 사용, 16.6 운영 생략(D4, I12 확인), 로컬 재실행 시 남는 테이블 표(원문·검수·재연결 이력·제외 규칙·이관 이력·규칙/병합/별칭)와 깨끗한 리허설용 선택 TRUNCATE
  - 16.6 머리: 운영 생략 안내(D4, prod에서는 스위치로 404)
  - 14.2 I9: 이관으로 지운 id도 뺌(`apartment_transfer_history.manual_apartment_id`)
- `docs/review/BATCH_INGEST_VERIFICATION.md` — I1 `fetched = matched + gap + excluded`, I9 비고와 5.2 8단계 비교 SQL에 병합·이관 id 제외(과거 기록인 4절 164-A 문구는 그대로)
- `.claude/skills/ssbp-backend/references/batch-ingest.md` — "관리자 데이터 정정 (223·238·207·226)" 절(스위치·경로 단일 목록, 공통 잠금 tryLock 409와 I7 조건, 223 수동 등록·이관, 238 병합 K-apt만, 207 원문·규칙·제외, 226 match-v2·엔진·검수·D2·D4), 매처 match-v2·약칭 한 줄, 점검 I1·I10~I12·INFO1, 결정 3의 `MANUAL-{aptSeq}` → `MANUAL-{UUID v4}`, 마이그레이션 V41~V45
- `docs/API.md`
  - 임시 공개 안내·223 공통 정책 스위치 문구: prod는 설정·환경변수와 관계없이 코드에서 끔, 경로 단일 상수
  - 223 공통 "동시 실행": 같은 요청의 동시 중복 포함, `tryLock`
  - 238: "같은 병합 동시 요청 → 404"를 "겹친 요청은 409, 첫 병합이 끝난 뒤 재요청은 404"로 고침. "적재 Job과 배타"를 다른 관리자 변경·동시 요청 포함으로, Exception 409 행, 검사 순서, 실행 처리 기준 1, 프론트 처리 409 안내
  - 207: 규칙 적용·삭제, 제외 생성의 처리 기준·Exception 409 문구를 "적재 Job·다른 관리자 변경(동시 중복 포함), 기다리지 않음"으로
  - 226 공통 "동시 실행 차단": 223 변경·같은 요청 동시 중복 포함, `tryLock`

## 실행한 명령

- `cd backend && gradlew.bat compileJava compileTestJava` — **BUILD SUCCESSFUL**(A·B 작업 트리 포함).
- 테스트 미실행(지시). 나중에 돌릴 명령:
  - `./gradlew test --tests '*AdminApartmentApiConfiguration*' --tests '*ControllerDisabled*' --tests '*AdminApartmentController*' --tests '*AdminApartmentTransferController*' --tests '*AdminApartmentMergeController*' --tests '*AdminMatchRuleController*' --tests '*AdminExclusionController*' --tests '*AdminTransactionGapController*' --tests '*TransactionRelinkController*' --tests '*TransactionLinkController*'`
  - 보안 체인을 쓰는 다른 `@WebMvcTest`(예: `com.ssafy.ssabangpalbang.auth.*`)도 회귀 확인 권장(permitAll 목록 출처만 바뀜, 값은 같음)

## 다르게 하거나 해석한 점

1. **prod 강제 방식:** `@Profile` 빈 분리 대신 `Environment.acceptsProfiles("prod")`로 계산했다. 한 클래스에서 끝나고 WebMvc 슬라이스 테스트(`@Import(AdminApartmentApiConfiguration.class)`)가 그대로 동작한다. BE-071 후 운영에서 켜려면 이 클래스를 고쳐야 한다(문서에 적음).
2. **단일 정본 위치:** `AdminApartmentApiConfiguration`(apartment.admin)에 두고 `AuthSecurityConfiguration`(auth.config)이 정적 상수를 참조한다. 빈 주입이 아니라 클래스 참조라 도메인 간 리포지토리 주입 규칙에 걸리지 않는다. 동등성 테스트 대신 같은 상수를 쓰게 하고, 빠진 경로를 잡는 컨트롤러 매핑 대조 테스트를 두었다.
3. **Spec Change Log 날짜:** 모든 항목을 2026-10-26 기록으로 추가하고 원래 구현일(2026-10-22/23)을 괄호로 밝혔다.
4. **로컬 재실행 시 TRUNCATE 안내:** 선택 사항으로만 적었다(복제본에서, 규칙·제외·병합·이관 결정은 남김).

## 다른 에이전트·문서 요청

- **A(선택):** `ApartmentMergeService.merge` Javadoc `@throws`의 "409 적재 실행 중"과 병합 컨트롤러 Swagger 409 설명에 "다른 관리자 변경·동시 요청"을 넣으면 API.md와 맞는다(기능 로직 아님, 손대지 않음).
- **frontend(224·225·227):** 409 `*_INGEST_RUNNING`은 적재뿐 아니라 다른 관리자 변경·같은 요청 중복 클릭에도 온다. 238 병합 동시 클릭은 404가 아니라 409.
- **infra:** 없음. 운영에 `ADMIN_APARTMENT_API_ENABLED=true`가 있어도 prod 프로필이면 꺼진다.

## 남은 이슈

- 모든 테스트 미실행. `AdminApartmentApiConfigurationTest`의 클래스패스 스캔은 `apartment.admin` 패키지만 본다(그 밖 패키지의 관리자 컨트롤러가 생기면 범위를 넓혀야 함).
- API.md의 다른 절(관리자 외)에서 같은 잠금 문구를 쓰는 곳은 확인하지 않았다.
