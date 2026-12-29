# Assembling the report

Phase 5, run in the scratch clone. Build both tables first, then the fold for each level that was asked for. The header, the per-level annotations and what is reported beside the file are in `SKILL.md`, Phase 5.

```bash
git rev-list origin/<branch> | LC_ALL=C sort > on-branch.txt

git log --all --format='%H%x09%aI%x09%ae%x09%an%x09%s' \
  | LC_ALL=C sort -u -t"$(printf '\t')" -k1,1 > commits.tsv

: > sha-source.txt                       # which source group reaches each commit
while IFS='|' read -r name pats; do
  refs=$(git for-each-ref --format='%(refname)' $pats)
  [ -n "$refs" ] || continue             # a source that was never fetched contributes no rows
  git rev-list $refs | sed "s/\$/	$name/" >> sha-source.txt
done <<'EOF'
origin|refs/remotes/origin/* refs/tags/*
pr|refs/pr/* refs/mr/*
backup|refs/bak/*
activity|refs/salvage/*
local|refs/loc/*
EOF
LC_ALL=C sort -u -o sha-source.txt sha-source.txt
```

`%aI` rather than `--date=short`: the display wants a day, the `unique` key wants the full timestamp. Two commits by one author on one day with one subject are usually a rebase twin — but not always, and a day-granularity key would merge the exception silently.

Every level ends in the same printer, so the three files line up column-for-column:

```bash
fmt() {   # stdin: sha \t aI \t an \t subject \t annotation
  while IFS=$'\t' read -r sha date an subj note; do
    grep -qx "$sha" on-branch.txt && f='*' || f='.'
    printf '%s  %s  %s  %-22s %s%s\n' "${sha:0:8}" "$f" "${date:0:10}" "${an:0:22}" "$subj" "$note"
  done | LC_ALL=C sort -k3,3 -k1,1
}
```

Sorting the *output* by date with the short SHA as tiebreak is what makes two runs produce byte-identical files.

`full` — one row per (source, sha). The annotation is the source, and a commit held by three sources gets three rows:

```bash
LC_ALL=C join -t"$(printf '\t')" -1 1 -2 1 commits.tsv sha-source.txt \
  | awk -F'\t' -v OFS='\t' '{print $1,$2,$4,$5,"  ["$6"]"}' | fmt
```

`dedup` — one row per sha, the sources collapsed into one bracket:

```bash
awk -F'\t' '{s[$1] = s[$1] (s[$1] ? "," : "") $2} END {for (k in s) print k "\t" s[k]}' sha-source.txt \
  | LC_ALL=C sort -t"$(printf '\t')" -k1,1 \
  | LC_ALL=C join -t"$(printf '\t')" -1 1 -2 1 commits.tsv - \
  | awk -F'\t' -v OFS='\t' '{print $1,$2,$4,$5,"  ["$6"]"}' | fmt
```

`unique` — one row per logical commit. Collapse on author timestamp + author email + subject, which is exactly what a rebase, a cherry-pick and a `filter-repo` rewrite all preserve while changing the SHA. The surviving on-branch copy wins the row; the twins it absorbed are named after it, because "this commit also exists as `2052f425`" is the finding:

```bash
awk -F'\t' -v OFS='\t' 'NR==FNR {on[$1]; next} {print ($1 in on ? 0 : 1), $0}' on-branch.txt commits.tsv \
  | LC_ALL=C sort -t"$(printf '\t')" -k3,3 -k4,4 -k6,6 -k1,1n \
  | awk -F'\t' -v OFS='\t' '
      function flush() { if (canon) print canon, (also ? "  (also " also ")" : "") }
      { k = $3 FS $4 FS $6 }
      k != prev { flush(); prev = k; canon = $2 FS $3 FS $5 FS $6; also = ""; next }
      { also = also (also ? "," : "") substr($2, 1, 8) }
      END { flush() }' | fmt
```

The `-k1,1n` on the on-branch flag is load-bearing: it puts the surviving copy first in each group, so `canon` is the SHA the user can still `git show`.

Three notes that hold at every level:

- Subjects only. A body-per-commit turns a 300-row answer into a document nobody reads; the caller who wants one has the SHA.
- An amended commit changes its author timestamp, so `unique` keeps both copies. That is the right failure direction — over-reporting a rewrite is recoverable, silently merging two real commits is not.
- `grep -qx` per row is a linear scan of `on-branch.txt` per commit. At a few hundred commits it is instant; past ~50k, sort-join both sides instead.
