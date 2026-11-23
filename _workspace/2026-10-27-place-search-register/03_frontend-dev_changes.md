# 03 frontend-dev 변경 — 아파트 수동 등록 카카오 지도 장소 검색

- 스펙: `docs/review/spec-admin-apartment-place-search.md`(approved). Ask First 결정 1~3은 권장안대로 반영했다(직접 입력 모드 없음, 다른 화면 Leaflet 유지, 서울 밖 결과는 회색·선택 불가).
- 브랜치 `feature/S15P31F104-227-match-key-compare`(7a23a7a 위). 커밋 안 함. 수정 범위는 `admin/**`만이다. backend 변경 필요 없음(Ask First 6 해당 없음).
- 새 npm 의존성 없음. `package.json`·lockfile 변경 없음.

## 변경 파일

수정
- `admin/.env.example`: `VITE_KAKAO_MAP_APP_KEY=`(빈 값)와 설명 주석
- `admin/src/vite-env.d.ts`: `VITE_KAKAO_MAP_APP_KEY?` 타입
- `admin/src/pages/apartments/ApartmentRegisterPage.tsx`: `useKakaoMaps` 상태로 배치를 고름. 결과 선택 → 법정동 확인 → 8칸 덮어쓰기 → 상태 초기화 → 자동 중복 확인(선택 순번·확인 순번으로 늦은 응답 버림). 핀 이동은 좌표만 바꿈. 선택 항목 오류가 나면 펼친 뒤 스크롤하고, 숨긴 좌표 칸 오류면 지도 카드로 스크롤함. 지번 참고·도로명 없음·법정동 못 찾음 안내를 표시함
- `admin/src/pages/apartments/ManualApartmentForm.tsx`: `variant`(기본 `standard`, 출력은 바뀌지 않음)·`optionalOpen`·`onOptionalOpenChange`·`addressNote`·`legalDongNote` 추가. `placeSearch` 변형은 좌표를 숨은 `Form.Item`으로 두고(검증은 유지), 선택 항목을 `Collapse`(`forceRender`)에 넣음
- `admin/src/pages/apartments/DuplicateCheckPanel.tsx`: `notCheckedText?` 추가
- `admin/src/pages/apartments/apartmentForm.ts`, `apartmentForm.test.ts`: `OPTIONAL_FIELDS`, `hasOptionalFieldError`
- `admin/src/pages/apartments/copy.ts`, `copy.test.ts`: `PLACE_SEARCH_COPY`, `DUPLICATE_CHECK_COPY.notCheckedPlace`, NO_CANDIDATE 설명 끝에 "K-apt 등록 여부는 확정할 수 없어요." 추가(금지어 검사에 함수형 문구도 포함)
- `admin/README.md`: 실행 절 env 한 줄, `/apartments/new` 행, "지도"·"로컬 확인"·"배포"(env 주입·CSP) 절

신규
- `admin/src/components/apartment/kakao/kakaoTypes.ts`: 쓰는 SDK API만 최소 타입으로 선언, `window.kakao` 전역
- `admin/src/components/apartment/kakao/kakaoMapsLoader.ts`, `kakaoMapsLoader.test.ts`: 키 읽기, SDK URL, 단일 Promise, 10초 제한, 실패 사유(`NO_KEY|SCRIPT_ERROR|TIMEOUT|SDK_MISSING`), 실패하면 스크립트와 전역을 지우고 재시도
- `admin/src/components/apartment/kakao/useKakaoMaps.ts`: `{status, kakao, failure, retry}`. 언마운트 뒤에는 setState 하지 않음
- `admin/src/pages/apartments/placeSearch.ts`, `placeSearch.test.ts`: Contracts 순수 함수 전부
- `admin/src/pages/apartments/kakaoPlaces.ts`: `searchPlaces`(서울 경계 bounds, size 15), `resolveLegalDong`(addressSearch → pickLegalDong, 실패하면 coord2RegionCode). 호출마다 10초 제한
- `admin/src/pages/apartments/KakaoPlaceMap.tsx`: 결과 마커(서울 밖은 opacity 0.4, 클릭 불가), `setBounds`, 선택 시 level 3 + panTo, BRAND SVG 핀(드래그 가능, zIndex 10), 핀이 없을 때만 지도 클릭으로 놓기, ResizeObserver로 relayout, 언마운트 때 정리
- `admin/src/pages/apartments/PlaceSearchPanel.tsx`: 검색창(100자), 결과 목록(md 2열), 등록됨 표시(`useQueries` + `apartmentKeys.list`, staleTime 60초), [이 단지 사용], 카카오맵 링크, 빈 결과·실패 안내와 [다시 시도], prefill 자동 검색 1회(StrictMode에서도 1회)

## Task별 완료

| Task | 상태 |
|---|---|
| vite-env.d.ts·.env.example | 완료 |
| kakaoTypes.ts | 완료 |
| kakaoMapsLoader(+test) | 완료 |
| useKakaoMaps | 완료 |
| placeSearch(+test) | 완료(Acceptance 구체 값 전부 + 보강 케이스) |
| kakaoPlaces | 완료 |
| KakaoPlaceMap | 완료 |
| PlaceSearchPanel | 완료 |
| ManualApartmentForm | 완료(standard 출력 동일, 수정 화면이 그대로임을 실제 화면에서 확인) |
| apartmentForm(+test) | 완료 |
| DuplicateCheckPanel | 완료 |
| ApartmentRegisterPage | 완료 |
| copy(+test) | 완료(기존 단언 유지) |
| README | 완료 |

## 명령 결과

- `npm run typecheck`: 오류 0
- `npm test`: Test Files 33 passed (33), Tests 443 passed (443)
- `npm run build`: 성공(typecheck 포함). 기존에도 있던 500kB 청크 경고만 나옴. `dist/`는 gitignore 대상이고, 로컬 `.env.local` 키가 번들에 들어감(설계상 공개 키)
- `prettier --check`(변경·신규 ts/tsx 전부와 README): All matched files use Prettier code style. `.env.example`은 prettier 파서가 없어 대상에서 뺌
- 키 노출 점검: `admin/src`, README, `.env.example`, `docs`, `_workspace`, 임시 스크립트·로그에서 키 문자열이 일치하는 파일 0개

## 실제 화면 확인 (headless Chrome + CDP, 저장소 밖 임시 스크립트, 새 도구 설치 없음)

스크린샷: `_workspace/2026-10-27-place-search-register/screenshots/`

| 항목 | 결과 | 스크린샷 |
|---|---|---|
| P2 SDK 로드 | localhost:5174에서 약 3초 안에 준비됨. `sdk.js` 스크립트는 StrictMode에서도 1개, 요청 1건. 카카오 로고·축척이 지도 왼쪽 아래에 보이고 가려지지 않음. 콘솔에 키·URL 출력 없음 | 01 |
| 검색 "청림빌 신사동" | 결과 1건(청림빌아파트, 아파트 태그, 논현로153길 42) | 02, 02b |
| 검색 "상지리츠빌" | 15건. 아파트가 먼저 나오고 그 뒤 빌라·주택, 오피스텔 순(서울 밖 결과는 없었음). 목록 API는 결과마다 1회 호출(`keyword=강남구 삼성로 636` 등 15회) | 02 |
| **keywordSearch bounds 준수** | 요청 URL에 `rect=126.7341,37.4133,127.2693,37.7151`이 붙음. SDK가 bounds를 rect로 바꿔 보냄(무시하지 않음). Ask First 4에 해당하지 않음 | — |
| 결과 클릭 자동 채움 | 청림빌: name=청림빌아파트, address=서울 강남구 논현로153길 42, legalDongCode=1168010700, 시군구=강남구, 법정동=신사동(행정동 아님), 위도 37.5206293, 경도 127.0247949, sourceNote="카카오맵: 청림빌아파트 (http://place.map.kakao.com/11331855)". 지번 참고 줄과 핀 표시, `duplicate-check` 정확히 1건, NO_CANDIDATE에 "K-apt 등록 여부는 확정할 수 없어요" 문구, 등록 바 "확인을 마쳤어요. 등록할 수 있어요." | 03 |
| 재클릭 덮어쓰기 | 단지명을 "청림빌(수정)", 근거를 "직접 씀", 세대수를 1000으로 바꾸면 STALE·등록 비활성. 같은 결과를 다시 누르면 단지명·근거가 장소 값으로 돌아오고 세대수 1000은 남음. `duplicate-check` +1, READY | 04, 05 |
| 빠른 연속 클릭 | 한 틱에 두 행을 클릭하면 지오코딩 2건, `duplicate-check` 1건(마지막 장소만). 폼·판정·선택 행 모두 마지막 장소 값 | 06 |
| 핀 드래그 | 좌표만 바뀜(37.4965625,127.0460616 → 37.4962009,127.0467461). 판정 유지, 추가 확인 요청 0, 좌표 표시 줄 갱신 | 07 |
| P11 선택 항목 오류 | 준공 연월 2023-13 입력 후 접고 [등록] → 자동으로 펼쳐지고 그 칸 오류로 스크롤. 등록 POST 0 | 08 |
| "이미 등록됨" | "개포자이프레지던스" 검색: 첫 결과에 "이미 등록됨"과 `#34 개포자이프레지던스`·[이 단지 사용]. 같은 도로명(삼성로 14)의 입출구·관리사무소·중개업소 결과에는 "같은 주소 단지 있음". 결과를 누르면 DUPLICATE_SUSPECTED(#34, 도로명 주소 같음), 등록 비활성. [이 단지 사용]을 누르면 `/admin/apartments/34`로 이동 | 02b, 09 |
| 225 진입 | 225 URL(dongName=역삼동)로 열면 keywordSearch 1회('역삼동 역삼미등록빌'), 결과 0건이라 빈 안내. 자동 선택 없음, prefill 유지, 중복 확인 0건, 문맥 안내 표시 | 10 |
| 실제 등록 | 청림빌 선택 → 단지명을 "[테스트지도] 청림빌아파트"로 변경 → STALE → [다시 확인] NO_CANDIDATE → [등록] POST 1건, 서버 법정동 검증 통과. **생성 id 3658**(MANUAL-5befc8c7-8c4a-4adb-82d2-f86e4bccccf3, 로컬 DB). 상세에서 주소·법정동 신사동(1168010700)·좌표·근거 "카카오맵: …"·선택 항목 "모름" 확인 | 11 |
| **P3 도메인 미등록** | `127.0.0.1:5174`는 dev 서버가 `[::1]`에만 바인딩돼 열리지 않음. 대신 미등록 origin `http://[::1]:5174`로 확인함. `sdk.js` 응답이 `net::ERR_BLOCKED_BY_ORB`로 막혀 스크립트 `onerror`(SCRIPT_ERROR)가 남. warning 안내 "…(지금 주소: http://[::1]:5174)…"와 [다시 시도]가 뜨고 224 배치(기존 단지 찾기·Leaflet·위도/경도 칸)로 바뀜. [다시 시도]는 sdk.js를 1건 다시 요청하고 다시 실패 안내를 띄움. 두 번째 측정에서는 약 0.5초 만에 실패했음. 첫 측정은 6초가 지나도 안내가 없었고 약 8초 뒤에는 실패 상태였음(첫 요청 지연으로 추정, 시간 제한 10초 안). Ask First 4에 해당하지 않음 | 12, 12b |
| P1 키 없음 | 5174를 건드리지 않으려고 `VITE_KAKAO_MAP_APP_KEY=" "`로 임시 dev 서버를 5175에 띄워 확인한 뒤 종료함. info 안내 "카카오 지도 키(VITE_KAKAO_MAP_APP_KEY)가 없어…" + 224 배치, `dapi.kakao.com` 요청 0 | 15 |
| P12 다른 화면 | 새로 연 `/apartments/3658/edit`·`/apartments/3658`·`/apartments`에서 `dapi` 요청 0. 수정 화면은 Leaflet·위도/경도 칸·펼친 "선택 정보" 카드 그대로 | 14 |

## 스펙과 다른 결정·보충

- `KakaoPlaceMap`에 선택 prop `focusSeq`를 추가했다. 같은 결과를 다시 눌러도 지도를 그 장소로 옮기려고 넣었다(스펙 props에 없음).
- 결과를 누르는 즉시 그 행을 선택 표시하고 지도를 이동한다(지오코딩이 끝나기 전). 폼 값은 최신 선택일 때만 덮어쓴다.
- `placeSearch` 배치의 칸 순서는 기본 정보 → 등록 근거 → 접힌 선택 항목이다(필수 칸 먼저). 법정동코드 기본 안내는 "숫자 10자리. 지도·주소 검색 결과를 고르면 채워져요."이다.
- 숨긴 좌표 칸에 오류가 있을 때 제출하면 지도 카드로 스크롤한다(등록 바에는 GATE_COPY 안내).
- `hintNameKey`는 괄호와 그 안의 글을 함께 지운다(스펙은 "괄호 제거"만 적음. 예: '래미안(역삼) ABC' → '래미안abc').
- `addressMatchKey`의 시도 토큰은 서울·서울특별시와 `특별시|광역시|특별자치시|특별자치도|도`로 끝나는 첫 토큰이다.
- 결과 행에서 도로명이 없으면 주소 뒤에 "(지번)"을 붙인다.
- 결과 마커는 서울 밖이면 opacity 0.4로 흐리게 하고 클릭할 수 없게 했다.
- 지오코딩·검색 콜백이 오지 않을 때를 대비해 호출마다 10초 제한을 두었다(시간이 지나면 ERROR 또는 빈 결과로 처리).

## 남은 이슈·관찰

1. "같은 주소 단지 있음" 태그가 같은 도로명 주소의 아파트가 아닌 장소(입출구·관리사무소·중개업소·의원)에도 붙는다. 표시용 힌트라 스펙대로 두었지만 결과가 시끄럽다. 개선 후보는 APARTMENT·RESIDENTIAL 결과에만 표시하는 것이다(사용자 결정 필요).
2. P3는 `127.0.0.1`이 아니라 `[::1]`로 확인했다(Vite가 localhost를 IPv6에만 바인딩). README "로컬 확인"의 127.0.0.1 문구는 스펙대로 두었다. 실제로는 `127.0.0.1`이 아예 열리지 않을 수 있다.
3. 도메인 미등록 첫 시도에서 실패 안내가 늦게 뜬 1회는 원인을 확정하지 못했다(이후 0.5초 재현). 10초 시간 제한 안이라 동작상 문제는 없다.
4. 테스트로 만든 데이터: 로컬 DB 아파트 **id 3658** "[테스트지도] 청림빌아파트". 지우려면 관리자 "삭제·이관" 화면을 쓴다.
5. 작업 트리에 내가 바꾸지 않은 backend 수정 파일 5개가 있다(`apartment/admin/relink/*`, 다른 작업으로 보임). 건드리지 않았다.
6. 운영 배포: 빌드 때 env 주입과 CSP(`dapi.kakao.com`, `*.daumcdn.net`, `*.kakaocdn.net`. 실제 요청에서 `t1.kakaocdn.net` 확인). README 배포 절에 `*.daumcdn.net`·`*.kakaocdn.net`을 함께 적었다(실제 CSP는 Deferred·INF-007).
