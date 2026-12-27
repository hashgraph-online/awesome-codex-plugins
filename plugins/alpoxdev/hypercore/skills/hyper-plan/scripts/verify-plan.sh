#!/usr/bin/env bash
# From the project root: verify-plan.sh SLUG [--digest|--structure]
set -euo pipefail
fail() { printf 'plan: %s\n' "$1" >&2; exit 1; }
slug=${1-}
mode=${2-}
if [ "$#" -gt 2 ] || [ "${#slug}" -gt 48 ] || ! [[ $slug =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]]; then
  printf 'usage: verify-plan.sh SLUG [--digest|--structure]\n' >&2; exit 2
fi
plan=.hyper/plans/$slug.md
draft=.hyper/drafts/$slug.md
if ! { [ -s "$plan" ] && [ -f "$plan" ]; }; then fail "missing $plan"; fi
case $mode in
  --digest|'')
    grep -qx '## Handoff' "$plan" || fail 'missing Handoff'
    digest=$(sed '/^## Handoff$/,$d' "$plan" | shasum -a 256 | cut -d' ' -f1)
    if [ "$mode" = --digest ]; then printf '%s\n' "$digest"; exit 0; fi ;;
  --structure) digest='' ;;
  *) printf 'usage: verify-plan.sh SLUG [--digest|--structure]\n' >&2; exit 2 ;;
esac
if [ -z "$mode" ]; then [ -f "$draft" ] && [ -s "$draft" ] || fail "missing $draft"; fi
# Parse the template, never evaluate text read from the plan.
awk -v slug="$slug" -v plan="$plan" -v digest="$digest" '
function bad(reason) { print "plan: " reason > "/dev/stderr"; failed=1; exit 1 }
function trim(x) { sub(/^[[:space:]]+/,"",x); sub(/[[:space:]]+$/,"",x); return x }
function finish() { if (row && field!=9) bad("todo " row " missing " keys[field+1]); row=0 }
function visit(id,    k,n,ds,d,j) {
  if (seen[id]==1) bad("dependency cycle at " id)
  if (seen[id]==2) return
  seen[id]=1
  if (dep[id]!="none") {
    n=split(dep[id],ds,/, */)
    for (k=1;k<=n;k++) {
      d=ds[k]; if (!(d in wave) || wave[d]+0>wave[id]+0) bad("dependency of " id)
      visit(d); prior[id,d]=1
      for (j in wave) if (prior[d,j]) prior[id,j]=1
    }
  }
  seen[id]=2
}
function ordered(id,other) { return prior[id,other] }
BEGIN {
  split("TL;DR|Scope|Verification strategy|Execution strategy|Todos|Final verification wave|Commit strategy|Success criteria|Handoff",heads,"[|]")
  split("Wave|Depends on|Write scope|References|Acceptance|QA happy|QA failure|Commit|Tier",keys,"[|]")
  split("Plan compliance audit|Code quality review|Real-surface QA|Ideal-state fidelity (every IS row, 1:1)",final,"[|]")
}
FILENAME==plan {
  if (FNR==1 && $0!="# " slug " - Work Plan") bad("title/slug")
  if (/^## /) { finish(); section++; if ($0!="## " heads[section]) bad("heading at line " FNR); next }
  if (!NF || FNR==1) next
  if (/<(slug|title|paths|placeholder|literal command|number|wave number)[^>]*>/) bad("placeholder at line " FNR)
  if (section==1 && /^- Effort: (Quick|Short|Medium|Large|XL)$/) effort++
  if (section==2 && /^### /) subhead[++ns]=$0
  if (section==2 && /^\| (IS|GAP)-[1-9][0-9]* *\|/) {
    if (ids[$2]++) bad("duplicate " $2)
    if ($2 ~ /^IS/) ideals[$2]=1; else gaps[$2]=1
  }
  if (section==4 && /^### Wave /) { waves++; if ($0!="### Wave " waves) bad("wave order") }
  if (section==4 && /^- Todos /) {
    list=substr($0,9); n=split(list,ds,/, */)
    for (k=1;k<=n;k++) { if (ds[k] in listed) bad("duplicate wave member"); listed[ds[k]]=waves; members++ }
  }
  if (section==4 && /^\| *[0-9]/) {
    split($0,c,"[|]"); id=trim(c[2]); if (id in matrix) bad("duplicate matrix row")
    matrix[id]=trim(c[3]) "|" trim(c[4]) "|" trim(c[5]); nm++
  }
  if (section==5) {
    if (/^- \[ \] [1-9][0-9]*\. [^ ]/) {
      finish(); row=$4; sub(/\.$/,"",row); if (row in wave) bad("duplicate todo " row)
      field=0; count++; for (g in gaps) if ($0 ~ (g "([^0-9]|$)")) linked[g]=1
    } else {
      if (!row || ++field>9 || index($0,"  " keys[field] ": ")!=1) bad("todo field at line " FNR)
      v=trim(substr($0,length(keys[field])+5)); if (!length(v)) bad("empty " keys[field])
      if (field==1) { if (v!~/^[1-9][0-9]*$/ || v+0>waves) bad("wave of " row); wave[row]=v; used[v]=1 }
      if (field==2) dep[row]=v
      if (field==3) scope[row]=v
      if ((field==6 || field==7) && v!~/; evidence: [^ ]/) bad("QA evidence for " row)
      if (field==9) { if (v!~/^(low|medium|high) - .+/) bad("tier of " row); tiers[$2]++ }
    }
  }
  if (section==6) { nf++; if ($0!="- [ ] F" nf ". " final[nf]) bad("final row " nf) }
  if (section==8 && /^\| IS-/) {
    split($0,c,"[|]"); id=trim(c[2]); if (!(id in ideals) || proof[id]++ || !trim(c[4]) || !trim(c[5])) bad("proof for " id)
    n=split(trim(c[3]),ds,/, */); for (k=1;k<=n;k++) if (!(ds[k] in wave)) bad("success todo for " id)
  }
  if (section==9) hand[++nh]=$0
  next
}
FNR==1 { if ($0!="---") bad("draft header"); header=1; next }
header && /^---$/ { header=0; next }
header { key=$1; sub(/:$/,"",key); if (key in meta) bad("duplicate " key); meta[key]=$2; next }
/^## / { review=($0=="## Review") }
review && /^- approved: / && NF==5 && $3==meta["round_id"] && $4==digest { reviewers[$5]=1 }
END {
  if (failed) exit 1
  if (section!=9 || effort!=1 || ns!=3 || subhead[1]!="### Affected user and ideal state" || subhead[2]!="### Must have" || subhead[3]!="### Must NOT have") bad("sections or effort")
  if (!count || nm!=count || !waves || nf!=4) bad("todo, matrix, wave or final count")
  for (i=1;i<=waves;i++) if (!used[i]) bad("empty wave " i)
  for (id in wave) {
    if (members!=count || listed[id]!=wave[id] || matrix[id]!=dep[id] "|" wave[id] "|" scope[id]) bad("matrix for " id)
    visit(id)
  }
  for (id in wave) for (j in wave) if (id+0<j+0 && wave[id]==wave[j] && !ordered(id,j) && !ordered(j,id)) {
    n=split(scope[id],a,/, */); m=split(scope[j],b,/, */)
    for (u=1;u<=n;u++) for (v=1;v<=m;v++) if (a[u]==b[v]) bad("parallel write " a[u])
  }
  for (g in gaps) { ng++; if (!linked[g]) bad("unmapped " g) }
  for (i in ideals) { ni++; if (!proof[i]) bad("unproven " i) }
  if (!ng || !ni) bad("missing IS or GAP")
  if (digest!="") {
    if (nh!=3 || hand[1]!~/^- Auto-execute: (yes|no \((plan only requested|approval requested)\))$/ || hand[2]!~/^- Delivery: (local|ship|make-pr)$/ || hand[3]!~/^- Plan-only requested: (yes|no)$/) bad("handoff fields")
    if ((hand[3]=="- Plan-only requested: yes") != (hand[1]=="- Auto-execute: no (plan only requested)")) bad("plan-only mismatch")
    if (meta["slug"]!=slug || meta["plan_path"]!=plan || meta["status"]!="delivered" || meta["plan_sha256"]!=digest || !meta["round_id"]) bad("draft identity or digest")
    if (meta["intent"]!~/^(clear|unclear)$/ || meta["review_required"]!~/^(true|false)$/ || meta["approval"]!~/^(auto|user)$/ || meta["open_decisions"]!="0" || meta["blockers"]!="0") bad("review or open decisions")
    if ((meta["approval"]=="user") != (hand[1]=="- Auto-execute: no (approval requested)")) bad("approval mismatch")
    for (r in reviewers) nr++
    if (!nr || (meta["review_required"]=="true" && (nr!=2 || reviewers["self"]))) bad("missing current review")
  }
  printf "todos=%d final=4 waves=%d low=%d medium=%d high=%d\n",count,waves,tiers["low"],tiers["medium"],tiers["high"]
}' "$plan" ${digest:+"$draft"}
