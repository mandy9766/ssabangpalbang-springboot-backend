# 06 요약 — S15P31F104-138 [INF-006]

경로: 경량(문서만). 브랜치 `feature/S15P31F104-138-account-key-ownership`(origin/develop `c57474d9`, upstream 해제). 커밋·푸시 안 함.

## 변경 파일
- `docs/ops/INF-006_ACCOUNT_KEY_OWNERSHIP.md` 신규 — 계정 22개 책임 표, 보관 위치 식별자, 절차, V1~V10, 결정 D1~D5, 위험 R1~R8
- `docs/INF-006_DEPLOYMENT_RUNBOOK.md` — 예전 번호 안내 2줄
- `docs/deferred-work.md` — 4건 추가

## AC 판정
| AC | 판정 | 이유 |
|---|---|---|
| 1 운영 명의·권한·보관 위치·갱신/복구 책임 표 | 부분 | 표·보관 위치 식별자 완료. 소유자·부관리자·2FA·만료일은 콘솔 로그인 필요(`확인 필요`), 명의는 131 대기 |
| 2 부재·탈퇴·교체 절차 검증 | 미수행 | 절차·체크리스트만. 실행은 콘솔·운영 서버에서 사람이 해야 함 |

## 검증
- contract-reviewer 1차: BLOCKER 0 / MAJOR 3 / MINOR 8 → 전부 반영
- contract-reviewer 2차: BLOCKER 0 / MAJOR 1 / MINOR 4(새로 생김) → 전부 반영. 라운드 한도로 3차 없음
- 비밀값 패턴 스캔: 0건(긴 환경변수 이름만 걸림)
- 코드 변경 없음 → 빌드·테스트 해당 없음

## 미해결·사람이 할 일
- 1절 `확인 필요` 칸 채우기(각 콘솔 소유자)
- R1: EAS keystore 백업 + EAS 부관리자 지정(가장 먼저)
- D1~D5 결정
- V1~V10 실행·6절 기록
- Jira 댓글: 초안 `06_orchestrator_jira-comment-draft.md`(미게시)
