# 05 수정 라운드1 — infra·docs (S15P31F104-221, 2026-10-30)

근거: `04_contract-reviewer_findings.md` m2~m7, 백엔드 라운드1 확정(m1·m3). 지적 항목만 고쳤다. 커밋 없음.

## 항목별 처리

| 항목 | 처리 | 파일 |
| --- | --- | --- |
| m4 `/ws` 101 뒤 curl exit 28 | `req()`가 curl 종료 코드를 따로 받고, 실패여도 출력 코드가 `101`이면 유지(그 밖의 실패는 `000`). `/ws` 대기 시간 `ADMIN_WEB_SMOKE_WS_TIMEOUT`(기본 10초) 추가. 재현: nginx:stable curl 8.14.1에서 101 후 `-m 2` → `rc=28 code=[101]` | `infra/scripts/admin-web-smoke.sh` |
| m4 리허설 반영 | 스텁 Spring `/ws`를 perl 101 서버(연결 유지)로 프록시. 테스트 `code()`도 같은 규칙. 기존 경로 기대값 `ws=101`, smoke `WS_UPGRADE_CODE=101`·`WS_UPGRADE_UNCHANGED=PASS` 검사 추가 | `infra/nginx/tests/admin-web-nginx.test.sh` |
| m5 current=previous | 상태 출력(`print_links`: status·install·rollback 공통)에 `ADMIN_WEB_WARNING=CURRENT_EQUALS_PREVIOUS`. 추가로 rollback은 이 상태에서 `CURRENT_EQUALS_PREVIOUS`로 거부(바뀌는 것 없이 PASS를 내지 않게). 다음 install이 `previous`를 바로잡음. 테스트 15 추가 | `infra/nginx/install-admin-web.sh`, `infra/nginx/tests/install-admin-web.test.sh`, 문서 2절·3-5 |
| m6 첫 릴리즈 전 include | 3-3 앞에 `install-admin-web.sh status` 사전 단계(`ADMIN_WEB_CURRENT`가 `none`·`INVALID`가 아니고 경고 없음, 아니면 중단)와 이유(`try_files` 순환 500). 적용 블록 안에도 `current/admin/index.html` 없으면 `NO_ADMIN_WEB_RELEASE`로 아무것도 바꾸지 않고 종료 | `docs/ops/ADMIN_WEB_RELEASE.md` |
| m3 사유 문구 | 인벤토리 2-1 증빙 행·5-4 "탈퇴" 행: `destroy_after = LEAST(COALESCE(destroy_after, now), now)`, 기존 예약이 없거나 now보다 늦으면 시각을 당기고 `MEMBER_PURGED`, 더 이르면 시각·사유 유지. "30일"·"취소" 행도 "시각이 더 이르게 바뀔 때만 사유 변경"으로. 코드(`MemberDataPurgeRepository` 153·156행) 대조 | `docs/privacy/DATA_RETENTION_INVENTORY.md` |
| m1 계약 안내 | 계약에 "218이 지킬 호출 순서" 절: 보존 확정(`scheduleRetention`)은 업로드 확인(`STORED`) 뒤에만, `PENDING`이면 `IllegalStateException` 롤백(REST 경로 아님), `DESTROYED` 변화 없음, 없는 ID 404 `RESIDENCE_EVIDENCE_NOT_FOUND`. 인벤토리 5-4 "30일" 행에도 같은 문구. 코드(`ResidenceEvidenceFileService` 119~132행) 대조 | `contracts/residence-evidence-storage-v1.md`, 인벤토리 |
| m2 경합 고아 | 계약 "알려진 제약 3": confirm 중 경합으로 `DESTROYED` 처리 뒤 `deleteQuietly`의 최종 키 삭제가 실패하면 고아(재시도 없음). 요청 항목 11 대상에 제약 1·3 포함. INF-007 증빙 절 known limits와 복원 8-4 대조 절차에 같은 내용 | 계약, `docs/INF-007_OPERATIONS.md` |
| m7 하드닝 | 코드 변경 없음. `ADMIN_WEB_RELEASE.md` 9절 Deferred에 한 줄(`Forwarded`·`X-Forwarded-Host/Port/Prefix` 비우기 후보, Spring framework 전략과 함께 확인) | `docs/ops/ADMIN_WEB_RELEASE.md` |

인벤토리 변경 이력에 라운드1 한 줄 추가. `infra/cd/ops/`는 이번 라운드에 바꾸지 않았다.

## 검증

| 명령 | 결과 |
| --- | --- |
| `docker run --rm -v "$PWD/infra/nginx:/work:ro" -v "<77f740e admin dist>:/dist:ro" alpine:3 sh /work/tests/install-admin-web.test.sh` | 96 PASS, `INSTALL_ADMIN_WEB_TEST=PASS`(테스트 15 포함) |
| 같은 테스트, `nginx:stable`(GNU) | 95 PASS + SKIP 1(실제 빌드 미마운트), PASS |
| `docker run --rm -v "$PWD:/repo:ro" nginx:stable sh /repo/infra/nginx/tests/admin-web-nginx.test.sh` | 34 PASS, `ADMIN_WEB_NGINX_TEST=PASS`. 기존 경로 `ws=101`(두 호스트, include 전후 동일), smoke `WS_UPGRADE_CODE=101` |
| `ADMIN_WEB_RELEASE.md` 3-3 블록 컨테이너 실행 | 릴리즈 없음: `NO_ADMIN_WEB_RELEASE`, rc=1, 사이트 파일·스니펫 불변. 릴리즈 설치 뒤: `IN_443_BLOCK count=1`, `NGINX_APPLIED` |
| `sh -n`·`bash -n` 바뀐 스크립트 4개 | 통과 |
| shellcheck(`koalaman/shellcheck:stable`, `-s sh`) 바뀐 스크립트 4개 | 0건 |
| `PYTHON=python bash infra/cd/ops/tests/stub_test.sh` | 78 passed, 0 failed |
| 문서 grep `Bearer \|SSBP_ADMIN_SESSION=[A-Za-z0-9]` (ADMIN_WEB_RELEASE) | 0건 |
| CRLF | 바뀐 파일 모두 LF |

## 스펙·지적과 다르게 한 것

- m5는 "status 경고"를 요청했지만, 같은 상태에서 rollback이 아무것도 바꾸지 않고 PASS를 내는 것도 막았다(`CURRENT_EQUALS_PREVIOUS` 실패). 경고는 status만이 아니라 install·rollback 출력에도 나온다(공통 출력 함수).

## 다른 레이어 요청

없음. (라운드0의 "기능을 끈 채 파기만 하는 모드" 검토 요청은 리뷰 D1과 같고 범위 밖으로 유지.)
