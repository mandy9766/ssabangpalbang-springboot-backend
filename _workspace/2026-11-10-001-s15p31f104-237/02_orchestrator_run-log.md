# QA-014 실행 기록 (2026-11-10, 메인 세션)

## 환경
- 서버: 운영 k15f104, app·ai 이미지 f104-a5d4892acae2(a5d4892a, 2026-11-09 17:41 develop 병합). PHOTO_JOB_ENABLED·PHOTO_DRAFT_ANALYSIS_ENABLED·PHOTO_DRAFT_CATALOG_SUGGESTION_ENABLED·DEIDENTIFICATION_ENABLED 모두 true(컨테이너 env 읽기 전용 확인).
- 앱: GPS 테스트 APK 1.0.1(48), 242d71f2, SHA-256 f9e168494d33. FE-006 마지막 병합(c2af1d22) 포함, S15P31F104-288(리포트 사진 공개 선택, 083e7f20) 미포함.
- 기기: 에뮬레이터 AVD QA014_Phone_35(Medium_Phone_35 설정 복제, Android 15 x86_64, 1080x2400). 위치 adb geo fix 여의도장미. 시간대 Asia/Seoul로 맞춤.
- 계정: qa014-tester-20261110@example.com(memberId 89, 닉네임 qa014tester). 비밀번호는 privateDocs/qa014_account.md(git 제외).
- 데이터: 스터디 206(여의도장미 2458, 정원 2, 모집 즉시 마감), 세션 144, 참여 223, 체크리스트 174(25항목, AI_GENERATED).
- 사진: Wikimedia Commons p1 균열 벽(CC0), p2 주차 건물+번호판 차량(CC BY-SA 4.0, 비식별화 확인용), p3 쓰레기통(PD), p4 검은 화면·p5 강한 흐림(로컬 생성).

## 사전 상태(10:09)
- 3999 건물 외벽 상태: TEXT 기록 518 "[QA-014 사전 메모] ..."
- 4014 옹벽·절개지·공사 위험, 3994 단지 청소 상태: 완료(10:09:33.587)

## 실행
### 초안 21 — p1 균열 벽, 앨범 선택
- 10:10:16 접수 → OBSERVATION job 54 완료 10:10:19 → ITEM_SUGGESTION job 55 완료 10:10:21 → READY/SUCCEEDED. (관찰 3초, 추천 2초)
- 관찰 1개(obs-1 "외벽에 붙은 벽돌 구조물에 세로로 긴 균열이 보입니다."), 제안 1개 3999(MEDIUM). 화면·API·DB 일치.
- 조작: 3999 선택 + 관찰문 끝에 " [QA-edit] crack about 1m" 추가 + 완료 표시(기본 켜짐). "내 항목 직접 고르기"로 4014 추가, 직접 관찰문 "[QA-manual] retaining wall crack visible". "2개 항목에 기록하기" 연속 3탭.
- 결과(DB 10:15:29.692): 초안 APPLIED 1회. 518 유지, 519 PHOTO(168, obs-1), 520 TEXT(수정문, obs-1), 521 PHOTO(168, obs 없음), 522 TEXT(직접 문장). 3999 완료 10:15:29.692, 4014 완료 10:09:33.587 그대로, 3994 그대로. 앱 3/25. 안내 "2개 항목에 사진과 관찰문을 더했어요. 기존 메모는 그대로예요."
- 판정: A3 문장 수정 PASS, A4 수동 재매핑 PASS, B3 기존 메모 PASS, B4 기완료 시각 유지 PASS, B5 같은 사진 다중 연결(파일 1개·PHOTO 2건) PASS, D1 연속 탭 PASS.
- 관찰: 4014는 서버에서 이미 완료였지만 앱 화면이 시트를 다시 읽기 전(0/25)이라 "이미 확인 완료된 항목이에요" 안내 대신 완료 토글이 보였다. 서버는 완료 시각을 유지했으므로 데이터 문제는 없음. 다른 기기·API로 바꾼 상태를 시트가 즉시 반영하지 않는 화면 갱신 문제(경미).
- 관찰: 체크리스트 시트가 항목을 장소명(서울여의도초등학교, 여의도아이사랑어린이집 등)으로 묶고 "초등학교 실제 통학 시간"이 두 장소 아래에 두 번 보인다(API에는 4003 하나). 의도 확인 필요.

### 초안 22 — p2 주차 건물(번호판 보이는 차량 2대), 앨범
- 10:17:33 접수, 관찰 3.8초·추천 3.6초. 관찰 3개(승용차 3대, 붉은 벽돌 외벽, 외벽 식물). 번호판 문자열은 관찰문에 없음.
- 제안 1개(3999 외벽, LOW, 화면에 "이미 완료" 배지). 추천 prompt "photo-item-suggestion-v3+photo-catalog-suggestion-v1"(2차 전체 목록 추천은 돌았지만 결과 없음).
- 조작: 아무것도 고르지 않음 → 적용 버튼 비활성("기록할 항목을 골라 주세요") → "기록하지 않고 닫기".
- 결과: 초안 CANCELED(10:19:05), 기록 5건 그대로. A2 PASS.

### 초안 23 — p3 쓰레기통, 앨범 / 오프라인 적용
- 관찰 3개 → 제안 3개 모두 전체 목록(inChecklist=false): PED_002 보도 폭과 장애물, PED_004 불법주정차 보행 침범, PED_010 포장과 배수 상태(모두 LOW). 화면 "새 항목" 배지 + "내 체크리스트에 없는 항목이에요(보행 환경). 고르고 기록하면 체크리스트에 추가돼요."
- 조작: 1번(완료 표시 끔)·3번(완료 켬) 선택, 2번 미선택. 네트워크 끊고 "2개 항목에 기록하기" → "네트워크 연결을 확인해 주세요." 선택 유지. 이때 서버: 항목 25개, 초안 READY, 기록 5건 그대로.
- 네트워크 복구 후 같은 버튼 재시도 → 10:22:12 APPLIED. 항목 4016(보도 폭과 장애물)·4017(포장과 배수 상태) 1회씩 추가(27개), 기록 523~526(PHOTO 171 ×2, TEXT obs-1·obs-3). 4016 미완료(완료 끔 반영), 4017 완료. 불법주정차는 추가 안 됨. 앱 4/27.
- 판정: A1 3개 중 2개 적용 PASS, A8 전체 목록 항목 추가 후 적용 PASS, D4 오프라인 후 재시도 PASS(부분 저장·중복 없음).

### 초안 24 — p4 검은 화면, 선택 직후 홈으로 내렸다가 30초 뒤 복귀
- 관찰 1.0초, 관찰 0개 → 추천 단계 없이 READY/SUCCEEDED, 제안 0, suggestionVersion null(계약 4장 "관찰문이 하나도 없으면 AI-005를 부르지 않는다"와 일치).
- 화면: 복귀 후 같은 초안 화면 유지, "이 사진에 맞는 추천 항목이 없어요. 직접 고르거나 적용하지 않고 닫아 주세요."
- 판정: A5 후보 없음 PASS, A6 판독 불가 PASS(단, 화면이 '판독 불가'를 따로 알리지 않고 '추천 없음'과 같은 문구), D5 앱 복귀 PASS. 닫기 → CANCELED.

### 초안 25 — p5 강한 흐림
- 관찰 0개 → 24와 같음. A6 보강.

### 권한·업로드
- C1: "카메라로 찍기" → 앱 안내 "계속" → 시스템 Don't allow → "카메라 권한 필요 / 사진을 찍으려면 카메라 권한을 허용해 주세요." 초안 수 5 그대로. PASS.
- C2: 오프라인에서 앨범 사진 선택 → "사진을 올리지 못했어요 / 네트워크를 확인한 뒤 다시 시도해 주세요." 초안 수 그대로. PASS.

### 서버 버전 변경(테스트 중)
- AI 컨테이너 ~10:05 f104-b0b5da40로 교체(초안 21 이후 분석은 모두 이 버전), 백엔드 10:28:39 f104-9ea675fd로 교체(약 30초 502). 두 커밋 모두 a5d4892a 이후 fieldvisit·ai 코드 변경 없음(105·110 수정).

### API 경계 (초안 26 p1, 27 p3, API로 업로드·생성)
- 생성 멱등: 같은 키+같은 사진 200 FIELD_PHOTO_DRAFT_ALREADY_CREATED, 다른 키+같은 사진 200 같은 초안, 같은 키+다른 사진 400 FIELD_RECORD_IDEMPOTENCY_KEY_REUSED.
- 적용 거절(모두 기록 9·완료 4·초안 READY 불변): 빈 관찰문 400, 2001자 400, 51개 400 COMMON_INVALID_REQUEST / 같은 항목 중복 400 CHECKLIST_ITEM_DUPLICATED / 남의 항목 403 CHECKLIST_ITEM_ACCESS_DENIED / 정상+남의 항목 혼합 403(정상 항목도 미반영) / 버전 불일치 409 FIELD_PHOTO_DRAFT_STALE / 없는 관찰 ID 409 STALE.
- D6 동시 적용(다른 키 2건 동시): 1건 201, 1건 409 FIELD_PHOTO_DRAFT_ALREADY_APPLIED. 기록은 이긴 요청 것만(527·528).
- D2·D3: 같은 키+같은 내용 200 FIELD_PHOTO_DRAFT_APPLY_REPLAYED(같은 recordId), 같은 키+다른 내용 409 APPLY_CONFLICT, 새 키 409 ALREADY_APPLIED, 다른 초안에 이미 쓴 키 409 APPLY_CONFLICT.
- C4: 초안 27 사진(177) DELETE 후 적용 → 400 FIELD_RECORD_PHOTO_INVALID, 기록 0·완료 변화 없음. 삭제 후에도 초안 조회는 200 READY.
- 초안 27 제안: 같은 쓰레기통 사진인데 이번엔 4017(앞서 추가한 포장과 배수 상태)이 inChecklist=true로 제안됨 → 추가된 항목이 다음 추천 후보에 들어감 확인.
- 권한: 스터디 비회원 계정(qa014-other, memberId 90)으로 조회 403 FIELD_RECORD_ACCESS_DENIED, 적용·취소 403 FIELD_RECORD_CREATE_FORBIDDEN. 같은 스터디 다른 참여자의 초안 404는 스터디가 이미 시작돼 멤버를 더할 수 없어 미검증.

### 기존 흐름 회귀(4003 초등학교 실제 통학 시간)
- 항목 연필 → 텍스트 메모 저장(529), "사진 선택" → 사진 기록(530, file 178, QUALITY_CHECK job 69 COMPLETED), 목록 체크 원 탭 → 완료 10:33:35. 앱 5/27. E1·E2·E3 PASS.

### 정리 (사용자 요청 "qa데이터 정리해", 10:46)
- study 206 이전 상태: COMPLETED, deleted_at·canceled_at 없음 → UPDATE study SET deleted_at=now() (1행). GET 404, AI-010 조건 0건.
- 회원 89·90 DELETE /members/me(deleteContents=true) 성공, purge 2026-11-24 10:46.
