import { execFileSync } from "node:child_process";
import { existsSync, lstatSync, readFileSync, readdirSync } from "node:fs";
import { basename, join } from "node:path";

// Order matters: meta-frameworks also depend on Vite.
export const FRAMEWORKS = {
  nextjs: (d) => d.next, astro: (d) => d.astro, nuxt: (d) => d.nuxt, sveltekit: (d) => d["@sveltejs/kit"],
  "vite-spa": (d) => d.vite || d["react-scripts"],
  wordpress: (d, r) => r.has("wp-config.php") || r.files.some((f) => /(^|\/)wp-content\//.test(f)) || /Theme Name:/i.test(r.read("style.css")),
  "static-html": (d, r) => r.has("index.html"),
};
const SKIP = new Set(["node_modules", ".git", ".next", ".nuxt", ".svelte-kit", ".astro", ".vercel", "dist", "build", "out", "vendor", "coverage"]);
const LIVE_KEYS = [
  ["Stripe live secret key", /\b[sr]k_live_[0-9A-Za-z]{20,}/], ["AWS access key", /\bAKIA(?![0-9A-Z]*EXAMPLE)[0-9A-Z]{16}\b/],
  ["GitHub token", /\b(gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{60,})/], ["Anthropic key", /\bsk-ant-[A-Za-z0-9_-]{30,}/],
  ["OpenAI key", /\bsk-(proj|svcacct)-[A-Za-z0-9_-]{30,}/], ["Slack token", /\bxox[abpr]-[A-Za-z0-9-]{20,}/],
  ["Google API service key", /"private_key":\s*"-----BEGIN/], ["Private key", /-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----\s*\n?[A-Za-z0-9+/=]{20}/],
  ["Supabase secret key", /\bsb_secret_[A-Za-z0-9_-]{20,}/],
];
const DB = /^(@prisma\/client|prisma|drizzle-orm|typeorm|sequelize|knex|kysely|pg|postgres|mysql2|better-sqlite3|mongoose|mongodb|@supabase\/supabase-js|@neondatabase\/serverless)$/;

function open(dir) {
  let files;
  let git = false;
  try {
    files = execFileSync("git", ["-C", dir, "ls-files", "-z"], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"], maxBuffer: 1 << 28 }).split("\0").filter(Boolean);
    git = files.length > 0;
  } catch { /* not a git checkout */ }
  if (!git) {
    files = [];
    (function rec(d, rel) {
      for (const e of readdirSync(d, { withFileTypes: true })) {
        if (e.isDirectory()) { if (!SKIP.has(e.name)) rec(join(d, e.name), `${rel}${e.name}/`); } else if (e.isFile()) files.push(rel + e.name);
      }
    })(dir, "");
  }
  const read = (f) => {
    const p = join(dir, f);
    if (!existsSync(p)) return "";
    const st = lstatSync(p); // symlinks are skipped so a repo cannot point the scanner elsewhere
    return st.isFile() && st.size < 1_000_000 ? readFileSync(p, "utf8") : "";
  };
  return { dir, files, git, read, has: (f) => files.includes(f) };
}

export function rlsGaps(sql) {
  const clean = sql.replace(/--.*$/gm, "").replace(/\/\*[\s\S]*?\*\//g, "").replaceAll('"', "");
  const open = new Set();
  const NAME = "(?:([a-z_][\\w]*)\\.)?([a-z_][\\w]*)";
  const re = new RegExp(`create\\s+table\\s+(?:if\\s+not\\s+exists\\s+)?${NAME}|drop\\s+table\\s+(?:if\\s+exists\\s+)?${NAME}|alter\\s+table\\s+(?:if\\s+exists\\s+)?(?:only\\s+)?${NAME}\\s+(enable|disable)\\s+row\\s+level\\s+security`, "gi");
  for (const m of clean.matchAll(re)) {
    const [schema, table] = [m[1] ?? m[3] ?? m[5] ?? "public", (m[2] ?? m[4] ?? m[6]).toLowerCase()];
    if (schema.toLowerCase() !== "public") continue;
    if (m[2] || /disable/i.test(m[7] ?? "")) open.add(table); else open.delete(table);
  }
  return { gaps: [...open], dynamic: /execute\s+[\s\S]{0,200}row\s+level\s+security/i.test(clean) };
}

export function repoChecks(dir) {
  const r = open(dir);
  const out = [];
  const put = (id, status, evidence) => out.push({ id, status, evidence, urls: [] });
  let pkg = null;
  try { pkg = JSON.parse(r.read("package.json")); } catch { /* none */ }
  const deps = { ...pkg?.dependencies, ...pkg?.devDependencies };
  const framework = Object.keys(FRAMEWORKS).find((f) => FRAMEWORKS[f](deps, r)) ?? null;

  const hits = [];
  for (const f of r.files) {
    if (/\.(png|jpe?g|gif|webp|avif|ico|pdf|zip|gz|woff2?|ttf|mp[34]|mov|map)$/i.test(f) || /(^|\/)\.env/.test(f)) continue;
    r.read(f).split("\n").forEach((line, i, lines) => {
      for (const [kind, re] of LIVE_KEYS) if (re.test(kind === "Private key" ? `${line}\n${lines[i + 1] ?? ""}` : line)) { if (!hits.some((h) => h === `${kind} at ${f}:${i + 1}`)) hits.push(`${kind} at ${f}:${i + 1}`); }
    });
  }
  put("sec.secrets", hits.length ? "fail" : "pass", hits.length ? `${hits.slice(0, 5).join("; ")}. Values withheld.` : `${r.files.length} file(s) searched for live key formats.`);
  const env = r.files.filter((f) => /^\.env(\..+)?$/.test(basename(f)) && !/(example|sample|template|defaults)$/i.test(f));
  if (r.git) put("sec.env-tracked", env.length ? "fail" : "pass", env.length ? `Tracked: ${env.slice(0, 5).join(", ")}.` : "No environment file is tracked.");
  else put("sec.env-tracked", "unknown", "Not a git checkout.");

  const dbDeps = Object.keys(deps).filter((d) => DB.test(d));
  const usesDb = dbDeps.length || r.files.some((f) => /^supabase\/|schema\.prisma$|\.sql$/.test(f));
  const migrations = r.files.filter((f) => /(^|\/)(migrations?|drizzle|alembic)\/.*\.(sql|ts|js|mjs|py|php|rb)$/i.test(f));
  const documentDb = dbDeps.length > 0 && dbDeps.every((d) => /^mongo/.test(d));
  put("db.migrations", !usesDb || documentDb ? "na" : migrations.length ? "pass" : "fail", !usesDb ? "No database dependency found." : documentDb ? "Document database." : migrations.length ? `${migrations.length} migration file(s).` : `Uses ${dbDeps.join(", ") || "SQL"} and no migrations are in the repository.`);
  const sb = r.files.filter((f) => /(^|\/)supabase\/migrations\/.*\.sql$/.test(f)).sort();
  if (!sb.length) put("db.rls", deps["@supabase/supabase-js"] ? "unknown" : "na", deps["@supabase/supabase-js"] ? "Supabase is used and its migrations are not in the repository. Run the Supabase security advisor." : "No Supabase schema.");
  else {
    const { gaps, dynamic } = rlsGaps(sb.map(r.read).join("\n"));
    put("db.rls", !gaps.length ? "pass" : dynamic ? "unknown" : "fail", !gaps.length ? `${sb.length} migration(s) read.` : dynamic ? "RLS is enabled by dynamic SQL. Confirm in the database." : `RLS is not enabled on: ${gaps.slice(0, 10).join(", ")}.`);
  }

  const ci = r.files.filter((f) => /^\.github\/workflows\/.*\.ya?ml$|^\.gitlab-ci\.yml$|^\.circleci\/config\.yml$|^azure-pipelines\.yml$|^bitbucket-pipelines\.yml$/.test(f));
  const runs = ci.some((f) => /\b(test|build|lint|typecheck|check)\b/i.test(r.read(f)));
  put("rel.ci", runs ? "pass" : "fail", runs ? ci[0] : ci.length ? "Workflows exist, none builds or tests." : "No CI configuration.");
  const script = pkg?.scripts?.test;
  const testFiles = r.files.filter((f) => /\.(test|spec)\.[cm]?[jt]sx?$|(^|\/)(test_[^/]+|[^/]+_test)\.py$|(^|\/)(tests|cypress|e2e)\/.*\.(php|[jt]sx?|py)$/.test(f));
  const tested = (script && !/no test specified/.test(script)) || testFiles.length;
  put("rel.tests", tested ? "pass" : "fail", tested ? (testFiles.length ? `${testFiles.length} test file(s).` : `npm test runs: ${script.slice(0, 80)}`) : "No test script or test files.");
  const lock = r.files.find((f) => /^(package-lock\.json|npm-shrinkwrap\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lockb?|composer\.lock)$/.test(f));
  const hasDeps = Object.keys(deps).length || pkg;
  put("rel.lockfile", lock ? "pass" : hasDeps ? "fail" : "na", lock ?? (hasDeps ? "package.json has no committed lockfile." : "No package manifest."));
  const mon = Object.keys(deps).find((d) => /^@sentry\/|^@bugsnag\/|^rollbar$|^dd-trace$|^@datadog\/|^newrelic$|^@opentelemetry\/|^@honeybadger|^@axiomhq\/|^posthog-node$|^@highlight-run\//.test(d));
  put("rel.monitoring", mon ? "pass" : "unknown", mon ?? "No monitoring package found. The host may report errors.");
  return { results: out, framework, notes: [] };
}
