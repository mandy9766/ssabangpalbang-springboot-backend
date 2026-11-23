# 04 contract-reviewer 결과 (오케스트레이터가 반환 메시지를 옮겨 적음)

검토 대상: `docs/ops/INF-006_ACCOUNT_KEY_OWNERSHIP.md`(신규), `docs/INF-006_DEPLOYMENT_RUNBOOK.md`(안내 2줄).
결과: BLOCKER 0, MAJOR 3, MINOR 8. 비밀값 원문 노출 없음.

## MAJOR
- M1 키 교체 절차가 `envapply`를 가리키지만, envapply는 계정 삭제 문의 메일·공개 주소 두 키만 다루고 app만 재생성한다
  (`infra/cd/ops/envapply.sh`). 손으로 compose를 재생성하면 호스트 override(`oauth`, `firebase`, 이미지 핀)가 빠진다.
  `GMS_KEY`는 `PROTECTED_ENV`(`lib.sh:239`)라서 교체 뒤 `watch`가 `PROTECTED_SETTINGS_CHANGED`로 FAIL한다.
- M2 Firebase 서비스 계정 JSON 보관 위치를 Jenkins Credential로 적었으나, 현행 CD는 호스트 `f104-compose` +
  `firebase.override.yml`을 쓴다. `.env.prod` = `/home/ubuntu/apps/S15P31F104/infra/.env.prod`,
  override = `/home/ubuntu/.config/ssabangpalbang-f104/*.override.yml`(`lib.sh`, `envcheck.sh`).
- M3 관리자 웹 계정(위치 원장 열람·거주 증빙 심사 ID 목록, 부트스트랩 관리자)이 책임 표·탈퇴 회수 절차에 없다.

## MINOR
- m1 카카오 키 해시는 SHA-1 Base64, assetlinks는 SHA-256, Firebase는 SHA-1/256 — 형식 구분 필요
- m2 `KMA_WEATHER_ALERT_SERVICE_KEY`는 운영 compose에 연결돼 있지 않다
- m3 Redis 비밀번호는 compose `command`로 들어가므로 재시작이 아니라 재생성
- m4 GitLab 토큰에 `f104-gitlab-status-token`(MR 검증 상태) 누락
- m5 비식별 토큰의 짝(EC2 밖 GPU 워커)과 그 서버 계정 누락
- m6 `RESIDENCE_EVIDENCE_GATEWAY_TOKEN`은 `MEDIA_GATEWAY_INTERNAL_TOKEN`과 달라야 기동
- m7 원스토어 산출물은 같은 서명 지문으로 이미 확인됨(`onestore-release/AAB_UPLOAD_CHECKLIST.md`). 심사용 테스트 계정 행 누락
- m8 V7은 `-Target`/`-KeyPath` 지정과 두 번째 계정의 NOPASSWD sudo가 전제

## 범위 밖(deferred 후보)
- 운영 compose가 `KMA_WEATHER_ALERT_SERVICE_KEY`를 app에 넘기지 않음
- `infra/.env.prod.example`에 `DEIDENTIFICATION_INTERNAL_TOKEN`, `MAIL_*`, `MEDIA_AWS_*`, `MEDIA_S3_BUCKET` 누락
- Media Gateway 현행 경로(Lambda vs compose `media-gateway` 컨테이너) 표기 불명확

## AC 대조
| AC | 판정 |
|---|---|
| 1 책임 표 | 부분(보관 위치 일부 부정확 M2·m2, 관리자 웹 누락 M3, 소유자 칸은 콘솔 확인 대기) |
| 2 부재·탈퇴·교체 검증 | 미충족(정의만, 실행 기록 없음) |

## 오케스트레이터 직접 확인
M1(`envapply.sh` 키 2개, `PROTECTED_ENV`에 `GMS_KEY`), M2(`lib.sh` `SRC`/`CFG`, `envcheck.sh` `ENV_FILE`·override 순회),
M3(`AdminBootstrapRunner.java:19,37-38`), m4(`mr-verify/Jenkinsfile:31`), m5(`DEIDENTIFICATION_WORKER_API.md`),
m6(`application.yaml:270`) 근거 확인. 타이머 이름 `f104-auto-deploy.timer`, 락 `/run/lock/f104-unified-autodeploy.lock` 확인.
