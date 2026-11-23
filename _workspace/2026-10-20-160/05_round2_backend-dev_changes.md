# S15P31F104-160 후속 수정(round 2) — backend-dev 변경 보고

대상: 오케스트레이터 지시 3항목(API.md·deferred-work 갱신, 쌍둥이 거래 결정성(m1 포함), 롤백 테스트(m3)).
하지 않은 것: m2(저장·결손 동시 키), 5번(한도 초과 즉시 중단), 159 미결정 사항, `.claude/` 하위, 스펙 frozen 블록.
161이 고친 `TransactionSyncWriter`·`TransactionUpsertRepository`·재처리 코드는 동작을 바꾸지 않았다(Writer는 주석만).
로컬 Postgres 컨테이너에 붙지 않았다(Testcontainers만). 시작 전 다른 세션의 Gradle 테스트 실행기가 없는 것을 확인했다.

## 1. 변경 파일

| 경로 | 설명 |
|---|---|
| `docs/API.md` (실거래 목록 조회 `/api/v1/apartments/{apartmentId}/transactions`) | "고유 식별값 또는 복합 유니크 조건"·"최신 정정 데이터" 2줄을 현재 구현 기준 4줄로 교체: dedup_key 구성(`aptSeq\|계약일\|면적 소수2자리\|층\|aptDong`, 가격·해제 제외, 쌍둥이 1행 한계), 가격 정정은 같은 행 `price` 갱신, 해제는 같은 행 `is_canceled=true`·`canceled_date` 갱신 후 목록 제외, **"재적재(BATCH_INGEST 7절 정리 SQL 후 TransactionSyncJob) 이후 적용"** 단서. 같은 절 하단 "원천 거래 식별값 관리"·"해제 데이터 수집 시 제외" 2줄에 "(재적재 이후 적용)"과 dedup_key 참조만 추가. 응답 필드·REST 계약 변경 없음 |
| `docs/deferred-work.md` | "실거래 Writer의 upsert 전에 청크 안에서 같은 dedup_key 항목을 먼저 병합한다(160)" 항목 1개만 삭제 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TradeDuplicateResolver.java` | 신규(package-private). Partition 응답 전체에서 같은 dedup_key로 정규화되는 거래를 안정 정렬해 마지막 1건을 고르고, 쌍둥이 자리마다 그 1건을 넣은 같은 크기·같은 순서 목록을 돌려준다. 결손 대상(키 불가·숫자 오류)은 그대로 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TradeItemReader.java` | `open`에서 `TradeDuplicateResolver.resolve(result.items())`를 거쳐 내보냄. 클래스 주석 보강 |
| `backend/src/main/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncWriter.java` | 주석만(Chunk 내 "마지막 1건"의 값은 Reader가 Partition 단위로 정한다). 로직 변경 없음 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TradeItemReaderTest.java` | 신규 6건: 쌍둥이 없음(항목·순서·page_count 그대로), 순서 무관 가격 큰 쪽, 해제되지 않은 거래 우선, 둘 다 해제면 가격 큰 쪽, 가격·해제 같으면 원문 필드로 결정, 결손 대상은 안 바꿈 |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncJobPostgresTest.java` | 기존 "같은 Chunk 중복" 테스트를 새 규칙(285000 남음)으로 바꾸고 응답 순서를 뒤집은 재수집이 `inserted=0, updated=0`인지 추가 확인. 신규 "쌍둥이가 Chunk 경계(1,000번째·1,001번째)에 걸려도 `inserted=1000, updated=0`, 순서를 뒤집은 재수집도 `updated=0`, 가격 285000" |
| `backend/src/test/java/com/ssafy/ssabangpalbang/batch/transaction/TransactionSyncWriterPostgresTest.java` | 롤백 테스트 재작성(아래 4절) |
| `docs/BATCH_INGEST.md` | 3.1 알려진 한계에 "남는 1건 규칙은 10.5", 10.1 Reader 행에 쌍둥이 처리, 10.5에 정렬 규칙·Chunk 경계 동작·결손 대상 제외·매칭 필드가 다른 쌍둥이 동작, 10.6 `matched/inserted/updated` 문구, 10.7 반올림 한계에 "나머지 쌍둥이 값은 저장 안 됨" |

`TradeNormalizerTest`·`TransactionSyncProcessorTest`: 정규화·처리 동작이 바뀌지 않아 수정하지 않았다(쌍둥이가 같은 키가 되는 것은 기존 `가격은_키에_들어가지_않는다`·`반올림하면_같아지는_면적은…`이 이미 검증).

## 2. 항목별 완료 여부

| 항목 | 상태 |
|---|---|
| 1. API.md 실거래 목록 중복·정정·해제 문구 + 재적재 단서, deferred-work 160 항목 삭제 | 완료 |
| 2. 쌍둥이 거래 결정성 + Partition 단위(m1) + 문서·테스트 | 완료 |
| 3. Writer 롤백 테스트가 실제 롤백을 검증하도록(m3) | 완료 |

## 3. 쌍둥이 결정성 — 고른 방법과 근거

**규칙**: 같은 dedup_key 거래를 (1) 해제 거래가 앞·해제되지 않은 거래가 뒤 (2) 가격 오름차순 (3) 해제일 오름차순(NULL 앞) (4) 원문 17개 필드 문자열 사전순으로 정렬한 **마지막 1건**을 남긴다. 결과적으로 "해제되지 않은 거래 중 가격이 가장 큰 거래"(모두 해제면 가격이 가장 큰 해제 거래)다. (4)까지 같으면 원문이 완전히 같아 어느 쪽이어도 결과가 같으므로 전순서다.

**적용 위치·방식**: Reader가 `open`에서 Partition 전체를 이미 메모리에 올리므로(스펙 Design Notes ③) 여기서 Partition 단위로 정한다. 쌍둥이를 버리지 않고 각 자리에 남는 1건을 넣어 내보낸다.
- 항목 수가 그대로라 `fetched = matched + gap`, "합쳐진 건은 matched에 포함"(frozen)이 유지된다. 같은 Chunk면 Writer가 기존대로 마지막 1건만 UPSERT(값이 모두 같음) → `matched=2, inserted=1`(AC 그대로).
- Chunk 경계에 걸리면 두 Chunk가 같은 값을 쓰므로 두 번째는 `IS DISTINCT FROM` 거짓 → 변경없음. 첫 수집 `updated=0`, 순서가 바뀐 재수집도 `updated=0`(계약검토 m1 해소).
- Writer·UPSERT SQL·Processor는 바꾸지 않았다 → 161 재처리(`TransactionGapReprocessor`가 같은 Upsert 저장소 사용)에 영향 없음.

**사용자 지시·스펙과의 관계**: frozen "같은 Chunk 안에 같은 dedup_key가 2건 이상이면 마지막 1건만 UPSERT한다"는 그대로 지켜진다. 바뀐 것은 "마지막"의 기준이 비결정적인 API 응답 순서에서 결정적인 정렬 순서로 정해졌다는 점뿐이며, frozen 블록·I/O 매트릭스·AC와 충돌하는 문장은 없다(매트릭스 "Chunk 내 중복 키: UPSERT 1건, matched에 2 포함", "면적 반올림 충돌: 1건으로 합쳐짐" 모두 유지). 그래서 중단하지 않았다.
- 가격 큰 쪽만 고르는 규칙보다 해제 여부를 먼저 본 이유: 쌍둥이 중 하나만 해제된 경우 해제 거래가 남으면 실거래 목록(`is_canceled=false`만 노출)에서 살아 있는 거래까지 사라진다. 해제되지 않은 거래를 남기는 편이 화면 정보 손실이 작다.
- 정렬 대상은 정규화에 성공한 항목(`Normalized`)만이다. `PARSE_ERROR`·`INVALID_FIELD`(RAW) 항목은 바꾸지 않아 결손 분류·payload가 그대로다.

**알려진 부수 효과(문서 10.5에 기록)**: 같은 키의 쌍둥이 중 매칭 필드(단지명·도로명 등)가 서로 다르면 남는 1건의 매칭 결과를 함께 따른다(이전에는 하나는 저장·하나는 결손이 될 수 있었음). 같은 키는 `aptSeq`가 같아 실제로는 드물다. m2(같은 Chunk에서 저장과 `PARSE_ERROR` 결손이 같은 키로 나오는 경우)는 결손 대상을 건드리지 않으므로 그대로다.

## 4. 롤백 테스트(m3)

`TransactionSyncWriterPostgresTest.Chunk_기록이_실패하면_거래_결손_해결_카운터가_모두_롤백된다`:
- 실패 지점을 Writer의 **마지막 단계(원장 카운터 누적)**로 옮겼다. 테스트에서만 `transaction_ingest_task`에 `CHECK (fetched_count <= 1) NOT VALID` 제약을 걸고(161 JobPostgres 테스트의 제약 주입과 같은 방식), `finally`에서 제거한다.
- Chunk는 결손 1건 + UPSERT 1,001건(`MAX_ROWS_PER_STATEMENT + 1` → **UPSERT 문장 2개**) → 결손 해결(KEY의 PENDING → RESOLVED) → 결손 기록(`T160-9|x`)이 모두 실행된 뒤 원장 UPDATE에서 실패한다.
- 검증: 예외가 `DataIntegrityViolationException`이고 메시지에 제약 이름 포함, `apartment_transaction` 0행(두 문장 모두 롤백), KEY 결손 PENDING(해결 롤백), `T160-9|x` 결손 없음(기록 롤백), 원장 카운터가 첫 쓰기 값(fetched 1·matched 0·inserted 0·gap 1) 그대로.
- 트랜잭션이 깨져 각 문장이 자동 커밋되면 행 1,001개·RESOLVED·새 결손이 남아 실패한다.

## 5. 실행한 명령과 결과 (`cd backend`)

| 명령 | 결과 |
|---|---|
| `./gradlew compileJava compileTestJava` | 성공 |
| `./gradlew test --tests 'com.ssafy.ssabangpalbang.batch.*' --tests 'com.ssafy.ssabangpalbang.apartment.dataload.*'` | 23개 클래스 220건, 실패 0 · 오류 0 · 건너뜀 0 (신규 `TradeItemReaderTest` 6건 포함) |
| `./gradlew postgresTest --tests '*TransactionSync*' --tests '*TransactionGapReprocessor*'` | `TransactionSyncJobPostgresTest` 17, `TransactionSyncWriterPostgresTest` 10, `TransactionGapReprocessorPostgresTest` 18 — 모두 통과 |
| `./gradlew test` (전체 기본) | **BUILD SUCCESSFUL**, 359개 클래스 2,448건, 실패 0 · 오류 0 · 건너뜀 37 |
| `./gradlew postgresTest` (전체) | **BUILD SUCCESSFUL**, 44개 클래스 213건, 실패 0 · 오류 0 · 건너뜀 0 (이전 212건 + Chunk 경계 쌍둥이 테스트 1건) |

집계는 `build/test-results/{test,postgresTest}` XML(이번 실행 산출)에서 셌다. Docker 엔진 정상(29.9.1), Testcontainers로만 실행.

## 6. 남은 이슈·요청

- m2(같은 Chunk에서 같은 키가 저장과 결손으로 함께 나오는 경우), 5번(한도 초과 즉시 중단)은 지시대로 손대지 않았다.
- `.claude/skills/ssbp-backend/references/batch-ingest.md`(m4, 담당 경로 밖)에 쌍둥이 결정 규칙(10.5)도 반영이 필요하다.
- 실제 공공데이터 응답에서 쌍둥이 빈도는 확인하지 못했다(mock 데이터만).
