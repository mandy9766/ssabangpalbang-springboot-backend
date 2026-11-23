# 05 round2 frontend-dev 변경 기록: 아파트 기준정보 좌표 지도를 카카오로(요청 5절)

- 대상: `admin/`만 수정했다. `frontend/`, 백엔드, API 계약은 바꾸지 않았다.
- 기준: `05_round1_input_request.md` 5절. 1~4절 구현 기록은 `05_round1_frontend-dev_changes.md`에 있다.
- 브랜치 `feature/geo-candidate-admin-map`(MR !243)이다. 커밋·푸시·브랜치 작업은 하지 않았다. 로컬 백엔드(8080)와 admin dev 서버(5174)는 건드리지 않았다(HMR로 반영).
- 수정하지 않은 파일: `CoordinateMap.tsx`·`CoordinateMapView.tsx`(Leaflet), `kakao/kakaoMapsLoader.ts`, `kakao/kakaoTypes.ts`, `kakao/useKakaoMaps.ts`, `pages/apartments/KakaoPlaceMap.tsx`·`PlaceSearchPanel.tsx`·`ApartmentRegisterPage.tsx`. 로더는 import만 했다(수정할 필요가 없었다).

## 변경 파일

| 파일 | 상태 | 내용 |
|---|---|---|
| `admin/src/components/apartment/KakaoCoordinateMap.tsx` | 신규 | 아파트 좌표 카카오 지도. props는 `CoordinateMapProps`(latitude, longitude, onChange, readOnly, height, 기본 높이 320)를 그대로 쓴다. `useKakaoMaps()`를 재사용해 ready면 카카오 지도, loading이면 `Skeleton.Node`, no-key·failed면 기존 Leaflet `<CoordinateMap {...props} />`를 그린다. failed일 때는 "카카오 지도 다시 불러오기" 링크(`retry`)를 덧붙인다 |
| `admin/src/components/apartment/kakaoCoordinateView.ts` | 신규 | SDK를 import하지 않는 순수 로직. `roundCoordinate`(소수 7자리), `coordinatePositionOf`(유한수·범위 확인), `isCoordinateEditable`(Leaflet과 같은 조건 `!readOnly && onChange`), `pickedCoordinate`(클릭·드래그 좌표 반올림, 편집 불가면 null), `initialCoordinateView`, `insetBounds`·`boundsContain`·`isComfortablyVisible`(화면 사방 15% 안쪽 판단), `followCoordinateView`(바깥 좌표 변화 때 지도를 옮길지 판단) |
| `admin/src/components/apartment/kakaoCoordinateView.test.ts` | 신규 | 위 함수 테스트 13개 |
| `admin/src/components/apartment/kakao/kakaoMapExtras.ts` | 신규 | 실거래 지도와 아파트 지도가 같이 쓰는 SDK 확장 타입(`KakaoMapsWithExtras`, `KakaoCustomOverlay(Options)`), `addKakaoZoomControl(maps, map)`(SDK에 없으면 아무것도 하지 않음), `kakaoBoundsBox(bounds)`(`getSouthWest`·`getNorthEast`로 범위를 숫자로 읽음, 없으면 null). `kakaoTypes.ts`는 장소 검색 지도에 영향이 없도록 고치지 않고 이 파일에 따로 두었다 |
| `admin/src/pages/transactions/TransactionKakaoMap.tsx` | 수정 | 파일 안에 있던 확장 타입 선언(`KakaoCustomOverlay`·`MapsWithExtras`·`MapWithControls`)을 지우고 `kakaoMapExtras`에서 import한다. 확대·축소 버튼은 `addKakaoZoomControl`로 붙인다. 조건(ZoomControl·ControlPosition·addControl이 모두 있을 때만 RIGHT에 붙임)이 같아서 동작은 바뀌지 않는다 |
| `admin/src/pages/apartments/ApartmentDetailPage.tsx` | 수정 | "좌표" 카드의 `CoordinateMap`을 `KakaoCoordinateMap`으로 바꿨다(props `latitude/longitude/readOnly/height=300` 그대로) |
| `admin/src/pages/apartments/ManualApartmentForm.tsx` | 수정 | standard 변형 "좌표" 카드의 `CoordinateMap`을 `KakaoCoordinateMap`으로 바꿨다(props `latitude/longitude/onChange={disabled ? undefined : setCoordinate}/readOnly={disabled}` 그대로). 컴포넌트 주석의 "Leaflet 지도"를 "좌표 지도(카카오, 키 없음·로드 실패면 Leaflet)"로 고쳤다. placeSearch 변형(등록 화면 카카오 장소 검색)은 손대지 않았다 |

공용 위치로 옮긴 것은 확장 타입과 확대·축소 버튼 함수뿐이다. `TransactionKakaoMap`·`transactionMap.ts`는 그 자리에 둔다. 실거래 import는 위 한 파일만 바뀌었고, 실거래 테스트도 그대로 통과한다.

## 처리 내용(Leaflet 동작을 카카오로 옮긴 값)

| 항목 | Leaflet `CoordinateMapView` | `KakaoCoordinateMap` |
|---|---|---|
| 처음 화면 | 좌표 있음: 줌 17, 없음: 서울시청 줌 11 | 좌표 있음: 레벨 3, 없음: 서울시청 레벨 8(다른 관리자 카카오 지도와 같은 값) |
| 마커 | BRAND 초록 22px 점, 흰 테두리 3px, 그림자 | 같은 모양의 SVG `MarkerImage`(30px 이미지 안에 22px 점과 그림자). 이미지 가운데가 좌표에 온다 |
| 편집 조건 | `!readOnly && onChange` | 같은 조건(`isCoordinateEditable`) |
| 지도 클릭 | 그 자리로 마커를 옮기고 onChange(소수 7자리) | 같다. 마커가 이미 있어도 옮긴다. 등록 화면 `KakaoPlaceMap`은 핀이 없을 때만 놓는데, 이 동작은 따르지 않았다 |
| 마커 드래그 | dragend에서 onChange(소수 7자리) | 같다. 마커를 `clickable: true`로 둬서 마커를 눌러도 지도 클릭(좌표 이동)이 일어나지 않는다(Leaflet 마커와 같음) |
| 바깥 좌표 변화(입력칸·주소 검색) | 줌 15 미만이거나 마커가 화면 15% 안쪽 밖이면 `setView(max(줌,16))` | 레벨 5 초과이거나 마커가 화면 15% 안쪽 밖이면 레벨 `min(지금, 4)`로 마커 위치에 맞춘다. 클릭·드래그 직후에는 화면 안쪽이므로 지도가 움직이지 않는다 |
| 휠 확대 | 편집 모드만 | `setZoomable(editable)`로 편집 모드에서만 켠다 |
| 확대·축소 버튼 | 기본 있음 | `ZoomControl`(오른쪽) |
| 편집 힌트 | `!readOnly`면 아래에 회색 안내 | 같은 문구·조건 |
| 좌표 없음 | 마커 없음 | 같다. 좌표를 지우면 마커도 지운다 |
| readOnly 전환(등록 완료 뒤 `disabled`) | 드래그·클릭 끔 | `setDraggable`·`setZoomable`을 갱신하고, 클릭은 최신 `editable`을 ref로 읽어 무시한다 |

Leaflet 줌과 카카오 레벨은 대략 "레벨 = 20 - 줌"으로 옮겼다.

## 대체 동작(키 없음·로드 실패)

| 상태 | 화면 |
|---|---|
| 로딩 중 | 지도 높이만큼 `Skeleton.Node` |
| `no-key`(`VITE_KAKAO_MAP_APP_KEY` 비어 있음, 스크립트 요청 없음) | 기존 Leaflet `CoordinateMap`에 같은 props를 넘긴다. 편집 힌트도 Leaflet 쪽 문구가 그대로 나온다 |
| `failed`(스크립트 오류·타임아웃·SDK 없음) | 위와 같고 아래에 "카카오 지도 다시 불러오기" 링크를 더 둔다 |

등록 화면(`ApartmentRegisterPage`)은 SDK가 no-key·failed일 때만 standard 변형을 쓴다. 이때 이 지도도 같은 로더 상태를 받아 Leaflet으로 대체한다. 그래서 등록 화면은 이전과 같이 Leaflet 입력 지도를 보인다. failed면 등록 화면 위 Alert의 "다시 시도"와 지도 아래 링크가 둘 다 보인다(아래 남은 이슈 참고).

## 실행 명령·결과

- `cd admin && npm run typecheck`: 통과(`tsc --noEmit` 두 설정 모두 오류 0)
- `cd admin && npm run test`: **50 files / 597 tests 모두 통과**. 이전 49/584에서 새 파일 1개, 테스트 13개가 늘었다. `npx vitest run src/components/apartment/kakaoCoordinateView.test.ts`만 돌리면 1 file / 13 tests 통과
- `cd admin && npx vite build`: 성공(built in 14.46s). 기존 500kB chunk 크기 경고만 있다. `CoordinateMapView` lazy chunk(4.91kB)도 그대로 분리된다
- `npx prettier --check src/components/apartment src/pages/apartments src/pages/transactions`: 모두 통과. 전체 `src`에는 이번에 건드리지 않은 3개 파일(`features/bm/operations/operationModel.ts`, `features/bm/photos/api.test.ts`, `pages/ai/AiRunsPage.tsx`)에 기존 경고가 있다
- lint: admin에는 `lint` 스크립트와 ESLint가 없다
- dev 서버(5174) 모듈 변환: `KakaoCoordinateMap.tsx`·`kakaoMapExtras.ts`·`ApartmentDetailPage.tsx`·`ManualApartmentForm.tsx`·`TransactionKakaoMap.tsx`가 모두 200을 돌려준다(컴파일 오류 없음). 서버는 재시작하지 않았다

## 화면에서 확인할 것(브라우저 미확인)

스크린샷을 찍지 않았으므로 아래는 화면에서 확인해야 한다.

1. 아파트 상세(`/admin/apartments/:id`) "좌표" 카드: 카카오 지도 레벨 3, 초록 점 마커가 좌표 가운데에 오는지 본다. 휠로 확대되지 않아야 하고, 버튼 확대·축소와 끌어 이동은 되어야 한다.
2. 수정 화면(`ApartmentEditPage`)에서 확인할 것:
   - 지도를 클릭하면 마커가 옮겨지고 위도·경도 칸이 소수 7자리로 바뀌어야 한다.
   - 마커를 끌어 놓으면 칸이 갱신되어야 한다.
   - 마커를 클릭만 했을 때는 좌표가 바뀌면 안 된다.
   - 칸에 먼 좌표를 입력하면 지도가 따라가야 한다.
   - 클릭·드래그 직후에는 화면이 튀지 않아야 한다.
   - 휠 확대가 되어야 한다.
3. `.env`의 `VITE_KAKAO_MAP_APP_KEY`를 비우면 상세·수정·등록 화면이 Leaflet 지도로 대체되는지 확인한다. 잘못된 키나 차단으로 실패하면 "카카오 지도 다시 불러오기" 링크가 보여야 한다.
4. 회귀 확인:
   - 등록 화면 카카오 장소 검색(`KakaoPlaceMap`)의 핀·결과 마커가 이전과 같아야 한다.
   - 실거래 미매칭 비교 지도와 매칭 검수 카드 지도에 확대·축소 버튼, 말풍선 마커가 이전과 같이 나와야 한다.

## 스펙과 다르거나 해석한 부분, 남은 이슈

1. 마커는 `CustomOverlay`가 아니라 기본 `Marker` + SVG `MarkerImage`로 그렸다. 드래그는 `Marker`만 지원하기 때문이다. 읽기 전용에도 같은 마커를 써서 모양을 맞췄다.
2. 읽기 전용 지도는 Leaflet처럼 휠 확대를 껐다(`setZoomable(false)`). 실거래 지도(`TransactionKakaoMap`)는 휠 확대가 켜져 있어 두 화면의 동작이 다르다. 실거래 쪽은 이번 범위가 아니라 바꾸지 않았다. 카카오 문서상 `setZoomable(false)`는 휠·터치 확대만 막고 `ZoomControl` 버튼은 동작하는 것으로 알고 있는데, 화면에서 확인이 필요하다.
3. 등록 화면에서 SDK가 failed이면 위 Alert "다시 시도"와 지도 아래 "카카오 지도 다시 불러오기"가 함께 보인다. 지도 아래 링크로 다시 불러와 성공하면 그 지도만 카카오로 바뀌고, 등록 화면 배치(장소 검색)는 위 Alert의 "다시 시도"를 눌러야 바뀐다. 기능 문제는 없지만, 중복이 거슬리면 `ManualApartmentForm`에서 링크를 숨기는 prop을 더하는 방식으로 정리할 수 있다.
4. 상세 화면이 `KakaoCoordinateMap`을 쓰면서 상세 진입 때 카카오 SDK 스크립트를 받는다(키가 있을 때). 같은 탭에서는 한 번만 받는다.
5. 컴포넌트 렌더 테스트는 없다. admin에 React 렌더 테스트 도구가 없어서, 좌표 반올림·편집 조건·처음 화면·따라가기 판단을 순수 함수 테스트로 대신했다.

## 다른 레이어 요청

- 없음.
