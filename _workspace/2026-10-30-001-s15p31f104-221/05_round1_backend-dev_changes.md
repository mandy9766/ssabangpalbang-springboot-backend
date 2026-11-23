# 05 round1 backend-dev changes — S15P31F104-221

입력: `04_contract-reviewer_findings.md`의 backend 항목(m1~m3)만 처리. 커밋하지 않음.

## m1 — PENDING에서 scheduleRetention이 보존 예약을 잃는 문제 (코드 변경)
- 선택: **scheduleRetention은 STORED 뒤에만 허용**(가장 단순한 쪽). PENDING이면 `IllegalStateException`
  ("scheduleRetention requires a STORED residence evidence file", 값 없음)을 던지고 행은 바뀌지 않는다(트랜잭션 롤백).
  새 ErrorCode는 추가하지 않았다. 218 내부 호출 순서 위반(프로그래밍 오류)이라 REST로 노출될 일이 없다는 판단이다.
  DESTROYED는 기존대로 변화 없음, 없는 ID는 기존대로 404 `RESIDENCE_EVIDENCE_NOT_FOUND`.
- 변경 파일:
  - `backend/src/main/java/com/ssafy/ssabangpalbang/residenceevidence/service/ResidenceEvidenceFileService.java` — `scheduleRetention`이 잠근 행의 상태를 보고 PENDING이면 거부. Javadoc에 "STORED 뒤에만" 명시.
  - `backend/src/test/java/com/ssafy/ssabangpalbang/residenceevidence/ResidenceEvidencePostgresTest.java` — 테스트 `업로드_확인_전_심사_확정은_거부하고_확인_뒤에는_보존_예약이_남는다` 추가(PENDING 거부·행 불변 → confirm → scheduleRetention → `RETENTION_EXPIRED`, `decidedAt + 30d` 유지).
- **다른 레이어 요청(문서)**: 218용 계약(B-5) 문구에 "`scheduleRetention`은 `confirmUpload`로 STORED가 된 뒤에만 부른다. PENDING이면 `IllegalStateException`"을 추가해 주세요. `confirmUpload`는 여전히 `UPLOAD_ABANDONED` 예약만 지우므로 취소·탈퇴 예약은 STORED 뒤에도 남는다.

## m3 — 탈퇴 파기 사유 규칙 (코드 변경 없음)
`03_backend-dev_changes.md` 결정 4 아래에 실제 규칙을 한 줄로 확정 표기했다:
탈퇴 파기는 미파기 행마다 `destroy_after = LEAST(COALESCE(destroy_after, now), now)`, 사유는 `destroy_after`가 없거나 now보다 늦을 때만 `MEMBER_PURGED`, 이미 now 이전 예약이면 시각·사유 유지(`MemberDataPurgeRepository#markResidenceEvidenceForDestruction`). 문서 문구 맞춤은 문서 에이전트 담당.

## m2 — confirm 경합 뒤 최종 키 삭제 실패 시 고아 객체 (코드 변경 없음)
D9 저장소 prefix 대조 절차로 문서화(문서 에이전트 담당). 해당 경로는 `ResidenceEvidenceFileService#deleteQuietly`이고 로그는 `fileId`·예외 클래스만 남긴다.

## 검증 (`cd backend`)
| 명령 | 결과 |
|---|---|
| `./gradlew compileJava compileTestJava` | 성공 |
| `./gradlew test --tests '*ResidenceEvidence*'` | Properties 10, Gateway 9, AdminHttp 11, AdminDisabledHttp 1 — 모두 0 failures |
| `./gradlew postgresTest --tests '*ResidenceEvidencePostgresTest'` (Docker 실행 중) | 8 tests(기존 7 + 신규 1), 0 failures |

`MemberWithdrawalPostgresTest`는 이번 변경과 무관해서(탈퇴 SQL 미변경) 다시 돌리지 않았다. 전체 `./gradlew test`도 다시 돌리지 않았다.
