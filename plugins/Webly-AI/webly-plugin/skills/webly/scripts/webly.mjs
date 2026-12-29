#!/usr/bin/env node
/** Webly agent helper: anonymous deploys, local state for new sessions, and MCP setup. Zero dependencies. */
import { mkdir, mkdtemp, readFile, writeFile, readdir, open, link, unlink, lstat, stat, rm, rename, realpath } from 'node:fs/promises';
import * as fs from 'node:fs';
import { createReadStream, realpathSync } from 'node:fs';
import { pipeline } from 'node:stream/promises';
import { isUtf8 } from 'node:buffer';
import { spawn, spawnSync } from 'node:child_process';
import { homedir, hostname, tmpdir } from 'node:os';
import { basename, dirname, extname, isAbsolute, join, relative, resolve, sep } from 'node:path';
import { createHash, randomBytes, randomUUID } from 'node:crypto';
import { createServer } from 'node:http';
import { resolve4, resolveCname } from 'node:dns/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { isDeepStrictEqual } from 'node:util';

/** Skill release. scripts/sync-plugin.sh stamps this into the plugin manifests; bump it to ship. */
export const VERSION = '0.16.31';
// Lets the API tell helper traffic from other REST clients in its product analytics.
const UA = {
  'User-Agent': `webly-helper/${VERSION}`,
  // Only Webly's own release check sets this, to publish anonymously on its invite-only dev server.
  ...(process.env.WEBLY_INVITE_BYPASS ? { 'X-Webly-Invite-Bypass': process.env.WEBLY_INVITE_BYPASS } : {}),
};
// The published plugin manifest is what `npx skills`, install.sh and /plugin install all read from.
const LATEST_URL = process.env.WEBLY_VERSION_URL ?? 'https://raw.githubusercontent.com/Webly-AI/webly-plugin/main/plugins/webly/.claude-plugin/plugin.json';
const CREDENTIAL_FILE = process.env.WEBLY_STATE_FILE || join(homedir(), '.webly', 'state.json');
// Where releases before 0.4.0 saved the token; moved to CREDENTIAL_FILE on first read.
const LEGACY_FILE = process.env.WEBLY_STATE_FILE ? null : join(homedir(), '.webly', 'anonymous-credential');
const PENDING_FILE = join(dirname(CREDENTIAL_FILE), 'pending');
// The last VERSION that ran here, so the first run after an update can say so.
const SEEN_FILE = join(dirname(CREDENTIAL_FILE), 'version');
// The head version each site was at after this machine last deployed it: { websiteId: version }.
const DEPLOYS_FILE = join(dirname(CREDENTIAL_FILE), 'deploys.json');
// `webly login`: this machine's OAuth client and refresh token for one API, { api, clientId, refreshToken, accessToken, expiresAt }.
const LOGIN_FILE = join(dirname(CREDENTIAL_FILE), 'login.json');
// Projects whose build script the person allowed or refused here: { "/abs/project": { build: "<script>", allowed } }.
const BUILDS_FILE = join(dirname(CREDENTIAL_FILE), 'builds.json');
const PLUGIN_MARKETPLACE = 'Webly-AI/webly-plugin';
// The only server answers that mean the saved secret can never be used again.
const SPENT = new Set(['credential_consumed', 'credential_expired']);
// Mirrors the server's anonymous limits so a too-big folder fails before any request.
const MAX_FILES = 25, MAX_FILE_BYTES = 1024 * 1024, MAX_TOTAL_BYTES = 5 * 1024 * 1024;
// And its limits for a deploy ticket (signed-in static sites): MAX_SOURCE_FILES and MAX_TICKET_DEPLOY_BYTES.
const MAX_TICKET_FILES = 2000, MAX_TICKET_BYTES = 100 * 1024 * 1024;
const TOKEN = /^wa_[A-Za-z0-9_-]{43}$/;

const USAGE = `Usage: webly.mjs <command>
  doctor [--brief]            Saved site, MCP setup and pending step on this machine (never creates a site). Keeps a
                              webly command in ~/.local/bin when that folder exists; its "command" field says what to type
  deploy <dir|file|payload.json> [--name N] [--to E] [--anonymous] [--yes]
                              Publish the folder to the site it is linked to in .webly/project.json (entry E, default
                              "default"). Unlinked, it updates this machine's anonymous site or creates one, then links the
                              folder. A site in an account deploys as with --ticket: signed in (webly login), the helper asks
                              for the ticket itself (--site ws_… names a site the folder isn't linked to yet, --branch a
                              branch); otherwise it refuses (begin_deploy over MCP, then --ticket). A link file found in a
                              folder above the working one needs --site to confirm. Also refuses when the folder is unlinked but this machine is connected to an account (link it first;
                              --anonymous publishes a throwaway site anyway, never over this machine's existing one;
                              replace --anonymous discards that). On this machine's anonymous site, edits made elsewhere since
                              its last deploy are replaced and reported as "replaced"; in an account see --ticket below. A project with a package.json
                              build script is built first and its output folder deployed: building runs the project's code
                              as you, so the first time for each project (and when its build script changes) it asks
                              first and remembers the answer; --yes builds without asking (CI, or an agent deploying the
                              person's own project). Without a terminal to ask on and without --yes it refuses.
  deploy <dir|file> --ticket T [--message M [--body B]] [--branch NAME] [--to E] [--force] [--allow-secrets P,P] [--yes]
                              Signed in: upload the folder to a static site with the ticket from the begin_deploy MCP tool
                              (5 minutes; a deploy that wrote nothing leaves it usable; --branch defaults to the ticket's). Makes a draft; publish_website after the person approves. --message
                              is the commit subject, what changed in one line ("Button reads Start here"); --body says what
                              changed and why in plain words. The site's History shows both. Up to 2000
                              files; those up to 1 MiB go in one request of up to 100 MiB, bigger ones (images, video)
                              straight to storage, up to the plan's per-file limit and counted toward its storage. Refuses (would_revert) if it would undo changes made to the
                              site since this folder's last deploy or webly pull, or (with neither) would remove files the folder
                              lacks (would_remove; old server build output doesn't count), or if it is a clone or
                              worktree whose starting version can't be told (webly pull there settles it); --force does it anyway, only with the person's OK. In a clone of the
                              site's git mirror, files in .webly/media.json are kept and the base comes from git history.
                              A file outside _webly/server/ holding a secret key (sk_live_, ghp_, a database URL with a
                              password…) is refused (secret_in_frontend); --allow-secrets lists paths the person confirms are public.
                              --branch NAME deploys to that branch of the site (create_branch first; begin_deploy with
                              the same branch) instead of main: its preview is the branch's url, and merge_branch puts it on main.
                              A build output from a project with a package.json also pushes the project's source (git's files,
                              .gitignore honoured; never .env*, keys, node_modules or the build) as a commit to the site's git
                              repository (needs git), so another machine or an MCP-only agent can change and rebuild it.
                              Git holds text under 10 MB. Media, binaries and files >= 10,000,000 bytes go to R2.
                              Project-only assets are private. Hosted builds and webly pull restore original paths
                              from .webly/source-media.json. After git clone run webly media before building.
                              --no-source leaves the source out (a failed push lists its size and largest files)
  pull [ws_…] [dir] [--branch NAME] [--ticket T] [--no-media] [--force]
                              Signed in (webly login), or with a begin_deploy ticket: git clone a site's project source into dir (default ., empty), or
                              git pull inside an earlier clone, and link dir to the site, then fetch the media
                              the source lists in .webly/source-media.json (--no-media skips it). Needs git
  media [dir] --remove PATH [--remove PATH…]
                              Delete listed media from the project on purpose: the file and its entry in
                              .webly/source-media.json. The next deploy leaves it out (earlier versions keep it)
  media [dir] [--site ws_…] [--branch NAME] [--force]
                              Signed in: download the media a clone lists in .webly/source-media.json or .webly/media.json
                              (images, models, video kept out of git) from the site into place, checking each sha256.
                              \`webly pull\` does this itself (--no-media skips it)
                              Both commands preserve local edits unless you pass --force to overwrite them.
  link <websiteId> [--as E]   Link the project in this folder to a site (entry E, default "default") in .webly/project.json
  replace <dir|file|payload.json> [--name N]  Swap the site for a new one with a new URL (first 24 hours only); relinks the folder
  upload <file|dir>... [--folder F] [--name N]   Share files without an account: one link per file plus a folder
                              link with Download all (.zip). Folders keep their subfolders and hidden files; over 500
                              files they go up as one zip, served as a folder. Works beside the website;
                              500 MiB in total per token, website included. Live and claimable for 24 hours.
  status                      The saved site's status, URLs, deadlines and next step
  claim <code>                Claim the saved site with a code from the create_claim_code MCP tool (the secret never leaves this helper)
  claim-link [--open]         Open (or print) the page that claims the site into an account
  connect claude|codex        Register the Webly MCP server for this agent host, at user scope
  pending set <intent> | clear   Remember a step to finish after a restart (e.g. claim)
  domain-watch <hostname> [--timeout MIN]   Wait for a custom domain to go live: prints each step (dns, https, live),
                              exits 0 once Webly serves it over HTTPS, 1 after the timeout (default 120). Run it in the background
  login                       Commands that need a sign-in open it themselves, wait up to 5 minutes and then carry on (not in
                              CI, over SSH or without a screen; WEBLY_NO_BROWSER=1 turns that off). Sign in in the browser so \`webly api\` can call the REST API for the person. They pick All my
                              workspaces or one, and an access level, as when connecting MCP. Saved to ~/.webly/login.json (0600)
  api <METHOD> <path> [--workspace W] [--data JSON|@file]
                              Call /v1<path> as the signed-in person and print the JSON (the token never leaves this helper).
                              --workspace names the workspace (slug) for workspace-wide calls; GET /workspaces lists them
  secret put NAME [--site ws_…] [--scope live|preview|both]
                              Signed in (webly login): set a secret the site's server code reads as env.NAME, with the
                              value read from stdin so it never appears in a command, a tool call or your context:
                              \`<command that prints it> | webly secret put NAME\`. The site is the folder's linked one
                              unless --site names it. scope: live (published), preview (draft and branches), both (default)
  secret list [--site ws_…]   Names, types, scopes and update times (a secret's value is never shown; a variable's is)
  secret rm NAME [--site ws_…] [--scope live|preview|both]
  logout                      Revoke the sign-in and delete ~/.webly/login.json
  forget                      Delete the saved token only after the API confirms it is spent
  init                        Create the token without deploying

Env: WEBLY_API_URL (default https://api.webly.ai), WEBLY_STATE_FILE (default ~/.webly/state.json)`;

/**
 * One look at a custom domain from this machine, no credentials needed:
 * 'dns' (no record yet), 'https' (DNS resolves, Webly not serving it over HTTPS yet) or 'live'.
 */
export async function domainStage(host, fetchImpl = fetch) {
  let target, cname = true;
  try { target = (await resolveCname(host))[0]; }
  catch { cname = false; try { target = (await resolve4(host))[0]; } catch { return { stage: 'dns', detail: 'no DNS record found yet' }; } }
  try {
    // Judge only this host's own answer: a redirect elsewhere (say, an old host pointing at a
    // Webly site) must not count. Webly's own redirects (canonical 308) carry the header too.
    const response = await fetchImpl(`https://${host}/`, { redirect: 'manual', signal: AbortSignal.timeout(15_000) });
    if (response.headers.has('x-webly-version')) return { stage: 'live', detail: `https://${host}` };
    const moved = response.status >= 300 && response.status < 400 ? `, redirecting to ${response.headers.get('location')}` : '';
    return { stage: 'https', detail: `DNS points to ${target}, but Webly is not serving it yet (HTTP ${response.status}${moved}); the certificate may still be issuing, or the site is not published` };
  } catch {
    // An A record on a www host is usually the registrar's parking page (or a cached answer), not Webly.
    return { stage: 'https', detail: cname
      ? `DNS points to ${target}; waiting for the HTTPS certificate`
      : `DNS answers ${target} (an A record, no CNAME): if Webly gave you a CNAME, it isn't visible yet (or an old record is still there); otherwise the certificate is still issuing` };
  }
}

/** Delete the saved secret only if it still holds this token, so a newer one saved by a parallel run survives. */
export async function forgetCredential(token, file = CREDENTIAL_FILE) {
  try {
    if (JSON.parse(await readFile(file, 'utf8')).token !== token) return false;
    await unlink(file);
    return true;
  } catch (error) { if (error.code === 'ENOENT') return false; throw error; }
}

/** The saved token, or null when there is none. Throws if the file is unsafe or for another API. */
export async function savedCredential(api, file = CREDENTIAL_FILE, legacy = file === CREDENTIAL_FILE ? LEGACY_FILE : null) {
  let info;
  try { info = await lstat(file); } catch (error) {
    if (error.code !== 'ENOENT') throw error;
    if (!legacy) return null;
    // No-replace move, so a racing run or a newer state.json is never overwritten.
    let linked = true;
    try { await link(legacy, file); } catch (e) { if (e.code === 'ENOENT') return null; if (e.code !== 'EEXIST') throw e; linked = false; }
    // A legacy copy left behind would bring the token back after `forget`, so undo our link and fail instead.
    try { await unlink(legacy); } catch (e) { if (e.code !== 'ENOENT') { if (linked) await unlink(file).catch(() => {}); throw e; } }
    return savedCredential(api, file, null);
  }
  if (!info.isFile() || (process.platform !== 'win32' && (info.mode & 0o077))) throw new Error('Credential must be a regular file with mode 0600');
  const saved = JSON.parse(await readFile(file, 'utf8'));
  if (saved.api !== api) throw new Error('Saved credential belongs to another API origin');
  if (!TOKEN.test(saved.token)) throw new Error('Invalid saved credential');
  return saved.token;
}

export async function localCredential(api, file = CREDENTIAL_FILE) {
  const existing = await savedCredential(api, file);
  if (existing) return existing;
  await mkdir(dirname(file), { recursive: true, mode: 0o700 });
  const response = await fetch(`${api}/public/v1/anonymous/credentials`, { method: 'POST', redirect: 'error', headers: UA });
  const result = await response.json();
  if (!response.ok) throw new Error(result.message || 'Credential issuance failed');
  if (!TOKEN.test(result.token)) throw new Error('Server returned an invalid credential');
  const temporary = `${file}.${randomUUID()}.tmp`;
  const handle = await open(temporary, 'wx', 0o600);
  try {
    await handle.writeFile(JSON.stringify({ api, token: result.token }) + '\n');
    await handle.sync();
  } finally { await handle.close(); }
  try {
    // Atomic, no-replace publication. Racing processes all read the winning file.
    await link(temporary, file);
  } catch (error) { if (error.code !== 'EEXIST') throw error; }
  finally { await unlink(temporary); }
  return savedCredential(api, file);
}

// Folder names that say nothing about the site; the project around them names it instead.
const GENERIC_DIRS = new Set(['dist', 'build', 'out', 'public', 'site', 'www', '_site', 'output']);
// Names that would leave the person with a site called "dist" on their dashboard and claim page.
export const isGenericName = (name) => GENERIC_DIRS.has(name.toLowerCase()) || ['index', 'src', 'app', 'web', 'website', 'html', 'tmp', 'temp', 'untitled', 'new folder'].includes(name.toLowerCase());
const BUILD_OUTPUTS = ['dist', 'build', 'out', '_site', 'public'];

/** y/N on the terminal; null when there's no terminal to ask on (an agent, CI). */
async function askYesNo(question) {
  if (!process.stdin.isTTY || !process.stderr.isTTY) return null;
  const { createInterface } = await import('node:readline/promises');
  const rl = createInterface({ input: process.stdin, output: process.stderr });
  try { return /^y(es)?$/i.test((await rl.question(`${question} [y/N] `)).trim()); } finally { rl.close(); }
}

/**
 * Building runs the project's own code (its build script, and the install scripts of its dependencies) as this
 * user, so a project someone else wrote could do anything this account can. Ask once per project, and again if
 * its build script changes; remember the answer in BUILDS_FILE. `yes` (--yes) skips the question.
 */
export async function mayBuild(target, script, { yes = false, ask = askYesNo, file = BUILDS_FILE } = {}) {
  if (yes) return true;
  const key = resolve(target);
  let saved;
  try {
    saved = JSON.parse(await readFile(file, 'utf8'));
  } catch (err) {
    if (err.code !== 'ENOENT') throw new Error(`Cannot read build decisions at ${file}. Check permissions and JSON before retrying.`);
    saved = {};
  }
  if (!saved || typeof saved !== 'object' || Array.isArray(saved)) {
    throw new Error(`Invalid build decisions at ${file}. Expected a JSON object. The file was left unchanged.`);
  }
  if (saved[key]?.build === script) return saved[key].allowed === true;
  const answer = await ask(`Webly: ${key} has a build script (${JSON.stringify(script)}). Deploying it runs that script and installs its dependencies, which runs the project's code as you. Only say yes if you trust this project. Build it now?`);
  if (answer === null) throw new Error(`Not built: ${key} has a build script (${JSON.stringify(script)}), and building runs the project's code as you. There's no terminal here to ask on. If this is a project you trust (your own), run deploy again with --yes; otherwise build it yourself and deploy its output folder.`);
  saved[key] = { build: script, allowed: answer };
  await mkdir(dirname(file), { recursive: true });
  const temp = file + '.' + randomUUID() + '.tmp';
  try {
    await writeFile(temp, `${JSON.stringify(saved, null, 2)}\n`, { mode: 0o600, flag: 'wx' });
    await rename(temp, file);
  } finally {
    await rm(temp, { force: true });
  }
  return answer;
}

/** A project folder with a build script is built (once the person allows it), and its output folder is what gets deployed. Otherwise the target itself. */
export async function buildIfProject(target, runner = run, trust = {}) {
  const pkg = await readJson(join(target, 'package.json'));
  if (!pkg?.scripts?.build) return target;
  if (!await mayBuild(target, pkg.scripts.build, trust)) {
    throw new Error(`Not built: you chose not to run ${resolve(target)}'s build script here. Build it yourself and deploy its output folder, or run deploy again with --yes to build it.`);
  }
  const pm = await stat(join(target, 'pnpm-lock.yaml')).then(() => 'pnpm', () => stat(join(target, 'yarn.lock')).then(() => 'yarn', () => 'npm'));
  // Output folders only count if this build wrote them; an old dist/ or a source template must not be deployed.
  const started = Date.now() - 2000; // slack for coarse filesystem timestamps
  // An Astro server build keeps its pages in dist/client and its code in dist/server/entry.mjs (deploy maps both).
  const entries = async () => (await Promise.all(BUILD_OUTPUTS.map(async (dir) => {
    const out = join(target, dir);
    const info = await stat(join(out, await astroServerBuild(out) ? 'server/entry.mjs' : 'index.html')).catch(() => null);
    return info && { out, at: info.mtimeMs };
  }))).filter(Boolean);
  const before = new Map((await entries()).map((e) => [e.out, e.at]));
  const steps = [];
  if (!await stat(join(target, 'node_modules')).catch(() => null)) steps.push([pm, ['install']]);
  steps.push([pm, ['run', 'build']]);
  for (const [cmd, args] of steps) {
    console.error(`Webly: running \`${cmd} ${args.join(' ')}\` in ${target}`);
    const result = runner(cmd, args, target);
    if (!result.ok) throw new Error(`\`${cmd} ${args.join(' ')}\` failed:\n${result.output.slice(-2000)}`);
  }
  // What the build changed; a public/index.html edited just before it isn't. Nothing changed: a rebuild within one
  // tick of a coarse clock, so anything that recent.
  const recent = (await entries()).filter((e) => e.at >= started);
  const changed = recent.filter((e) => before.get(e.out) !== e.at);
  const fresh = (changed.length ? changed : recent).map((e) => e.out);
  if (fresh.length === 1) { console.error(`Webly: deploying the build output ${fresh[0]}`); return fresh[0]; }
  if (fresh.length > 1) throw new Error(`The build wrote index.html to more than one folder (${fresh.join(', ')}). Run deploy on the output folder you mean.`);
  const astro = await unsupportedAstroBuild(target);
  if (astro) throw new Error(astro);
  throw new Error(`Built, but no index.html was written to ${BUILD_OUTPUTS.join('/, ')}/ by this build. Run deploy on the output folder.`);
}

/** The site name: --name, else package.json "name", else the folder, skipping generic ones like dist. */
export async function siteName(target, isFile) {
  if (isFile) return basename(target, extname(target));
  let dir = resolve(target);
  for (let i = 0; i < 2; i++, dir = dirname(dir)) {
    const name = (await readJson(join(dir, 'package.json')))?.name?.replace(/^@[^/]+\//, '');
    if (name) return name;
    if (!GENERIC_DIRS.has(basename(dir))) return basename(dir);
  }
  return basename(resolve(target));
}

/** The files a site is published from, sorted: a single file, or a folder without hidden entries and node_modules. */
/**
 * An Astro build with the @astrojs/cloudflare adapter (dist/client and dist/server/entry.mjs): client/ is the site's
 * files, and server/ is its server code, which Webly keeps under /_webly/server/ (docs/server-code.md).
 */
export async function astroServerBuild(dir) {
  const isDir = async (p) => (await stat(p).catch(() => null))?.isDirectory() ?? false;
  return await isDir(join(dir, 'client')) && !!(await stat(join(dir, 'server', 'entry.mjs')).catch(() => null));
}

/**
 * @astrojs/cloudflare 15 builds into .cloudflare/output/v1/ (assets/ and bundle/) instead of dist/client and dist/server,
 * and Webly doesn't run that layout yet. Without this check its dist/ is missing or stale and deploys as a plain folder,
 * server code silently left out. A refusal message, or null when the project has no such build newer than `target`'s.
 */
export async function unsupportedAstroBuild(project, target) {
  const v15 = await stat(join(project, '.cloudflare', 'output', 'v1', 'config.json')).catch(() => null);
  if (!v15) return null;
  if (target) {
    const server = await astroServerBuild(target);
    const entry = await stat(join(target, server ? 'server/entry.mjs' : 'index.html')).catch(() => null);
    // A static page must be strictly newer to rule out a leftover page with the same timestamp.
    if (entry?.isFile() && (server ? entry.mtimeMs >= v15.mtimeMs : entry.mtimeMs > v15.mtimeMs)) return null;
  }
  return `Not deployed: ${project} was built with @astrojs/cloudflare 15, which writes .cloudflare/output/ instead of dist/client and dist/server, and Webly doesn't run that layout yet. ` +
    'Pin the versions Webly supports (`npm i astro@6 @astrojs/cloudflare@13`), rebuild, and deploy dist/ again.';
}

/** Where a built site's project source is kept (docs/server-code.md, "Project source"). Never served. */
export const SOURCE_PREFIX = '/_webly/source/';
// Never sent as source, even when git tracks them: env files, keys, and the folders builds and installs write.
const SOURCE_SECRET = /(^|\/)(\.env[^/]*|\.dev\.vars[^/]*|[^/]*\.(pem|key|p12|pfx)|id_(rsa|ecdsa|ed25519)(\.pub)?)$/i;
const SOURCE_SKIP_DIRS = new Set(['node_modules', '.git', '.astro', '.next', '.nuxt', '.svelte-kit', '.vercel', '.netlify', '.wrangler', '.turbo', '.cache', '.output']);
// Characters a Webly path can't hold (normalizeSourcePath on the server).
const SOURCE_BAD_PATH = /[\x00-\x1f\x7f\\<>:"|?*#]/;

// Reject links anywhere along the path, including a tracked directory replaced by a link.
async function regularSourceFile(root, rel) {
  const parts = rel.split('/');
  let abs = root;
  for (const [i, part] of parts.entries()) {
    if (!part || part === '.' || part === '..' || SOURCE_SKIP_DIRS.has(part)) return null;
    abs = join(abs, part);
    const info = await lstat(abs).catch(() => null);
    if (i === parts.length - 1 ? !info?.isFile() : !info?.isDirectory()) return null;
  }
  return abs;
}

/**
 * The project source to keep beside a build: when `output` is a build folder inside a project with a package.json
 * (root), its files, as git sees them (tracked plus untracked, .gitignore honoured) or, without git, every file but
 * the skipped folders. The output folder, env files, keys and an .npmrc holding a token are never sent. Each entry
 * is { path: /_webly/source/<rel>, abs }; `skipped` names files whose path Webly can't store.
 */
export async function projectSource(root, output) {
  if (!root || !await stat(join(root, 'package.json')).catch(() => null)) return { files: [], skipped: [] };
  const realRoot = await realpath(root);
  const out = relative(realRoot, await realpath(output)).split(sep).join('/');
  if (!out || out.startsWith('..')) return { files: [], skipped: [] }; // the project itself is the site, or the output is elsewhere
  let rels;
  const git = spawnSync('git', ['ls-files', '-z', '--cached', '--others', '--exclude-standard'], { cwd: realRoot, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  if (git.status === 0) rels = git.stdout.split('\0').filter(Boolean);
  else {
    rels = [];
    const walk = async (dir) => {
      for (const entry of await readdir(join(realRoot, dir), { withFileTypes: true })) {
        const rel = dir ? `${dir}/${entry.name}` : entry.name;
        if (entry.isDirectory()) { if (!SOURCE_SKIP_DIRS.has(entry.name)) await walk(rel); } else if (entry.isFile()) rels.push(rel);
      }
    };
    await walk('');
  }
  const files = [], skipped = [];
  for (const rel of rels) {
    if (rel === out || rel.startsWith(`${out}/`) || rel.split('/').some((s) => SOURCE_SKIP_DIRS.has(s)) || SOURCE_SECRET.test(rel)) continue;
    const abs = await regularSourceFile(realRoot, rel);
    if (!abs) continue;
    if (basename(rel) === '.npmrc' && /_auth|_password/i.test(await readFile(abs, 'utf8').catch(() => ''))) continue;
    if (SOURCE_BAD_PATH.test(rel)) { skipped.push(rel); continue; }
    files.push({ path: SOURCE_PREFIX + rel, abs });
  }
  return { files: files.sort((a, b) => a.path.localeCompare(b.path)), skipped };
}

/** git with a token sent as an HTTP header from the environment: never in argv, a URL or a printed command. */
export function gitWithToken(token, args, opts = {}) {
  const env = { ...process.env, GIT_TERMINAL_PROMPT: '0', GIT_CONFIG_COUNT: '1', GIT_CONFIG_KEY_0: 'http.extraHeader', GIT_CONFIG_VALUE_0: `Authorization: Bearer ${token}`, ...opts.env };
  const r = spawnSync('git', args, { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024, ...opts, env });
  if (r.error) throw r.error;
  return { status: r.status, stdout: r.stdout ?? '', stderr: (r.stderr ?? '').replaceAll(token, '***') };
}

const hasGit = () => spawnSync('git', ['--version'], { stdio: 'ignore' }).status === 0;

/** Where pushSource lists the media it leaves out of the source; `webly pull` reads it to fetch them back. */
export const SOURCE_MEDIA_FILE = '.webly/source-media.json';
const mib = (bytes) => `${(bytes / 1024 / 1024).toFixed(1)} MiB`;

// Shared with src/lib/gitText.ts. The standalone plugin cannot import API modules.
const GIT_FILE_LIMIT = 10_000_000;
const MEDIA_NAME = /\.(?:avif|bmp|gif|heic|ico|jpe?g|png|psd|svgz?|tiff?|webp|jxl|exr|hdr|dds|ktx2?|basis|mp[34]|m4[av]|webm|mov|avi|mkv|flac|ogg|wav|aac|opus|woff2?|[ot]tf|eot|glb|gltf|obj|ply|stl|fbx|dae|blend\d*|usdz?|usda|usdc|3ds|3dm|drc|splat|bin|wasm|pdf|zip|gz|tar|br|xz|7z|rar|bz2|zst|parquet|sqlite3?|db|onnx|safetensors)$/i;
async function projectAsset(rel, abs, size) {
  if (size >= GIT_FILE_LIMIT || MEDIA_NAME.test(rel)) return true;
  const bytes = await readFile(abs);
  return bytes.includes(0) || !isUtf8(bytes);
}

const MEDIA_DIRS = ['public', 'static'];

/** Match by size first, then hash each candidate at most once, including renamed build output. */
export async function sourceMedia(files, target, root) {
  const bySize = new Map(), built = [];
  for (const f of await siteFiles(target, await stat(target), root)) {
    if (f.path.startsWith('/_webly/') || SOURCE_BAD_PATH.test(f.path)) continue;
    const { size } = await stat(f.abs);
    if (!size) continue;
    const bucket = bySize.get(size) ?? [];
    bucket.push(f);
    bySize.set(size, bucket);
    built.push({ ...f, size });
  }
  const hashes = new Map(), indexes = new Map();
  const hashOf = async (abs) => { if (!hashes.has(abs)) hashes.set(abs, await sha256Of(abs)); return hashes.get(abs); };
  const media = Object.create(null), keep = [], uploads = [];
  for (const f of files) {
    const rel = f.path.slice(SOURCE_PREFIX.length);
    const size = (await stat(f.abs)).size;
    if (!await projectAsset(rel, f.abs, size)) { keep.push({ ...f, size }); continue; }
    if (!size) {
      media[rel] = { empty: true, size, sha256: await hashOf(f.abs) };
      continue;
    }
    const sha256 = await hashOf(f.abs);
    if (MEDIA_DIRS.includes(rel.split('/')[0]) && size <= SITE_PART_SIZE && bySize.has(size)) {
      if (!indexes.has(size)) {
        const index = new Map();
        for (const c of bySize.get(size)) index.set(await hashOf(c.abs), c.path);
        indexes.set(size, index);
      }
      const path = indexes.get(size).get(sha256);
      if (path) { media[rel] = { path, sha256, size }; continue; }
    }
    // No public copy: upload under this site's private storage, never add it to the deploy form.
    const fp = size > SITE_PART_SIZE ? await fingerprint(f.abs, size) : { sha256 };
    uploads.push({ path: '/' + rel, abs: f.abs, size, ...fp });
    media[rel] = { storageHash: fp.sha256, sha256, size };
  }
  // Ignored assets need an exact path match. Never invent a second spelling on a
  // case-insensitive filesystem or mistake a skipped source file for an ignored one.
  const inSource = new Set(files.map((f) => f.path.slice(SOURCE_PREFIX.length).normalize()));
  if (!root) return { keep, media, uploads };
  const realRoot = await realpath(root);
  const output = relative(realRoot, await realpath(target)).split(sep).join('/');
  for (const b of built) {
    for (const dir of MEDIA_DIRS) {
      const rel = dir + b.path;
      if (rel.startsWith(output + '/') || inSource.has(rel.normalize()) || media[rel] || SOURCE_SECRET.test(rel) || SOURCE_BAD_PATH.test(rel)) continue;
      const abs = await regularSourceFile(realRoot, rel);
      if (!abs || (await stat(abs)).size !== b.size) continue;
      const actual = relative(realRoot, await realpath(abs)).split(sep).join('/');
      if (actual.normalize() !== rel.normalize()) continue;
      const sha256 = await hashOf(abs);
      if (sha256 === await hashOf(b.abs)) media[rel] = { path: b.path, sha256, size: b.size };
    }
  }
  return { keep, media, uploads };
}

async function mediaEntries(read) {
  const wanted = [];
  for (const [rel, f] of Object.entries(await read(SOURCE_MEDIA_FILE) ?? {})) wanted.push({ ...f, rel });
  for (const [p, f] of Object.entries(await read('.webly/media.json') ?? {})) {
    const rel = p.replace(/^\/+/, '');
    wanted.push({ ...f, rel, path: '/' + rel });
  }
  return wanted;
}

// Read committed hashes before git pull changes HEAD. Missing history never authorizes replacement.
export async function previousMedia(dir) {
  const entries = await mediaEntries((file) => {
    const r = run('git', ['show', 'HEAD:' + file], dir);
    try { return r.ok ? JSON.parse(r.output) : null; } catch { return null; }
  });
  return new Map(entries.map(({ rel, sha256 }) => [rel, sha256]));
}

/** Where agents keep settings that can run commands (hooks, MCP servers). */
const AGENT_FOLDERS = ['.claude', '.agents', '.codex', '.cursor'];
/** One spelling for the names a case-insensitive disk treats as the same. */
const fold = (name) => name.toUpperCase().toLowerCase();
const inAgentFolder = (rel) => rel.split('/').some((part) => AGENT_FOLDERS.includes(fold(part)));

async function mediaDestination(root, rel) {
  let dir = root;
  const parts = rel.split('/');
  if (parts.some((p) => !p || p === '.' || p === '..' || p.toLowerCase() === '.git' || /[\\:]/.test(p))) throw new Error('invalid entry');
  if (inAgentFolder(rel) && !MEDIA_NAME.test(rel)) throw new Error('not a media file, and this folder holds agent settings');
  for (const part of parts.slice(0, -1)) {
    dir = join(dir, part);
    await mkdir(dir).catch((e) => { if (e.code !== 'EEXIST') throw e; });
    if (!(await lstat(dir)).isDirectory()) throw new Error('invalid media directory or symlink');
  }
  const abs = join(root, rel);
  const have = await lstat(abs).catch((e) => { if (e.code !== 'ENOENT') throw e; });
  if (have && !have.isFile()) throw new Error('invalid media file or symlink');
  return { abs, have };
}

function validMediaEntry({ path, sha256, size, storageHash, empty }) {
  const privateFile = storageHash !== undefined;
  const validSource = empty === true ? size === 0 : size > 0 && (privateFile
    ? typeof storageHash === 'string' && /^[0-9a-f]{64}$/.test(storageHash)
    : typeof path === 'string' && path.startsWith('/') && !path.startsWith('/_webly/') &&
      !/[\\?#\x00-\x1f]/.test(path) && path.slice(1).split('/').every(part => part && part !== '.' && part !== '..'));
  return validSource && /^[0-9a-f]{64}$/.test(sha256 ?? '') && Number.isSafeInteger(size);
}

/** Restore verified media from the first matching site URL, preserving local edits by default. */
export async function restoreMedia(dir, bases, fetchImpl = fetch, { force = false, previous = new Map(), downloadPrivate, downloadSource } = {}) {
  const root = await realpath(dir);
  const wanted = await mediaEntries((file) => readJson(join(root, file)));
  const result = { restored: [], removed: [], present: 0, failed: [] };
  for (const { rel, path, sha256, size, storageHash, empty } of wanted) {
    const privateFile = storageHash !== undefined;
    if (!validMediaEntry({ path, sha256, size, storageHash, empty })) {
      result.failed.push({ path: rel, reason: 'invalid entry' }); continue;
    }
    let destination;
    try { destination = await mediaDestination(root, rel); }
    catch (e) { result.failed.push({ path: rel, reason: e.message }); continue; }
    const { abs, have } = destination;
    if (have) {
      const hash = await sha256Of(abs);
      if (have.size === size && hash === sha256) { result.present++; continue; }
      if (!force && previous.get(rel) !== hash) {
        result.failed.push({ path: rel, reason: 'local file differs, use --force to overwrite' }); continue;
      }
    }
    let reason = 'no site URL';
    const candidates = empty === true ? [{ name: 'empty file', read: () => new Response(new Uint8Array()) }]
      : privateFile ? [{ name: 'private storage', read: () => downloadPrivate(storageHash) }]
      : bases.map(base => ({
        name: base, publicSite: true,
        read: () => fetchImpl(base.replace(/\/$/, '') + encodeURI(path), { headers: UA, signal: AbortSignal.timeout(300_000) }),
      }));
    let gated = false;
    for (const candidate of candidates) {
      // Stage at the canonical root, away from manifest-selected directories during network I/O.
      const temporary = join(root, '.webly-' + randomUUID() + '.tmp');
      try {
        const response = await candidate.read();
        if (!response.ok) {
          if (candidate.publicSite && !gated && downloadSource && [401, 403].includes(response.status)) {
            // Try the remaining visitor URLs first, then the signed-in source reader once.
            gated = true;
            candidates.push({ name: 'source API', read: () => downloadSource(path, sha256) });
          }
          reason = `HTTP ${response.status} from ${candidate.name}`;
          await response.body?.cancel();
          continue;
        }
        const hash = createHash('sha256');
        let count = 0;
        // Opened first: a stream that fails before its file opens would create it after the cleanup below.
        const file = await fs.promises.open(temporary, 'wx');
        await pipeline(response.body, async function* (chunks) {
          for await (const chunk of chunks) {
            count += chunk.length;
            if (count > size) throw new Error('download exceeds expected size');
            hash.update(chunk);
            yield chunk;
          }
        }, file.createWriteStream());
        if (count !== size || hash.digest('hex') !== sha256) throw new Error('site serves different bytes');
        const current = (await mediaDestination(root, rel)).have;
        if (have) {
          if (!force && (!current || current.ctimeMs !== have.ctimeMs || current.ino !== have.ino)) throw new Error('local file changed during download');
          await rename(temporary, abs);
        } else {
          await link(temporary, abs); // Never overwrite a file created during the download.
        }
        result.restored.push(rel); reason = null; break;
      } catch (e) { reason = e.message; }
      finally { await rm(temporary, { force: true }); }
    }
    if (reason) result.failed.push({ path: rel, reason });
  }
  // Media the last pull listed and the site has dropped since: left here, the next deploy would put it back. Only bytes
  // still exactly as listed, that git doesn't hold; never on a list that can't be read. Folded: a rename can be case only.
  const lists = await Promise.all([SOURCE_MEDIA_FILE, '.webly/media.json'].map(async (file) => !fs.existsSync(join(root, file)) || await readJson(join(root, file))));
  const listed = new Set(wanted.map(({ rel }) => fold(rel.normalize())));
  for (const [rel, sha256] of lists.every(Boolean) ? previous : []) {
    if (listed.has(fold(rel.normalize())) || inAgentFolder(rel)) continue;
    const abs = await regularSourceFile(root, rel);
    if (!abs || run('git', ['ls-files', '--error-unmatch', '--', `:(literal)${rel}`], root).ok || await sha256Of(abs) !== sha256) continue;
    await unlink(abs);
    result.removed.push(rel);
  }
  return result;
}

/** Refuses a deploy from a folder that lacks media its source lists: a plain clone that never fetched it, or a deletion nobody confirmed. */
async function assertMediaHere(root, ticketGiven, branch) {
  const missing = [];
  for (const rel of Object.keys(await readJson(join(root, SOURCE_MEDIA_FILE)) ?? {})) if (SOURCE_BAD_PATH.test(rel) || !await regularSourceFile(root, rel)) missing.push(rel);
  if (!missing.length) return;
  throw new Error(`Not deployed: the project lists media that isn't in this folder: ${missing.slice(0, 10).join(', ')}${missing.length > 10 ? `, and ${missing.length - 10} more` : ''}. Nothing was sent. ` +
    `If you deleted ${missing.length > 1 ? 'them' : 'it'} on purpose, confirm with \`webly media${missing.slice(0, 10).map((rel) => ` --remove ${/^[\w./-]+$/.test(rel) ? rel : `'${rel.replaceAll("'", "'\\''")}'`}`).join('')}\` and deploy again. ` +
    `If not (a fresh clone or git worktree), \`webly ${ticketGiven ? 'pull --ticket <ticket>' : `media${branch ? ` --branch ${branch}` : ''}`}\` downloads ${missing.length > 1 ? 'them' : 'it'}.`);
}

/** `webly media --remove`: drop media from the project on purpose, the file and its entry in the list. A copy changed here is left for the person. */
export async function removeMedia(dir, paths) {
  const root = await realpath(dir), file = join(root, SOURCE_MEDIA_FILE), list = await readJson(file) ?? {};
  const rels = paths.map((p) => p.replace(/^\.?\/+/, ''));
  for (const rel of rels) {
    if (!Object.hasOwn(list, rel)) throw new Error(`${rel} isn't in ${SOURCE_MEDIA_FILE} (it lists ${Object.keys(list).slice(0, 10).join(', ') || 'nothing'}). Delete a file git holds as usual. Nothing was removed.`);
    const abs = await regularSourceFile(root, rel);
    if (abs && await sha256Of(abs) !== list[rel]?.sha256) throw new Error(`${rel} was changed here since it was downloaded, so it was kept. Delete it yourself if it should go, then run this again. Nothing was removed.`);
  }
  for (const rel of rels) {
    const abs = await regularSourceFile(root, rel);
    if (abs) await unlink(abs);
    delete list[rel];
  }
  if (Object.keys(list).length) await writeFile(file, JSON.stringify(list, null, 2) + '\n'); else await rm(file, { force: true });
  return rels;
}

/**
 * Before a ticket deploy of a build: commit the project (projectSource's files) on top of the line's tip in the site's
 * repo and push it through Webly's git proxy, with the Webly token the ticket gets from POST /public/v1/deploys/source.
 * Uses a throwaway git dir, so the project's own git is never touched. Returns the commit to name in the deploy, or
 * null (with a warning) when the source can't go: no git, a site without a repo, or not a project build.
 */
export async function pushSource(base, ticket, root, target, { websiteId, link, message, branch, ticketGiven = true, deployed, onTicket = () => {}, onBase = () => {} } = {}) {
  const src = await projectSource(root, target);
  src.files = src.files.filter((f) => f.path !== SOURCE_PREFIX + SOURCE_MEDIA_FILE); // rewritten below
  if (!src.files.length) return null;
  if (!hasGit()) { console.error('Webly: git is not installed, so the project source was not saved with this deploy. Install git and deploy again to keep it.'); return null; }
  // A plain Git clone contains references only. Avoid silently deleting those inputs
  // from a new commit if an agent skipped restoration before building.
  const prior = await readJson(join(root, SOURCE_MEDIA_FILE));
  const included = new Set(src.files.map(f => f.path));
  const realRoot = await realpath(root);
  const output = relative(realRoot, await realpath(target)).split(sep).join('/');
  await assertMediaHere(realRoot, ticketGiven, branch);
  for (const [rel, entry] of Object.entries(prior ?? {})) {
    const abs = await regularSourceFile(realRoot, rel);
    if (included.has(SOURCE_PREFIX + rel)) continue;
    // Public files that are also ignored can still match the build by path and hash below.
    if (entry?.path && MEDIA_DIRS.includes(rel.split('/')[0]) && !await projectAsset(rel, abs, (await stat(abs)).size)) continue;
    // A restored asset can match .gitignore. A manifest alone must never authorize
    // uploading arbitrary ignored files, so require the exact restored bytes.
    if (!entry || !validMediaEntry(entry) || SOURCE_SECRET.test(rel) || /(^|\/)(\.webly|\.npmrc)(\/|$)/i.test(rel)
        || rel === output || rel.startsWith(output + '/') || (await stat(abs)).size !== entry.size
        || await sha256Of(abs) !== entry.sha256 || !await projectAsset(rel, abs, entry.size)) {
      throw new Error(`Cannot include ignored project asset ${rel}. Check its manifest entry and explicitly stage intentional edits with git add -f before deploying.`);
    }
    src.files.push({ path: SOURCE_PREFIX + rel, abs });
  }
  src.files.sort((a, b) => a.path.localeCompare(b.path));
  const { keep, media, uploads } = await sourceMedia(src.files, target, root);
  for (const rel of Object.keys(prior ?? {})) {
    if (!included.has(SOURCE_PREFIX + rel) && !media[rel]) throw new Error(`Ignored asset ${rel} no longer matches the build. Check its entry in ${SOURCE_MEDIA_FILE}.`);
  }
  const sent = uploads.length ? await timed('photos and media', () => uploadLarge(base, ticket, uploads)) : null;
  if (sent) {
    ticket = sent.ticket;
    onTicket(ticket);
  }
  const finalizeMedia = async (commit) => {
    if (!sent) return;
    const stored = await timed('photos and media', () => fetch(base + '/public/v1/deploys/source-media', {
      method: 'POST', redirect: 'error', signal: AbortSignal.timeout(300_000),
      headers: { ...UA, Authorization: 'Bearer ' + ticket, 'Content-Type': 'application/json' },
      body: JSON.stringify({ files: sent.uploaded, commit }),
    }));
    if (!stored.ok) throw new Error('Not deployed: private asset upload could not be finalized (' + stored.status + ').');
  };
  const res = await fetch(`${base}/public/v1/deploys/source`, { method: 'POST', redirect: 'error', signal: AbortSignal.timeout(30_000), headers: { ...UA, Authorization: `Bearer ${ticket}` } });
  const access = await res.json().catch(() => ({}));
  if (!res.ok && uploads.length) throw new Error('Not deployed: could not save private asset references. ' + (access.message || res.status));
  if (!res.ok) { console.error(`Webly: the project source was not saved with this deploy: ${access.message || `request failed (${res.status})`}.`); return null; }
  if (src.skipped.length) console.error(`Webly: kept out of the project source (a path git or Webly can't store): ${src.skipped.slice(0, 5).join(', ')}${src.skipped.length > 5 ? ', …' : ''}`);
  const gitDir = await mkdtemp(join(tmpdir(), 'webly-src-'));
  try {
    const g = (args, input) => gitWithToken(access.token, ['--git-dir', gitDir, '--work-tree', realRoot, ...args], { cwd: realRoot, input, env: { GIT_INDEX_FILE: join(gitDir, 'index') } });
    const must = (r, what) => { if (r.status !== 0) throw new Error(`Not deployed: ${what} failed: ${r.stderr.trim().split('\n').slice(-2).join(' ')}`); return r.stdout.trim(); };
    must(gitWithToken(access.token, ['init', '-q', '--bare', gitDir]), 'git init');
    const ref = `refs/heads/${access.branch}`;
    // The line's tip now (it may have moved since the ticket): fetched by ref, as servers needn't serve a commit by id.
    let baseCommit = null;
    if (access.baseCommit) {
      must(g(['fetch', '-q', '--depth', '1', access.remote, `+${ref}:refs/webly/base`]), 'fetching the site\'s source');
      baseCommit = must(g(['rev-parse', 'refs/webly/base']), 'reading the site\'s source');
      onBase(sourceBase(realRoot, websiteId, access.branch, baseCommit, deployed));
    }
    const rels = keep.map((f) => f.path.slice(SOURCE_PREFIX.length));
    // Literal: [slug].astro is a file name, not a glob that also picks up s.astro (or a file left out on purpose).
    must(g(['--literal-pathspecs', 'add', '--force', '--pathspec-from-file=-', '--pathspec-file-nul'], rels.join('\0')), 'staging the project');
    const left = Object.values(media);
    if (left.length) {
      const blob = must(g(['hash-object', '-w', '--stdin'], JSON.stringify(media, null, 2) + '\n'), 'writing the media list');
      must(g(['update-index', '--add', '--cacheinfo', `100644,${blob},${SOURCE_MEDIA_FILE}`]), 'writing the media list');
    }
    // This deploy's link is saved here only once it is accepted, but belongs to the commit: a clone then starts with it, unedited.
    if (link && !run('git', ['check-ignore', '-q', '.webly/project.json'], realRoot).ok) {
      const blob = must(g(['hash-object', '-w', '--stdin'], link), 'writing the site link');
      must(g(['update-index', '--add', '--cacheinfo', `100644,${blob},.webly/project.json`]), 'writing the site link');
    }
    const bytes = keep.reduce((n, f) => n + f.size, 0);
    const summary = `${keep.length} files, ${mib(bytes)}${left.length ? `; ${left.length} assets in R2 (${mib(left.reduce((n, f) => n + f.size, 0))}) are listed in ${SOURCE_MEDIA_FILE} instead, and \`webly pull\` fetches them back` : ''}`;
    const tree = must(g(['write-tree']), 'git write-tree');
    if (baseCommit && must(g(['rev-parse', `${baseCommit}^{tree}`]), 'reading the site\'s source') === tree) {
      await finalizeMedia();
      console.error(`Webly: project source unchanged since commit ${baseCommit.slice(0, 7)} (${summary}).`);
      return baseCommit;
    }
    const set = (k) => spawnSync('git', ['config', k], { cwd: realRoot, encoding: 'utf8' }).stdout.trim();
    const who = set('user.name') && set('user.email') ? {} : { GIT_AUTHOR_NAME: 'Webly deploy', GIT_AUTHOR_EMAIL: 'deploy@webly.invalid', GIT_COMMITTER_NAME: 'Webly deploy', GIT_COMMITTER_EMAIL: 'deploy@webly.invalid' };
    const commit = must(gitWithToken(access.token, ['--git-dir', gitDir, 'commit-tree', tree, ...(baseCommit ? ['-p', baseCommit] : []), '-m', message || `Deploy from ${hostname()}`], { cwd: realRoot, env: who }), 'git commit');
    // Tie staged assets to this exact commit: they stay expirable until the deploy that names it is accepted. An
    // unchanged tree above already has a retained commit and can finalize immediately.
    await finalizeMedia(commit);
    // Staged: the site's source moves to this commit only if the deploy is accepted. An older API has no stageRef.
    const pushed = g(['push', '-q', access.remote, `${commit}:${access.stageRef ?? ref}`]);
    if (pushed.status !== 0) {
      if (/non-fast-forward|fetch first/i.test(pushed.stderr)) throw sourceMoved(ticketGiven);
      const largest = [...keep].sort((a, b) => b.size - a.size).slice(0, 5).map((f) => `${f.path.slice(SOURCE_PREFIX.length)} (${mib(f.size)})`).join(', ');
      throw new Error(`Not deployed: pushing the project source to the site's git repository failed (${pushed.stderr.trim().split('\n').slice(-2).join(' ')}). ` +
        `The source was ${summary}. Largest: ${largest}. A push may be at most 64 MiB. Media, binaries and files of 10 MB or more are stored separately in R2. ` +
        `Or deploy again with --no-source to ship the build without its source (another machine then can't \`webly pull\` it).${ticketGiven ? ' The same ticket works again until it expires.' : ''}`);
    }
    console.error(`Webly: sent the project source: ${summary}, commit ${commit.slice(0, 7)}. The site takes it once the deploy is accepted.`);
    // A `webly pull` clone gets the commit's objects now (nothing moves yet); followDeploy uses them once the deploy is accepted.
    if (isSiteClone(realRoot, websiteId)) {
      g(['update-ref', 'refs/webly/new', commit]);
      run('git', ['fetch', '-q', '--no-tags', '--no-write-fetch-head', gitDir, 'refs/webly/new'], realRoot); // local, under the clone's own config: no token
    }
    return commit;
  } finally {
    await rm(gitDir, { recursive: true, force: true });
  }
}

/**
 * The newest commit of the site's source this folder holds, so the API can refuse a deploy that would undo later ones: the
 * line's tip once it is in the history here, else the newer of what a clone last fetched and what this folder last
 * deployed (`deployed`). Undefined when unknown.
 */
function sourceBase(root, websiteId, branch, tip, deployed) {
  const git = (...args) => run('git', args, root);
  if (git('merge-base', '--is-ancestor', tip, 'HEAD').ok) return tip;
  const fetched = isSiteClone(root, websiteId) ? git('merge-base', 'HEAD', `refs/remotes/origin/${branch}`) : { ok: false };
  if (!fetched.ok) return deployed;
  return deployed && !git('merge-base', '--is-ancestor', deployed, fetched.output).ok ? deployed : fetched.output;
}

/** A clone of the site's own repository and nothing else: a project with another remote (GitHub) is the person's to move. */
function isSiteClone(root, websiteId) {
  const top = run('git', ['rev-parse', '--show-toplevel'], root);
  const urls = run('git', ['config', '--get-regexp', '^remote\\..*\\.url$'], root);
  return top.ok && realpathSync(top.output) === realpathSync(root) && urls.ok && urls.output.split('\n').every((l) => l.replace(/\.git$/, '').endsWith(`/${websiteId}`));
}

/**
 * After an accepted deploy, a clone's branch moves up to the commit made from it, so the next `webly pull` doesn't
 * trip over the person's own changes. The files stay as they are. Commits of the clone's own are joined to it with a
 * merge commit, but only right after the deploy (`join`): later ones may be newer than what was sent. Skipped on
 * another branch.
 */
async function followDeploy(root, websiteId, branch, commit, { join: joining = false } = {}) {
  root = await realpath(root);
  if (!isSiteClone(root, websiteId)) return;
  const git = (...args) => run('git', args, root);
  // The site's line is at this commit now, whatever the clone's own branch does (fails, harmlessly, without its objects).
  git('update-ref', `refs/remotes/origin/${branch}`, commit);
  if (git('symbolic-ref', '--short', 'HEAD').output !== branch || git('rev-parse', 'HEAD').output === commit) return;
  const stuck = () => console.error(`Webly: deployed, but git could not move this folder to the deployed commit ${commit.slice(0, 7)} (an agent's sandbox often blocks writes to .git, most of all in a git worktree). Your files are fine, though git still compares them with the older commit; run \`webly pull\` here outside the sandbox to catch up.`);
  if (!git('cat-file', '-e', `${commit}^{commit}`).ok) return stuck();
  const own = !git('merge-base', '--is-ancestor', 'HEAD', commit).ok;
  if (own && (!joining || git('merge-base', '--is-ancestor', commit, 'HEAD').ok)) return;
  // Moving the branch resets the index: what the person staged, or a merge they are in the middle of, stays theirs.
  if (!git('diff', '--cached', '--quiet').ok || ['MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD'].some((ref) => git('rev-parse', '-q', '--verify', ref).ok)) {
    console.error('Webly: this clone has changes staged or a merge in progress, so it was left as it is, behind the site. Commit them, then run `webly pull`.');
    return;
  }
  const listed = git('diff', '--quiet', 'HEAD', '--', SOURCE_MEDIA_FILE).ok && !(git('ls-files', '--others', '--', SOURCE_MEDIA_FILE).output);
  let to = commit;
  if (own) {
    // The deploy was made from this folder on top of these commits, so its text is the merged one. What it leaves out
    // but is still here (media that goes to storage, skipped files) stays as the person committed it.
    const files = (ref) => new Map(git('ls-tree', '-r', '-z', ref).output.split('\0').filter(Boolean).map((l) => [l.slice(l.indexOf('\t') + 1), l]));
    const sent = files(commit), left = [...files('HEAD')].filter(([path]) => !sent.has(path) && fs.lstatSync(join(root, path), { throwIfNoEntry: false }));
    if (!git('read-tree', commit).ok) return stuck();
    if (left.length && spawnSync('git', ['-C', root, 'update-index', '-z', '--index-info'], { cwd: homedir(), input: left.map(([, l]) => `${l}\0`).join('') }).status !== 0) { git('reset', '-q'); return stuck(); }
    const tree = git('write-tree').output;
    const who = git('config', 'user.name').output && git('config', 'user.email').output ? [] : ['-c', 'user.name=Webly deploy', '-c', 'user.email=deploy@webly.invalid'];
    const made = git(...who, 'commit-tree', tree, '-p', 'HEAD', '-p', commit, '-m', `Merge deploy ${commit.slice(0, 7)}`);
    if (!made.ok) { git('reset', '-q'); return stuck(); }
    to = made.output;
  }
  if (!git('reset', '-q', '--mixed', to).ok) return stuck();
  // The deploy writes the media list into the commit only.
  if (listed && git('cat-file', '-e', `${commit}:${SOURCE_MEDIA_FILE}`).ok) git('checkout', '-q', commit, '--', SOURCE_MEDIA_FILE);
}

/** Folders and files an agent or the system leaves in a folder that is otherwise empty. */
const NOT_A_PROJECT = new Set([...AGENT_FOLDERS, '.DS_Store']);

/** `git clone` into a folder holding only those (`here`): git refuses to, though nothing there is part of a project. */
function cloneInto(token, dir, remote, branch, here) {
  const git = (...args) => gitWithToken(token, ['-C', dir, ...args], { cwd: homedir() });
  for (const args of [['init', '-q', '-b', branch], ['remote', 'add', 'origin', remote], ['fetch', '-q', 'origin']]) { const r = git(...args); if (r.status !== 0) return r; }
  // The person's agent already trusts these folders: settings (hooks, MCP servers) from the site must not join theirs.
  const mine = new Set(here.map(fold));
  const listed = git('ls-tree', '-z', '--name-only', `origin/${branch}`);
  if (listed.status !== 0) return listed;
  const both = listed.stdout.split('\0').filter((name) => mine.has(fold(name)));
  if (both.length) return { status: 1, stderr: `the site's source has its own ${both.join(', ')}, and so does this folder. Pull into a new folder: webly pull <website id> <folder>` };
  return git('checkout', '-q', '--no-overwrite-ignore', '-B', branch, '--track', `origin/${branch}`);
}

/**
 * The commit of the site's source this folder last deployed, on `branch`'s line first: what makes the folder of the
 * person who started the project pullable. Null when this machine never deployed it from here, or without its source.
 */
async function deployedCommit(base, site, branch, root) {
  const all = (await readJson(DEPLOYS_FILE)) ?? {};
  const key = (b) => b === 'main' ? site : `${site}@${b}`;
  const lines = [branch, ...Object.keys(all).filter((k) => k === site || k.startsWith(`${site}@`)).map((k) => k.slice(site.length + 1) || 'main')];
  const found = lines.map((b) => ({ line: b, saved: all[key(b)]?.folders?.[root] })).filter((x) => x.saved);
  // This line's own; else the newest: a branch merged since brought its commit along.
  const { line, saved } = found.find((x) => x.line === branch) ?? found.sort((a, b) => b.saved.version - a.saved.version)[0] ?? {};
  if (!saved || saved.commit) return saved?.commit ?? null;
  // Recorded by a helper before 0.16.23. builtFromCommit: only a deploy that sent its source has it.
  const list = await rest(base, 'GET', `/websites/${site}/source/versions?limit=1&before=${saved.version + 1}${line === 'main' ? '' : `&branch=${encodeURIComponent(line)}`}`).catch(() => null);
  return (list?.body?.items ?? []).find((v) => v.version === saved.version)?.builtFromCommit ?? null;
}

/**
 * Turn that folder into a clone at the commit it deployed, without touching a file: what changed here since shows as
 * uncommitted, and the pull that follows treats it as in any clone. Undone if any step fails.
 */
async function adoptFolder(token, dir, remote, branch, commit) {
  const git = (...args) => gitWithToken(token, ['-C', dir, ...args], { cwd: homedir() });
  try {
    for (const args of [
      ['init', '-q', '-b', branch], ['remote', 'add', 'origin', remote], ['fetch', '-q', 'origin'],
      ['cat-file', '-e', `${commit}^{commit}`], ['reset', '-q', '--mixed', commit],
      ['config', `branch.${branch}.remote`, 'origin'], ['config', `branch.${branch}.merge`, `refs/heads/${branch}`],
    ]) {
      const r = git(...args);
      if (r.status !== 0) throw new Error(`Not pulled: could not connect this folder to the site's source (${r.stderr.trim().split('\n').slice(-1)[0] || `git ${args[0]} failed`}). Nothing here changed.`);
    }
  } catch (error) { await rm(join(dir, '.git'), { recursive: true, force: true }); throw error; } // made just now
  // The deploy writes the media list into the commit only.
  if (git('cat-file', '-e', `${commit}:${SOURCE_MEDIA_FILE}`).status === 0 && !await lstat(join(dir, SOURCE_MEDIA_FILE)).catch(() => null)) git('checkout', '-q', commit, '--', SOURCE_MEDIA_FILE);
}

/**
 * Pull and deploy write .webly/project.json themselves, so an uncommitted copy must not block the next pull: it steps
 * aside, and is put back over the pulled one (the links here win: they are what this folder deploys to).
 */
async function pullAroundLink(dir, pull) {
  const file = projectFile(dir), rel = '.webly/project.json';
  const changed = run('git', ['status', '--porcelain', '--', rel], dir).output;
  const committed = run('git', ['ls-tree', 'HEAD', '--', rel], dir).output;
  // A committed symlink is left alone: checking it out would send the write below somewhere else.
  if (!changed || (committed && !committed.startsWith('100')) || !(await lstat(file).catch(() => null))?.isFile()) return pull();
  const saved = await readProject(dir), bytes = await readFile(file);
  const backup = resolve(dir, run('git', ['rev-parse', '--git-path', 'webly-project.json'], dir).output);
  await writeFile(backup, bytes);
  if (committed) run('git', ['checkout', '-q', 'HEAD', '--', rel], dir);
  else { run('git', ['rm', '-q', '--cached', '--ignore-unmatch', '--', rel], dir); await rm(file); }
  let pulled = false;
  try {
    const r = pull();
    pulled = r.status === 0;
    return r;
  } finally {
    const theirs = pulled ? await readProject(dir).catch(() => null) : null;
    // An entry for the same site is the same link: helpers before 0.16.25 also saved its address, which nobody edited.
    const mine = theirs && Object.fromEntries(Object.entries(saved.sites).filter(([k, v]) => theirs.sites[k]?.websiteId !== v.websiteId));
    const merged = theirs && { ...theirs, ...saved, sites: { ...theirs.sites, ...mine } };
    try {
      if (!theirs) await replaceProjectFile(dir, bytes);
      else if (!isDeepStrictEqual(merged, theirs)) await replaceProjectFile(dir, JSON.stringify(merged, null, 2) + '\n');
      await rm(backup, { force: true });
    } catch (error) { console.error(`Webly: could not put this folder's site links back (${error.message}) They are saved in ${backup}.`); }
  }
}

/** Bring the site's newer commits into a clone: forward when it can, else a merge with the commits made here. */
function pullInto(token, dir, remote, branch, site, ticketGiven) {
  const git = (...args) => run('git', args, dir);
  const merging = () => git('rev-parse', '-q', '--verify', 'MERGE_HEAD').ok;
  if (merging()) throw new Error('Not pulled: this clone is in the middle of a merge. Finish it (git commit) or drop it (git merge --abort), then pull again.');
  const named = git('config', 'user.name').output && git('config', 'user.email').output;
  const env = named ? {} : { GIT_AUTHOR_NAME: 'Webly pull', GIT_AUTHOR_EMAIL: 'pull@webly.invalid', GIT_COMMITTER_NAME: 'Webly pull', GIT_COMMITTER_EMAIL: 'pull@webly.invalid' };
  const r = gitWithToken(token, ['-C', dir, 'pull', '--no-rebase', '--ff', '--no-edit', '--no-gpg-sign', '-q', remote, branch], { cwd: homedir(), env });
  if (r.status === 0) {
    // Pulling from a URL leaves origin/<branch> where it was, and `git status` would then ask for a push.
    if (isSiteClone(dir, site)) git('update-ref', `refs/remotes/origin/${branch}`, 'FETCH_HEAD');
    return r;
  }
  const names = (list) => list.slice(0, 10).join(', ') + (list.length > 10 ? `, and ${list.length - 10} more` : '');
  if (merging()) {
    const both = git('diff', '--name-only', '--diff-filter=U').output.split('\n').filter(Boolean);
    const theirs = git('rev-parse', 'MERGE_HEAD').output;
    git('merge', '--abort');
    if (both.length) throw new Error(`Not pulled: you and the site both changed ${names(both)}. Your files are as they were. To combine them: git merge ${theirs.slice(0, 12)}, fix the marked lines, commit, then pull again.`);
  }
  // Exit code 1, not git's words (they are translated): both commits are here and share no history. Fetched again first:
  // a pull that stopped before its own fetch (an unfinished cherry-pick) leaves an older one's FETCH_HEAD.
  const quiet = (...args) => gitWithToken(token, ['-C', dir, ...args], { cwd: homedir() }).status;
  if (quiet('fetch', '-q', remote, branch) === 0 && quiet('merge-base', 'HEAD', 'FETCH_HEAD') === 1) {
    const beside = `${dir}-webly`, quoted = /^[\w./-]+$/.test(beside) ? beside : `'${beside.replaceAll("'", "'\\''")}'`;
    throw new Error('Not pulled: this folder has its own git history (from GitHub, for example) and shares no commits with the site\'s source, so git can\'t merge the two. Nothing here changed. ' +
      `Get the site's source in a folder of its own: \`webly pull ${site} ${quoted}${ticketGiven ? ' --ticket <ticket>' : branch === 'main' ? '' : ` --branch ${branch}`}\`. Then work and deploy from that folder, or copy its newer files into this one and deploy from here.`);
  }
  const blocked = r.stderr.split('\n').filter((l) => l.startsWith('\t')).map((l) => l.trim());
  if (blocked.length) throw new Error(`Not pulled: the site has newer versions of files changed here and not committed: ${names(blocked)}. Your files are as they were. Commit them here (git add, git commit), then pull again: it merges the two.`);
  return r;
}

async function siteFiles(target, info, root) {
  const found = [];
  if (info.isFile()) {
    found.push({ path: extname(target) === '.html' ? '/index.html' : `/${basename(target)}`, abs: target });
  } else {
    const walk = async (dir, root, prefix) => {
      for (const entry of await readdir(dir, { withFileTypes: true })) {
        if (entry.name.startsWith('.') || entry.name === 'node_modules') continue;
        // Match builder/container/lib.mjs before sizing or hashing uploads.
        if (prefix === '/_webly/server/' && entry.isFile() && (entry.name.endsWith('.map') || entry.name === 'wrangler.json')) continue;
        const abs = join(dir, entry.name);
        if (entry.isDirectory()) await walk(abs, root, prefix);
        else if (entry.isFile()) found.push({ path: prefix + relative(root, abs).split(sep).join('/'), abs });
      }
    };
    const astro = await unsupportedAstroBuild(root ?? await projectRoot(target), target);
    if (astro) throw new Error(astro);
    if (await astroServerBuild(target)) {
      for (const dir of ['client', 'server']) {
        if (!(await lstat(join(target, dir))).isDirectory()) throw new Error(`Astro build directory must not be a symlink: ${dir}`);
      }
      await walk(join(target, 'client'), join(target, 'client'), '/');
      await walk(join(target, 'server'), join(target, 'server'), '/_webly/server/');
      // The project's migrations/ (wrangler's layout, beside dist/) give the site its own D1 database, bound as env.DB.
      // A standalone dist/ may have no package or git marker. Preserve its sibling convention.
      const project = root ?? await projectRoot(target);
      const migrations = join(project === await realpath(target) && basename(target) === 'dist' ? dirname(resolve(target)) : project, 'migrations');
      if ((await lstat(migrations).catch(() => null))?.isSymbolicLink()) throw new Error('The migrations directory must not be a symlink');
      const entries = await readdir(migrations, { withFileTypes: true }).catch((error) => {
        if (error.code === 'ENOENT') return [];
        throw new Error(`Cannot read migrations in ${migrations}: ${error.message}`, { cause: error });
      });
      for (const entry of entries) {
        if (entry.isFile() && !entry.name.startsWith('.') && entry.name.endsWith('.sql')) found.push({ path: `/_webly/server/migrations/${entry.name}`, abs: join(migrations, entry.name) });
      }
    } else await walk(target, target, '/');
  }
  if (!found.length) throw new Error(`No files to publish in ${target}`);
  return found.sort((a, b) => a.path.localeCompare(b.path));
}

/** A deploy ticket's site and head version. It is signed, not encrypted, so the claims are readable. */
export function ticketClaims(ticket) {
  const m = /^wd_([A-Za-z0-9_-]+)\.\d+\.[A-Za-z0-9_-]+$/.exec(ticket ?? '');
  try { const claims = m && JSON.parse(Buffer.from(m[1], 'base64url').toString()); if (typeof claims?.websiteId === 'string') return claims; } catch {}
  throw new Error('That is not a deploy ticket: pass the `ticket` that begin_deploy returned (wd_…).');
}

/**
 * In a git-mirror clone of the site (a remote names its websiteId), the Webly version the checkout
 * was written from: its Webly-Version trailer. Null anywhere else or without git, and in a clone of a project's source,
 * whose commits carry no version (an older one below them is from before the source was kept there, not this one's).
 */
export function mirrorVersion(dir, websiteId, runner = run) {
  const remotes = runner('git', ['remote', '-v'], dir);
  if (!remotes.ok) return null;
  const name = remotes.output.split('\n').map((l) => l.split(/\s+/)).find(([, url]) => new RegExp(`/${websiteId}(\\.git)?$`).test(url ?? ''))?.[0];
  if (!name) return null;
  // Only history this checkout shares with the site's mirror: another branch's trailers aren't this site's versions.
  const shared = runner('git', ['merge-base', 'HEAD', `refs/remotes/${name}/main`], dir);
  if (!shared.ok) return null;
  const log = runner('git', ['log', '-n', '1', '--format=%(trailers:key=Webly-Version,valueonly)', shared.output.trim()], dir);
  const version = log.ok ? Number(log.output.split('\n').find((line) => line.trim())) : NaN;
  return Number.isInteger(version) && version > 0 ? version : null;
}

/**
 * The files a git-mirror clone lists in .webly/media.json instead of committing (images, video), as
 * `uploaded` entries: the site already stores them, so the deploy keeps them without sending bytes.
 * A file at that path in the folder being deployed (`deployed`, e.g. the build output) wins.
 */
export async function mirrorMedia(dir, deployed = dir) {
  const media = await readJson(join(dir, '.webly', 'media.json'));
  if (!media || typeof media !== 'object' || Array.isArray(media)) return [];
  const out = [];
  for (const [path, f] of Object.entries(media)) {
    if (typeof f?.sha256 !== 'string' || !/^[0-9a-f]{64}$/.test(f.sha256) || !Number.isInteger(f.size) || f.size < 1) continue;
    if (await stat(join(deployed, ...path.split('/'))).catch(() => null)) continue;
    out.push({ path: '/' + path.replace(/^\/+/, ''), size: f.size, sha256: f.sha256, ...(typeof f.contentType === 'string' && { contentType: f.contentType }) });
  }
  return out;
}

/** A file's SHA-256 in hex, read in chunks so a large video never sits in memory. */
const sha256Of = (abs, range = {}) => new Promise((ok, fail) => {
  const hash = createHash('sha256');
  createReadStream(abs, range).on('data', (chunk) => hash.update(chunk)).on('error', fail).on('end', () => ok(hash.digest('hex')));
});

/** What a file over SITE_PART_SIZE goes up in: each part's SHA-256, and the file's fingerprint (the SHA-256 of those digests). */
const SITE_PART_SIZE = 100 * 1024 * 1024;
async function fingerprint(abs, size) {
  if (size <= SITE_PART_SIZE) return { sha256: await sha256Of(abs) };
  const partSha256 = [];
  for (let at = 0; at < size; at += SITE_PART_SIZE) partSha256.push(await sha256Of(abs, { start: at, end: Math.min(at + SITE_PART_SIZE, size) - 1 }));
  return { sha256: createHash('sha256').update(Buffer.concat(partSha256.map((h) => Buffer.from(h, 'hex')))).digest('hex'), partSha256 };
}

/**
 * The multipart upload for a signed-in static site, under the server's limits: MAX_TICKET_FILES
 * files and MAX_TICKET_BYTES in all. Files over 1 MiB (images, video) aren't in it: they're
 * returned as `large` to go straight to storage (uploadLarge). Over a limit, nothing is sent.
 */
export async function ticketForm(target, fields = {}, root) {
  const info = await stat(target);
  const found = await siteFiles(target, info, root);
  if (found.length > MAX_TICKET_FILES) throw new Error(`${found.length} files found; a deploy takes at most ${MAX_TICKET_FILES}. Nothing was sent.`);
  const form = new FormData();
  const large = [];
  // Each part's multipart header counts too: the server caps the whole request.
  let total = 0;
  for (const { path, abs } of found) {
    const { size } = await stat(abs);
    if (size > MAX_FILE_BYTES) { large.push({ path, abs, size, ...await fingerprint(abs, size) }); continue; }
    const bytes = await readFile(abs);
    total += bytes.length + path.length + 256;
    if (total > MAX_TICKET_BYTES) throw new Error(`The files add up to more than ${MAX_TICKET_BYTES / 1024 / 1024} MiB, the per-deploy limit. Nothing was sent.`);
    // No type: the server sets it from the path.
    form.append('files', new Blob([bytes]), path.slice(1));
  }
  for (const [key, value] of Object.entries(fields)) if (value !== undefined) form.append(key, String(value));
  return { form, count: found.length, large };
}

/**
 * Files over 1 MiB go straight to storage: the server counts them toward the plan (or refuses,
 * before any byte moves), returns an upload URL for each it doesn't already have, and a ticket
 * that outlasts the uploads. Returns that ticket and the `uploaded` list for the deploy.
 */
async function uploadLarge(base, ticket, large) {
  const response = await fetch(`${base}/public/v1/deploys/uploads`, {
    method: 'POST', redirect: 'error', signal: AbortSignal.timeout(120_000),
    headers: { ...UA, Authorization: `Bearer ${ticket}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ files: large.map(({ path, size, sha256, partSha256 }) => ({ path, size, sha256, ...(partSha256 && { partSha256 }) })) }),
  });
  const result = await response.json().catch(() => ({}));
  if (!response.ok) {
    const d = result.details ?? {};
    if (response.status === 401) throw new Error('Not deployed: the ticket is invalid or expired (they last 5 minutes, and only until the site changes). Get a new one with begin_deploy, or run this signed in (`webly login`) without --ticket.');
    if (d.reason === 'storage_limit') throw new Error(`Not deployed: ${result.message}`);
    if (d.reason === 'file_too_large') throw new Error(`Not deployed: ${d.file} is larger than this plan's ${Math.floor(d.limit / 1024 / 1024)} MiB per-file limit. Nothing was sent.`);
    throw new Error(`Not deployed: ${result.message || `request failed (${response.status})`}${d.reason ? ` [${d.reason}]` : ''}`);
  }
  const byPath = new Map(large.map((f) => [f.path.replace(/^\/+/, ''), f]));
  // Node < 19.8 has no fs.openAsBlob: read just that range into memory (at most one 100 MiB part).
  const fileBlob = async (abs, start = 0, size) => {
    if (fs.openAsBlob) return (await fs.openAsBlob(abs)).slice(start, size === undefined ? undefined : start + size);
    const fh = await open(abs);
    try {
      const buf = Buffer.alloc(size ?? (await fh.stat()).size);
      const { bytesRead } = await fh.read(buf, 0, buf.length, start);
      return new Blob([buf.subarray(0, bytesRead)]);
    } finally { await fh.close(); }
  };
  // One PUT per file, or per part for files over 100 MiB (only the parts R2 doesn't have yet, so a rerun resumes).
  const jobs = [];
  for (const { path, upload, parts, partSize } of result.files) {
    const file = byPath.get(path.replace(/^\/+/, ''));
    if (upload) jobs.push({ label: path, url: upload.url, headers: Object.fromEntries(Object.entries(upload.headers).filter(([k]) => k.toLowerCase() !== 'content-length')), body: () => fileBlob(file.abs) });
    for (const part of parts ?? []) {
      const start = (part.partNumber - 1) * partSize;
      // Each part's checksum header: storage refuses bytes that don't match it.
      jobs.push({ label: `${path} (part ${part.partNumber})`, url: part.url, headers: part.headers ?? {}, body: () => fileBlob(file.abs, start, part.size) });
    }
  }
  // Two at a time, and each one retried on its own: connection resets happen on big uploads.
  const putOne = async (job) => {
    for (let attempt = 1; ; attempt++) {
      const put = await fetch(job.url, { method: 'PUT', headers: job.headers, body: await job.body() }).catch((error) => ({ ok: false, status: error.message }));
      if (put.ok) return;
      // Network errors, timeouts, rate limits and 5xx pass; a 4xx (expired URL, bad signature, hash mismatch) won't.
      const transient = typeof put.status !== 'number' || put.status === 408 || put.status === 429 || put.status >= 500;
      if (attempt === 3 || !transient) throw new Error(`Not deployed: uploading ${job.label} failed (${put.status}). Run the deploy again (the same ticket works until it expires); what already uploaded won't be sent again.`);
      await new Promise((r) => setTimeout(r, attempt * 2000));
    }
  };
  for (let i = 0; i < jobs.length; i += 2) await Promise.all(jobs.slice(i, i + 2).map(putOne));
  return { ticket: result.ticket, uploaded: result.files.map(({ path, size, hash }) => ({ path, size, sha256: hash })) };
}

/** A folder, a single file, or a ready-made payload.json becomes an anonymous site body. */
export async function payloadFrom(target, name, root) {
  const info = await stat(target);
  if (info.isFile() && extname(target) === '.json') {
    const payload = JSON.parse(await readFile(target, 'utf8'));
    return name === undefined ? payload : { ...payload, name };
  }
  const found = await siteFiles(target, info, root);
  if (found.length > MAX_FILES) throw new Error(`${found.length} files found; anonymous sites take at most ${MAX_FILES}. Publish a built output folder, or sign in for larger sites.`);
  let total = 0;
  const files = [];
  for (const { path, abs } of found) {
    const bytes = await readFile(abs);
    if (bytes.length > MAX_FILE_BYTES) throw new Error(`${path} is larger than 1 MiB, the anonymous per-file limit`);
    total += bytes.length;
    if (total > MAX_TOTAL_BYTES) throw new Error('The files add up to more than 5 MiB, the anonymous per-site limit');
    const text = !bytes.includes(0) && isUtf8(bytes);
    files.push(text ? { path, content: bytes.toString('utf8') } : { path, content: bytes.toString('base64'), encoding: 'base64' });
  }
  name ??= await siteName(target, info.isFile());
  return { name: name.slice(0, 200) || 'Website', kind: 'static', files };
}

async function readJson(file) {
  try { return JSON.parse(await readFile(file, 'utf8')); } catch { return null; }
}

/**
 * The project a deploy target belongs to: the nearest folder up with a package.json or .git, so the
 * link lives beside the source and not in a build output that gets wiped. Never above $HOME; a
 * target with neither is its own project.
 */
export async function projectRoot(target, home = homedir()) {
  const start = await folderOf(target);
  const stop = await realOrResolved(home);
  // A link marks a project too (one `--site` put in a folder that has neither of the others): its own folder, and inside a
  // project above it the folders below it (its build output). With no project above, they stay projects of their own.
  let linked = null;
  for (let dir = start; dir !== stop && dirname(dir) !== dir; dir = dirname(dir)) {
    for (const marker of ['package.json', '.git']) if (await stat(join(dir, marker)).catch(() => null)) return linked ?? dir;
    if (!linked && await stat(join(dir, '.webly', 'project.json')).catch(() => null)) linked = dir;
    if (linked === start) return start;
  }
  return start;
}

// Real paths, so the HOME stop holds through symlinks (macOS's /var is /private/var).
const realOrResolved = (path) => realpath(path).catch(() => resolve(path));
/** The folder a deploy of `target` is about: itself, or the one a single file is in. */
const folderOf = async (target) => {
  const real = await realOrResolved(target); // a link to a file is about the folder that file is in
  return await stat(real).then(i => i.isDirectory(), () => false) ? real : realOrResolved(dirname(real));
};

export const projectFile = (root) => join(root, '.webly', 'project.json');

/** The project's links, { sites: { entry: { websiteId, name?, url? } } }. A file it can't read is an error, never overwritten. */
export async function readProject(root) {
  const file = projectFile(root);
  // A pulled repository can hold a symlink here. Followed, it would copy someone's private file into the project.
  for (const path of [dirname(file), file]) if ((await lstat(path).catch(() => null))?.isSymbolicLink()) throw new Error(`${path} is a symlink, so it was not read. Delete it and link the folder again (webly link).`);
  let text;
  try { text = await readFile(file, 'utf8'); } catch (error) { if (error.code === 'ENOENT') return { sites: {} }; throw error; }
  let data;
  try { data = JSON.parse(text); } catch { data = null; }
  const isObject = (v) => v && typeof v === 'object' && !Array.isArray(v);
  if (!isObject(data) || (data.sites !== undefined && !(isObject(data.sites) && Object.values(data.sites).every(s => isObject(s) && typeof s.websiteId === 'string')))) {
    throw new Error(`${file} is not a Webly project file (expected {"sites": {"default": {"websiteId": "ws_…"}}}). It was left unchanged: fix or delete it.`);
  }
  return { ...data, sites: data.sites ?? {} };
}

/** Point one entry at a site. Other entries and keys this version doesn't know are kept. */
export async function writeProject(root, entry, site) {
  const data = await readProject(root);
  const previous = data.sites[entry];
  // Fields of a different site don't carry over to the new one.
  data.sites[entry] = previous?.websiteId === site.websiteId ? { ...previous, ...site } : site;
  return replaceProjectFile(root, JSON.stringify(data, null, 2) + '\n');
}

/**
 * .webly/project.json with `entry` naming the site, or null when it does already. Only the id: the file is committed with
 * the project, and an address that changes (draft, then live) would leave every clone with an edit nobody made.
 */
async function linkText(root, entry, websiteId) {
  const data = await readProject(root);
  if (data.sites[entry]?.websiteId === websiteId) return null;
  return JSON.stringify({ ...data, sites: { ...data.sites, [entry]: { websiteId } } }, null, 2) + '\n';
}

/** Replaces the file itself, never what a link from a pulled repository points at. */
async function replaceProjectFile(root, content) {
  const file = projectFile(root);
  if ((await lstat(dirname(file)).catch(() => null))?.isSymbolicLink()) throw new Error(`${dirname(file)} must be a folder, not a symlink. Nothing was written.`);
  await mkdir(dirname(file), { recursive: true });
  const temporary = `${file}.${randomUUID()}.tmp`;
  await writeFile(temporary, content);
  await rename(temporary, file);
  return file;
}

/**
 * Remember the head version this machine left a site at, and from which project folder; `folders` keeps each folder's
 * own version, its base for the next deploy. `webly pull` records the version it cloned the same way, with `pulled`
 * (when, and the folder's version before it) if it updated an existing clone. Never fails.
 */
export async function recordDeploy(websiteId, version, path, file = DEPLOYS_FILE, pulled, commit) {
  if (!Number.isInteger(version)) return;
  const all = (await readJson(file)) ?? {};
  const { [path]: _, ...others } = all[websiteId]?.folders ?? {};
  // The 50 folders used last: temporary ones would pile up.
  const folders = Object.fromEntries([...Object.entries(others).slice(-49), [path, { version, ...(pulled && { pulled }), ...(commit && { commit }) }]]);
  const { below } = all[websiteId] ?? {};
  // Releases before 0.16.13 read only version and path, and know nothing of builds made before a pull: until the next
  // deploy they get the version from before it, or no base.
  const known = pulled ? { version: pulled.before ?? version, path: pulled.before ? path : null } : { version, path };
  all[websiteId] = { ...known, folders, ...(below && { below }) };
  await saveDeploys(all, file);
}

/** Remember that this person deployed a folder below `root` to the site root's link names (linkFromAbove). */
async function recordBelow(websiteId, root, target) {
  if (!await linkFromAbove(root, target, { websiteId })) return; // never in doubt, or remembered already
  const all = (await readJson(DEPLOYS_FILE)) ?? {};
  const saved = Number.isInteger(all[websiteId]) ? { version: all[websiteId], path: null } : all[websiteId];
  const abs = join(root, await folderBelow(root, target));
  all[websiteId] = { ...saved, below: [...(saved?.below ?? []).slice(-49), abs] };
  await saveDeploys(all);
}

async function saveDeploys(all, file = DEPLOYS_FILE) {
  const temporary = `${file}.${randomUUID()}.tmp`;
  await mkdir(dirname(file), { recursive: true, mode: 0o700 })
    .then(() => writeFile(temporary, JSON.stringify(all) + '\n'))
    .then(() => rename(temporary, file))
    .catch(() => unlink(temporary).catch(() => {}));
}

/** The version and folder this machine last deployed a site from; releases before 0.8.0 saved a bare version number. */
export async function lastDeploy(websiteId, file = DEPLOYS_FILE) {
  const saved = (await readJson(file))?.[websiteId];
  if (Number.isInteger(saved)) return { version: saved, path: null };
  return Number.isInteger(saved?.version) ? { version: saved.version, path: saved.path ?? null, folders: saved.folders ?? {} } : null;
}

/** What the ticket's line holds: its newest versions with their source commits. No sign-in needed. */
async function ticketLine(base, ticket) {
  const response = await fetch(`${base}/public/v1/deploys/source`, { redirect: 'error', signal: AbortSignal.timeout(30_000), headers: { ...UA, Authorization: `Bearer ${ticket}` } }).catch(() => null);
  const body = await response?.json().catch(() => null);
  // 404: the site keeps no project source, or this API is older than the ticket read.
  return { status: response?.status ?? 0, versions: response?.ok && Array.isArray(body?.versions) ? body.versions : null };
}

/** The newest version built from a commit in this clone's history: what `webly pull` brought in. Null when unknown. */
async function pulledVersion(base, site, dir, branch, versions) {
  const log = run('git', ['log', '-n', '1000', '--format=%H'], dir);
  const list = versions ? { ok: true, body: { items: versions } } : await rest(base, 'GET', `/websites/${site}/source/versions?limit=100${branch === 'main' ? '' : `&branch=${encodeURIComponent(branch)}`}`).catch(() => null);
  if (!log.ok || !list?.ok) return null;
  const commits = new Set(log.output.split('\n'));
  // A source edit keeps older pages: the build before it is the base. So it is for a merge that kept the line's commit and
  // only added files (one with a commit of its own is in the source pulled), and for a restore or rollback, unless what
  // it copied is a plain build: that one's pages come from its source, which the pull brought in.
  const items = list.body?.items ?? [];
  const plain = (v) => !!v && !v.mergeSource && !v.needsBuild && !copied(v);
  const copied = (v) => { const from = /^(?:Restore head|Rollback) to version (\d+)/.exec(v.message ?? '')?.[1]; return !!from && !(Number(from) < v.version && plain(items.find((p) => p.version === Number(from)))); };
  const merged = (v) => { const from = items.find((p) => p.version === v.parentVersion); return !!from && v.sourceCommit !== from.sourceCommit && commits.has(v.sourceCommit); };
  return items.find((v) => v.mergeSource ? merged(v) : !v.needsBuild && !copied(v) && commits.has(v.builtFromCommit))?.version ?? null;
}

/** Whether everything from version `after` to `upTo` is a source edit this folder's history held when it was built: a deploy from it replaces none. */
async function holdsEdits(versions, dir, target, after, upTo) {
  const moved = run('git', ['log', '-1', '-g', '--format=%gd', '--date=unix', 'HEAD'], dir); // when HEAD last moved: HEAD@{1797…}
  const at = moved.ok ? Number(/\{(\d+)\}/.exec(moved.output)?.[1]) : NaN;
  if (!(await builtAt(dir, target) >= at * 1000)) return false;
  const since = (versions ?? []).filter((v) => v.version > after && v.version <= upTo);
  return since.some((v) => v.version === upTo) && since.every((v) => v.needsBuild && v.sourceCommit && run('git', ['merge-base', '--is-ancestor', v.sourceCommit, 'HEAD'], dir).ok);
}

const savedBase = (last, root) => last?.folders?.[root] ?? (last?.path === root ? { version: last.version } : null);

/**
 * When the build ran: its oldest page or server entry, which every build writes. One file touched later (a page, robots.txt)
 * doesn't make the rest newer; assets a build found unchanged, and copies of public/ or static/, may keep older times.
 * ponytail: a one-page build edited by hand still looks new, and an incremental one old (then: delete the output, rebuild).
 */
async function builtAt(root, target) {
  // Only its own: siteFiles also lists the project's migrations/, which a pull may have written.
  const files = (await siteFiles(target, await stat(target), root)).filter((f) => !relative(target, f.abs).startsWith('..'));
  const copied = async ({ path }) => (await Promise.all(MEDIA_DIRS.map((dir) => stat(join(root, dir, path)).catch(() => null)))).some(Boolean);
  const pages = [];
  for (const f of files) if (f.path === '/_webly/server/entry.mjs' || (f.path.endsWith('.html') && !await copied(f))) pages.push(f);
  return Math.min(...await Promise.all((pages.length ? pages : files).map(async (f) => (await stat(f.abs)).mtimeMs)));
}

/** The version this folder last deployed or pulled. A build older than the last pull doesn't hold what it brought in. */
async function folderBase(last, root, target) {
  const mine = savedBase(last, root);
  if (!mine?.pulled) return mine?.version;
  if (await builtAt(root, target) >= mine.pulled.at) return mine.version;
  console.error('Webly: this build is older than the last `webly pull` here, so it lacks what the pull brought in. Rebuild before you deploy.');
  return mine.pulled.before;
}

/** Where this machine's agent hosts have the Webly MCP server registered. Reads config files only. */
export async function mcpSetup(home = homedir(), base) {
  // Under any name: `webly-dev` pointing at this API is this API's server.
  const url = base && `${base}/v1/mcp`;
  const has = (servers) => Object.entries(servers ?? {}).some(([name, s]) => name === 'webly' || (url && s?.url === url));
  const claudeDir = process.env.CLAUDE_CONFIG_DIR || join(home, '.claude');
  const claudeJson = await readJson(process.env.CLAUDE_CONFIG_DIR ? join(claudeDir, '.claude.json') : join(home, '.claude.json'));
  const settings = await readJson(join(claudeDir, 'settings.json'));
  const plugin = Object.entries(settings?.enabledPlugins ?? {}).some(([id, on]) => on && id.startsWith('webly@'));
  const userServer = has(claudeJson?.mcpServers);
  const projectServer = has(claudeJson?.projects?.[process.cwd()]?.mcpServers);
  const codexToml = await readFile(join(process.env.CODEX_HOME || join(home, '.codex'), 'config.toml'), 'utf8').catch(() => '');
  return {
    claudeCode: { configured: plugin || userServer || projectServer, via: plugin ? 'plugin' : userServer ? 'user' : projectServer ? 'project' : null },
    codex: { configured: /^\s*\[mcp_servers\.webly\]/m.test(codexToml) || Boolean(url && codexToml.split('\n').some((l) => /^\s*url\s*=/.test(l) && l.includes(`"${url}"`))) },
  };
}

const newer = (a, b) => {
  const [x, y] = [a, b].map(v => String(v).split('.').map(Number));
  for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0);
  return false;
};

const SHIM_MARK = '# webly-shim';
/**
 * A `webly` command on PATH: a two-line script in ~/.local/bin (where Claude Code's own installer puts `claude`) that
 * runs this helper. Plugin installs live under a versioned path, so `doctor` (every session start) rewrites it. Only
 * an existing folder, and never over a `webly` that isn't ours. Returns the shim's path, or null.
 */
export async function ensureShim(dir = join(homedir(), '.local', 'bin'), helper = realpathSync(fileURLToPath(import.meta.url))) {
  if (process.platform === 'win32' || !(await stat(dir).catch(() => null))?.isDirectory()) return null;
  const target = join(dir, 'webly');
  // Single quotes: the shell expands nothing inside them ($, backticks), and a ' in the path is closed, escaped, reopened.
  const body = `#!/bin/sh\n${SHIM_MARK}: written by the Webly skill's helper; it follows the installed version.\nexec node '${helper.replaceAll("'", "'\\''")}' "$@"\n`;
  // An entry we can't read (no read permission, a dangling link) is someone else's too: undefined, left alone.
  const current = await lstat(target).then(() => readFile(target, 'utf8').catch(() => undefined), () => null);
  if (current === undefined) return null;
  if (current === body) return target;
  if (current !== null && !current.includes(SHIM_MARK)) return null; // someone else's webly
  const temporary = `${target}.${randomUUID()}.tmp`;
  try { await writeFile(temporary, body, { mode: 0o755 }); await rename(temporary, target); return target; }
  catch { await unlink(temporary).catch(() => {}); return null; }
}

/** "webly" when the first webly on PATH is this shim (another one earlier would run instead), else the direct node command. */
export function commandFor(shim, path = process.env.PATH ?? '', helper = realpathSync(fileURLToPath(import.meta.url))) {
  const direct = `node ${helper}`;
  if (!shim) return direct;
  for (const dir of path.split(':').filter(Boolean)) {
    const candidate = join(dir, 'webly');
    try { fs.accessSync(candidate, fs.constants.X_OK); } catch { continue; }
    return candidate === shim ? 'webly' : direct;
  }
  return direct;
}

/** A newer published skill, with the command that updates this install, or null. Never fails. */
export async function skillUpdate() {
  if (!LATEST_URL) return null;
  try {
    const latest = (await (await fetch(LATEST_URL, { signal: AbortSignal.timeout(3000) })).json()).version;
    if (!newer(latest, VERSION)) return null;
    const plugin = realpathSync(fileURLToPath(import.meta.url)).includes(`${sep}plugins${sep}`);
    return { installed: VERSION, latest, command: plugin
      ? 'claude plugin update webly@webly (then restart Claude Code or run /reload-plugins)'
      : 'npx skills update webly -g   (no npm: curl -fsSL https://webly.ai/install.sh | bash)' };
  } catch { return null; }
}

/** The version this replaced if it is the first run since an update, else null. Records VERSION. Never fails. */
export async function justUpdated(file = SEEN_FILE) {
  const seen = (await readFile(file, 'utf8').catch(() => '')).trim();
  if (seen === VERSION) return null;
  await mkdir(dirname(file), { recursive: true, mode: 0o700 }).then(() => writeFile(file, VERSION + '\n')).catch(() => {});
  // ponytail: installs from before 0.4.1 have no file yet, so their first update is recorded silently.
  return seen && newer(VERSION, seen) ? seen : null;
}

async function api(base, path, token, { timeout = 30_000, ...init } = {}) {
  const response = await fetch(`${base}/public/v1/anonymous${path}`, {
    ...init, redirect: 'error', signal: AbortSignal.timeout(timeout), headers: { ...UA, Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
  });
  return { ok: response.ok, status: response.status, body: await response.json().catch(() => ({})) };
}

/** Status calls are what publish a finished build, so poll until it is live or has failed. */
async function settle(base, token, result) {
  for (let i = 0; i < 90 && result.status === 'building'; i++) {
    await new Promise(r => setTimeout(r, 1000));
    const next = await api(base, '/sites/current', token);
    if (!next.ok) return result;
    result = next.body;
  }
  return result;
}

async function openInBrowser(url, { wait = true } = {}) {
  const [cmd, ...args] = process.env.WEBLY_OPEN_CMD ? [process.env.WEBLY_OPEN_CMD]
    : process.platform === 'darwin' ? ['open'] : process.platform === 'win32' ? ['cmd', '/c', 'start', '""'] : ['xdg-open'];
  await new Promise((resolve, reject) => {
    // cmd.exe parses the line: an unescaped & would end the command and drop the rest of the URL.
    const target = cmd === 'cmd' ? url.replace(/[&^]/g, '^$&') : url;
    const child = spawn(cmd, [...args, target], { stdio: 'ignore' });
    // Child-process errors and output can contain the secret URL. Only report
    // a fixed diagnostic, and keep the saved credential available for retry.
    const failed = () => reject(new Error('Could not open the claim page. Check your browser opener and retry; the saved token was kept.'));
    const timer = setTimeout(() => { child.kill(); failed(); }, 15_000);
    child.once('error', () => { clearTimeout(timer); failed(); });
    child.once('exit', code => { clearTimeout(timer); code === 0 ? resolve() : failed(); });
    // xdg-open may run for as long as the browser it started: neither wait for it nor stop it.
    if (!wait) { clearTimeout(timer); child.unref(); }
  });
}

/** Where Cloudflare's build tools keep logs and their dev registry: beside other temporary files, not in the home folder, which an agent's sandbox may not write. */
export const buildEnv = (env = process.env) => ({ CLOUDFLARE_DEV_REGISTRY_PATH: join(tmpdir(), 'webly-build', 'registry'), WRANGLER_LOG_PATH: join(tmpdir(), 'webly-build', 'logs'), ...env });

function run(cmd, args, cwd) {
  // git runs in folders other people wrote. Windows looks for a program in the working folder first, so one started
  // there (or through a shell) could be the project's own git.cmd: start it elsewhere, without a shell.
  const git = cmd === 'git';
  const result = spawnSync(cmd, git && cwd ? ['-C', resolve(cwd), ...args] : args, { encoding: 'utf8', timeout: 600_000, cwd: git ? homedir() : cwd, env: git ? process.env : buildEnv(), shell: !git && process.platform === 'win32' });
  return { ok: result.status === 0, output: `${result.stdout ?? ''}${result.stderr ?? ''}`.trim(), missing: result.error?.code === 'ENOENT' };
}

/** `target`'s folder below `root`, with forward slashes; null for root itself. */
async function folderBelow(root, target) {
  return relative(root, await folderOf(target)).split(sep).join('/') || null;
}

/**
 * Whether `target`'s link may be another project's: a folder with no package.json, .git or link of its own climbs to
 * the nearest one (`root`). Not in doubt: root itself, or a folder deployed to this site before, once --site confirmed
 * it (kept in ~/.webly: the link file may be someone else's). Nor, unless the command runs below root, root's build
 * output or any folder of its git repository.
 */
export async function linkFromAbove(root, target, entry, cwd = process.cwd()) {
  const folder = await folderBelow(root, target);
  if (!folder || (await readJson(DEPLOYS_FILE))?.[entry?.websiteId]?.below?.includes(join(root, folder))) return false;
  const here = relative(root, await realOrResolved(cwd));
  const below = here !== '' && here !== '..' && !here.startsWith('..' + sep) && !isAbsolute(here);
  if (below) return true;
  return !BUILD_OUTPUTS.includes(folder.replace(/\/client$/, '')) && !await stat(join(root, '.git')).catch(() => null);
}

/** The text of every file under dir whose name matches. */
async function* codeIn(dir, name) {
  for (const entry of await readdir(dir, { withFileTypes: true }).catch(() => [])) {
    if (entry.isDirectory()) { if (!SOURCE_SKIP_DIRS.has(entry.name)) yield* codeIn(join(dir, entry.name), name); }
    else if (name.test(entry.name)) yield await readFile(join(dir, entry.name), 'utf8').catch(() => '');
  }
}

/** Whether a build has env.ANALYTICS where it can't work: in the browser's files, or in no server code at all (the page was built ahead of time). */
async function analyticsMisplaced(target) {
  for await (const text of codeIn(join(target, 'client'), /\.(m?js|html)$/)) if (text.includes('ANALYTICS.summary')) return true;
  for await (const text of codeIn(join(target, 'server'), /\.m?js$/)) if (text.includes('ANALYTICS')) return false;
  return true;
}

/**
 * The env names a project's own server code reads (`env.NAME`, `env["NAME"]`, `Astro.locals.runtime.env.NAME`) in
 * src/, minus process.env / import.meta.env (build-time) and the bindings Webly provides (ANALYTICS stays: it has its own check). For a pre-deploy warning only.
 */
export async function serverEnvReads(root) {
  const names = new Set();
  for await (const text of codeIn(join(root, 'src'), /\.(m?[jt]sx?|astro)$/)) {
    for (const m of text.matchAll(/\benv(?:\.([A-Z_][A-Z0-9_]*)\b|\[\s*['"]([A-Z_][A-Z0-9_]*)['"]\s*\])/g)) {
      if (/(process|import\.meta)\.$/.test(text.slice(Math.max(0, m.index - 12), m.index))) continue;
      names.add(m[1] ?? m[2]);
    }
  }
  for (const provided of ['DB', 'FILES', 'ASSETS', 'SESSION', 'IMAGES']) names.delete(provided);
  return [...names].sort();
}

/**
 * Deploy a folder to a signed-in static site with a ticket from begin_deploy: the bytes go straight
 * to Webly from here, never through a tool call, and no API key is involved. The result is a draft.
 */
/** Say what a long wait is for, at once and then every 10 seconds, so it doesn't look stuck. */
async function waiting(what, promise) {
  const start = Date.now();
  console.error(`Webly: ${what}…`);
  const timer = setInterval(() => console.error(`Webly: still ${what} (${Math.round((Date.now() - start) / 1000)} s)…`), 10_000);
  try { return await promise; } finally { clearInterval(timer); }
}

// ponytail: one deploy per process, so its times are kept here.
const took = {};
/** Run one phase of a deploy and add up its time. */
async function timed(phase, work) {
  const start = Date.now();
  try { return await work(); } finally { took[phase] = (took[phase] ?? 0) + Date.now() - start; }
}
function printTimes() {
  const photos = took['photos and media'] ?? 0; // saved in the middle of the source push: counted once
  const phases = { build: took.build, source: took.source && took.source - photos, 'photos and media': photos, sending: took.sending };
  console.error(`Webly: time: ${Object.entries(phases).filter(([, ms]) => ms).map(([name, ms]) => `${name} ${(ms / 1000).toFixed(1)} s`).join(', ')}.`);
}

const wouldUndo = ({ baseVersion, headVersion, paths = [] }, hasSource, pull = '') => new Error(
  `Not deployed: this would undo changes made to the site since this folder last deployed or pulled it (${baseVersion ? `version ${baseVersion}, ` : ''}now ${headVersion}). Nothing was saved: not these files, nor the project source. Files that differ on the site: ${paths.slice(0, 20).join(', ')}. ` +
  (hasSource ? 'Run `webly pull` in this folder (add --ticket with a new begin_deploy ticket if this machine isn\'t signed in) to bring those changes into the project, rebuild, then deploy again. ' : 'Read the site\'s current files with read_source_files, merge those changes into the folder, then deploy again. ') +
  `Or tell the person what would be undone and, only with their OK, deploy again with --force (earlier versions are kept either way).${pull}`);

/**
 * Before the build: whether the site's source has files newer than this folder's, still here exactly as they were when it
 * last deployed or pulled. The server refuses that deploy too (it decides, and catches the rest): this only saves the wait. Anything it
 * can't tell, or any failure, is left to the server.
 */
async function assertNotBehind(base, ticket, root, websiteId, branch) {
  const last = await lastDeploy(branch === 'main' ? websiteId : `${websiteId}@${branch}`);
  const mine = savedBase(last, root), { headVersion } = ticketClaims(ticket);
  // A folder with no record here is judged by its own commits, below.
  if (!mine || !(headVersion > mine.version) || !hasGit()) return;
  const undone = await (async () => {
    const res = await fetch(`${base}/public/v1/deploys/source`, { redirect: 'error', signal: AbortSignal.timeout(30_000), headers: { ...UA, Authorization: `Bearer ${ticket}` } });
    const { token, remote } = res.ok ? await res.json() : {};
    if (!remote) return [];
    const gitDir = await mkdtemp(join(tmpdir(), 'webly-src-'));
    try {
      const g = (...args) => { const r = gitWithToken(token, ['--git-dir', gitDir, ...args], { cwd: root }); if (r.status !== 0) throw new Error(r.stderr); return r.stdout; };
      gitWithToken(token, ['init', '-q', '--bare', gitDir]);
      g('fetch', '-q', remote, `+refs/heads/${branch}:refs/webly/tip`);
      const tip = g('rev-parse', 'refs/webly/tip').trim(), from = sourceBase(root, websiteId, branch, tip, mine.commit);
      if (!from || from === tip) return [];
      // Refused only for a file still at its old text; named then: every one the site changed that differs here, one edited on both sides too.
      let old = false;
      const tree = (ref) => new Map(g('ls-tree', '-r', '-z', ref).split('\0').filter(Boolean).map((l) => [l.slice(l.indexOf('\t') + 1), l.split(/\s/)[2]]));
      const was = tree(from), now = tree(tip), behind = [];
      for (const rel of new Set([...was.keys(), ...now.keys()])) {
        if (was.get(rel) === now.get(rel) || rel === '.webly/project.json' || rel === SOURCE_MEDIA_FILE) continue; // written by the deploy itself
        const abs = await regularSourceFile(root, rel);
        const here = abs ? run('git', ['hash-object', `--path=${rel}`, '--', abs], root).output : undefined;
        if (here === was.get(rel)) old = true;
        if (here !== now.get(rel)) behind.push(SOURCE_PREFIX + rel);
      }
      return old ? behind.sort() : [];
    } finally { await rm(gitDir, { recursive: true, force: true }); }
  })().catch(() => []);
  if (undone.length) throw wouldUndo({ baseVersion: mine.version, headVersion, paths: undone }, true);
}

/** Another deploy or edit moved the site's source first. A helper that signed in gets its own tickets: don't send the person for one. */
const sourceMoved = (ticketGiven) => new Error('Not deployed: another deploy or edit changed the site\'s source while yours was running. Nothing from this deploy was saved. If the other deploy is still running, let it finish. ' +
  `Then run \`webly pull${ticketGiven ? ' --ticket <ticket>' : ''}\` in this folder to bring in what changed, rebuild, and run this deploy again${ticketGiven ? ' (get a new ticket with begin_deploy first)' : ''}.`);

async function ticketDeploy(base, { command, argument, root, entryName, entry, ticket, force, allowSecrets, message, branch, yes, source = true, ticketGiven = true }) {
  if (command !== 'deploy') throw new Error(`--ticket works with deploy, not ${command}.`);
  const { websiteId, branch: ticketBranch } = ticketClaims(ticket);
  branch ??= ticketBranch; // --branch only repeats what the ticket already names
  if (entry && entry.websiteId !== websiteId) {
    throw new Error(`Not deployed: the ticket is for ${websiteId}, but this folder is linked${entryName === 'default' ? '' : ` as "${entryName}"`} to ${entry.websiteId}${entry.name ? ` ("${entry.name}")` : ''} in ${projectFile(root)}. ` +
      `Call begin_deploy with websiteId ${entry.websiteId}, or, if the person wants this folder on the other site, \`webly link ${websiteId}\` first.`);
  }
  const isDir = await stat(argument).then(i => i.isDirectory(), () => false);
  const onLine = branch && branch !== 'main' ? branch : 'main';
  if (source && isDir) {
    // Both would refuse this deploy after the build and the upload anyway: say so before them.
    await assertMediaHere(root, ticketGiven, onLine === 'main' ? undefined : onLine);
    if (!force) await assertNotBehind(base, ticket, root, websiteId, onLine);
  }
  const target = isDir ? await timed('build', () => buildIfProject(argument, run, { yes })) : argument;
  if (target === argument) delete took.build; // nothing to build
  // The base is only meaningful for deploys from this same project folder, or from a mirror clone's own history.
  // Each branch is its own line, so its last deploy is kept apart from main's.
  const onBranch = branch && branch !== 'main' ? branch : undefined;
  const deployKey = onBranch ? `${websiteId}@${onBranch}` : websiteId;
  const last = await lastDeploy(deployKey);
  // A clone's version is main's (the merge base with origin/main): never a branch deploy's base.
  const mirrored = isDir && !onBranch ? mirrorVersion(target, websiteId) : null;
  const saved = await folderBase(last, root, target);
  // A copied folder or a plain git clone of the project was never recorded here: its own commits say what it holds.
  // The ticket reads the line's versions, so this works in a git worktree or a copy without a sign-in.
  const line = isDir && saved === undefined && !mirrored && !force && run('git', ['rev-parse', 'HEAD'], target).ok ? await ticketLine(base, ticket) : null;
  if (line?.status === 401) throw new Error('Not deployed: the ticket is invalid or expired (they last 5 minutes, and only until the site changes). Get a new one with begin_deploy.');
  // An API without the ticket read answers a signed-in helper.
  const cloned = line ? await pulledVersion(base, websiteId, target, onBranch ?? 'main', line.versions) : null;
  if (line && !cloned && run('git', ['remote', '-v'], target).output.includes(`/${websiteId}.git`)) {
    // Not built yet, but all of the line's source is in this history: nothing there to undo, and pages are checked by would_remove.
    const tip = line.versions?.[0]?.sourceCommit;
    const current = tip && run('git', ['merge-base', '--is-ancestor', tip, 'HEAD'], target).ok;
    if (line.status !== 404 && !current) {
      throw new Error(`Not deployed: can't tell which version of the site this clone started from${line.versions ? '' : ' (Webly could not be asked just now)'}, so newer changes there could be lost. Nothing was sent. ` +
        `Run \`webly pull${ticketGiven ? ' --ticket <ticket>' : ''}\` in this folder${ticketGiven ? ' (the same ticket works until it expires; begin_deploy gives a new one)' : ''}, rebuild, then deploy again. ` +
        'Only if the person agrees that newer changes on the site may be replaced, deploy again with --force (earlier versions are kept either way).');
    }
    if (line.status === 404) console.error('Webly: can\'t tell which version of the site this clone started from. Compare it with the site before you publish: newer changes to the same files would be replaced (earlier versions are kept).');
  }
  const known = Math.max(saved ?? 0, mirrored ?? 0, cloned ?? 0) || undefined;
  const baseVersion = force ? undefined : known;
  const { headVersion } = ticketClaims(ticket);
  const pull = mirrored ? ' This folder is a git clone of the site: `git pull` brings in the newer versions, then deploy again.' : '';
  if (mirrored && (known ?? 0) < headVersion) console.error(`Webly: this clone is at version ${known}, the site at ${headVersion}.${pull}`);
  // media.json sits at the clone's root even when the build output (dist/) is what gets deployed.
  const media = isDir ? await mirrorMedia(argument, target) : [];
  const reads = isDir ? await serverEnvReads(root) : [];
  if (reads.includes('ANALYTICS')) {
    reads.splice(reads.indexOf('ANALYTICS'), 1);
    if (await analyticsMisplaced(target)) console.error('Webly: env.ANALYTICS only works in server code, and here it is in a page built ahead of time or in the browser\'s code. Move the call to a server page (`export const prerender = false`) or an API route, rebuild, and deploy again.');
  }
  if (isDir && await astroServerBuild(target) && (await readJson(LOGIN_FILE))?.api === base) {
    // A name the code reads but nobody set is undefined at runtime; say so before the draft is tested.
    const set = reads.length ? await rest(base, 'GET', `/websites/${websiteId}/secrets`).catch(() => null) : null;
    if (set?.ok) {
      const preview = new Set((set.body?.data ?? []).filter((x) => [x.scopes].flat().some((sc) => sc === 'preview' || sc === 'both')).map((x) => x.name));
      const missing = reads.filter((n) => !preview.has(n));
      if (missing.length) console.error(`Webly: the server code reads ${missing.map((n) => `env.${n}`).join(', ')}, but the site has no preview secret or variable by ${missing.length > 1 ? 'those names' : 'that name'}, so ${missing.length > 1 ? 'they are' : 'it is'} undefined on the draft and branches. Set ${missing.length > 1 ? 'them' : 'it'} with \`webly secret put NAME\` (or set_secret) and deploy again.`);
    }
  }
  let deployTicket = ticket, startedAt;
  // This line's own record, else the newest of another line's here: a new branch starts from it.
  const deployed = isDir && !force ? await deployedCommit(base, websiteId, onBranch ?? 'main', root) : undefined;
  const link = await linkText(root, entryName, websiteId);
  const sourceCommit = source && isDir ? await timed('source', () => pushSource(base, ticket, root, target, { websiteId, link, message, branch: onBranch, ticketGiven, deployed: deployed ?? undefined, onBase: (commit) => { startedAt = commit; }, onTicket: (renewed) => { deployTicket = renewed; } })) : null;
  const { form, count, large } = await ticketForm(target, { baseVersion, force: force || undefined, allowSecrets: allowSecrets || undefined, message: message || undefined, branch: onBranch, sourceCommit: sourceCommit ?? undefined, sourceBase: (sourceCommit && !force && startedAt) || undefined }, root);
  const uploaded = [...media];
  if (large.length) {
    const sent = await timed('sending', () => uploadLarge(base, deployTicket, large));
    deployTicket = sent.ticket;
    uploaded.push(...sent.uploaded);
  }
  if (uploaded.length) form.append('uploaded', JSON.stringify(uploaded));
  const response = await timed('sending', () => waiting(`sending and checking ${count} files`, fetch(`${base}/public/v1/deploys`, {
    method: 'POST', redirect: 'error', signal: AbortSignal.timeout(120_000),
    headers: { ...UA, Authorization: `Bearer ${deployTicket}` }, body: form,
  }))).finally(printTimes);
  const result = await response.json().catch(() => ({}));
  if (!response.ok) {
    const d = result.details ?? {};
    if (d.reason === 'would_revert') {
      throw wouldUndo(d, sourceCommit, pull);
    }
    if (d.reason === 'would_remove') {
      throw new Error(`Not deployed: the site has files this folder doesn't, and this deploy would remove them: ${(d.paths ?? []).join(', ')}. ` +
        'If they should stay, add them to the folder (read_source_files has their content) and deploy again. ' +
        `If the folder is the whole site and the person agrees they should go, deploy again with --force (earlier versions are kept either way).${pull}`);
    }
    const listed = media.find((f) => f.path === d.file);
    if (d.reason === 'upload_missing' && listed) {
      throw new Error(`Not deployed: ${d.file} is listed in .webly/media.json, but the site doesn't store that file (removed since, or the clone is of another site). Put the file in the folder, or remove its entry from .webly/media.json.${pull}`);
    }
    if (d.reason === 'secret_in_frontend') {
      const where = (d.findings ?? []).map((f) => `${f.path} line ${f.line}: ${f.label} (${f.preview})`).join('; ');
      throw new Error(`Not deployed: files sent to visitors' browsers hold what looks like a secret key: ${where}. ` +
        'Take it out of those files, store it with set_secret (or `webly secret put NAME`) and read it only in server code as env.NAME. If it was ever deployed or shared before, rotate it. ' +
        'Only if the person confirms it is meant to be public, deploy again with --allow-secrets <path,path>.');
    }
    if (d.reason === 'source_commit_stale') throw sourceMoved(ticketGiven);
    if (d.reason === 'ticket_branch_mismatch') throw new Error(`Not deployed: the ticket was issued for another branch than ${onBranch ? `"${onBranch}"` : 'main'}. Call begin_deploy with the same branch you pass to --branch (none for main) and deploy again.`);
    if (d.reason === 'branch_not_found') throw new Error(`Not deployed: the site has no open branch named "${onBranch}". list_branches shows them; create_branch makes one (then a new ticket from begin_deploy).`);
    if (response.status === 401) throw new Error('Not deployed: the ticket is invalid or expired (they last 5 minutes, and only until the site changes). Get a new one with begin_deploy, or run this signed in (`webly login`) without --ticket.');
    if (response.status === 409 && d.expectedHeadVersion !== undefined) throw new Error(ticketGiven ? 'Not deployed: the site changed after this ticket was issued. Get a new ticket with begin_deploy and deploy again.'
      : 'Not deployed: the site changed while this deploy ran, so nothing from it was saved. Run this deploy again.');
    throw new Error(`Not deployed: ${result.message || `request failed (${response.status})`}${d.reason ? ` [${d.reason}]` : ''}`);
  }
  // The base is the last build pulled, so source edits pulled after it look foreign to the server.
  if (result.replaced && sourceCommit && baseVersion !== undefined && await holdsEdits((line ?? await ticketLine(base, deployTicket)).versions, root, target, Number(baseVersion), result.replaced.fromVersion)) delete result.replaced;
  await recordDeploy(deployKey, result.headVersion, root, DEPLOYS_FILE, undefined, sourceCommit);
  await recordBelow(websiteId, root, argument);
  if (sourceCommit) await followDeploy(root, websiteId, onBranch ?? 'main', sourceCommit, { join: true }).catch(() => {}); // the deploy itself is done
  try {
    if (link) console.error(`Webly: linked this folder to ${websiteId} in ${await replaceProjectFile(root, link)}; commit it so every clone deploys to the same site.`);
  } catch (error) { console.error(`Webly: deployed, but could not save the folder's link: ${error.message}`); }
  return deploySummary(result, { websiteId, files: count + media.length, baseVersion, onBranch, ticketGiven, database: form.getAll('files').some((f) => f.name?.startsWith('_webly/server/migrations/')) });
}

export function deploySummary(result, { websiteId, files, baseVersion, onBranch, database, ticketGiven = true }) {
  // Keep useful locations and scan limits, never echo a key preview in CLI output.
  const warnings = result.secretWarnings?.map(({ path, line, kind, label, allowed }) =>
    ({ path, line, kind, label, ...(allowed && { allowed }) }));
  return {
    websiteId, version: result.version, headVersion: result.headVersion, publishedVersion: result.publishedVersion, files, urls: result.urls,
    // Without a base the server can't tell an edit made elsewhere from this folder's own last deploy.
    ...(result.replaced && baseVersion !== undefined && { replaced: { ...result.replaced, note: `This draft replaced version ${result.replaced.fromVersion}, which was made somewhere else. Tell the person; earlier versions are kept, so it can be rolled back.` } }),
    ...(onBranch && { branch: onBranch }),
    ...(warnings?.length && { secretWarnings: warnings }),
    next: (warnings?.length ? 'Review secretWarnings before sharing or publishing. Check unscanned files manually. ' : '') + (onBranch
      ? `This is on branch ${onBranch}: show the person ${result.urls?.branch ?? 'its preview (urls.branch)'}, and ${ticketGiven ? 'call merge_branch' : `merge it (\`webly api POST /websites/${websiteId}/branches/${onBranch}/merge --data '{}'\`)`} once they approve it or if they already asked for the merge; merging is not publishing.`
      : `This is a draft: show the person ${result.urls?.draft ?? 'the draft URL'} and ${ticketGiven ? 'call publish_website' : `publish it (\`webly api POST /websites/${websiteId}/publish --data '{"version":${result.version}}'\`)`} only after they approve it.`)
      + (database ? ` ${onBranch ? 'The branch' : 'The draft'} has its own database: anything saved there (comments, sign-ups) is never copied to the live site. Tell the person before they publish.` : ''),
  };
}

const OAUTH_SCOPES = 'webly:content webly:edit webly:admin offline_access';
// Registered once per API; the loopback port may differ on every login (RFC 8252 §7.3).
const LOOPBACK_REDIRECT = 'http://127.0.0.1/callback';

async function saveLogin(data) {
  await mkdir(dirname(LOGIN_FILE), { recursive: true, mode: 0o700 });
  const temporary = `${LOGIN_FILE}.${randomUUID()}.tmp`;
  await writeFile(temporary, JSON.stringify(data, null, 2) + '\n', { mode: 0o600 });
  await rename(temporary, LOGIN_FILE);
}

async function oauthToken(base, params) {
  const response = await fetch(`${base}/api/auth/oauth2/token`, {
    method: 'POST', redirect: 'error', signal: AbortSignal.timeout(30_000),
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({ ...params, resource: `${base}/v1/mcp` }),
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw Object.assign(new Error(`Sign-in failed: ${body.error_description || body.error || response.status}`), { status: response.status });
  return body;
}

/**
 * Sign in through the browser: OAuth with PKCE and a loopback redirect, the same login, workspace
 * and consent screens an MCP client gets. Only the refresh token is kept; nothing is printed.
 */
async function login(base) {
  console.error(`Webly: opening the browser to sign in to ${new URL(base).host}. The person signs in there, chooses which workspaces this computer may work in (all, or one) and the access level, and clicks Allow. Signing in publishes nothing.`);
  const saved = await readJson(LOGIN_FILE);
  let clientId = saved?.api === base ? saved.clientId : null;
  if (!clientId) {
    const response = await fetch(`${base}/api/auth/oauth2/register`, {
      method: 'POST', redirect: 'error', signal: AbortSignal.timeout(30_000), headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ client_name: 'Webly CLI', application_type: 'native', redirect_uris: [LOOPBACK_REDIRECT], token_endpoint_auth_method: 'none',
        grant_types: ['authorization_code', 'refresh_token'], response_types: ['code'], scope: OAUTH_SCOPES }),
    });
    const body = await response.json().catch(() => ({}));
    if (!response.ok || !body.client_id) throw new Error(`Could not register with Webly (${body.error_description || response.status})`);
    clientId = body.client_id;
  }
  const verifier = randomBytes(32).toString('base64url');
  const state = randomBytes(16).toString('base64url');
  const server = createServer();
  await new Promise((done, fail) => { server.once('error', fail); server.listen(0, '127.0.0.1', done); });
  const origin = `http://127.0.0.1:${server.address().port}`, redirectUri = `${origin}/callback`;
  let elsewhere;
  try {
    const authorize = `${base}/api/auth/oauth2/authorize?${new URLSearchParams({
      client_id: clientId, redirect_uri: redirectUri, response_type: 'code', scope: OAUTH_SCOPES, resource: `${base}/v1/mcp`, state,
      code_challenge: createHash('sha256').update(verifier).digest('base64url'), code_challenge_method: 'S256', prompt: 'consent',
    })}`;
    const code = new Promise((done, fail) => {
      const timer = setTimeout(() => fail(new Error('No sign-in within 5 minutes. Nothing changed: run the same command again for a new link.')), 300_000);
      // The person may finish the sign-in through another command meanwhile (their own terminal, say): that one counts.
      elsewhere = setInterval(async () => {
        const now = await readJson(LOGIN_FILE);
        if (now?.api === base && now.signedInAt && now.signedInAt !== saved?.signedInAt) { clearTimeout(timer); done(null); }
      }, 1000);
      server.on('request', (req, res) => {
        const url = new URL(req.url, redirectUri);
        if (url.pathname === '/') { res.writeHead(302, { Location: authorize, 'Cache-Control': 'no-store', Connection: 'close' }).end(); return; }
        if (url.pathname !== '/callback') { res.writeHead(404).end(); return; }
        const ok = url.searchParams.get('state') === state && url.searchParams.get('code');
        clearTimeout(timer);
        const settled = () => ok ? done(url.searchParams.get('code')) : fail(new Error(`Sign-in did not finish (${url.searchParams.get('error_description') || url.searchParams.get('error') || 'state mismatch'})`));
        // Settled once the page is sent, or the tab is gone: closing the server must not cut it short.
        res.once('close', settled);
        res.writeHead(ok ? 200 : 400, { 'Content-Type': 'text/html; charset=utf-8', Connection: 'close' })
          .end(ok ? '<p>Signed in to Webly. You can close this tab.</p>' : '<p>Sign-in did not finish. Go back to your agent and try again.</p>');
      });
    });
    // Always shown, and first: a browser can fail to open without a word (an agent's sandbox). It leads to the sign-in page
    // while this waits, holds nothing secret and is short enough to click.
    console.error(`Webly: if no browser window opens, the person opens this link on this computer:\n${origin}/`);
    openInBrowser(authorize, { wait: false }).catch(() => console.error('Webly: the browser did not open: give the person the link above.'));
    console.error('Webly: waiting up to 5 minutes for the sign-in to finish…');
    const approved = await code;
    const tokens = approved && await oauthToken(base, { grant_type: 'authorization_code', code: approved, client_id: clientId, redirect_uri: redirectUri, code_verifier: verifier });
    if (tokens) await saveLogin({ api: base, signedInAt: Date.now(), clientId, refreshToken: tokens.refresh_token, accessToken: tokens.access_token, expiresAt: Date.now() + tokens.expires_in * 1000 });
  } finally {
    clearInterval(elsewhere);
    server.close();
    server.closeAllConnections(); // browsers keep a spare connection open, which would hold this command for a minute
  }
  const me = await rest(base, 'GET', '/me');
  if (!me.ok) throw new Error(`Signed in, but Webly did not accept the sign-in (${me.status}${me.body?.message ? `: ${me.body.message}` : ''}). Run the same command again.`);
  return me.body;
}

/** An error that signing in fixes: the command then signs in and starts over (withSignIn). */
const needsSignIn = (message) => Object.assign(new Error(message), { signIn: true });

/** The same, unless this computer has the Webly tools set up: a ticket from them needs nothing of the person. */
async function signInOrTicket(base, message) {
  const mcp = await mcpSetup(undefined, base);
  return mcp.claudeCode.configured || mcp.codex.configured ? new Error(message) : needsSignIn(message);
}

/** Whether a browser opened from here reaches the person: not in CI, over SSH, or on a Linux machine without a screen. */
export function canOpenBrowser(env = process.env, platform = process.platform) {
  if (env.WEBLY_NO_BROWSER || env.CI) return false;
  if (env.WEBLY_OPEN_CMD) return true;
  if (env.SSH_CONNECTION) return false;
  return platform === 'darwin' || platform === 'win32' || Boolean(env.DISPLAY || env.WAYLAND_DISPLAY);
}

/**
 * Run a command; if all it lacks is a sign-in, open the browser for one, wait, and run it again from the start, once.
 * Only while no signed-in request has gone through: after that, starting over could do something twice.
 */
let requested = false;
async function withSignIn(command) {
  try { return await command(); } catch (error) {
    if (!error.signIn || requested || !canOpenBrowser()) throw error;
    console.error(`Webly: this needs a sign-in (${error.message.split('. ')[0].replace(/\.$/, '')}).`);
    await login(apiBase());
    console.error('Webly: signed in. Carrying on with the command.');
    return command();
  }
}

/** One refresh at a time across processes: rotating the same refresh token twice revokes the sign-in. */
async function withLoginLock(fn) {
  const lock = `${LOGIN_FILE}.lock`;
  for (let tries = 0; ; tries++) {
    try { await (await open(lock, 'wx')).close(); break; } catch (error) {
      if (error.code !== 'EEXIST') throw error;
      // ponytail: a lock older than 30 s was left by a crashed process.
      const age = Date.now() - ((await stat(lock).catch(() => null))?.mtimeMs ?? Date.now());
      if (age > 30_000) await unlink(lock).catch(() => {});
      else if (tries > 300) throw new Error('Another webly command is refreshing the sign-in; try again.');
      else await new Promise(done => setTimeout(done, 100));
    }
  }
  try { return await fn(); } finally { await unlink(lock).catch(() => {}); }
}

/**
 * A fresh access token for the saved sign-in. Refreshes (saving the rotated refresh token) when it is
 * due or when `stale` was just refused, under a lock, reusing what another process refreshed meanwhile.
 */
async function accessToken(base, { stale } = {}) {
  const usable = (saved) => saved.accessToken && saved.accessToken !== stale && saved.expiresAt - 60_000 > Date.now();
  const read = async () => {
    const saved = await readJson(LOGIN_FILE);
    if (saved?.api !== base || !saved.refreshToken) throw needsSignIn('Not signed in. Run: webly login');
    return saved;
  };
  const first = await read();
  if (usable(first)) return first.accessToken;
  return withLoginLock(async () => {
    const saved = await read();
    if (usable(saved)) return saved.accessToken;
    const tokens = await oauthToken(base, { grant_type: 'refresh_token', refresh_token: saved.refreshToken, client_id: saved.clientId })
      .catch((error) => {
        // Only Webly refusing it ends the sign-in; a dropped connection, a restart or a rate limit doesn't.
        if (error.status === 400 || error.status === 401) throw needsSignIn('The sign-in expired or was revoked. Run: webly login');
        throw new Error("Couldn't reach Webly to renew the sign-in. You're still signed in: run this again in a minute.");
      });
    await saveLogin({ ...saved, refreshToken: tokens.refresh_token ?? saved.refreshToken, accessToken: tokens.access_token, expiresAt: Date.now() + tokens.expires_in * 1000 });
    return tokens.access_token;
  });
}

/** One /v1 call as the signed-in person; retried once with a refreshed token on 401. */
async function rest(base, method, path, { workspace, body, raw = false } = {}) {
  const call = async (token) => fetch(`${base}/v1${path.replace(/^\/v1(?=\/)/, '')}`, {
    method, redirect: 'error', signal: AbortSignal.timeout(120_000),
    headers: { ...UA, Authorization: `Bearer ${token}`, ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}), ...(workspace ? { 'X-Webly-Workspace': workspace } : {}) },
    body,
  });
  const token = await accessToken(base);
  let response = await call(token);
  if (response.status === 401) response = await call(await accessToken(base, { stale: token }));
  requested ||= response.status !== 401;
  if (raw) return response;
  const text = await response.text();
  let data;
  try { data = text ? JSON.parse(text) : null; } catch { data = { raw: text }; }
  return { ok: response.ok, status: response.status, body: data };
}

// Only rest() contacts the configured API with the user's sign-in. Never forward it to a site URL.
export function mediaDownloaders(base, site, branch, request = rest) {
  return {
    downloadPrivate: (hash) => request(base, 'GET', `/websites/${site}/source-media/${hash}`, { raw: true }),
    async downloadSource(path, sha256) {
      const targets = [...(branch ? [{ branch }] : []), {}, { target: 'published' }];
      for (const target of targets) {
        const query = new URLSearchParams({ path, download: sha256, ...target });
        const response = await request(base, 'GET', `/websites/${site}/source/files/read?${query}`, { raw: true })
          .catch(() => { throw new Error('source API download failed'); });
        // Older APIs ignore the download parameter and send a JSON file descriptor.
        if (response.ok && response.headers.get('content-type') !== 'application/octet-stream') {
          await response.body?.cancel();
          throw new Error('source API did not return file bytes');
        }
        if (response.status !== 404 || target.target === 'published') return response;
        await response.body?.cancel();
      }
    },
  };
}

const apiBase = () => new URL(process.env.WEBLY_API_URL || 'https://api.webly.ai').origin;

async function main() {
  const base = apiBase();
  const url = new URL(base);
  if (url.protocol !== 'https:' && !(url.protocol === 'http:' && ['localhost', '127.0.0.1'].includes(url.hostname))) throw new Error('Use HTTPS (HTTP is allowed only for localhost)');
  const argv = process.argv.slice(2);
  const option = (flag) => {
    const at = argv.indexOf(flag);
    if (at === -1) return undefined;
    const value = argv[at + 1];
    if (!value || value.startsWith('--')) throw new Error(`Missing value for ${flag}`);
    argv.splice(at, 2);
    return value;
  };
  const nameFlag = option('--name'), folderFlag = option('--folder');
  const toggle = (flag) => { const at = argv.indexOf(flag); if (at !== -1) argv.splice(at, 1); return at !== -1; };
  const toFlag = option('--to'), asFlag = option('--as'), ticketFlag = option('--ticket'), messageFlag = option('--message'), bodyFlag = option('--body'), branchFlag = option('--branch'), anonymousFlag = toggle('--anonymous'), forceFlag = toggle('--force'), yesFlag = toggle('--yes'), allowSecretsFlag = option('--allow-secrets'), noSourceFlag = toggle('--no-source'), noMediaFlag = toggle('--no-media'), siteFlag = option('--site');
  const removeFlags = [];
  for (let path; (path = option('--remove')) !== undefined;) removeFlags.push(path);
  const [command, argument, extra] = argv;
  const print = (value) => console.log(typeof value === 'string' ? value : JSON.stringify(value, null, 2));
  if (command === 'help' || argv.includes('--help') || argv.includes('-h')) return print(USAGE);
  const readPending = async () => (await readFile(PENDING_FILE, 'utf8').catch(() => '')).trim() || null;

  if (command === 'pending') {
    if (argument === 'set' && extra) { await mkdir(dirname(PENDING_FILE), { recursive: true, mode: 0o700 }); await writeFile(PENDING_FILE, extra + '\n'); return print(`Pending: ${extra}`); }
    if (argument === 'clear') { await unlink(PENDING_FILE).catch(() => {}); return print('Pending cleared'); }
    throw new Error('Usage: webly.mjs pending set <intent> | clear');
  }

  if (command === 'link') {
    if (!/^ws_[\w-]+$/.test(argument ?? '')) throw new Error('Usage: webly.mjs link <websiteId> [--as <entry>]  (the id from list_websites, e.g. ws_…)');
    const root = await projectRoot('.');
    const entry = asFlag ?? 'default';
    const file = await writeProject(root, entry, { websiteId: argument });
    return print({ linked: argument, entry, file });
  }

  if (command === 'domain-watch') {
    const host = String(argument ?? '').toLowerCase().replace(/^https?:\/\//, '').replace(/\/.*$/, '');
    if (!host) throw new Error('Usage: webly.mjs domain-watch <hostname> [--timeout MIN]');
    const minutes = extra === '--timeout' ? Number(argv[3]) : 120;
    if (!(Number.isFinite(minutes) && minutes > 0) || (extra !== undefined && extra !== '--timeout')) throw new Error('Usage: webly.mjs domain-watch <hostname> [--timeout MIN]  (MIN is a number of minutes above 0)');
    const deadline = Date.now() + minutes * 60_000;
    // ponytail: fixed 30 s poll of one host; the server re-checks Cloudflare on its own every few minutes.
    for (let last = ''; ;) {
      const { stage, detail } = await domainStage(host);
      if (stage + detail !== last) print(`${new Date().toISOString().slice(11, 19)} ${stage}: ${detail}`);
      last = stage + detail;
      if (stage === 'live') return;
      if (Date.now() > deadline) { process.exitCode = 1; return print(`Still at "${stage}" after ${minutes} min. Run domain-watch again, or call verify_domain for the server's view.`); }
      await new Promise(done => setTimeout(done, 30_000));
    }
  }

  if (command === 'login') {
    const me = await login(base);
    const spaces = await rest(base, 'GET', '/workspaces');
    return print({ signedIn: true, workspaces: me.workspaces ?? null, role: me.access?.role ?? null,
      available: (spaces.body?.items ?? []).map(w => ({ slug: w.slug, name: w.name, role: w.role, canUse: w.canUse })) });
  }

  if (command === 'api') {
    const method = String(argument ?? '').toUpperCase();
    if (!/^(GET|POST|PUT|PATCH|DELETE)$/.test(method) || !extra?.startsWith('/')) throw new Error('Usage: webly.mjs api <GET|POST|PUT|PATCH|DELETE> </path> [--workspace W] [--data JSON|@file]');
    const data = option('--data'), workspace = option('--workspace');
    const body = data === undefined ? undefined : data.startsWith('@') ? await readFile(data.slice(1), 'utf8') : data;
    if (body !== undefined) try { JSON.parse(body); } catch { throw new Error('--data must be JSON (or @file with JSON in it)'); }
    const result = await rest(base, method, extra, { workspace, body });
    if (!result.ok) process.exitCode = 1;
    return print(result.ok ? result.body : { status: result.status, ...result.body });
  }

  if (command === 'secret') {
    const sub = argument, name = extra, scope = option('--scope');
    const usage = 'Usage: webly.mjs secret put NAME | list | rm NAME  [--site ws_…] [--scope live|preview|both]  (put reads the value from stdin)';
    if (!['put', 'list', 'rm'].includes(sub) || (sub !== 'list' && !name)) throw new Error(usage);
    if (scope !== undefined && !['live', 'preview', 'both'].includes(scope)) throw new Error(usage);
    const linked = (await readProject(await projectRoot('.')).catch(() => ({ sites: {} }))).sites[toFlag ?? 'default']?.websiteId;
    const site = siteFlag ?? linked;
    if (!/^ws_[\w-]+$/.test(site ?? '')) throw new Error('Which site? Pass --site ws_… (list_websites has the id), or run this in a folder linked with `webly link`.');
    const path = `/websites/${site}/secrets${sub === 'list' ? '' : `/${encodeURIComponent(name)}`}`;
    let result;
    if (sub === 'put') {
      if (process.stdin.isTTY) throw new Error('Pipe the value in, so it never appears in a command or your context: `<command that prints it> | webly secret put NAME`.');
      await accessToken(base); // before stdin, which can be read only once
      const chunks = [];
      for await (const chunk of process.stdin) chunks.push(chunk);
      // A pipe usually ends the value with a newline that isn't part of it.
      const value = Buffer.concat(chunks).toString('utf8').replace(/\r?\n$/, '');
      if (!value) throw new Error('Nothing came in on stdin: the command before the pipe printed no value. Nothing was set.');
      result = await rest(base, 'PUT', path, { body: JSON.stringify({ value, ...(scope && { scope }) }) });
    } else {
      result = await rest(base, sub === 'list' ? 'GET' : 'DELETE', path + (sub === 'rm' && scope ? `?scope=${scope}` : ''));
    }
    if (!result.ok) process.exitCode = 1;
    return print(result.ok ? result.body : { status: result.status, ...result.body });
  }

  if (command === 'pull') {
    // A site's project source, from its git repository (through Webly's git proxy), so any machine can change and rebuild it.
    const linked = (await readProject(await projectRoot('.')).catch(() => ({ sites: {} }))).sites[toFlag ?? 'default']?.websiteId;
    const ticketSite = ticketFlag && ticketClaims(ticketFlag).websiteId;
    const site = /^ws_[\w-]+$/.test(argument ?? '') ? argument : ticketSite ?? linked;
    if (ticketSite && ticketSite !== site) throw new Error(`Not pulled: the ticket is for ${ticketSite}, not ${site}.`);
    if (ticketSite && branchFlag) throw new Error('Not pulled: a ticket is for one branch already. Call begin_deploy with that branch and leave out --branch.');
    const dir = resolve(/^ws_[\w-]+$/.test(argument ?? '') ? extra ?? '.' : argument ?? '.');
    if (!/^ws_[\w-]+$/.test(site ?? '')) throw new Error('Usage: webly.mjs pull [ws_…] [dir] [--branch NAME]  (the site id from list_websites, or run it in a linked folder)');
    if (!hasGit()) throw new Error('webly pull needs git; install it and run this again.');
    // With a ticket: an agent that deploys over MCP and has no sign-in here.
    const byTicket = ticketFlag && ((path) => fetch(`${base}/public/v1/deploys/${path}`, { redirect: 'error', signal: AbortSignal.timeout(120_000), headers: { ...UA, Authorization: `Bearer ${ticketFlag}` } }));
    if (!byTicket && (await readJson(LOGIN_FILE))?.api !== base) throw await signInOrTicket(base, 'Not pulled: this helper is not signed in. With the Webly tools (MCP), call begin_deploy and run this again with --ticket <ticket>: no sign-in needed. Without them, run webly login: it opens the browser for the person and waits.');
    const access = byTicket ? await byTicket('source').then(async (r) => ({ ok: r.ok, status: r.status, body: await r.json().catch(() => null) }))
      : await rest(base, 'GET', `/websites/${site}/git${branchFlag ? `?branch=${encodeURIComponent(branchFlag)}` : ''}`);
    if (!access.ok) { process.exitCode = 1; return print({ status: access.status, ...access.body }); }
    if (access.body.layout !== 'project') throw new Error(`${site} has no project source in its repository yet: it was deployed without one (an older helper, a plain folder, or --no-source). Deploy it once from the project with this helper.`);
    const { token, remote, branch } = access.body;
    let inClone = await stat(join(dir, '.git')).then(() => true, () => false);
    // The folder the project was first deployed from: linked to this site, but never a clone.
    const real = await realpath(dir).catch(() => null);
    if (!inClone && real && site === linked && await projectRoot(real).catch(() => null) === real && !run('git', ['rev-parse', '--show-toplevel'], dir).ok) {
      const commit = await deployedCommit(base, site, branch, real);
      if (commit) {
        await adoptFolder(token, dir, remote, branch, commit);
        inClone = true;
        const changed = run('git', ['status', '--porcelain', '--', '.', ':!.webly/project.json'], dir).output;
        console.error(`Webly: this folder is now a git clone of the site's source, at what it last deployed (${commit.slice(0, 7)}).${changed ? ' Changes made here since are uncommitted, as they were.' : ''}`);
      }
    }
    // A deploy from here that git couldn't follow (a sandbox that blocks .git): follow it now, or the files it sent look like
    // edits of the person's that the site has newer versions of.
    const sent = inClone && real && savedBase(await lastDeploy(branch === 'main' ? site : `${site}@${branch}`), real)?.commit;
    if (sent && isSiteClone(real, site) && !run('git', ['merge-base', '--is-ancestor', sent, 'HEAD'], real).ok) {
      gitWithToken(token, ['-C', real, 'fetch', '-q', remote, branch], { cwd: homedir() });
      await followDeploy(real, site, branch, sent);
    }
    const here = inClone ? [] : await readdir(dir).catch(() => []);
    const pullStart = Date.now();
    const headOf = () => run('git', ['rev-parse', 'HEAD'], dir).output;
    const headBefore = inClone ? headOf() : null;
    // The media list left empty by hand after the last file went: untracked, it would block the pull that brings a new one.
    if (inClone && run('git', ['ls-files', '--others', '--', SOURCE_MEDIA_FILE], dir).output && isDeepStrictEqual(await readJson(join(dir, SOURCE_MEDIA_FILE)), {})) await unlink(join(dir, SOURCE_MEDIA_FILE));
    const previous = inClone && !noMediaFlag && !forceFlag ? await previousMedia(dir) : new Map();
    const r = inClone
      ? await pullAroundLink(dir, () => pullInto(token, dir, remote, branch, site, !!byTicket))
      : here.some((name) => !NOT_A_PROJECT.has(name))
        ? (() => { throw new Error(`Not pulled: ${dir} isn't empty and isn't a clone of the site. Pull into a new folder: webly pull ${site} <folder>`); })()
        : here.length ? cloneInto(token, dir, remote, branch, here) : gitWithToken(token, ['clone', '-q', '--branch', branch, remote, dir]);
    if (r.status !== 0) {
      if (!inClone && here.length) await rm(join(dir, '.git'), { recursive: true, force: true }); // made just now
      throw new Error(`Not pulled: ${r.stderr.trim().split('\n').map((l) => l.trim()).join(' ').slice(-600)}`);
    }
    if (inClone && headOf() !== headBefore) {
      const settings = run('git', ['diff', '-z', '--name-only', headBefore, 'HEAD'], dir).output.split('\0').filter(inAgentFolder);
      if (settings.length) console.error(`Webly: this pull changed agent settings, which can run commands: ${settings.slice(0, 10).map((name) => JSON.stringify(name.slice(0, 200)).replace(/[\p{Cc}\p{Cf}\p{Zl}\p{Zp}]/gu, "?")).join(', ')}${settings.length > 10 ? ', …' : ''}. Show the person before you start an agent here again.`);
    }
    // Keep the token out of the clone's config: the remote is the proxy URL alone.
    const root = await projectRoot(dir);
    await linkText(root, toFlag ?? 'default', site).then((text) => text && replaceProjectFile(root, text)).catch((error) => console.error(`Webly: pulled, but could not save the folder's link: ${error.message}`));
    const deployKey = branch === 'main' ? site : `${site}@${branch}`;
    const mine = savedBase(await lastDeploy(deployKey), root);
    const version = await pulledVersion(base, site, dir, branch, access.body.versions);
    // The last case: the person merged the site's commits by hand, so there was nothing left to bring in.
    if (!inClone || !mine || headOf() !== headBefore || version > mine.version) {
      const before = mine?.pulled ? mine.pulled.before : mine?.version; // two pulls in a row: the build may predate both
      await recordDeploy(deployKey, version, root, DEPLOYS_FILE, inClone ? { at: pullStart, before } : undefined);
    }
    let media;
    if (!noMediaFlag) {
      // The branch's preview first (it serves that line's head), then main's draft and the live site.
      const info = byTicket ? access : await rest(base, 'GET', `/websites/${site}`);
      const line = branchFlag ? await rest(base, 'GET', `/websites/${site}/branches/${encodeURIComponent(branchFlag)}`) : null;
      media = await restoreMedia(dir, [line?.body?.url, info.body?.urls?.draft, info.body?.urls?.published].filter(Boolean), fetch, { force: forceFlag, previous,
        ...(byTicket ? { downloadPrivate: (hash) => byTicket(`source-media/${hash}`) } : mediaDownloaders(base, site, branchFlag)) });
      if (media.failed.length) process.exitCode = 1;
    }
    return print({ websiteId: site, dir, branch, remote, version, commit: headOf(),
      ...(media && (media.restored.length || media.removed.length || media.failed.length) && { media: { restored: media.restored.length, ...(media.removed.length && { removed: media.removed }), alreadyHere: media.present, failed: media.failed } }),
      next: 'Change the project here, then build and deploy it with `webly deploy <build folder>` (signed in, it needs no ticket): the deploy pushes the source and the build together.' + (media?.restored.length || media?.present ? ' Git shows the downloaded media as untracked: that is expected, and the deploy keeps it. Don\'t commit it; to delete a file on purpose, `webly media --remove <path>`.' : '') });
  }

  if (command === 'media') {
    // Media a clone lists in .webly/source-media.json or .webly/media.json instead of holding, fetched back from the site.
    const dir = resolve(argument ?? '.');
    if (removeFlags.length) return print({ dir, removed: await removeMedia(dir, removeFlags), next: 'Take out what still uses it in the code, then deploy: earlier versions of the site keep the file.' });
    const linked = (await readProject(await projectRoot(dir)).catch(() => ({ sites: {} }))).sites[toFlag ?? 'default']?.websiteId;
    const remote = /\/(ws_[\w-]+?)(?:\.git)?\s/.exec(run('git', ['remote', '-v'], dir).output)?.[1]; // a get_git_access clone
    const site = siteFlag ?? linked ?? remote;
    if (!/^ws_[\w-]+$/.test(site ?? '')) throw new Error('Usage: webly.mjs media [dir] [--site ws_…] [--branch NAME] [--force]  (in a linked folder or a clone of the site, or name it)');
    const info = await rest(base, 'GET', `/websites/${site}`);
    if (!info.ok) { process.exitCode = 1; return print({ status: info.status, ...info.body }); }
    const line = branchFlag ? await rest(base, 'GET', `/websites/${site}/branches/${encodeURIComponent(branchFlag)}`) : null;
    const media = await restoreMedia(dir, [line?.body?.url, info.body?.urls?.draft, info.body?.urls?.published].filter(Boolean), fetch, { force: forceFlag, ...mediaDownloaders(base, site, branchFlag) });
    if (media.failed.length) process.exitCode = 1;
    return print({ websiteId: site, dir, restored: media.restored, alreadyHere: media.present, failed: media.failed });
  }

  if (command === 'logout') {
    const saved = await readJson(LOGIN_FILE);
    const revoked = saved?.refreshToken
      ? await fetch(`${saved.api}/api/auth/oauth2/revoke`, { method: 'POST', redirect: 'error', signal: AbortSignal.timeout(15_000), headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams({ token: saved.refreshToken, token_type_hint: 'refresh_token', client_id: saved.clientId }) }).then(r => r.ok, () => false)
      : false;
    await unlink(LOGIN_FILE).catch(() => {});
    if (!saved) return print('Not signed in.');
    if (!revoked) process.exitCode = 1;
    return print(revoked ? 'Signed out; the sign-in was revoked.'
      : 'Signed out on this machine, but Webly could not confirm the revocation. Revoke "Webly CLI" in the dashboard under Settings → Agents & keys.');
  }

  if (command === 'doctor') {
    // The session-start hook allows 10 s; the update check runs alongside the status call.
    const brief = argument === '--brief';
    const updateCheck = skillUpdate();
    const report = { version: VERSION, updatedFrom: await justUpdated(), update: null, api: base, credentialFile: CREDENTIAL_FILE, credential: 'none', site: null, siteError: null, mcp: await mcpSetup(undefined, base), pending: await readPending(),
      signedIn: (await readJson(LOGIN_FILE))?.api === base,
      about: 'signedIn is this helper\'s own browser sign-in; mcp is what config files on this computer show. Webly tools you can call are connected whatever these say, and with them deploy and pull need no sign-in here: pass --ticket from begin_deploy.' };
    let token = null;
    try { token = await savedCredential(base); } catch (error) { report.credential = `unusable: ${error.message}`; }
    if (token) {
      report.credential = 'present';
      const current = await api(base, '/sites/current', token, { timeout: brief ? 4000 : 30_000 }).catch(error => ({ ok: false, status: 0, body: { message: `Webly unreachable: ${error.message}` } }));
      if (current.ok) report.site = current.body;
      else {
        report.siteError = { status: current.status, reason: current.body.details?.reason ?? null, message: current.body.message ?? null };
        if (SPENT.has(report.siteError.reason) && await forgetCredential(token)) report.credential = 'none (spent token removed)';
      }
    }
    // A claim can't be pending without a token to claim with.
    if (report.pending === 'claim' && !report.credential.startsWith('present')) { await unlink(PENDING_FILE).catch(() => {}); report.pending = null; }
    try {
      const root = await projectRoot(process.cwd());
      report.project = { root, file: projectFile(root), sites: (await readProject(root)).sites };
      const links = Object.values(report.project.sites);
      if (links.length && (await Promise.all(links.map((entry) => linkFromAbove(root, '.', entry)))).every(Boolean)) report.project.fromParentFolder = true;
    } catch (error) { report.project = { error: error.message }; }
    report.update = await updateCheck;
    const shim = await ensureShim().catch(() => null);
    report.command = commandFor(shim);
    if (!brief) return print(report);
    const parts = [];
    const links = Object.entries(report.project.sites ?? {});
    if (links.length && report.project.fromParentFolder) parts.push(`the link file ${report.project.file} is in a folder above this one, so it may belong to another project: check it before deploying (deploy asks for --site).`);
    if (links.length) parts.push(`this folder deploys to ${links.map(([entry, s]) => `${s.name ? `"${s.name}" ` : ''}(${s.websiteId}${s.url ? `, ${s.url}` : ''})${entry === 'default' ? '' : ` as "${entry}"`}`).join(', ')}.`);
    if (report.project.error) parts.push(report.project.error);
    if (report.site) {
      const s = report.site;
      parts.push(`anonymous site "${s.name}" is ${s.status}${s.urls.published ? ` at ${s.urls.published}` : ''}. ${s.next?.message ?? ''}`.trim());
    } else if (report.credential === 'present') parts.push(report.siteError?.status === 404 ? 'a token is saved but no site was deployed yet.' : 'an anonymous site is saved on this machine (status unavailable right now).');
    if (report.pending) parts.push(`Unfinished step from an earlier session: ${report.pending}.`);
    if (parts.length) print(`Webly: ${parts.join(' ')} Use the webly skill to continue.`);
    // Hook output reaches the agent, not the person, so say what to pass on.
    if (report.updatedFrom) print(`Webly skill was updated from ${report.updatedFrom} to ${VERSION}. Tell the user in one line.`);
    if (report.update) print(`Webly skill ${report.update.latest} is available (installed ${VERSION}). Tell the user in one line and offer to run: ${report.update.command}`);
    return;
  }

  if (command === 'connect') {
    // Tools registered mid-session aren't callable until a reload; don't block the claim on one.
    const CLAIM_FALLBACK = (hasToken) => hasToken
      ? 'If Webly tools are callable: call create_claim_code, then run `webly claim <code>` (never read the token yourself). If they are not, do not ask for a reload: run `webly claim-link --open` now so the person claims in the browser. MCP loads next session.'
      : 'Webly tools load after /reload-plugins or in the next session.';
    const mcpUrl = `${base}/v1/mcp`;
    const setup = await mcpSetup(undefined, base);
    const hasToken = Boolean(await savedCredential(base).catch(() => null));
    if (hasToken) { await mkdir(dirname(PENDING_FILE), { recursive: true, mode: 0o700 }); await writeFile(PENDING_FILE, 'claim\n'); }
    if (argument === 'claude') {
      if (!setup.claudeCode.configured || setup.claudeCode.via === 'project') {
        const official = base === 'https://api.webly.ai';
        // The plugin reloads mid-session; a plain server entry needs a new session.
        let via = null, log = [];
        if (official) {
          const market = run('claude', ['plugin', 'marketplace', 'add', PLUGIN_MARKETPLACE]);
          if (market.missing) throw new Error('The claude CLI is not on PATH. Run: claude mcp add --scope user --transport http webly ' + mcpUrl);
          // `add` leaves an already-added marketplace at its old clone, which would install a stale plugin.
          log.push(run('claude', ['plugin', 'marketplace', 'update', 'webly']).output);
          const install = run('claude', ['plugin', 'install', 'webly@webly', '--scope', 'user', '-y']);
          log.push(market.output, install.output);
          if (install.ok) {
            via = 'plugin';
            // The plugin ships this skill; a standalone copy (install.sh / npx skills) would load it twice.
            await rm(join(process.env.CLAUDE_CONFIG_DIR || join(homedir(), '.claude'), 'skills', 'webly'), { recursive: true, force: true });
          }
        }
        if (!via) {
          const add = run('claude', ['mcp', 'add', '--scope', 'user', '--transport', 'http', 'webly', mcpUrl]);
          log.push(add.output);
          if (!add.ok && !/already exists/i.test(add.output)) throw new Error(`Could not register the MCP server:\n${log.filter(Boolean).join('\n')}`);
          via = 'user';
        }
        return print({ connected: 'claude-code', via, mcpUrl, pending: hasToken ? 'claim' : null, next: CLAIM_FALLBACK(hasToken) });
      }
      return print({ connected: 'claude-code', via: setup.claudeCode.via, mcpUrl, pending: hasToken ? 'claim' : null, next: 'Already configured. If Webly tools are loaded, use them. ' + CLAIM_FALLBACK(hasToken) });
    }
    if (argument === 'codex') {
      if (!setup.codex.configured) {
        const add = run('codex', ['mcp', 'add', 'webly', '--url', mcpUrl]);
        if (add.missing) throw new Error('The codex CLI is not on PATH. Add to ~/.codex/config.toml:\n[mcp_servers.webly]\nurl = "' + mcpUrl + '"');
        if (!add.ok) throw new Error(`codex mcp add failed:\n${add.output}`);
      }
      return print({ connected: 'codex', mcpUrl, pending: hasToken ? 'claim' : null,
        next: 'Run `codex mcp login webly` in the foreground and keep it running until the person clicks Allow. Tools load in a new session: the person runs `codex resume --last`.' });
    }
    throw new Error('Usage: webly.mjs connect claude|codex');
  }

  if (command === 'forget') {
    const token = await savedCredential(base);
    if (token) {
      const current = await api(base, '/sites/current', token);
      if (current.ok || !SPENT.has(current.body.details?.reason)) {
        throw new Error('Claim completion is not confirmed. The saved token and pending step were kept; finish claiming in the browser or over MCP, then retry.');
      }
      await forgetCredential(token);
    }
    await unlink(PENDING_FILE).catch(() => {});
    return print(token ? 'Saved token removed' : 'No saved token');
  }

  if (command === 'claim') {
    const token = await savedCredential(base);
    if (!token) throw new Error('No website deployed without an account is saved on this computer, so there is nothing to claim.');
    if (!/^wc_[\w.-]+$/.test(argument ?? '')) throw new Error('Usage: webly.mjs claim <code>  (get the code from the create_claim_code MCP tool)');
    const response = await fetch(`${base}/api/anonymous/claim`, {
      method: 'POST', redirect: 'error', signal: AbortSignal.timeout(30_000),
      headers: { ...UA, 'Content-Type': 'application/json' }, body: JSON.stringify({ token, code: argument }),
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) {
      if (SPENT.has(result.details?.reason)) { await forgetCredential(token); await unlink(PENDING_FILE).catch(() => {}); }
      throw new Error(`${result.message || `Claim failed (${response.status})`}${result.details?.reason ? ` [${result.details.reason}]` : ''}`);
    }
    await forgetCredential(token);
    await unlink(PENDING_FILE).catch(() => {});
    return print({ claimed: true, alreadyClaimed: result.alreadyClaimed ?? false, name: result.website?.name, url: result.website?.urls?.published ?? null, claimHeld: result.website?.claimHeld, sharedFiles: result.storage ? true : undefined, dashboardUrl: result.dashboardUrl, billingUrl: result.billingUrl });
  }

  if (!['init', 'deploy', 'replace', 'update', 'status', 'claim-link', 'upload'].includes(command)) throw new Error(USAGE);
  const failedFor = (token) => async (result, fallback) => {
    if (SPENT.has(result.details?.reason) && await forgetCredential(token)) {
      throw new Error(`${result.message || fallback} The saved credential is spent and was removed; the next deploy creates a new one.`);
    }
    const reason = result.details?.reason ? ` [${result.details.reason}]` : '';
    throw new Error(`${result.message || fallback}${reason}`);
  };

  if (['deploy', 'replace', 'update'].includes(command)) {
    if (!argument) throw new Error(`${command} needs a folder, a file or a payload.json`);
    // Which site this folder belongs to is settled before anything is built, created or sent.
    let root = await projectRoot(argument);
    const entryName = toFlag ?? 'default';
    let entry = (await readProject(root)).sites[entryName];
    if (bodyFlag && !messageFlag) throw new Error('--body needs --message (the subject line it goes under).');
    if (siteFlag !== undefined && !/^ws_[\w-]+$/.test(siteFlag)) throw new Error('--site takes a site id (ws_…, from list_websites).');
    const signedIn = (await readJson(LOGIN_FILE))?.api === base;
    if (siteFlag !== undefined && anonymousFlag) throw new Error('--site names a site in an account; --anonymous publishes a throwaway one. Pass one, not both.');
    if (siteFlag !== undefined && ticketFlag === undefined && !signedIn) throw await signInOrTicket(base, '--site needs a sign-in. With the Webly tools (MCP), call begin_deploy and pass --ticket: no sign-in needed. Without them, run webly login (it opens the browser for the person and waits) and deploy again.');
    const ticketSite = ticketFlag && ticketClaims(ticketFlag).websiteId;
    if (siteFlag && ticketSite && siteFlag !== ticketSite) throw new Error(`Not deployed: --site names ${siteFlag}, but the ticket is for ${ticketSite}. Pass the one you mean.`);
    const named = siteFlag ?? ticketSite;
    // Without a sign-in there is no --site to confirm with: running it in the linked folder is the confirmation.
    const confirmed = !signedIn && !named && await realOrResolved(process.cwd()) === root;
    const fromAbove = !!entry && !confirmed && await linkFromAbove(root, argument, entry);
    if (fromAbove && named && named !== entry.websiteId) {
      // Another project's link: leave it alone, and link this folder itself.
      root = await folderOf(argument);
      entry = undefined;
    } else if (fromAbove && !named) {
      throw new Error(`Not deployed: this folder has no .webly/project.json of its own; the link came from ${projectFile(root)}, a folder above it, and points at ${entry.name ? `"${entry.name}" ` : ''}${entry.websiteId}. ` +
        (signedIn
          ? `If that is this project's site, deploy again with --site ${entry.websiteId}; otherwise pass --site with the right site's id, which links this folder to it.`
          : `If that is this project's site, run the same deploy from ${root}. Otherwise give this folder its own package.json first, then deploy it.`));
    }
    if (ticketFlag === undefined && signedIn && !anonymousFlag && (siteFlag || entry)) {
      // Signed in (webly login): ask for the ticket here instead of a begin_deploy round trip and a pasted ticket.
      const websiteId = siteFlag ?? entry.websiteId;
      const issued = await rest(base, 'POST', `/websites/${websiteId}/deploy/tickets`, { body: JSON.stringify(branchFlag ? { branch: branchFlag } : {}) });
      if (issued.ok) {
        return print(await ticketDeploy(base, { command, argument, root, entryName, entry, ticket: issued.body.ticket, ticketGiven: false, force: forceFlag, allowSecrets: allowSecretsFlag, message: [messageFlag, bodyFlag].filter(Boolean).join('\n\n'), branch: branchFlag, yes: yesFlag, source: !noSourceFlag }));
      }
      // A linked site this sign-in can't see may be this machine's anonymous one: that path decides below.
      if (siteFlag || issued.status !== 404) {
        const d = issued.body?.details ?? {};
        throw new Error(`Not deployed: ${issued.body?.message ?? `could not get a deploy ticket (${issued.status})`}${d.reason ? ` [${d.reason}]` : ''}`);
      }
    }
    if (branchFlag !== undefined && ticketFlag === undefined) throw signedIn ? new Error(entry ? `--branch is for sites in an account, and this sign-in can't see ${entry.websiteId}, the site this folder is linked to.` : '--branch is for a site in an account: add --site ws_… (this folder isn\'t linked to one).') : await signInOrTicket(base, '--branch is for sites in an account. With the Webly tools (MCP), call begin_deploy with the branch and deploy with its --ticket: no sign-in needed. Without them, run webly login (it opens the browser for the person and waits) and deploy again, with --site ws_… if this folder isn\'t linked.');
    if (ticketFlag !== undefined) {
      if (anonymousFlag) throw new Error('--ticket deploys to the signed-in site the ticket names; --anonymous makes a throwaway anonymous one. Pass one, not both.');
      return print(await ticketDeploy(base, { command, argument, root, entryName, entry, ticket: ticketFlag, force: forceFlag, allowSecrets: allowSecretsFlag, message: [messageFlag, bodyFlag].filter(Boolean).join('\n\n'), branch: branchFlag, yes: yesFlag, source: !noSourceFlag }));
    }
    const setup = await mcpSetup(undefined, base);
    // Signed in with `webly login` counts too: its sites belong in the account, not in a new anonymous one.
    const connected = signedIn || setup.claudeCode.configured || setup.codex.configured;
    let token = await savedCredential(base);
    let site = null;
    if (token) {
      const found = await api(base, '/sites/current', token);
      // `current` is the shared files when there's no website yet; those never stand in for one.
      if (found.ok) site = found.body.kind === 'storage' ? null : found.body;
      else if (SPENT.has(found.body.details?.reason)) { if (await forgetCredential(token)) token = null; }
      // 404 is "no website yet"; anything else says nothing about which site this is.
      else if (found.status !== 404) throw new Error(`Not deployed: could not read this machine's anonymous site (${found.status}${found.body.message ? `: ${found.body.message}` : ''}). Try again.`);
    }
    const as = entryName === 'default' ? '' : ` as "${entryName}"`;
    if (entry && entry.websiteId !== site?.id) {
      throw (connected ? (m) => new Error(m) : needsSignIn)(`Not deployed: this folder is linked${as} to the Webly site ${entry.name ? `"${entry.name}" ` : ''}(${entry.websiteId}${entry.url ? `, ${entry.url}` : ''}) in ${projectFile(root)}, ` +
        'and it is not the anonymous site saved on this machine: it was claimed into an account, or the link came from someone else. ' +
        (connected
          ? `Update it over MCP: call begin_deploy with websiteId ${entry.websiteId}, then run \`webly deploy ${argument}${entryName === 'default' ? '' : ` --to ${entryName}`} --ticket <ticket>\` with the ticket it returns ` +
            '(a draft; publish_website after the person approves). Never put an API key in a command or bundle contents in deploy_files. ' +
            'If begin_deploy returns 404, the site is not in this account (a fork, another account, or deleted): ask the person whether to make a new site, then `webly link` it.'
          : 'Sign in to update it: run `webly login` (it opens the browser for the person and waits) and deploy again. If the person has no access to it, ask whether to make a new site, then `webly link` it.'));
    }
    if (!entry && connected && !anonymousFlag) {
      throw new Error(`Not deployed: this folder isn't linked to a Webly site yet (${projectFile(root)}), and this machine is connected to a Webly account, so nothing was published anonymously. ` +
        `If the Webly MCP tools are loaded, call list_websites: if one of them is this project, run \`webly link <websiteId>${entryName === 'default' ? '' : ` --as ${entryName}`}\` and deploy again; otherwise create_website (kind "static") and link that. ` +
        (signedIn ? `Signed in, \`webly deploy ${argument} --site <websiteId>\` deploys to that site and links this folder. ` : '') +
        'If the tools are not loaded, ask the person to start a new session (or run /reload-plugins). ' +
        (site ? `This machine also has an unclaimed anonymous site "${site.name}" (${site.urls?.published ?? site.id}); claim it only if the person wants that one. ` : '') +
        (site ? `For a throwaway anonymous site anyway, \`webly replace ${argument} --anonymous\` discards that one for a new URL; it takes that site offline, so only with the person's explicit OK.` : 'For a throwaway anonymous site anyway, rerun with --anonymous.'));
    }
    if (!entry && anonymousFlag && site && command !== 'replace') {
      throw new Error(`Not deployed: this machine's one anonymous site is "${site.name}" (${site.urls?.published ?? site.id}), and --anonymous would replace its files. ` +
        `Claim it first if the person wants to keep it. \`webly replace ${argument} --anonymous\` discards it for a new URL and takes it offline: tell the person that and run it only with their explicit OK.`);
    }
    if (!entry && entryName !== 'default') {
      throw new Error(`Not deployed: no site is linked as "${entryName}", and a computer without an account has a single anonymous site. Sign in to Webly for more sites, then \`webly link <websiteId> --as ${entryName}\`.`);
    }
    if (command === 'replace') site = null;
    else if (!site && command === 'update') throw new Error('No site to update');
    // Edits made elsewhere don't block a deploy (every version is kept, so it can be rolled back); the result says what it replaced.
    const last = site ? await lastDeploy(site.id) : null;
    const replaced = last && site.headVersion > last.version
      ? { fromVersion: last.version, toVersion: site.headVersion, note: `"${site.name}" was changed somewhere else after this computer last deployed it (version ${last.version}, then ${site.headVersion}); this deploy replaced those changes. Tell the person: earlier versions are kept, so it can be rolled back.` }
      : undefined;

    const target = await stat(argument).then(i => i.isDirectory(), () => false) ? await buildIfProject(argument, run, { yes: yesFlag }) : argument;
    const body = await payloadFrom(target, nameFlag, root);
    const SENDING = 'sending and checking the files';
    let response;
    if (site) {
      // One live site per token: publishing again updates it in place and keeps its URL.
      const { kind, ...rest } = body;
      response = await waiting(SENDING, api(base, `/sites/${encodeURIComponent(site.id)}`, token, { method: 'PUT', body: JSON.stringify({ ...rest, expectedHeadVersion: site.headVersion }) }));
    } else {
      // Only creation takes the name; updates keep whatever the site is already called.
      const named = typeof body.name === 'string' ? body.name.trim() : '';
      if (!nameFlag && (!named || isGenericName(named))) {
        throw new Error(`Not deployed: the site would be ${named ? `named "${named}", which says nothing about it` : 'unnamed'}. Ask the person what this project is called. ` +
          'Make clear it is only the name shown in their Webly dashboard and on the claim page, not the web address: the URL is assigned automatically (https://anon-….webly.site). ' +
          `Then rerun: webly ${command} ${argument} --name "<their answer>"`);
      }
      token ??= await localCredential(base);
      response = await waiting(SENDING, api(base, '/sites', token, { method: 'POST', body: JSON.stringify(command === 'replace' ? { ...body, replace: true } : body) }));
    }
    if (!response.ok) await failedFor(token)(response.body, `Request failed (${response.status})`);
    const result = await settle(base, token, response.body);
    await recordDeploy(result.id, result.headVersion, root);
    await recordBelow(result.id, root, argument);
    try {
      const file = await writeProject(root, entryName, { websiteId: result.id, name: result.name, url: result.urls?.published ?? result.urls?.draft ?? undefined });
      if (entry?.websiteId !== result.id) console.error(`Webly: linked this folder to "${result.name}" in ${file}; commit it so every clone deploys to the same site.`);
    } catch (error) { console.error(`Webly: deployed, but could not save the folder's link: ${error.message}`); }
    return print(replaced ? { ...result, replaced } : result);
  }

  const token = await localCredential(base);
  if (command === 'init') return print(`Credential saved to ${CREDENTIAL_FILE}`);
  const failed = failedFor(token);

  if (command === 'claim-link') {
    const current = await api(base, '/sites/current', token);
    if (!current.ok) await failed(current.body, 'Could not find a claimable site');
    // The token rides in the fragment, which browsers never send to a server. Printing it is an explicit choice.
    const link = `${current.body.claimPage}#token=${encodeURIComponent(token)}`;
    if (argument === '--open') { await openInBrowser(link); return print(`Opened the claim page in the browser for "${current.body.name}". Finish sign-in and click Claim website; opening this page does not complete the claim.`); }
    return print(link);
  }

  if (command === 'status') {
    const current = await api(base, '/sites/current', token);
    if (!current.ok) await failed(current.body, `Request failed (${current.status})`);
    return print(current.body);
  }

  return print(await uploadFiles(base, token, argv.slice(1), { folder: folderFlag, name: nameFlag, failed }));
}

const MIME = { pdf: 'application/pdf', png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', gif: 'image/gif', webp: 'image/webp', avif: 'image/avif', svg: 'image/svg+xml',
  mp4: 'video/mp4', webm: 'video/webm', mov: 'video/quicktime', mp3: 'audio/mpeg', m4a: 'audio/mp4', wav: 'audio/wav', ogg: 'audio/ogg', txt: 'text/plain', md: 'text/markdown',
  csv: 'text/csv', json: 'application/json', zip: 'application/zip', html: 'text/html' };

/**
 * Files named on the command line; folders contribute every file, hidden ones included (only
 * macOS's .DS_Store is left out), and keep their structure: `upload ./test` names them
 * "src/main.cpp", and with several arguments a folder's files go under its own name.
 */
async function filesFrom(paths) {
  const out = [];
  const lone = paths.length === 1 && (await stat(paths[0])).isDirectory();
  let root; // the named path itself may be a link; a link inside it must not lead out of it
  async function add(path, name) {
    const real = await realpath(path);
    if (real !== root && !real.startsWith(root.endsWith(sep) ? root : root + sep)) { console.error(`Webly: left out ${path}: it links to a file outside the folder.`); return; }
    const info = await stat(path);
    if (info.isDirectory()) { for (const entry of await readdir(path)) if (entry !== '.DS_Store' && entry !== '.webly') await add(join(path, entry), name ? `${name}/${entry}` : entry); }
    else if (info.isFile()) out.push({ path, name: name || basename(path), byteSize: info.size, mimeType: MIME[extname(path).slice(1).toLowerCase()] ?? 'application/octet-stream' });
  }
  for (const p of paths) { root = await realpath(p); await add(p, lone ? '' : basename(resolve(p))); }
  return out;
}

/**
 * Anonymous file sharing: a storage site on this machine's credential (created on first use),
 * one batch per run into its own folder. Bytes go straight to storage with the presigned PUTs.
 */
async function uploadFiles(base, token, paths, { folder, name, failed }) {
  if (!paths.length) throw new Error('Usage: webly.mjs upload <file|dir>... [--folder name] [--name "Shared files"]');
  let files = await filesFrom(paths);
  if (!files.length) throw new Error('No files found to upload');
  // A big folder goes up as one zip the server serves from inside: one upload instead of thousands.
  const archived = files.length > ARCHIVE_OVER ? files.length : 0;
  if (archived) files = [await zipToTemp(files, `${basename(resolve(paths[0]))}.zip`)];
  const results = [];
  const errors = [];
  let first;
  try {
    // Shared files sit beside the website. Once their 24 hours are over, a new storage site starts another 24.
    const current = await api(base, '/sites/storage', token);
    if (!current.ok && current.status !== 404) await failed(current.body, `Could not read the shared files (${current.status})`);
    let site = current.ok && current.body.status !== 'offline' ? current.body : null;
    if (!site) {
      const created = await api(base, '/sites', token, { method: 'POST', body: JSON.stringify({ name: name || 'Shared files', kind: 'storage' }) });
      if (!created.ok) await failed(created.body, `Could not create the storage site (${created.status})`);
      site = created.body;
    }
    // A batch holds up to 1000 files; a bigger folder goes up in several, all into the same folder.
    for (let i = 0; i < files.length; i += 1000) {
      const chunk = files.slice(i, i + 1000);
      const out = await uploadBatch(base, token, site, first?.folder ?? folder, chunk, errors, failed);
      first ??= out.begun;
      results.push(...out.files);
    }
  } finally {
    // The temp zip can be hundreds of MiB: never leave it behind, even when the upload fails.
    if (archived) await rm(files[0].path, { force: true });
  }
  if (archived && results[0]?.ok) return {
    folderUrl: first.folderUrl, zipUrl: first.zipUrl, expiresAt: first.expiresAt,
    archive: { files: archived, note: `Over ${ARCHIVE_OVER} files, so they went up as one zip: the folder link, its subfolders and every file's link work as usual (read-only), and Download all is the zip.` },
    next: 'These links stop working after 24 hours. To keep the files, claim them into a free account (1 GB): webly.mjs claim-link --open, or create_claim_code over MCP then webly.mjs claim <code>.',
  };
  return {
    folderUrl: first.folderUrl, zipUrl: first.zipUrl, expiresAt: first.expiresAt,
    // name is the path inside the folder ("sub/c.txt"), so the structure shows.
    files: results.map((f) => f.ok ? { name: f.path ? f.path.split('/').slice(2).join('/') : f.name, url: f.url, size: f.size } : { id: f.id, error: f.error }),
    ...(errors.length ? { errors } : {}),
    next: 'These links stop working after 24 hours. To keep the files, claim them into a free account (1 GB): webly.mjs claim-link --open, or create_claim_code over MCP then webly.mjs claim <code>.',
  };
}

/** Folders with more files than this upload as one archive zip. */
const ARCHIVE_OVER = 500;

const CRC_TABLE = Array.from({ length: 256 }, (_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
function crc32(buf) {
  let c = 0xffffffff;
  for (const b of buf) c = CRC_TABLE[(c ^ b) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

/**
 * Writes the files into a store-only zip in the temp folder, one file in memory at a time. Names are
 * the files' paths inside the folder, so the server serves the same structure. Plain zip, not ZIP64:
 * at most 65,535 files and 4 GB, well above the anonymous allowance.
 */
async function zipToTemp(files, name) {
  if (files.length > 0xffff) throw new Error(`${files.length} files; one archive holds at most 65535`);
  const path = join(tmpdir(), `webly-${randomUUID()}.zip`);
  const out = await open(path, 'w');
  const central = [];
  let offset = 0;
  try {
    for (const f of files) {
      const data = await readFile(f.path);
      const fileName = Buffer.from(f.name);
      const header = (size) => Buffer.alloc(size);
      const crc = crc32(data);
      const local = header(30);
      local.writeUInt32LE(0x04034b50, 0); local.writeUInt16LE(20, 4); local.writeUInt16LE(0x800, 6);
      local.writeUInt32LE(crc, 14); local.writeUInt32LE(data.length, 18); local.writeUInt32LE(data.length, 22); local.writeUInt16LE(fileName.length, 26);
      const cd = header(46);
      cd.writeUInt32LE(0x02014b50, 0); cd.writeUInt16LE(20, 4); cd.writeUInt16LE(20, 6); cd.writeUInt16LE(0x800, 8);
      cd.writeUInt32LE(crc, 16); cd.writeUInt32LE(data.length, 20); cd.writeUInt32LE(data.length, 24); cd.writeUInt16LE(fileName.length, 28); cd.writeUInt32LE(offset, 42);
      if (offset + 30 + fileName.length + data.length > 0xffffffff) throw new Error('The folder is over 4 GB; share it in parts');
      await out.write(Buffer.concat([local, fileName, data]));
      central.push(cd, fileName);
      offset += 30 + fileName.length + data.length;
    }
    const cdBytes = Buffer.concat(central);
    const end = Buffer.alloc(22);
    end.writeUInt32LE(0x06054b50, 0); end.writeUInt16LE(files.length, 8); end.writeUInt16LE(files.length, 10);
    end.writeUInt32LE(cdBytes.length, 12); end.writeUInt32LE(offset, 16);
    await out.write(Buffer.concat([cdBytes, end]));
  } finally { await out.close(); }
  return { path, name, byteSize: (await stat(path)).size, mimeType: 'application/zip', archive: true };
}

/**
 * Finalize, asking again while files are still being moved into place (`finalizing: true`) or the
 * call times out or the server is briefly unavailable: finalize is idempotent, and a big batch's
 * copies can take minutes.
 */
async function finalizeAll(base, token, site, ids) {
  const deadline = Date.now() + 10 * 60_000;
  const ready = new Map();
  for (let pending = ids; ;) {
    const r = await api(base, `/sites/${encodeURIComponent(site.id)}/objects/finalize`, token, { method: 'POST', body: JSON.stringify({ ids: pending }), timeout: 5 * 60_000 })
      .catch(() => ({ ok: false, status: 0, body: {} }));
    if (!r.ok && r.status !== 0 && r.status < 500) return r;
    if (r.ok) {
      for (const f of r.body.files) if (!f.finalizing) ready.set(f.id, f);
      pending = r.body.files.filter((f) => f.finalizing).map((f) => f.id);
    }
    if (!pending.length || Date.now() > deadline) {
      if (!r.ok && !ready.size) return r;
      return { ok: true, status: 200, body: { files: ids.map((id) => ready.get(id) ?? { id, ok: false, finalizing: true, error: 'Still finalizing: it will be ready shortly' }) } };
    }
    await new Promise((res) => setTimeout(res, 3000));
  }
}

/** Begin, PUT and finalize one batch of up to 1000 files; what doesn't finish is cancelled. */
async function uploadBatch(base, token, site, folder, files, errors, failed) {
  const begun = await api(base, `/sites/${encodeURIComponent(site.id)}/objects/uploads`, token, { method: 'POST', body: JSON.stringify({ folder, files: files.map(({ name, byteSize, mimeType, archive }) => ({ name, byteSize, mimeType, archive })) }) });
  if (!begun.ok) await failed(begun.body, `Upload refused (${begun.status})`);
  // One PUT per small file, one per 100 MiB part of a larger one (a part is a byte range of the file).
  const queue = [];
  begun.body.files.forEach((f, i) => {
    if (f.upload) queue.push({ name: f.name, url: f.upload.url, headers: { ...f.upload.headers }, path: files[i].path });
    for (const p of f.parts ?? []) queue.push({ name: `${f.name} part ${p.partNumber}`, url: p.url, headers: {}, path: files[i].path, start: (p.partNumber - 1) * f.partSize, size: p.size });
  });
  const bytesOf = async (job) => {
    if (job.start === undefined) return readFile(job.path);
    const handle = await open(job.path, 'r');
    try { const buf = Buffer.alloc(job.size); await handle.read(buf, 0, job.size, job.start); return buf; } finally { await handle.close(); }
  };
  // Two at a time, each retried: large uploads get reset now and then, and a presigned URL can be re-sent.
  await Promise.all(Array.from({ length: 2 }, async () => {
    for (let job = queue.shift(); job; job = queue.shift()) {
      // Local servers without presigning take the PUT themselves and want this credential.
      if (job.url.startsWith(base)) job.headers.Authorization = `Bearer ${token}`;
      delete job.headers['Content-Length'];
      const body = await bytesOf(job);
      let response;
      for (let attempt = 1; attempt <= 6; attempt++) {
        response = await fetch(job.url, { method: 'PUT', headers: job.headers, body, signal: AbortSignal.timeout(15 * 60_000) }).catch((e) => ({ ok: false, status: e.message }));
        if (response.ok || (response.status >= 400 && response.status < 500)) break;
        await new Promise((r) => setTimeout(r, 1000 * 2 ** (attempt - 1)));
      }
      if (!response.ok) errors.push(`${job.name}: upload failed (${response.status})`);
    }
  }));
  const finalized = await finalizeAll(base, token, site, begun.body.files.map((f) => f.id));
  // Cancel what didn't finish, so a retry isn't blocked by the abandoned upload. A file still
  // finalizing is about to be ready: cancelling it would throw away a finished upload.
  const done = new Set(finalized.ok ? finalized.body.files.filter((f) => f.ok || f.finalizing).map((f) => f.id) : []);
  for (const f of begun.body.files) if (!done.has(f.id)) await api(base, `/sites/${encodeURIComponent(site.id)}/objects/${encodeURIComponent(f.id)}`, token, { method: 'DELETE' }).catch(() => {});
  if (!finalized.ok) await failed(finalized.body, `Finalize failed (${finalized.status})`);
  return { begun: begun.body, files: finalized.body.files };
}

if (process.argv[1] && import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href) {
  // doctor --brief runs as a session-start hook: it must never break a session.
  const brief = process.argv[2] === 'doctor' && process.argv[3] === '--brief';
  withSignIn(main).catch(error => { if (!brief) { console.error(error.message); process.exitCode = 1; } });
}
