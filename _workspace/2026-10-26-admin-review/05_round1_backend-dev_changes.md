# 05 round1 backend-dev: N1 수정(이관 시 지운 규칙 삭제)

입력: `04_contract-reviewer_findings.md` N1(MAJOR), 오케스트레이터 결정 선택지 (a), `fix-request.md` D1.
N1만 고쳤다. 238 병합 동작, `ApartmentReferenceMover`는 바꾸지 않았다(이관 서비스에서 처리).

## 동작 변경

- 이관 finish 트랜잭션(두 행 잠금·재검증 뒤): `ApartmentReferenceMover.move` **전에**
  `DELETE FROM apartment_match_rule WHERE apartment_id = M AND deleted_at IS NOT NULL RETURNING id, apt_seq, apt_dong, deleted_at`.
  RULE_UPDATE 단계가 남긴 옛 규칙(M을 가리키는 소프트 삭제)도 이때 지운다. 그 뒤 이전기는 살아 있는 규칙만 T로 옮긴다
  (살아 있는 규칙 처리는 그대로).
- 이력: 스키마 변경 없음(V46 없음, Be033 manifest 변경 없음). V45 `manual_snapshot` JSON에 `discardedMatchRules`
  `[{id, aptSeq, aptDong, deletedAt(ISO-8601 UTC 문자열)}]`를 넣고, `deleted_counts`에 `apartment_match_rule` 건수를 더한다.
  실행 응답 `deletions.apartment_match_rule`도 같다.
- 미리보기: 경고 `DELETED_MATCH_RULE_MOVED`(이관)를 `DELETED_MATCH_RULES_DISCARDED`로 바꿨다. 건수 = 지금 M을 가리키는 지운 규칙 +
  RULE_UPDATE 단계 수. 건수는 메시지와 `deletions.apartment_match_rule`에 나오며, `moves.apartment_match_rule`은 옮길 살아 있는 규칙 수
  (전체 − 지울 수, 0 미만이면 0)다. `TransferWarning`은 `{code, message}` 형식을 그대로 두었다(count 필드는 추가하지 않음, 구조화된 건수는
  `deletions` 맵).
- FK 확인: `apartment_match_rule.id`를 참조하는 FK 없음(V44 `rule_id`·`basis_rule_id`는 FK 없는 이력 값). 행 삭제는 안전하다.

## 변경 파일

- `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/transfer/ApartmentTransferRepository.java` — `deleteDeletedRules(apartmentId)`(DELETE … RETURNING, id순), record `DiscardedRule`
- `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/transfer/ApartmentTransferService.java` — finish에서 이전 전에 지운 규칙 삭제, 스냅샷 `discardedMatchRules`, 삭제 수 병합; 미리보기 `moves`/`deletions` 보정, 경고 교체(`discardedRuleCount`, `withDiscardedRules`), 클래스 Javadoc
- `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/transfer/dto/response/TransferWarning.java` — `DELETED_MATCH_RULE_MOVED` → `DELETED_MATCH_RULES_DISCARDED`
- `backend/src/main/java/com/ssafy/ssabangpalbang/apartment/admin/transfer/dto/response/ApartmentTransferPreviewResponse.java`, `ApartmentTransferResponse.java` — `deletions` Javadoc
- `backend/src/test/java/com/ssafy/ssabangpalbang/apartment/admin/transfer/ApartmentTransferServiceTest.java` — 첫 테스트에 삭제→이전 순서(InOrder), 응답 `deletions.apartment_match_rule`, 이력 스냅샷·deleted_counts JSON 검증; PARTIAL 테스트에 삭제 미호출 검증
- `backend/src/test/java/com/ssafy/ssabangpalbang/apartment/admin/transfer/AdminApartmentTransferPostgresTest.java` — **N1 재현 신규 테스트**
  `수동_단지를_가리키던_지운_규칙은_대상으로_옮기지_않고_지워_재수집에서_대상의_도로명_거래가_유지된다`: 지운 규칙 (Z,'',M) → 수집으로 T에 Z 거래 2건 ROAD_ADDRESS
  → 미리보기(경고 `DELETED_MATCH_RULES_DISCARDED`, `deletions.apartment_match_rule=1`, `moves.apartment_match_rule=0`) → 이관 → 규칙 행 없음,
  이력 `manual_snapshot.discardedMatchRules[0]`(id, aptSeq, aptDong '', deletedAt `2026-10-01T00:00:00Z`)·`deleted_counts.apartment_match_rule=1`
  → 같은 월 TransactionSyncJob → Z 거래 2건 T·ROAD_ADDRESS 유지, PENDING 결손 0. 기존 RULE_UPDATE 테스트에 "옛 지운 규칙도 지워짐"·`deletions.apartment_match_rule=1` 단언 추가.
- `docs/API.md` — 이관 미리보기 처리 기준 3, 응답 예시·`moves`/`deletions` 설명, 경고 표(`DELETED_MATCH_RULES_DISCARDED`), 실행 처리 기준 4, 실행 응답 예시·필드
- `docs/BATCH_INGEST.md` — 8.9 "수동 단지 삭제·이관" 3단계에 지운 규칙 삭제·이력·경고
- `docs/ERD.md` — V45 절 `manual_snapshot.discardedMatchRules`, `deleted_counts.apartment_match_rule`(JSON 키만, 스키마 불변)
- `docs/review/spec-admin-apartment-registry.md` — Spec Change Log 1줄 추가("2026-10-26 round1: N1 — …"). 옛 편차 줄(162행)은 이력이라 그대로 두고 새 줄에서 대신함을 적었다.

## 실행한 명령

- `cd backend && gradlew.bat compileJava compileTestJava` — 성공(출력 없음, exit 0). 두 번 실행.
- 테스트 미실행(지시). 나중에 돌릴 명령:
  - `./gradlew test --tests '*ApartmentTransferService*' --tests '*AdminApartmentTransferController*'`
  - `./gradlew postgresTest --tests '*AdminApartmentTransferPostgres*' --tests '*ApartmentMergeServicePostgres*'`

## 남은 이슈·참고

- 새 Postgres 테스트의 Z 거래는 도로명 `이관대상로 00001/00000` → T 주소 `서울특별시 강남구 이관대상로 1` 키와 같고 이름도 T와 같아 첫 수집에서
  ROAD_ADDRESS로 T에 붙는다고 가정했다(실행으로 확인 필요).
- 238 병합은 여전히 흡수 아파트의 지운 규칙을 대표로 옮긴다(04 "범위 밖", 지시대로 미변경).
- `ApartmentReferenceMover` Javadoc의 "지운 규칙도 옮긴다"는 병합 기준 설명이라 그대로 두었다(이관은 호출 전에 지운 규칙을 지움).
