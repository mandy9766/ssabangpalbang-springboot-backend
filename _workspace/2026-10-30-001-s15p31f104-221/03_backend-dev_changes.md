# 03 backend-dev changes — S15P31F104-221 (INF-007)

기준: `docs/review/spec-s15p31f104-221.md`(approved) + 확정 결정. **Q6 반영: `admin_audit_log`는 손대지 않고
`residence_evidence_access_log`를 V88에서 CREATE만 했다.** Contracts B-3의 admin_audit_log 부분, B-1·B4의 "감사 기록"은
모두 이 새 테이블로 읽었다. 커밋·푸시는 하지 않았다.

## 변경 파일

### A (관리자 웹 정적 배포 기반)
| 경로 | 설명 |
|---|---|
| `backend/src/test/java/com/ssafy/ssabangpalbang/admin/config/AdminSecurityPolicyTest.java` | A5 테스트 `XSRF_쿠키는_관리자_웹_경로에서_읽히도록_Path가_루트이고_Secure_Strict다` 추가(운영 코드 변경 없음) |

### B (증빙 저장·파기 기반, 운영 비활성)
| 경로 | 설명 |
|---|---|
| `backend/src/main/resources/db/migration/V88__create_residence_evidence_file.sql` | 신규. `residence_evidence_file` + `residence_evidence_access_log` CREATE TABLE/INDEX/COMMENT만 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/residenceevidence/config/ResidenceEvidenceProperties.java` | 신규. `ssabangpalbang.residence-evidence.*` 레코드, B-17 검증(값 없이 키 이름만 메시지) |
| `.../residenceevidence/config/ResidenceEvidenceConfiguration.java` | 신규. `enabled=true`일 때만 `residenceEvidenceGatewayRestClient`(전용 Bearer 토큰). 미디어 토큰과 같으면 기동 실패 |
| `.../residenceevidence/gateway/ResidenceEvidenceStorage.java` | 신규. prepareUpload/verify/viewUrl/delete 포트, 레코드 toString 값 가림 |
| `.../residenceevidence/gateway/GatewayResidenceEvidenceStorage.java` | 신규. purpose `RESIDENCE_EVIDENCE`, 키 접두 `residence-evidence/`, 응답 계약 검증(B-9), delete 404=없음. 바이트 read/store 없음 |
| `.../residenceevidence/domain/ResidenceEvidenceFile.java`, `ResidenceEvidenceStatus.java`, `DestroyReason.java` | 신규. 엔티티(파기 시각은 min으로만 당김), 상태·사유 enum |
| `.../residenceevidence/domain/ResidenceEvidenceAccessLog.java`, `ResidenceEvidenceAccessAction.java` | 신규. 열람 기록 엔티티(IP 45자 초과는 잘라 기록 실패 방지), `EVIDENCE_VIEWED`/`EVIDENCE_VIEW_DENIED` |
| `.../residenceevidence/repository/ResidenceEvidenceFileRepository.java` | 신규. `findByIdForUpdate`, 파기 대상 ID 조회, `FOR UPDATE SKIP LOCKED` 단건 잠금 |
| `.../residenceevidence/repository/ResidenceEvidenceAccessLogRepository.java` | 신규 |
| `.../residenceevidence/service/ResidenceEvidenceFileService.java` | 신규. 218용 `reserveUpload`/`confirmUpload`/`scheduleRetention`/`destroySoon` + `UploadGrant`(toString 가림). 게이트웨이 호출은 트랜잭션 밖 |
| `.../residenceevidence/service/ResidenceEvidenceViewService.java` | 신규. 스위치 → allowlist(거부 기록 후 403) → 행 상태 → 게이트웨이 → 열람 기록 → 응답 |
| `.../residenceevidence/service/ResidenceEvidenceAuditRecorder.java` | 신규. `REQUIRES_NEW`로 열람/거부 기록 커밋 |
| `.../residenceevidence/service/ResidenceEvidenceDestructionService.java` | 신규. 행마다 SKIP LOCKED 잠금 → 업로드 키·최종 키 delete → `DESTROYED`. 실패 행은 남겨 재시도 |
| `.../residenceevidence/service/ResidenceEvidenceDestructionScheduler.java` | 신규. `enabled`·`destruction.enabled` 둘 다 true일 때만 bean. initialDelay=fixedDelay=poll-interval(10m) |
| `.../residenceevidence/controller/AdminResidenceEvidenceController.java` | 신규. `POST /api/v1/admin/review/residence-evidence-files/{fileId}/view-url`, `Cache-Control: no-store` |
| `.../residenceevidence/code/ResidenceEvidenceSuccessCode.java` | 신규. `RESIDENCE_EVIDENCE_VIEW_URL_ISSUED` |
| `.../residenceevidence/dto/response/ResidenceEvidenceViewUrlResponse.java` | 신규. `{fileId, viewUrl, expiresAt}`, toString에서 URL 가림 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/global/error/ErrorCode.java` | `RESIDENCE_EVIDENCE_FILE_INVALID`(400), `_REVIEWER_REQUIRED`(403), `_NOT_FOUND`(404), `_UPLOAD_EXPIRED`(409), `_UNAVAILABLE`(503) |
| `backend/src/main/java/com/ssafy/ssabangpalbang/member/repository/MemberDataPurgeRepository.java` | `deletePersonalData` 끝에 `markResidenceEvidenceForDestruction` UPDATE 1문(B-15) |
| `backend/src/main/resources/application.yaml` | `ssabangpalbang.residence-evidence` 블록(B-2 그대로, 기본 false). `application-prod.yaml`·Compose 미변경 |
| `docs/API.md` | 요약표 1행 + "관리자 거주 증빙 열람 URL 발급 (INF-007 / S15P31F104-221)" 절(관리자 로그아웃 절 뒤) |
| 테스트 신규 `backend/src/test/java/com/ssafy/ssabangpalbang/residenceevidence/` | `ResidenceEvidencePropertiesTest`, `GatewayResidenceEvidenceStorageTest`, `AdminResidenceEvidenceHttpTest`, `AdminResidenceEvidenceDisabledHttpTest`, `ResidenceEvidencePostgresTest` |
| `backend/src/test/java/com/ssafy/ssabangpalbang/member/service/MemberWithdrawalPostgresTest.java` | `탈퇴_파기는_거주_증빙_파기를_예약한다` 추가, setUp에 `residence_evidence_file` 정리 추가 |

## Task별 완료 여부
| Task | 상태 | 근거 |
|---|---|---|
| A5 | 완료 | AdminSecurityPolicyTest 10/10. `Path=/`, `Secure`, HttpOnly 없음은 Set-Cookie 문자열, `SameSite=Strict`는 Cookie 속성으로 확인(아래 결정 1) |
| B1 | 완료(Q6 변경 반영) | flyway gate classify `[]`. V87 DB → V88 적용·기존 admin_audit_log 행 보존·CHECK 불변 확인, 빈 DB(V1~V88)는 SpringBootTest 컨텍스트 Flyway로 확인 |
| B2 | 완료 | B-17 4종 기동 실패(값 미포함), 기본 꺼짐·bean 없음, 전용 purpose·토큰, B-9 6종, verify 키 규칙, delete 404, toString 가림 |
| B3 | 완료 | B-11~B-14, scheduleRetention 두 번→이른 값, DESTROYED 불변, 타 회원 404, 예약 만료 409. 라운드1: PENDING에서 scheduleRetention은 `IllegalStateException`(05 참조) |
| B4 | 완료 | B-1~B-9 HTTP(코드·기록 행 수), 거부 기록이 바깥 트랜잭션 롤백에도 커밋됨(Postgres), 게이트웨이 실패 시 VIEWED 0행, 기록 저장 실패 시 500·URL 미반환 |
| B5 | 완료 | 3행 중 1행 delete 실패 → 2 DESTROYED·1 유지 → 다음 실행 DESTROYED, 버려진 PENDING 정리, SKIP LOCKED, 로그에 `https://`·`residence-evidence/` 없음, 탈퇴 파기 예약 |
| B6 | 완료 | `AdminResidenceEvidenceHttpTest#회원_미디어_API는_증빙_용도를_받지_않는다`(400, MediaService 미호출, FileUsage 4개) |

## 실행한 테스트
| 명령 (`cd backend`) | 결과 |
|---|---|
| `./gradlew test --tests '*AdminSecurityPolicyTest'` | 10 tests, 0 failures |
| `./gradlew test --tests '*ResidenceEvidencePropertiesTest' --tests '*GatewayResidenceEvidenceStorageTest'` | 10 + 9 tests, 0 failures (Properties 10번째: main `application.yaml`을 직접 올려 빈 env 기본값으로 기동·bean 없음 확인 — 테스트 클래스패스 yaml이 main을 가리기 때문) |
| `./gradlew test --tests '*AdminResidenceEvidence*'` | 11 + 1 tests, 0 failures |
| `./gradlew postgresTest --tests '*ResidenceEvidencePostgresTest'` (Docker 실행 중) | 7 tests, 0 failures |
| `./gradlew postgresTest --tests '*MemberWithdrawalPostgresTest'` | 15 tests(기존 14 + 신규 1), 0 failures |
| `./gradlew compileJava compileTestJava` | 성공 |
| `python -I -c "...flyway_history_gate as g; print(g.classify(open('backend/src/main/resources/db/migration/V88__create_residence_evidence_file.sql').read()))"` | `[]` |
| `./gradlew test` (전체, 11분 55초) | BUILD SUCCESSFUL — 3736 tests, 0 failures, 0 errors, 37 skipped(신규·수정 테스트의 skip은 0). 이 실행 뒤 Properties 테스트 1건만 추가했고 단독 실행 통과 |

`git ls-tree origin/develop`(로컬 ref 8871820) 최고 버전 V87 확인. 병합 직전 재확인 필요.

## 스펙과 다르게 한 결정
1. **A5 SameSite 확인 방식**: MockMvc의 Set-Cookie 문자열은 `CookieCsrfTokenRepository`가 Cookie 속성으로 싣는 `SameSite`를 그리지 않는다(Tomcat은 그림). 그래서 `Path=/`·`Secure`·HttpOnly 없음은 헤더 문자열로, `SameSite=Strict`는 `Cookie#getAttribute("SameSite")`로 확인했다. 쿠키 경로는 스펙 기대(`Path=/`)와 같으므로 "멈추고 묻기" 조건이 아니다. 운영 코드 변경 없음.
2. **Q6**: `AdminAuditAction`에 값을 추가하지 않았고 `AdminAuditLog`도 쓰지 않는다. 열람 기록은 `ResidenceEvidenceAccessLog`(별도 엔티티·테이블). `evidence_file_id`는 FK 없음(allowlist 거부는 행 확인 전에 기록하므로 없는 ID일 수 있음). `admin_account_id`는 NOT NULL + FK.
3. **"증빙 bean 없음"의 범위**: 기능이 꺼지면 전용 RestClient와 파기 스케줄러 bean이 없다. 어댑터·서비스·컨트롤러 bean은 있고 모두 닫힌 채로 503을 낸다(BM 사진 선례와 같은 방식, B-1 "view-url 503"을 위해 컨트롤러가 있어야 함).
4. **파기 사유 규칙**: 파기 시각은 `min(기존, 새 값)`이고, 사유는 그 시각을 더 이르게 만든 트리거로 바꾼다. 탈퇴 SQL도 같은 규칙(`destroy_after`가 없거나 지금보다 늦을 때만 `MEMBER_PURGED`, 이미 더 이른 예약이 있으면 시각·사유 유지). 스펙 "사유 없으면 MEMBER_PURGED"를 포함한다.
   - **확정 규칙(라운드1 m3, 실제 코드)**: 탈퇴 파기는 미파기 행마다 `destroy_after = LEAST(COALESCE(destroy_after, now), now)`, `destroy_reason = (destroy_after IS NULL OR destroy_after > now) ? MEMBER_PURGED : 기존 사유` — 즉 "더 이른 시각으로 당길 때만 MEMBER_PURGED, 이미 now 이전 예약이면 시각·사유 유지"(`MemberDataPurgeRepository#markResidenceEvidenceForDestruction`).
5. **업로드 확인과 파기 예약**: `confirmUpload`는 `UPLOAD_ABANDONED` 예약만 지운다. 취소·탈퇴 예약은 STORED가 돼도 남는다. DESTROYED 행 확인은 404, 파기 시각 지난 PENDING 확인도 404(업로드 만료가 먼저면 409).
6. **파기 작업 잠금**: 행 잠금(`FOR UPDATE SKIP LOCKED`)을 게이트웨이 delete가 끝날 때까지 쥔다(행당 짧은 트랜잭션, 배치 최대 100). 리스 컬럼을 추가하지 않으려는 선택이다.
7. **스케줄러 첫 실행**: `initialDelay`도 poll-interval(10m)로 둬서 기동 직후 바로 돌지 않는다.
8. **업로드 URL 만료 상한**: 게이트웨이 계약(B-4) `expiresAt <= now + 15m`를 `upload-url-max-ttl`로 검증한다. upload 요청 헤더 허용 목록은 B-4 그대로(`Content-Type`, `Content-MD5`, `x-amz-checksum-*`, `x-amz-server-side-encryption*`).
9. `storage-hosts`는 호스트 이름만 받는다(스킴·경로·포트가 섞이면 기동 실패, 값 미출력).

## 다른 레이어 요청
- **docs (ERD/인벤토리 담당)**: `docs/ERD.md`에 `residence_evidence_file`, `residence_evidence_access_log` 추가. `DATA_RETENTION_INVENTORY.md` 근거 위치: 탈퇴 연결 `MemberDataPurgeRepository.java`의 `markResidenceEvidenceForDestruction`, 파기 `ResidenceEvidenceDestructionService`/`ResidenceEvidenceDestructionScheduler`, 플래그 `ssabangpalbang.residence-evidence.enabled`·`.destruction.enabled`(env `SSABANGPALBANG_RESIDENCE_EVIDENCE_ENABLED`, `SSABANGPALBANG_RESIDENCE_EVIDENCE_DESTRUCTION_ENABLED`). 열람 기록 1년 보관 대상은 `admin_audit_log`가 아니라 `residence_evidence_access_log`다(D6 문구 수정 필요, 점검 대상이 둘로 나뉨).
- **infra (B7 retentioncheck)**: `EVIDENCE_VIEWS_LAST_31D`는 `residence_evidence_access_log`(`action='EVIDENCE_VIEWED'`, `created_at >= now() - interval '31 days'`)에서 센다. `to_regclass` 가드도 두 테이블 모두.
- **infra (선택)**: `infra/scripts/sanitize-deploy-logs.sh`의 가림 목록에 `RESIDENCE_EVIDENCE_GATEWAY_TOKEN` 추가 검토. env 이름: `RESIDENCE_EVIDENCE_GATEWAY_BASE_URL`, `RESIDENCE_EVIDENCE_GATEWAY_TOKEN`, `RESIDENCE_EVIDENCE_STORAGE_HOSTS`, `SSABANGPALBANG_RESIDENCE_EVIDENCE_REVIEWER_ADMIN_IDS`.
- **contracts (B-4)**: 백엔드가 검증하는 응답 필드 — upload-url `{fileUsage, uploadKey|s3Key, uploadUrl, method=PUT, requiredHeaders, expectedSizeBytes, expiresAt}`, verify `{verified, fileUsage, s3Key(≠uploadKey), contentType, sizeBytes, etag(≤200자)}`, download-url `{fileUsage, s3Key, downloadUrl, expiresAt}`, delete `{fileUsage, s3Key, deleted=true}` 또는 404. 업로드 키도 `residence-evidence/` 접두여야 한다.
- **INF-007 복원 절(D9)**: 덤프 이후 파기된 행은 복원 DB에서 `destroyed_at` NULL로 돌아오고, 파기 작업이 delete 404를 없음으로 처리해 다시 `DESTROYED`로 만든다(구현 확인됨: `GatewayResidenceEvidenceStorage#delete`).

## 최종 V88 스키마 요약
- `residence_evidence_file`: Contracts B-3 표 그대로(id BIGSERIAL, member_id FK member, status PENDING/STORED/DESTROYED 기본 PENDING, upload_key UNIQUE NOT NULL, object_key UNIQUE, content_type, size_bytes>0, content_etag, upload_expires_at NOT NULL, destroy_after, destroy_reason 4종 CHECK, destroyed_at, created_at/updated_at). CHECK: status, size, STORED⇒object_key, DESTROYED⇔destroyed_at, reason. 인덱스: `idx_residence_evidence_file_destroy_due (destroy_after) WHERE destroyed_at IS NULL`, `idx_residence_evidence_file_member (member_id)`. 테이블·주요 컬럼 COMMENT.
- `residence_evidence_access_log`: id BIGSERIAL, admin_account_id BIGINT NOT NULL FK admin_account, login_id VARCHAR(50) NOT NULL, action VARCHAR(30) NOT NULL CHECK IN (`EVIDENCE_VIEWED`, `EVIDENCE_VIEW_DENIED`), evidence_file_id BIGINT NOT NULL(FK 없음), ip_address VARCHAR(45), created_at TIMESTAMPTZ NOT NULL DEFAULT now(). 인덱스: `(evidence_file_id, created_at)`, `(admin_account_id, created_at)`, `(created_at)`(1년 정리·월 점검용). COMMENT.
- DROP/ALTER/INSERT/UPDATE/DELETE 없음. gate classify `[]`.

## 남은 이슈
- 확인(`confirmUpload`) 중 게이트웨이 verify는 성공했는데 DB 반영 전에 앱이 죽으면 최종 객체가 DB에 없는 고아가 될 수 있다. 그 PENDING 행은 업로드 방치로 파기되지만 파기 작업은 업로드 키만 지운다. 저장소 prefix 대조(D9 Deferred)로 처리해야 한다.
- 기능을 켰다가 다시 끄면 파기 작업도 멈춘다(B-17은 켜진 상태에서만 파기 스위치를 강제). 운영에서 켠 뒤 끌 때 절차는 문서에 남겨야 한다.
- 열람 기록 1년 정리 작업은 Deferred(Q6, 2027-10 전).
- 실저장소 E2E(B-10 만료 URL 403)는 이 MR 범위 밖(운영 공개 조건).
