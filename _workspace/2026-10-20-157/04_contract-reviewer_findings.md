# 계약·스펙 검토 (S15P31F104-157) — contract-reviewer 보고 요약 (오케스트레이터가 저장)

BLOCKER 0 / MAJOR 3 / MINOR 5. V38 DDL·V39 원본(sha256 일치)·설정·파괴적 SQL 없음·비밀값 없음·Be033 매니페스트·AC 9개 모두 통과.

## MAJOR
- M1 데모 초기화(DemoSeedResetService.java:36-43, 82-83)가 보존 목록 밖 테이블을 TRUNCATE CASCADE → V38 신규 4개 테이블·batch_*가 함께 비워짐. apartment_match_rule.created_by→member FK 때문에 보존 목록만으로는 못 막음. 해결은 FK 변경(스펙 Ask First)이거나 demoseed 별도 처리 → 사람 결정 필요(158/207 이월 가능).
- M2 docs/BATCH_INGEST.md:179-180, docs/ERD.md:319-321: dataload-tx 실행 금지가 "정리 전"으로만 적힘. V38 배포 이후 163 제거 전까지 금지로 수정 필요(옛 키 TransactionFieldMapper.java:73-75와 새 키가 달라 중복 행 발생).
- M3 BATCH_INGEST.md:54,60: aptSeq 빈 값일 때 키 규칙 누락(서로 다른 미등록 단지가 같은 키로 덮어씀). "aptSeq 비면 INVALID_FIELD 결손 + RAW: 키" 추가 권장 → 사람 확인 필요.

## MINOR
- m1 길이 초과 시 gap_key(VARCHAR 200)·apt_dong(30)·apt_seq(20) 처리 규칙 불일치 → RAW: 키 명시.
- m2 같은 키 2건이 한 upsert 문에 들어가면 SQLSTATE 21000 → 청크 내 선병합 지침(160).
- m3 docs/API.md:21296-21297이 미구현 동작을 현재형으로 기술 → "(160·재적재 이후)" 주석.
- m4 정리~재적재 사이 비는 화면이 문서에 일부만 기재(BATCH_INGEST.md:207).
- m5 157과 무관한 .gitignore 변경 혼재(하네스 경로 무시 규칙).

## 범위 밖
- Be033ErdV7ConstraintPostgresTest가 HEAD에서도 실패(member_review_tag 매니페스트 3줄 누락).
- 스펙 Manual check(로컬 DB 복제본 건수 확인) 미실행, Testcontainers로 대체.
