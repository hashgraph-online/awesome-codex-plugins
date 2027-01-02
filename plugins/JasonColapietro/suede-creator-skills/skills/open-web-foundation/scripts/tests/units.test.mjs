import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { parseHtml, all, accessibleName, visibleText } from "../lib/html.mjs";
import { parseRobots, isAllowed } from "../lib/robots.mjs";
import { scoreResults, compareReports, gate } from "../lib/score.mjs";
import { CHECKS, AREAS } from "../lib/catalog.mjs";
import { FRAMEWORKS } from "../lib/repo.mjs";
import { toMarkdown } from "../lib/report.mjs";

const refs = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "references", "recipes");

test("html parser ignores markup inside comments and scripts", () => {
  const d = parseHtml(`<!-- <h1>no</h1> --><script>var a = "<h1>no</h1>";</script><h1 class=x data-a='1>2'>Yes &amp; more</h1>`);
  const h = all(d, "h1");
  assert.equal(h.length, 1);
  assert.equal(visibleText(h[0]), "Yes & more");
  assert.equal(h[0].attrs["data-a"], "1>2");
});

test("visible text skips scripts, templates and hidden elements", () => {
  assert.equal(visibleText(parseHtml(`<p>a</p><script>b</script><template>c</template><div hidden>d</div><p>e</p>`)), "a e");
});

test("accessible name uses aria-label, image alt and text", () => {
  const n = (h) => accessibleName(all(parseHtml(h), "a")[0]);
  assert.equal(n(`<a aria-label="Cart"><svg></svg></a>`), "Cart");
  assert.equal(n(`<a><img alt="Home" src="x"></a>`), "Home");
  assert.equal(n(`<a><svg><title>Menu</title></svg></a>`), "Menu");
  assert.equal(n(`<a><svg></svg></a>`), "");
});

test("robots: longest match wins, allow wins ties, own group replaces star", () => {
  const r = parseRobots("User-agent: *\nDisallow: /private\nAllow: /private/ok\n\nUser-agent: GPTBot\nUser-agent: CCBot\nDisallow: /\n");
  assert.equal(isAllowed(r, "Googlebot", "/private/x"), false);
  assert.equal(isAllowed(r, "Googlebot", "/private/ok"), true);
  assert.equal(isAllowed(r, "gptbot", "/"), false);
  assert.equal(isAllowed(r, "CCBot", "/a"), false);
  assert.equal(isAllowed(r, "PerplexityBot", "/a"), true);
});

test("robots: wildcards, end anchors and an empty disallow", () => {
  const r = parseRobots("User-agent: *\nDisallow: /*.pdf$\nDisallow:\n");
  assert.equal(isAllowed(r, "x", "/a.pdf"), false);
  assert.equal(isAllowed(r, "x", "/a.pdf?x"), true);
});

const res = (id, status, extra = {}) => ({ id, status, evidence: "", urls: [], ...extra });
const ids = (sev) => CHECKS.filter((c) => c.severity === sev).map((c) => c.id);

test("unknown and n/a lower coverage or vanish, and never add points", () => {
  const [a, b, c] = ids("medium");
  const s = scoreResults([res(a, "pass"), res(b, "unknown"), res(c, "na")]);
  assert.equal(s.score, 100);
  assert.equal(s.coverage, 50);
  assert.equal(scoreResults([res(a, "unknown")]).score, null);
});

test("a critical failure caps the grade at D", () => {
  const s = scoreResults([res(ids("critical")[0], "fail"), ...ids("high").map((i) => res(i, "pass"))]);
  assert.ok(s.score <= 69);
  assert.equal(s.grade, "D");
});

test("comparison scores only checks measured in both runs", () => {
  const [a, b] = ids("medium");
  const before = { results: [res(a, "fail"), res(b, "unknown")] };
  const after = { results: [res(a, "pass"), res(b, "fail")] };
  const c = compareReports(before, after);
  assert.deepEqual(c.fixed, [a]);
  assert.deepEqual(c.newlyMeasuredFailures, [b]);
  assert.deepEqual(c.regressed, []);
  assert.equal(c.before.score, 0);
  assert.equal(c.after.score, 100);
});

test("gate fails on severity, minimum score and regressions, separately", () => {
  const [a] = ids("high");
  const bad = { results: [res(a, "fail")] };
  assert.equal(gate(bad, { failOn: "critical" }).ok, true);
  assert.equal(gate(bad, { failOn: "high" }).ok, false);
  assert.equal(gate(bad, { failOn: "medium" }).ok, false);
  assert.equal(gate(bad, { minScore: 50 }).ok, false);
  assert.equal(gate(bad, { baseline: { results: [res(a, "pass")] } }).ok, false);
  assert.equal(gate(bad, { baseline: bad }).ok, true);
  assert.equal(gate({ results: [res(a, "unknown")] }, { minScore: 1 }).ok, false, "nothing measured cannot pass a score gate");
});

test("markdown report neutralises page-controlled text", () => {
  const md = toMarkdown({ target: { url: "http://x" }, generatedAt: "t", results: [res(ids("high")[0], "fail", { evidence: "a|b\n<img src=x onerror=1> [x](http://evil)" })], score: { score: 0, grade: "F", coverage: 100, areas: {} } });
  assert.ok(!md.includes("<img"));
  assert.ok(!md.includes("[x](http://evil)"));
  assert.ok(md.includes("a\\|b"));
});

test("catalog is complete: twelve areas, unique ids, a fix for each check", () => {
  assert.equal(Object.keys(AREAS).length, 12);
  assert.equal(new Set(CHECKS.map((c) => c.id)).size, CHECKS.length);
  for (const area of Object.keys(AREAS)) assert.ok(CHECKS.some((c) => c.area === area), area);
  for (const c of CHECKS) {
    assert.ok(c.fix.length > 10, c.id);
    assert.ok(["critical", "high", "medium", "low"].includes(c.severity), c.id);
  }
});

test("each framework has a recipe whose check ids exist", () => {
  const known = new Set(CHECKS.map((c) => c.id));
  for (const f of Object.keys(FRAMEWORKS)) assert.ok(existsSync(join(refs, `${f}.md`)), f);
  for (const f of readdirSync(refs)) {
    const used = [...readFileSync(join(refs, f), "utf8").matchAll(/`([a-z0-9]+\.[a-z0-9-]+)`/g)].map((m) => m[1]).filter((i) => AREAS[i.split(".")[0]]);
    assert.ok(used.length > 5, f);
    for (const id of used) assert.ok(known.has(id), `${f}: ${id}`);
  }
});

test("the published check list matches the catalog", async () => {
  const { checksDoc, path } = await import("../checks-doc.mjs");
  assert.equal(readFileSync(path, "utf8"), checksDoc());
});
