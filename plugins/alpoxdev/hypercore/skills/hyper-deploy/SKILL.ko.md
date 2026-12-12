---
name: hyper-deploy
description: "서비스 배포 준비를 확인하거나 설정, 배포, 실패 복구를 진행할 때 사용합니다. 배포 문서만 작성 요청에는 쓰지 않습니다."
compatibility: "파일 읽기·검색·수정과 셸이 필요합니다. 번들 준비 스크립트는 bash 3.2+, jq 1.6+, 로컬 Node.js·Rust·Python 도구 체인이 필요합니다. 배포에는 대상 CLI(railway, wrangler·cf, compose·buildx를 갖춘 docker, kamal, ssh)와 환경에 설정된 자격 증명이 필요합니다."
---

# Hyper Deploy

- **목적**: 배포 대상을 감지해 배포 전 준비를 증명하고, 비운영 또는 명시 승인된 배포·수리를 플랫폼 종료 상태와 상태 점검까지 검증한 뒤 한국어 보고서를 저장합니다.
- **쓰지 않을 때**: 애플리케이션 기능 개발, 배포 대상이 없는 CI 워크플로 작성, 문서용 배포 런북 작성, 기존 변경의 커밋·푸시·PR만 요청할 때.
- **입력**: 대상 저장소 루트, 배포·변경 환경과 서비스 이름, 환경에 준비된 플랫폼 CLI·자격 증명.
- **산출물**: 범위 안 설정·방해 요소 수정, 플랫폼 종료 상태·상태 점검 증거, `.hyper/deploy/<slug>/report.md`.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
요청한 준비 판정, 첫 설정, 배포, 설정 변경, 진단·수리를 플랫폼 종료 상태 증거와 저장된 보고서로 전달합니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 요청한 준비 판정, 첫 설정, 배포, 설정 변경, 진단·수리를 플랫폼 종료 상태 증거와 저장된 보고서로 전달합니다. |
| Trigger | 서비스 배포 준비를 확인하거나 설정, 배포, 실패 복구를 진행할 때 적용합니다. |
| Scope | 대상 감지, 모드 선택, 대상 가이드 읽기, 배포 설정·빌드 파일·재현된 방해 요소 줄 수정, 준비 스크립트와 대상 CLI 실행, `.hyper/deploy/<slug>/report.md` 작성입니다. 운영 롤백, 데이터·볼륨 작업, 리소스 삭제, 비용 증가 변경, DNS·방화벽 변경, 계정 작업은 이번 실행의 명시적 승인이 필요합니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 대상 설정 파일, 설치된 CLI `--help`/`--version`, 날짜 있는 대상 가이드 순서로 봅니다. 모든 주장은 `file:line`, 명령 출력, 배포 ID + 종료 상태를 인용합니다. |
| Tools | 파일 읽기·검색·수정과 번들 스크립트·대상 CLI용 셸입니다. 없는 CLI나 자격 증명은 실행할 명령과 함께 그 단계에서 멈추며 전역 설치·로그인·계정 생성을 스스로 하지 않습니다. |
| Loop | `preflight`와 `diagnose`는 근본 원인당 최대 세 번 시도(재개 포함 합산)하며 스크립트·CLI·상태 점검으로 판정하고 세 번째 실패는 `exhausted`로 끝납니다. `setup`, `deploy`, `change`는 단발 실행(실패 시 `diagnose` 전환)입니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 완료 근거 확보 시, 승인·자격 증명·없는 CLI 게이트에서 실행 예정 명령을 밝히고 멈췄을 때, 근본 원인이 `exhausted`일 때, 다른 산출물 형태일 때 멈춥니다. |
</instruction_contract>

<activation_examples>
적용 예: 배포 후 서비스 확인

제외 예: 배포 문서만 작성
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
`preflight`와 `diagnose`는 근본 원인당 최대 세 번 시도(재개 포함 합산)하며 스크립트·CLI·상태 점검으로 판정하고 세 번째 실패는 `exhausted`로 끝납니다. `setup`, `deploy`, `change`는 단발 실행(실패 시 `diagnose` 전환)입니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/deploy-workflow.md](rules/deploy-workflow.md)
- [rules/safety-gates.md](rules/safety-gates.md)
- [rules/validation.md](rules/validation.md)

선택한 작업에 필요한 자료

- [railway.md](references/targets/railway.md)
- [cloudflare.md](references/targets/cloudflare.md)
- [vps.md](references/targets/vps.md)
- [compose.md](references/targets/compose.md)
- [docker-image.md](references/targets/docker-image.md)
- [target-detection.md](rules/target-detection.md)
- [report-template.md](references/report-template.md)
- [preflight.md](rules/preflight.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 0입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 0 | 요청과 파일 | 대상과 시도 횟수를 찾습니다 → `scope` | 대상 루트와 기존 시도 횟수 확인 완료 | 압축 뒤 3회 상한이 초기화되거나 중복 배포가 나가는 일을 막음 |
| 1 | `scope` | 파일에서 배포 플랫폼을 찾습니다 → `platform` | 결정 파일·가이드·설치된 CLI 버전을 인용한 한국어 대상 줄 출력 | CLI 플래그 추측이나 비밀값 출력은 배포 실패와 유출을 부름 |
| 2 | `platform` | 방식과 환경, 권한을 확인합니다 → `authority` | 모드·환경·대상 정체 확인 완료 | CLI 기본값이나 연결 폴더가 승인 없이 운영 환경을 건드릴 수 있음 |
| 3 | `authority` | 배포 전 검사를 실행합니다 → `preflight` | 점검 약화 없이 최신 `PRE_DEPLOY_SUMMARY` 줄 확보 | 깨진 빌드·타입 상태에서 배포하면 불필요한 장애 롤아웃이 발생함 |
| 4 | `preflight` | 승인된 작업만 실행합니다 → `operation` | 변경 파일 저장 또는 배포 ID / 승인 대기 명령 기록 | 무제한 스트리밍 로그는 셸을 멈추게 하고 미승인 롤백·삭제는 데이터를 잃게 함 |
| 5 | `operation` | 최종 상태와 응답을 확인합니다 → `health` | 종료 상태와 상태 점검 결과 기록(3회 실패 시 `exhausted`) | 분리 업로드나 롤아웃 시작 직후 부팅·상태 점검에서 실패하는 경우가 흔함 |
| 6 | `health` | 관찰값을 저장합니다 → `report` | 디스크 보고서가 실제 실행·종료 상태와 일치하고 비밀 유출 0건 | 실행 내역, 복구 전후 신호, 승인 대기 명령을 추적 가능하게 남김 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 재개 상태를 확인하고 대상 결정 파일과 설치된 CLI 버전을 인용했으며 비밀값을 출력하지 않았는가? (예/아니오) | 1단계 |
| 2 | 쓰기 전에 프로젝트·환경·서비스/호스트를 밝혔고 운영·롤백·데이터·삭제·비용·DNS 작업을 명시 승인으로 묶었는가? (예/아니오) | 2단계 |
| 3 | `\|\| true`나 규칙 약화·번들 스크립트 수정 없이 새 `deploy-check.sh`의 `PRE_DEPLOY_SUMMARY`를 확보했는가? (예/아니오) | 3단계 |
| 4 | 모든 로그 조회에 줄 수·시간 제한을 뒀으며 이번 배포의 플랫폼 종료 상태와 상태 점검으로 성공을 확인했는가? (예/아니오) | 5단계 |
| 5 | `.hyper/deploy/<slug>/report.md`가 디스크에 존재하며(`diagnose` 전후 신호 포함) 비밀값이 없는가? (예/아니오) | 6단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: `railway up --detach` 종료 코드 0만 보고 배포 성공 보고 -> 좋은 예: 배포 ID를 기록하고 플랫폼 종료 상태와 상태 점검 엔드포인트까지 확인.
- 나쁜 예: 승인 없이 `wrangler rollback`이나 `docker compose down -v` 실행 -> 좋은 예: 데이터·볼륨 미복원(또는 삭제) 영향을 밝히고 정확한 명령을 제안한 채 승인 대기.
- 나쁜 예: `deploy-check.sh` 통과용으로 lint에 `|| true` 추가 -> 좋은 예: 재현된 방해 요소를 고치거나 실패를 있는 그대로 보고.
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
