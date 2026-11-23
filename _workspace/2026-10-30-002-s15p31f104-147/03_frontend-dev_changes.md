# 03 frontend-dev changes — S15P31F104-147 (BE-034)

기준: `docs/review/spec-s15p31f104-147.md` 확정 결정. Q4 → T7 구현, T8은 축소(타입 `'MESSAGE'`만, NotificationDropdown 진입점은 101 박효정 담당으로 넘김).

## 변경 파일

| 파일 | 내용 |
|---|---|
| `frontend/src/features/member/memberBlock.ts` | `MEMBER_BLOCK_INVALIDATE_KEYS = [['member','me'], ['member','public-profile'], ['notifications'], ['home','summary']]` 추가(앞부분 일치 무효화). RN을 import하지 않도록 리터럴로 둠 |
| `frontend/app/(app)/member/[memberId].tsx` | blockMutation onSuccess가 위 상수 4개를 모두 무효화(기존 member 2개 → 알림·홈 요약 추가) |
| `frontend/app/(app)/blocked-members.tsx` | unblockMutation onSuccess가 위 상수로 무효화. `MY_BLOCKS_QUERY_KEY`(`['member','me','blocks']`)는 `['member','me']` 앞부분 일치에 포함된다 |
| `frontend/src/features/member/memberMessageErrors.ts` (신규) | 순수 로직. `memberMessageErrorMessage`(기존 `message.ts`의 errorMessage를 옮기고 확장), `memberMessageFailureAction` → `'UNAVAILABLE' \| 'NEW_CLIENT_MESSAGE_ID' \| 'RETRY'`, `MEMBER_MESSAGE_MAX_LENGTH` |
| `frontend/src/features/member/api/message.ts` | 위 모듈 사용. `MEMBER_MESSAGE_MAX_LENGTH`는 re-export해서 기존 import 경로 유지 |
| `frontend/app/(app)/message/[memberId].tsx` | onError가 `memberMessageFailureAction`으로 분기. `UNAVAILABLE`(FOLLOW_REQUIRED·**MEMBER_BLOCKED_RELATION**·SELF·NOT_FOUND) → 전송 잠금 + 회원 쿼리 무효화. `NEW_CLIENT_MESSAGE_ID`(400 `COMMON_INVALID_REQUEST`, field `clientMessageId`) → `pendingMessageRef` 비워 다음 전송은 새 UUID |
| `frontend/src/features/contentReport/contentReport.ts` | `ContentReportTargetType`에 `'MESSAGE'` 추가(사유는 기본 경로인 USER_CONTENT_REASONS 7종). targetId 설명에 notificationId 추가 |
| `frontend/src/features/member/memberBlock.test.mjs` | `차단_변경_뒤_알림과_홈_요약도_다시_받는다` (실제 키 `['notifications', sv]`, `['home','summary', sv, loc]`, 차단 목록, 공개 프로필 키가 앞부분 일치하는지 확인) |
| `frontend/src/features/member/memberMessageErrors.test.mjs` (신규) | 차단 문구·잠금, 팔로우 없음 잠금, clientMessageId 충돌 → 앱 문구·새 id, 그 밖 입력 오류는 서버 reason·RETRY |
| `frontend/src/features/contentReport/contentReport.test.mjs` | 사람 글 사유 루프에 MESSAGE 추가, `쪽지는_사람이_쓴_글_사유_7종을_쓴다`, 쪽지 신고 요청 본문 테스트 |
| `frontend/package.json` | `test:member-block`에 `memberMessageErrors.test.mjs` 등록 |

## Task 상태

- T7: 완료.
  - 문구: `MEMBER_BLOCKED_RELATION` → "이 회원에게는 쪽지를 보낼 수 없어요."(서버 `data.reason`보다 먼저 적용, 누가 차단했는지 드러내지 않음).
  - Q5 400 clientMessageId: 서버 reason("다른 회원에게 이미 사용한 clientMessageId입니다.")은 내부 용어라 보여 주지 않고 "쪽지를 보내지 못했어요. 다시 보내 주세요."로 바꾼다. 전송은 잠그지 않고 다음 전송에 새 clientMessageId를 쓴다.
- T8(축소): `'MESSAGE'` 타입만 추가. `NotificationDropdown.tsx`는 건드리지 않음(101 이관).

## 검증

- `npm run typecheck`: 통과.
- `npx eslint <변경 파일 7개>`: 통과. 전체 `npm run lint`는 1 error·2 warning이지만 모두 변경하지 않은 파일(`ChatbotModal.tsx:520` react-hooks/purity, `community.tsx:28`, `home.tsx:253`)이다.
- `npm run test:member-block`: 9/9 통과. `npm run test:content-report`: 11/11 통과.
- Prettier: 변경·신규 파일 통과. `app/(app)/member/[memberId].tsx`는 HEAD부터 168행이 포맷 불일치(이번 변경과 무관해 그대로 둠).
- 화면 확인: 안 함(에뮬레이터 미확인).

## 스펙과 다르게 한 결정

- 스펙 Code Map은 `api/message.ts` 66행 근처에 문구를 넣으라고 했다. 대신 오류 문구·분기 로직을 순수 모듈 `memberMessageErrors.ts`로 옮겨 node 테스트를 붙였다(`message.ts`는 authenticatedFetch 때문에 node에서 import할 수 없음).
- `MEMBER_BLOCK_INVALIDATE_KEYS` 타입은 `readonly (readonly string[])[]`(값은 스펙과 같음).

## 다른 레이어 요청 / 남은 이슈

- 백엔드: `MEMBER_BLOCKED_RELATION` 응답의 `data`에 `reason`을 넣어도 앱은 앱 문구를 쓴다. Q5 400은 `data.field = "clientMessageId"`가 정확히 이 문자열이어야 새 id 분기가 동작한다.
- T8 화면 진입점(NotificationDropdown의 MESSAGE 항목 → ContentReportSheet, `targetId = notificationId`, `targetPart: null`)은 101에서 작업.
- 네이티브 빌드 필요 변경 없음.
