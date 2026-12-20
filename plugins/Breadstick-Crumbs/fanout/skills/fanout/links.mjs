// Linked repos: checks between repos, not only inside one (docs/design/linked-repos.md).
//   fanout link <name>=<path> [...] [--group <g>] [--base <repo>=<branch>,...]   put repos in one group (this repo joins too)
//   fanout contract <name> --files a,b [--repo <owner>] [--used-by r1,r2] [--check "<cmd with {repo} paths>"]
//   fanout links                                                 what is linked, and whether each path is there
//   fanout unlink <name>                                         take a repo out of its group
//
// Each repo keeps its own state where it already is (claims on its refs/fanout/state, notices state in each
// worktree's git dir). The only new fact is where the other repos are: ~/.fanout/links.json (FANOUT_LINKS
// overrides), per user, since the paths are this machine's. A contract is a set of files in one repo that other
// repos depend on (a schema, a field list, a payload builder). With it fanout:
//   - tells every session of a using repo, with the diff, when a branch of the owning repo (or its base) commits
//     a change to those files (linkedNotices, from the after-each-tool-call hook, inbox and done);
//   - adds the linked repos' live claims to the same-work check (linkedClaims, in claims.mjs);
//   - shows the linked repos' sessions and contract changes in the overview (linkedOverview);
//   - runs a contract's check command in fanout done with the other repos' bases and branches checked out, and
//     sends a failure to the session whose branch caused it (contractChecks, postLinked).
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync, writeFileSync, mkdirSync, rmSync, mkdtempSync, realpathSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join, resolve, dirname, basename } from "node:path";
import { liveClaims, readState, refsStamp, repoInfo, logEvent, slugName } from "./claims.mjs";
import { matches, checkoutOverlap, copyIncludes, runPlanCmd, failureLines } from "./fanout.mjs";

const git = (cwd, args) => {
  const r = spawnSync("git", args, { cwd, encoding: "utf8", maxBuffer: 64 << 20, windowsHide: true });
  return { ok: r.status === 0, out: r.stdout ?? "", err: r.stderr ?? "" };
};
const slash = (p) => String(p).replaceAll("\\", "/");
const RECENT_HOURS = 24, DIFF_LINES = 60, MAX_BRANCHES = 5;

// ---------- the links file ----------
export const linksFile = () => process.env.FANOUT_LINKS || join(homedir(), ".fanout", "links.json");
export function loadLinks() {
  try { const j = JSON.parse(readFileSync(linksFile(), "utf8")); return { groups: j && typeof j.groups === "object" ? j.groups : {} }; } catch { return { groups: {} }; }
}
function saveLinks(l) {
  const f = linksFile();
  mkdirSync(dirname(f), { recursive: true });
  writeFileSync(f, JSON.stringify(l, null, 2) + "\n");
}
// One spelling per folder: long names (Windows temp paths come as C:\Users\ABC~1), forward slashes, and case
// ignored on Windows.
const pathKey = (p) => {
  let r = resolve(p);
  try { r = realpathSync.native(r); } catch { /* not there */ }
  r = slash(r).replace(/\/+$/, "");
  return process.platform === "win32" ? r.toLowerCase() : r;
};
// The main checkout of the repo holding cwd (any worktree of it counts), from git's files: no git call.
function mainCheckout(cwd) {
  const info = repoInfo(cwd);
  if (!info || basename(info.common) !== ".git") return null;
  return { root: dirname(info.common), common: info.common, info };
}

// This repo's group: { name, me, repos: { name: path }, contracts } or null. Cheap when there's no links file.
export function groupOf(cwd, links = loadLinks()) {
  if (!Object.keys(links.groups).length) return null;
  const m = mainCheckout(cwd);
  if (!m) return null;
  const k = pathKey(m.root);
  for (const [name, g] of Object.entries(links.groups)) {
    const me = Object.entries(g.repos ?? {}).find(([, p]) => pathKey(p) === k)?.[0];
    if (me) return { name, me, repos: g.repos ?? {}, bases: g.bases ?? {}, contracts: (g.contracts ?? []).map((c) => ({ ...c, files: c.files ?? [], usedBy: c.usedBy ?? [] })) };
  }
  return null;
}

// The branch a linked repo's work is measured against: its entry in the group's "bases" (fanout link
// --base etl=origin/main), else origin's default branch, else main or master, else whatever its main
// checkout is on. A local branch that is only behind its origin counterpart gives way to it: on a real
// project local main was 47 commits behind origin/main, and every session's branch looked like it changed
// the contract files that main had long had.
const baseCache = new Map();
export function linkedBase(path, override) {
  const key = `${path}\n${override ?? ""}`;
  if (baseCache.has(key)) return baseCache.get(key);
  const ok = (ref) => git(path, ["rev-parse", "--verify", "--quiet", ref]).ok;
  let b = override && ok(override) ? override : null;
  if (!b) {
    const has = (x) => ok(`refs/heads/${x}`);
    b = git(path, ["symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD"]).out.trim().replace(/^origin\//, "");
    if (!b || !has(b)) b = ["main", "master"].find(has) ?? (git(path, ["branch", "--show-current"]).out.trim() || null);
    const remote = b && `origin/${b}`;
    if (remote && ok(`refs/remotes/${remote}`) && git(path, ["rev-parse", b]).out.trim() !== git(path, ["rev-parse", remote]).out.trim()
      && git(path, ["merge-base", "--is-ancestor", b, remote]).ok) b = remote;
  }
  baseCache.set(key, b);
  return b;
}
const baseOf = (g, repo) => linkedBase(g.repos[repo], g.bases?.[repo]);
// Local branches of a repo with a commit in the last day, other than its base: [{ branch, tip }].
function recentBranches(path, base, hours = RECENT_HOURS) {
  const cutoff = Date.now() / 1000 - hours * 3600;
  return git(path, ["for-each-ref", "--format=%(refname:short)\t%(objectname)\t%(committerdate:unix)", "refs/heads"]).out.split("\n").filter(Boolean)
    .map((l) => l.split("\t")).filter(([b, , t]) => b !== base && Number(t) >= cutoff).map(([branch, tip]) => ({ branch, tip }));
}
// The files matching globs that tip changed since it split from base: { from, files }.
function contractChange(path, base, tip, globs) {
  const from = git(path, ["merge-base", base, tip]).out.trim();
  if (!from || from === tip) return { from, files: [] };
  return { from, files: git(path, ["diff", "--name-only", from, tip]).out.split("\n").filter((f) => f && globs.some((g) => matches(g, f))) };
}
const diffText = (path, from, to, files) => {
  const d = git(path, ["diff", from, to, "--", ...files]).out.split("\n");
  return d.slice(0, DIFF_LINES).join("\n") + (d.length > DIFF_LINES ? `\n... (${d.length - DIFF_LINES} more lines: git -C "${slash(path)}" diff ${from.slice(0, 9)} ${to.slice(0, 9)} -- ${files.join(" ")})` : "");
};
const contractsOf = (contracts, files) => contracts.filter((c) => files.some((f) => c.files.some((g) => matches(g, f)))).map((c) => `"${c.name}"`).join(", ");

// ---------- notices from linked repos ----------
// Messages for one session from another repo's fanout done (a contract check its branch broke), kept in the
// receiving repo's git dir until that branch's session picks them up.
const INBOX = "fanout-linked-inbox.json";
export function postLinked(path, branch, text) {
  const common = repoInfo(path)?.common;
  if (!common) return false;
  const f = join(common, INBOX);
  let box = {}; try { box = JSON.parse(readFileSync(f, "utf8")); } catch { /* first */ }
  (box[branch] ??= []).push({ at: new Date().toISOString(), text });
  try { writeFileSync(f, JSON.stringify(box)); return true; } catch { return false; }
}
function takeLinked(common, branch) {
  const f = join(common, INBOX);
  if (!existsSync(f)) return [];
  let box; try { box = JSON.parse(readFileSync(f, "utf8")); } catch { return []; }
  const mine = box[branch] ?? [];
  if (!mine.length) return [];
  delete box[branch];
  try { writeFileSync(f, JSON.stringify(box)); } catch { return []; } // read-only: it comes again next time
  return mine.map((m) => m.text);
}

// The notice text for a session of this repo ("" when nothing is new): changes to contracts this repo uses,
// committed in the repos that own them, plus messages sent to this branch by another repo's contract check.
// Fast path, as for same-repo notices: when no ref of the owning repos moved, no git call at all.
export function linkedNotices({ root, gitDir, common, branch }) {
  const g = groupOf(root);
  if (!g || !branch) return "";
  const out = takeLinked(common, branch);
  const contracts = g.contracts.filter((c) => c.repo !== g.me && c.usedBy.includes(g.me) && g.repos[c.repo]);
  const file = join(gitDir, "fanout-linked.json");
  let st; try { st = JSON.parse(readFileSync(file, "utf8")); } catch { st = { stamps: {}, bases: {}, told: {} }; }
  const stamps = {};
  for (const r of new Set(contracts.map((c) => c.repo))) { const c = repoInfo(g.repos[r])?.common; stamps[r] = c ? refsStamp(c) : 0; }
  if (JSON.stringify(stamps) === JSON.stringify(st.stamps)) return out.join("\n\n");
  st.stamps = stamps;
  for (const repo of Object.keys(stamps)) {
    const path = g.repos[repo], base = baseOf(g, repo), mine = contracts.filter((c) => c.repo === repo), globs = mine.flatMap((c) => c.files);
    if (!base || !stamps[repo]) continue;
    const baseTip = git(path, ["rev-parse", "--verify", "--quiet", base]).out.trim();
    // Merged work: the base moved since this session first looked, and the move changed a contract file.
    const seen = st.bases[repo];
    if (seen && baseTip && seen !== baseTip) {
      const files = git(path, ["diff", "--name-only", seen, baseTip]).out.split("\n").filter((f) => f && globs.some((x) => matches(x, f)));
      if (files.length) {
        out.push(`fanout: new commits on ${base} of linked repo ${repo} changed ${files.join(", ")} (contract ${contractsOf(mine, files)}, which this repo uses). This is merged work; code here that reads or writes it may still follow the old version:\n${diffText(path, seen, baseTip, files)}\n`
          + `Check this repo's code against the new version and update what depends on it. If the change looks wrong for this repo, tell the user.`);
        logEvent(root, { kind: "notice", via: "linked", session: branch, from: `${repo}:${base}`, files }, common);
      }
    }
    if (baseTip) st.bases[repo] = baseTip;
    const claims = Object.values(readState(path).claims);
    for (const { branch: b, tip } of recentBranches(path, base)) {
      const key = `${repo}:${b}`, told = st.told[key];
      if (told?.tip === tip) continue;
      const { from, files } = contractChange(path, base, tip, globs);
      const since = told?.tip ? git(path, ["diff", "--name-only", told.tip, tip]).out.split("\n") : [];
      const fresh = files.filter((f) => !(told?.files ?? []).includes(f) || since.includes(f));
      st.told[key] = { tip, files };
      if (!fresh.length) continue;
      const c = claims.find((x) => x.branch === b);
      const who = c ? `session "${c.name}" (branch ${b}${c.task ? `: ${c.task.slice(0, 120)}` : ""})` : `branch ${b}`;
      out.push(`fanout: in linked repo ${repo}, ${who} committed a change to ${fresh.join(", ")} (contract ${contractsOf(mine, fresh)}, which this repo uses). It isn't merged into ${repo}'s ${base} yet, and code here may still follow the old version:\n${diffText(path, from, tip, fresh)}\n`
        + `If your work here reads or writes this, build against the new version (and tell the user it depends on ${repo}'s branch ${b}). If the change looks wrong for this repo, tell the user, so the session in ${repo} hears before it merges.`);
      logEvent(root, { kind: "notice", via: "linked", session: branch, from: key, files: fresh }, common);
    }
  }
  try { writeFileSync(file, JSON.stringify(st)); } catch { /* read-only git dir: told again next time */ }
  return out.join("\n\n");
}

// ---------- claims from linked repos ----------
// The live claims of the other repos in this repo's group, named <repo>:<name> so they never clash with this
// repo's own, for the same-work check and the session-start list.
export function linkedClaims(cwd) {
  const g = groupOf(cwd);
  if (!g) return [];
  const out = [];
  for (const [repo, path] of Object.entries(g.repos)) {
    if (repo === g.me || !existsSync(path) || !repoInfo(path)) continue;
    for (const c of liveClaims(path, baseOf(g, repo))) if (!c.refusedAs && !c.checking) out.push({ ...c, name: `${repo}:${c.name}`, repo });
  }
  return out;
}

// ---------- the overview ----------
export function linkedOverview(cwd) {
  const g = groupOf(cwd);
  if (!g) return [];
  const lines = [];
  for (const [repo, path] of Object.entries(g.repos)) {
    if (repo === g.me) continue;
    if (!existsSync(path) || !repoInfo(path)) { lines.push(`linked repo ${repo}: ${slash(path)} isn't there (fanout links)`); continue; }
    const base = baseOf(g, repo), claims = liveClaims(path, base);
    const { checkouts } = checkoutOverlap(path, base);
    lines.push(`linked repo ${repo} (${slash(path)}, base ${base}):`);
    const claimOf = (b) => claims.filter((c) => c.branch === b).map((c) => `claimed: ${c.name}, ${c.task || "no task"}`).join("; ");
    for (const c of checkouts) { const k = claimOf(c.name); lines.push(`  ${c.name}: ${c.files.length} file(s) changed${c.dirty.length ? ` (${c.dirty.length} uncommitted)` : ""}${k ? ` [${k}]` : ""}`); }
    for (const c of claims.filter((c) => !checkouts.some((k) => k.name === c.branch))) lines.push(`  ${c.branch}: claimed ${c.name}, ${c.task || "no task"} (no changes yet)`);
    if (!checkouts.length && !claims.length) lines.push("  no active checkout or claim");
  }
  for (const c of g.contracts) {
    const path = g.repos[c.repo];
    if (!path || !existsSync(path) || !repoInfo(path)) continue;
    const base = baseOf(g, c.repo);
    const hits = recentBranches(path, base).map(({ branch, tip }) => ({ branch, files: contractChange(path, base, tip, c.files).files })).filter((x) => x.files.length);
    const users = c.usedBy.join(", ") || "no repo";
    if (!hits.length) lines.push(`contract ${c.name} (${c.repo}: ${c.files.join(", ")}): no branch of ${c.repo} changes it; used by ${users}`);
    for (const h of hits) lines.push(`CONTRACT ${c.name}: ${c.repo === g.me ? "this repo's" : `${c.repo}'s`} branch ${h.branch} changes ${h.files.join(", ")}, used by ${users}`);
  }
  return lines;
}

// ---------- contract checks (fanout done) ----------
// A contract check's command with each {repo} replaced by a checkout of that repo. Unknown names stay as they
// are, so a typo fails loudly in the shell rather than pointing somewhere else.
export const fillCheck = (cmd, paths) => cmd.replace(/\{([\w.-]+)\}/g, (m, n) => (paths[n] ? slash(paths[n]) : m));
export const checkNames = (cmd) => [...String(cmd).matchAll(/\{([\w.-]+)\}/g)].map((m) => m[1]);

// A detached checkout of commit in repo path, outside every repo (nothing in anyone's status), with the
// repo's .worktreeinclude files copied in. Returns its folder, or null.
function scratchTree(path, commit, made) {
  const dir = mkdtempSync(join(tmpdir(), "fanout-linked-"));
  if (!git(path, ["worktree", "add", "-q", "--detach", dir, commit]).ok) { rmSync(dir, { recursive: true, force: true }); return null; }
  made.push([path, dir]);
  try { copyIncludes(path, dir); } catch { /* nothing to copy */ }
  return dir;
}
const dropTree = (path, dir) => { git(path, ["worktree", "remove", "--force", dir]); try { rmSync(dir, { recursive: true, force: true }); } catch { /* gone */ } };

// Every contract check this repo takes part in, for this session's checkout. { result, lines, culprit } with
// result ok | broke (this branch) | broke_other (a linked repo's branch: its session is told) | base_fails, or
// null when there's nothing to check.
export function contractChecks(cwd, { branch, base }) {
  const g = groupOf(cwd);
  if (!g) return null;
  const list = g.contracts.filter((c) => c.check && (c.repo === g.me || c.usedBy.includes(g.me)));
  if (!list.length) return null;
  const here = git(cwd, ["rev-parse", "--show-toplevel"]).out.trim() || cwd;
  const lines = [], rank = { ok: 0, broke_other: 1, broke: 2, base_fails: 3 };
  let result = "ok", culprit = null;
  const worse = (r, who = null) => { if (rank[r] > rank[result]) { result = r; culprit = who; } };
  for (const c of list) {
    const others = [...new Set([c.repo, ...c.usedBy])].filter((r) => r !== g.me);
    const missing = others.filter((r) => !g.repos[r] || !existsSync(g.repos[r]) || !repoInfo(g.repos[r]));
    if (missing.length) { lines.push(`CONTRACT SKIPPED ${c.name}: linked repo ${missing.join(", ")} isn't there (fanout links)`); continue; }
    const made = [];
    try {
      const run = (paths) => {
        const cmd = fillCheck(c.check, { [g.me]: here, ...paths }), r = runPlanCmd(cmd, here);
        return { ok: r.status === 0, cmd, status: r.status, tail: failureLines(`${r.stdout ?? ""}${r.stderr ?? ""}`, 20) };
      };
      const bases = {}, baseTrees = {};
      for (const r of others) {
        bases[r] = baseOf(g, r);
        baseTrees[r] = bases[r] && scratchTree(g.repos[r], bases[r], made);
        if (!baseTrees[r]) throw new Error(`couldn't check out ${r}'s ${bases[r] ?? "base"}`);
      }
      const atBases = others.map((r) => `${r}'s ${bases[r]}`).join(", ");
      const first = run(baseTrees);
      if (!first.ok) {
        // Broken by this branch, or already broken before it? The same check on this repo's base tells.
        const mineBase = base && scratchTree(here, base, made), before = mineBase ? run({ ...baseTrees, [g.me]: mineBase }) : null;
        if (before && !before.ok) { lines.push(`CONTRACT BASE FAILS ${c.name}: \`${first.cmd}\` already fails with ${g.me}'s ${base} and ${atBases}. Fix the bases first.`, first.tail); worse("base_fails"); }
        else { lines.push(`CONTRACT BROKE ${c.name}: \`${first.cmd}\` exited ${first.status} with this branch (${branch}) and ${atBases}${before ? `; it passes with ${g.me}'s ${base}` : ""}. Your change breaks what ${others.join(", ")} expects${c.repo === g.me ? " from this repo" : ""}: fix it on your branch, or tell the user if ${others.join(", ")} must change instead.`, first.tail); worse("broke", branch); }
        continue;
      }
      lines.push(`CONTRACT OK ${c.name} with ${atBases}`);
      // Then each linked branch that could break it, one repo at a time, the others at their bases.
      for (const r of others) {
        const path = g.repos[r];
        let cands = recentBranches(path, bases[r]);
        cands = r === c.repo ? cands.filter((x) => contractChange(path, bases[r], x.tip, c.files).files.length)
          : cands.filter((x) => git(path, ["merge-base", bases[r], x.tip]).out.trim() !== x.tip).slice(0, MAX_BRANCHES);
        for (const x of cands) {
          const wt = scratchTree(path, x.tip, made);
          if (!wt) continue;
          const res = run({ ...baseTrees, [r]: wt });
          if (res.ok) { lines.push(`CONTRACT OK ${c.name} with ${r}'s branch ${x.branch}`); continue; }
          lines.push(`CONTRACT BROKE ${c.name}: \`${res.cmd}\` exited ${res.status} with ${r}'s branch ${x.branch} (it passes with ${r}'s ${bases[r]}). That branch's session has been told.`, res.tail);
          const told = postLinked(path, x.branch, `fanout: the contract check "${c.name}" fails in linked repo ${g.me} with your branch ${x.branch}: \`${c.check}\` exited ${res.status}. It passes with ${r}'s ${bases[r]}, so your change breaks what ${g.me} expects${c.repo === r ? " from this repo" : ""}:\n${res.tail}\nFix it on your branch so both repos work, or tell the user if ${g.me} must change instead.`);
          logEvent(cwd, { kind: "contract", contract: c.name, session: branch, culprit: `${r}:${x.branch}`, told });
          worse("broke_other", `${r}:${x.branch}`);
        }
      }
    } catch (e) { lines.push(`CONTRACT SKIPPED ${c.name}: ${e.message}`); }
    finally { for (const [p, d] of made.reverse()) dropTree(p, d); }
  }
  return { result, lines, culprit };
}

// ---------- commands ----------
const optOf = (argv, f) => { const i = argv.indexOf(f); return i >= 0 ? argv[i + 1] : undefined; };
const OPTS = ["--group", "--files", "--repo", "--used-by", "--check", "--cwd", "--base"];
const positional = (argv) => argv.filter((a, i) => !a.startsWith("--") && !(i > 0 && OPTS.includes(argv[i - 1])));
const list = (s) => String(s ?? "").split(",").map((x) => x.trim()).filter(Boolean);

// fanout link etl=D:/ETL tss-mcp=D:/tss-mcp: these repos and this one, in one group.
export function linkCmd(cwd, argv) {
  const m = mainCheckout(cwd);
  if (!m) { console.error("fanout link: run it inside a git repo (any checkout of it)."); return 2; }
  const pairs = positional(argv).map((a) => { const i = a.indexOf("="); return i > 0 ? [slugName(a.slice(0, i)), a.slice(i + 1)] : [null, a]; });
  if (!pairs.length) { console.error("usage: fanout link <name>=<path> [<name>=<path>...] [--group <g>] [--base <repo>=<branch>,...]   (this repo joins the group too)"); return 2; }
  const l = loadLinks(), adds = [];
  for (const [name0, p] of pairs) {
    const other = mainCheckout(resolve(cwd, p));
    if (!other) { console.error(`fanout link: ${p} isn't a git repo.`); return 1; }
    adds.push([name0 || slugName(basename(other.root)), slash(other.root)]);
  }
  const k = pathKey(m.root), all = [...adds];
  if (!all.some(([, p]) => pathKey(p) === k)) all.unshift([slugName(basename(m.root)), slash(m.root)]);
  // The group one of these repos is already in, else a new one.
  const find = (p) => Object.entries(l.groups).find(([, g]) => Object.values(g.repos ?? {}).some((q) => pathKey(q) === pathKey(p)))?.[0];
  const existing = [...new Set(all.map(([, p]) => find(p)).filter(Boolean))];
  if (existing.length > 1) { console.error(`fanout link: these repos are already in different groups (${existing.join(", ")}). Unlink one first: fanout unlink <name>.`); return 1; }
  const gname = optOf(argv, "--group") ?? existing[0] ?? all[0][0];
  const g = (l.groups[gname] ??= { repos: {}, contracts: [] });
  g.repos ??= {}; g.contracts ??= [];
  for (const [name, p] of all) {
    const same = Object.entries(g.repos).find(([, q]) => pathKey(q) === pathKey(p));
    if (same && same[0] !== name) delete g.repos[same[0]];
    if (g.repos[name] && pathKey(g.repos[name]) !== pathKey(p)) { console.error(`fanout link: the name ${name} is already ${g.repos[name]} in group ${gname}; pick another: <name>=${p}`); return 1; }
    g.repos[name] = p;
  }
  // --base etl=origin/main,boq=develop: the branch a repo's sessions are measured against, when the default
  // guess (origin's default branch, or main) is wrong for it.
  for (const [name, b] of list(optOf(argv, "--base")).map((x) => x.split("="))) {
    if (!g.repos[name] || !b) { console.error(`fanout link: --base takes <repo>=<branch> for a repo in the group (${Object.keys(g.repos).join(", ")}).`); return 1; }
    if (!git(g.repos[name], ["rev-parse", "--verify", "--quiet", b]).ok) { console.error(`fanout link: ${name} has no branch ${b}.`); return 1; }
    (g.bases ??= {})[name] = b;
  }
  saveLinks(l);
  console.log(`Linked in group ${gname}: ${Object.entries(g.repos).map(([n, p]) => `${n} (${p})`).join(", ")}.`);
  console.log(`Saved in ${slash(linksFile())}. Next, say which files cross between them: fanout contract <name> --repo <owner> --files <globs> --used-by <repos> [--check "<cmd>"]`);
  return 0;
}

export function contractCmd(cwd, argv) {
  const l = loadLinks(), g = groupOf(cwd, l), [name0] = positional(argv), name = slugName(name0 ?? "");
  if (!g) { console.error("fanout contract: this repo isn't linked to another yet. First: fanout link <name>=<path>"); return 2; }
  const repo = optOf(argv, "--repo") ?? g.me, files = list(optOf(argv, "--files")), check = optOf(argv, "--check");
  if (!name || !files.length) { console.error(`usage: fanout contract <name> --files a,b [--repo <owner>] [--used-by r1,r2] [--check "<cmd>"]   repos here: ${Object.keys(g.repos).join(", ")}`); return 2; }
  const usedBy = optOf(argv, "--used-by") ? list(optOf(argv, "--used-by")) : Object.keys(g.repos).filter((r) => r !== repo);
  const unknown = [repo, ...usedBy, ...(check ? checkNames(check) : [])].filter((r) => !g.repos[r]);
  if (unknown.length) { console.error(`fanout contract: no repo named ${[...new Set(unknown)].join(", ")} in group ${g.name} (repos: ${Object.keys(g.repos).join(", ")}).`); return 1; }
  const grp = l.groups[g.name];
  grp.contracts = (grp.contracts ?? []).filter((c) => c.name !== name);
  grp.contracts.push({ name, repo, files, usedBy, ...(check ? { check } : {}) });
  saveLinks(l);
  console.log(`Contract ${name}: ${repo}'s ${files.join(", ")}, used by ${usedBy.join(", ")}${check ? `; checked in fanout done with: ${check}` : ""}.`);
  return 0;
}

export function unlinkCmd(cwd, argv) {
  const l = loadLinks(), g = groupOf(cwd, l), name = positional(argv)[0];
  if (!g || !name || !g.repos[name]) { console.error(`usage: fanout unlink <name>${g ? `   (repos: ${Object.keys(g.repos).join(", ")})` : ""}`); return 2; }
  const grp = l.groups[g.name];
  delete grp.repos[name];
  grp.contracts = (grp.contracts ?? []).filter((c) => c.repo !== name).map((c) => ({ ...c, usedBy: (c.usedBy ?? []).filter((r) => r !== name) }));
  if (Object.keys(grp.repos).length < 2) delete l.groups[g.name];
  saveLinks(l);
  console.log(`Unlinked ${name}.`);
  return 0;
}

export function showLinks(cwd) {
  const l = loadLinks(), g = groupOf(cwd, l);
  if (!Object.keys(l.groups).length) { console.log(`No linked repos (${slash(linksFile())}). Link some: fanout link <name>=<path>`); return 0; }
  for (const [name, grp] of Object.entries(l.groups)) {
    console.log(`group ${name}${g?.name === name ? ` (this repo is ${g.me})` : ""}:`);
    for (const [r, p] of Object.entries(grp.repos ?? {})) {
      const there = existsSync(p) && repoInfo(p);
      console.log(`  ${r}  ${p}${there ? `  (base ${linkedBase(p, grp.bases?.[r]) ?? "?"}${grp.bases?.[r] ? ", set" : ""})` : "  (not there)"}`);
    }
    for (const c of grp.contracts ?? []) console.log(`  contract ${c.name}: ${c.repo}'s ${(c.files ?? []).join(", ")}, used by ${(c.usedBy ?? []).join(", ") || "no repo"}${c.check ? `\n    check: ${c.check}` : ""}`);
  }
  return 0;
}
