# QA 결과 (2026-11-06 실행, 브랜치 feature/geo-candidate-recommend, 미커밋)

| 레이어 | 명령 | 결과 | 비고 |
|---|---|---|---|
| backend | `./gradlew compileJava compileTestJava` | 성공 | 변경 없이 UP-TO-DATE(앞선 빌드 산출물 재사용) |
| backend | `./gradlew test` (전체) | 통과 3948 / 실패 0 / 오류 0 / 스킵 40 | build/test-results/test/*.xml 합산. BUILD SUCCESSFUL 5m07s |
| backend | `./gradlew postgresTest --tests '*AptSeqGeocode*' --tests '*AdminTransactionGapQueryPostgresTest' --tests '*Be033ErdV7ConstraintPostgresTest'` | 31건 중 통과 30 / 실패 1 | AptSeqGeocodePostgresTest 12/12, AdminTransactionGapQueryPostgresTest 14/14, Be033 4/5 |
| admin | `npm run typecheck` | 성공 | tsc app + node 둘 다 오류 없음 |
| admin | `npm run test` (vitest) | 통과 576 / 실패 0 (파일 47개) | |
| admin | `npx vite build` | 성공 | 청크 500kB 초과 경고만(기존 단일 번들, 이번 변경 무관 성격). dist는 git status에 나타나지 않음(무시됨) |
| admin | lint | 미실행 | package.json에 lint 스크립트 없음(확인함) |
| 비밀값 | `grep -rn "KakaoAK\|rest-api-key" backend/src/test` | 새 테스트에 실제 키 없음 | 아래 참조 |
| migration | `migration_sql_policy.inspect_sql(V104, reviewed=False)` | 위반 0건(빈 리스트) | python -I로 함수 직접 호출 |

## 실패 상세
- `Be033ErdV7ConstraintPostgresTest > 현재_운영_스키마의_FK_UNIQUE_CHECK_정의가_확정_매니페스트와_일치한다()` (Be033ErdV7ConstraintPostgresTest.java:1047, AssertJMultipleFailuresError 4건)
  - failure 1 [foreign keys], 2 [cascade foreign keys], 3 [unique constraints], 4 [check constraints] 모두 "but the following elements were unexpected"(실제 스키마에는 있으나 매니페스트에 없음) 형태. 누락("could not find") 표지는 0건.
  - 예상에 없음 항목 예시(원문):
    - FK: `bm_billing_contract(business_id)->business_account(id)`, `bm_inquiry(member_id)->member(id)`, `business_performance_event(impression_id)->business_performance_event(id)`, `field_photo_draft(member_id)->member(id)`, `service_metric_event(business_id)->business_account(id)`, `business_metric_viewer(business_id)->business_account(id)` 등
    - cascade FK: `business_performance_event(impression_id)->business_performance_event(id)`, `bm_inquiry_action(inquiry_id)->bm_inquiry(id)`
    - UNIQUE: `bm_billing_contract(business_id,reference,contract_version)`, `bm_billing_source(source_id)`, `bm_inquiry(member_id,request_id)`, `service_metric_event(member_id,origin,event_id)`, `field_photo_draft(apply_request_id)` 등 14건
    - CHECK: `bm_billing_invoice.bm_billing_invoice_tax_check`, `bm_inquiry.bm_inquiry_check`, `field_photo_draft.ck_field_photo_draft_status`, `service_metric_event.service_metric_event_check`, `business_metric_grant_audit.business_metric_grant_audit_action_check` 등
  - 서로 다른 unexpected 항목 총 104개, 관련 테이블 18개: bm_billing_{adjustment,contract,invoice,operation,payment,source}, bm_inquiry, bm_inquiry_action, business_metric_grant_audit, business_metric_viewer, business_performance_event, field_photo_draft(+_observation, _suggestion), field_record(ck_field_record_photo_draft_source), photo_job(draft_id FK), service_metric_consent, service_metric_event.
  - `apt_seq_geocode`가 포함된 unexpected/missing 항목은 0개. 이번 변경이 추가한 apt_seq_geocode 4개 CHECK(status, address_kind, coordinate, attempt_count)는 매니페스트와 일치(actual 목록에 `apt_seq_geocode.ck_apt_seq_geocode_attempt_count` 존재, 불일치 보고 없음).

## Be033 실패 원인 판정: backend-dev 주장 "이번 변경과 무관" = 타당(확인됨)
근거:
1. unexpected 104개 중 apt_seq_geocode 항목 0개(위 집계). 누락 0건.
2. 해당 테이블들의 출처 마이그레이션은 모두 이번 브랜치 이전 커밋이며 HEAD의 조상(`git merge-base --is-ancestor`로 확인):
   - V83 field_photo_draft, V89 add_photo_draft_analysis — 9d77b9c0 (S15P31F104-236)
   - V93 service_metrics, V94 bm_inquiry, V95 business_performance(business_metric_viewer 포함) — 60493dcc (S15P31F104-275 develop 통합)
   - V97 test_business_billing_ledger(bm_billing_*) — d134b8fe (S15P31F104-174)
   모두 `git log origin/develop` 기준 develop 커밋이다.
3. `git diff origin/develop -- Be033ErdV7ConstraintPostgresTest.java`는 `+` 5줄(주석 1 + apt_seq_geocode CHECK 4개)만 추가. 즉 develop의 매니페스트에도 bm_*/business_metric_*/field_photo_draft 항목이 없고, 이번 변경은 그것을 건드리지 않았다. `grep bm_billing\|business_metric`으로 매니페스트에서 0건 확인.
4. 따라서 develop 쪽 매니페스트 갱신 누락으로 develop에서도 동일하게 실패할 가능성이 높다(추정). 담당: develop 쪽 해당 기능(S15P31F104-174/236/275 계열) 매니페스트 보강. 이번 변경(backend-dev) 수정 불필요.
   주의: 기존 변경 이력상 같은 테스트가 develop에서 통과했는지는 확인하지 못함.

## 비밀값 검사
`KakaoAK` 매칭: AptSeqGeocodeServiceTest:264(`doesNotContain("KakaoAK")` 단언, 키 아님), KakaoGeocodingClientTest:38,80(`KakaoAK kakao-test-key` 가짜 값), 기존 KakaoLocalPoiClientTest/KakaoWalkingRouteClientTest/KakaoRegionClientTest(`test-key` 류 더미). `rest-api-key` 매칭 없음. 실제 키로 보이는 값 없음.

## 미실행
- develop 원본 상태에서 Be033 재현 — 미실행. 워크트리/체크아웃 전환이 필요해 "코드 변경 없이" 조건에 맞지 않고, 위 1~3의 정적 근거로 충분하다고 판단.
- `migration_guard.py` — 미실행(커밋 후 CI 명령). 대신 `migration_sql_policy.inspect_sql`을 V104에 로컬 실행: 위반 0건.
- admin lint — 스크립트 없음.
- Docker 사용 postgresTest 전체(`./gradlew postgresTest` 전체 범위) — 지정된 3개 필터만 실행.
