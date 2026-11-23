# 04 계약·스펙 검토 — geo-candidate-recommend

(contract-reviewer 반환 본문을 오케스트레이터가 저장. 리뷰어는 읽기 전용이라 파일을 쓰지 못함.)

**결과: BLOCKER 0, MAJOR 0, MINOR 3.** 범위 밖 2건.

## MINOR

- **[m1] 정렬 1순위가 반올림 정수 m라서 1m 미만 동률 후보 중 일부에만 동 번호 2순위가 적용됨** — `backend/.../apartment/admin/transaction/GapRecommendationRanker.java:106-111`(정렬), `:118-127`(동률 판정).
  예: A 55.4m(동 번호 일치 0) / B 55.6m(117건) → 반올림 55·56이라 A 1위, 둘 다 `distanceTied=true`. 54.6/55.4면 둘 다 55라 B 1위.
  스펙 Design Notes("동률일 때만 2순위") vs Always("거리(m) 오름차순")가 모호. K-apt 좌표가 완전히 같은 경우(등촌 1·2, AC 6)는 영향 없음. 담당 backend-dev.
- **[m2] `ingest_gap`의 `payload->>'aptSeq'` 조회에 인덱스 없음** — `AptSeqGeocodeRepository.java:167-176`(`findPendingGaps`). PENDING TRANSACTION 결손 약 4.2만 행 JSONB를
  `idx_ingest_gap_status_type_reason` 앞부분으로 걸러 훑음. 기존 `AdminTransactionGapRepository.java:144`도 같은 방식(신규 결함 아님). 스펙 Design Notes 비용 설명에 누락.
  `transaction_source_record`의 `(payload->>'aptSeq', id)` 인덱스는 V72 `idx_transaction_source_record_apt_seq`(V72:150-151)로 존재. 담당 backend-dev(선택: 문서에 비용 기록 또는 다음 스펙에서 인덱스 검토).
- **[m3] 후보 `address`·`dongName`을 non-null로 표기했지만 DB 컬럼은 nullable** — `V1__init_schema.sql:120,122`. `docs/API.md:39524,39526`("String"),
  `admin/src/api/transactionGaps.ts:215,219`(`string`). 화면은 `groupSummary.ts` fallback으로 null 처리해 깨지지 않음. 담당 backend-dev(API.md nullable), frontend-dev(`string | null`).

## 범위 밖(deferred 후보)

- `Be033ErdV7ConstraintPostgresTest` 매니페스트 기존 실패: V83·V89·V95·V97(field_photo_draft, business_performance, billing ledger) 제약이 매니페스트에 없음
  (`field_photo_draft` grep 0건). V104 CHECK 4개는 추가됐고 `apt_seq_geocode`는 unexpected 목록에 없음. BM 담당 범위.
- `CLAUDE.md`·`.claude/skills/ssbp-*/`는 `.git/info/exclude`에 있어 MR에 들어가지 않음(로컬만 갱신).

## 계약 대조(이상 없음) 요약

- REST: `GapRecommendationResponse` ↔ API.md ↔ `transactionGaps.ts` 필드명·순서·enum·nullable 일치(m3 제외). 응답 코드 4개·409·503(`APARTMENT_GEOCODING_UNAVAILABLE`) 확인.
- Flyway V104: DDL 스펙과 동일, 원격 133개 브랜치 중 V104 사용 없음(V103은 127 브랜치만), guard는 OUT_OF_ORDER만 막음. ERD 반영.
- DemoSeedResetService 보존 추가: 타당.
- 보안: 로그는 aptSeq·status·calls·safe message만, `error_code`는 `KAKAO_HTTP_{status}`/`KAKAO_IO`, 테스트에 키·`KakaoAK`·URL 부정 검사(AptSeqGeocodeServiceTest:248-267),
  GET 경로에 외부 호출·쓰기 없음, 관리자 세션·권한·CSRF 체인, 내부 Token 체인.
- 경계: 매처·`MATCHER_VERSION`·`match_method`·`reason_detail`·groups DTO diff 없음, 자동 연결 경로 없음, 확률·% 없음, 건물명 정렬·필터 미사용.
- 관리자 웹 Q4-B: GEO(최대 3) → SEARCH → REGISTERED, 224·227 화면 미변경, 자동 POST 마운트·aptSeq당 1회, FAILED·503 재시도 없음.
- 동시성·성능: 백필 AtomicBoolean CAS/finally, 연속 FAILED 5건 중단, GET 쿼리 6회(SKIPPED +1).

## 스펙과 다르게 한 결정 판단

- 백엔드 1~9: 모두 타당 또는 수용 가능(5 정수 m 정렬은 m1 참고).
- 프론트 1~8: 타당. 4(224 중복 확인 쿼리를 `KAPT_LOAD_FAILED` 안내용으로만 유지)는 Q4-B 위반 아님.

## Acceptance 대조

모든 AC 충족(코드·테스트 근거 확인). 예외:
- migration_guard PASS — 커밋 후 명령이라 아직 검증 안 함(병합 직전 develop 번호 재확인 후 실행 필수).
- 화면 수동 확인(11350-120·11500-54·11500-57, 503 안내) — 브라우저 확인 안 함.
