import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { scan } from "../lib/scan.mjs";
import { tree, cli, serve, healthy, page } from "./helpers.mjs";

const repo = async (files) => {
  const report = await scan({ repo: tree(files) });
  return { report, get: (id) => report.results.find((r) => r.id === id) };
};
const pkg = (o) => JSON.stringify({ name: "x", ...o });
const git = (dir, ...a) => execFileSync("git", ["-C", dir, ...a], { stdio: "pipe" });

test("detects frameworks from manifests and files", async () => {
  const is = async (files, want) => assert.equal((await repo(files)).report.framework, want);
  await is({ "package.json": pkg({ dependencies: { next: "16" } }) }, "nextjs");
  await is({ "package.json": pkg({ dependencies: { astro: "5" }, devDependencies: { vite: "7" } }) }, "astro");
  await is({ "package.json": pkg({ dependencies: { nuxt: "4" } }) }, "nuxt");
  await is({ "package.json": pkg({ devDependencies: { "@sveltejs/kit": "2", vite: "7" } }) }, "sveltekit");
  await is({ "package.json": pkg({ devDependencies: { vite: "7", react: "19" } }) }, "vite-spa");
  await is({ "style.css": "/*\nTheme Name: Mine\n*/", "functions.php": "<?php" }, "wordpress");
  await is({ "index.html": "<h1>x</h1>" }, "static-html");
});

test("release foundations: ci, tests, lockfile, monitoring", async () => {
  const bad = await repo({ "package.json": pkg({ scripts: { test: 'echo "Error: no test specified" && exit 1' } }) });
  for (const id of ["rel.ci", "rel.tests", "rel.lockfile"]) assert.equal(bad.get(id).status, "fail", id);
  const good = await repo({ "package.json": pkg({ scripts: { test: "vitest run" }, dependencies: { "@sentry/nextjs": "9" } }), "package-lock.json": "{}", ".github/workflows/ci.yml": "steps:\n - run: npm test" });
  for (const id of ["rel.ci", "rel.tests", "rel.lockfile", "rel.monitoring"]) assert.equal(good.get(id).status, "pass", id);
});

test("secrets are located without being printed", async () => {
  const secret = "sk_" + "live_" + "a1B2c3D4e5F6g7H8i9J0k1L2";
  const r = await repo({ "src/pay.js": `const a = 1;\nconst k = "${secret}";` });
  assert.equal(r.get("sec.secrets").status, "fail");
  assert.match(r.get("sec.secrets").evidence, /src\/pay\.js:2/);
  assert.ok(!JSON.stringify(r.report).includes(secret));
});

test("a tracked .env fails; an ignored one passes", async () => {
  const dir = tree({ ".env": "A=1", "a.js": "1" });
  git(dir, "init", "-q"); git(dir, "add", "-A");
  const st = async () => (await scan({ repo: dir })).results.find((r) => r.id === "sec.env-tracked").status;
  assert.equal(await st(), "fail");
  git(dir, "rm", "-q", "--cached", ".env");
  assert.equal(await st(), "pass");
});

test("database checks apply only to data-backed projects", async () => {
  assert.equal((await repo({ "package.json": pkg({}) })).get("db.migrations").status, "na");
  assert.equal((await repo({ "package.json": pkg({ dependencies: { "@prisma/client": "7" } }), "prisma/schema.prisma": "model A { id Int @id }" })).get("db.migrations").status, "fail");
  assert.equal((await repo({ "package.json": pkg({ dependencies: { "@prisma/client": "7" } }), "prisma/migrations/1_a/migration.sql": "create table a();" })).get("db.migrations").status, "pass");
});

test("Supabase tables without row level security fail and are named", async () => {
  const mig = (sql) => repo({ "package.json": pkg({ dependencies: { "@supabase/supabase-js": "2" } }), "supabase/migrations/1.sql": sql });
  const bad = await mig(`create table public.notes (id int);\n-- alter table notes enable row level security;\ncreate table if not exists "todos" (id int); alter table "public"."todos" enable row level security;`);
  assert.equal(bad.get("db.rls").status, "fail");
  assert.match(bad.get("db.rls").evidence, /notes/);
  assert.ok(!bad.get("db.rls").evidence.includes("todos"));
  assert.equal((await mig("create table private.audit (id int); create table old (id int); drop table old;")).get("db.rls").status, "pass");
});

test("cli writes reports, and exit codes separate gate failures from errors", async () => {
  const s = await serve(healthy({ "/": page({ head: '<meta name="robots" content="noindex">' }) }));
  try {
    const out = join(tree({}), "r");
    const ok = await cli("scan", "--url", s.origin, "--out", out);
    assert.equal(ok.code, 0, ok.stderr);
    assert.ok(JSON.parse(readFileSync(join(out, "report.json"))).results.length > 40);
    assert.match(readFileSync(join(out, "report.md"), "utf8"), /Home/i);
    assert.equal((await cli("scan", "--url", s.origin, "--fail-on", "critical")).code, 1);
    const cmp = await cli("compare", "--before", join(out, "report.json"), "--after", join(out, "report.json"));
    assert.equal(cmp.code, 0, cmp.stderr);
  } finally { await s.close(); }
  assert.equal((await cli("scan", "--url", "http://127.0.0.1:9")).code, 2);
  assert.equal((await cli("scan")).code, 2);
  assert.equal((await cli("scan", "--dir", ".", "--fail-on", "hgih")).code, 2);
  assert.equal((await cli("scan", "--dir", ".", "--nope", "1")).code, 2);
});

test("the GitHub Action entry reads inputs, writes outputs and fails the job", async () => {
  const { execFile } = await import("node:child_process");
  const dir = tree({ "site/index.html": '<title>x</title><meta name="robots" content="noindex">', "out.txt": "" });
  const action = new URL("../action.mjs", import.meta.url).pathname;
  const env = { PATH: process.env.PATH, INPUT_DIR: join(dir, "site"), "INPUT_FAIL-ON": "critical", INPUT_REPO: "", GITHUB_OUTPUT: join(dir, "out.txt"), GITHUB_STEP_SUMMARY: join(dir, "sum.md") };
  const code = await new Promise((ok) => execFile(process.execPath, [action], { env }, (e) => ok(e ? e.code : 0)));
  assert.equal(code, 1);
  assert.match(readFileSync(join(dir, "out.txt"), "utf8"), /score=\d+\ngrade=/);
  assert.match(readFileSync(join(dir, "sum.md"), "utf8"), /Home page is indexable/);
});
