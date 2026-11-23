## 📌 관련 작업

- Jira: 없음
- 관련 이슈: !243(실거래 화면 카카오 지도) 후속 — 관리자 아파트 기준정보 지도도 카카오 지도로 통일

## 📝 작업 요약

관리자 아파트 상세 화면과 수동 등록·수정 폼의 좌표 지도를 카카오 지도로 바꿨습니다. 기존 지도와 같은 props·동작(읽기 전용 / 클릭·드래그로 좌표 지정)을 유지하고, 키가 없거나 로드에 실패하면 기존 Leaflet 지도로 대체합니다.

## 🔧 주요 변경 사항

- 새 `components/apartment/KakaoCoordinateMap.tsx`: 기존 `CoordinateMap`과 같은 props(latitude, longitude, onChange, readOnly, height). 기존 `useKakaoMaps()` 로더 사용, 로딩 중 스켈레톤
- 편집 동작: 지도 클릭·마커 드래그 시 소수 7자리 좌표로 `onChange`, 마커 클릭만으로는 변경 없음, 입력칸 좌표 변경 시 화면 밖이거나 멀리 볼 때만 지도 이동, 휠 확대는 편집 모드에서만
- 키 없음·로드 실패 → 기존 Leaflet `CoordinateMap`(실패 시 "카카오 지도 다시 불러오기" 링크)
- `ApartmentDetailPage.tsx`·`ManualApartmentForm.tsx`: import만 교체(props 그대로)
- 실거래 지도와 같이 쓰는 카카오 확장 타입·확대/축소 버튼 코드를 `components/apartment/kakao/kakaoMapExtras.ts`로 분리(`TransactionKakaoMap` 동작 동일)
- 변경 없음: `CoordinateMap`/`CoordinateMapView`, `kakaoMapsLoader`, `kakaoTypes`, `useKakaoMaps`, `KakaoPlaceMap`, 백엔드

## 🧩 변경 범위

- [x] Frontend
- [ ] Backend
- [ ] AI
- [ ] Database
- [ ] Infra / CI/CD
- [ ] 문서
- [ ] 기타

## ✅ 테스트 결과

### 테스트 수행 여부

- [x] 변경 범위에 맞는 테스트를 완료했습니다.
- [ ] 테스트를 수행하지 못했습니다.

### 수행한 테스트

- 테스트 방법: `cd admin && npm run typecheck && npm run test && npx vite build` (develop 병합 후 재실행)
- 테스트 환경: Windows 로컬
- 테스트 결과: typecheck 오류 0, vitest 50 files / 597 tests 통과(좌표 반영·지도 이동 판단 순수 함수 테스트 13개 추가), vite build 성공(기존 chunk 크기 경고만)

### 테스트하지 못한 항목

- 미수행 항목: 브라우저에서 마커 위치·모양, 클릭·드래그와 입력칸 동기화, 키 없음 대체 화면, 장소 검색 지도 회귀
- 사유: 자동 화면 검사 도구 없음
- 추후 확인 계획: 리뷰 중 로컬 화면에서 확인

## 📸 실행 결과 또는 화면

해당 없음

## 🗄️ DB 및 API 변경

- [ ] DB 스키마 변경
- [ ] Flyway 마이그레이션 추가
- [ ] API 요청 또는 응답 변경
- [ ] Swagger 또는 API 명세 수정
- [x] 해당 없음

변경 내용: 없음

## ⚠️ 리뷰 시 확인할 부분

- 휠 확대: 아파트 상세(읽기 전용)는 꺼짐, 실거래 지도(!243)는 켜짐 — 동작이 다름
- 상세 화면 진입 시 카카오 SDK를 받음(키가 있을 때, 같은 탭에서 1회)
- 등록 화면에서 SDK 로드 실패 시 위 Alert "다시 시도"와 지도 아래 링크가 함께 보임

## ☑️ 최종 체크리스트

- [x] 최신 develop 내용을 현재 브랜치에 반영했습니다.
- [x] 로컬 빌드 또는 실행에 성공했습니다.
- [x] 변경 범위에 맞는 테스트를 수행했습니다.
- [x] 불필요한 디버깅 코드와 주석을 제거했습니다.
- [x] 비밀번호, 토큰, 인증서 등 비밀정보를 포함하지 않았습니다.
- [x] 필요한 문서와 API 명세를 함께 수정했습니다.
- [ ] MR 제목과 커밋 메시지가 팀 컨벤션에 맞습니다.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
