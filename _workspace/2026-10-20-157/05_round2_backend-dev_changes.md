# 수정 라운드 2 — backend-dev 변경 (S15P31F104-157)

대상: 05_round2_input_review.md R1, R3~R6. R2(.gitignore)는 손대지 않음. 커밋하지 않음.

## 시작 시점 상태

다음 항목은 이번 라운드 시작 시 작업 트리에 이미 반영돼 있어 내용만 확인했다(이전 부분 작업분):

- `docs/API.md`: `git diff HEAD -- docs/API.md` 결과 없음(이미 HEAD와 동일). R1은 추가 조치 없음.
- V38: `fk_apartment_match_rule_created_by` 없음, `created_by BIGINT`, 상단 주석·컬럼 COMMENT에 "데모 리셋(TRUNCATE member CASCADE)…FK 없음, ingest_gap.resolved_by와 같은 방식" 있음.
- `Be033ErdV7ConstraintPostgresTest`: `apartment_match_rule(created_by)->member(id)` 없음, V32 3줄(R5) 있음.
- `BatchIngestSchemaPostgresTest.수동_매칭_규칙은_aptSeq와_동_조합당_1건이고_아파트_FK만_검증한다`: member FK 0개 확인,
  없는 member id 허용, member 삭제 후 created_by 유지까지 검증.

## 항목별 변경 파일

| ID | 파일 | 변경 |
| --- | --- | --- |
| R1 | `docs/API.md` | 변경 없음(이미 HEAD) |
| R3 | `docs/BATCH_INGEST.md` 3.1 | aptSeq 빈 값·길이 초과(apt_seq 20, apt_dong 30)면 저장 안 함 → `INVALID_FIELD` 결손 + `RAW:` gap_key. 이유(빈 aptSeq면 다른 단지 거래가 같은 키로 덮어씀, `apartment_match_rule.apt_seq` NOT NULL) |
| R3 | `docs/BATCH_INGEST.md` 3.3 | 표 아래에 실거래 "키를 계산할 수 없을 때" 목록(계약일, 빈 aptSeq, aptSeq·aptDong·dedup_key 길이 초과) = `INVALID_FIELD`, `RAW:` 키 68자라 gap_key 200 이내 |
| R3 | `docs/BATCH_INGEST.md` 4절 표 | `INVALID_FIELD` 설명에 aptSeq 빈 값, aptSeq 20자·aptDong 30자 초과 추가 |
| R4 | `backend/src/main/java/com/ssafy/ssabangpalbang/demoseed/DemoSeedResetService.java` | `PRESERVED_TABLES`에 `apartment_ingest_task`, `transaction_ingest_task`, `ingest_gap`, `apartment_match_rule` 추가. 클래스 javadoc 보존 대상 문장 갱신(created_by FK 없음, batch_*는 비워져도 시퀀스가 초기화되지 않아 보존 안 함) |
| R4 | `docs/ERD.md` | mermaid에서 `MEMBER` 관계·엔티티 제거, `created_by` 속성 "member.id, FK 없음, NULL 허용". V38 제약 표에서 `fk_apartment_match_rule_created_by` 행 제거. FK 없는 이유와 데모 리셋 보존 테이블 설명 단락 추가 |
| R4 | `docs/BATCH_INGEST.md` 1절 | 표 `apartment_match_rule` 행에 created_by FK 없음 표기, 이유·데모 리셋 보존 단락 추가 |
| R5 | `Be033ErdV7ConstraintPostgresTest.java` | 변경 없음(이미 반영). postgresTest에서 3/3 통과 확인 |
| R6 | `V38__add_batch_ingest_schema.sql` 199행 | `ingest_gap.reason_code` COMMENT에서 `APARTMENT_NOT_REGISTERED` 제거. `APARTMENT_NOT_FOUND(K-apt 미등록 단지 포함 미매칭)`, `AMBIGUOUS_MATCH(후보 여럿, 확정 불가)` |
| R6 | `docs/BATCH_INGEST.md` 4절 | "판정 기준은 160에서" 문구 삭제, 미매칭 사유 2종 문구로 교체. 표에서 `APARTMENT_NOT_REGISTERED` 행 삭제, `APARTMENT_NOT_FOUND`·`AMBIGUOUS_MATCH` 의미 수정. 표 아래에 "K-apt 미등록 단지는 207 관리자 화면에서 수동 등록(`MANUAL-{aptSeq}` 예) 후 `apartment_match_rule`로 연결" 한 줄 |

DemoSeedResetService 전용 테스트는 없음(`backend/src/test`에 참조 0건) → 보존 목록 검증 테스트 갱신 대상 없음.

## R6 확인

- `grep -rn APARTMENT_NOT_REGISTERED backend docs | grep -v docs/review`: 소스 기준 0건.
  남은 1건은 `backend/build/resources/main/db/migration/V38…sql`(빌드 산출물). 다음 `processResources` 때 갱신되며 Git 대상 아님.
- 매칭률 82.5% 인용: 담당 경로(backend/src, docs/API.md, ERD.md, BATCH_INGEST.md)에 없음.
  references/batch-ingest.md(orchestrator 담당)에는 이미 "강남구 2026-06 표본 기준"이 붙어 있음.

## 테스트 (Docker 29.6.1)

| 명령 | 결과 |
| --- | --- |
| `./gradlew test` | BUILD FAILED. 2258 tests, 실패 1, skipped 37. 실패: `apartment.dataload.client.AptListClientTest.returnsEmptyListOnServiceKeyError` (`ExternalApiException` at AptListClientTest.java:66) |
| `./gradlew postgresTest` | BUILD SUCCESSFUL. 38 클래스, 147 tests, 실패 0, 에러 0. BatchIngestSchemaPostgresTest 11/11, Be033ErdV7ConstraintPostgresTest 3/3 |

H2 실패 1건은 157 변경과 무관하다. 작업 중 `apartment/dataload/` 아래에 내가 만들지 않은 미커밋 변경이 생겼다
(`AptListClient.java`, `AptTradeClient.java`, `AptBasisInfoClient.java`, `KakaoGeocodingClient.java`,
`ApartmentDataLoadService.java`, `DataLoadClientConfig.java`, `DataLoadProperties.java` 수정, `client/ExternalApiException.java` 신규).
병렬 작업(아마 158 `spec-apartment-sync-job`)으로 보인다. 실패한 테스트 파일은 HEAD 그대로이고 클라이언트가 예외를 던지도록 바뀐 상태라
그 작업에서 테스트를 맞춰야 한다. 해당 파일은 건드리지 않았다. 이 변경이 같은 작업 트리에 있으므로 157 커밋에 섞이지 않게 주의가 필요하다.

## 스펙과 다르게 하거나 스펙에 없던 점

- BATCH_INGEST.md 1절에 created_by FK 없음 단락을 새로 넣었다(기존 문서에는 created_by FK 기술이 없어 "동기화"할 문장이 없었음).
- ERD.md에 데모 리셋 보존 테이블 설명을 덧붙였다(R4 PRESERVED_TABLES 변경의 문서화).
- INVALID_FIELD 길이 초과 범위에 `dedup_key` 200자 초과(기존)와 aptSeq·aptDong 초과(신규)를 함께 적었다.
- 스펙 사본(`docs/review/spec-batch-ingest-schema.md`)과 references/batch-ingest.md는 수정하지 않았다(orchestrator 담당).

## 다른 레이어·오케스트레이터 요청

- 스펙 사본의 created_by FK·`APARTMENT_NOT_REGISTERED`·aptSeq 빈 값 규칙 동기화(orchestrator).
- `apartment/dataload/*` 병렬 변경 소유 작업에 `AptListClientTest` 실패 전달.
