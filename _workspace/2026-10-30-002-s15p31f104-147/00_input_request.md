# 00 입력 — S15P31F104-147 [BE-034] 알림함에 저장되는 1:1 쪽지의 신고·차단·7일 제재 연계

- 실행일: 2026-10-30
- 요청자: mandy9766(최태선, 담당자). 지시: "스펙써" — 스펙 작성까지, 승인 전 구현 금지.
- 기준: 브랜치 `feature/S15P31F104-147-message-block-sanction`, base origin/develop f9f4137 (55·221 머지 포함)
- 일정: 11/17 마감. Highest, SP 5, 스프린트 F104 S03.
- 주의: 작업 트리 `admin/` 아래 미커밋 변경은 사용자 작업. 읽기만.

## Jira 원문 요약
### 목적
기존 팔로잉 쪽지는 대화방이 아니라 MESSAGE 알림으로 저장된다. 메시지 전송·신고 대상 식별·기존 알림 노출·푸시 발송과 프로필의 canSendMessage·팔로우 UI까지 신규 차단/제재 정책을 일관되게 적용한다.
### 처리 범위·권한·예외
상호 차단·수신자 차단·운영자 제재 시 서버에서 전송을 거부하고 idempotencyKey 재시도로도 우회하지 못한다. 발송 직전 DB 저장 및 FCM 발송 전 권한을 재확인한다. 기존 MESSAGE 알림 처리·열람/숨김 범위는 정책으로 결정하고, 신고를 위해 필요한 증거는 관리자에게만 접근 허용한다.
### 인수 조건
차단 전송/제재 전송/팔로우 해제/중복 탭/푸시 지연/기존 알림/차단 해제 테스트 결과가 일치한다. 프로필·팔로잉·알림함·FCM 사이에 canSendMessage와 차단 상태의 불일치가 없다.
### 기존 API 영향
- POST /api/v1/members/{memberId}/messages: 차단·7일 제한을 DB 저장 전 검사, 멱등 재시도 우회 차단
- GET /api/v1/notifications: 이미 받은 쪽지·새 알림·푸시·차단 전후 노출 정책
- GET /api/v1/members/{memberId}: 상호 차단·제재 시 canSendMessage/버튼/권한 일치
- PUT/DELETE /api/v1/members/{memberId}/follow: 차단 중 팔로우 허용 여부, 차단 해제 후 복원 정책
- GET /api/v1/members/me/followings: 상호 차단/제재 시 canSendMessage false, 서버 거부
선행 요구: FE-009(101), BE-023(106), BE-024(107), BE-025(110), BE-027(113)

### 이상민 댓글 (2026-10-26) — 107에서 이미 한 것
- 차단하면 두 회원 팔로우를 양방향 끊음. 해제해도 팔로우 복원 안 함.
- 차단 중 어느 쪽이든 팔로우하면 403 MEMBER_BLOCKED_RELATION.
- 쪽지는 팔로우가 있어야 보냄 → 차단 뒤 쪽지 API 직접 호출도 MEMBER_MESSAGE_FOLLOW_REQUIRED로 거절. 이미 보낸 쪽지를 같은 clientMessageId로 재전송하면 기존 결과 반환(멱등).
- 프로필 canFollow·canSendMessage는 어느 쪽이든 차단이 있으면 false(상대가 나를 차단한 사실은 드러내지 않음).
### BE-034(147)에서 정할 것 (이상민 메모)
- 차단한 사람이 이전에 보낸 쪽지·팔로우 알림을 알림함에서 숨길지
- 안 읽은 수(countByRecipientIdAndIsReadFalse, 홈 화면 포함)를 같은 기준으로 맞출지
- 활용: notification.actor_id, MemberBlockRepository.findBlockedIds(viewerId)로 n.actorId NOT IN :ids (빈 목록 처리 필요)

## 관련 이슈 상태
| 키 | 요약 | 담당 | 상태 |
|---|---|---|---|
| 106 [BE-023] | 개인별 사용자 차단·해제 | 이상민 | 완료 |
| 107 [BE-024] | 차단 사용자 콘텐츠·1:1 소통 반영 | 이상민 | 완료 |
| 110 [BE-025] | 7일 제한: 모든 소통 쓰기 API 공통 검사 | 이상민 | **해야 할 일** |
| 113 [BE-027] | 콘텐츠 숨김·삭제·복구·리뷰 집계 | 이상민 | 해야 할 일 |
| 101 [FE-009] | 커뮤니티·채팅·리뷰 신고 진입점 | 박효정 | 진행 중 |
| 149 [BE-036] | 익명 리뷰 신고 (mandy9766 다음 작업) | — | 해야 할 일 |

## 참고(55에서 확인한 사실)
- 쪽지는 `notification.type='MESSAGE'`, actor_id=보낸 사람으로 저장. 탈퇴 파기 시 deleteContents=true면 보낸 쪽지 삭제(55·230), V87 idx_notification_actor_id.
- 쪽지 발신자 표시는 member 현재 닉네임(NotificationService.java 근처).
