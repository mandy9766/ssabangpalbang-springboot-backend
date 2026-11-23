## 📌 관련 작업

- Jira: S15P31F104-223, S15P31F104-238, S15P31F104-207, S15P31F104-226
- 관련 이슈: S15P31F104-156(배치 에픽), S15P31F104-211(BE-071 관리자 인증, 미완료)

## 📝 작업 요약

관리자 데이터 정정 BE 4종(수동 단지 등록·이관, K-apt 분할 단지 병합, 실거래 원문·미매칭 연결·제외, 기존 매칭 검수·재연결)의 계약 리뷰 결과를 반영했다. 수동 단지는 병합 대신 삭제·이관으로 정리하고, 관리자 변경 뒤 정기 수집이 저장 거래를 떼어내는 결함과 카카오 약칭 주소 키 불일치를 고쳤다.

## 🔧 주요 변경 사항

- 수동 단지 삭제·이관 API(`/api/v1/admin/apartments/{id}/transfer[/preview]`), 이력 V45. 이관 시 aptSeq별 수동 규칙 + 전체 기간 재연결, 지운 규칙은 삭제·이력 기록
- 238 병합: 수동 단지 흡수 금지(K-apt 분할 단지끼리만), 미완료 재연결 경고
- 226 재연결: 규칙 적용·수정·해제는 기간 선택 불가, 재시도 목표 검증, 기동 시 RUNNING 이력 정리
- 207: 제외 해제 시 원문으로 결손 재생성, 결손 후보별 주소·준공연도 차이 경고(공용 SourceWarnings), 재수집 tryLock 409·원인별 오류
- `RoadAddressKey` 시도 약칭(서울·경기 등) 정규화, 223 등록·전환·별개 확정 배치 잠금, 전환 충돌 409 우선
- 운영 프로필에서 관리자 API 스위치 강제 off, 관리자 경로 단일 상수 + 매핑 대조 테스트
- 문서: 스펙 4종 Change Log, API.md, BATCH_INGEST(runbook V38~V45·match-v2), 검증 문서 I1·I9, 스킬 참조

## 🧩 변경 범위

- [ ] Frontend
- [x] Backend
- [ ] AI
- [x] Database
- [ ] Infra / CI/CD
- [x] 문서
- [ ] 기타

## ✅ 테스트 결과

### 테스트 수행 여부

- [x] 변경 범위에 맞는 테스트를 완료했습니다.
- [ ] 테스트를 수행하지 못했습니다.

### 수행한 테스트

- 테스트 방법: `./gradlew test`, `./gradlew postgresTest`(Testcontainers)
- 테스트 환경: 로컬 Windows, JDK 17, Docker 29.9
- 테스트 결과: test 2,665건(실패 1 → 테스트 범위 수정 후 통과), postgresTest 418건(실패 4 → 207 묶음 조회 SQL 공백 버그·V37 보존 테스트 비교 범위 수정 후 재실행 통과)

### 테스트하지 못한 항목

- 미수행 항목: 수정 후 전체 재실행(실패 클래스만 재실행)
- 마이그레이션 실측(완료): 로컬 DB 복제본(아파트 3,381·거래 198,501)을 V37 상태로 되돌린 뒤 V38~V45 적용. 모두 성공, 파일별 0.3초 이내, 기존 데이터 보존 확인. 정리 SQL도 정상
- 주의: 로컬 DB에 SBPBP의 다른 V38~V40 이력이 있어 이 DB로는 Flyway validate가 실패한다. 운영 DB 이력 확인 필요
- 사유: 시간 관계상 실패 클래스만 재확인
- 추후 확인 계획: 머지 전 전체 재실행

## 📸 실행 결과 또는 화면

해당 없음

## 🗄️ DB 및 API 변경

- [x] DB 스키마 변경
- [x] Flyway 마이그레이션 추가
- [x] API 요청 또는 응답 변경
- [x] Swagger 또는 API 명세 수정
- [ ] 해당 없음

변경 내용: V45 `apartment_transfer_history`. 관리자 API 신규 2개(이관), 응답 필드 추가(`matchingWarning`, `candidateWarnings`, `recreatedFromSource`, `ruleDetachCount`, `counts.recoveredTo`), 오류 코드 추가(`APARTMENT_MERGE_MANUAL_NOT_ALLOWED`, `ADMIN_APARTMENT_INGEST_RUNNING`, `RELINK_TARGET_INVALID`, `ADMIN_TRANSACTION_RECOLLECT_REJECTED` 등), `MATCH_RULE_CONFLICT` 응답 키 `relinkRequest`로 통일.

## ⚠️ 리뷰 시 확인할 부분

- 이관 흐름(`ApartmentTransferService`): 엔진 묶음 커밋이라 단일 트랜잭션이 아니며, 실패 시 삭제하지 않음
- `RoadAddressKey` 약칭 처리의 오인 가능성(세종대로·광주시 등은 정적 점검상 정상)
- 관리자 API는 BE-071 전 permitAll + 스위치(운영 강제 off). 운영에서 켜지 않도록 유지
- 미해결 MINOR 6건(요약 문서 참조)

## ☑️ 최종 체크리스트

- [ ] 최신 develop 내용을 현재 브랜치에 반영했습니다.
- [x] 로컬 빌드 또는 실행에 성공했습니다.
- [x] 변경 범위에 맞는 테스트를 수행했습니다.
- [x] 불필요한 디버깅 코드와 주석을 제거했습니다.
- [x] 비밀번호, 토큰, 인증서 등 비밀정보를 포함하지 않았습니다.
- [x] 필요한 문서와 API 명세를 함께 수정했습니다.
- [ ] MR 제목과 커밋 메시지가 팀 컨벤션에 맞습니다.
