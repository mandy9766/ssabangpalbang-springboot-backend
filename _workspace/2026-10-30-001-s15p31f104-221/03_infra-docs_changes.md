# 03 infra·docs 변경 (S15P31F104-221, 2026-10-30)

담당: A1·A2·A3·A4·A6, B7·B8의 infra/docs 부분. 커밋·푸시 없음. 운영 서버 접속·운영 명령 없음.

## 변경 파일

| 파일 | 상태 | 내용 |
| --- | --- | --- |
| `infra/nginx/snippets/ssabangpalbang-admin-web.conf` | 신규 | location 4개: `= /admin`(301 `/admin/$is_args$args`), `^~ /admin/assets/`(immutable, 없으면 404), `^~ /admin/`(SPA fallback, no-cache, 보안 헤더, noindex), `^~ /api/v1/admin/`(Q3: `X-Real-IP`·`X-Forwarded-For` ← `$remote_addr`, `X-Forwarded-Proto https`). 정적 3개는 `$host != ssabangpalbang.kr`이면 308(Q1). 전역 이름 정의 0건(스펙 grep 0건) |
| `infra/nginx/ssabangpalbang.conf` | 수정 | 443 server `location /api/` 앞에 include 한 줄(참조 설정, 운영 미설치) |
| `infra/nginx/install-admin-web.sh` | 신규 | `check`·`install`·`rollback`·`status`. dist·revision은 인자, `ADMIN_WEB_ROOT`(끝 `/admin-web` 필수), flock, staging → 복사본 재점검 → `releases/<UTC>-<sha12>` → `previous`·`current` `mv -Tf`, 최근 5개 + current/previous 유지, RELEASE(sha256 목록). 점검 규칙 12종, 값 미출력 |
| `infra/nginx/tests/install-admin-web.test.sh` | 신규 | 설치 스크립트 동작 테스트(A2 수용 1~8). `/dist` 마운트 시 실제 빌드 점검 |
| `infra/nginx/tests/admin-web-nginx.test.sh` | 신규 | nginx:stable 리허설: TLS(자체 서명) + 운영 구조 fixture + 스텁 Spring. include 전/후, A-1~A-7, Q1 308, Q3 헤더 덮어쓰기, smoke FAIL/PASS, install→rollback reload 없음, 참조 설정 `nginx -t` |
| `infra/nginx/tests/fixtures/live-site.conf` | 신규 | `infra/cd/ops/tests/domain_site.conf`에 INF-003 `patch_conf`(검토본 fixture)를 적용하고 include 한 줄을 더한 운영 구조 |
| `infra/scripts/admin-web-smoke.sh` | 신규 | `BASE_URL` 읽기 전용 smoke. 첫 실패에서 `ADMIN_WEB_SMOKE=FAIL reason=<CHECK>`. 쿠키·헤더 값·본문 미출력. 선택 env: 다른 호스트 308, `/ws` 기대 코드, 아파트 이미지 경로 |
| `infra/cd/ops/retentioncheck.sh` | 수정 | 2-1절: `RESIDENCE_EVIDENCE_ENABLED`·`RESIDENCE_EVIDENCE_DESTRUCTION_ENABLED`(true/false/ABSENT/OTHER), `RESIDENCE_EVIDENCE_STORED`, `RESIDENCE_EVIDENCE_DESTROY_OVERDUE`, `EVIDENCE_VIEWS_LAST_31D`, `EVIDENCE_VIEW_DENIALS_LAST_31D`. `table_count`가 `to_regclass` 가드로 `TABLE_ABSENT` |
| `infra/cd/ops/tests/stub_test.sh` | 수정 | pg 스텁에 `to_regclass`·`residence_evidence` 응답, 66번에 새 키, 76(테이블 없음)·77(값·플래그, 값 미출력)·78(가드 이상 응답 FAIL) 추가 |
| `docs/ops/ADMIN_WEB_RELEASE.md` | 신규 | 상태 구분(정적 배포 기반 확보 vs 운영 공개), Dani 인수 계약(A-1, 점검 규칙 표), 사전 확인, 설치, include 적용 블록(자동 복원), 적용 뒤 smoke, 롤백 3종, 같은 출처 세션 표, 전후 비교 표, 리허설 명령, #221·#228 기록 양식, 212 회귀 체크리스트(D10), Deferred |
| `docs/INF-007_OPERATIONS.md` | 수정 | "Repository has no Nginx config file" 정정, "Admin web" 절(명령 표, 문서 링크), 덤프 메타 문구에 `residence_evidence_file`, 복원 절 8단계(D9: 재파기 404=없음, 예약 재적용, 고아 객체 대조 Deferred, `DESTROY_OVERDUE=0` 확인) |
| `contracts/residence-evidence-storage-v1.md` | 신규 | 게이트웨이 계약(어댑터의 실제 요청·응답 필드 기준), 거부 규칙, 파기·버전, Dani 요청 항목 11개(purpose·prefix·전용 토큰·SSE-KMS·download ≤300초·upload ≤15분·버전 만료·verify 멱등·호스트·로그·고아 대조), 설정 env 이름, 현재 근거와 운영 공개 조건 |
| `docs/privacy/DATA_RETENTION_INVENTORY.md` | 수정 | 2-1 행 2개(`residence_evidence_file` V88:6, `residence_evidence_access_log` V88:45: 단계 후속, 활성 off, 파기 트리거 4종, 처리 주체), 2-2 원본 행, 2-3 요약, 3절 AWS 행, 4-1 로그 행·로그 규칙, 4-2 백업 행, 5절 계약 행(증빙 원본·실명 결과·열람 기록), 5-4 구현 표·6절 체크리스트 처리 표, 7절 Q13(파기된 메타 행 보존, 미정), 8절 색인, 변경 이력 |
| `docs/ERD.md` | 수정 | "거주 증빙 저장소 메타·열람 기록 (V88)" 절(테이블·제약·인덱스 표, 기존 행 처리, 롤백), 관리자 웹 계정 절 `admin_audit_log` 설명에 V88 분리 한 줄. 마지막에 V88 파일(sha256 `bba8d1b3…`)과 대조 |
| `admin/README.md` | 수정 | "배포 (INF-007)" 절의 `alias` nginx 예시만 `ADMIN_WEB_RELEASE.md`·스크립트 안내로 교체(사용자 미커밋 변경 없던 파일, 다른 절 불변) |

| `infra/scripts/sanitize-deploy-logs.sh` | 수정 | 프로세스 env 비밀값 목록에 `RESIDENCE_EVIDENCE_GATEWAY_TOKEN` 추가(env 파일의 `*_TOKEN` 키는 원래도 가림). 기존 테스트 없음 → 임시 확인만(아래) |

### 코디네이터 요청 반영(백엔드 완료 뒤, 2026-10-30)

- 최종 V88(sha256 `bba8d1b3d12c…`, 백엔드 changes의 최종본과 같음)과 ERD·retentioncheck 대조: 컬럼·제약·인덱스·`evidence_file_id` FK 없음 일치. retentioncheck 31일 조건을 백엔드와 같은 `>=`로 맞추고, 끄는 절차에 필요한 `RESIDENCE_EVIDENCE_NOT_DESTROYED`(`destroyed_at IS NULL`)를 추가했다.
- D6 표현: 인벤토리 2-1 관리자 행·4-1 머리말·5절 관리자 접근 기록 행에 "1년 대상은 `admin_audit_log`(로그인·신고 열람)와 `residence_evidence_access_log`(증빙 열람·거부) 두 테이블"을 반영. INF-007 증빙 절에도 같은 내용과 관리자별 월 점검 SQL(건수만).
- 계약: 백엔드가 검증하는 응답 필드 요약 블록, URL 조건(HTTPS·443·IP 리터럴 금지·허용 호스트), 알려진 제약 2개(verify 뒤 앱 중단 시 최종 객체 고아, 끄면 파기도 멈춤).
- 운영 문서: `docs/INF-007_OPERATIONS.md` "Residence evidence" 절(설정 표, 점검 키, 월 점검 SQL, 끄는 절차 5단계, 알려진 제약). 코드상 `enabled=false`이면 `destruction.enabled=true`여도 스케줄러 bean이 없고 어댑터가 503이라 **파기가 멈춘다**. 그래서 절차는 "열람만 막으려면 끄지 말고 reviewer allowlist를 비운다 / 꼭 꺼야 하면 `DESTROY_OVERDUE=0` 확인·가장 이른 기한 기록·`DESTRUCTION_ENABLED=true` 유지·기한 전 재가동 / 원본이 남은 채 영구히 끄려면 파기 전용 모드가 필요(백엔드 변경, 묻기)"로 썼다.

수정하지 않음: `backend/`, `ai/`, `frontend/`, `admin/`(README 배포 절 외), `docs/API.md`, `infra/docker-compose.prod.yml`.

## Task별 완료 여부

| Task | 상태 | 근거 |
| --- | --- | --- |
| A1 스니펫 + 참조 include | 완료 | 리허설 `nginx -t` 성공(fixture·참조 설정 둘 다), 스펙 grep `upstream\|map \|log_format\|ssl_session_cache` 0건 |
| A2 설치 스크립트 | 완료 | 수용 1~8 모두 PASS(8은 `77f740e` admin 실제 빌드) |
| A3 nginx 리허설 | 완료 | `ADMIN_WEB_NGINX_TEST=PASS`(33 PASS). 음성 대조(스니펫을 일부러 망가뜨림) 시 FAIL 확인 |
| A4 smoke | 완료 | include 전 `FAIL reason=ADMIN_INDEX_STATUS`, 후 `ADMIN_WEB_SMOKE=PASS`(A3 안에서 실행) |
| A6 문서 | 완료 | 스펙 grep `Bearer \|SSBP_ADMIN_SESSION=[A-Za-z0-9]` 0건. 3-3 적용 블록을 컨테이너에서 그대로 실행해 1회 적용·2회째 거부 확인 |
| A7 운영 적용 | 범위 밖 | Q11: 리허설까지. Dani 실행 |
| B7 retentioncheck | 완료 | stub 76~78 PASS, 전체 stub 결과는 아래 |
| B8 문서 | 완료 | 계약·인벤토리·ERD·INF-007 복원 절. API.md는 backend 담당이라 손대지 않음 |

## 실행한 검증

| 명령 | 결과 |
| --- | --- |
| `docker run --rm -v "$PWD/infra/nginx:/work:ro" -v "<77f740e admin dist>:/dist:ro" alpine:3 sh /work/tests/install-admin-web.test.sh` | 92 PASS, `INSTALL_ADMIN_WEB_TEST=PASS` (busybox) |
| 같은 테스트를 `nginx:stable`(GNU coreutils)에서 | 91 PASS + SKIP 1(실제 빌드 미마운트), PASS |
| `docker run --rm -v "$PWD:/repo:ro" nginx:stable sh /repo/infra/nginx/tests/admin-web-nginx.test.sh` | 33 PASS, `ADMIN_WEB_NGINX_TEST=PASS`, smoke 전 FAIL·후 PASS |
| 음성 대조: 스니펫 사본에서 XFF를 `$proxy_add_x_forwarded_for`, assets를 index fallback으로 바꿔 실행 | A-4·Q3·smoke `ADMIN_ASSET_MISSING`로 FAIL(테스트가 실제로 잡음) |
| 실제 빌드: `git archive 77f740e admin` → scratchpad에서 `npm ci && npm run build`(env 없음) | 성공. 번들 `VITE_*`는 `VITE_KAKAO_MAP_APP_KEY`뿐, `check` PASS |
| `ADMIN_WEB_RELEASE.md` 3-3 블록을 nginx:stable에서 fixture 대상으로 실행(`systemctl` 대체 shim) | `SNIPPET_PLACEMENT=IN_443_BLOCK count=1`, `NGINX_APPLIED`. 두 번째 실행은 count=2로 거부, 파일 불변 |
| retention 케이스만 추린 stub 사본(scratchpad) | 13 passed, 0 failed |
| `PYTHON=python bash infra/cd/ops/tests/stub_test.sh` (변경 전 기준선) | 75 passed, 0 failed |
| 같은 명령(변경 뒤 1차: 76~78 추가) | 78 passed, 0 failed |
| 같은 명령(코디네이터 요청 반영 뒤: `NOT_DESTROYED`·`>=`) | 78 passed, 0 failed |
| retention 케이스만 추린 사본(반영 뒤) | 13 passed, 0 failed |
| `sanitize-deploy-logs.sh` 임시 확인: 로그 줄에 토큰 값, `RESIDENCE_EVIDENCE_GATEWAY_TOKEN` env 있음/없음 | 있음 → `[REDACTED]`, 없음(대조) → 그대로. shellcheck `-S warning` 0건 |
| shellcheck(`koalaman/shellcheck:stable` 컨테이너, `-s sh`) 새 스크립트 4개 | 0건(테스트 파일은 eval 패턴용 SC2010·SC2016·SC2034·SC2329 비활성 주석) |
| shellcheck `infra/cd/ops/retentioncheck.sh` | 변경 전·후 모두 0건 |
| `sh -n`·`bash -n` 새·수정 스크립트 전부 | 통과 |
| `flyway_history_gate.classify(V88)` | 거부 문장 0개(ADDITIVE) |
| 문서에 적은 경로·클래스·메서드 존재 확인 | 모두 있음(backend 클래스는 작업 중 트리 기준) |
| CRLF 검사 | 새·수정 파일 모두 LF |

## 스펙과 다르게 한 결정과 이유

- 점검 규칙 이름을 구체화했다(`index-html-missing`, `noindex-missing`, `script-src-outside-assets`, `link-href-outside-base`, `source-map-file`, `source-mapping-url`, `env-file`, `dotfile`, `not-regular-file`, `unsafe-file-name`, `forbidden-pattern`, `vite-name-not-allowed`). 스펙은 `forbidden-pattern` 외 이름을 정하지 않았다. 심볼릭 링크·장치 파일·이상한 파일 이름 거부는 스펙에 없지만 릴리즈 밖 파일 서빙·루프 깨짐을 막으려고 넣었다.
- 출력 형식: `ADMIN_WEB_CHECK_FAILED: <규칙> <상대경로>` + `ADMIN_WEB_FAIL_REASON=<코드>` + `ADMIN_WEB_RESULT=FAIL`.
- 설치는 dist 원본과 staging 복사본을 두 번 점검한다(점검과 복사 사이 변경 방지). install·rollback은 root만(`NOT_ROOT`), `current`·`previous`가 릴리즈가 아닌 곳을 가리키면 추측하지 않고 실패(`CURRENT_LINK_INVALID`).
- 다른 호스트 308은 정적 location 3개에만 넣고 `/api/v1/admin/`에는 넣지 않았다(Q1은 `/admin` 요청 대상. API를 리다이렉트하면 다른 호스트로 오는 API 호출이 깨질 수 있음).
- retentioncheck에 스펙 4개 외 `RESIDENCE_EVIDENCE_DESTRUCTION_ENABLED`와 `EVIDENCE_VIEW_DENIALS_LAST_31D`를 더했다(6절 "끄는 플래그" 표시, 월 점검에 거부 건수 필요). 플래그 값은 true/false/ABSENT/OTHER만 출력한다.
- 인벤토리 7절에 Q13(파기된 증빙 메타 행 보존 기간)을 `미정`으로 추가했다. 정책 숫자는 새로 정하지 않았다.
- `admin/README.md` 배포 절은 스펙 Code Map에서 Deferred였지만 호출 지시(최소 수정 허용)에 따라 `alias` 예시만 문서 링크로 바꿨다. README에는 사용자 미커밋 변경이 없었다.
- 스펙 Verification의 `nginx:stable`·`alpine:3` 이미지를 로컬에 pull했다. shellcheck도 컨테이너 이미지(`koalaman/shellcheck:stable`)로 실행했다.

## 다른 레이어 요청

- backend-dev: (0) 기능을 끈 채 파기만 계속하는 모드가 없다(스케줄러 조건이 두 플래그 모두 true, 어댑터는 `enabled=false`면 503). 운영에서 켠 뒤 끌 가능성이 있으면 `destruction.enabled`만으로 파기가 도는 모드(어댑터의 delete 허용 포함)를 검토해 달라. 지금은 문서 절차로만 다룬다. (1) A5 결과 `Path=/` 확인됨(백엔드 changes) → `ADMIN_WEB_RELEASE.md` 4절 근거와 일치. (2) 인벤토리·ERD·계약은 V88(sha256 `bba8d1b3d12c…`)과 현재 작업 트리의 클래스·메서드 이름(`markResidenceEvidenceForDestruction`, `ResidenceEvidenceDestructionScheduler`, `ResidenceEvidenceAuditRecorder`, 게이트웨이 요청·응답 필드 `fileUsage`·`uploadKey`·`s3Key`·`downloadUrl`·`deleted`)을 기준으로 썼다. V88 컬럼·이름이나 이 이름들을 바꾸면 알려 달라. (3) `docs/API.md` 새 관리자 API 절에 `ADMIN_WEB_RELEASE.md`·계약 문서 링크를 넣을지 판단 부탁.
- Dani(#228, 사람): `ADMIN_WEB_RELEASE.md` 2절 인수 계약, 계약 문서 요청 항목 1~11, 운영 적용(A7)과 기록.
- 박효정(212, 사람): `ADMIN_WEB_RELEASE.md` 8절 체크리스트.

## 남은 이슈

- 운영 사이트 파일이 fixture와 같은지는 운영에서만 확인할 수 있다(3-1 사전 확인 2·4·5). 다르면 멈추고 묻는다.
- INF-003 `domainapply apply`가 운영에 적용됐는지(ssabangpalbang.kr 인증서·server_name) 이 저장소에서 확인할 수 없다. 적용 전이면 Q1 주소로 공개할 수 없다(3-1 #1).
- 스니펫의 `/api/v1/admin/` location은 server 수준 `proxy_set_header`를 상속하지 않는다(nginx 규칙). fixture에는 server 수준 헤더가 없지만 운영 확인 필요(3-1 #4).
- 실저장소 E2E(만료 URL 403, SSE-KMS, 버전 만료)는 미검증. 증빙 기능은 운영 비활성.
- Windows 로컬에서는 `MSYS_NO_PATHCONV=1`과 `$(pwd -W)`가 있어야 docker 볼륨 경로가 맞다(문서 6절에 적음).
