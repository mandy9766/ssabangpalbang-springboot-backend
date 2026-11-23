# 수정 라운드 1 — backend-dev 변경 (S15P31F104-157)

대상: 04_contract-reviewer_findings.md M2만. 다른 지적(M1, M3, m1~m5)은 손대지 않음.

## 변경 파일

- `docs/BATCH_INGEST.md` 7절
  - 경고 박스를 둘로 나눔.
    - 기존 `dataload-tx` 프로필: V38 배포 이후 163에서 제거될 때까지 실행 금지(정리·재적재 후에도 금지).
      이유로 옛 키(`sggCd|umdCd|aptSeq|날짜|면적|층|가격`)가 새 `dedup_key`와 겹치지 않아 중복 INSERT됨을 명시.
    - `TransactionSyncJob`: 4단계 정리 SQL 전에는 실행 금지(기존 의미 유지).
  - 1단계(배포)에 "`dataload-tx`는 163에서 제거될 때까지 실행하지 않는다" 추가.
- `docs/ERD.md` "V38 적용 시 기존 데이터"
  - "그 전에 실거래 적재를 실행하지 않는다" → "정리 전에는 `TransactionSyncJob`을 실행하지 않는다"로 한정.
  - `dataload-tx`는 V38 배포 이후 163 제거 전까지 실행 금지(재적재 완료 후에도) 항목과 이유를 별도 bullet로 추가.

## 테스트

문서만 변경, 코드 변경 없음 → 테스트 실행하지 않음.
