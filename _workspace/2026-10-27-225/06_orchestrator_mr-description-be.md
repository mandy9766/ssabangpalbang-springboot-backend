## 📌 관련 작업

- Jira: S15P31F104-225 [ADMIN-FE-002] 미매칭 실거래 관리 화면(화면 요청으로 BE 보강)
- 관련 이슈: S15P31F104-207(묶음 조회 API 원 구현)

> **먼저 머지:** 225 화면 MR보다 먼저 머지해야 합니다.

## 📝 작업 요약

관리자 미매칭 실거래 묶음 조회 API에 `aptSeq` 정확 일치 필터를 추가했습니다. 225 작업 화면이 새로고침이나 다른 화면에서 돌아올 때도 해당 단지 묶음 하나를 서버 집계로 다시 얻을 수 있게 합니다.

## 🔧 주요 변경 사항

- `GET /api/v1/admin/apartment/transaction-gaps/groups`에 선택 파라미터 `aptSeq` 추가(정확 일치, `districtCode`·`reasonCode`와 AND, 결과 0 또는 1개 묶음)
- 개수·묶음 키·결손 조회 세 쿼리에 같은 조건 적용, 응답 형식·정렬·페이지 규칙은 그대로(하위 호환)
- 검증은 결손 목록 조회와 같은 규칙(앞뒤 공백 제거, 빈 값은 필터 없음, 20자 초과 400 `COMMON_INVALID_REQUEST`)
- WebMvc·Postgres 테스트 추가, `docs/API.md` 묶음 조회 절, 207 스펙 Change Log

## 🧩 변경 범위

- [ ] Frontend
- [x] Backend
- [ ] AI
- [ ] Database
- [ ] Infra / CI/CD
- [x] 문서
- [ ] 기타

## ✅ 테스트 결과

### 테스트 수행 여부

- [x] 변경 범위에 맞는 테스트를 완료했습니다.
- [ ] 테스트를 수행하지 못했습니다.

### 수행한 테스트

- 테스트 방법: `./gradlew compileJava compileTestJava`, `./gradlew test --tests '*AdminTransactionGap*'`, `./gradlew postgresTest --tests '*AdminTransactionGap*'`, 로컬 백엔드로 225 화면 연동 확인
- 테스트 환경: 로컬 Windows, JDK 17, Docker(Testcontainers)
- 테스트 결과: 컴파일 성공, `AdminTransactionGapControllerTest` 7/7(신규 2), `AdminTransactionGapQueryPostgresTest` 8/8(신규 2: 정확 일치, 다른 필터와 AND, 앞뒤 공백, 빈 값, 없는·접두어·대소문자 다른 aptSeq 빈 결과, 21자 400)

### 테스트하지 못한 항목

- 미수행 항목: 전체 `test`·`postgresTest` 스위트
- 사유: 변경이 한 API의 선택 파라미터 추가로 한정돼 관련 테스트만 실행
- 추후 확인 계획: CI에서 전체 실행

## 📸 실행 결과 또는 화면

해당 없음

## 🗄️ DB 및 API 변경

- [ ] DB 스키마 변경
- [ ] Flyway 마이그레이션 추가
- [x] API 요청 또는 응답 변경
- [x] Swagger 또는 API 명세 수정
- [ ] 해당 없음

변경 내용: 묶음 조회 Query Parameter에 `aptSeq`(선택) 추가. 응답은 변경 없음.

## ⚠️ 리뷰 시 확인할 부분

- `ingest_gap`에 `payload ->> 'aptSeq'` 인덱스는 없습니다(결손 목록 조회와 같은 상태, 결손 수 실측 후 판단으로 스펙 Deferred).
- 빈 `aptSeq`는 400이 아니라 필터 없음입니다(기존 결손 목록 규칙과 일치).

## ☑️ 최종 체크리스트

- [x] 최신 develop 내용을 현재 브랜치에 반영했습니다.
- [x] 로컬 빌드 또는 실행에 성공했습니다.
- [x] 변경 범위에 맞는 테스트를 수행했습니다.
- [x] 불필요한 디버깅 코드와 주석을 제거했습니다.
- [x] 비밀번호, 토큰, 인증서 등 비밀정보를 포함하지 않았습니다.
- [x] 필요한 문서와 API 명세를 함께 수정했습니다.
- [x] MR 제목과 커밋 메시지가 팀 컨벤션에 맞습니다.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
