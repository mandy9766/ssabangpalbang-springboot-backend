# 03 frontend-dev 변경 — S15P31F104-127 (BE-032)

## 변경 파일

| 파일 | 변경 |
|---|---|
| `frontend/app/(app)/settings.tsx` | 탈퇴 확인 시트 경고 목록(`warningBox`)에 gps 트랙 전용 `warningRow` 1개 추가 (+9줄) |

그 밖의 frontend 파일, backend/docs/infra는 건드리지 않았다.

## 스펙 Task별 완료 여부

| Task | 상태 |
|---|---|
| [frontend] `settings.tsx` 탈퇴 경고에 gps 전용 위치 기록 안내 한 줄 (Q2=A) | 완료 |
| [frontend] "위치정보 이용 내역" 화면 | 보류. Q7=B로 125 작업으로 넘김. 만들지 않음 |

## 문구 원문

```
위치정보 이용 기록(시각·목적, 좌표 없음)은 정해진 보존 기간 동안 남았다가 지워져요.
```

- 스펙 Task(backend `AccountDeletionPageController` 줄)와 글자까지 같은 문장이다. 웹 탈퇴 안내(backend-dev 변경분 `<li>`)와도 같다.
- 소스에서는 printWidth 때문에 "남았다가" 뒤에서 줄을 바꿨다. JSX는 줄바꿈이 들어간 공백을 공백 하나로 합치므로 화면에는 위 한 문장으로 보인다(같은 목록의 기존 행 "개인정보를 / 파기해요."와 같은 방식).
- 법정 기간·사업자 지위를 단정하는 표현은 넣지 않았다("정해진 보존 기간"만 씀, Never 조항 준수).

## 위치와 구조

- `frontend/app/(app)/settings.tsx:866-874` — `{!isCoreTrack && ( <View style={styles.warningRow}> <Ionicons color={ERROR_COLOR} name="remove-circle-outline" size={17} /> <Text style={styles.warningText}>…</Text> </View> )}`
- 배치: 세 번째 행("차단 목록… 운영 백업에는 최대 30일… 지워져요.", :859-865) 바로 뒤, "스터디장으로 운영 중인 스터디…" 행 앞. 보존·파기 안내끼리 붙여 두려는 의도.
- 아이콘·색·스타일은 기존 행과 동일(새 스타일·색 없음).

## core/gps 분기 근거

- `frontend/src/lib/releaseTrack.ts:13-19` — `parseReleaseTrack`가 `EXPO_PUBLIC_RELEASE_TRACK === 'core'`일 때만 `core`, 그 밖은 `gps`. `isCoreTrack = releaseTrack === 'core'`.
- `frontend/app/(app)/settings.tsx:66` — `import { isCoreTrack } from '@/lib/releaseTrack';` (기존 import 재사용)
- `frontend/app/(app)/settings.tsx:866` — 새 행을 `!isCoreTrack`일 때만 렌더. core 빌드는 이 행이 없고 나머지 경고 5행은 그대로다(core 문구 변경 없음).
- 같은 파일의 기존 gps 전용 분기와 같은 패턴: `:586`(알림 섹션), `:689`(개발 메뉴).

## 검증

| 명령 (`frontend/`에서) | 결과 |
|---|---|
| `npm run typecheck` | 통과 (exit 0) |
| `npm run lint` | 통과 (exit 0, 0 errors). 경고 2건은 기존 파일(`(tabs)/community.tsx:28`, `(tabs)/home.tsx:259`)이며 이번 변경과 무관 |
| `npx eslint "app/(app)/settings.tsx"` | 경고·오류 0 |
| `npm run test:release-track` | 6/6 통과 |
| `npm run test` (전체 체인) | 412/412 통과, fail 0 |

- 관련 기존 테스트: settings 탈퇴 문구나 이 화면을 읽는 테스트는 없다(`grep`으로 확인). 프로젝트 규칙상 렌더링 테스트를 두지 않으므로 새 테스트는 추가하지 않았다. Acceptance 마지막 항목(core에는 문구 없음, gps에는 있음)은 `:866`의 `!isCoreTrack` 조건으로 충족하며, 자동 테스트가 아니라 코드 확인으로 검증했다.
- 화면 확인: 하지 않음(에뮬레이터 스크린샷 없음) — "화면 미확인".

## 스펙과 다르게 한 결정

없음.

## 다른 레이어 요청 / 남은 이슈

- 없음. 앱 계약 변경 없음(임장 시작 503은 기존 `FieldVisitStartApiError` 분기가 서버 message를 표시한다는 스펙 판단 그대로, 이번 작업에서 코드 수정하지 않음).
- 참고: 같은 목록 첫 행(`settings.tsx:848-849`)에 기존 들여쓰기 어긋남이 있으나 범위 밖이라 손대지 않았다.
