# QA 결과 (S15P31F104-224, admin/ 미커밋 변경, 브랜치 feature/S15P31F104-224-admin-apartment-web)

| 레이어 | 명령 | 결과 | 비고 |
|---|---|---|---|
| admin | npm run typecheck | 통과 (오류 0, exit 0) | tsc --noEmit + tsconfig.node.json |
| admin | npm test (vitest run) | 통과 92 / 실패 0 (9 files) | 33ms 내외 |
| admin | npm run build | 성공 (3295 modules, 11.3s) | 경고: index 청크 1,284 kB(gzip 414 kB) > 500 kB. CoordinateMapView 154 kB는 lazy 분리. 실패 아님 |
| admin | npx prettier --check (변경 ts/tsx/json/md 51개, package-lock 제외) | 50 통과 / 1 경고 | admin/README.md 만 불일치 |
| admin | 정적 grep | 이상 없음 | 아래 참조 |

## 실패 상세
- 테스트·타입·빌드 실패 없음.
- prettier 경고: admin/README.md. 원인은 (1) 아파트 절 명령 표 열 정렬, (2) 약 66행 코드블록의 한 줄 `export interface AdCampaign { ... }`(HEAD 원본에 있던 코드 예시로 추정). 코드 결함 아님, 문서 형식. 담당: frontend-dev (선택, `npx prettier --write README.md`). 이 저장소의 format 스크립트가 "*.{ts,json,md}"를 포함하므로 관례 범위 안.

## 정적 점검
- 비밀값(key/secret/password/token 리터럴 대입): 0건. .env.local, dist/ 는 gitignore 대상(추적 안 됨).
- console.log/debug: 0건. TODO/FIXME/debugger: 0건.
- 하드코딩 색(brand.ts/theme.ts 외): 변경 파일에는 0건. HomePage.tsx:26, LoginPage.tsx:14 의 `#FFFFFF` 2건은 이번 변경 아님(기존 파일, git status 미변경). 그 외 '#2107', '#2200' 은 단지 id 문자열이라 색 아님.

## 미실행
- backend/frontend/ai: 이번 변경 없음(지시)이라 실행 안 함.
- 브라우저 수동 확인·등록 성공/수정 저장/이관 실행 경로: 03 문서에 따라 로컬 카카오 키 401 로 미확인. 본 QA 범위 밖(재확인 필요).
- eslint: admin 에 lint 스크립트 없음.

## 실패 담당
- 없음 (README prettier 형식만 선택적으로 frontend-dev)
