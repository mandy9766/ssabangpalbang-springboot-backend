## 📌 관련 작업

- Jira: 없음
- 관련 이슈: 관리자 미매칭 실거래 후보 추천 개선(스펙 `docs/review/spec-geo-candidate-recommend.md`)

## 📝 작업 요약

미매칭 실거래 작업 화면의 "추천 아파트"를 단지명 유사도 기반 후보에서 aptSeq 묶음 대표 주소의 카카오 지오코딩 거리 기반 후보(같은 법정동 단지 중 가까운 순 최대 3개)로 바꿨습니다.
후보마다 거리·거리 동률·준공연도 차이·동 번호 앞자리와 단지 번호 일치·같은 aptSeq 기존 연결 수·매처 후보 여부를 근거로 보여 주고, 자동 연결은 하지 않습니다(관리자가 기존 수동 규칙으로 확정).
운영 기준 대기 결손 42,290건이 aptSeq 5,012개로 묶여, 묶음 하나를 확정하면 그 거래가 한 번에 풀립니다.

## 🔧 주요 변경 사항

- `V104__create_apt_seq_geocode.sql`: aptSeq 대표 주소·카카오 좌표·건물명 캐시 테이블(후보·근거는 저장하지 않고 조회 때 계산)
- 관리자 API: `GET /api/v1/admin/apartment/transaction-gaps/groups/{aptSeq}/recommendations`(외부 호출·쓰기 없음), `POST .../recommendations/geocode`(카카오 실패 시 503 `APARTMENT_GEOCODING_UNAVAILABLE`)
- 내부 API: `POST /internal/v1/batch/apt-seq-geocodes/backfill`(운영 1회 백필, 동시 실행 409), `GET /internal/v1/batch/apt-seq-geocodes/calibration`(정답 거리 분포 등 집계)
- 대표 주소: 원문 최빈 지번 → 실패 시 최빈 도로명, 카카오 결과는 `b_code`가 대표 법정동과 같은 것만 채택. 거리는 하버사인, 반경 기본 1,000m(`apartment.gap-recommendation.max-distance-meters`)
- `KakaoGeocodingClient`·`GeocodingCandidate`: `road_address.building_name` 추가(기존 생성자 유지)
- 관리자 웹: 추천 표 = 거리 추천 최대 3개 → 검색으로 고른 단지 → 방금 등록 단지(매처·같은 값·224 중복·저장 연결 후보 행 제거). "거리"·"근거" 열, 대표 주소 줄, 상태 안내, 화면 진입 시 캐시 없으면 지오코딩 1회 자동(실패 시 자동 재시도 없음)
- `apt_seq_geocode`를 데모 리셋 보존 목록에 추가
- 문서: `docs/API.md`, `docs/BATCH_INGEST.md` 17절, `docs/ERD.md`, `docs/deferred-work.md`
- 바뀌지 않는 것: `ApartmentMatcher`·`MATCHER_VERSION`·`match_method`·결손 `reason_detail`, 기존 묶음·목록 API 응답

## 🧩 변경 범위

- [x] Frontend
- [x] Backend
- [ ] AI
- [x] Database
- [ ] Infra / CI/CD
- [x] 문서
- [ ] 기타

## ✅ 테스트 결과

### 테스트 수행 여부

- [x] 변경 범위에 맞는 테스트를 완료했습니다.
- [ ] 테스트를 수행하지 못했습니다.

### 수행한 테스트

- 테스트 방법: `./gradlew compileJava compileTestJava`, `./gradlew test`, `./gradlew postgresTest --tests '*AptSeqGeocode*' --tests '*AdminTransactionGapQueryPostgresTest' --tests '*Be033ErdV7ConstraintPostgresTest'`, `admin`: `npm run typecheck`, `npm run test`, `npx vite build`
- 테스트 환경: Windows 로컬, Docker Postgres
- 테스트 결과:
  - backend test 3,948 통과 / 실패 0 / 스킵 40
  - postgresTest 31 중 30 통과(AptSeqGeocodePostgresTest 12/12, 기존 묶음 조회 14/14). 실패 1건은 `Be033ErdV7ConstraintPostgresTest` 제약 목록 일치 — develop에 이미 있는 BM·사진 테이블(V83·V89·V93~V95·V97) 제약 104개가 매니페스트에 없어서이며 `apt_seq_geocode` 항목은 없음(이번 변경 무관, deferred 등록)
  - admin typecheck 성공, vitest 576 통과(47파일), vite build 성공
  - develop(d2a991de) 병합 후 재확인: 관련 backend 테스트 통과, postgresTest(AptSeqGeocode*, Be033) 17 중 16 통과(실패는 위 Be033 기존 항목 104개 그대로, V103 위치 원장·V104 항목 없음), admin typecheck·576 통과. 충돌은 `docs/deferred-work.md` 1건(양쪽 항목 모두 유지)
  - 사전 검증(운영 DB 읽기 전용 + 카카오 실제 호출): 중계그린1단지(11350-120) 지번 502-1 → 중계그린 111m 1위, 등촌1,2단지(11500-54)·7,8단지(11500-57) 두 단지 동률(55m·63m), 동 번호 앞자리로 2단지·8단지 구분

### 테스트하지 못한 항목

- 미수행 항목: 브라우저 화면 확인, `postgresTest` 전체
- 사유: 로컬 DB에 해당 묶음 데이터 없음, 시간상 지정 필터만 실행
- 추후 확인 계획: 배포 뒤 운영 백필·보정 측정(`BATCH_INGEST.md` 17.6)과 화면 확인

## 📸 실행 결과 또는 화면

해당 없음(배포 후 첨부)

## 🗄️ DB 및 API 변경

- [x] DB 스키마 변경
- [x] Flyway 마이그레이션 추가
- [x] API 요청 또는 응답 변경
- [x] Swagger 또는 API 명세 수정
- [ ] 해당 없음

변경 내용: 새 테이블 `apt_seq_geocode`(V104, 기존 행 변경 없음). 관리자 API 2개·내부 API 2개 추가, 기존 API 응답 불변. 응답 코드 4개, 에러 코드 `BATCH_APT_SEQ_GEOCODE_ALREADY_RUNNING`(409) 추가.

## ⚠️ 리뷰 시 확인할 부분

- 정렬은 반올림 정수 m → 동 번호 일치 건수 → id. 1m 미만이지만 반올림 값이 다른 후보는 동 번호 기준이 적용되지 않음(검토 MINOR, deferred)
- 카카오 키·`Authorization`·URL이 로그·응답·테스트에 없는지(서비스 테스트에서 부정 검사)
- 배포 뒤 운영 백필은 04:00 정기 배치 시간을 피해서 실행

### Flyway 변경이 있는 경우

- 기존 develop migration 파일의 내용·이름·번호·권한은 변경하지 않았습니다.
- 최신 develop 기준 `python infra/cd/migration_guard.py --base origin/develop --head HEAD` 결과: `MIGRATION_GUARD=PASS` (BASE d2a991de, HEAD c083e44c, develop 병합 후)
- 신규 migration 파일명 / SHA-256: `V104__create_apt_seq_geocode.sql` / `5189ddb47f6bc085b30f62af19c94c67431735f64350b34eec941241f910e4dc` (develop 최고 V103 다음 번호)
- 순수 트리거 자동 문법 검사 결과 / CD의 카탈로그·실제 연결 검사 결과(해당 시; 개별 사람 해시 승인 불필요): 해당 없음(트리거 없음). 로컬 `migration_sql_policy.inspect_sql` 위반 0
- MR `flyway-guard` 검사 결과 / 검사한 소스·develop SHA: (MR 생성 후 기입)
- 현재 MR source SHA·ref·head pipeline의 guard 봇 결과와 전체 CI 연동 확인(옛 PASS·전체 pipeline 성공만으로 대체하지 않음): (MR 생성 후 기입)
- exporter·worker의 최근 실제 검사 완료 증거(상태 생성 시각은 heartbeat가 아님): (MR 생성 후 기입)
- `UNSUPPORTED_SQL`·repeatable/placeholder·임의 함수·카탈로그 불확실 등 자동 정책 범위 밖 변경의 별도 운영 설계(해당 시; 승인 해시로 우회 불가): 해당 없음
- 운영 적용 여부와 백업·격리 복원 증빙은 MR 코드 검증과 별도로 기록합니다.

## ☑️ 최종 체크리스트

- [x] 최신 develop 내용을 현재 브랜치에 반영했습니다.
- [ ] 로컬 빌드 또는 실행에 성공했습니다.
- [x] 변경 범위에 맞는 테스트를 수행했습니다.
- [x] 불필요한 디버깅 코드와 주석을 제거했습니다.
- [x] 비밀번호, 토큰, 인증서 등 비밀정보를 포함하지 않았습니다.
- [x] 필요한 문서와 API 명세를 함께 수정했습니다.
- [ ] MR 제목과 커밋 메시지가 팀 컨벤션에 맞습니다.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
