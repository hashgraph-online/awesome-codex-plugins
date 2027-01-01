#!/usr/bin/env node
// The Open Web Foundation scanner by Suede. Node 22+, zero dependencies, read-only.
import { appendFileSync, mkdirSync, readFileSync, realpathSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import { BY_ID } from "./lib/catalog.mjs";
import { compareMarkdown, toMarkdown } from "./lib/report.mjs";
import { scan } from "./lib/scan.mjs";
import { compareReports, gate } from "./lib/score.mjs";

const HELP = `The Open Web Foundation scanner

  foundation.mjs scan [--url URL | --dir BUILD] [--repo PATH] [options]
  foundation.mjs compare --before a/report.json --after b/report.json

  --url URL          crawl a site you manage (GET and HEAD only, follows robots.txt)
  --dir PATH         read a static build folder
  --repo PATH        read source: CI, tests, migrations, secrets
  --origin URL       production origin, when scanning a preview or local build
  --max-pages N      pages to sample (25 for a URL, 200 for a folder)
  --out DIR          write report.json and report.md
  --fail-on LEVEL    exit 1 on failures at critical, high, medium or low and above
  --min-score N      exit 1 below this score
  --baseline FILE    exit 1 when a check that passed in this report now fails

Exit codes: 0 done, 1 gate failed, 2 the scan could not run.`;

const OPTIONS = Object.fromEntries("url dir repo origin max-pages out fail-on min-score baseline before after".split(" ").map((k) => [k, { type: "string" }]));
const usage = (m) => { throw new Error(`${m}\n\n${HELP}`); };
const number = (v, name, min, max) => { const n = Number(v); return Number.isInteger(n) && n >= min && n <= max ? n : usage(`--${name} must be a whole number from ${min} to ${max}`); };
const load = (f) => { const r = JSON.parse(readFileSync(f, "utf8")); return Array.isArray(r.results) ? r : usage(`${f} is not a scan report`); };

export async function main(argv) {
  const { values: v, positionals } = parseArgs({ args: argv, options: { ...OPTIONS, help: { type: "boolean", short: "h" } }, allowPositionals: true });
  const [cmd] = positionals;
  if (v.help) { console.log(HELP); return 0; }
  if (cmd === "compare") {
    if (!v.before || !v.after) usage("compare needs --before and --after");
    const md = compareMarkdown(compareReports(load(v.before), load(v.after)));
    if (v.out) { mkdirSync(v.out, { recursive: true }); writeFileSync(join(v.out, "comparison.md"), md); }
    console.log(md);
    return 0;
  }
  if (cmd !== "scan") usage(cmd ? `unknown command ${cmd}` : "choose scan or compare");
  if (!v.url && !v.dir && !v.repo) usage("scan needs --url, --dir or --repo");
  if (v["fail-on"] && !["none", "critical", "high", "medium", "low"].includes(v["fail-on"])) usage("--fail-on must be none, critical, high, medium or low");
  const minScore = v["min-score"] === undefined ? undefined : number(v["min-score"], "min-score", 0, 100);
  const maxPages = v["max-pages"] === undefined ? undefined : number(v["max-pages"], "max-pages", 1, 1000);
  for (const k of ["url", "origin"]) if (v[k] && !/^https?:$/.test(URL.parse(v[k])?.protocol)) usage(`--${k} must be a full http or https URL`);
  const baseline = v.baseline && load(v.baseline);

  const report = await scan({ url: v.url, dir: v.dir && resolve(v.dir), repo: v.repo && resolve(v.repo), origin: v.origin, maxPages });
  const md = toMarkdown(report);
  if (v.out) {
    mkdirSync(v.out, { recursive: true });
    writeFileSync(join(v.out, "report.json"), JSON.stringify(report, null, 2));
    writeFileSync(join(v.out, "report.md"), md);
  }
  if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, `${md}\n`);
  if (process.env.GITHUB_OUTPUT) appendFileSync(process.env.GITHUB_OUTPUT, `score=${report.score.score ?? ""}\ngrade=${report.score.grade}\n`);
  const s = report.score;
  console.log(`${s.score ?? "n/a"}/100 (${s.grade}), ${s.coverage}% of applicable checks measured`);
  for (const r of report.results) if (r.status === "fail") console.log(`  ${BY_ID.get(r.id).severity.padEnd(8)} ${r.id.padEnd(24)} ${r.evidence.replace(/[\u0000-\u001f\u007f-\u009f]+/g, " ")}`);
  const unknown = report.results.filter((r) => r.status === "unknown").length;
  if (unknown) console.log(`  ${unknown} check(s) still to verify`);
  const g = gate(report, { failOn: v["fail-on"], minScore, baseline });
  for (const r of g.reasons) console.error(`gate: ${r}`);
  return g.ok ? 0 : 1;
}

export async function run(argv) {
  try { process.exitCode = await main(argv); } catch (e) { console.error(`error: ${e.message}`); process.exitCode = 2; }
}
if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) await run(process.argv.slice(2));
