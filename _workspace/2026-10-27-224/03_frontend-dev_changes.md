# 03 frontend-dev 변경 기록 — S15P31F104-224 [ADMIN-FE-001] 관리자 웹 아파트 기준정보

- 담당 경로: `admin/**` 만 수정. `frontend/`·`backend/`·`docs/API.md` 변경 없음. 커밋·푸시 안 함.
- 스펙: `docs/review/spec-admin-apartment-web.md`(approved, Ask First 1~5 권장안). 묶음 A·B·C·D 전부 구현.

## 1. 변경 파일

수정(기존)
- `admin/package.json`, `admin/package-lock.json` — `leaflet ^1.9.4`, `react-leaflet ^5.0.0`(peer react ^19), dev `@types/leaflet ^1.9.22`
- `admin/src/api/client.ts` — 추가만: `ApiError.data: unknown`(4번째 생성자 인자, 기본 null), `SessionExpiredError`·`ForbiddenError` 전달, 실패 시 `envelope?.data ?? null`. 401/403/CSRF 동작 불변
- `admin/src/brand.ts` — `warning`·`warningBackground`·`info`·`infoBackground` 추가(판정·출처 태그 색 구분용)
- `admin/src/theme.ts` — `colorWarning`·`colorInfo` 를 위 BRAND 값으로
- `admin/src/routes.tsx` — `/apartments` 를 목록으로 교체, 메뉴 없는 라우트 6개(`/new`, `/kapt-duplicates`, `/merge`, `/:id`, `/:id/edit`, `/:id/transfer`, 모두 `APARTMENT`)
- `admin/README.md` — "아파트 기준정보(ADMIN-FE-001)" 절(화면 주소 표, 225 진입·복귀 계약, 공용 컴포넌트·apiErrors, 지도·OSM 표기, 로컬 카카오 키 필요), 구조·명령 표 갱신

신규 — 묶음 A(공통 기반)
- `admin/src/api/apiErrors.ts`, `apiErrors.test.ts`
- `admin/src/api/apartments.ts`(타입·요청 함수 9개·`apartmentKeys`)
- `admin/src/constants/seoulDistricts.ts`
- `admin/src/utils/format.ts`, `format.test.ts`
- `admin/src/components/apartment/ApartmentSourceTag.tsx`, `ApartmentSearchSelect.tsx`
- `admin/src/components/QueryErrorResult.tsx`, `ServerWarningList.tsx`, `ImpactPreviewPanel.tsx`, `CompareCard.tsx`
- `admin/src/hooks/useSingleFlight.ts`(스펙 외 추가 — 아래 4절)
- `admin/src/pages/apartments/registerLink.ts`, `registerLink.test.ts`

신규 — 묶음 B
- `admin/src/components/apartment/CoordinateMap.tsx`(lazy 래퍼), `CoordinateMapView.tsx`(Leaflet 구현)
- `admin/src/pages/apartments/apartmentForm.ts`, `apartmentForm.test.ts`, `regionNames.ts`, `regionNames.test.ts`, `copy.ts`, `copy.test.ts`
- `admin/src/pages/apartments/ApartmentListPage.tsx`, `ApartmentRegisterPage.tsx`, `ApartmentDetailPage.tsx`, `ApartmentEditPage.tsx`
- `admin/src/pages/apartments/ManualApartmentForm.tsx`, `AddressGeocodeField.tsx`, `DuplicateCheckPanel.tsx`, `MatchingWarningAlert.tsx`
- `admin/src/pages/apartments/KaptDuplicateListPage.tsx`, `KaptConvertModal.tsx`, `KaptDistinctModal.tsx`

신규 — 묶음 C
- `admin/src/api/apartmentMerge.ts`, `apartmentTransfer.ts`
- `admin/src/components/apartment/ReferenceCountsTable.tsx`, `referenceTables.ts`
- `admin/src/pages/apartments/ApartmentMergePage.tsx`, `mergeForm.ts`, `mergeForm.test.ts`
- `admin/src/pages/apartments/ApartmentTransferPage.tsx`, `transferResult.ts`, `transferResult.test.ts`
- `admin/src/pages/apartments/MergeHistorySection.tsx`

## 2. Task별 완료 여부

| 묶음 | Task | 상태 |
|---|---|---|
| A | client.ts `ApiError.data` | 완료 |
| A | apiErrors.ts + test | 완료 |
| A | apartments.ts(타입·함수 9·키) | 완료 |
| A | seoulDistricts·format + test | 완료 |
| A | ApartmentSourceTag·ApartmentSearchSelect | 완료 |
| A | QueryErrorResult·ServerWarningList·ImpactPreviewPanel·CompareCard | 완료 |
| A | registerLink + test | 완료 |
| B | CoordinateMap + 의존성 | 완료(2파일 분리, 4절) |
| B | apartmentForm·regionNames·copy + test | 완료 |
| B | ApartmentListPage | 완료 |
| B | ManualApartmentForm·AddressGeocodeField·MatchingWarningAlert·DuplicateCheckPanel | 완료 |
| B | ApartmentRegisterPage | 완료(등록 성공 경로는 실제 API 미확인 — 5절) |
| B | ApartmentDetailPage·ApartmentEditPage | 완료(수정 저장은 실제 API 미확인 — 5절) |
| B | KaptDuplicateListPage·KaptConvertModal·KaptDistinctModal | 완료(보류 사례 없음 — 5절) |
| B | routes.tsx | 완료 |
| C | apartmentMerge.ts·apartmentTransfer.ts | 완료 |
| C | ReferenceCountsTable·referenceTables | 완료 |
| C | ApartmentMergePage·mergeForm + test | 완료(미리보기까지 실제 확인, 실행은 지시대로 안 함) |
| C | ApartmentTransferPage·transferResult + test | 완료(수동 단지 없음 — 미리보기 미확인) |
| C | MergeHistorySection·상세/목록 버튼·라우트 | 완료 |
| D | admin/README.md | 완료 |

## 3. 실행한 명령과 결과

- `npm install leaflet@^1.9.4 react-leaflet@^5.0.0` / `npm install -D @types/leaflet@^1.9.22` — 0 vulnerabilities
- `npm run typecheck` — 오류 0
- `npm test` — Test Files 9 passed, Tests 92 passed(기존 access 3 + 신규 apiErrors·format·registerLink·apartmentForm·regionNames·copy·mergeForm·transferResult)
- `npm run build` — 성공(3295 modules, `dist/` 생성). 경고: 메인 청크 1,284 kB(gzip 414 kB) > 500 kB(antd 번들. 지도는 `CoordinateMapView` 154 kB 별도 lazy 청크로 분리됨). 실패 아님
- `prettier --write` 를 이번에 새로 만들거나 고친 ts/tsx 파일에만 적용

## 4. 스펙과 다르게 한 결정과 근거

1. `CoordinateMap` 을 `CoordinateMap.tsx`(공개 컴포넌트·`React.lazy`·Suspense)와 `CoordinateMapView.tsx`(Leaflet 구현) 2파일로 나눔 — lazy 로 코드 분할하려면 별도 모듈이 필요. 지도 교체 시 바뀌는 범위는 여전히 이 두 파일+의존성.
2. `BRAND` 에 warning/info 톤 4개를 추가하고 `theme` 의 `colorWarning`·`colorInfo` 를 맞춤 — 판정 3종·출처 태그를 "다른 색"으로 구분해야 하는데 기존 BRAND 에 주황·파랑이 없었고 화면 하드코딩은 금지라서. info 파랑은 앱 `CALENDAR_SATURDAY_COLOR` 와 같은 값.
3. `hooks/useSingleFlight.ts` 추가 — `isPending` 은 다음 렌더에 반영돼 같은 틱 연타를 못 막음. 버튼 loading/disabled + 처리기 `isPending` 반환에 더해 ref 로 한 번 더 막음(실측: 등록 버튼 4연타 → POST 1건).
4. 등록 화면에서 관리자가 직접 "다시 확인"하면 후보별 "별개 단지임을 확인" 체크를 모두 초기화. 등록 409(후보 증가)로 다시 불러온 경우만 남은 후보 체크를 유지하고 새 후보는 미체크 — 직접 재확인은 비교 입력이 바뀐 뒤일 수 있어 다시 확인받는 게 안전. 스펙의 409 동작은 그대로.
5. 225 에서 온 등록 성공 시 경고 유무와 무관하게 결과 창(등록 id·단지코드·경고)을 띄운 뒤 "미매칭 화면으로 돌아가기"로 이동 — 다른 화면으로 넘어가기 전에 등록 결과를 확인하게.
6. 공용 컴포넌트 props 는 계약 이름을 그대로 두고 선택 props 만 추가: `QueryErrorResult` `notFoundDescription`·`notFoundExtra`, `ImpactPreviewPanel` `warningLabels`·`emphasize`·`danger`, `CompareCard` `title`. `apartmentKeys.lists()`(목록 일괄 무효화용) 추가.
7. `ServerWarning` 은 `apartmentMerge.ts`(계약)와 `ServerWarningList.tsx`(묶음 A, C 에 의존하지 않게) 양쪽에 같은 모양으로 선언.
8. 상세의 "묶음 C 자리(extraActions)"를 따로 두지 않고 C 버튼·`MergeHistorySection` 을 상세에 직접 넣음 — C 를 같은 MR 에 포함하기로 결정돼 슬롯이 불필요.
9. 테스트하기 쉽게 순수 함수 위치 조정: `parseApartmentId`·`validateKaptCode`·`KAPT_CODE_PATTERN`·`NOTE_MAX` 는 `apartmentForm.ts`, `findAbsorbingRepresentative`·`describeMergeError` 는 `mergeForm.ts`, `buildReferenceCountRows` 테스트는 `mergeForm.test.ts` 에 둠.
10. K-apt 상세의 "분할 단지 병합"은 `/apartments/merge?representativeId={id}` 로 대표를 미리 채움. 이관 대상 검색은 수동 단지의 `districtCode` 로 거르고 자기 자신을 뺌(K-apt·수동 모두 대상 가능, 서버 계약대로).
11. 법정동 이름 추정(`regionNames`)은 "시·도 다음의 연속된 시|군|구 토큰 중 마지막"을 시군구로 봄(예: 성남시 분당구 → 분당구). 서울은 법정동코드 앞 5자리 표가 우선.

## 5. 수동 확인 결과(실제 로컬 백엔드, 헤드리스 Chrome)

방법: 브라우저 자동화 도구를 새로 설치하지 않고, 이미 설치된 Chrome 을 `--headless --remote-debugging-port` 로 띄워 Node 24 내장 WebSocket 으로 DevTools 프로토콜을 직접 호출하는 일회용 스크립트(스크래치 폴더, 저장소 밖)로 화면을 열고 네트워크 요청·콘솔 오류·스크린샷을 확인. 로그인은 지시된 로컬 계정. 쿠키·XSRF 값은 출력하지 않음. 모든 시나리오에서 콘솔 error/warning 0건.

| 시나리오 | 결과 |
|---|---|
| S1 목록 | 첫 진입 `GET …/apartments?page=0&size=20` 200, 20행. `?keyword=개포&districtCode=11680&page=2` → 요청 `page=1`, 2페이지 활성. 출처 "수동 등록" 클릭 → URL `source=MANUAL`·`page=0` 요청. 빈 결과 문구·"주소로 다시 찾기"·"수동 등록 전 확인" 표시, 금지어 없음. 헤더 "K-apt 보류 목록(0건)" |
| 잘못된 상세 주소 | `/apartments/abc`, `/apartments/0`, `/apartments/abc/edit` → 404 화면, 아파트 API 요청 0건 |
| 상세 404 | `/apartments/999999` → GET 404 후 `merge-history` 200(빈 배열) → "찾을 수 없는 단지예요 / 병합·이관으로 삭제됐을 수 있어요" + 목록 버튼 |
| K-apt 상세 | `/apartments/3422` → K-apt 안내, 버튼은 "목록으로·분할 단지 병합"만(수정·전환·이관 없음), 지도 마커·"© OpenStreetMap contributors", 병합 이력 0건 접힘 |
| S6 K-apt `/edit` | 폼 없이 "K-apt 단지는 수정할 수 없어요" + 상세 보기 |
| S13 225 진입 | 스펙 URL로 진입 → "미매칭 실거래 aptSeq 11680-9999에서 왔어요", 이름·주소·법정동코드 미리 채움, 시군구 "강남구" 자동, 기존 단지 찾기 검색어=이름(`keyword=역삼미등록빌&size=10` 요청). 중복 후보 "이 단지 사용" → `/admin/transactions/unmatched?aptSeq=11680-9999&linkApartmentId=3422` 이동 확인. `returnTo=https://evil.example&legalDongCode=123` → 둘 다 무시(버튼 "목록으로", 법정동코드 빈 칸) |
| 주소 검색 장애 | "주소 검색" → `POST …/geocode` 503 → "주소 검색 서비스에 연결할 수 없어요…" + 다시 시도 + "등록·주소 변경 저장도 같은 이유로…", 주소 입력 유지 |
| 좌표 | 위도·경도 입력 → 지도 마커 표시. 위도 32.5 → 칸 오류 "위도는 33.0~38.7 사이여야 해요." + 등록 비활성 |
| S3 중복 의심 | "테스트중복확인용 / 서울특별시 강동구 상일로 152 / 1174011000" → `POST …/duplicate-check` 200 `DUPLICATE_SUSPECTED`, 후보 #3422 비교 카드("도로명 주소 같음", 다른 값 강조), 미체크 시 등록 비활성 → 체크 시 활성, 등록 근거 한도 안내(확인 기록 39자 → 461자) |
| 확인 후 값 변경 | 이름 변경 → "입력이 바뀌어 다시 확인이 필요해요" + 등록 비활성 |
| `NO_CANDIDATE` | 없는 주소로 확인 → 파랑 "자동으로 찾은 기존 단지 후보가 없어요" + 등록 활성 |
| S7 중복 제출 | 등록 버튼 4연타 → `POST …/apartments` 1건. 본문 `householdCount/completionYearMonth/parkingSpaceCount: null`, `confirmDistinct: true`, `confirmedCandidateIds: [3422]` |
| 등록 503 | 위 POST 가 503(카카오) → "주소 검색 서비스에 연결할 수 없어 저장하지 않았어요…" 경고, 화면·입력·확인 상태 유지 |
| S10 세션 만료 | 목록에서 서버 로그아웃 후 단지 클릭 → 상세 GET 401 → `/admin/login` 이동, 안내 "로그인 세션이 만료됐어요…" 1회, 화면 오류 토스트 없음 |
| S12 실패·재시도 | 백엔드는 끄지 않고 Chrome 에서 `/api/v1/admin/apartment/*` 를 차단 → 상세 "불러오지 못했어요 / 서버에 연결하지 못했어요…" + 다시 시도 → 차단 해제 후 다시 시도 성공 |
| S8 K-apt 보류 | 보류 목록 0건 → "보류된 K-apt 단지가 없어요". 전환·별개 확정 실행은 사례 없음 |
| (C) S14 병합 | `/apartments/merge?representativeId=3422` + 흡수 #3421(같은 강동구 K-apt) 검색 선택 → `POST …/merge/preview` 200, 본문 `{"representativeId":3422,"absorbedIds":[3421]}`. 13개 키 한국어 라벨 표, 병합 후 세대수 1,241·주차 1,419. 확인 체크 후 실행 버튼 활성 확인만 하고 **실행하지 않음**. 흡수 대상 추가 → 실행 비활성 + "입력이 바뀌었어요. 다시 미리보기해 주세요." |
| (C) 이관 진입 | K-apt 단지 `/apartments/3422/transfer` → "K-apt 단지는 삭제·이관할 수 없어요" + 분할 단지 병합 링크 |

확인하지 못한 것과 이유
- 로컬 백엔드의 카카오 주소 검색이 401 로 실패(`local_bootRun.log`: `카카오 주소검색 API 호출 실패(status=401)`) → geocode·등록이 503. 그래서 **S2 등록 성공·S3 등록 완료·S5 법정동 불일치(400)·S13 등록 후 복귀·S6 수정 저장·S15 이관**은 실제 API 로 끝까지 못 봄(DB 에 수동 단지가 0건이라 수정·전환·이관 화면의 저장 경로도 대상 없음). 이 경로들의 판단 로직(요청 본문 null, 409 재확인, 필드 오류 매핑, 법정동 불일치 코드 목록, 이관 결과 분기)은 단위 테스트로만 검증. 백엔드는 지시대로 재시작하지 않음.
- S4 적재 실패: `ingest_gap` 에 APARTMENT 데이터가 0건(읽기 전용 조회) → 사례 없음.
- S9 권한 회수: `admin_account_permission` 행 삭제(DB 쓰기)가 필요해 하지 않음. 403 화면 분기는 `QueryErrorResult`·`apiErrors.test.ts` 로만 확인.
- S11 실행 중 409: 재현 수단 없음 → `apiErrors.test.ts`·`mergeForm.test.ts`·`transferResult.test.ts` 로 갈음, 미재현.
- 일반 계정 접근(메뉴 숨김·403 화면): 기존 FE-035 문지기 그대로이며 모든 신규 라우트에 `access: 'APARTMENT'` 지정. 일반 계정이 없어 실측 안 함.

테스트 데이터: **만든 것 없음.** 등록 시도는 모두 서버 503 으로 저장되지 않았고(확인: `select count(*) from apartment where source='MANUAL'` = 0), 병합·전환·별개 확정·이관 실행은 하지 않음. DB 는 읽기 조회만.

스크린샷(저장소 밖 스크래치): `C:/Users/SSAFY/AppData/Local/Temp/claude/c--Users-SSAFY-Desktop-pjt3-S15P31F104/edfa2281-0f25-4ac1-ad8c-31d744d9d52a/scratchpad/shots/` — `s1-list.png`, `s1-empty-filtered.png`, `s2-detail-kapt.png`, `s3-register-entry.png`, `s3-duplicate-suspected.png`, `s3-no-candidate.png`, `s4-create-503.png`, `s5-merge-preview.png`, `s5-network-fail.png`

## 6. 다른 레이어 요청

- 환경(우선): 로컬 백엔드 실행 환경의 `KAKAO_REST_API_KEY` 가 카카오에서 401 → 키 값·로컬 API 사용 설정 확인 후 백엔드 재시작이 있어야 S2·S3·S5·S6·S13·S15 를 실제 API 로 마칠 수 있음.
- 스펙 R1~R6 그대로(R1 동기화 재실행 API, R2 법정동 검색, R3 주소 검색 후보의 시군구·법정동 이름, R4 보류 목록 후보 이름, R5 관리자 id→이름, R6 API.md 표기 정정). 구현 중 계약과 다른 실제 응답은 없었음(목록·상세·중복 확인·보류 목록·병합 이력·병합 후보·병합 미리보기 응답 필드가 Contracts 와 일치).

## 7. 남은 이슈

- 위 5절의 미확인 경로(특히 등록 성공 → 상세 "모름" 표시, 수정 PATCH 본문, 이관 실행)는 카카오 키 해결 후 재확인 필요.
- 빌드 청크 크기 경고(antd 메인 번들). 이번 변경으로 실패하지는 않으며 지도는 별도 청크.
- 하위 화면의 상단 바 위치 표시는 메뉴 경로 기준이라 모두 "아파트 기준정보"로 보임(menu.ts 미변경, FE-035 공통 동작).
- Deferred(스펙): 작성 중 이탈 경고, 화면 403 시 메뉴 권한 갱신, 이관 미완료 재연결 재시도 버튼(227), 컴포넌트·E2E 도구.
