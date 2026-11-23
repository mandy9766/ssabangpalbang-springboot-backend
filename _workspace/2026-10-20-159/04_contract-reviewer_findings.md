# 계약·스펙 검토 (S15P31F104-159) — contract-reviewer 보고 요약 (오케스트레이터가 저장)

BLOCKER 0 / MAJOR 0 / MINOR 8. 매칭 순서·후보 좁히기·부분일치 길이 조건·정규화 단계·스냅샷 불변성·쿼리 2회·matcher_version·MatchMethod 값·비밀값 없음·APARTMENT_NOT_REGISTERED 미사용 모두 확인. AC: 평가 픽스처 기반 AC만 확인불가(키 승인 대기, 정상 이월).

## MINOR
- m1 (스펙 결함) 매트릭스 "부분일치 단일" 예시(역삼동, 개나리푸르지오↔역삼개나리푸르지오)는 정규화 8단계 때문에 NAME으로 먼저 매칭됨. 구현은 frozen 규칙 준수, 테스트는 도곡동으로 대체. Change Log 기록·예시 교체 필요.
- m2 (사용자 확인) INVALID_FIELD 검사가 수동 규칙보다 먼저(ApartmentMatcher.java:35-43). umdCd가 없고 수동 규칙이 있는 거래가 영구 INVALID_FIELD. (a) 현행 유지 기록 또는 (b) 수동 규칙 → 필드 검증 → 2~4단계.
- m3 (사용자 확인) 158의 ApartmentGapReason이 있는데 GapReasonCode 신설 — Ask First 문구에 걸릴 수 있음. INVALID_FIELD가 두 enum에 중복, 범용 이름이 실거래 전용. 이름(TransactionGapReason 등)·통합 여부 결정.
- m4 ApartmentNameKey의 \s·\d·trim()이 ASCII 기준(원본 .NET은 유니코드). 전각 공백·NBSP가 남아 NAME 매칭 실패 가능. UNICODE_CHARACTER_CLASS + strip().
- m5 AMBIGUOUS candidateIds가 좁히기 전 목록의 앞 5개라 이름 같은 후보가 빠질 수 있음(ApartmentMatcher.java:121-126).
- m6 성능 테스트(10초 상한)가 Dockerfile의 `gradlew clean test bootJar`에서도 실행돼 느린 빌드 환경에서 배포 이미지 빌드 실패 위험. 워밍업 또는 상한 완화.
- m7 스펙 Change Log 비어 있음(결정 2·3·9), Verification의 -DincludeTags 명령이 동작 안 함(matchingEvalTest 태스크로), 스킬 문서 batch-ingest.md:46 오래된 안내.
- m8 앞뒤 공백만 다른 수동 규칙 2개가 있으면 스냅샷 생성이 IllegalStateException으로 Job 전체 실패(ApartmentMatchSnapshot.java:70-84). 207 저장 시 trim 강제 + CHECK 또는 160에서 충돌 규칙 제외 결정.

## 범위 밖
- RoadAddressKey.fromFullAddress가 "삼성로 51길 37"을 삼성로|51|0으로 파싱 → 오매칭 가능(기존 코드, 픽스처 수집 후 확인).
- (158) ApartmentGapReason.INVALID_FIELD가 V38 reason_code COMMENT와 BATCH_INGEST 4절 APARTMENT 표에 없음.
