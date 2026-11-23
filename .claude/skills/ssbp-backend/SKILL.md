---
name: ssbp-backend
description: 싸방팔방 Spring Boot 백엔드(Java 17, Spring Boot 3.5, JPA, QueryDSL, Flyway, Kafka, STOMP) 코드 작성 규칙. 컨트롤러·서비스·엔티티·에러 코드·응답 코드·마이그레이션·테스트를 이 프로젝트 방식으로 맞출 때 사용한다. backend-dev 에이전트가 구현 전에 읽는다. 실거래·아파트 데이터 적재(dataload, Spring Batch) 작업이면 references/batch-ingest.md도 읽는다.
---

# 싸방팔방 백엔드 규칙

루트 패키지: `backend/src/main/java/com/ssafy/ssabangpalbang/` (아래 `B/`).
들여쓰기 4칸, LF, UTF-8(`.editorconfig`). 인자가 길면 한 줄에 하나씩, 연속 들여쓰기 8칸.

## 패키지 구조

도메인별로 `controller`, `service`, `domain`(엔티티·enum), `repository`, `dto/request`,
`dto/response`가 기본이다. 필요할 때만 다음을 둔다.

| 패키지 | 용도 | 예 |
|---|---|---|
| `client` | 외부 HTTP 호출 | `apartment/dataload/client/AptTradeClient` |
| `integration` | 도메인 간·외부 연결: 이벤트, `@TransactionalEventListener`, `*Port` + 어댑터 | `fieldvisit/integration/kafka/KafkaReportRequestAdapter` |
| `port` | 다른 도메인에 접근하는 인터페이스 | `chat/port/StudyMembershipPort` |
| `event` | 프로세스 내 Spring 이벤트와 리스너 | `chat/event/ChatMessageBroadcastEvent` |
| `support` | 상태 없는 헬퍼(커서 코덱, assembler, mapper) | `community/support/PostCursorCodec` |

서비스는 명령/조회로 나눈다(`PostCommandService` / `PostQueryService`).
다른 도메인의 리포지토리를 직접 주입하지 말고 port나 이벤트를 쓴다.

## 응답과 에러

- 성공: 도메인별 `XxxResponseCode implements ResponseCode` enum에 `(code, message)`를 추가하고
  `ResponseEntity.ok(ApiResponse.success(XxxResponseCode.X_SUCCESS, response))`로 반환한다.
  생성은 `ResponseEntity.status(HttpStatus.CREATED).body(...)`. 기존 도메인의 ResponseCode
  위치(`response/`, `dto/`, `code/`)가 제각각이니 같은 도메인의 기존 파일을 찾아 거기에 추가한다.
- 실패: `B/global/error/ErrorCode.java` 단일 enum에 추가하고 `throw new BusinessException(ErrorCode.X)`.
  이름은 `DOMAIN_SUBJECT_REASON`, code 문자열은 상수명과 같게, 메시지는 공손한 한국어.
  ```java
  NOTIFICATION_NOT_FOUND(
          HttpStatus.NOT_FOUND,
          "NOTIFICATION_NOT_FOUND",
          "알림을 찾을 수 없습니다."
  ),
  ```
- 경로: 공개 API `/api/v1/...`, 내부 워커 API `/internal/v1/...`.
- Swagger: 컨트롤러에 `@Tag`, 메서드마다 `@Operation(summary, description)`,
  인증 API면 `@SecurityRequirement(name = "bearerAuth")`, `@ApiResponses`(한국어 설명). 인증 주체는
  `@AuthenticationPrincipal AuthenticatedMember member`.
- REST 계약을 바꾸면 `docs/API.md`를 같은 변경에서 갱신한다(Git 정본).

## 엔티티

- `@Getter @Entity @Table(name = "...") @NoArgsConstructor(access = AccessLevel.PROTECTED)`.
  `@Setter`, `@Builder`는 쓰지 않는다(main 코드에 0건).
- 생성은 정적 팩토리(`Post.createMemberPost(...)`) + `Objects.requireNonNull`.
  상태 변경은 의도가 드러나는 메서드(`updateTitle`, `delete(Instant now)`).
- 시간은 `Instant createdAt/updatedAt`를 각 엔티티의 `@PrePersist/@PreUpdate`에서 설정한다
  (BaseTimeEntity·JPA Auditing 없음). 시간대는 Asia/Seoul 기준.
- soft delete는 `deletedAt` 컬럼 + `isDeleted()`로 직접 처리한다(`@SQLDelete` 미사용).

## 조회

- 단순 조회는 `XxxRepository extends JpaRepository`.
- 복잡한 조회는 별도 `@Repository` 클래스 `XxxQueryRepository`에 둔다. QueryDSL(`JPAQueryFactory` +
  `Projections.constructor`)이나 `EntityManager`/`JdbcTemplate`를 쓴다. `RepositoryCustom + Impl`
  패턴은 쓰지 않는다.
- 대량 쓰기는 `XxxCommandRepository` + `Impl`(JdbcTemplate) 패턴이 있다.

## Flyway

- 위치 `backend/src/main/resources/db/migration`, 이름 `V{n}__{verb}_{snake_desc}.sql`
  (verb: add, change, enforce, remove …). 번호는 작업 시점에 최고 번호 +1을 직접 확인한다.
- 파일 첫머리에 한국어 `--` 주석으로 의도를 적는다.
- **적용된 마이그레이션은 수정하지 않는다.** 잘못됐으면 새 버전으로 고친다(V15→V35 사례).
- 기존 행을 깨지 않게: 컬럼 추가는 nullable 또는 default로, NOT NULL은 백필 후 별도 단계로.
- 테스트 프로필(H2)은 Flyway를 끄므로, 스키마 변경은 `@Tag("postgres")` 테스트로 검증한다.

## Kafka

- 프로듀서는 `*Port` 인터페이스 + `integration/kafka/Kafka*Adapter`(`KafkaTemplate<String,String>`),
  컨슈머는 `@KafkaListener(topics = "${...}")`.
- 토픽은 `application.yaml`에 설정, 이름 `domain.sub.action.v1`. 페이로드는
  `docs/contracts/*.md`가 고정 계약이다. 바꾸려면 새 버전 토픽/문서를 만든다.
- 로그에는 topic, key, studyId, sessionId만 남긴다. 페이로드 원문·토큰·본문은 남기지 않는다.

## 테스트

`backend/src/test/java/...`는 main 패키지를 그대로 따른다. 대부분 `@ActiveProfiles("test")`.

| 대상 | 방식 |
|---|---|
| 서비스 단위 | `@ExtendWith(MockitoExtension.class)` |
| 컨트롤러 | `@WebMvcTest` + `@MockitoBean` |
| 리포지토리(H2) | `@DataJpaTest`, 스키마는 `@Sql(statements = "CREATE TABLE ...")` 또는 `ddl-auto=create-drop` |
| 실제 PostgreSQL·마이그레이션 | `@Testcontainers` + `@Tag("postgres")`, `quality/Be033PostgresContainerFactory` |
| AI 계약 | `*/contract/*ContractFixtureTest` + `src/test/resources/contracts/` |

명령(`cd backend`):
- `./gradlew test --tests 'com.ssafy.ssabangpalbang.<domain>.*'` — 기본(postgres·stt-kafka-e2e 태그 제외)
- `./gradlew postgresTest` — Docker 필요, 마이그레이션·네이티브 쿼리 변경 시
- `./gradlew compileJava` — 빠른 컴파일 확인

## 코멘트와 로그

- 주석은 한국어, 밀도는 낮게. "왜"(불변식, 계약, 시간대)를 설명할 때만 단다.
- 로그는 한국어 + `[tag]` 접두사. 비밀값·토큰·개인정보·요청/응답 원문은 남기지 않는다.

## 하지 말 것

- 새 의존성 추가(스펙에 없으면). 특히 Spring Batch 도입은 batch-ingest 참조의 결정을 따른다.
- `application-*.yaml`에 실제 키 기입. 키는 `infra/.env.local` 환경변수로만 주입한다.
- 다른 레이어(`frontend/`, `ai/`) 수정.
