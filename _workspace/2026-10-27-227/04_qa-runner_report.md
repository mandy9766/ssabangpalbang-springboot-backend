# QA 결과 (admin/, 227)
| 레이어 | 명령 | 결과 | 비고 |
|---|---|---|---|
| admin | npm run typecheck | 통과 | tsc app+node |
| admin | npm test | 통과 17파일 / 224 테스트 | 실패 0 |
| admin | npm run build | 통과 | 청크 500kB 초과 경고(index 1,375kB), 기존 구성 경고 |
| admin | prettier --check (변경 파일 전부) | 통과 | |
| admin | 정적 grep console.log/debugger/TODO/비밀값 | 0건 | |
| admin | 하드코딩 색(brand.ts/theme.ts 밖) | 0건 | `#17` 등은 ID 문구 |

## 실패 상세
없음

## 미실행
- 스펙-코드 계약 교차검토(ssbp-contract-check)는 범위 밖.
