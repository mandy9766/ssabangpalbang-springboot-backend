# 04 contract-reviewer — S15P31F104-224 관리자 웹 아파트 기준정보 (오케스트레이터가 반환 본문을 저장)

요약: BLOCKER 0, MAJOR 0, MINOR 4(m1~m4, 모두 frontend-dev), 범위 밖 2.

## 대조 결과 (결함 없음)
- 타입 ↔ 실제 DTO(등록·수정·상세·목록·중복 확인·지오코딩·보류·결정·매칭 경고·병합 5종·이관·재연결): 필드명·nullable·enum 일치. Jackson NON_NULL 없음 → `| null` 표기 일치. `moves` 13키 순서 일치.
- 오류 코드·HTTP status·`data` 키가 `ErrorCode`·서비스 코드와 일치. 400 `{field, reason}` 필드명순 1건 규칙 일치.
- 401/403/404/409/503 화면 처리, CSRF(client 변경은 추가만), 모든 쓰기 처리기 `useSingleFlight`+isPending.
- 225·227 내부 계약 이름·props 모두 export(227 스펙 기대 이름 포함), `sanitizeReturnTo` 통과.
- 금지 문구 없음, K-apt 편집·전환·이관 차단, returnTo 내부 경로 제한, 비밀값 노출 없음.

## MINOR
- **m1** 등록 화면 진입 문맥·복귀 문구가 225(미매칭) 전용으로 하드코딩 — `ApartmentRegisterPage.tsx:170-182, 254-256, 259-261`, `copy.ts:133-135`. 227 재연결 화면에서 진입하면 "미매칭 화면으로"라고 뜨지만 실제 이동은 재연결 화면. returnTo가 허용 밖이라 무시돼도 "돌아가요" 안내가 뜸. 227은 224 파일을 못 고치므로 227 착수 전 224에서 수정 권장(중립 문구 또는 경로 접두로 화면 이름 선택).
- **m2** 상세의 "등록했어요/저장했어요"·매칭 경고가 `location.state`로만 전달돼 새로고침·뒤로가기 후 다시 뜸 — `ApartmentDetailPage.tsx:81, 181-185`. 표시 후 `navigate(pathname, { replace: true, state: null })` 권장.
- **m3** 병합 실행 409 `APARTMENT_MERGE_INGEST_RUNNING` 안내는 "미리보기부터 다시"인데 실행 버튼이 그대로 활성 — `ApartmentMergePage.tsx:133-135`, `mergeForm.ts:69-70`. 문구를 "잠시 뒤 다시 실행"으로 바꾸거나 409 시 미리보기 초기화.
- **m4** 조회 403에 변경용 문구 사용 — `MergeHistorySection.tsx:24-28`, `components/apartment/ApartmentSearchSelect.tsx:101`. `isForbiddenError`면 "권한이 없어요"(재시도 없음).

## 범위 밖(deferred 후보)
- `docs/API.md` 표기 정정(필드명순 1건, K-apt nullable, `moves` 13키) — 스펙 R6.
- 수정 PATCH 전체 교체로 동시 수정 시 나중 저장이 덮어씀(버전·updatedAt 조건 없음, BE 기존 결함).

## Acceptance
스펙 AC 전 항목 코드 기준 충족. 실측 미완: 권한 회수(DB 쓰기 필요), 등록 성공·수정 저장·법정동 불일치 400·이관 실행(로컬 카카오 키 401), 전환·별개 확정(보류 사례 없음), 병합 실행(미실행 원칙).
