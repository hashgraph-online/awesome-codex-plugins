---
name: hyper-database
description: "데이터베이스 스키마, 마이그레이션, 질의, 인덱스나 운영 절차를 설계하고 점검할 때 사용합니다. 파일 데이터 집계 요청에는 쓰지 않습니다."
compatibility: "대상 저장소의 파일 읽기·검색 권한과 `.hyper/database/` 쓰기 권한이 필요합니다. 번들 감지 스크립트는 bash 3.2+와 jq 1.6+가 필요합니다. EXPLAIN, 마이그레이션 린터, 복구 시험에는 로컬·일회용 DB에 붙는 엔진 클라이언트가 필요하며 운영 DB 접근은 게이트로 제한합니다."
---

# Hyper Database

- **목적**: 저장소의 데이터베이스 엔진을 감지하고 접근 패턴과 실측 실행 계획을 근거로 스키마·마이그레이션·쿼리·DBA 운영을 설계·리뷰해 검증된 한국어 보고서를 저장합니다.
- **쓰지 않을 때**: 데이터 계층 변경 없는 애플리케이션 코드 수정, 단발 데이터셋 집계 질의, 일반 DB 개념 글 작성, 기존 변경의 커밋·푸시만 요청할 때.
- **입력**: 대상 저장소 또는 스키마·쿼리 파일, 접근 패턴과 데이터 규모 제약, 데이터베이스 작업 목표.
- **산출물**: 무중단 기준을 지킨 스키마·마이그레이션·쿼리 수정(쓰기 모드) 및 `.hyper/database/<slug>/report.md`.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
요청한 모델, 마이그레이션, 튜닝 쿼리, 엔진 선택, 운영 계획, 리뷰를 저장소 근거로 검증하고 보고서와 함께 전달합니다.
</purpose>

<routing_rule>
요청한 결과물이 데이터 모델·스키마, DDL·마이그레이션, 실행 계획 기반 인덱스·쿼리 변경, 엔진 선택, DB 설정, 운영 런북, 또는 이에 대한 리뷰일 때 사용합니다.

| 감지된 엔진 | 엔진 가이드 |
|---|---|
| PostgreSQL(pgvector, PostGIS, TimescaleDB 포함) | [engines/postgres.md](engines/postgres.md) |
| MySQL, MariaDB, Percona Server | [engines/mysql.md](engines/mysql.md) |
| SQLite, libSQL, Cloudflare D1 | [engines/sqlite.md](engines/sqlite.md) |
| Redis와 Valkey | [engines/redis-valkey.md](engines/redis-valkey.md) |
| MongoDB | [engines/mongodb.md](engines/mongodb.md) |
| Amazon DynamoDB | [engines/dynamodb.md](engines/dynamodb.md) |
| Apache Cassandra와 ScyllaDB | [engines/cassandra-scylla.md](engines/cassandra-scylla.md) |
| Vitess, PlanetScale, CockroachDB, TiDB, YugabyteDB, Neon, Supabase, Turso | 와이어 프로토콜 가이드 다음에 [engines/distributed-sql.md](engines/distributed-sql.md) |
| ClickHouse, 시계열, 벡터, 검색 엔진 | [engines/analytical-and-special.md](engines/analytical-and-special.md) |

다음 경우에는 쓰지 않습니다.

- 테이블, 컬럼, 인덱스, 키 패턴, 쿼리 형태, DB 설정을 바꾸지 않는 애플리케이션 코드·API·화면 작업
- 데이터 저장·제공 구조 변경이 아니라 쿼리로 답하는 대시보드, BI 보고서, 데이터셋 분석
- 데이터베이스에 관한 일반 글이나 재사용 스킬 폴더 작성, 또는 이미 있는 변경의 커밋·푸시·PR 전용 요청
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 요청한 모델, 마이그레이션, 튜닝 쿼리, 엔진 선택, 운영 계획, 리뷰를 저장소 근거로 검증하고 보고서와 함께 전달합니다. |
| Trigger | 데이터베이스 스키마, 마이그레이션, 질의, 인덱스나 운영 절차를 설계하고 점검할 때 적용합니다. |
| Scope | 엔진 감지, 모드 선택, 엔진 무관 규칙과 엔진 가이드 읽기, 범위 내 스키마·마이그레이션·쿼리·인덱스·설정·테스트 파일 수정, 검증, `.hyper/database/<slug>/report.md` 작성입니다. 공유·스테이징·운영 DB 구문 실행, 데이터 삭제, 결제 작업은 이번 요청에서 명시하지 않으면 범위 밖입니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 대상 스키마·마이그레이션·쿼리·설정·실행 계획을 먼저 보고 이 패키지의 규칙과 날짜가 붙은 엔진 가이드를 봅니다. 모든 발견 사항은 `file:line`, 명령 출력, 규칙 ID를 인용합니다. |
| Tools | 파일 읽기·검색·수정과 `scripts/detect-engines.sh`·일회용 엔진 클라이언트·ORM 마이그레이션 도구·린터용 셸입니다. 실행 도구가 없으면 `passed`가 아니라 `not run`으로 적습니다. |
| Loop | `design`, `change`, `tune`에서만 최대 두 번 수리 패스를 돌며 회귀 없이 critical·high 실패 수를 줄일 때만 유지합니다. `review`, `choose`, `operate`는 단발 실행입니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 범위 안 critical·high 항목을 모두 고쳐 재검증했거나 막힘 사유와 함께 보고했을 때, 또는 자격 증명·비일회용 DB 구문·파괴적 명령·유료 리소스·수리 한도 소진에 도달했을 때 멈춥니다. |
</instruction_contract>

<activation_examples>
적용 예: 스키마 마이그레이션 검토

제외 예: 파일 데이터 집계
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
`design`, `change`, `tune`에서만 최대 두 번 수리 패스를 돌며 회귀 없이 critical·high 실패 수를 줄일 때만 유지합니다. `review`, `choose`, `operate`는 단발 실행입니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/engine-detection.md](rules/engine-detection.md)
- [rules/database-workflow.md](rules/database-workflow.md)
- [rules/validation.md](rules/validation.md)

선택한 작업에 필요한 자료

- [report-template.md](references/report-template.md)
- [data-modeling.md](rules/data-modeling.md)
- [schema-changes.md](rules/schema-changes.md)
- [operations.md](rules/operations.md)
- [migration-tooling.md](references/migration-tooling.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 0입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 0 | 요청과 파일 | 대상과 이전 작업을 찾습니다 → `scope` | 대상 경로와 이전 상태 기록 완료 | 압축 뒤 중복 마이그레이션 생성이나 발견 사항 누락을 막음 |
| 1 | `scope` | 엔진별로 식별합니다 → `engine` | 엔진마다 파일·신호를 인용한 한국어 라우팅 줄 출력 | 엔진·ORM을 추측하면 잘못된 DDL과 테이블 잠금 사고가 남 |
| 2 | `engine` | 접근 패턴과 방식을 적습니다 → `mode` | 모드와 접근 패턴 입력 명시(또는 질문 1회) | 접근 패턴 없이 스키마·인덱스를 잡으면 엉뚱한 쿼리를 최적화함 |
| 3 | `mode` | 엔진에 맞춰 검사합니다 → `rules` | 모든 항목에 규칙 ID, 심각도, 근거, 수정안 기록 | 기억에만 의존하면 엔진별 잠금·일관성 함정을 놓침 |
| 4 | `rules` | 쓰기 권한과 잠금을 확인합니다 → `change` | 잠금·재작성 범위·되돌리기가 명시된 변경 파일 저장 | 대규모 테이블 오프라인 재작성이나 비가역 DDL은 장애를 일으킴 |
| 5 | `change` | 일회용 대상에서 검증합니다 → `verification` | 비일회용 DB 실행 없이 모든 확인 상태 기록 완료 | 미측정 성능 주장이나 실DB `EXPLAIN ANALYZE`는 데이터 변경 위험이 있음 |
| 6 | `verification` | 변경과 보고서를 대조합니다 → `report` | 디스크 보고서가 변경 파일과 일치하고 비밀 노출 0건 | 후속 실행·리뷰를 위한 DBA 수준 추적성을 보장함 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | `detect-engines.sh`를 실행하고 라우팅한 모든 엔진에 실제 읽은 파일과 신호를 인용했는가? (예/아니오) | 1단계 |
| 2 | 스키마·인덱스 결정 전에 접근 패턴·규모·불변 조건을 밝혔으며(또는 1회 질문) `review` 모드는 수정을 하지 않았는가? (예/아니오) | 2단계 |
| 3 | 데이터가 있는 테이블의 모든 변경이 `rules/schema-changes.md`에 따라 잠금·재작성 영향·되돌리기를 명시했는가? (예/아니오) | 4단계 |
| 4 | 승인 없이 공유·스테이징·운영 DB에 구문(`EXPLAIN ANALYZE` 포함)을 실행하지 않았고 미실행 점검을 `not run`으로 표기했는가? (예/아니오) | 5단계 |
| 5 | `.hyper/database/<slug>/report.md`가 디스크에 존재하며 규칙 ID·운영 영향이 담기고 비밀·고객 행이 없는가? (예/아니오) | 6단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: 대형 테이블에 `ALTER TABLE orders ADD COLUMN status TEXT NOT NULL`을 바로 넣고 안전하다고 선언 -> 좋은 예: `rules/schema-changes.md`의 확장-백필-수축 단계를 쓰고 잠금 종류·배치 백필·되돌리기를 기록.
- 나쁜 예: 스테이징 DB에 `EXPLAIN ANALYZE DELETE ...` 실행 -> 좋은 예: `EXPLAIN ANALYZE`는 실제 구문을 실행하므로 `EXPLAIN`만 쓰거나 로컬 일회용 인스턴스에서 검증.
- 나쁜 예: DB 클라이언트가 없는데 검증을 `passed`로 기록 -> 좋은 예: 정적 린터 결과만 적고 런타임 확인은 사유와 함께 `not run`으로 표시.
</forbidden>

<validation>
- [ ] 대상과 방식이 일치합니다.
- [ ] 각 단계의 근거를 구분했습니다.
- [ ] 필수 산출물이 있고 전용 검사를 통과했습니다.
- [ ] 미확인 항목을 밝히고 정해진 종료 조건을 지켰습니다.
</validation>

## Sources

> Checked 2026-12-12.

`rules/execution.ko.md`, `assets/runtime/check-steps.jq`, `instructions/harness-engineering/references/skill-common-rules.ko.md` (LOCAL)
