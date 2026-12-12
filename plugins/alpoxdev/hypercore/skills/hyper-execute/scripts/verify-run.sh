#!/usr/bin/env bash
# Read-only. Run in the main checkout, never in a wave worktree.
set -euo pipefail
fail() { printf 'execute: %s\n' "$1" >&2; exit 1; }
slug=${1-}
mode=${2-}
if [ "$#" -gt 2 ] || [ "${#slug}" -gt 48 ] || ! [[ $slug =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]]; then
  printf 'usage: verify-run.sh SLUG [--plan|--final]\n' >&2; exit 2
fi
case $mode in ''|--plan|--final) ;; *) printf 'usage: verify-run.sh SLUG [--plan|--final]\n' >&2; exit 2 ;; esac
plan=.hyper/plans/$slug.md
dir=.hyper/execute/$slug
if ! { [ -f "$plan" ] && [ -s "$plan" ]; }; then fail "missing $plan"; fi
# Extract only top-level rows and their ordered fields. Reject partial parses.
rows=$(awk '
function finish() { if (id && (field!=9 || (status=="~" && !unmet))) exit 1; id="" }
BEGIN { split("Wave|Depends on|Write scope|References|Acceptance|QA happy|QA failure|Commit|Tier",key,"[|]") }
/^## / {
  finish(); section=$0
  if (section=="## Execution strategy" && ++phase!=1) exit 1
  if (section=="## Todos" && ++phase!=2) exit 1
  if (section=="## Final verification wave" && ++phase!=3) exit 1
  next
}
!NF {next}
section=="## Execution strategy" && /^### Wave / { if ($3!=++waves) exit 1; next }
section=="## Todos" {
  if (/^- \[[ x~]\] [1-9][0-9]*\. [^ ]/) {
    finish(); id=substr($0,7); sub(/\..*/,"",id); status=substr($0,4,1); field=0; unmet=0; count++; next
  }
  if (field==9 && /^  Unmet: [^ ]/ && status=="~") { unmet=1; next }
  if (!id || ++field>9 || index($0,"  " key[field] ": ")!=1) exit 1
  value=substr($0,length(key[field])+5); if (value!~/[^[:space:]]/) exit 1
  if (field==1) { if (value!~/^[1-9][0-9]*$/ || value+0>waves) exit 1; wave=value }
  if (field==2) { if (value!~/^(none|[1-9][0-9]*(, *[1-9][0-9]*)*)$/) exit 1; deps=value; gsub(/ /,"",deps) }
  if (field==9) { if (value!~/^(low|medium|high) - .+/) exit 1; print id "|" status "|" wave "|" deps }
  next
}
section=="## Final verification wave" {
  if (!/^- \[[ x]\] F[1-4]\. [^ ]/ || substr($0,8,1)!=++nf) exit 1
  print "F" nf "|" substr($0,4,1) "|0|none"
}
END { if (!count || nf!=4 || phase!=3) exit 1 }
' "$plan") || fail 'plan fields or final rows'
model=$(jq -Rsc '
  def walkdeps($all; $path): . as $id |
    if ($path|index($id))!=null then error("cycle: "+$id) else
      all($all[$id].deps[]; . as $d | ($all[$d].wave > 0 and $all[$d].wave <= $all[$id].wave) and walkdeps($all; $path+[$id])) end;
  split("\n") | map(select(length>0) | split("|") | {key:.[0],value:{mark:.[1],wave:(.[2]|tonumber),deps:(.[3]|if .=="none" then [] else split(",") end)}}) as $entries |
  ($entries|from_entries) as $all |
  if ($all|length)!=($entries|length) or (all($all|keys[]; walkdeps($all; []))|not) then error("duplicate task or invalid dependency") else $all end
' <<<"$rows") || fail 'dependencies'
if [ "$mode" = --plan ]; then printf 'plan valid\n'; exit 0; fi
for f in state.json ledger.jsonl; do [ -s "$dir/$f" ] && [ -f "$dir/$f" ] || fail "missing $dir/$f"; done
root=$(pwd -P)
state=$(jq -ces --arg root "$root" --arg slug "$slug" --arg plan "$plan" '
  def int: type=="number" and floor==. and .>=1;
  select(length==1) | .[0] | select(.schema_version==1 and .slug==$slug and .main_root==$root and (.plan_path==$plan or .plan_path==($root+"/"+$plan))
    and (.integration_base|strings|length>0) and (.started_at|strings|test("^[0-9]{4}-[0-9]{2}-[0-9]{2}T"))
    and (.delivery|IN("local","make-pr","ship")) and (.status|IN("active","blocked","paused","complete"))
    and has("current_wave") and (.current_wave==null or (.current_wave|int)) and (.wave_bases|type=="object")
    and has("worktree_path") and (.worktree_path==null or (.worktree_path|strings|startswith($root+"/.hyper/worktree/"))))
' "$dir/state.json") || fail 'state schema or checkout identity'
proof=$(jq -Rrse --argjson plan "$model" --argjson state "$state" --arg mode "$mode" '
  def need($ok;$why): if $ok then . else error($why) end;
  def stringsOnly: type=="array" and all(.[]; type=="string" and test("\\S"));
  def rowid: (.task // "" | split(".")[0]);
  def finished: . as $r | all($plan|keys[]; . as $i | $r.closed[$i] != null);
  def numericDone: . as $r | all($plan|keys[]; . as $i | $plan[$i].wave==0 or $r.closed[$i]!=null);
  def landed: . as $r | all($plan[]; .wave==0 or $r.landed[.wave|tostring]);
  split("\n") | if .[-1]=="" then .[:-1] else . end | map(fromjson) |
  need(.[0].event=="run.started" and .[1].event=="goal.registered";"run.started then goal.registered required") |
  need(.[0].ts==$state.started_at;"start mismatch") |
  reduce to_entries[] as $item ({closed:{},attempts:{},confirmed:{},landed:{},cleanup:{},proof:[],wave:0};
    $item.value as $e | $e.event as $event | ($e|rowid) as $id | ($e.wave|tostring) as $w |
    need(($e|has("task") and has("attempt") and has("checkpoint_opened_at") and has("verdict") and (.ts|type=="string") and
      (.task==null or (.task|type=="string")) and (.attempt==null or (.attempt|type=="number" and floor==. and .>0)) and
      (.checkpoint_opened_at==null or (.checkpoint_opened_at|type=="string")) and (.verdict==null or (.verdict|type=="object")) and
      (.commands|stringsOnly) and (.artifact|stringsOnly) and (.cleanup|stringsOnly) and (.adversarial_classes|type=="array" and all(.[]; type=="object")));"ledger schema") |
    if $item.key<2 then .
    elif $event=="wave.started" then
      need($e.wave==.wave+1 and (.wave==0 or .landed[.wave|tostring]) and ($state.wave_bases[$w]|type=="string" and length>0) and any($plan[]; .wave==$e.wave);"wave order or base") | .wave=$e.wave
    elif $event=="dispatch" then
      .closed as $closed | need($plan[$id].wave==.wave and .wave>0 and .closed[$id]==null and all($plan[$id].deps[]; $closed[.]=="x") and $e.attempt!=null and $e.checkpoint_opened_at!=null;"dispatch: "+$id) |
      .attempts[$id]=$e.attempt | .confirmed[$id]=false
    elif $event=="verdict" then
      need(.closed[$id]==null and (($plan[$id].wave==0 and numericDone and landed) or (.attempts[$id]!=null and .attempts[$id]==$e.attempt));"verdict: "+$id) |
      .confirmed[$id]=($e.verdict.verdict=="confirmed")
    elif $event=="row.closed" then
      need(($plan[$id].wave==0 or .attempts[$id]!=null);"no dispatch: "+$id) |
      need(.confirmed[$id] and .closed[$id]==null and $plan[$id].mark=="x" and ($e.artifact|length)>0;"closure: "+$id) |
      if $plan[$id].wave>0 then need(($e.artifact|unique|length)>=5 and ($e.commands|length)>0 and ($e.cleanup|length)>0;"five gates: "+$id) else . end |
      .closed[$id]="x" | .proof+=$e.artifact
    elif $event=="row.blocked" then
      .closed as $closed | need($plan[$id].mark=="~" and .closed[$id]==null and (.attempts[$id]!=null or any($plan[$id].deps[]; $closed[.]=="~"));"blocked: "+$id) | .closed[$id]="~"
    elif $event=="row.followup" then
      need($e.kind=="harness-repair" and .closed[$id]=="~" and $plan[$e.new_task].wave>0 and $e.new_task!=$id and .repair[$id]==null and (.repair|length)<10;"invalid repair") | .repair[$id]=$e.new_task
    elif $event=="landed" then
      .closed as $closed | need($e.wave==.wave and .wave>0 and (.landed[$w]|not) and all($plan|to_entries[]; .value.wave!=$e.wave or $closed[.key]!=null);"landing before closure") |
      need(if ($state.isolation=="in-place (no vcs)") then $e.reason!=null elif $state.delivery=="make-pr" then ($e.pr|type=="string" and length>0) else ($e.commit|type=="string" and test("^[0-9a-f]{7,64}$")) end;"missing landing receipt") | .landed[$w]=true
    elif $event=="cleanup" then need(.landed[$w] and ($e.cleanup|length)>0;"cleanup before landing") | .cleanup[$w]=true
    elif $event=="delivery" then need(finished and landed and (.delivery|not) and ($e.commands|length)>0;"premature or duplicate delivery") | .delivery=true
    elif ($event|IN("resume","stop")) then .
    else error("unknown or repeated event: "+$event) end
  ) |
  .closed as $closed | need(all($plan|to_entries[]; .value.mark==($closed[.key] // " "));"checkbox/ledger mismatch") |
  if $mode=="--final" or $state.status=="complete" then
    .cleanup as $clean | need(finished and landed and .delivery and all(.landed|keys[]; $clean[.]) and ($state.status|IN("active","complete")) and $state.worktree_path==null and (($state.lane_worktrees // [])|length)==0;"incomplete final gates")
  else . end | need(all(.proof[]; test("^\\.hyper/execute/[a-z0-9-]+/evidence/[a-zA-Z0-9][a-zA-Z0-9._-]*$") and (contains("\n")|not));"evidence path") | (.proof|unique|.[]), "OK"
' "$dir/ledger.jsonl") || fail 'ledger order or evidence'
while IFS= read -r path; do
  [ "$path" != OK ] || continue
  case "$path" in "$dir/evidence/"*) ;; *) fail 'evidence outside run' ;; esac
  name=${path#"$dir/evidence/"}
  [[ $name =~ ^[a-zA-Z0-9][a-zA-Z0-9._-]*$ ]] || fail 'invalid evidence name'
  [ -f "$path" ] && [ -s "$path" ] && [ ! -L "$path" ] && [ "$(cd "$dir/evidence" && pwd -P)" = "$root/$dir/evidence" ] || fail "missing or unsafe $path"
done <<<"$proof"
printf 'run valid\n'
