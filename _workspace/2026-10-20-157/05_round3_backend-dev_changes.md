# S15P31F104-157 수정 라운드 3 — backend-dev 변경 내역

입력: `05_round3_input_review.md`(rm1, rm2만 backend-dev 담당). 지적 항목만 고쳤다. 커밋하지 않았다.
같은 작업 트리를 쓰는 160 후속 세션 때문에 `docs/BATCH_INGEST.md`·`docs/API.md`·`docs/deferred-work.md`는 건드리지 않았다.

## 변경 파일

| 파일 | 내용 |
| --- | --- |
| `backend/src/main/resources/db/migration/V38__add_batch_ingest_schema.sql` | (rm1) `apartment_transaction.dedup_key` COMMENT(38행) 문구를 "aptSeq·계약일은 필수다: 계약일이 없거나, aptSeq가 비었거나 20자를 넘으면(aptDong 30자 초과 포함) 거래를 저장하지 않고 INVALID_FIELD 결손으로 남긴다(gap_key는 RAW: 키)."로 바꿨다. V38은 아직 배포되지 않아(git 미추적) 직접 고쳤다. COMMENT만 바뀌었고 DDL·제약은 그대로라 Be033 매니페스트는 손대지 않았다 |
| `docs/ERD.md` | (rm2) `apartment_match_rule.created_by`에 FK가 없는 이유를 설명하는 문단에 한 문장 추가: 데모 리셋은 `member`를 `RESTART IDENTITY`로 비우므로, 리셋 후 보존된 `created_by`와 `resolved_by`의 `ADMIN:n`이 재시딩된 다른 회원을 가리킬 수 있다(데모 환경 한정, 이 값을 신뢰하지 않는다) |

## 근거 확인

- 길이 한도: V38 `apt_seq VARCHAR(20)`, `apt_dong VARCHAR(30)`, `TradeNormalizer.MAX_APT_SEQ_LENGTH=20`, `MAX_APT_DONG_LENGTH=30`.
  `docs/BATCH_INGEST.md` 3.3("계산할 수 없을 때" → `RAW:` 키 + `INVALID_FIELD`)과 같은 내용이다.
- 리셋 방식: `DemoSeedResetService`가 `TRUNCATE TABLE ... RESTART IDENTITY CASCADE`를 실행한다(90행).
- COMMENT 문구를 검사하는 테스트는 없다(`col_description` 등 검색 결과 0건).

## 테스트

**테스트 미실행(1단계 제약: Gradle 실행 금지).** COMMENT 문자열과 문서만 바뀌어 동작 변화는 없다. 2단계에서
`postgresTest`(Flyway V38 적용 포함)로 SQL 문법만 확인하면 된다. 문자열 안에 작은따옴표를 넣지 않았다.

## 2단계 요청

- 없음. 참고: 현재 작업 트리의 `docs/BATCH_INGEST.md` 1절(19~22행)에는 "데모 리셋은 member id를 1부터 다시 매기므로
  보존된 `created_by`·`resolved_by='ADMIN:{id}'`가 리셋 후 다른 …" 문장이 이미 있다(160 세션 또는 이전 라운드 반영으로 보임).
  ERD.md 문구와 뜻이 같으므로 추가 작업은 필요 없다. 커밋 분리 때 그 문장이 157 변경에 들어가는지만 확인하면 된다.
