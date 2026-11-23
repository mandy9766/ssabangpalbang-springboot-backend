# 98 관련 이슈 원문(2026-11-02 조회)

## S15P31F104-230 [BE-031] gps 단계 회원 데이터 파기·익명화·보존 (123 후속) — 완료 / 이상민

## S15P31F104-228 [OPS-CICD-002] F104 GitLab–Jenkins CI/CD 신규 구축·Jira/MR 연계 — 진행 중 / Dani
- [2026-10-26 Dani] 2026-10-26 자동 CD 근본 개선안 준비(운영 미실행): /usr/local/sbin/f104-auto-deploy 기존 SHA da43c068ff41... (기존 pinned 판정기)를 원본 백업+해시 검증+원자적 교체하는 PowerShell F104_CICD_Permanent_Fix_And_Live_Release.ps1 생성. 새 판정기는 _각 릴리즈마다_ 주석/문자열 무시, DML·DROP TABLE/COLUMN·RENAME·동적 SQL 등 차단, CREATE TABLE/INDEX/COMMENT·ADD COLUMN/CONSTRAINT 및 CHECK 제약 재생성·DROP NOT NULL 한정 허용. V53/V54/V55 사용자 제공 SQL 추출본 3개 통과, 삭제/수정/컬럼삭제/독립 DROP/RENAME 등 10+ 테스트 검증. 통과 후에도 운영 DB pg_dump 보관→격리 PostgreSQL pg_restore/Flyway→기존 테이블별 행 수 동일 검증을 거친 뒤만 운영 Flyway를 수행. 앱 배포 실패 시 이전 이미지 복원 보강, Jenkins 성공 SHA=Spring/AI 운영 이미지 라벨=release manifest 검사 추가. CI #24 SHA 1ee3ac5...에 상민 요청 c248f7a 포함 확인, 계정 삭제 public URL 환경변수는 .env.prod+Compose+실행중 app 전달 확인, 하지만 /account/delete 401이므로 미해결. 실행은 사용자 측 Windows SSH 키로 해야 하며 실제 운영 마이그레이션/배포 실행 및 결과 확인 전 이슈 완료 처리 금지. admin은 현재 loopback preview 자동, 외부 HTTPS 호스팅 #221 별도, Android는 EAS #133 별도. 이후 최신 develop 반복 배포 재검증 필요.
- [2026-10-26 Dani] 2026-10-26 CD 장애 원인 확정 (새 SQL 금지 규칙 문제가 아님): Jenkins CI #25 SHA 0b33a60a56a86c46c2cd6ed4ce04a984345340a6, 백엔드 Gradle/Docker BUILD SUCCESSFUL, 운영 DB 백업 검증 PASS. 격리 복원 후 Flyway 11.20.3 `migrate` 실행에서 `Validate failed: Detected applied migration not resolved locally: 51`로 중단. 즉 운영 DB flyway_schema_history에 적용된 V51이 최신 릴리즈 Git 소스 파일 집합에서 누락됐거나 Flyway가 못 찾음. 기존 10/24 audit에서 V51__business_lifecycle_and_soft_delete.sql 있었고 최신 10/26 audit에 V53__business_lifecycle_and_soft_delete.sql 확인됨 → 버전 이동/삭제 가능성 높지만 Git 변경 커밋·작성자는 아직 미확인. **flyway repair / history 삭제 / ignoreMissingMigrations / 임의 baseline 금지.** 현재 자동 배포 검증기는 적용된 과거 migration 보존성 확인 없이 새 V53\~56 SQL만 분류해 CI 성공·배포 전 단계 통과하는 설계 결함이 있어 CI-side migration history compatibility gate 추가 필요. Git compare/author, 운영 이력 script+checksum, 이전 V51 vs 최신 V53 SQL 동등성 확인용 읽기 전용 감사 파일 F104_Flyway_V51_RootCause_Audit.ps1 생성(실행 결과 전까지 특정 개인 책임 단정 금지). Spring/AI latest live 배포 **미완료**, /account/delete 401 **미해결**; 기존 운영 DB V52 유지. 신규 DB 스키마 이행 이전에 MR로 migration immutability를 먼저 복구하고 격리 restore/rehearsal 필수.
- [2026-10-26 Dani] 2026-10-26 V51 원인 **Git 이력으로 확정**: Jenkins 성공 SHA 0b33a60a56a86c46c2cd6ed4ce04a984345340a6에는 V51 파일이 없고 V53__business_lifecycle_and_soft_delete.sql만 존재. 이전 성공 SHA d26f664d...에는 V51 존재(SHA256=176fdaa3fc68f0f438581ac8df9e5deae39ab0379a8c0e7d2ceac9c3bdf5ac03), 최신 V53 SHA256=bc8fccebcf7be1a1308a5d9183df3dc59b98682a5b7ea8c457a34321583ba4ee. Git diff R096 V51→V53, 커밋 813d87f, author 박재명, 2026-10-23 17:17:29+09:00, 제목 `fix(S15P31F104-176): move business lifecycle to V53 for STT reservation`. 사용자 diff에는 SQL 첫 주석 V51→V53 외 실질 변경 표시되지 않으나, 완전 동일성은 추가 검증 필수. 운영 flyway_schema_history V51 success=true checksum=415702483 (2026-10-24 11:49), V52까지 적용. Flyway isolated rehearsal 에러 `Detected applied migration not resolved locally: 51`로 최신 Spring/AI 프로덕션 배포 차단. 담당 개인의 변경 이력과 별개로 CI/CD가 적용된 과거 migration 보존 여부를 사전 검증하지 않은 구조 결함도 병존. 해결: 프로덕션 history/repair 수정 금지. 별도 브랜치에서 과거 V51 원본 바이트 복구, V53 SQL 실제 중복이면 중복 마이그레이션 제거, MR 검토·병합 후 최신 Jenkins CI 및 isolated backup/restore/Flyway rehearsal → 운영 배포 재검증. 보존하지 않은 migration 파일을 다시 번호 변경하지 않도록 팀 규칙 필요. 이 내용은 원인 확정이며 **배포 완료는 아님**.
- [2026-10-26 Dani] \[Flyway V51 이력 복구 MR 검토·병합 요청 — 운영 CD 차단 해소\]

기존 운영 DB에는 V51__business_lifecycle_and_soft_delete.sql이 적용되어 있으나, 최신 develop에서 동일 SQL이 V53으로 이름/버전 이동되어 Flyway validate가 `Detected applied migration not resolved locally: 51` 오류로 중단되었습니다.

원본 V51 복구 및 중복 V53 제거를 위한 수정 브랜치를 **이미 생성·푸시**했습니다.

* GitLab MR !48: https://lab.ssafy.com/s15-final/S15P31F104/-/merge_requests/48
* 수정 커밋: `3bd68044e5c38129e4327040e61f748d2678d5fc`
* 변경: V53 → 기존 V51 파일명 및 V51 주석 복구
* 검증: 과거 V51/현행 V53의 실제 SQL 본문 동일, 원본 SQL SHA256 `176fdaa3fc68f0f438581ac8df9e5deae39ab0379a8c0e7d2ceac9c3bdf5ac03`
* 운영 DB/기존 로컬 작업 파일은 변경하지 않음

**재명 담당자께 요청:** MR !48의 기존 운영 Flyway 이력과 충돌 여부를 확인하고 적합하면 develop에 병합한 후 알려 주세요. 다시 수동으로 migration 파일을 만들 필요는 없습니다. **기존 적용 파일 번호/본문을 다시 바꾸지 말고**, 신규 변경은 새 버전으로 추가해 주세요.

병합 후 Dani가 Jenkins 최신 SHA, 격리 DB Flyway 검증, 운영 Spring/FastAPI CD 및 /account/delete 실동작을 확인하겠습니다. 현시점 CD/운영 반영 완료는 아님.
- [2026-10-26 Dani] \[긴급: 운영 API 502 — 2026-10-26\] Jenkins #29 SHA 7d4ae41b6fe82aafdaaf407ec3fddecd3b87d39d, 운영 Flyway V58=소스 V58, V51 원본 복구 검증 PASS. 백엔드 자동 운영 배포 시 `f104-deploy-app EXIT=1`, 해당 로그 `APP_HEALTH_FAILED_ATTEMPTING_PREVIOUS_IMAGE`, `ROLLBACK_ATTEMPTED_DB_ROLLBACK_NOT_PERFORMED`; 통합 worker `APP_AUTO_ROLLBACK=PASS` 출력되었으나 직후 공개 `/actuator/health` 및 `/account/delete`에서 실제 502 Bad Gateway 관찰됨. 따라서 자동 롤백 성공 문자열만으로 서비스 정상화 판단 불가. 운영 장애 우선 대응: 자동 CD 타이머를 일시 중지하여 재배포 반복 방지, 컨테이너 상태·내부 앱 8080 /actuator/health·Nginx upstream 및 Spring startup/Flyway 예외 로그 비교, 이전 이미지와 V58 DB 간 호환성 점검. **운영 DB 초기화·Flyway repair·CD 재설치 금지**. 사용자 측 SSH 실행용 진단 스크립트 F104_502_Incident_Triage.ps1 생성 및 Bash syntax 검사 완료, 실행 전. 현재 Spring 최신 운영 배포 실패, 외부 API 502, 계정 삭제 기능 미해결, 관리자 웹 외부 배포 별도. 앱/DB 복구 확인 전 완료 처리 금지.
- [2026-10-26 Dani] 2026-10-26 운영/CD 실측: prod Spring/AI/Postgres 모두 running+healthy, public/internal /actuator/health HTTP 200, /account/delete 양쪽 HTTP 401. 운영 Flyway는 V59, CI 성공 #30 SHA 3b5f3a670096bdd4c67af133199a620905bdb95f. 운영 Spring은 구버전 ssabangpalbang-backend:prod이고 앱 로그는 현재 schema 58이 자체 최신 migration 37보다 높다고 경고함. 따라서 신고/차단 DB는 반영됐지만 Spring 신규 API는 구버전. 기존 app 배포 스크립트는 BACKEND_IMAGE=SHA를 설정하고 f104-compose up -d --no-deps --no-build app 호출; 로그는 Container Running만 출력 후 health/image 검사 실패. Compose가 요청 BACKEND_IMAGE를 실제 app.image에 반영하지 않은 가능성이 높으므로 렌더된 app.image와 live image ID를 비교하는 읽기전용 F104_CD_Current_Image_Audit.ps1을 생성(미실행). 자동 CD timer는 긴급 점검에서 inactive 상태로 유지, 해당 시점 service=activating. 중복 배포 재실행/타이머 재활성화 전 기존 worker 상태 확인. 상민 요청의 공개 계정 삭제 HTTP 200은 미해결, 공개 기본 URL env/compose/app 전달은 확인 완료. 계정 삭제 문의 메일 Compose 변경 !47은 병합 메시지 확인됐으나 운영 신규 이미지 반영은 미확인. /.well-known/assetlinks.json 401은 Nginx 정적 라우팅/백엔드 라우팅 확인 필요; repo infra/nginx MR로 관리하면서 실제 호스트 nginx 설정 배포도 별도 동기화 필요. 현재 502 장애는 재점검에서 200으로 회복됨. 전체 CD 완료 아님.
- [2026-10-26 Dani] \[2026-10-26 21:15 KST CD 복구 — 저장소 작업 완료, 운영 실행 전\]

* MR !73 (feature/S15P31F104-228-cd-auto-deploy-recovery, head cc284d1, develop a5a4fa1 기준, mergeable). Reviewer 박재명.
* **CI OOM 대응:** backend/build.gradle test 태스크에 힙 1024m, metaspace 256m, 40클래스마다 새 JVM을 고정했습니다. Dockerfile test 단계에도 적용됩니다.

    * 로컬 전체 test: 3066건 중 1건 실패, OOM 없음.
    * 실패 1건은 Windows 소켓 오류(Bad address)이고, 해당 클래스는 단독 실행하면 통과합니다.
    * **Jenkins(Linux) 결과는 NOT_VERIFIED.**
    
* **Flyway V60 검증**

    * 정적 판단: 새 테이블 2개와 인덱스만 추가합니다.
    * 로컬 Testcontainers: V1\~V60 migrate 성공. V60 Listing 26건과 차단·신고 테스트가 통과했습니다.
    * 운영 데이터 사본 리허설: **미실행.**
    
* **추가한 것**

    * 운영 Flyway 이력 게이트 infra/cd/flyway_history_gate.py: V51→V53형 변경과 비추가형 SQL을 차단합니다. pytest 38건 통과.
    * 운영 단계 스크립트 infra/cd/ops와 PowerShell 실행기: snapshot·rehearsal·deploy·timer·watch. stub 동작 테스트 17건 통과.
    
* 배포는 기존 f104-auto-deploy.service로만 합니다. 재설치, 승인 파일 생성, f104-deploy-app 직접 호출은 하지 않습니다.
* **미완료(운영 접근 필요, Claude는 운영 SSH 금지)**

    * 운영 snapshot, 기존 컨트롤러 검토
    * 백업·격리 리허설, 운영 배포
    * timer 활성화, 후속 develop 자동 배포 확인
    * /account/delete·assetlinks·신고/차단 API 판정
    
* 절차와 실패 원인별 대응은 docs/ops/F104_CD_RECOVERY_STATUS.md에 있습니다. 운영 CD 완료 아님.


- [2026-10-27 Dani] 2026-10-27 CI/CD 신규 구축·초기 운영 적용 결과: Jenkins develop 자동 CI 성공(#52, SHA 91680af02fac49b6df512fb3641c1e571b35ba1c), Spring Boot·FastAPI 실제 운영 배포 PASS, 두 컨테이너 revision 및 이미지 검증 PASS, 공개 /actuator/health 200, /account/delete 200, Flyway V73 유지, f104-auto-deploy.timer active/enabled, golive EXIT_CODE=0. 운영 DB 백업·격리 복원 후 기존 83개 테이블 레코드 수 보존 검증 및 비밀정보 해시 비교를 진행했습니다. 원인 진단: backend 이미지를 컨트롤러와 f104-deploy-app에서 중복 빌드하여 ID가 변경됨. 검증을 제거하지 않고 이미지 재사용으로 수정. MR !73 관련. 주의: MR !73은 아직 open/미병합이며 MR 자체 파이프라인 증빙 및 후속 develop 변경의 무인 자동 배포 실증은 미완료입니다. 이는 첫 운영 배포 및 타이머 활성화 성공과 구분해야 합니다. 운영 실행 결과는 20261027-132726-diagnose.log, 132732-controller.log, 132734-deploy.log, 132850-timer.log 및 docs/ops/F104_CD_RECOVERY_STATUS.md 참고.
- [2026-10-27 Dani] \[2026-10-27 18:07 KST MR !73 병합 — 이슈는 진행 중 유지\]

* MR !73 Merged: merge commit `c38fa3ff0587d8c986bf699a7d37fdc20f37e5dc` (18:06:54 KST, head `0194bc4`, 사용자 머지승인 후). 병합 시 Jira 자동화가 완료로 바꿔 **진행 중으로 되돌림**(완료는 전체 인수 조건 + 완료승인 후).
* 병합 전 확인: 최신 develop `c271ad8`와 충돌 없음, 병합 결과가 develop과 다른 파일은 `infra/cd/`와 상태 문서뿐(앱 코드·설정 변경 없음), 회원 파기 활성화 줄 없음, MR의 패치 도구 결과가 운영 설치값과 일치(`f104-auto-deploy` `3e0a5b70…`, `f104-deploy-app` `c61ae76d…`).
* 그동안 확인된 무인 자동 배포(사람 명령 없음): 15:15 `0a52dce`, 이후 `259ff1c`(V74 자동 이행), #61 `c271ad8`(V76·V77 자동 이행, 검토 기록 경로; 사용자 diagnose 결과 app·AI 모두 `c271ad8` healthy, 외부 health 200).
* 패치 4차(운영 적용): 검토한 트리거 마이그레이션 sha256 목록(V76 `4a0920ba…` 기록), 계정 삭제 공개 주소 `https://ssabangpalbang.kr` 허용.
* 남은 것: 병합 commit의 Jenkins SUCCESS → timer 자동 배포 증빙(watch), INF-003 공식 도메인 HTTPS·Nginx 적용, 계정 삭제 문의 이메일, 공개 주소 변경(OAuth 콜백 등록 확인 후). 앱 링크 `assetlinks.json`은 출시 서명 SHA-256(EAS #133) 외부 의존. MR 자체 GitLab 파이프라인은 없음(Jenkins는 develop만 빌드). 회원 파기 플래그는 비활성 유지.


- [2026-10-27 Dani] \[2026-10-27 18시 이후 대표 지시 — Claude f104-dev-loop 작업 큐 전달\]  
기존 본인 작업/운영 CI/CD 이슈(-228)와 열려 있는 본인 MR의 실제 인수조건을 먼저 처리한다. 운영 서버 실행·권한 등 사람이 필요한 조치는 요청/차단 로그를 남기고, 승인 없이 우회하지 않는다.

대표는 금일 자리 비우는 동안 기존 개발 스프린트·담당자/이슈 상태를 **변경하지 않고**, 다른 팀원 파일/미완료 계약과 충돌하지 않는 멘토링 백로그를 독립 Worktree에서 계속 수행하도록 요청했다. 다음 작업 선택 시 신규 백로그 및 남긴 댓글을 읽어라.

* 우선 후보: S15P31F104-254 (관리자 임장 상태·단지 집계 **읽기 전용 API**; -211 관리자 인증 완료, -212 UI 셸 진행 중). 상세 실행 가드는 -254 댓글 #282144 확인.
* 예비 후보: S15P31F104-259 (일정이 없을 때 홈 빈 상태 UI, 댓글 #282146), S15P31F104-257 (구독 중개사 연락처·계약현황; -174/-213 선행과 팀원 영역 검토, 댓글 #282145).
* 후속 후보: S15P31F104-255(지도 UI; -254 API 및 -212 셸 연동 확인 후, 댓글 #282147), S15P31F104-256(주변 중개사 오버레이; 추가 선행 필요).

15분 루틴·Lock/heartbeat/프로세스 생존 확인·AUTO/HUMAN 분리·최신 develop·테스트 최소범위·MR HEAD SHA 및 충돌 가드·다른 팀원 MR 비간섭을 준수. 본인 MR 안전가드 충족 시만 조건부 병합. 운영 DB/서비스·배포·비밀정보·권한정책에 위험한 변경은 자동 병합/실행 금지. 완료는 MR merged와 Jira 모든 인수조건 충족을 구분. 작업마다 privateDocs/dev-loop 이력 저장.

새 백로그의 담당자/스프린트는 미배정 유지. 기존 이슈 일정 변경이나 타인 MR 수정·병합 금지. 이 댓글은 Jira 기록일 뿐 Claude Desktop 예약 루틴이 실제 실행됐다는 증명은 아니다.
- [2026-10-28 Dani] \[대표 지시 추가 | 2026-10-28 | 사람 승인 질문 최소화·지속 개발\]  
대표가 Claude f104-dev-loop에 다음 운영 원칙을 추가 승인함: MR !96 (S15P31F104-259)은 Claude가 직접 실기기/에뮬레이터 테스트 환경을 조사·준비하여 검증하고, 요구된 증거와 기존 MR merge-gate가 모두 PASS라면 추가 사용자 확인 없이 Claude 본인 MR 조건부 자동 병합. UI QA 담당자를 다시 묻지 말 것. 상세 시나리오와 멈춤 조건은 -259의 최신 댓글 참조.

그러나 테스트 불가능/미검증을 PASS로 바꾸거나 branch 보호/필수 reviewer/기존 보안 가드를 우회하는 허가는 아님. 에뮬레이터만 검증했다면 실기기 테스트라고 표현 금지. 필요한 테스트 환경/권한이 없다면 !96은 MR Open/BLOCKED로 남기고 다음 안전한 독립 업무로 이동.

진행 순서: 기존 본인 열린 MR/작업·Lock/heartbeat 검사 → !96 QA·조건부 병합 시도 → -254의 남은 검토 가능한 독립 인수조건 또는 새 멘토링 백로그 중 선행·충돌 없는 과제 선정 → 구현/최소 관련 테스트→본인 MR→SHA·충돌·권한 가드→안전 병합→기록→다음 후보. -257 구독 원본 데이터 결손, -255/-256 선행 의존성은 이전 차단 기록을 그대로 존중한다.

기존 팀원 작업, Jira 담당자·스프린트·SP·정책, 운영 DB와 배포 안정성은 보호. 인수조건 전부 충족 없이 Jira Done 처리 금지. 불필요한 사용자 문의로 정지하지 말고 안전하게 가능한 다음 작업으로 계속 진행. 이 Jira 댓글은 기존 예약 루틴에 남긴 전달 기록이며 실제 Claude 실행 시작을 증명하는 것은 아님.
- [2026-10-28 Dani] \[2026-10-28 대표 개발 루틴 개선 지시 / 착수할 일 없음 잘못 판정 방지\]

대표가 MR !96을 에뮬레이터 QA 후 병합했다고 보고받았고, 이어서 남은 독립 백로그 개발을 계속하라고 요청했다. 이번 지시는 f104-dev-loop의 큐 검색 범위를 확대하는 것이며 기존 스프린트·팀원 업무·보안 게이트를 변경하라는 뜻이 아니다.

문제: 기존 jira_scan이 주로 본인 담당 미완료 35건과 이전 blocker/cache에 집중해 멘토링 신규 22건(242\~263, 거의 모두 assignee=null, sprint=null)을 가용 후보에서 누락한 것으로 보인다. 2026-10-28 Jira 조회에서 255, 247, 248, 251 등 해야 할 일/담당 미배정 확인. 본인 후보 14건 모두 대기는 프로젝트 전체에 착수 가능 작업 없음과 다르다.

다음 15분 회차부터:

1. 열린 본인 MR·활성 잠금/heartbeat·진행 중 개발/기존 S02\~S05 긴급 업무를 먼저 처리.
2. 본인 담당 Jira + JQL project = S15P31F104 AND labels = mentor-20261027-backlog AND assignee IS EMPTY AND statusCategory != Done 으로 미배정 백로그를 매회 확인. 기존 캐시/24시간 재평가 기준만 믿지 말고 develop HEAD 변화·선행 이슈 완료·댓글·MR 병합 시 재판정. 팀원 착수/허용경로/MR 겹치면 보류.
3. 바로 할 수 있는 작은 독립 작업 우선순위:  
  A. -255 관리자 임장 지도: 병합된 -254 API 계약을 확인하고 -212 관리자 웹 셸/팀원 파일과 완전히 분리된 UI 컴포넌트·타입·테스트·모의 데이터부터 새 파일 중심으로 준비. 통합/실제 권한 E2E는 -212 완료 후 검증. 독립 준비와 전체 완료 구분.  
  B. -247 AI 리포트 체크리스트 번호/개수 불일치: 항목 ID·순번·집계 의미 코드 조사, 테스트/에뮬레이터/모의 fixture로 재현. 확인된 결함이고 타인 파일과 겹치지 않을 때만 수정/테스트.  
  C. -248 커뮤니티 게시글 상세 미진입: 앱 라우팅/권한/상태별 재현·로그·테스트를 자율 구성해 검증된 원인만 수정.  
  D. -251 단지 주변 중개사 검색: 완료된 -170/-186을 활용한 승인된 공개정보만의 read-only API/조회 계약/테스트 등 독립 범위 검토. -257은 -174 구독계약 원본 없으므로 허위 구독 생성 금지.
4. 각 후보는 선행이 있어도 전체 통합만 차단하고 독립 가능한 read-only API, component, contract, fixture, regression test 또는 재현 조사로 분리. 무의미한 서류 양산 금지. 정책 미합의 기능의 임의 출시/유료화 금지.
5. Jira 설명/댓글/기존 계약·API.md/develop/팀원 MR/allowed_paths를 확인하고 AUTO/HUMAN worktree·lock·heartbeat 준수. 다른 팀원 MR·브랜치 무단 수정/병합 금지.
6. 승인된 독립 범위는 계획/허용 파일→구현→필요 테스트→본인 MR→최신 SHA·충돌·권한·리뷰·보안 가드→통과 시 조건부 자동 병합→Jira/state/runs 기록→다음 후보로 진행. 사용자에게 매번 형식 승인 질문 금지. 운영 DB/배포/계약·과금/실회원 데이터 변경은 추가 허가 없음.
7. 정말 안전한 구현이 없다면 본인+미배정 후보를 살핀 후 후보별 READY/PARTIAL_READY/BLOCKED 및 구체 선행조건 기록. 본인 담당만 스캔하고 '전체 개발 불가' 결론 금지. 기존 하네스 작업 큐/로컬 state에 본 선택 정책을 지속 적용하되 다른 팀원/기존 스프린트 우선순위 보호.

이 댓글의 등록 자체는 Claude 루틴 수신·실제 구현을 증명하지 않는다.
- [2026-10-28 Dani] \[대표 개발 지속 실행 지시 | 2026-10-28\]  
대표가 MR !101(리포트 라벨)과 !102(중개사 조회 DRAFT 문서) 병합 결과를 보고받았다. 실제 기능 개발을 계속하라. 선행 대기/문서 작성만 반복하고 "새 개발 업무 없음"으로 종료하지 마라. 기존 보호 가드, 팀원 소유 파일, 운영 DB·운영 배포·개인정보 보호는 그대로.

작업 우선 큐:

1. -248 커뮤니티 글 상세 진입: 기존 Android 에뮬레이터/모의 API로 공개/삭제/차단/오류/타임아웃/중복탭/뒤로가기 시나리오 재현을 실제 실행. isNavigatingRef 잠금이 navigation 실패 시 안 풀리는지 테스트 주입. 결함 증거 있으면 최소 수정+테스트+QA+MR, 가설과 사실 구분. 다른 팀원 파일과 충돌하면 독립 테스트만 수행 또는 다음 후보로 이동.
2. -251: !102는 계약 초안일 뿐 실제 기능 아님. 지역코드 기반 개인정보 미포함 read-only 검색 서비스/DTO/단위 테스트 등을 현재 확정 정책에서 독립 구현 가능한지 평가. 전화 공개 동의·좌표/거리·외부노출 정책 미정이므로 실제 공개 API 활성화/전화노출/허위 거리 금지.
3. -245 복합필터 모달: -35 공개 리포트 API/UI 통합 대기와 별개로 안전한 타입·필터 상태/컴포넌트·테스트 등 새 파일로 독립 구현 가능한지 평가. 추측 모델/미공개 데이터 노출/다른 팀원 UI 수정은 금지.
4. -249 모집·홍보 백엔드, -244 목록형, -246 단지 리포트 링크, -250 모집 UI, -242 통계 등을 _모두_ 재평가하고 이미 확정된 도메인 계약/기존 API를 기반으로 독립 구현 가능 부분이 있는 경우 코드부터 진행. 정책 없는 스키마·과금·공개 범위 새로 정하지 마라. -255는 !100 독립 UI 이미 병합되어 -212 관리자 셸 파일 충돌 없을 때만 추가 격리 브라우저 QA/타입 호환 테스트.
5. jira_scan의 RECHECK=0은 상태변화 없음을 뜻할 뿐 실행할 READY/PARTIAL_READY 업무가 0임을 뜻하지 않음. 본인 담당 + 멘토링 미배정 242\~263 포함, 이번에 평가하지 못한 후보도 탐색. 기존 캐시 판정만으로 모두 대기 처리하지 않는다.
6. 각 작업은 최신 develop/MR/lock→계획 및 allowed_paths→worktree→실제 코드·단위/통합·필요 시 Android QA→본인 MR→SHA/CI/review/branch protection/보안 가드 통과 후 조건부 자동 병합→Jira/state/runs 기록→다음 과제. 다른 팀원의 담당/스프린트/SP·브랜치/MR 변경 금지. 운영 데이터에 실험 쓰기 금지. Jira 인수조건 모두 미충족이면 MR 병합과 이슈 Done 구분.
7. 선행·실행권한 때문에 막힌 경우 해당 통합만 BLOCKED로 남기고 대체 독립 구현을 즉시 선택. 문서 초안 MR을 실제 서비스 구현으로 보고하지 말 것. 근거 없는 변경은 금지.  
  이 Jira 댓글은 기존 f104-dev-loop가 다음 회차에 읽을 지시이며 실제 수행은 별도 실행 로그로 확인한다.


- [2026-10-28 Dani] \[2026-10-28 대표 긴급 우선순위 / 챗봇 운영 장애 종합 진단\]  
대표가 2026-10-28 제보된 금호대우 챗봇 답변 생성 실패의 다인 담당 RAG/Tool Calling·Spring/AI 연동·CI/CD 운영 원인을 한 번에 자율 조사해 수정하도록 요청했다. 상세 확정 로그·담당 경계·안전 요건은 S15P31F104-23 댓글 #283824를 우선 읽고 실행. 다음 f104-dev-loop 회차에서 현재 본인 MR/잠금/팀원 충돌 확인 후 긴급 운영 장애 진단을 신규 멘토링 백로그보다 우선한다. 기존 15분 일반 백로그 개발 루틴은 소유 파일 중복 수정 없이 잠시 양보 후 이어가라. 이미 작업 중인 팀원 MR/세션 무단 변경 금지.  
AI 런타임 RAG_ENABLED=false, /health ragEnabled=False 및 reportDbEnabled=False, RAG DB USER/PASSWORD 이름으로 미설정, GMS_KEY 존재, Docker 로그 0줄이라는 2026-10-28 실제 SSH 진단을 출발점으로 삼되 503 RAG_DISABLED가 실제 HTTP 원인이라고 단정하지 않는다. 현 배포 코드/설정·fallback credential·DB 준비·로그 경로·Spring error mapping·효정님 프롬프트 MR !91까지 read-only 전수 조사. 실 사용자 데이터 및 운영 DB 쓰기/feature toggle 활성화/redeploy/restart는 기존 승인/백업/롤백 가드와 별도 검수 없이 시행하지 않는다. 확인된 본인 소유 코드 결함은 안전한 worktree, tests, MR, 필수 보호가드 통과 시 조건부 자동 병합 가능. 담당이 효정(-206)/진우(-239)인 부분은 수정하지 말고 정확한 증거와 요청만 전달. 공용 GMS 182회 호출 승인 안 됨.  
원인별 확인됨/추정/배제/미확인, 실수정/미수정, QA/운영 적용 상태를 Jira와 privateDocs에 증빙한 뒤 백로그 자동 개발 복귀. 이 댓글은 Jira 기록이며 Claude 예약 실행을 직접 시작하지 않는다.
- [2026-10-28 Dani] \[2026-10-28 대표 긴급 질문 / 왜 MR 112건 병합인데 Jira '진행 중'이 48건인가? 완료된 일은 완료로 정리\]  
대표의 명확한 요청: "왜 다 진행 중이냐고, 완료로 해야지. Claude에게 물어봐." 이는 단순 설명/문서화가 아니라 **실제 상태 점검과 검증된 완료 티켓의 Jira '완료' 전환** 요청이다.

2026-10-28 14:12 KST 현재 Jira 직접 조회:

* 프로젝트 진행 중 48건. 그중 Dani 담당 진행 중 13건: -17, -19, -20, -21, -23, -26, -27, -32, -121, -148, -208, -215, -228. Dani 담당 '해야 할 일' 22건(총 미완료 35건).
* 10/27 멘토링 신규 백로그 -242\~-263 22건 등록 완료. 담당 미배정, 스프린트 없음. 이 중 6건(-245, -247, -251, -254, -255, -259)은 '진행 중', 나머지 16건은 '해야 할 일'.
* GitLab UI Open MR 1개(!112), Merged 112개. **MR 병합 112 ≠ 이슈 112개 완료; Jira 상태는 실제 전체 인수 조건과 다르게 남을 수 있음**. 반대로 전체 인수 조건 완료·실제 검증된 이슈를 불필요하게 진행 중에 방치해서도 안 된다.

Claude 개발 루틴에게 요청하는 즉시 실행 작업(운영 챗봇 RAG 복구 작업과 락/변경 충돌 방지):

1. 위 Dani 담당 진행 중 13개 + 멘토 백로그 진행 중 6개 **각 이슈별 최신 Jira 설명/인수 조건/댓글/연관 MR·커밋/최신 develop/QA·운영 증거를 직접 대조**해 '전체 완료(DoD 충족)' / '부분 구현 후 미완료' / '실제 착수 전이거나 개발 대기'로 분류. 일부 MR 병합에도 인수 조건 미충족이면 '완료' 금지.
2. **전체 인수 조건과 테스트·릴리즈/운영 검증(해당되는 경우)을 충족한 Dani 본인 이슈는 실제 Jira '완료'로 전환**, 어떤 완료 증거를 근거로 했는지 Jira 댓글로 남겨라. 작업 단위가 분리되고 원 이슈의 나머지가 남아 있다면 원 이슈는 완료로 위장하지 말고, 명확한 서브태스크/남은 범위와 blocked 이유를 기록한다.
3. 실제 아직 시작되지 않은 Dani 이슈가 단순 계획/조사·부분 선행 단계였고 '진행 중'으로 잘못 이동한 게 확인되면 기존 워크플로 규칙에 따라 '해야 할 일'로 정정. 의미 있는 구현·검증 작업을 수행 중인 것은 진행 중 유지하고 남은 인수조건·담당·다음 액션을 명확히 남겨라.
4. 신규 멘토 6건은 assignee=null / sprint=null인 게 실제 계획이다. Claude가 독립 부분 구현해서 진행 중으로 바꾼 것인지 검증하고, 승인된 개발 작업이 진행 중인지·검증 완료인지·미배정 대기인지 분류. **완료 조건 전부 충족한 이슈는 증빙 후 완료**, 단지 부분 병합이면 완료 불가, 미배정·후속 백로그인데 실제 활동도 없으면 '해야 할 일'로 되돌리는 것을 검토. 팀원 영역/향후 정책 의존성을 강제로 완료하지 말 것.
5. 다른 팀원 담당 포함 전체 48건은 분포와 상태 불일치 후보를 보고하되, 타인 소유 Jira를 본인 임의로 완료/재배정/스프린트 변경하지 말 것. 필요하면 담당자에게 검수 요청.
6. 최신 프로젝트 스키마의 실제 상태 값과 전환 게이트를 조회, Jira 자동화가 MR 병합에 즉시 DONE으로 전환했다가 다시 진행 중으로 복원한 이력을 확인. 상태 관리를 자동화할 때는 **MR 병합 ≠ 완료**, 사용자 승인·QA·인수조건 기준을 준수하되 검증 완료 시 지속적으로 Done으로 전환하라.
7. 대표에게 표로 답변: \[이슈키 / 현재 상태 / 관련 MR / 완료 증거 / 남은 인수조건 / 올바른 상태 / 실제 전환 성공 여부\]. 실제로 Done 변경한 개수/미완료·대기 개수 및 이유를 합산. 문서만 작성하지 말고 허용 범위의 실제 상태 정리를 수행.
8. 지금 진행 중인 챗봇 운영 복구(-23)는 RAG_ENABLED=false, DB 계정 없음, 운영 E2E 미검증이므로 **'완료' 처리 금지**; 테스트 병합과 운영 기능 정상화 분리. -228 CI/CD도 인수조건의 전체 충족 여부로 판정.

이 Jira 댓글은 실행 요청의 기록일 뿐 Claude Desktop 실행을 즉시 보장하지 않는다. 연결된 기존 Claude/f104-dev-loop 세션에서 읽고 처리할 것.
- [2026-11-02 Dani] **\[2026-11-02 완료 판정용 인수 조건 대조 — 완료 불가, 남은 일 정리\]**

기존 댓글 42건, develop 커밋·문서와 대조했습니다. 서버·Jenkins 화면은 직접 보지 않았고, 수치는 댓글에 기록된 값입니다.

| 인수 조건 | 판정 | 근거 / 남은 것 |
| --- | --- | --- |
| 접속·권한·환경 제약, 구축 전후 설정·차단 기록 | 충족 | #272233·#272750·#272847·#274818 등 |
| 테스트 MR에서 정상/실패 빌드, 브랜치·권한 제한, 중복 웹훅, Jira 키 연계 검증(불가 연계는 미구현 표시) | 부분 | 정상 빌드: Jenkins #2·#6·#52. 실패 빌드 기록은 #1(메모리 부족)뿐이라 의도한 실패 검증이 아님. MR 파이프라인 없음(#282099), MR 상태 연동 미완료(#273801). 중복 웹훅·브랜치 제한·Jira 키 연계는 기록도 미구현 표시도 없음. 현재 방식은 웹훅이 아니라 5분 주기 pollSCM |
| 격리 환경 빌드·테스트·배포/롤백 리허설, 기존 데이터 보호 | 부분 | 격리 DB 복원·마이그레이션 리허설(테이블 83개 행 수 보존), 첫 운영 배포 #52, 데이터 보호 증빙은 있음. **의도적 롤백 리허설 기록 없음**(10-26 자동 롤백은 성공 표시 뒤에도 502 관찰). MR !73 뒤 timer 자동 배포 확인과 AI pytest 결과 기록 없음 |
| 변경 이유·기술 선택/대안·트러블슈팅·실측, 재현 증거 | 부분 | 이유·트러블슈팅·실측·재현 증거(MR !73, 커밋 18건, 문서)는 충분. **기술 선택과 대안 비교** 기록만 없음 |

**완료까지 남은 일**

* Claude가 할 수 있는 것

    * AC2의 불가 연계(웹훅·브랜치 제한·Jira 키·MR 상태)를 "미구현/해당 없음(pollSCM)"으로 정리
    * AC4 대안 비교(웹훅 vs pollSCM, GitLab CI vs Jenkins 등) 기록
    * AI pytest 로컬 결과 기록
    
* 사용자(서버·GitLab 관리자 권한)가 할 것

    * 의도적 롤백 리허설 1회
    * timer 자동 배포 결과 확인(`Invoke-F104Ops.ps1` 읽기 전용 단계)
    * 의도적 실패 빌드 1회(브랜치 제한·웹훅을 쓰지 않는다면 미구현 표시로 대체)
    

대조 문서: `privateDocs/dev-loop/S15P31F104-228/ac-evidence-20261102.md`. 상태는 진행 중으로 유지합니다.
- [2026-11-02 Dani] **\[2026-11-02 Claude 독립 검증 결과 — AC2·AC4 보완, 남은 사용자 단계\]**

**1. 실제 연계 구현/미구현** (GitLab API 읽기 전용 조회 + develop 코드)

| 연계 | 상태 | 근거 |
| --- | --- | --- |
| Jenkins 빌드 트리거 | 구현: pollSCM 5분, develop만 | #272509, `infra/cd/ops/lib.sh` |
| GitLab → Jenkins 웹훅 | **미구현(사용 안 함)** | Jenkins가 127.0.0.1:8081(SSH 터널)에만 열려 있어 GitLab이 호출할 수 없음(#272233). 커밋 기준 폴링이라 중복 웹훅 문제가 생기지 않음 |
| MR 단위 파이프라인·MR 상태 표시 | **미구현** | GitLab CI 설정 없음, `only_allow_merge_if_pipeline_succeeds=false`(#282099·#273801과 같음) |
| 실패 빌드 배포 차단 | 구현(설계·시뮬레이터 확인) | 배포 대상은 "가장 최근에 끝난 SUCCESS·READY 빌드"만(`latest_success_build`) |
| 브랜치·권한 제한 | **부분**: `master`만 보호(push·merge Maintainers). `develop`은 보호 브랜치가 아님 | `protected_branches` 조회 |
| Jira 키 연계 | 구현(GitLab↔Jira, Jenkins 아님) | GitLab 웹훅 2개: "작업 브랜치 Push → Jira 진행 중", "develop MR 병합 → Jira 완료" + GitLab for Jira Cloud 앱. 병합 때 이슈가 자동 완료되던 원인이 이것. Jenkins 빌드 결과의 Jira 연계는 미구현 |

**2. 기술 선택과 대안(AC4)**

* 웹훅 대신 pollSCM: Jenkins를 공개하지 않고(보안) SSH 터널로만 접근하기 때문입니다. 대가는 최대 5분 지연입니다.
* GitLab CI 대신 기존 EC2 Jenkins: 기록상 선택 근거는 기존 서버 자원 재사용뿐입니다. 러너 비용·성능 비교는 없습니다.
* 승인 배포 대신 timer 자동 배포: 사람 명령 없이 develop을 반영합니다. 단, 검토된 controller 해시가 일치할 때만 켜집니다(`timer.sh`).
* 롤백: 앱 이미지 태그로 되돌리고 DB는 자동 롤백하지 않습니다(문서 §5).

**3. 로컬 격리 검증(오늘, develop** `503b19b`, 운영 무관) — 시뮬레이터 결과이며 실제 Jenkins 검증이 아닙니다.

* `infra/cd` pytest: **50 통과, 23 건너뜀, 실패 0**

    * 건너뜀 중 18건(릴리스 시뮬레이션 12, 마이그레이션 검토 5 등)은 서버 원본 스크립트(`f104-auto-deploy`, `f104-deploy-app`) 사본이 필요합니다. 레포와 로컬에 없어 실행하지 않았습니다(서버 반출은 승인 필요).
    
* ops 단계 stub 시나리오: **78 통과, 0 실패**

    * 실패 빌드 관련: "SUCCESS 빌드 없으면 배포 차단", "최신 SUCCESS가 READY가 아니면 이전 SHA로 대체하지 않음", "실패한 SHA는 원인 진단 전 재배포 안 함"
    * 복구 관련: "검증 실패 시 envapply가 파일·앱 복원", "domainapply 실패 시 nginx 복원", "보호 env 변경을 정상 롤백으로 보고하지 않음"
    
* AI pytest: **실행 안 함(NOT_RUN)**. 로컬 의존성 설치가 Windows 경로 길이 제한(torch 패키지)으로 실패했습니다. 이 PC 환경 문제라 재시도하지 않았습니다.

**4. 실제 Jenkins·운영 기록(기존 댓글, 오늘 재확인 안 함)**: 정상 빌드 #2·#6·#52·#61, 첫 운영 배포 #52, 무인 자동 배포 0a52dce·259ff1c·c271ad8(#282099), 10-26 자동 롤백 1건(#277108, 직후 502 관찰).

**5. 완료까지 사용자(서버·GitLab 관리자 권한)가 할 일** — Claude는 운영 SSH·Jenkins 자격증명이 없고 운영 접근이 금지돼 있습니다.

| 단계 | 위험·영향 | 명령·방법 |
| --- | --- | --- |
| A. 무인 자동 배포 증빙 | 없음(읽기 전용) | `powershell -ExecutionPolicy Bypass -File infra\cd\ops\Invoke-F104Ops.ps1 -Step watch` |
| B. 의도적 실패 빌드 1회 | 낮음: Jenkins 이력에 실패 1건이 남음. 배포 대상은 SUCCESS만이라 운영 영향 없음(stub로 확인) | SSH 터널로 Jenkins 접속 → 최근 빌드 Replay → 스크립트 첫 단계에 `error('F104 실패 빌드 리허설')` 추가 → 실행 → FAILURE 뒤 `-Step snapshot`으로 운영 이미지 불변 확인 |
| C. 롤백 리허설 | 운영에서 직접 하면 높음(의도적 장애) → **권장하지 않음** | 대안 1: 10-26 실제 자동 롤백 + stub·시뮬레이터로 갈음(팀 판단). 대안 2: 서버 원본 2개 사본을 로컬로 받아 릴리스 시뮬레이션 12건 실행(소스 반출 승인 필요) |
| D. develop 보호 여부 | 결정 사항 | 보호하면 직접 push가 막힘(모든 변경은 MR로). 보호하지 않으면 AC2의 "브랜치 제한"을 미구현으로 확정 |

상태: 진행 중 유지. AC1 충족, AC4는 위 대안 기록으로 보완됐습니다. AC2·AC3은 A\~D 결정·실행 뒤 다시 판정합니다.
- [2026-11-02 Dani] **\[2026-11-02 인수 조건 최종 판정 — 사용자 운영 점검 + Claude 격리 검증 종합\]**

**운영 실측(사용자 직접 실행, 2026-11-02, PowerShell** `Invoke-F104Ops.ps1`)

* `snapshot`·`diagnose` 모두 `F104_OPS_RESULT=PASS`, SSH 사전 점검 PASS
* Jenkins #131: SCM 변경으로 시작, develop 체크아웃, `F104_MULTI_SERVICE_CI=PASS`, CD 대기열 생성, pollSCM 5분
* `f104-auto-deploy.timer` active/enabled, 성공 배포 기록 여러 건
* app·ai 모두 Healthy, 내부 health UP, 공개 health 200, 운영 Flyway V96
* 운영 app·ai는 `503b19b`(develop 병합 12:26)에서 사람 배포 명령 없이 실행 중

**V97 배포 차단 판정: 고장이 아니라 안전장치가 의도대로 동작한 것**

* 최신 CI 성공 `5076210`은 `V97__add_test_business_billing_ledger.sql`에 달러 인용 SQL이 있습니다.
* 컨트롤러 v4는 이런 파일을 sha256 검토 기록(`/etc/f104-reviewed-migrations.sha256`, `migreview` 단계)이 없으면 `DOLLAR_QUOTED_SQL_REQUIRES_REVIEW`로 멈춥니다(`infra/cd/patch_controller.py`, 10-27 V76과 같은 경로).
* `diagnose`의 `CAUSE=NOT_AN_APP_RELEASE_FAILURE`, `RELEASE_FIX_INSTALLED=yes`는 앱 배포 경로 결함이 아님을 뜻합니다. 운영은 직전 버전을 Healthy로 유지했고, 실패 표시된 SHA는 재시도하지 않았습니다.
* V97 검토·승인은 BE-042(174)의 운영 반영 과제이고, 228의 구축 완료 판정과 분리합니다. V97 운영 반영·승인 파일·강제 배포·실패 표시 삭제·`--retry-failed`는 하지 않았습니다.

`f104-cd-services-worker.timer`(inactive): 필수 범위가 아닙니다. 배포 컨트롤러가 릴리스 중 worker를 직접 호출합니다(`infra/cd/sim`). 오늘도 ai가 app과 같은 `503b19b`로 배포돼 있습니다. 활성화하지 않았습니다.

**인수 조건별 판정**

| AC | 판정 | 근거 / 남은 것 |
| --- | --- | --- |
| 접속·권한·환경 제약, 구축 전후 설정 기록 | **PASS** | 기존 기록(#272233 등) + 오늘 snapshot |
| 정상/실패 빌드, 브랜치·권한 제한, 중복 웹훅, Jira 키 연계 | **PARTIAL** | 정상 빌드 PASS(#61·#131 실측). 실패 상태 PASS(실제 FAILURE #1, 배포는 SUCCESS만 대상, 오늘 V97 실제 차단). 중복 웹훅 NOT_REQUIRED(웹훅 미사용, 커밋 단위 pollSCM). Jira 키 연계 PASS(GitLab→Jira 웹훅 실동작). **MR 단위 빌드 상태 NOT_IMPLEMENTED**(CI는 병합 후 develop만). **브랜치 제한 PARTIAL**(master만 보호, develop 미보호) |
| 격리 빌드·테스트·배포/롤백 리허설, 데이터 보호 | **PARTIAL** | 격리 빌드·테스트 PASS(#273554). 격리 DB 복원·이행 리허설 PASS(#273777·#280298). 데이터 보호 PASS(watch 10-27 `PRESERVED_TABLES_WITH_EXACT_COUNTS=95`). 무인 자동 배포 PASS(watch 10-27: #61 SCM → timer → `AUTO_LIVE_RELEASE=PASS c271ad8`, `MANUAL_OPS_DEPLOYS_SINCE_BASELINE=0`, Flyway 77, 공개 200 + 오늘 `503b19b`). 롤백: 관리자 웹 원자 교체 롤백 리허설 PASS(#274036), 설정·앱 복원 시뮬레이터 PASS(stub 78/78). **백엔드 앱 롤백 리허설 부족**: 10-26 실제 자동 롤백은 PASS 출력 직후 502가 관찰돼 성공한 복구로 볼 수 없음(#277108·#277191). 앱 롤백 릴리스 시뮬레이션 12건은 서버 원본이 없어 건너뜀 |
| 변경 이유·대안·트러블슈팅·실측·재현 증거 | **PASS** | #295793 대안 비교 + 기존 문서·커밋·Jenkins 기록 |

**로컬 격리 검증(Claude, 운영과 별개)**: `infra/cd` pytest 50 통과·23 건너뜀·0 실패, stub 78/78. AI pytest NOT_RUN(Windows torch 경로 길이로 설치 실패). AI pytest는 인수 조건 필수가 아니라 재시도하지 않았습니다.

**판정: 아직 완료 불가.** 남은 결정 3건은 사용자에게 한 번에 요청합니다.

1. MR 단위 빌드 상태: "CI는 병합 후 develop만"을 설계 결정으로 확정할지(NOT_REQUIRED), 구현할지
2. develop 보호 적용 여부
3. 백엔드 앱 롤백 리허설: 서버 원본 2개를 읽기 전용으로 복사해 로컬 시뮬레이션 12건을 실행할지, 기존 증거로 갈음할지


- [2026-11-02 Dani] **\[2026-11-02 범위 조정 반영\]**

사용자 결정(`Jira승인 S15P31F104-228`)에 따라 AC2를 고쳤습니다. 변경 전후 원문은 설명 하단 "범위 조정 기록"에 남겼습니다.

* MR 병합 전 자동 검증(MR별 PASS/FAIL, GitLab 상태 표시, 실패 MR 병합 차단)은 **현재 미구현**입니다.

    * 후속 이슈 \*\*S15P31F104-278 \[OPS-CICD-003\]\*\*로 분리했습니다. 인수 조건에는 배포 큐 격리와 서버 메모리 제한도 포함했습니다.
    * 228에서는 이 항목을 완료로 기록하지 않습니다.
    
* 278의 담당자 Dani 지정과 228↔278 이슈 연결은 278 쪽 `Jira승인`이 필요해 아직 하지 않았습니다.

**남은 판정 대기**

* AC2(변경 후): develop 보호 적용 확인
* AC3: 서버 원본 2개로 앱 롤백 시뮬레이션 12건 실행. 재적용한 컨트롤러 해시가 운영과 같을 때만 인정합니다.


- [2026-11-02 Dani] **\[2026-11-02 AC2 증빙 — develop 보호 적용 확인\]**

사용자가 GitLab에서 적용한 develop 보호를 GitLab API(읽기 전용)로 확인했습니다.

| 항목 | 실측 |
| --- | --- |
| `develop` | 보호됨. push **No one**, merge **Developers + Maintainers**(level 30), force push **OFF** |
| `master` | 보호됨(기존 그대로). push·merge Maintainers |
| 그룹 규칙·푸시 규칙 | 없음(충돌 없음) |
| 이상민(dltkd2786)·최태선(mandy9766) | 프로젝트 Developer, 만료 없음 → merge 허용 수준(30)에 포함 |
| Jenkins 봇 `f104-jenkins-readonly` | Reporter(읽기 전용) 유지. 보호 규칙은 push·merge만 제한하고 읽기에는 영향 없음 |
| 직접 push 영향 | 10-20 이후 develop의 first-parent 커밋은 모두 MR 병합이라 기존 흐름이 막히지 않음 |

**변경 후 AC2 판정**

| 항목 | 판정 | 근거 |
| --- | --- | --- |
| develop 병합 후 빌드 정상 상태 | PASS | Jenkins #61·#131(SCM 트리거, SUCCESS) |
| 실패 상태와 배포 대상 제한 | PASS | 실제 FAILURE #1, SUCCESS·READY 빌드만 배포(코드·stub), 11-02 V97 실제 배포 차단 |
| 브랜치·권한 제한 | PASS | 위 표(develop·master 보호 실측) |
| 중복 웹훅 처리 | 해당 없음 | Jenkins는 웹훅이 아니라 커밋 단위 pollSCM. 미사용 연계로 표시 |
| Jira 키 연계 | PASS | GitLab→Jira 웹훅 실동작(push→진행 중, 병합→완료) |
| MR 병합 전 자동 검증 | **미구현** | S15P31F104-278로 분리, 228에서 완료로 기록하지 않음 |

**남은 확인**: 보호 적용 뒤 첫 develop MR 병합을 관측합니다. 완료승인 요청 전에 API로 확인합니다.

## S15P31F104-199 [PLAY-LAUNCH-001] GPS 최종 출시 관문 확인·프로덕션 제출·일반 사용자 공개 검증 — 해야 할 일 / Dani
- [2026-10-29 jaemyungp47] ## 2026-10-29 개발자 계정 보류에 따른 일정 조정

* 사용자 확인: 개발자 계정 생성 재개 시점 미정.
* 일정: 기존 스프린트에서 제외 → 계정 준비 후 재계획 백로그.
* 프로덕션 접근·GPS 테스트·국내 요건·운영 준비가 실제 충족된 뒤 재계획한다. 기존 S05 일반 공개 목표는 계정 보류로 확정 일정에서 해제한다. 11/17에는 개발/내부 QA·발표 안정화를 마무리하고 외부 출시 완료로 표현하지 않는다.
* 기존 담당자·SP·상태·완료 기준·선행/관련 링크와 이미 확보한 증빙은 그대로 유지. 대기는 삭제나 완료가 아님.
* 앱 개발/내부 QA 11/17 마감은 유지하며, Play 테스트·승인·실제 공개일은 계정 준비 후 별도 재산정.
* 전체 기준: S15P31F104-95의 2026-10-29 출시 재계획 기록.



## S15P31F104-130 [INF-003] 선행·GPS 운영 API/도메인·WS·딥링크 구성 — 완료 / 이상민
- [2026-10-22 Dani] \[2026-10-22 F104 실제 운영/앱 연결 현행화\]

■ 적용·확인 완료

* 새 EC2 HTTPS 운영 주소: https://k15f104.p.ssafy.io / WebSocket 목표 주소: wss://k15f104.p.ssafy.io/ws
* PostgreSQL(기존 Supabase 운영 데이터 복원, Flyway V37), Redis, Kafka, Spring Boot, FastAPI 컨테이너 Healthy
* Nginx/HTTPS /actuator/health HTTP 200, 기존 아파트 이미지 정적 조회 HTTP 200
* Firebase 및 카카오·네이버 백엔드 인증정보 설정 적용. 실제 소셜 로그인 E2E 성공 여부는 별도 확인 필요
* 담당자 전달 기준: 모바일 빌드의 새 API 주소는 AI 관련 설정을 제외하고 반영 완료했다고 전달받음. 빌드 버전 및 실기기 연결 확인은 아직 미제출/미검증
* 새 EC2에서 최신 develop 3ced7f3d3a3c 확보(격리 staging). 운영 중인 앱은 아직 기존 코드/Flyway V37

■ 현재 차단/미완료

* 공개 계정 삭제 페이지 https://k15f104.p.ssafy.io/account/delete 외부 GET 결과 HTTP 401: 공개 접근 문제 해결 필요(현재 운영 코드/보안 설정과 최신 develop 차이 확인)
* Media Gateway 서비스 미배포: 기존 아파트 이미지 조회는 가능하지만 신규 사진 업로드 검증 불가
* WS 실제 핸드셰이크·채팅, 공유 딥링크, 정책 URL, 외부 네트워크 core 기능 및 gps 실기기 검증 미완료
* AI 관련 모바일 주소/설정 후속 반영·검증 필요
* SSAFY 도메인 지원기간 및 대체/백업 도메인 계획은 137/138과 확인 필요
* Jenkins는 독립 Docker 컨테이너로 설치되어 초기 플러그인/관리자 설정 중. 자동 CI/CD/Webhook은 아직 미연결

■ 완료 판정 기준

* 새 주소에서 공개 정책/계정 삭제 페이지 정상 접근, 인증·핵심 기능 E2E 테스트, 해당 버전의 WS/딥링크 회귀 검증, 배포 설정 유지·이전 대응 증빙을 각각 확인한 뒤 완료 처리
* STT 개발은 보류. core/gps 출시 범위 및 필요한 검증 분리 유지

※ 설정값/비밀키 원문은 Jira에 기록하지 않음. 운영 서버 설정과 사용자 안내를 기반으로 기록하였으며, 실기기 성공 등은 추정하지 않음.
- [2026-10-22 Dani] \[2026-10-22 추가 원인 확인 — 계정 삭제 페이지\]  
EC2 운영 소스에는 member/controller/AccountDeletionPageController.java 및 member/service/WebSocialAccountDeletionService.java가 모두 없고, 최신 develop(3ced7f3d3a3c)에는 두 파일이 모두 존재함. AuthSecurityConfiguration.java는 양쪽에 존재함.  
따라서 현재 /account/delete GET 401은 구버전 운영 소스에서 발생한 것으로 확인되며, 최신 코드 배포 및 실제 공개 접근 테스트가 필요함. 아직 401 수정 완료나 기능 배포 완료로 판정하지 않음. 최신 소스는 별도 staging에 확보했으며 운영 데이터 및 컨테이너는 유지 중.
- [2026-10-22 Dani] \[2026-10-22 Sprint 리파인먼트 / S01 → S02\]  
서버 HTTPS/API 복구와 모바일 API 주소 반영은 확인했으나 /account/delete가 401(운영에 최신 구현 미반영), WS/딥링크·실기기 회귀 테스트·도메인 지원 기간은 미완료. 진행 중 유지, S02에서 마무리.  
담당자·기존 구현/인수 조건·상태는 그대로 유지. 실제 외부 승인/빌드/운영 배포가 완료되지 않은 부분을 완료로 간주하지 않음.
- [2026-10-22 Dani] \[2026-10-22 실행 담당 분리\]  
Jira 주 담당은 이상민으로 변경. 현재 운영 HTTPS/API·Firebase/OAuth 서버 설정은 이미 복구됐고 /account/delete는 최신 develop에 코드가 있으나 운영 버전에 미반영되어 401이다. 이상민은 최신 서버 API·계정 삭제 공개 접근·WebSocket 서버 설정과 백엔드 회귀를 맡고, 앱 링크/공유 딥링크·매니페스트는 박효정(FE-017/018), EAS 빌드 주소·산출물 검증은 박재명(INF-004/PLAY-CORE-002) 담당으로 구분한다. 기존 서버 접근 권한 부재 시 Dani/승인된 운영 담당자와 연계하며 무승인 배포 금지. 공개 URL·WS·앱 결과 검증 전 완료 처리하지 않는다.
- [2026-10-23 Dani] 2026-10-23 INF-003 협업 전달사항: 담당 이상민이 EC2 접속용 개인 SSH ed25519 공개키를 팀장에게 전달했고, 전용 Linux 사용자 생성 및 authorized_keys 등록·서버 ED25519 호스트키 지문 안내를 요청함. 아직 계정 생성/접속 확인은 미검증이므로 완료로 표기하지 않음. 개발 develop의 계정 삭제 공개 페이지가 현재 운영 구버전과 달라 /account/delete GET 401 지속. 담당자는 신규 백엔드 배포 시 운영 env에 SSABANGPALBANG_ACCOUNT_DELETION_PUBLIC_BASE_URL=https://k15f104.p.ssafy.io 설정을 요청하고, 배포 후 account/delete·WebSocket·회귀 검증을 직접 수행하겠다고 전달함. 운영 배포는 Flyway V37 대비 개발 V38\~V43 사전 백업·격리 검증 및 승인에 따라 별도 진행. 공개키 자체 및 비밀키/Secret은 Jira에 기록하지 않음.
- [2026-10-23 Dani] 2026-10-23 상민 오빠 계정 삭제 연동 요청 사항 준비 완료: SSABANGPALBANG_ACCOUNT_DELETION_PUBLIC_BASE_URL=https://k15f104.p.ssafy.io를 보호된 .env.prod와 OAuth override를 통해 다음 배포 시 Spring app에 유효하도록 구성, Compose validation PASS. 현재 앱 컨테이너는 미교체이므로 /account/delete 운영 검증은 아직 대기 상태이며 새 배포 후 담당 이상민의 페이지·WebSocket·회귀 검증 필요. SSH 전용 계정 sangmin-f104 생성/공개키 등록/sshd 설정/서버 호스트키 확인 성공, 본인 실제 로그인 성공 여부는 미확인.
- [2026-10-23 Dani] \[F104 CD 릴리즈 후 운영 회귀 요청 — 이상민\]  
CI #6 develop SHA 6e12d2b9c83936ccf2acf2967b9b75fe3eede3ac PASS, 백엔드 Docker 이미지 리허설 PASS. 요청 주신 SSABANGPALBANG_ACCOUNT_DELETION_PUBLIC_BASE_URL=https://k15f104.p.ssafy.io는 .env.prod 및 보호된 OAuth override를 통해 다음 배포 유효 Compose 설정에서 PASS 확인. 단 현행 prod 컨테이너는 미교체이므로 /account/delete 401 상태 개선을 아직 주장하지 않습니다.

1. 새 앱 배포 가능 시점 이후 외부 네트워크에서 GET /account/delete 공개 접근(로그인 없이 페이지 로드), 계정 삭제 본인 확인·정상/오류/소셜 전용 계정 검증.
2. HTTPS API, /ws WebSocket Upgrade/채팅 연결, Firebase/OAuth 로그인을 포함해 배포 전후 회귀하고 PASS/FAIL 및 재현 요청/응답 상태만(토큰·비밀값 제외) 남겨주세요.
3. 신규 계정 sangmin-f104 공개키 등록·sshd PASS, 실제 본인 개인키 SSH 로그인 성공 여부 확인하고 작업에 필요한 추가 최소권한만 요청 바랍니다.  
  DB V47 격리 migration 성공은 확인됐지만 운영 적용/승인은 #98 범위. 배포 시점을 #228에서 승인·검증 후 공유하겠습니다.


- [2026-10-26 Dani] 2026-10-26 09:49 KST 운영 배포 현황: 최신 Jenkins CI 성공 빌드 #24 SHA=1ee3ac5876de102c5584aee3096d042bc01c62b1, 운영 Flyway V52, CI source V55. 기존 pinned CD 재시도에서 V53__business_lifecycle_and_soft_delete.sql이 UNREVIEWED_SCHEMA_CHANGE로 차단되어 운영 Spring/AI 최신 SHA 배포는 확인되지 않음. 자동 CD 타이머 active. 이상민 요청: 계정 삭제 /account/delete 401 해결을 위해 최신 develop (c248f7a 포함 여부 확인), 서버 infra/.env.prod에 SSABANGPALBANG_ACCOUNT_DELETION_PUBLIC_BASE_URL=https://k15f104.p.ssafy.io 설정, 백엔드 compose 전달 필요. 파일 F104_V55_SQL_Review_And_AccountURL_Stage.ps1 작성/로컬 정적검사 완료; 사용자가 실행하면 정확한 최신 CI SHA 및 c248f7a ancestor, V53\~V55 SQL 전문·해시를 비밀 노출 없이 조회하고 계정 삭제 URL을 운영 비공개 env 파일에 백업 후 추가하되 _운영 DB/컨테이너를 변경하지 않음_. 이 출력으로 SQL 안전성 검토 후 격리 Flyway 리허설과 실제 CD를 이어가야 하며 성공 전 /account/delete 공개 완료로 처리 금지. 상민은 계정 삭제 문의 메일 compose 전달 누락 관련 MR 진행 중.
- [2026-10-26 Dani] 2026-10-26 자동 CD 근본 개선안 준비(운영 미실행): /usr/local/sbin/f104-auto-deploy 기존 SHA da43c068ff41... (기존 pinned 판정기)를 원본 백업+해시 검증+원자적 교체하는 PowerShell F104_CICD_Permanent_Fix_And_Live_Release.ps1 생성. 새 판정기는 _각 릴리즈마다_ 주석/문자열 무시, DML·DROP TABLE/COLUMN·RENAME·동적 SQL 등 차단, CREATE TABLE/INDEX/COMMENT·ADD COLUMN/CONSTRAINT 및 CHECK 제약 재생성·DROP NOT NULL 한정 허용. V53/V54/V55 사용자 제공 SQL 추출본 3개 통과, 삭제/수정/컬럼삭제/독립 DROP/RENAME 등 10+ 테스트 검증. 통과 후에도 운영 DB pg_dump 보관→격리 PostgreSQL pg_restore/Flyway→기존 테이블별 행 수 동일 검증을 거친 뒤만 운영 Flyway를 수행. 앱 배포 실패 시 이전 이미지 복원 보강, Jenkins 성공 SHA=Spring/AI 운영 이미지 라벨=release manifest 검사 추가. CI #24 SHA 1ee3ac5...에 상민 요청 c248f7a 포함 확인, 계정 삭제 public URL 환경변수는 .env.prod+Compose+실행중 app 전달 확인, 하지만 /account/delete 401이므로 미해결. 실행은 사용자 측 Windows SSH 키로 해야 하며 실제 운영 마이그레이션/배포 실행 및 결과 확인 전 이슈 완료 처리 금지. admin은 현재 loopback preview 자동, 외부 HTTPS 호스팅 #221 별도, Android는 EAS #133 별도. 이후 최신 develop 반복 배포 재검증 필요.
- [2026-10-26 이상민] **10-26 진행 기록**

* MR !47 develop 머지(`d8f6cd5`): 운영 compose `app`에 `SSABANGPALBANG_ACCOUNT_DELETION_CONTACT_EMAIL` 전달 추가(기본값 `dainreason0617@gmail.com`, 앱 고객지원 메일과 동일). `.env.prod`에 넣지 않아도 배포 시 적용됩니다.
* 검증: `docker compose --env-file infra/.env.prod.example -f infra/docker-compose.prod.yml config`로 렌더링 확인.
* 남은 일: 운영 배포 요청드림(Dani) — 배포 후 `/account/delete` 401 해소·문의 줄 표시, `.env.prod` `SSABANGPALBANG_ACCOUNT_DELETION_PUBLIC_BASE_URL=https://k15f104.p.ssafy.io`, `/.well-known/assetlinks.json` 401(Nginx 정적 위치), 공유 랜딩 `i15a701` 하드코딩, WS 실동작 확인.


- [2026-10-26 Dani] 2026-10-26 운영/CD 실측: prod Spring/AI/Postgres 모두 running+healthy, public/internal /actuator/health HTTP 200, /account/delete 양쪽 HTTP 401. 운영 Flyway는 V59, CI 성공 #30 SHA 3b5f3a670096bdd4c67af133199a620905bdb95f. 운영 Spring은 구버전 ssabangpalbang-backend:prod이고 앱 로그는 현재 schema 58이 자체 최신 migration 37보다 높다고 경고함. 따라서 신고/차단 DB는 반영됐지만 Spring 신규 API는 구버전. 기존 app 배포 스크립트는 BACKEND_IMAGE=SHA를 설정하고 f104-compose up -d --no-deps --no-build app 호출; 로그는 Container Running만 출력 후 health/image 검사 실패. Compose가 요청 BACKEND_IMAGE를 실제 app.image에 반영하지 않은 가능성이 높으므로 렌더된 app.image와 live image ID를 비교하는 읽기전용 F104_CD_Current_Image_Audit.ps1을 생성(미실행). 자동 CD timer는 긴급 점검에서 inactive 상태로 유지, 해당 시점 service=activating. 중복 배포 재실행/타이머 재활성화 전 기존 worker 상태 확인. 상민 요청의 공개 계정 삭제 HTTP 200은 미해결, 공개 기본 URL env/compose/app 전달은 확인 완료. 계정 삭제 문의 메일 Compose 변경 !47은 병합 메시지 확인됐으나 운영 신규 이미지 반영은 미확인. /.well-known/assetlinks.json 401은 Nginx 정적 라우팅/백엔드 라우팅 확인 필요; repo infra/nginx MR로 관리하면서 실제 호스트 nginx 설정 배포도 별도 동기화 필요. 현재 502 장애는 재점검에서 200으로 회복됨. 전체 CD 완료 아님.
- [2026-10-28 이상민] ## 운영 확인 결과 (10-28)

**새 도메인 ssabangpalbang.kr 적용 확인**

* HTTPS·Nginx·계정 삭제 문의 이메일·공개 URL 변경(Dani 적용, 10-28)
* 계정 삭제 소셜 본인 확인 {{redirect_uri}}가 {{[https://ssabangpalbang.kr/account/delete/oauth/\\](https://ssabangpalbang.kr/account/delete/oauth/){provider}/callback}}로 바뀐 것 확인

**카카오 토큰 교환 실패(KOE010) 해결**

* 원인: 운영 {{KAKAO_CLIENT_SECRET}}이 콘솔 값과 달랐음. Dani가 운영 값 교체(10-28)
* 운영 웹 계정 삭제에서 카카오·네이버 모두 인가, 토큰 교환, 사용자 조회까지 통과. 확인한 계정이 싸방팔방 미가입이라 "가입한 계정을 찾지 못함" 안내까지 정상
* 앱 카카오 로그인도 같은 클라이언트·Secret으로 토큰을 교환함

**범위에서 넘기는 것**

* `/.well-known/assetlinks.json`, 공유 이미지 `report-card.png`: 설치에 Android 릴리스 서명 SHA-256 지문이 필요해 앱 링크는 박효정(FE-017/018), 릴리스 빌드는 EAS(#133)로 넘김

이전 확인(10-27): HTTPS API 200, WebSocket 101, 계정 삭제 페이지 공개 접근 200, 운영 검증 스크립트 27/27

## S15P31F104-99 [QA-005] 분양 광고 노출·성과·청구 E2E — 해야 할 일 / 박진우

## S15P31F104-97 [PM-008] 선행 테스트·출시 후 문의/장애 운영 대응체계 — 해야 할 일 / Dani

## S15P31F104-94 [QA-004] 선행 core·GPS 최종 버전 단계별 핵심 흐름 회귀 — 해야 할 일 / 박효정
