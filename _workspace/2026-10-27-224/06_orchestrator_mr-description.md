## 📌 관련 작업

- Jira: S15P31F104-224 [ADMIN-FE-001] 아파트 기준정보 관리 화면
- 관련 이슈: S15P31F104-223·238(짝 BE, 머지됨), S15P31F104-212(관리자 웹 공통), S15P31F104-225·227(이 MR의 공통 기반을 재사용)

## 📝 작업 요약

관리자 웹에 아파트 기준정보 목록·상세·등록·수정, K-apt 보류 단지 전환·별개 확정, 분할 단지 병합·수동 단지 삭제·이관 화면을 추가했습니다. 등록은 기존 단지 검색 → 주소 검색·지도 좌표 확인 → 서버 중복 확인 순서로만 할 수 있고, 중복 의심·K-apt 적재 실패·후보 없음을 서로 다르게 보여 줍니다. 225(미매칭)·227(검수·재연결)이 쓸 공통 기반을 함께 만들었습니다.

## 🔧 주요 변경 사항

- 아파트 목록(검색어·시군구·출처 필터, 페이지·필터 URL 동기화), 상세(출처 태그, 모르는 값 "모름", 병합 별칭), 수동 단지 수정(K-apt 단지는 수정·전환·이관 차단)
- 등록: 주소 검색 후보 선택 → Leaflet + OpenStreetMap 지도에서 좌표 확인·핀 이동 → 중복 확인(후보 전부 확인 체크 전 등록 비활성, 확인 후 입력 변경 시 재확인) → 등록. 서버 400 필드 오류·법정동 불일치·503 매핑
- 225 진입·복귀 계약: `/apartments/new?returnTo=&name=&address=&legalDongCode=&dongName=&aptSeq=`, 복귀 시 `linkApartmentId`. `returnTo`는 `/transactions/` 내부 경로만 허용, 복귀 화면 이름을 경로로 구분
- K-apt 보류 목록: 수동 단지로 전환(같은 id·참조 보존 안내)·별개 확정
- 분할 단지 병합·수동 단지 삭제·이관: 미리보기(참조 13종 이동·삭제 건수, 경고) → 확인 체크 → 실행, 결과(SUCCEEDED/PARTIAL) 분기
- 공통 기반: `api/client.ts`의 `ApiError.data`(추가만), `apiErrors.ts`(오류 문구·실행 중 409 판정·조회 403), 아파트·병합·이관 API 타입과 함수·쿼리 키, `CompareCard`·`ImpactPreviewPanel`·`ServerWarningList`·`QueryErrorResult`·`ApartmentSearchSelect`·`ApartmentSourceTag`, `useSingleFlight`(연타 1회 전송)
- 의존성 추가: `leaflet`, `react-leaflet`, `@types/leaflet`(지도는 지연 로드 청크)
- README 아파트 절, 스펙 `docs/review/spec-admin-apartment-web.md`

## 🧩 변경 범위

- [x] Frontend
- [ ] Backend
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

- 테스트 방법: `cd admin && npm run typecheck && npm test && npm run build`, `npx prettier --check`, 로컬 실제 백엔드(local 프로필, 최신 develop)로 headless Chrome 수동 시나리오
- 테스트 환경: 로컬 Windows, Node, 로컬 PostgreSQL(아파트 3,381건)·Redis·Kafka
- 테스트 결과: typecheck 0 오류, vitest 10파일 103건 통과, build 성공(antd 메인 청크 크기 경고만), prettier 통과. 실제 API로 목록·검색·필터, 등록 끝단(201)·법정동 불일치 400·주소 검색 503, 수정 저장(선택값 null), 225 진입 → 등록 → 복귀(`linkApartmentId`), 이관 미리보기·실행(SUCCEEDED), 병합 미리보기(13종), 중복 제출(연타 시 요청 1건), 세션 만료·조회 실패 재시도, K-apt 단지 편집 차단 확인. 콘솔 오류 0

### 테스트하지 못한 항목

- 미수행 항목: `matchingWarning` 표시, 이관 PARTIAL/FAILED 결과, K-apt 적재 실패 판정·보류 단지 전환·별개 확정 실사례, 권한 회수 후 접근, 병합 실행
- 사유: 로컬 DB에 원문 기록·적재 실패 결손·보류 결손이 없고, 권한 회수는 DB 쓰기가 필요하며, 병합은 기존 K-apt 데이터를 바꾸므로 미리보기까지만 실행
- 추후 확인 계획: 재적재 후 데이터가 있는 환경에서 확인(단위 테스트로 분기 로직은 검증)

## 📸 실행 결과 또는 화면

로컬 확인 스크린샷은 작성자 PC에 보관(목록·등록·중복 확인·이관 결과). 필요하면 리뷰 중 공유합니다.

## 🗄️ DB 및 API 변경

- [ ] DB 스키마 변경
- [ ] Flyway 마이그레이션 추가
- [ ] API 요청 또는 응답 변경
- [ ] Swagger 또는 API 명세 수정
- [x] 해당 없음

변경 내용: 없음(짝 BE API를 그대로 사용). 백엔드 개선 요청은 스펙 "다른 레이어 요청" R1~R7에 정리(적재 재시도 API, 법정동 검색, 주소 검색 시군구·법정동 이름, 보류 후보 이름, 관리자 이름 조회, API.md 표기 정정, 아파트 id로 이관 이력 조회).

## ⚠️ 리뷰 시 확인할 부분

- `admin/src/api/client.ts`는 FE-035 공통 파일입니다. `ApiError`에 서버 오류 `data`만 추가했고 401/403/CSRF 동작은 그대로입니다.
- 225·227이 import하는 공용 이름·props(README "225·227이 가져다 쓰는 것")를 바꾸면 두 화면에 영향이 있습니다.
- 지도는 OpenStreetMap 타일을 씁니다(키 불필요, 저작권 표기 포함).
- 운영 배포 시: 재적재와 점검 I7 확인 전에는 관리자에게 APARTMENT 권한을 주지 않는 안이 BATCH_INGEST.md 13.7에 제안돼 있습니다(확정 필요).

## ☑️ 최종 체크리스트

- [x] 최신 develop 내용을 현재 브랜치에 반영했습니다.
- [x] 로컬 빌드 또는 실행에 성공했습니다.
- [x] 변경 범위에 맞는 테스트를 수행했습니다.
- [x] 불필요한 디버깅 코드와 주석을 제거했습니다.
- [x] 비밀번호, 토큰, 인증서 등 비밀정보를 포함하지 않았습니다.
- [x] 필요한 문서와 API 명세를 함께 수정했습니다.
- [x] MR 제목과 커밋 메시지가 팀 컨벤션에 맞습니다.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
