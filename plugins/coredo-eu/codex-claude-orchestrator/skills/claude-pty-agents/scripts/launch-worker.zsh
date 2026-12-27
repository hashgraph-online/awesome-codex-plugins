#!/usr/bin/env zsh
set -euo pipefail

usage() {
  print -u2 -- "usage: launch-worker.zsh <absolute-worktree-root> [--idle | --resume <worker-uuid> | --successor-of <rotated-uuid>]"
  exit 64
}

script_dir=${0:A:h}
skill_dir=${script_dir:h}
source "$script_dir/runtime-lib.zsh"

(( $# == 1 || $# == 2 || $# == 3 )) || usage
[[ "$1" == /* && -d "$1" ]] || usage

mode="new"
idle_mode=0
session_uuid=""
predecessor_uuid=""
if (( $# == 2 )); then
  [[ "$2" == "--idle" ]] || usage
  idle_mode=1
elif (( $# == 3 )); then
  cco_is_uuid "$3" || usage
  case "$2" in
    --resume)
      mode="resume"
      session_uuid="${3:l}"
      ;;
    --successor-of)
      predecessor_uuid="${3:l}"
      ;;
    *) usage ;;
  esac
fi

cco_init

[[ ! -e "$CCO_DISABLED_MARKER" ]] || cco_die 78 "CLAUDE_AGENTS_DISABLED: $CCO_DISABLED_MARKER"

codex_thread_id=${CODEX_THREAD_ID:-}
[[ -n "$codex_thread_id" ]] || cco_die 69 "CODEX_THREAD_ID_MISSING"
thread_hash=$(cco_hash "$codex_thread_id")
root=$(cco_canonical_root "$1") || usage
cd -P -- "$root"
path_hash=$(cco_hash "$root")

claude_bin=$(command -v claude 2>/dev/null) || cco_die 69 "CLAUDE_NOT_FOUND"
zsh_bin=$(command -v zsh 2>/dev/null) || cco_die 69 "ZSH_NOT_FOUND"
prompt_file="$skill_dir/assets/worker-system-prompt.txt"
agents_file="$skill_dir/assets/worker-agents.json"
subagent_hook="$script_dir/worker-subagent-contract.zsh"
agent_router="$script_dir/worker-agent-router.zsh"
compaction_counter="$script_dir/worker-compaction-counter.zsh"
stage_guard="$script_dir/worker-stage-guard.zsh"
[[ -r "$prompt_file" ]] || cco_die 66 "WORKER_PROMPT_MISSING: $prompt_file"
[[ -r "$agents_file" ]] || cco_die 66 "WORKER_AGENTS_MISSING: $agents_file"
[[ -x "$subagent_hook" ]] || cco_die 66 "WORKER_SUBAGENT_HOOK_MISSING: $subagent_hook"
[[ -x "$agent_router" ]] || cco_die 66 "WORKER_AGENT_ROUTER_MISSING: $agent_router"
[[ -x "$compaction_counter" ]] || cco_die 66 "WORKER_COMPACTION_COUNTER_MISSING: $compaction_counter"
[[ -x "$stage_guard" ]] || cco_die 66 "WORKER_STAGE_GUARD_MISSING: $stage_guard"

[[ -t 0 && -t 1 ]] || cco_die 69 "PTY_REQUIRED"
worker_group=$(cco_process_group $$)
[[ "$worker_group" == <-> && "$worker_group" -gt 1 && "$worker_group" == "$$" ]] || \
  cco_die 69 "PTY_PROCESS_GROUP_ISOLATION_REQUIRED: pid=$$ pgid=${worker_group:-unknown}; invoke the launcher as the PTY command or with exec"

parent_model=${CODEX_CLAUDE_PARENT_MODEL:-claude-opus-5-6}
parent_effort=${CODEX_CLAUDE_PARENT_EFFORT:-high}
parent_route_class=${CODEX_CLAUDE_PARENT_ROUTE_CLASS:-ordinary}
parent_route_reason=${CODEX_CLAUDE_PARENT_ROUTE_REASON:-bounded_local_outcome}
stage_warn_requests=${CODEX_CLAUDE_STAGE_WARN_REQUESTS:-32}
stage_max_requests=${CODEX_CLAUDE_STAGE_MAX_REQUESTS:-64}
stage_warn_parent_calls=${CODEX_CLAUDE_STAGE_WARN_PARENT_TOOL_CALLS:-128}
stage_max_parent_calls=${CODEX_CLAUDE_STAGE_MAX_PARENT_TOOL_CALLS:-256}
stage_warn_cache=${CODEX_CLAUDE_STAGE_WARN_CACHE_READ_TOKENS:-131072}
stage_max_cache=${CODEX_CLAUDE_STAGE_MAX_CACHE_READ_TOKENS:-262144}
stage_warn_seconds=${CODEX_CLAUDE_STAGE_WARN_SECONDS:-600}
stage_max_seconds=${CODEX_CLAUDE_STAGE_MAX_SECONDS:-1200}
max_busy=${CODEX_CLAUDE_MAX_BUSY_WORKERS:-2}
[[ "$max_busy" == <-> && "$max_busy" -ge 1 && "$max_busy" -le 2 ]] || cco_die 64 "INVALID_MAX_BUSY_WORKERS"
runtime_schema="5"
legacy_subagent_model=""

if [[ "$mode" == "new" ]]; then
  for stage_limit in \
    "$stage_warn_requests" "$stage_max_requests" "$stage_warn_cache" \
    "$stage_max_cache" "$stage_warn_seconds" "$stage_max_seconds" \
    "$stage_warn_parent_calls" "$stage_max_parent_calls"; do
    [[ "$stage_limit" == <-> ]] || cco_die 64 "INVALID_STAGE_HEALTH_POLICY"
  done
  (( stage_max_requests == 0 || stage_warn_requests < stage_max_requests )) || cco_die 64 "INVALID_STAGE_HEALTH_POLICY"
  (( stage_max_cache == 0 || stage_warn_cache < stage_max_cache )) || cco_die 64 "INVALID_STAGE_HEALTH_POLICY"
  (( stage_max_seconds == 0 || stage_warn_seconds < stage_max_seconds )) || cco_die 64 "INVALID_STAGE_HEALTH_POLICY"
  (( stage_max_parent_calls > 0 && stage_warn_parent_calls < stage_max_parent_calls )) || cco_die 64 "INVALID_STAGE_HEALTH_POLICY"
fi

if [[ "$mode" == "new" ]]; then
  if command -v uuidgen >/dev/null 2>&1; then
    session_uuid=$(uuidgen | tr '[:upper:]' '[:lower:]')
  elif [[ -r /proc/sys/kernel/random/uuid ]]; then
    session_uuid=$(</proc/sys/kernel/random/uuid)
  else
    cco_die 69 "UUID_TOOL_NOT_FOUND"
  fi
fi

base=${root:t}
safe_base=$(print -rn -- "$base" | LC_ALL=C tr -cs 'A-Za-z0-9' '-' | sed 's/^-*//; s/-*$//')
[[ -n "$safe_base" ]] || safe_base="repo"
safe_base=${safe_base[1,28]}
worker_name="codex-pty-${safe_base}-${path_hash[1,8]}-${session_uuid[1,8]}"
registration="$CCO_SESSION_ROOT/$session_uuid"
# The lease is keyed by this session UUID. The global gate atomically reserves
# root and shared capacity before READY; assignment later upgrades that
# reservation from access:none to access:write. Foreign and standalone Claude
# processes are never inspected.
lease="$CCO_LEASE_ROOT/$session_uuid"

context_threshold="$CCO_CONTEXT_COMPACTION_THRESHOLD"
cco_acquire_gate || cco_die $? "CLAUDE_GATE_BUSY: $CCO_GATE_LOCK"
gate_held=1
cleanup_gate() {
  if (( ${gate_held:-0} == 1 )); then
    cco_release_gate
    gate_held=0
  fi
}
trap 'cleanup_gate' EXIT
trap 'cleanup_gate; exit 129' HUP
trap 'cleanup_gate; exit 130' INT
trap 'cleanup_gate; exit 143' TERM

[[ ! -e "$CCO_DISABLED_MARKER" ]] || cco_die 78 "CLAUDE_AGENTS_DISABLED: $CCO_DISABLED_MARKER"
/bin/mkdir -p -- "$CCO_LEASE_ROOT"
if [[ -e "$CCO_SESSION_ROOT" || -L "$CCO_SESSION_ROOT" ]]; then
  [[ -d "$CCO_SESSION_ROOT" && ! -L "$CCO_SESSION_ROOT" ]] || cco_die 70 "CLAUDE_LAUNCH_REGISTRATION_AMBIGUOUS: root=$root"
else
  /bin/mkdir -- "$CCO_SESSION_ROOT" || cco_die 75 "CLAUDE_SESSION_ROOT_ACQUIRE_FAILED"
  /bin/chmod 700 "$CCO_SESSION_ROOT"
fi
if live_uuid=$(cco_thread_root_has_live_worker "$root" "$thread_hash" "$session_uuid"); then
  cco_die 75 "CLAUDE_LAUNCH_THREAD_ROOT_LIVE: root=$root uuid=$live_uuid"
elif (( $? == 2 )); then
  cco_die 70 "CLAUDE_LAUNCH_REGISTRATION_AMBIGUOUS: root=$root"
fi

lineage_id=""
registered_lineage_id=""
lineage_kind=""
if [[ "$mode" == "new" ]]; then
  lineage_kind="standalone"
  [[ -z "$predecessor_uuid" ]] || lineage_kind="attempt"
fi

if [[ "$mode" == "resume" ]]; then
  [[ ! -e "$registration/retirement.json" ]] || cco_die 77 "CLAUDE_RESUME_RETIRED: uuid=$session_uuid root=$root"
  cco_registration_matches "$registration" "$root" "$path_hash" "$thread_hash" "$session_uuid" || \
    cco_die 77 "CLAUDE_RESUME_OWNERSHIP_UNPROVEN: uuid=$session_uuid root=$root"
  [[ -r "$registration/runtime_schema_version" ]] || \
    cco_die 77 "CLAUDE_RESUME_SCHEMA_UNSUPPORTED: uuid=$session_uuid"
  runtime_schema=$(<"$registration/runtime_schema_version")
  case "$runtime_schema" in
    1)
      required_snapshots=(parent_model subagent_model runtime/worker-settings.json runtime/worker-system-prompt.txt runtime/worker-subagent-contract.zsh)
      ;;
    2)
      required_snapshots=(parent_model runtime/worker-agents.json runtime/worker-settings.json runtime/worker-system-prompt.txt runtime/worker-subagent-contract.zsh runtime/worker-agent-router.zsh)
      ;;
    3|4|5)
      required_snapshots=(parent_model runtime/worker-agents.json runtime/worker-settings.json runtime/worker-system-prompt.txt runtime/worker-subagent-contract.zsh runtime/worker-agent-router.zsh runtime/worker-compaction-counter.zsh)
      if [[ "$runtime_schema" == "4" || "$runtime_schema" == "5" ]]; then
        required_snapshots+=(runtime/worker-stage-guard.zsh)
        required_health=(health_schema_version policy.json assignment.json parent_tool_calls agent_calls transcript_cursor_bytes max_cache_read_input_tokens request_keys.log warning_emitted)
        [[ "$runtime_schema" == "5" ]] && required_health+=(agent_calls_by_role.json)
        [[ -d "$registration/health" && ! -L "$registration/health" ]] || \
          cco_die 77 "CLAUDE_RESUME_STAGE_HEALTH_INVALID: uuid=$session_uuid"
        for health_file in "${required_health[@]}"; do
          [[ -f "$registration/health/$health_file" && ! -L "$registration/health/$health_file" ]] || \
            cco_die 77 "CLAUDE_RESUME_STAGE_HEALTH_INVALID: uuid=$session_uuid missing=$health_file"
        done
      fi
      lineage_kind_file="$registration/lineage_kind"
      [[ -f "$lineage_kind_file" && ! -L "$lineage_kind_file" ]] || \
        cco_die 77 "CLAUDE_RESUME_LINEAGE_INVALID: uuid=$session_uuid"
      lineage_kind="$(<"$lineage_kind_file")"
      predecessor_file="$registration/predecessor_session_uuid"
      lineage_file="$registration/lineage_id"
      case "$lineage_kind" in
        standalone)
          [[ ! -e "$predecessor_file" && ! -L "$predecessor_file" && ! -e "$lineage_file" && ! -L "$lineage_file" ]] || \
            cco_die 77 "CLAUDE_RESUME_LINEAGE_INVALID: uuid=$session_uuid"
          ;;
        attempt)
          [[ -f "$predecessor_file" && ! -L "$predecessor_file" && -f "$lineage_file" && ! -L "$lineage_file" ]] || \
            cco_die 77 "CLAUDE_RESUME_LINEAGE_INVALID: uuid=$session_uuid"
          predecessor_uuid="$(<"$predecessor_file")"
          cco_is_uuid "$predecessor_uuid" || cco_die 77 "CLAUDE_RESUME_LINEAGE_INVALID: uuid=$session_uuid"
          predecessor_uuid="${predecessor_uuid:l}"
          registered_lineage_id="$(<"$lineage_file")"
          cco_is_short_text "$registered_lineage_id" 128 || cco_die 77 "CLAUDE_RESUME_LINEAGE_INVALID: uuid=$session_uuid"
          ;;
        *) cco_die 77 "CLAUDE_RESUME_LINEAGE_INVALID: uuid=$session_uuid" ;;
      esac
      ;;
    *) cco_die 77 "CLAUDE_RESUME_SCHEMA_UNSUPPORTED: uuid=$session_uuid schema=$runtime_schema" ;;
  esac
  for snapshot in "${required_snapshots[@]}"; do
    [[ -r "$registration/$snapshot" ]] || cco_die 77 "CLAUDE_RESUME_SNAPSHOT_INCOMPLETE: uuid=$session_uuid missing=$snapshot"
  done
  parent_model=$(<"$registration/parent_model")
  if [[ -f "$registration/parent_effort" && ! -L "$registration/parent_effort" ]]; then
    parent_effort=$(<"$registration/parent_effort")
  elif [[ -e "$registration/parent_effort" || -L "$registration/parent_effort" ]]; then
    cco_die 77 "CLAUDE_RESUME_EFFORT_INVALID: uuid=$session_uuid"
  else
    if [[ "$runtime_schema" != "1" ]]; then
      "$CCO_JQ" -e 'type == "object" and all(.[]; has("effort") | not)' \
        "$registration/runtime/worker-agents.json" >/dev/null 2>&1 || \
        cco_die 77 "CLAUDE_RESUME_EFFORT_MISSING: uuid=$session_uuid"
    fi
    parent_effort=""
  fi
  if [[ "$runtime_schema" == "1" ]]; then
    legacy_subagent_model=$(<"$registration/subagent_model")
  fi
  if [[ -f "$registration/parent_route_class" && ! -L "$registration/parent_route_class" &&
        -f "$registration/parent_route_reason" && ! -L "$registration/parent_route_reason" ]]; then
    parent_route_class=$(<"$registration/parent_route_class")
    parent_route_reason=$(<"$registration/parent_route_reason")
  elif [[ -e "$registration/parent_route_class" || -L "$registration/parent_route_class" ||
          -e "$registration/parent_route_reason" || -L "$registration/parent_route_reason" ]]; then
    cco_die 77 "CLAUDE_RESUME_ROUTE_INVALID: uuid=$session_uuid"
  else
    parent_route_class="legacy_unrouted"
    parent_route_reason="legacy_registration"
  fi
fi

if [[ -n "$predecessor_uuid" ]]; then
  predecessor_registration="$CCO_SESSION_ROOT/$predecessor_uuid"
  cco_registration_matches "$predecessor_registration" "$root" "$path_hash" "$thread_hash" "$predecessor_uuid" || \
    cco_die 77 "CLAUDE_LINEAGE_OWNERSHIP_UNPROVEN: predecessor=$predecessor_uuid root=$root"
  predecessor_retirement="$predecessor_registration/retirement.json"
  [[ -r "$predecessor_retirement" ]] || \
    cco_die 75 "CLAUDE_LINEAGE_PREDECESSOR_NOT_ROTATED: predecessor=$predecessor_uuid"
  predecessor_state=$("$CCO_JQ" -r '.state // empty' "$predecessor_retirement" 2>/dev/null || true)
  [[ "$predecessor_state" == "rotated_context" ]] || \
    cco_die 75 "CLAUDE_LINEAGE_PREDECESSOR_NOT_ROTATED: predecessor=$predecessor_uuid state=${predecessor_state:-invalid}"
  lineage_id=$("$CCO_JQ" -r '.lineage_id // empty' "$predecessor_retirement" 2>/dev/null || true)
  cco_is_short_text "$lineage_id" 128 || cco_die 75 "CLAUDE_LINEAGE_ID_MISSING: predecessor=$predecessor_uuid"
  [[ -z "$registered_lineage_id" || "$registered_lineage_id" == "$lineage_id" ]] || \
    cco_die 77 "CLAUDE_RESUME_LINEAGE_INVALID: uuid=$session_uuid predecessor=$predecessor_uuid"
fi

cco_validate_model "$parent_model" || cco_die 64 "INVALID_PARENT_MODEL"
if [[ "$mode" == "new" ]]; then
  [[ "$parent_model" == "claude-opus-5-6" || "$parent_model" == "claude-opus-5-5" || "$parent_model" == "opus" ]] || cco_die 64 "INVALID_PARENT_MODEL"
  cco_validate_parent_effort "$parent_effort" || cco_die 64 "INVALID_PARENT_EFFORT"
  cco_validate_route_token "$parent_route_class" || cco_die 64 "INVALID_PARENT_ROUTE_CLASS"
  cco_validate_route_token "$parent_route_reason" || cco_die 64 "INVALID_PARENT_ROUTE_REASON"
  if [[ "$parent_model" == "claude-opus-5-5" || "$parent_model" == "opus" ]]; then
    [[ "${CODEX_CLAUDE_PARENT_ROUTE_CLASS:-}" == "judgment" || "${CODEX_CLAUDE_PARENT_ROUTE_CLASS:-}" == "review" ]] || cco_die 64 "OPUS_PARENT_ROUTE_REQUIRED"
    [[ "${CODEX_CLAUDE_PARENT_ROUTE_REASON:-}" == "material_judgment" || "${CODEX_CLAUDE_PARENT_ROUTE_REASON:-}" == "independent_review" ]] || cco_die 64 "OPUS_PARENT_ROUTE_REQUIRED"
  fi
else
  [[ -z "$parent_effort" ]] || cco_validate_parent_effort "$parent_effort" || cco_die 64 "INVALID_PARENT_EFFORT"
  cco_validate_route_token "$parent_route_class" && cco_validate_route_token "$parent_route_reason" || cco_die 77 "CLAUDE_RESUME_ROUTE_INVALID: uuid=$session_uuid"
fi
[[ "$runtime_schema" != "1" ]] || cco_validate_model "$legacy_subagent_model" || cco_die 64 "INVALID_SUBAGENT_MODEL"

# A resume must prove this exact session is dead even when its lease directory
# is missing, so a second process can never attach to a live session file. The
# lease alone is not that proof.
if [[ "$mode" == "resume" ]]; then
  resume_live_status=0
  resume_live_reason=$(cco_worker_live_reason "$session_uuid" "$root" "$path_hash") || resume_live_status=$?
  if (( resume_live_status == 0 )); then
    cco_die 75 "CLAUDE_RESUME_WORKER_STILL_LIVE: $resume_live_reason"
  elif (( resume_live_status != 1 )); then
    cco_die 70 "CLAUDE_RESUME_LIVENESS_UNPROVEN: uuid=$session_uuid root=$root"
  fi
fi

# Admission happens while the same global gate remains held through registration
# and READY. A dead access:none reservation is safe to tombstone automatically;
# a dead active assignment remains an orphaned root block until explicit
# operator reconciliation. This closes the launch/assign race without ever
# releasing another thread's write custody.
reservation_needed=0
if (( idle_mode == 0 )); then
  cco_assignment_root_ready || cco_die 70 "CLAUDE_LAUNCH_ASSIGNMENT_STATE_AMBIGUOUS"
  assignment_records=("${(@f)$(cco_open_assignments)}") || cco_die 70 "CLAUDE_LAUNCH_ASSIGNMENT_STATE_AMBIGUOUS"
  busy_count=0
  resume_assignment_found=0
  for assignment_record in "${assignment_records[@]}"; do
    [[ -n "$assignment_record" ]] || continue
    assignment_state=$("$CCO_JQ" -r '.state' "$assignment_record")
    assignment_root=$("$CCO_JQ" -r '.root' "$assignment_record")
    assignment_uuid=$("$CCO_JQ" -r '.session_uuid' "$assignment_record")
    assignment_task=$("$CCO_JQ" -r '.task_id // empty' "$assignment_record")
    assignment_live_status=0
    cco_assignment_worker_live "$assignment_record" || assignment_live_status=$?

    if [[ "$assignment_state" == "reserved" && $assignment_live_status -eq 1 ]]; then
      cco_reconcile_dead_reservation "$assignment_record" || \
        cco_die 70 "CLAUDE_LAUNCH_RESERVATION_RECONCILE_FAILED: uuid=$assignment_uuid root=$assignment_root"
      if [[ "$mode" == "resume" && "$assignment_uuid" == "$session_uuid" ]]; then
        cco_die 77 "CLAUDE_RESUME_UNASSIGNED_RETIRED: uuid=$session_uuid root=$root"
      fi
      continue
    elif (( assignment_live_status != 0 && assignment_live_status != 1 )); then
      cco_die 70 "CLAUDE_LAUNCH_LIVENESS_UNPROVEN: uuid=$assignment_uuid root=$assignment_root"
    fi

    if [[ "$assignment_root" == "$root" ]]; then
      if [[ "$mode" == "resume" && "$assignment_uuid" == "$session_uuid" && "$assignment_state" == "active" ]]; then
        (( assignment_live_status == 1 )) || cco_die 75 "CLAUDE_RESUME_ASSIGNMENT_STILL_LIVE: uuid=$session_uuid root=$root"
        resume_assignment_found=1
        continue
      fi
      if [[ "$assignment_state" == "reserved" ]]; then
        cco_die 77 "CLAUDE_LAUNCH_ROOT_RESERVED: root=$root uuid=$assignment_uuid"
      elif (( assignment_live_status == 0 )); then
        cco_die 77 "CLAUDE_LAUNCH_ROOT_BUSY: root=$root uuid=$assignment_uuid task_id=$assignment_task"
      else
        cco_die 77 "CLAUDE_LAUNCH_ROOT_ORPHANED: root=$root uuid=$assignment_uuid task_id=$assignment_task"
      fi
    fi

    (( assignment_live_status == 0 )) && (( busy_count += 1 ))
  done
  (( busy_count < max_busy )) || cco_die 77 "CLAUDE_LAUNCH_CAPACITY_BUSY: busy=$busy_count max=$max_busy"
  reservation_needed=1
  (( resume_assignment_found == 0 )) || reservation_needed=0
fi

# Only this session's own lease can now block acquisition. Other admitted
# workers are already represented by active or reserved records above.
if existing_lease=$(cco_session_lease "$session_uuid" "$path_hash"); then
  if cco_lease_is_live "$existing_lease"; then
    cco_die 75 "LEASE_CONFLICT: uuid=$session_uuid root=$root lease=$existing_lease"
  fi
  if cco_lease_has_durable_registration "$existing_lease"; then
    stale_group=$(<"$existing_lease/process_group")
    cco_process_group_has_live_members "$stale_group" && \
      cco_die 75 "LEASE_PROCESS_GROUP_CONFLICT: uuid=$session_uuid lease=$existing_lease pgid=$stale_group"
  fi
  stale="$CCO_LEASE_ROOT/.stale-${session_uuid}-$$"
  /bin/mv -- "$existing_lease" "$stale" 2>/dev/null || cco_die 75 "LEASE_RECLAIM_FAILED: $existing_lease"
  [[ "$stale" == "$CCO_LEASE_ROOT"/.stale-* ]] || cco_die 70 "UNSAFE_STALE_PATH"
  /bin/rm -rf -- "$stale"
elif [[ -e "$lease" || -L "$lease" ]]; then
  cco_die 70 "LEASE_STATE_AMBIGUOUS: uuid=$session_uuid lease=$lease"
fi
/bin/mkdir -- "$lease" || cco_die 75 "LEASE_ACQUIRE_FAILED: $lease"

umask 077
print -r -- "$$" > "$lease/owner_pid"
print -r -- "$session_uuid" > "$lease/session_uuid"
print -r -- "$root" > "$lease/root"
print -r -- "$worker_name" > "$lease/name"
print -r -- "$worker_group" > "$lease/process_group"
print -r -- "$(cco_process_start $$)" > "$lease/process_start"
print -r -- "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" > "$lease/started_at"

if [[ "$mode" == "new" ]]; then
  /bin/mkdir -- "$registration" 2>/dev/null || cco_die 75 "CLAUDE_SESSION_REGISTRATION_CONFLICT: uuid=$session_uuid"
  print -r -- "codex-pty-worker" > "$registration/owner_kind"
  print -r -- "$root" > "$registration/root"
  print -r -- "$path_hash" > "$registration/path_hash"
  print -r -- "$thread_hash" > "$registration/thread_hash"
  print -r -- "$session_uuid" > "$registration/session_uuid"
  print -r -- "$worker_name" > "$registration/name"
  print -r -- "$worker_group" > "$registration/process_group"
  print -r -- "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" > "$registration/created_at"
  print -r -- "5" > "$registration/runtime_schema_version"
  print -r -- "0.4.0" > "$registration/runtime_version"
  print -r -- "$lineage_kind" > "$registration/lineage_kind"
  print -r -- "$parent_route_class" > "$registration/parent_route_class"
  print -r -- "$parent_route_reason" > "$registration/parent_route_reason"
  if [[ -n "$predecessor_uuid" ]]; then
    print -r -- "$predecessor_uuid" > "$registration/predecessor_session_uuid"
    print -r -- "$lineage_id" > "$registration/lineage_id"
  fi
  /bin/mkdir -- "$registration/context"
  print -r -- "1" > "$registration/context/context_schema_version"
  : > "$registration/context/compactions.log"
  print -r -- "0" > "$registration/context/acknowledged_compactions"
  /bin/chmod 700 "$registration/context"
  /bin/chmod 600 "$registration/context/"*
  /bin/mkdir -- "$registration/health"
  print -r -- "1" > "$registration/health/health_schema_version"
  "$CCO_JQ" -cn \
    --argjson warn_requests "$stage_warn_requests" \
    --argjson max_requests "$stage_max_requests" \
    --argjson warn_parent_calls "$stage_warn_parent_calls" \
    --argjson max_parent_calls "$stage_max_parent_calls" \
    --argjson warn_cache "$stage_warn_cache" \
    --argjson max_cache "$stage_max_cache" \
    --argjson warn_seconds "$stage_warn_seconds" \
    --argjson max_seconds "$stage_max_seconds" \
    '{schema_version:1,warn_requests:$warn_requests,max_requests:$max_requests,
      warn_parent_tool_calls:$warn_parent_calls,max_parent_tool_calls:$max_parent_calls,
      warn_cache_read_input_tokens:$warn_cache,max_cache_read_input_tokens:$max_cache,
      warn_elapsed_seconds:$warn_seconds,max_elapsed_seconds:$max_seconds}' \
    > "$registration/health/policy.json"
  "$CCO_JQ" -cn '{schema_version:1,assigned_at_epoch:0,task_id:null}' \
    > "$registration/health/assignment.json"
  print -r -- "0" > "$registration/health/parent_tool_calls"
  print -r -- "0" > "$registration/health/agent_calls"
  "$CCO_JQ" -cn '{schema_version:1,calls:{explorer:0,"log-analyzer":0,"test-triager":0,scout:0,implementer:0,debugger:0,reviewer:0,"security-reviewer":0,"long-horizon":0}}' \
    > "$registration/health/agent_calls_by_role.json"
  print -r -- "0" > "$registration/health/transcript_cursor_bytes"
  print -r -- "0" > "$registration/health/max_cache_read_input_tokens"
  : > "$registration/health/request_keys.log"
  print -r -- "0" > "$registration/health/warning_emitted"
  /bin/chmod 700 "$registration/health"
  /bin/chmod 600 "$registration/health/"*
else
  process_group_tmp=$(mktemp "$registration/.process-group.XXXXXX")
  print -r -- "$worker_group" > "$process_group_tmp"
  /bin/chmod 600 "$process_group_tmp"
  /bin/mv -- "$process_group_tmp" "$registration/process_group"
fi

runtime_dir="$registration/runtime"
/bin/mkdir -p -- "$runtime_dir"
runtime_prompt="$runtime_dir/worker-system-prompt.txt"
runtime_hook="$runtime_dir/worker-subagent-contract.zsh"
runtime_agent_router="$runtime_dir/worker-agent-router.zsh"
runtime_compaction_counter="$runtime_dir/worker-compaction-counter.zsh"
runtime_stage_guard="$runtime_dir/worker-stage-guard.zsh"
runtime_settings="$runtime_dir/worker-settings.json"
runtime_agents="$runtime_dir/worker-agents.json"
registration_context_dir="$registration/context"
compaction_command="${(q)zsh_bin} ${(q)runtime_compaction_counter} ${(q)registration_context_dir}"
stage_command="${(q)zsh_bin} ${(q)runtime_stage_guard} ${(q)registration}"
settings_tmp=""
cleanup_runtime_tmp() {
  [[ -n "${settings_tmp:-}" && -e "$settings_tmp" ]] && /bin/rm -f -- "$settings_tmp"
}
trap 'cleanup_runtime_tmp; cleanup_gate' EXIT
trap 'cleanup_runtime_tmp; cleanup_gate; exit 129' HUP
trap 'cleanup_runtime_tmp; cleanup_gate; exit 130' INT
trap 'cleanup_runtime_tmp; cleanup_gate; exit 143' TERM

if [[ "$mode" == "new" ]]; then
  /bin/cp -- "$prompt_file" "$runtime_prompt"
  /bin/cp -- "$agents_file" "$runtime_agents"
  /bin/cp -- "$subagent_hook" "$runtime_hook"
  /bin/cp -- "$agent_router" "$runtime_agent_router"
  /bin/cp -- "$compaction_counter" "$runtime_compaction_counter"
  /bin/cp -- "$stage_guard" "$runtime_stage_guard"
  /bin/chmod 600 "$runtime_prompt"
  /bin/chmod 600 "$runtime_agents"
  /bin/chmod 700 "$runtime_hook"
  /bin/chmod 700 "$runtime_agent_router"
  /bin/chmod 700 "$runtime_compaction_counter"
  /bin/chmod 700 "$runtime_stage_guard"
  /bin/chmod 700 "$runtime_dir"
  hook_command="${(q)zsh_bin} ${(q)runtime_hook}"
  router_command="${(q)zsh_bin} ${(q)runtime_agent_router}"
  settings_tmp=$(mktemp "$runtime_dir/.worker-settings.XXXXXX")

  "$CCO_JQ" -n \
    --arg hook "$hook_command" \
    --arg router "$router_command" \
    --arg compaction "$compaction_command" \
    --arg stage "$stage_command" \
    --arg home "$CCO_HOME" \
    --arg root "$root" '
  {
    disableAllHooks: false,
    disableArtifact: true,
    disableClaudeAiConnectors: true,
    disableRemoteControl: true,
    permissions: {
      defaultMode: "auto",
      disableBypassPermissionsMode: "disable",
      deny: [
        "Edit(/" + $home + "/.claude/**)",
        "Edit(/" + $home + "/.codex/**)",
        "Edit(/" + $home + "/.agents/**)",
        "Read(/" + $home + "/**/.claude/settings.local.json)",
        "Edit(/" + $root + "/.claude/**)",
        "Edit(/" + $root + "/.codex/**)",
        "Edit(/" + $root + "/.agents/**)",
        "Edit(/" + $root + "/.git/**)",
        "Edit(/" + $root + "/CLAUDE.md)",
        "Edit(/" + $root + "/CLAUDE.local.md)",
        "Edit(/" + $root + "/.mcp.json)"
      ]
    },
    hooks: {
      PreToolUse: [
        {matcher: "*", hooks: [{type: "command", command: $stage, timeout: 5}]},
        {matcher: "Agent", hooks: [{type: "command", command: $router, timeout: 5}]}
      ],
      SubagentStart: [{
        hooks: [{type: "command", command: $hook, timeout: 5}]
      }],
      PostCompact: [{
        hooks: [{type: "command", command: $compaction, timeout: 5}]
      }]
    }
  }
' > "$settings_tmp"
  /bin/chmod 600 "$settings_tmp"
  /bin/mv -- "$settings_tmp" "$runtime_settings"
  settings_tmp=""

  print -r -- "$parent_model" > "$registration/parent_model"
  print -r -- "$parent_effort" > "$registration/parent_effort"
fi

if [[ "$runtime_schema" == "2" || "$runtime_schema" == "3" || "$runtime_schema" == "4" ]]; then
  "$CCO_JQ" -e '
    type == "object" and
    (keys | sort) == [
      "debugger", "explorer", "implementer", "log-analyzer",
      "long-horizon", "reviewer", "security-reviewer", "test-triager"
    ] and
    (
      (
        .explorer.model == "claude-haiku-4-5-20251001" and
        .["log-analyzer"].model == "claude-haiku-4-5-20251001" and
        .["test-triager"].model == "claude-haiku-4-5-20251001" and
        .implementer.model == "claude-sonnet-5" and
        .debugger.model == "claude-sonnet-5" and
        .reviewer.model == "claude-opus-5" and
        .["security-reviewer"].model == "claude-opus-5" and
        .["long-horizon"].model == "claude-fable-5" and
        (.explorer | has("effort") | not) and
        (.["log-analyzer"] | has("effort") | not) and
        (.["test-triager"] | has("effort") | not) and
        .implementer.effort == "high" and
        .debugger.effort == "xhigh" and
        .reviewer.effort == "medium" and
        .["security-reviewer"].effort == "xhigh" and
        .["long-horizon"].effort == "xhigh"
      ) or
      (
        .explorer.model == "haiku" and
        .["log-analyzer"].model == "haiku" and
        .["test-triager"].model == "haiku" and
        .implementer.model == "sonnet" and
        .debugger.model == "sonnet" and
        .reviewer.model == "opus" and
        .["security-reviewer"].model == "opus" and
        .["long-horizon"].model == "fable" and
        (
          (all(.[]; has("effort") | not)) or
          (
            (.explorer | has("effort") | not) and
            (.["log-analyzer"] | has("effort") | not) and
            (.["test-triager"] | has("effort") | not) and
            .implementer.effort == "high" and
            .debugger.effort == "xhigh" and
            .reviewer.effort == "high" and
            .["security-reviewer"].effort == "xhigh" and
            .["long-horizon"].effort == "xhigh"
          )
        )
      )
    ) and
    .explorer.tools == ["Read", "Grep", "Glob", "Bash"] and
    .["log-analyzer"].tools == ["Read", "Grep", "Glob", "Bash"] and
    .["test-triager"].tools == ["Read", "Grep", "Glob", "Bash"] and
    .implementer.tools == ["Read", "Grep", "Glob", "Edit", "Write", "Bash"] and
    .debugger.tools == ["Read", "Grep", "Glob", "Bash"] and
    .reviewer.tools == ["Read", "Grep", "Glob", "Bash"] and
    .["security-reviewer"].tools == ["Read", "Grep", "Glob", "Bash"] and
    .["long-horizon"].tools == ["Read", "Grep", "Glob", "Edit", "Write", "Bash"] and
    all(to_entries[];
      (.value.description | type) == "string" and
      (.value.prompt | type) == "string" and
      (if (.key == "implementer" or .key == "long-horizon") then
        (.value | del(.effort) | keys | sort) == ["description", "model", "prompt", "tools"]
      else
        (.value | del(.effort) | keys | sort) == ["description", "model", "permissionMode", "prompt", "tools"] and
        .value.permissionMode == "plan"
      end)
    )
  ' "$runtime_agents" >/dev/null || cco_die 66 "WORKER_AGENTS_INVALID: $runtime_agents"
  agents_json=$(<"$runtime_agents")
  agent_models=$("$CCO_JQ" -c 'with_entries(.value = .value.model)' "$runtime_agents")
elif [[ "$runtime_schema" == "5" ]]; then
  "$CCO_JQ" -e --argjson legacy_routes "$([[ "$mode" == "new" ]] && print -r -- false || print -r -- true)" '
    type == "object" and
    (keys | sort) == [
      "debugger", "explorer", "implementer", "log-analyzer",
      "long-horizon", "reviewer", "scout", "security-reviewer", "test-triager"
    ] and
    (
      (
        .explorer.model == .["log-analyzer"].model and
        .explorer.model == .["test-triager"].model and
        .explorer.model == .scout.model and
        .implementer.model == .debugger.model and
        .reviewer.model == .["security-reviewer"].model and
        (
          [.explorer.model, .implementer.model, .reviewer.model, .["long-horizon"].model] as $routes |
          $routes == ["claude-haiku-5-5", "claude-opus-5-6", "claude-opus-5-6", "claude-fable-5-2"] or
          (
            $legacy_routes and
            (
              $routes == ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-1"] or
              $routes == ["claude-haiku-4-5-20251001", "claude-sonnet-5", "claude-opus-5-5", "claude-fable-5-1"] or
              $routes == ["claude-haiku-4-5-20251001", "claude-sonnet-5", "claude-opus-5-5", "claude-fable-5"] or
              $routes == ["claude-haiku-4-5-20251001", "claude-sonnet-5", "claude-opus-5", "claude-fable-5"]
            )
          )
        ) and
        (.explorer | has("effort") | not) and
        (.["log-analyzer"] | has("effort") | not) and
        (.["test-triager"] | has("effort") | not) and
        (.scout | has("effort") | not) and
        .implementer.effort == "high" and
        .debugger.effort == "xhigh" and
        .reviewer.effort == "medium" and
        .["security-reviewer"].effort == "xhigh" and
        .["long-horizon"].effort == "xhigh"
      ) or
      (
        $legacy_routes and
        .explorer.model == "haiku" and
        .["log-analyzer"].model == "haiku" and
        .["test-triager"].model == "haiku" and
        .scout.model == "haiku" and
        .implementer.model == "sonnet" and
        .debugger.model == "sonnet" and
        .reviewer.model == "opus" and
        .["security-reviewer"].model == "opus" and
        .["long-horizon"].model == "fable" and
        (
          (all(.[]; has("effort") | not)) or
          (
            (.explorer | has("effort") | not) and
            (.["log-analyzer"] | has("effort") | not) and
            (.["test-triager"] | has("effort") | not) and
            (.scout | has("effort") | not) and
            .implementer.effort == "high" and
            .debugger.effort == "xhigh" and
            .reviewer.effort == "high" and
            .["security-reviewer"].effort == "xhigh" and
            .["long-horizon"].effort == "xhigh"
          )
        )
      )
    ) and
    .explorer.tools == ["Read", "Grep", "Glob", "Bash"] and
    .["log-analyzer"].tools == ["Read", "Grep", "Glob", "Bash"] and
    .["test-triager"].tools == ["Read", "Grep", "Glob", "Bash"] and
    .scout.tools == ["Read", "Grep", "Glob", "Bash"] and
    .implementer.tools == ["Read", "Grep", "Glob", "Edit", "Write", "Bash"] and
    .debugger.tools == ["Read", "Grep", "Glob", "Bash"] and
    .reviewer.tools == ["Read", "Grep", "Glob", "Bash"] and
    .["security-reviewer"].tools == ["Read", "Grep", "Glob", "Bash"] and
    .["long-horizon"].tools == ["Read", "Grep", "Glob", "Edit", "Write", "Bash"] and
    all(to_entries[];
      (.value.description | type) == "string" and
      (.value.prompt | type) == "string" and
      (if (.key == "implementer" or .key == "long-horizon") then
        (.value | del(.effort) | keys | sort) == ["description", "model", "prompt", "tools"]
      else
        (.value | del(.effort) | keys | sort) == ["description", "model", "permissionMode", "prompt", "tools"] and
        .value.permissionMode == "plan"
      end)
    )
  ' "$runtime_agents" >/dev/null || cco_die 66 "WORKER_AGENTS_INVALID: $runtime_agents"
  agents_json=$(<"$runtime_agents")
  agent_models=$("$CCO_JQ" -c 'with_entries(.value = .value.model)' "$runtime_agents")
else
  agents_json=""
  agent_models=$("$CCO_JQ" -cn --arg model "$legacy_subagent_model" '{"*":$model}')
fi

if [[ "$runtime_schema" == "3" || "$runtime_schema" == "4" || "$runtime_schema" == "5" ]]; then
  pinned_compaction_command=$("$CCO_JQ" -er '
    .hooks.PostCompact
    | select(type == "array" and length == 1)
    | .[0].hooks
    | select(type == "array" and length == 1)
    | .[0]
    | select(.type == "command" and .timeout == 5)
    | .command
  ' "$runtime_settings" 2>/dev/null) || \
    cco_die 66 "WORKER_COMPACTION_HOOK_INVALID: $runtime_settings"
  [[ "$pinned_compaction_command" == "$compaction_command" ]] || \
    cco_die 66 "WORKER_COMPACTION_HOOK_INVALID: $runtime_settings"
fi

if [[ "$runtime_schema" == "4" || "$runtime_schema" == "5" ]]; then
  pinned_stage_command=$("$CCO_JQ" -er '
    .hooks.PreToolUse
    | select(type == "array" and length == 2)
    | .[0]
    | select(.matcher == "*")
    | .hooks
    | select(type == "array" and length == 1)
    | .[0]
    | select(.type == "command" and .timeout == 5)
    | .command
  ' "$runtime_settings" 2>/dev/null) || \
    cco_die 66 "WORKER_STAGE_HOOK_INVALID: $runtime_settings"
  [[ "$pinned_stage_command" == "$stage_command" ]] || \
    cco_die 66 "WORKER_STAGE_HOOK_INVALID: $runtime_settings"
  "$CCO_JQ" -e '
    type == "object" and .schema_version == 1 and
    all(.warn_requests,.max_requests,.warn_cache_read_input_tokens,
        .max_cache_read_input_tokens,.warn_elapsed_seconds,.max_elapsed_seconds,
        .warn_parent_tool_calls,.max_parent_tool_calls;
        type == "number" and floor == . and . >= 0) and
    (.max_requests == 0 or .warn_requests < .max_requests) and
    (.max_cache_read_input_tokens == 0 or .warn_cache_read_input_tokens < .max_cache_read_input_tokens) and
    (.max_elapsed_seconds == 0 or .warn_elapsed_seconds < .max_elapsed_seconds)
    and (.max_parent_tool_calls > 0 and .warn_parent_tool_calls < .max_parent_tool_calls)
  ' "$registration/health/policy.json" >/dev/null 2>&1 || \
    cco_die 66 "WORKER_STAGE_POLICY_INVALID: $registration/health/policy.json"
fi

deny_rules=(
  'Bash(git commit *)' 'Bash(git * commit *)'
  'Bash(git push *)' 'Bash(git * push *)'
  'Bash(git pull *)' 'Bash(git * pull *)'
  'Bash(git fetch *)' 'Bash(git * fetch *)'
  'Bash(git tag *)' 'Bash(git * tag *)'
  'Bash(git merge *)' 'Bash(git * merge *)'
  'Bash(git rebase *)' 'Bash(git * rebase *)'
  'Bash(git cherry-pick *)' 'Bash(git * cherry-pick *)'
  'Bash(git reset --hard *)' 'Bash(git clean *)'
  'Bash(gh *)'
  'Bash(docker * start *)' 'Bash(docker * run *)' 'Bash(docker * exec *)'
  'Bash(docker * restart *)' 'Bash(docker * stop *)' 'Bash(docker * rm *)'
  'Bash(docker * up *)' 'Bash(docker * down *)'
  'Bash(brew services *)' 'Bash(launchctl *)' 'Bash(systemctl *)'
  'Bash(kubectl * apply *)' 'Bash(kubectl * delete *)' 'Bash(kubectl * rollout restart *)'
  'Bash(helm * install *)' 'Bash(helm * upgrade *)' 'Bash(helm * uninstall *)'
  'Bash(terraform * apply *)'
  'Bash(rsync *)' 'Bash(scp *)' 'Bash(ssh *)'
  'Bash(curl *)' 'Bash(wget *)'
  'Bash(nohup *)' 'Bash(setsid *)' 'Bash(disown *)' 'Bash(daemon *)'
  'Bash(npm publish *)' 'Bash(pnpm publish *)' 'Bash(yarn npm publish *)'
  'Bash(sudo *)' 'Bash(open *)' 'Bash(osascript *)' 'Bash(crontab *)'
  'Bash(defaults write *)'
  'Bash(*assign-worker.zsh*)' 'Bash(*rotate-worker.zsh*)'
  'Bash(*retire-native-fallback.zsh*)' 'Bash(*reconcile-orphan.zsh*)'
  'Bash(kill *)' 'Bash(pkill *)' 'Bash(shutdown *)' 'Bash(reboot *)'
  'Bash(rm -rf *)'
)
if [[ "$runtime_schema" != "1" ]]; then
  deny_rules=(
    'Agent(Explore)' 'Agent(Plan)' 'Agent(general-purpose)'
    'Agent(statusline-setup)' 'Agent(claude-code-guide)'
    "${deny_rules[@]}"
  )
fi

session_args=(--session-id "$session_uuid")
[[ "$mode" == "resume" ]] && session_args=(--resume "$session_uuid")

[[ ! -e "$CCO_DISABLED_MARKER" ]] || cco_die 78 "CLAUDE_AGENTS_DISABLED: $CCO_DISABLED_MARKER"

context_compactions=0
context_acknowledged=0
if [[ "$runtime_schema" == "3" || "$runtime_schema" == "4" || "$runtime_schema" == "5" ]]; then
  context_counts=$(cco_context_counts "$registration") || \
    cco_die 70 "CLAUDE_CONTEXT_CORRUPT: uuid=$session_uuid"
  context_compactions="${context_counts%% *}"
  context_acknowledged="${context_counts##* }"
  if (( context_compactions < context_threshold )); then
    context_state="observed"
  elif (( context_acknowledged == context_compactions )); then
    context_state="continued"
  else
    context_state="decision_required"
  fi
else
  context_state="unobserved_legacy"
fi

stage_health_state="unobserved_legacy"
stage_policy='null'
if [[ "$runtime_schema" == "4" || "$runtime_schema" == "5" ]]; then
  if [[ -f "$registration/health/checkpoint.json" && ! -L "$registration/health/checkpoint.json" ]]; then
    stage_health_state="checkpoint"
  else
    stage_health_state="observed"
  fi
  stage_policy=$(<"$registration/health/policy.json")
fi

admission_state="idle_unreserved"
if (( reservation_needed == 1 )); then
  cco_create_reservation "$session_uuid" "$root" "$thread_hash" || \
    cco_die 75 "CLAUDE_LAUNCH_RESERVATION_FAILED: uuid=$session_uuid root=$root"
  admission_state="reserved"
elif [[ "$mode" == "resume" ]]; then
  admission_state="active_recovery"
fi

ready_json=$("$CCO_JQ" -cn \
  --arg uuid "$session_uuid" \
  --arg name "$worker_name" \
  --arg root "$root" \
  --arg lease "$lease" \
  --arg mode "$mode" \
  --arg parent_model "$parent_model" \
  --arg parent_effort "$parent_effort" \
  --arg parent_route_class "$parent_route_class" \
  --arg parent_route_reason "$parent_route_reason" \
  --arg runtime_schema "$runtime_schema" \
  --arg context_state "$context_state" \
  --arg stage_health_state "$stage_health_state" \
  --arg admission_state "$admission_state" \
  --arg lineage_kind "$lineage_kind" \
  --arg predecessor_uuid "$predecessor_uuid" \
  --arg lineage_id "$lineage_id" \
  --argjson context_compactions "$context_compactions" \
  --argjson context_acknowledged "$context_acknowledged" \
  --argjson stage_policy "$stage_policy" \
  --argjson agent_models "$agent_models" \
  '{uuid:$uuid,name:$name,root:$root,lease:$lease,mode:$mode,
    runtime_schema:$runtime_schema,parent_model:$parent_model,agent_models:$agent_models,
    context_state:$context_state,context_compactions:$context_compactions,
    context_acknowledged:$context_acknowledged,
    stage_health_state:$stage_health_state,stage_health_policy:$stage_policy,
    admission_state:$admission_state,
    lineage_kind:(if $lineage_kind == "" then null else $lineage_kind end),
    predecessor_session_uuid:(if $predecessor_uuid == "" then null else $predecessor_uuid end),
    lineage_id:(if $lineage_id == "" then null else $lineage_id end),
    parent_effort:$parent_effort,parent_route:{class:$parent_route_class,reason:$parent_route_reason}}')
print -r -- "CODEX_PTY_WORKER_READY $ready_json"

cco_release_gate
gate_held=0
trap - EXIT HUP INT TERM

typeset -a model_env agent_args builtin_agent_env effort_env effort_args
if [[ "$runtime_schema" == "1" ]]; then
  model_env=("CLAUDE_CODE_SUBAGENT_MODEL=$legacy_subagent_model")
  agent_args=()
  builtin_agent_env=()
else
  model_env=(-u CLAUDE_CODE_SUBAGENT_MODEL -u CODEX_CLAUDE_SUBAGENT_MODEL)
  agent_args=(--agents "$agents_json")
  builtin_agent_env=(CLAUDE_CODE_DISABLE_EXPLORE_PLAN_AGENTS=1)
fi
effort_env=(-u CLAUDE_CODE_EFFORT_LEVEL)
effort_args=()
if [[ -n "$parent_effort" ]]; then
  effort_args=(--effort "$parent_effort")
fi

exec /usr/bin/env \
  "${effort_env[@]}" \
  "${model_env[@]}" \
  CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 \
  "${builtin_agent_env[@]}" \
  CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS=1 \
  "$claude_bin" \
  "${session_args[@]}" \
  --name "$worker_name" \
  --model "$parent_model" \
  "${effort_args[@]}" \
  "${agent_args[@]}" \
  --no-chrome \
  --ax-screen-reader \
  --setting-sources "" \
  --settings "$runtime_settings" \
  --strict-mcp-config \
  --append-system-prompt-file "$runtime_prompt" \
  --disallowedTools "${deny_rules[@]}"
