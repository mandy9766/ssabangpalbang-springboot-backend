# 05 round0 backend-dev changes — S15P31F104-147 추가 작업

요청: `Be033ErdV7ConstraintPostgresTest` 매니페스트에 221의 V88 테이블(`residence_evidence_file`, `residence_evidence_access_log`)을 넣는다. V83 `field_photo_draft*`는 236 몫이라 건드리지 않는다. develop의 V88 중복 파일과 147의 V90은 그대로 둔다. 커밋 안 함.

## 변경 파일

`backend/src/test/java/com/ssafy/ssabangpalbang/quality/Be033ErdV7ConstraintPostgresTest.java` 하나만 바꿨다(+41/-7, 기존 항목 형식 그대로, `// V88 residence_evidence(221)` 주석 아래).

| 매니페스트 | 추가 항목 (`V88__create_residence_evidence_file.sql` 기준) |
|---|---|
| `EXPECTED_FOREIGN_KEYS` | `residence_evidence_file(member_id)->member(id)`, `residence_evidence_access_log(admin_account_id)->admin_account(id)`. `access_log.evidence_file_id`는 SQL에 FK가 없어서 넣지 않았다 |
| `EXPECTED_UNIQUES` | `residence_evidence_file(upload_key)`, `residence_evidence_file(object_key)` |
| `EXPECTED_CHECKS` + `EXPECTED_CHECK_FRAGMENTS` | `ck_residence_evidence_file_status`(pending·stored·destroyed), `_size`(`size_bytes > 0`), `_stored_key`(status `<>` stored, `object_key is not null`), `_destroyed`(status destroyed, `destroyed_at is not null`), `_reason`(`destroy_reason is null`, 사유 4종), `ck_residence_evidence_access_log_action`(evidence_viewed·evidence_view_denied) |
| `EXPECTED_INDEXES` + `EXPECTED_INDEX_DEFINITIONS` | `idx_residence_evidence_file_destroy_due`(destroy_after, 조건 `destroyed_at is null`), `idx_residence_evidence_file_member`(member_id), `idx_residence_evidence_access_log_file`(evidence_file_id, created_at), `_admin`(admin_account_id, created_at), `_created`(created_at) |
| 147 관련(1건) | `content_report.ck_content_report_target_type` 조각에 `'message'`를 더함. V90 CHECK 교체를 확인한다(`chat_message`와 구분하려고 따옴표 포함) |

`field_photo_draft*`, `field_record.source_photo_draft_id`·`ck_field_record_photo_draft_source`(V83)는 넣지 않았다.

## 검증

- `./gradlew postgresTest --tests "*Be033ErdV7ConstraintPostgresTest"`(Docker) — 5개 중 4 통과, 1 실패(`현재_운영_스키마의_FK_UNIQUE_CHECK_정의가_확정_매니페스트와_일치한다`).
  - 남은 차이는 **V83 `field_photo_draft*` 항목뿐이다**(FK 6, UNIQUE 3, CHECK 6). `residence_evidence*` 항목은 차이 목록에 없다. 236(박진우) 몫이라 그대로 뒀다.
  - 인덱스 테스트(`현재_운영_스키마의_명시적_인덱스_정의와_HOT_VIEW를_검증한다`)는 V88 인덱스 5개를 포함해 통과.
- 위 실패 테스트는 soft assertion이 먼저 실패해서 뒤쪽 CHECK 조각 비교까지 가지 않는다. 그래서 새 CHECK 조각(V88 6개, `'message'`)은 따로 확인했다. 로컬에서만 실제 목록에서 `photo_draft`를 거르도록 임시로 바꿔 돌렸더니 5/5 통과했다. 그 뒤 파일을 원래대로 돌렸고, diff에 임시 필터가 없는 것도 확인했다.
- develop V88 중복: 이 브랜치는 base f9f4137이라 `V88__add_chatbot_generation_trace.sql`이 없다. 그래서 로컬 Postgres 테스트는 중복 때문에 막히지 않았다. `git fetch` 기준 `origin/develop`에는 여전히 V88 두 개와 V89(236)가 있다. 이 브랜치를 develop에 맞추면 120 쪽 파일이 V91로 바뀔 때까지 Flyway가 기동하지 못한다.
- V90(147)은 바꾸지 않았다.

## 다른 레이어·다른 이슈 요청

- 236(박진우): 같은 매니페스트에 V83 `field_photo_draft*` 항목(위 목록)을 넣어야 이 테스트가 통과한다.
- 120(박효정): develop의 `V88__add_chatbot_generation_trace.sql`을 V91로 재번호(코디네이터가 요청함). 147의 V90과 겹치지 않는다.
