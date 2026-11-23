---
name: ssbp-frontend
description: 싸방팔방 프론트엔드(Expo SDK 57 + expo-router + TypeScript, Android 전용) 코드 작성 규칙. 화면·feature·API 호출·쿼리 키·스타일·테스트를 이 프로젝트 방식으로 맞출 때 사용한다. frontend-dev 에이전트가 구현 전에 읽는다. 에뮬레이터 실행·스크린샷은 run-ssabangpalbang-frontend 스킬을 쓴다.
---

# 싸방팔방 프론트엔드 규칙

정본 UI 규칙은 `docs/FRONTEND_UI_GUIDE.md`다. 이 문서는 그 요약과, 코드에서 확인한 관례를 담는다.
충돌하면 UI 가이드와 실제 코드를 따른다.

## 디렉터리

- 라우트: `frontend/app/`. `(auth)/`는 로그인·가입·온보딩, `(app)/(tabs)/`는 5개 탭
  (home, map, community, wishlist, my), 상세 화면은 `(app)/` 바로 아래(`study/[id].tsx`,
  `report/[reportId].tsx`, `chat/[roomId].tsx`). 루트 provider는 `app/_layout.tsx`.
- 기능 코드: `frontend/src/features/<domain>/`
  - `api/`: 엔드포인트당 파일 1개(`getStudyDetail.ts`) + `types.ts`(DTO, `ApiEnvelope`, 도메인 에러 클래스)
  - 훅(`useStudyDetail.ts`)과 화면 전용 컴포넌트(`.tsx`)는 feature 루트
  - 순수 로직 모듈과 테스트는 나란히: `studyNoticePagination.ts` + `studyNoticePagination.test.mjs`
- `src/api/`는 비어 있다. HTTP 호출은 반드시 feature의 `api/`에 둔다.
- 경로 별칭 `@/*` → `src/*`. tsconfig는 `strict`, `noUncheckedIndexedAccess`가 켜져 있다.

## API 호출

`fetch` 기반이다(axios 아님). 인증 호출은 `src/lib/authenticatedFetch.ts`가 Bearer 토큰과
401 `AUTH_ACCESS_TOKEN_EXPIRED` 시 1회 재발급을 처리한다. 응답 봉투는 함수마다 직접 푼다.
`src/features/study/api/getStudyDetail.ts`가 기준 예시다.

```ts
let response: Response;
try {
  response = await authenticatedFetch(path, { method: 'GET' }, { expectedSessionVersion, fallbackAccessToken });
} catch (error) {
  rethrowSessionFailure(error);
  throw new StudyApiError('NETWORK_ERROR', '네트워크 연결을 확인해 주세요.');
}
const body = (await response.json().catch(() => null)) as ApiEnvelope<T> | null;
if (!response.ok || !body?.success || body.data === null) {
  throw new StudyApiError(body?.code ?? 'UNKNOWN', body?.message ?? '...');
}
return body.data;
```

- Base URL은 `src/lib/env.ts`의 `env.apiBaseUrl`(`EXPO_PUBLIC_API_BASE_URL`)을 쓴다.
  `process.env.EXPO_PUBLIC_*`를 동적으로 읽지 않는다(eslint `expo/no-dynamic-env-var`).
- 응답 DTO 필드는 `docs/API.md`와 백엔드 DTO에 정확히 맞춘다. nullable 필드는 `| null`로 표기한다.

## 서버 상태와 클라이언트 상태

- 서버 데이터는 TanStack Query v5(`src/lib/queryClient.ts`: staleTime 30s, retry 1)만 소유한다.
  zustand 스토어(`src/store/`)에는 인증·저빈도 UI 상태만 둔다.
- 쿼리 키는 `xxxQueryKey`(팩토리 함수 또는 `as const` 배열)로 export한다.
  예: `studyDetailQueryKey = (id) => ['study', 'detail', id]`.
- 회원별로 달라지는 데이터의 키에는 `sessionVersion`을 넣는다(계정 전환 시 캐시 섞임 방지,
  `docs/deferred-work.md`에 관련 결함 기록 있음).
- mutation 후에는 영향받는 쿼리 키를 invalidate한다.

## 스타일

- 색은 하드코딩하지 않는다. `src/constants/colors.ts`에서 import하고, 새 색은 이름을 붙여 거기에
  추가한다(`PRIMARY_COLOR #13B26E` 등).
- `StyleSheet`만 쓴다(테마 라이브러리 없음).
- 폰트: 본문 `IBMPlexSansKR_400Regular / 600SemiBold / 700Bold`, 디스플레이 `NotoSansKR_900Black`.
- 공용 컴포넌트(`src/components/`)를 먼저 찾는다: `FormField`, `AppDialog`, `OptionButton`,
  `SelectableCard`, `SelectableChip`, `ProgressBar`, `GlassSurface`, `GlassIconButton`,
  `ScreenGlowBackground`, `PermissionNoticeModal`. 공용 컴포넌트에는 도메인 로직을 넣지 않는다.
- 하단 고정 UI는 `useSafeAreaInsets()`로 Android 내비게이션 바를 피한다.
- 임시 코드는 `// TODO: 임시 - ...`로 표시한다.

## 테스트와 검사

- `node --test` + `*.test.mjs`, 소스 옆에 둔다. 순수 로직만 테스트한다(렌더링 테스트 없음).
  TS는 Node type-stripping으로 직접 import한다(`import { f } from './x.ts'`).
  `node:test`, `node:assert/strict`, 테스트 이름은 한국어.
- **새 테스트 파일은 `frontend/package.json`의 `test:*` 스크립트 중 하나에 등록해야 실행된다.**
  알맞은 스크립트가 없으면 새 `test:<area>`를 만들고 `test` 체인에 추가한다.
- 완료 전 실행: `cd frontend && npm run typecheck && npm run lint && npm run test`
- 포맷: Prettier(singleQuote, semi, printWidth 100, trailingComma all, LF).

## 하지 말 것

- Expo Go 전제 코드 작성 금지(`@rnmapbox/maps` 때문에 dev client 전용).
- 네이티브 모듈 추가·`app.config.ts` 플러그인 변경은 스펙에 명시된 경우에만 한다. prebuild는 직접 돌리지 않는다.
- 릴리스 빌드에서 http/ws URL, 데모 모드를 켜는 변경 금지(`app.config.ts`가 막는다).
