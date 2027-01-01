#!/usr/bin/env node
// shipkey-agent: what a coding agent needs from a shipkey deployment (https://github.com/chekusu/shipkey), with no
// dependencies. It asks the deployment's issuer for a grant, hands the owner the approval link (as a link that opens
// the shipkey app on their phone, and as a QR code), collects the grant once they approved it with a passkey, and
// points SDKs at the gateway with the short-lived gateway token.
//
//   setup --issuer <url> [--gateway <url>] [--provisioner <url>] [--env <name>] [--profile <name>] [--app-url <url>]
//   request [--why <text>] [--note <text>] [--enroll-code <code>] [--capabilities <a,b>] [--open]
//                                                                ask for a grant; prints the check code and the link
//   wait [<approval link> | <deploy or pool change id> | <capability>] [--timeout <seconds>]
//                                                                until the owner decided (default: the grant request);
//                                                                run in the background, its end tells the agent
//   ensure [--wait <seconds>] [--why <text>]                     a live grant: reuse, renew, collect or ask
//   why <text>                                                   say why this environment asks (also for what waits)
//   need <capability> --why <text> [--wait <seconds>]            a capability, approved for this environment
//        [--title <text>] [--max-usd <n> [--estimate-usd <n>] [--services <a,b>]]   the task, and what it will spend where
//   status                                                       the deployment, the grant, what waits
//   gateway [check]                                              the gateway's base URLs for this grant
//   env [--export] [--format shell|dotenv|json] [--write <file>] [--service <name>]
//   exec [--service <name>] [--cap <capability>] -- <command>    run a command with the gateway variables set
//   link <link, check code, approval id or text> [--open]        any approval link, checked and normalised
//   deploy <link or id> [--wait <seconds>]                       a deploy approval's state
//   app [--open]                                                 how the owner gets the shipkey app
//   pair [--open]                                                the link that pairs the app with the issuer
//   forget                                                       drop the local grant and request
//   pool list | add | set | remove | status | wait               the deployment's key pools, changed with the owner's passkey
//   cloud-setup [--platform claude|codex|cursor|copilot|generic] [--ref <commit>]
//                                                                what to put in a cloud environment's setup
//
// Everywhere: --json for a machine-readable answer, --no-qr, --qr-svg <file>, --invert (QR for a light background).
//
// Nothing here knows a deployment: the issuer is whatever `setup` (or SHIPKEY_ISSUER) names. Tokens are kept in
// $SHIPKEY_AGENT_HOME (default ~/.shipkey/agent), readable by the user only, and are printed by `env --export` alone.
import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import process from "node:process";
import { fileURLToPath } from "node:url";
import { qrSvg, qrText } from "./qr.mjs";

export const VERSION = "0.5.3";
const APP_SOURCE = "https://github.com/chekusu/shipkey-ios";
const DOCS = "https://github.com/chekusu/shipkey/blob/main/docs/gateway.md";
const PLUGIN_REPO = "chekusu/shipkey-agent-plugin";
const SCRIPT_DIR = "plugins/shipkey/skills/shipkey";

// How each gateway route is used by its SDKs: the base URL variable, the path under the route, the key variable.
// The routes a deployment serves and the ones a grant may call are its own; these are only the names.
export const PROVIDERS = {
  openai: { key: "OPENAI_API_KEY", base: "OPENAI_BASE_URL", path: "/v1" },
  xai: { key: "XAI_API_KEY", base: "XAI_BASE_URL", path: "/v1" },
  deepseek: { key: "DEEPSEEK_API_KEY", base: "DEEPSEEK_BASE_URL", path: "" },
  openrouter: { key: "OPENROUTER_API_KEY", base: "OPENROUTER_BASE_URL", path: "/v1" },
  gemini: { key: "GEMINI_API_KEY", base: "GOOGLE_GEMINI_BASE_URL", path: "" },
  elevenlabs: { key: "ELEVENLABS_API_KEY", base: "ELEVENLABS_BASE_URL", path: "" },
  ark: { key: "ARK_API_KEY", base: "ARK_BASE_URL", path: "/api/v3" },
  fish: { key: "FISH_AUDIO_KEY", base: "FISH_AUDIO_BASE_URL", path: "" },
  anthropic: { key: "ANTHROPIC_API_KEY", base: "ANTHROPIC_BASE_URL", path: "" },
  fal: { key: "FAL_KEY", base: "FAL_RUN_URL", path: "" },
  "fal-queue": { key: "FAL_KEY", base: "FAL_QUEUE_URL", path: "" },
  "fal-rest": { key: "FAL_KEY", base: "FAL_REST_URL", path: "" },
  runpod: { key: "RUNPOD_KEY", base: "RUNPOD_ENDPOINT_BASE_URL", path: "/v2" },
  "runpod-rest": { key: "RUNPOD_KEY", base: "RUNPOD_REST_BASE_URL", path: "" },
  "runpod-graphql": { key: "RUNPOD_KEY", base: "RUNPOD_API_BASE_URL", path: "" },
  // App Store Connect: the gateway signs the JWT Apple asks for, so the token goes in as the bearer.
  asc: { key: "ASC_PRIVATE_KEY", base: "ASC_BASE_URL", path: "" },
  browseruse: { key: "BROWSERUSE_API_KEY", base: "BROWSERUSE_BASE_URL", path: "" }
};

export class Failure extends Error {
  constructor(code, message, exit = 1) {
    super(message);
    this.code = code;
    this.exit = exit;
  }
}

// ---------------------------------------------------------------------------------------------------------------
// Links. The same rules as the app (shipkey-ios, Kit/Sources/ShipkeyKit/ApprovalLink.swift):
//
//   https://<host><base>#<CODE>          a grant request, by its check code (also <base>/#<CODE>)
//   https://<host><base>/deploy#<ID>     a deploy approval
//   https://<host><base>/pair            pairing a device with the issuer (no fragment)
//
// A link is never trusted beyond where it points: what is approved is read from the issuer itself.

const LOOPBACK = /^(localhost|127\.0\.0\.1|\[::1\])(:\d{1,5})?$/;

/** A check code as people type it: eight letters and digits, with or without the dash in the middle. */
export function checkCode(text) {
  const code = String(text ?? "").trim().toUpperCase();
  return /^[A-Z0-9]{4}-?[A-Z0-9]{4}$/.test(code) ? code : null;
}

export function parseLink(text, { loopback = false } = {}) {
  const trimmed = String(text ?? "").trim();
  if (!trimmed || trimmed.length > 2048) return null;
  const match = /^(https?):\/\/([^/?#]*)([^?#]*)(\?[^#]*)?(?:#(.*))?$/i.exec(trimmed);
  if (!match || match[4] !== undefined) return null;
  const scheme = match[1].toLowerCase();
  const host = match[2].toLowerCase();
  if (!/^[a-z0-9]([a-z0-9.-]*[a-z0-9])?(:\d{1,5})?$/.test(host) && !LOOPBACK.test(host)) return null;
  if (scheme !== "https" && !(loopback && LOOPBACK.test(host))) return null;
  let fragment;
  try { fragment = decodeURIComponent(match[5] ?? ""); } catch { return null; }
  let base = match[3];
  while (base.endsWith("/")) base = base.slice(0, -1);
  if (!/^(\/[A-Za-z0-9._~-]+)*$/.test(base) || base.split("/").some((part) => part === "." || part === "..")) return null;

  let kind;
  let value;
  if (base.endsWith("/deploy")) {
    if (!/^ca-[0-9a-f]{24}$/.test(fragment)) return null;
    [kind, value, base] = ["deploy", fragment, base.slice(0, -"/deploy".length)];
  } else if (base.endsWith("/pair")) {
    // The pairing page's fragment is for the page itself, never part of the link.
    [kind, value, base] = ["pair", null, base.slice(0, -"/pair".length)];
  } else {
    value = checkCode(fragment);
    if (!value) return null;
    kind = "grant";
  }
  const origin = `${scheme}://${host}`;
  const api = origin + base;
  return { kind, value, origin, api, host: host.replace(/:\d+$/, ""), url: linkFor(api, kind, value) };
}

/** The link for a request of the issuer at `api` (origin + base path). */
export function linkFor(api, kind, value) {
  const base = String(api).replace(/\/+$/, "");
  const bare = /^https?:\/\/[^/]+$/.test(base);
  if (kind === "deploy") return `${base}/deploy#${value}`;
  if (kind === "pair") return `${base}/pair`;
  return `${base}${bare ? "/" : ""}#${value}`;
}

/** The first approval link in any text: a CI log line, an email, a chat message. */
export function findLink(text, options) {
  for (const candidate of String(text ?? "").match(/https?:\/\/[^\s"'<>`]+/gi) ?? []) {
    for (let end = candidate.length; end > 0; end--) {
      if (!/[A-Za-z0-9]/.test(candidate[end - 1])) continue;   // drop trailing punctuation: ")", ".", ","
      const link = parseLink(candidate.slice(0, end), options);
      if (link) return link;
      break;
    }
  }
  return null;
}

// The gateway an issuer names in shipkey.json (a node: <origin>/gateway), taken only on the issuer's own origin.
function gatewayOf(value, origin) {
  if (typeof value !== "string") return null;
  try {
    const url = baseUrl(value, "the issuer's gateway");
    return new URL(url).origin === origin ? url : null;
  } catch {
    return null;
  }
}

/** An https URL without query, fragment or credentials (http only for this machine itself), without a trailing slash. */
export function baseUrl(text, what = "URL") {
  let url;
  try { url = new URL(String(text ?? "").trim()); } catch { throw new Failure("invalid_url", `${what}: not a URL`); }
  const local = LOOPBACK.test(url.host);
  if (url.protocol !== "https:" && !(url.protocol === "http:" && local)) throw new Failure("invalid_url", `${what}: must be https`);
  if (url.username || url.password || url.search || url.hash) throw new Failure("invalid_url", `${what}: no credentials, query or fragment`);
  return url.origin + url.pathname.replace(/\/+$/, "");
}

// ---------------------------------------------------------------------------------------------------------------
// State

const home = () => process.env.SHIPKEY_AGENT_HOME || path.join(os.homedir(), ".shipkey", "agent");
const file = (name) => path.join(home(), name);

function read(name) {
  try { return JSON.parse(fs.readFileSync(file(name), "utf8")); } catch { return null; }
}

function write(name, value) {
  fs.mkdirSync(home(), { recursive: true, mode: 0o700 });
  const target = file(name);
  fs.mkdirSync(path.dirname(target), { recursive: true, mode: 0o700 });
  const temp = `${target}.${process.pid}`;
  fs.writeFileSync(temp, `${JSON.stringify(value, null, 2)}\n`, { mode: 0o600 });
  fs.renameSync(temp, target);
}

function remove(name) {
  fs.rmSync(file(name), { force: true });
}

function envName() {
  const host = os.hostname().toLowerCase().replace(/[^a-z0-9-]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40);
  return `agent-${host || "machine"}`;
}

/** The deployment this agent uses: SHIPKEY_* variables over what `setup` saved. */
function config({ required = true } = {}) {
  const saved = read("config.json") ?? {};
  const named = process.env.SHIPKEY_ISSUER ? baseUrl(process.env.SHIPKEY_ISSUER, "SHIPKEY_ISSUER") : null;
  // What `setup` learned belongs to the issuer it asked; another issuer named by the environment starts clean. The
  // address the person gave `setup` is the same issuer as the API it found there.
  const same = !named || named === saved.issuer || (Boolean(saved.given) && named === saved.given);
  const issuer = named ? (same && saved.issuer ? saved.issuer : named) : saved.issuer;
  if (!issuer && required) {
    throw new Failure("not_set_up", "No shipkey deployment is set up. Ask the person for their issuer's address and run: setup --issuer https://<their issuer>");
  }
  return {
    issuer,
    name: same ? saved.name ?? null : null,
    rpId: same ? saved.rpId ?? null : null,
    apps: same ? saved.apps ?? [] : [],
    deployApprovals: same ? saved.deployApprovals ?? null : null,
    provisioner: process.env.SHIPKEY_PROVISIONER ? baseUrl(process.env.SHIPKEY_PROVISIONER, "SHIPKEY_PROVISIONER") : same ? saved.provisioner ?? null : null,
    gateway: process.env.SHIPKEY_GATEWAY ? baseUrl(process.env.SHIPKEY_GATEWAY, "SHIPKEY_GATEWAY") : same ? saved.gateway ?? null : null,
    env: process.env.SHIPKEY_ENV || saved.env || envName(),
    profile: process.env.SHIPKEY_PROFILE || saved.profile || null,
    appUrl: process.env.SHIPKEY_APP_URL || saved.appUrl || null
  };
}

// The grant and the waiting request in hand, when they are this deployment's and for the profile asked for now:
// another issuer's, or another profile's, is not what the person is being asked to approve or what a command may use.
const fits = (cfg, item) => Boolean(item) && item.issuer === cfg.issuer && (!cfg.profile || item.profile === cfg.profile);
const grantFor = (cfg) => {
  const grant = read("grant.json");
  return fits(cfg, grant) ? grant : null;
};
const waitingFor = (cfg) => {
  const pending = read("pending.json");
  return fits(cfg, pending) ? pending : null;
};

// A capability (something only some environments need for some tasks: sending mail, writing DNS) is a grant of its
// own next to the environment's, kept under caps/held/<name>.json; its request waits in caps/waiting/<name>.json.
const CAPABILITY = /^[a-z0-9][a-z0-9.-]{0,40}$/;
const capFiles = (name) => ({ grant: `caps/held/${name}.json`, pending: `caps/waiting/${name}.json` });
const sameIssuer = (cfg, item) => Boolean(item) && item.issuer === cfg.issuer;

function capabilityName(value, usage) {
  const name = String(value ?? "").trim();
  if (!CAPABILITY.test(name)) throw new Failure("usage", usage, 2);
  return name;
}

/** The capabilities this machine holds or waits for, from caps/. */
function capabilityFiles(cfg) {
  const list = (kind) => {
    let names = [];
    try { names = fs.readdirSync(file(`caps/${kind}`)); } catch { /* none yet */ }
    return names.sort().filter((name) => name.endsWith(".json") && CAPABILITY.test(name.slice(0, -5)))
      .map((name) => ({ name: name.slice(0, -5), ...read(`caps/${kind}/${name}`) }))
      .filter((item) => sameIssuer(cfg, item));
  };
  return { held: list("held").filter(live), waiting: list("waiting") };
}

/** Why this environment asks, in the agent's words: --why, else what `why` saved in the last 12 hours, else SHIPKEY_WHY. */
function whyFor(flags) {
  const saved = read("why.json");
  const recent = saved && Date.now() - Date.parse(saved.at) < 12 * 3_600_000 ? saved.why : null;
  const text = String(flags.why ?? recent ?? process.env.SHIPKEY_WHY ?? "").replace(/\s+/g, " ").trim();
  return text ? text.slice(0, 500) : null;
}

/** What the request will spend, for the owner to read as an amount: --max-usd, --estimate-usd, --services. */
function spendFor(flags) {
  if (flags["max-usd"] === undefined) {
    if (flags["estimate-usd"] !== undefined || flags.services !== undefined) throw new Failure("usage", "--estimate-usd and --services go with --max-usd <the most this will spend>", 2);
    return null;
  }
  const amount = (name) => {
    const text = String(flags[name]).replace(/^\$/, "");
    if (!/^\d+(\.\d+)?$/.test(text)) throw new Failure("usage", `--${name} takes an amount in US dollars, like 8 or 0.05`, 2);
    return Number(text);
  };
  const services = String(flags.services ?? "").split(",").map((name) => name.trim().toLowerCase()).filter(Boolean);
  return {
    limitUsd: amount("max-usd"),
    ...(flags["estimate-usd"] !== undefined ? { estimateUsd: amount("estimate-usd") } : {}),
    ...(services.length ? { services } : {})
  };
}

/** The environment key the owner got at approval: SHIPKEY_ENV_KEY, or the file SHIPKEY_ENV_KEY_FILE names. */
function environmentKey() {
  if (process.env.SHIPKEY_ENV_KEY) return process.env.SHIPKEY_ENV_KEY.trim();
  if (process.env.SHIPKEY_ENV_KEY_FILE) {
    try { return fs.readFileSync(process.env.SHIPKEY_ENV_KEY_FILE, "utf8").trim() || null; } catch { return null; }
  }
  return null;
}

// ---------------------------------------------------------------------------------------------------------------
// The issuer

async function http(method, url, { headers = {}, body, timeout = 20_000 } = {}) {
  let response;
  try {
    response = await fetch(url, {
      method,
      redirect: "error",
      headers: { accept: "application/json", "user-agent": `shipkey-agent/${VERSION}`, ...(body === undefined ? {} : { "content-type": "application/json" }), ...headers },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: AbortSignal.timeout(timeout)
    });
  } catch (error) {
    const host = new URL(url).host;
    // A node lives in its owner's tailnet: an address there is not reachable from outside it.
    const tailnet = host.endsWith(".ts.net") ? " It is on a Tailscale tailnet: this machine must join that tailnet (shipkey-agent cloud-setup shows how) and the node must be running." : "";
    throw new Failure("unreachable", `Could not reach ${host}: ${error?.cause?.code ?? error?.name ?? "network error"}.${tailnet}`);
  }
  const text = await response.text();
  let data = null;
  try { data = JSON.parse(text); } catch { /* not JSON */ }
  return { status: response.status, data, text };
}

function refuse(answer, what) {
  const code = answer.data?.error ?? `http_${answer.status}`;
  const message = typeof answer.data?.message === "string" ? answer.data.message : `${what} answered ${answer.status}`;
  return new Failure(code, message);
}

const now = () => Date.now();
const left = (iso) => (iso ? Date.parse(iso) - now() : 0);
const live = (grant) => Boolean(grant?.token) && left(grant.expiresAt) > 0;

function duration(ms) {
  const minutes = Math.max(0, Math.round(ms / 60_000));
  if (minutes < 90) return `${minutes} min`;
  const hours = Math.round(minutes / 60);
  return hours < 48 ? `${hours} h` : `${Math.round(hours / 24)} days`;
}

function approvalLink(cfg, pending) {
  // The issuer says where its owner approves (APPROVE_URL); otherwise it is the issuer's own page.
  if (pending.approveUrl) {
    const given = parseLink(`${String(pending.approveUrl).split("#")[0]}#${pending.code}`, { loopback: true });
    if (given) return given.url;
  }
  return linkFor(cfg.issuer, "grant", pending.code);
}

async function ask(cfg, { note, why, title, spend, capabilities, capability, enrollCode, renewWith, store = "pending.json" } = {}) {
  const headers = {};
  const envKey = environmentKey();
  if (envKey) headers["x-cloud-env-key"] = envKey;
  else if (renewWith) headers["x-cloud-grant-token"] = renewWith.token;
  if (enrollCode) headers["x-cloud-enroll-code"] = enrollCode;
  // A grant renews under the name the issuer gave its environment, which is not always the one asked for (a taken
  // name gets a number): under another name the issuer sees a stranger and asks the owner again.
  const env = !envKey && renewWith?.env ? renewWith.env : cfg.env;
  const answer = await http("POST", `${cfg.issuer}/grants`, {
    headers,
    body: {
      env,
      note: String(note ?? "").slice(0, 200),
      ...(why ? { why } : {}),
      ...(title ? { title: String(title).slice(0, 80) } : {}),
      ...(spend ? { spend } : {}),
      ...(capability ? { capability } : cfg.profile ? { profile: cfg.profile } : {}),
      ...(!capability && capabilities?.length ? { capabilities } : {})
    }
  });
  if (answer.status !== 201 || !answer.data?.id || !answer.data?.claim) {
    if (answer.data?.error === "unknown_capability") {
      throw new Failure("unknown_capability", `The issuer has no capability "${capability}". Its owner names the capabilities in the issuer's manifest; ask the person which one fits.`);
    }
    throw refuse(answer, "The issuer");
  }
  const { id, claim, code, status, profile, approveUrl, createdAt } = answer.data;
  const pending = { issuer: cfg.issuer, id, claim, code, env: answer.data.env, status, profile: profile ?? null, capability: capability ?? null, why: why ?? null, approveUrl: approveUrl ?? null, createdAt };
  write(store, pending);
  return pending;
}

// Asks the issuer about the waiting request once. "issued" stores the grant; an ended request is forgotten.
async function collect(cfg, { pending = waitingFor(cfg), store = "pending.json", into = "grant.json" } = {}) {
  if (!pending) return { state: "none" };
  const answer = await http("GET", `${cfg.issuer}/grants/${encodeURIComponent(pending.id)}`, {
    headers: { "x-grant-claim": pending.claim, "x-grant-partial": "1" }
  });
  if (answer.status === 200 && answer.data?.token) {
    write(into, { issuer: cfg.issuer, ...answer.data, collectedAt: new Date().toISOString() });
    remove(store);
    return { state: "issued", grant: answer.data };
  }
  if (answer.status === 200 && (answer.data?.status === "pending" || answer.data?.status === "approved")) {
    return { state: "pending", pending };
  }
  if (answer.status === 200 || [403, 404, 409].includes(answer.status)) {
    // Rejected, lapsed, revoked, superseded by a manifest change, or collected elsewhere: this request is over.
    remove(store);
    return { state: "ended", status: answer.data?.status ?? answer.data?.error ?? "ended", message: answer.data?.message ?? null };
  }
  throw refuse(answer, "The issuer");
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function waitFor(cfg, seconds, where = {}) {
  const interval = Math.max(0.05, Number(process.env.SHIPKEY_POLL_SECONDS) || 3) * 1000;
  const until = now() + seconds * 1000;
  for (;;) {
    const result = await collect(cfg, where);
    if (result.state !== "pending" || now() + interval > until) return result;
    await sleep(interval);
  }
}

// ---------------------------------------------------------------------------------------------------------------
// Output

function opener(url) {
  const [command, args] = process.platform === "darwin" ? ["open", [url]]
    : process.platform === "win32" ? ["cmd", ["/c", "start", "", url]]
    : ["xdg-open", [url]];
  const override = process.env.SHIPKEY_OPEN;
  const result = override ? spawnSync(override, [url], { stdio: "ignore" }) : spawnSync(command, args, { stdio: "ignore" });
  return !result.error && result.status === 0;
}

function qr(url, flags) {
  if (flags["qr-svg"]) {
    fs.writeFileSync(flags["qr-svg"], qrSvg(url));
  }
  if (flags["no-qr"]) return null;
  try {
    return qrText(url, { ansi: Boolean(process.stdout.isTTY) && !flags.json, invert: Boolean(flags.invert) });
  } catch {
    return null;
  }
}

// How a link reaches the phone, as the deployment allows it.
function opensIn(cfg, link) {
  const parsed = parseLink(link, { loopback: true });
  const named = cfg.apps?.length > 0 && parsed && cfg.issuer && new URL(cfg.issuer).host.replace(/:\d+$/, "") === parsed.host;
  return named ? "app" : "page";
}

function present(cfg, link, flags, lines) {
  const how = opensIn(cfg, link);
  const opened = flags.open ? opener(link) : null;
  const code = qr(link, flags);
  const text = [
    ...lines,
    "",
    `  ${link}`,
    "",
    how === "app"
      ? "On an iPhone with the shipkey app this link opens the app. In the app they can also scan the code below, or paste the link."
      : "This link opens the issuer's approval page. The shipkey app opens it too: scan the code below in the app, or paste the link.",
    ...(code ? ["", code] : []),
    ...(flags["qr-svg"] ? ["", `QR code image: ${flags["qr-svg"]}`] : []),
    ...(opened === true ? ["", "Opened on this computer."] : opened === false ? ["", "Could not open it on this computer; give the person the link."] : [])
  ];
  return { text: text.join("\n"), opensIn: how, opened };
}

/** How the agent learns the answer without the person coming back to say so. */
const waitHint = (what = "") => `Then run \`wait${what ? ` ${what}` : ""} --timeout 86400\` as a background task, if you can run one that wakes you when it ends: it ends when they decided. Do not ask the person to tell you that they approved. Without background tasks, run \`wait${what ? ` ${what}` : ""}\` and run it again while it exits 2.`;

function say(flags, value, text) {
  process.stdout.write(flags.json ? `${JSON.stringify(value, null, 2)}\n` : `${text}\n`);
}

function grantSummary(grant) {
  return {
    id: grant.id,
    env: grant.env,
    profile: grant.profile ?? null,
    expiresAt: grant.expiresAt,
    renewUntil: grant.renewUntil ?? null,
    live: live(grant),
    gatewayProviders: grant.gatewayProviders ?? [],
    gateway: grant.gatewayToken ? "issued" : grant.gateway ?? null,
    cloudflare: grant.cloudflareToken ? "issued" : grant.cloudflare ?? null,
    tailscale: grant.tailscaleAuthKey ? "issued" : grant.tailscale ?? null,
    jwtAudiences: Object.keys(grant.jwtTokens ?? {}),
    services: Object.keys(grant.read?.keys ?? {}),
    sealKeys: Object.keys(grant.sealKeys ?? {}),
    capabilities: grant.capabilities?.held ?? [],
    capabilitiesChanged: grant.capabilities?.changed ?? []
  };
}

// ---------------------------------------------------------------------------------------------------------------
// The gateway

function gatewayRoutes(cfg, grant) {
  const providers = grant?.gatewayProviders ?? [];
  return providers.map((name) => {
    const known = Object.hasOwn(PROVIDERS, name) ? PROVIDERS[name] : null;
    const variable = known?.base ?? `SHIPKEY_GATEWAY_${name.toUpperCase().replace(/[^A-Z0-9]/g, "_")}_URL`;
    return { provider: name, baseVariable: variable, baseUrl: cfg.gateway ? `${cfg.gateway}/${name}${known?.path ?? ""}` : null, keyVariable: known?.key ?? null };
  });
}

/** The variables a command needs: the gateway's, a minted Cloudflare token, and the values of `services`. */
async function variables(cfg, grant, services = []) {
  const values = {};
  if (grant.gatewayToken) {
    if (!cfg.gateway) throw new Failure("no_gateway", "The gateway's address is not set. Ask the person for it and run: setup --issuer <issuer> --gateway https://<their gateway>");
    for (const route of gatewayRoutes(cfg, grant)) {
      values[route.baseVariable] = route.baseUrl;
      if (route.keyVariable) values[route.keyVariable] = grant.gatewayToken;
    }
    values.SHIPKEY_GATEWAY_URL = cfg.gateway;
    values.SHIPKEY_GATEWAY_TOKEN = grant.gatewayToken;
  }
  if (grant.cloudflareToken) {
    values.CLOUDFLARE_API_TOKEN = grant.cloudflareToken;
    if (grant.cloudflareAccountId) values.CLOUDFLARE_ACCOUNT_ID = grant.cloudflareAccountId;
  }
  for (const service of services) {
    const answer = await http("GET", `${cfg.issuer}/services/${encodeURIComponent(service)}/env?format=json`, {
      headers: { "x-cloud-grant-token": grant.token, authorization: `Bearer ${grant.token}` }
    });
    if (answer.status !== 200 || !answer.data || typeof answer.data !== "object") throw refuse(answer, "The issuer");
    for (const [key, value] of Object.entries(answer.data)) if (/^[A-Za-z_][A-Za-z0-9_]*$/.test(key)) values[key] = String(value);
  }
  return values;
}

/** Standing capabilities the session would like ticked on the approval page: --capabilities a,b or SHIPKEY_CAPABILITIES. */
function wantedCapabilities(flags) {
  const list = [flags.capabilities ?? process.env.SHIPKEY_CAPABILITIES ?? []].flat().join(",").split(/[\s,]+/).filter(Boolean);
  for (const name of list) capabilityName(name, `--capabilities: names like mail.send, comma separated ("${name.slice(0, 41)}" is not one)`);
  return [...new Set(list)].slice(0, 20);
}

const shellQuote = (value) => `'${String(value).replaceAll("'", `'\\''`)}'`;
const isSecret = (name) => !/(_URL|_ACCOUNT_ID)$/.test(name);

function liveGrant(cfg) {
  const grant = grantFor(cfg);
  if (!live(grant)) {
    throw new Failure("no_grant", "There is no live grant. Run `ensure`; if it prints an approval link, give that to the person and run `wait`.", 3);
  }
  return grant;
}

// ---------------------------------------------------------------------------------------------------------------
// Key pools: several keys of one provider behind one gateway route, kept by the deployment's provisioner. An agent
// with a live gateway token reads them and proposes one change at a time; the owner approves it with a passkey.

/** The provisioner the issuer names, taken only on the issuer's own origin. */
function provisionerOf(value, origin) {
  if (typeof value !== "string") return null;
  try {
    const url = baseUrl(value, "the issuer's provisioner");
    return new URL(url).origin === origin ? url : null;
  } catch { return null; }
}

function provisionerFor(cfg) {
  if (!cfg.provisioner) {
    throw new Failure("no_provisioner", "This deployment names no provisioner. Run `setup` again (a newer issuer names it), or: setup --issuer <issuer> --provisioner https://<host>/provision");
  }
  return cfg.provisioner;
}

const POOL_TEXT = { account: "account", credit: "credit", window: "window", limit: "limit", terms: "terms", note: "note" };
export const POOL_KINDS = ["plan", "credit", "paid"];

/** Member fields from flags: --kind --account --weight --expires --credit --window --limit --terms --note --pause --resume --clear <field>. */
export function memberFields(flags, { clearing = false } = {}) {
  const fields = {};
  if (flags.kind !== undefined) {
    if (!POOL_KINDS.includes(flags.kind)) throw new Failure("usage", "--kind plan, credit or paid", 2);
    fields.kind = flags.kind;
  }
  if (flags.weight !== undefined) {
    const weight = Number(flags.weight);
    if (!(weight > 0 && weight <= 1000)) throw new Failure("usage", "--weight: a number above 0, at most 1000", 2);
    fields.weight = weight;
  }
  if (flags.expires !== undefined) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(flags.expires)) throw new Failure("usage", "--expires: the date the credit runs out, YYYY-MM-DD", 2);
    fields.creditExpires = flags.expires;
  }
  for (const [flag, field] of Object.entries(POOL_TEXT)) if (flags[flag] !== undefined) fields[field] = String([flags[flag]].flat().at(-1));
  if (flags.pause && flags.resume) throw new Failure("usage", "--pause or --resume, not both", 2);
  if (flags.pause) fields.paused = true;
  if (flags.resume) fields.paused = clearing ? null : undefined;
  if (clearing) {
    const names = { expires: "creditExpires", creditExpires: "creditExpires", paused: "paused", ...Object.fromEntries(["account", "weight", "credit", "window", "limit", "terms", "note"].map((n) => [n, n])) };
    for (const name of [flags.clear ?? []].flat()) {
      if (!Object.hasOwn(names, name)) throw new Failure("usage", `--clear: one of ${Object.keys(names).join(", ")}`, 2);
      fields[names[name]] = null;
    }
  }
  for (const key of Object.keys(fields)) if (fields[key] === undefined) delete fields[key];
  return fields;
}

/** The change `pool add|set|remove` proposes, as the provisioner takes it. */
export function poolChange(op, flags) {
  const need = (name) => {
    const value = flags[name];
    if (typeof value !== "string" || !value) throw new Failure("usage", `pool ${op} needs --${name}`, 2);
    return value;
  };
  const reason = flags.reason ? { note: String(flags.reason).slice(0, 200) } : {};
  if (op === "add") {
    const origin = need("origin");
    if (origin !== "test" && origin !== "prod") throw new Failure("usage", "--origin test or prod", 2);
    const member = { id: need("id"), secret: need("secret"), ...memberFields(flags) };
    if (!member.kind) throw new Failure("usage", "pool add needs --kind plan, credit or paid", 2);
    return { op, pool: need("pool"), provider: need("provider"), origin, member, ...reason };
  }
  if (op === "set") {
    if (flags.secret !== undefined) throw new Failure("usage", "A member's secret is not changed: remove it and add the new one", 2);
    const fields = memberFields(flags, { clearing: true });
    if (!Object.keys(fields).length) throw new Failure("usage", "pool set: what to change (--kind, --weight, --expires, --credit, --pause, --resume, --clear <field>, …)", 2);
    return { op, pool: need("pool"), member: need("id"), fields, ...reason };
  }
  if (op === "remove") return { op, pool: need("pool"), member: need("id"), ...reason };
  throw new Failure("usage", `pool ${op}?`, 2);
}

function describeChange(change) {
  if (change.op === "add") {
    const m = change.member;
    return `add ${m.id} (${m.kind}, secret ${m.secret}${m.creditExpires ? `, credit until ${m.creditExpires}` : ""}) to ${change.pool}, the ${change.origin} pool for ${change.provider}`;
  }
  if (change.op === "set") return `change ${change.member} in ${change.pool}: ${Object.entries(change.fields).map(([k, v]) => (v === null ? `drop ${k}` : `${k} ${v}`)).join(", ")}`;
  return `remove ${change.member} from ${change.pool}`;
}

function poolLines(pools) {
  const names = Object.keys(pools ?? {}).sort();
  if (!names.length) return ["No pools yet. Propose one: pool add --pool <name> --provider <route> --origin test|prod --id <member> --secret <gateway secret> --kind plan|credit|paid"];
  const today = new Date().toISOString().slice(0, 10);
  const lines = [];
  for (const name of names) {
    const pool = pools[name];
    lines.push(`${name}: ${pool.provider}, ${pool.origin}`);
    for (const m of pool.members ?? []) {
      const notes = [
        m.kind,
        m.account && `account ${m.account}`,
        m.weight && m.weight !== 1 && `weight ${m.weight}`,
        m.credit && `credit ${m.credit}`,
        m.creditExpires && (m.creditExpires < today ? `credit ran out ${m.creditExpires}` : `until ${m.creditExpires}`),
        m.window && `window ${m.window}`,
        m.limit && `limit ${m.limit}`,
        m.paused && "PAUSED"
      ].filter(Boolean);
      lines.push(`  ${String(m.id).padEnd(16)} ${String(m.secret).padEnd(22)} ${notes.join(", ")}`);
      if (m.terms) lines.push(`  ${"".padEnd(16)} terms: ${m.terms}`);
      if (m.note) lines.push(`  ${"".padEnd(16)} note: ${m.note}`);
    }
  }
  return lines;
}

// Both headers: a proxy in front of the issuer's host may put its own credential in Authorization.
const poolAuth = (grant) => ({ authorization: `Bearer ${grant.gatewayToken}`, "x-shipkey-token": grant.gatewayToken });

function gatewayGrant(cfg) {
  const grant = liveGrant(cfg);
  if (!grant.gatewayToken) throw new Failure("no_gateway_token", "This grant has no gateway token, and the provisioner knows an agent by it. Ask for a grant that includes the gateway.", 3);
  return grant;
}

async function poolChangeState(cfg, id) {
  const answer = await http("GET", `${provisionerFor(cfg)}/pools/changes/${encodeURIComponent(id)}`);
  if (answer.status !== 200 || !answer.data?.status) throw refuse(answer, "The provisioner");
  return answer.data;
}

function reportChange(flags, state) {
  const words = {
    pending: "waits for the owner's passkey",
    approved: `is approved: the pools are at version ${state.version}`,
    rejected: "was rejected; nothing changed",
    lapsed: "lapsed without an answer; nothing changed",
    failed: "could not be applied"
  };
  const extra = state.error === "store_pending"
    ? " The gateway's copy is written on the provisioner's next scheduled run (within minutes)."
    : state.error && state.status !== "approved" ? ` (${state.error})` : "";
  say(flags, state, `Change ${state.id} ${words[state.status] ?? `is ${state.status}`}.${extra}`);
  return state.status === "pending" ? 2 : state.status === "approved" ? 0 : 1;
}

const poolCommands = {
  list: async (cfg, flags) => {
    const answer = await http("GET", `${provisionerFor(cfg)}/pools`, { headers: poolAuth(gatewayGrant(cfg)) });
    if (answer.status !== 200 || !answer.data?.pools) throw refuse(answer, "The provisioner");
    const { version, updatedAt, pools } = answer.data;
    say(flags, answer.data, [`Key pools, version ${version}${updatedAt ? ` (changed ${updatedAt})` : ""}:`, "", ...poolLines(pools)].join("\n"));
    return 0;
  },

  propose: async (cfg, flags, op) => {
    const change = poolChange(op, flags);
    const provisioner = provisionerFor(cfg);
    const answer = await http("POST", `${provisioner}/pools/changes`, { headers: poolAuth(gatewayGrant(cfg)), body: change });
    if (answer.status !== 200 || !answer.data?.change?.id) throw refuse(answer, "The provisioner");
    const { change: made, code, approveUrl, notified } = answer.data;
    write("pool-change.json", { issuer: cfg.issuer, provisioner, id: made.id, code, approveUrl, at: new Date().toISOString() });
    // The link as the provisioner gives it (its email says the same), once it is a check-code link on its own origin.
    const given = parseLink(approveUrl, { loopback: true });
    if (!given || given.kind !== "grant" || given.value !== checkCode(code) || given.origin !== new URL(provisioner).origin) {
      throw new Failure("bad_answer", "The provisioner's approval link is not one for this change on its own address");
    }
    const link = String(approveUrl).trim();
    // The provisioner's page decides pool changes; the app opens it like any page.
    const shown = present({ issuer: provisioner, apps: [] }, link, flags, [
      `Proposed: ${describeChange(made.change)}. Check code: ${code}`,
      notified ? "The owner was also emailed." : "No email went out: give the person the link.",
      "Give the person this link. They check the change and the code, and approve with their passkey:"
    ]);
    say(flags, { status: "pending", id: made.id, code, change: made.change, link, notified: Boolean(notified), opensIn: shown.opensIn, opened: shown.opened },
      `${shown.text}\n\n${waitHint(made.id)} Nothing changes until the person approves.`);
    return 2;
  },

  status: async (cfg, flags, args) => {
    return reportChange(flags, await poolChangeState(cfg, changeId(cfg, args)));
  },

  wait: async (cfg, flags, args) => {
    const id = changeId(cfg, args);
    const seconds = Number(flags.timeout ?? 300);
    const until = now() + (Number.isFinite(seconds) ? seconds : 300) * 1000;
    const interval = Math.max(0.05, Number(process.env.SHIPKEY_POLL_SECONDS) || 3) * 1000;
    let state = await poolChangeState(cfg, id);
    while (state.status === "pending" && now() + interval <= until) {
      await sleep(interval);
      state = await poolChangeState(cfg, id);
    }
    return reportChange(flags, state);
  }
};

function changeId(cfg, args) {
  const id = args[0] ?? read("pool-change.json")?.id;
  if (!id || !/^pc-[a-z0-9]+$/.test(id)) throw new Failure("usage", "pool status|wait <change id> (pc-…); without one, the last change proposed here", 2);
  return id;
}

// ---------------------------------------------------------------------------------------------------------------
// Cloud environments: what a platform's setup runs so that every new container has the script, knows the
// deployment, and renews without the person while their approval lasts. The script is pinned to one commit of this
// plugin and checked by sha256, so a setup never runs code nobody looked at.

const pluginRaw = () => (process.env.SHIPKEY_PLUGIN_RAW || `https://raw.githubusercontent.com/${PLUGIN_REPO}`).replace(/\/+$/, "");
const pluginApi = () => (process.env.SHIPKEY_PLUGIN_API || `https://api.github.com/repos/${PLUGIN_REPO}`).replace(/\/+$/, "");

async function pinnedScript(ref) {
  let sha = ref;
  if (sha !== undefined && !/^[0-9a-f]{40}$/.test(String(sha))) throw new Failure("usage", "--ref: a full commit id of the plugin (40 hex digits)", 2);
  if (!sha && !process.env.SHIPKEY_PLUGIN_API) {
    // git first: GitHub's API limits unauthenticated reads, and cloud machines share addresses.
    const listed = spawnSync("git", ["ls-remote", `https://github.com/${PLUGIN_REPO}`, "refs/heads/main"], { encoding: "utf8", timeout: 30_000 });
    const found = /^([0-9a-f]{40})\s/.exec(listed.stdout ?? "");
    if (!listed.error && listed.status === 0 && found) sha = found[1];
  }
  if (!sha) {
    const answer = await http("GET", `${pluginApi()}/commits/main`, { headers: { accept: "application/vnd.github+json" } });
    if (answer.status !== 200 || !/^[0-9a-f]{40}$/.test(answer.data?.sha ?? "")) {
      throw new Failure("unreachable", `Could not read the plugin's current commit (${PLUGIN_REPO}, main). Pass one: cloud-setup --ref <commit>`);
    }
    sha = answer.data.sha;
  }
  const files = {};
  for (const name of ["shipkey-agent.mjs", "qr.mjs"]) {
    const url = `${pluginRaw()}/${sha}/${SCRIPT_DIR}/${name}`;
    const answer = await http("GET", url, { headers: { accept: "text/plain" } });
    if (answer.status !== 200 || !answer.text) throw new Failure("unreachable", `Could not read ${name} at ${sha.slice(0, 12)} (${answer.status})`);
    files[name] = { url, sha256: createHash("sha256").update(answer.text).digest("hex") };
  }
  return { ref: sha, files };
}

/** Bash that installs the pinned script as `shipkey-agent`. It never fails the setup it runs in. */
function installScript(pin, settings) {
  const known = !settings.SHIPKEY_ISSUER.includes("<");
  return [
    `# shipkey-agent: ${PLUGIN_REPO} at ${pin.ref.slice(0, 12)}, each file checked by sha256. Needs Node 18 or later.`,
    // Every step ends in `|| exit 1`: `set -e` does nothing in a subshell that is followed by `||`.
    "(",
    `  ref=${pin.ref}`,
    '  dir="$HOME/.local/share/shipkey-agent/$ref"',
    '  mkdir -p "$dir" || exit 1',
    ...Object.entries(pin.files).map(([name, f]) => [
      `  curl -fsSL --retry 3 -o "$dir/${name}.part" "${pluginRaw()}/$ref/${SCRIPT_DIR}/${name}" || exit 1`,
      `  echo "${f.sha256}  $dir/${name}.part" | sha256sum -c --status || exit 1`,
      `  mv "$dir/${name}.part" "$dir/${name}" || exit 1`
    ]).flat(),
    "  bin=/usr/local/bin",
    '  [ -w "$bin" ] || { bin="$HOME/.local/bin"; mkdir -p "$bin" || exit 1; }',
    `  printf '#!/bin/sh\\nexec node "%s/shipkey-agent.mjs" "$@"\\n' "$dir" > "$bin/shipkey-agent" || exit 1`,
    '  chmod +x "$bin/shipkey-agent"',
    "  # Not on PATH (a user who cannot write /usr/local/bin, a shell that leaves ~/.local/bin out): the login files add it.",
    '  case ":$PATH:" in *":$bin:"*) ;; *) for rc in "$HOME/.profile" "$HOME/.bashrc"; do grep -qs "shipkey-agent PATH" "$rc" || echo "export PATH=\\"$bin:\\$PATH\\"  # shipkey-agent PATH" >> "$rc"; done ;; esac',
    ") || echo \"shipkey-agent: not installed (download or checksum failed)\" >&2",
    'export PATH="$PATH:$HOME/.local/bin"',
    ...(known ? [
      "# Learns what the issuer says about itself (its app, its provisioner). Without network here, the variables do.",
      `shipkey-agent setup --issuer ${shellQuote(settings.SHIPKEY_ISSUER)}${settings.SHIPKEY_GATEWAY ? ` --gateway ${shellQuote(settings.SHIPKEY_GATEWAY)}` : ""} --env ${shellQuote(settings.SHIPKEY_ENV)} >/dev/null 2>&1 || true`
    ] : [])
  ].join("\n");
}

// What the agent in that environment reads at the start of every session.
const AGENT_NOTE = `## Keys: shipkey

This environment gets API keys through shipkey: the owner approves each request with a passkey on their phone. Never
ask the person for a key, and never look for one elsewhere.

- \`shipkey-agent ensure --why "<what you are doing>"\`: exit 0 means a live grant. Exit 2 printed a check code and a
  link: give both to the person exactly as printed, then run \`shipkey-agent wait --timeout 86400\` in the background: it
  ends when they decided, so you go on by yourself. Never ask them to come back and tell you.
- Run what needs keys through it: \`shipkey-agent exec -- <command>\` (the SDKs' base URLs and keys are set for that
  command only). \`shipkey-agent gateway\` lists what the grant can call.
- The task needs something the grant leaves out: \`shipkey-agent need <capability> --why "<why now>"\`, give the person
  the link, \`shipkey-agent wait <capability>\` in the background, then \`shipkey-agent exec --cap <capability> -- <command>\`.
- A log says "Waiting for a passkey approval": \`shipkey-agent link "<the line>"\`, give the person the link, and run
  \`shipkey-agent wait <the link>\` in the background. When it is approved and the run already timed out, run it again.
  Never deploy another way.
- Only the person approves. A rejected or lapsed request is an answer: ask again only when they say so.`;

// A self-hosted node (shipkey packages/node) answers only inside its owner's tailnet, so a cloud environment joins it
// first: an ephemeral, pre-approved auth key tagged for agents, tailscaled in userspace (a container has no TUN), and
// its local proxy for traffic to the tailnet. Being on the tailnet grants nothing: every grant still waits for the
// owner's passkey.
const isNode = (cfg) => {
  const saved = read("config.json") ?? {};
  return saved.issuer === cfg.issuer && saved.kind === "node";
};
const TAILNET_STEP = {
  title: "Join the owner's tailnet (a self-hosted node)",
  where: "The node is reachable only inside the owner's Tailscale tailnet. In the Tailscale admin console, make an auth key that is ephemeral, pre-approved and tagged tag:shipkey-agent, and give the tag an ACL that reaches only the node on port 443. Add the key as a secret named TS_AUTHKEY, and run this at the start of the setup script. The environment's network access must allow Tailscale (controlplane.tailscale.com, login.tailscale.com, *.tailscale.com relays).",
  lang: "bash",
  body: [
    "command -v tailscaled >/dev/null || curl -fsSL https://tailscale.com/install.sh | sh",
    "tailscaled --tun=userspace-networking --socks5-server=localhost:1055 --outbound-http-proxy-listen=localhost:1055 >/tmp/tailscaled.log 2>&1 &",
    'tailscale up --authkey="$TS_AUTHKEY" --hostname="agent-$(hostname | cut -c1-20)" --advertise-tags=tag:shipkey-agent',
    "# Requests to the tailnet go through tailscaled's proxy:",
    "export HTTPS_PROXY=http://127.0.0.1:1055 NODE_USE_ENV_PROXY=1"
  ].join("\n")
};

const envLines = (settings) => Object.entries(settings).map(([k, v]) => `${k}=${v}`).join("\n");
const KEY_STEP = "The environment key: the owner gets it once, when they approve this environment's first request. Until it is added, each new container asks once; with it, new containers renew by themselves while the approval lasts. Revoking the environment on the issuer's page ends it.";

const PLATFORMS = {
  claude: ({ install, settings, hosts, issuerHost }) => ({
    steps: [
      { title: "Setup script", where: "claude.ai/code: the environment's settings (Edit cloud environment), Setup script. It runs before Claude Code starts; the environment's cache keeps what it installs.", lang: "bash",
        body: `#!/bin/bash\n${install}\n# What Claude reads in every session (user instructions).\nmkdir -p ~/.claude\ngrep -q '^## Keys: shipkey' ~/.claude/CLAUDE.md 2>/dev/null || cat >> ~/.claude/CLAUDE.md <<'SHIPKEY'\n\n${AGENT_NOTE}\nSHIPKEY` },
      { title: "Environment variables", where: "The same dialog, Environment variables (.env format). None of these is a secret.", lang: "dotenv", body: envLines(settings) },
      { title: "Network secret (the environment key)", where: `The same dialog, Network secrets, Add secret: host ${issuerHost}, header x-cloud-env-key with no prefix, the environment key as the value. The agent proxy adds it to requests to the issuer, so the key never enters the container. ${KEY_STEP}`, lang: null, body: null },
      { title: "Network access", where: `If the environment's network access is Limited, allow ${hosts.length ? hosts.join(" and ") : "the issuer's and the gateway's hosts"} (a network secret's host is allowed already).`, lang: null, body: null },
      { title: "Optional: a grant at the start of each session", where: "A repository's .claude/settings.json (sessions outside a project thread run it). Its output, the approval link when one is needed, reaches Claude.", lang: "json",
        body: JSON.stringify({ hooks: { SessionStart: [{ matcher: "startup|resume", hooks: [{ type: "command", command: "command -v shipkey-agent >/dev/null && shipkey-agent ensure --no-qr || true" }] }] } }, null, 2) }
    ]
  }),
  codex: ({ install, settings, hosts }) => ({
    steps: [
      { title: "Setup script", where: "Codex cloud: the environment's settings, Setup script (it runs when a container is built; secrets are there only while it runs).", lang: "bash",
        body: `${install}\n# The secret is gone after setup: keep it for shipkey-agent, readable by this user only.\nif [ -n "\${SHIPKEY_ENV_KEY:-}" ]; then (umask 077 && mkdir -p ~/.shipkey/agent && printf '%s' "$SHIPKEY_ENV_KEY" > ~/.shipkey/agent/env-key); fi` },
      { title: "Environment variables", where: "The environment's Environment variables. SHIPKEY_ENV_KEY_FILE is in the home of the user the setup script runs as (root in Codex's default image).", lang: "dotenv", body: `${envLines(settings)}\nSHIPKEY_ENV_KEY_FILE=/root/.shipkey/agent/env-key` },
      { title: "Secret (the environment key)", where: `The environment's Secrets: SHIPKEY_ENV_KEY. ${KEY_STEP} The setup script writes it to a file the agent's commands can read: it renews only what the owner already approved for this environment.`, lang: null, body: null },
      { title: "Agent internet access", where: `Turn it on for the environment and allow ${hosts.length ? hosts.join(" and ") : "the issuer's and the gateway's hosts"}.`, lang: null, body: null },
      { title: "Instructions", where: "The repository's AGENTS.md (Codex reads it in every task).", lang: "markdown", body: AGENT_NOTE }
    ]
  }),
  cursor: ({ install, settings, hosts }) => ({
    steps: [
      { title: "Install script", where: "Save as .cursor/shipkey-setup.sh in the repository, and run it from .cursor/environment.json: \"install\": \"bash .cursor/shipkey-setup.sh\" (Cursor reads that file from the default branch, and keeps what install writes on disk).", lang: "bash", body: `#!/bin/bash\n${install}` },
      { title: "Secrets", where: `Cursor settings, Cloud Agents, Secrets: SHIPKEY_ENV_KEY, and the variables below. ${KEY_STEP}`, lang: "dotenv", body: envLines(settings) },
      { title: "Network", where: `If the agents' network is restricted, allow ${hosts.length ? hosts.join(" and ") : "the issuer's and the gateway's hosts"}.`, lang: null, body: null },
      { title: "Instructions", where: "The repository's AGENTS.md, or .cursor/rules/shipkey.mdc.", lang: "markdown", body: AGENT_NOTE }
    ]
  }),
  copilot: ({ install, settings, hosts }) => ({
    steps: [
      { title: "Setup steps", where: ".github/workflows/copilot-setup-steps.yml on the default branch: one job named copilot-setup-steps.", lang: "yaml",
        body: ["name: Copilot setup steps", "on: workflow_dispatch", "jobs:", "  copilot-setup-steps:", "    runs-on: ubuntu-latest", "    permissions:", "      contents: read", "    steps:", "      - name: shipkey-agent", "        run: |", ...install.split("\n").map((line) => `          ${line}`)].join("\n") },
      { title: "Variables and secret", where: `The repository's settings, Secrets and variables, Agents: these as variables, and SHIPKEY_ENV_KEY as a secret. ${KEY_STEP}`, lang: "dotenv", body: envLines(settings) },
      { title: "Firewall", where: `The repository's Copilot coding agent settings: add ${hosts.length ? hosts.join(" and ") : "the issuer's and the gateway's hosts"} to the allowlist.`, lang: null, body: null },
      { title: "Instructions", where: ".github/copilot-instructions.md", lang: "markdown", body: AGENT_NOTE }
    ]
  }),
  generic: ({ install, settings }) => ({
    steps: [
      { title: "Install", where: "Wherever the container is set up: a Dockerfile RUN, a devcontainer's postCreateCommand, the platform's setup script.", lang: "bash", body: install },
      { title: "Variables", where: `The platform's environment variables, and SHIPKEY_ENV_KEY (or SHIPKEY_ENV_KEY_FILE) from its secrets. ${KEY_STEP}`, lang: "dotenv", body: envLines(settings) },
      { title: "Instructions", where: "The file the agent reads at start (AGENTS.md, CLAUDE.md, …).", lang: "markdown", body: AGENT_NOTE }
    ]
  })
};

function renderPlan(platform, pin, plan) {
  const lines = [
    `Adding shipkey to a ${platform} cloud environment (script pinned to ${PLUGIN_REPO}@${pin.ref.slice(0, 12)}).`,
    "These are the person's settings: show them, or change them only with a tool that asks the person. The environment key is theirs to type in; never ask for it in the chat.",
    ""
  ];
  plan.steps.forEach((step, i) => {
    lines.push(`${i + 1}. ${step.title}: ${step.where}`);
    if (step.body) lines.push("", "```" + (step.lang ?? ""), step.body, "```");
    lines.push("");
  });
  return lines.join("\n").trimEnd();
}

// ---------------------------------------------------------------------------------------------------------------
// Commands

const commands = {
  async setup(flags) {
    if (!flags.issuer) throw new Failure("usage", "setup --issuer https://<issuer> [--gateway https://<gateway>] [--env <name>] [--profile <name>] [--app-url <url>]", 2);
    const given = baseUrl(flags.issuer, "--issuer");
    const origin = new URL(given).origin;
    const saved = read("config.json") ?? {};
    const next = { issuer: given, name: null, rpId: null, apps: [], deployApprovals: null, gatewayAudience: null, provisioner: null, kind: null, gatewayNamed: null };
    // The issuer says what it is at the root of its domain. One that does not (an older issuer) is asked directly.
    const about = await http("GET", `${origin}/.well-known/shipkey.json`);
    if (about.status === 200 && about.data?.version === 1 && typeof about.data.api === "string") {
      const api = baseUrl(about.data.api, "the issuer's api");
      if (new URL(api).origin !== origin) throw new Failure("issuer_mismatch", `${origin} says its API is at another origin (${new URL(api).origin}); use that address if you trust it`);
      Object.assign(next, {
        issuer: api,
        name: String(about.data.name ?? "").slice(0, 80) || null,
        rpId: about.data.rpId ?? null,
        apps: Array.isArray(about.data.apps) ? about.data.apps.filter((app) => typeof app === "string") : [],
        deployApprovals: Boolean(about.data.deployApprovals),
        gatewayAudience: about.data.gatewayAudience ?? null,
        provisioner: provisionerOf(about.data.provisioner, origin),
        // "node": a self-hosted node in the owner's Tailscale tailnet (shipkey packages/node), which also says where its
        // gateway is. Only an https address on the issuer's own origin is taken from it.
        kind: about.data.kind === "node" ? "node" : null,
        gatewayNamed: gatewayOf(about.data.gateway, origin)
      });
    } else {
      const health = await http("GET", `${given}/healthz`);
      if (health.status !== 200 || health.data?.service !== "shipkey-issuer") {
        throw new Failure("not_an_issuer", `${given} does not answer as a shipkey issuer. Check the address with the person (it is where they approve requests).`);
      }
    }
    // The gateway: named, kept from before, or the audience when that is a host that answers as a gateway.
    let gateway = flags.gateway ? baseUrl(flags.gateway, "--gateway") : saved.issuer === next.issuer ? saved.gateway ?? null : null;
    let gatewayFound = null;
    if (!gateway && next.gatewayNamed) gateway = next.gatewayNamed;
    if (!gateway && /^[a-z0-9.-]+\.[a-z]{2,}$/i.test(next.gatewayAudience ?? "")) {
      const guess = `https://${next.gatewayAudience}`;
      const health = await http("GET", `${guess}/healthz`).catch(() => null);
      if (health?.status === 200 && health.data?.service === "shipkey-gateway") [gateway, gatewayFound] = [guess, "audience"];
    }
    if (gateway && !gatewayFound) {
      const health = await http("GET", `${gateway}/healthz`).catch(() => null);
      gatewayFound = health?.status === 200 && health.data?.service === "shipkey-gateway" ? "checked" : "unchecked";
    }
    if (flags.provisioner) next.provisioner = baseUrl(flags.provisioner, "--provisioner");
    const env = flags.env ?? (saved.issuer === next.issuer ? saved.env : undefined) ?? envName();
    if (!/^[a-z0-9][a-z0-9-]{0,62}$/.test(env)) throw new Failure("invalid_env", "--env: lowercase letters, digits and dashes");
    const appUrl = flags["app-url"] ? baseUrl(flags["app-url"], "--app-url") : saved.appUrl ?? null;
    const profile = flags.profile ?? (saved.issuer === next.issuer ? saved.profile : null) ?? null;
    if (saved.issuer && saved.issuer !== next.issuer) {
      remove("grant.json");
      remove("pending.json");
    }
    write("config.json", { ...next, given, gateway, env, profile, appUrl });
    say(flags, { ok: true, ...next, gateway, gatewayCheck: gatewayFound, env, profile, appUrl }, [
      `Issuer:   ${next.issuer}${next.name ? ` (${next.name})` : ""}`,
      `Gateway:  ${gateway ?? "not set (ask the person for its address: setup --issuer … --gateway https://…)"}${gatewayFound === "unchecked" ? " (it did not answer as a shipkey gateway; check the address)" : ""}`,
      `Environment name: ${env}${profile ? `, profile ${profile}` : ""}`,
      ...(next.provisioner ? [`Provisioner: ${next.provisioner} (key pools: \`pool list\`)`] : []),
      ...(next.kind === "node" ? ["Kind:     a self-hosted node in the owner's Tailscale tailnet: this machine must be on that tailnet to reach it"] : []),
      `Phone app: ${next.apps.length ? "this deployment's approval links open in the shipkey app" : next.kind === "node" ? "approvals happen in the shipkey app (set up with `shipkey-node invite`) or on the node's page" : "this deployment names no app; approvals happen on its page (the app opens that page)"}`,
      "",
      "Next: `ensure` asks for a grant and prints the approval link for the person."
    ].join("\n"));
  },

  async request(flags) {
    const cfg = config();
    let pending = waitingFor(cfg);
    let reused = false;
    if (pending && !flags.new) {
      const state = await collect(cfg);
      if (state.state === "issued") return commands.status(flags);
      reused = state.state === "pending";
      if (!reused) pending = null;
    } else pending = null;
    if (!pending) {
      const grant = grantFor(cfg);
      pending = await ask(cfg, {
        note: flags.note,
        why: whyFor(flags),
        capabilities: wantedCapabilities(flags),
        enrollCode: flags["enroll-code"] ?? process.env.SHIPKEY_ENROLL_CODE,
        renewWith: live(grant) ? grant : undefined
      });
    }
    if (pending.status === "approved") {
      // Inside the window the owner already approved: nothing to ask.
      const state = await collect(cfg);
      if (state.state === "issued") return commands.status(flags);
    }
    return showPending(cfg, pending, flags, reused);
  },

  async wait(flags, args) {
    // What to wait for, by its shape: a deploy approval, a pool change, a capability asked for here; else the grant.
    const what = args.join(" ").trim();
    const timeout = flags.timeout ?? "300";
    if (/(^|[^a-z0-9-])ca-[0-9a-f]{24}(?![0-9a-f])/.test(what)) return commands.deploy({ ...flags, wait: timeout }, args);
    const link = findLink(what, { loopback: true });
    const code = link?.kind === "grant" ? link.value : /[A-Z]/.test(what) ? checkCode(what) : null;   // a capability's name is lowercase
    if (code) {
      // The link a request here was given: which one it is, by its check code.
      const cfg = config();
      const plain = (value) => checkCode(value)?.replace("-", "");
      const same = (item) => plain(item?.code) === plain(code);
      if (same(waitingFor(cfg))) return commands.wait(flags, []);
      const asked = capabilityFiles(cfg).waiting.find(same);
      if (asked) return commands.wait(flags, [asked.name]);
      const change = read("pool-change.json");
      if (change?.issuer === cfg.issuer && same(change)) return poolCommands.wait(cfg, flags, [change.id]);
      throw new Failure("nothing_waits", `No request made here waits with the check code ${code} (\`status\` says what is held and what waits).`);
    }
    if (/^pc-[a-z0-9]+$/.test(what)) return poolCommands.wait(config(), flags, args);
    if (what) {
      const name = capabilityName(what, "wait [<approval link> | <deploy or pool change id> | <capability>] [--timeout <seconds>]");
      const cfg = config();
      const where = capFiles(name);
      const held = [read(where.grant), grantFor(cfg)?.capabilities?.held?.includes(name) ? grantFor(cfg) : null].some((item) => sameIssuer(cfg, item) && live(item));
      // `need` asks when nothing waits; waiting never does.
      if (!held && !sameIssuer(cfg, read(where.pending))) throw new Failure("nothing_waits", `Nothing waits for the capability ${name} here. Ask for it: need ${name} --why "<why now>"`);
      if (held) return commands.need(flags, [name]);
      const seconds = Number(timeout);
      const result = await waitFor(cfg, Number.isFinite(seconds) ? seconds : 300, { pending: read(where.pending), store: where.pending, into: where.grant });
      return result.state === "ended" ? report(cfg, result, flags) : commands.need(flags, [name]);
    }
    const cfg = config();
    const seconds = Number(flags.timeout ?? 300);
    const result = await waitFor(cfg, Number.isFinite(seconds) ? seconds : 300);
    return report(cfg, result, flags);
  },

  async ensure(flags) {
    const cfg = config();
    const mine = grantFor(cfg);
    const margin = Math.max(0, Number(process.env.SHIPKEY_RENEW_MINUTES ?? 60)) * 60_000;
    if (live(mine) && left(mine.expiresAt) > margin) return commands.status(flags);
    // Something already waits: its answer first.
    let result = await collect(cfg);
    const waited = result.state === "pending";
    // The person said no (or took the environment away): that is the answer, not a reason to ask once more.
    if (result.state === "ended" && ["rejected", "revoked"].includes(result.status)) return report(cfg, result, flags);
    if (result.state === "none" || result.state === "ended") {
      try {
        const pending = await ask(cfg, { note: flags.note, why: whyFor(flags), capabilities: wantedCapabilities(flags), enrollCode: flags["enroll-code"] ?? process.env.SHIPKEY_ENROLL_CODE, renewWith: live(mine) ? mine : undefined });
        result = pending.status === "approved" ? await collect(cfg) : { state: "pending", pending };
      } catch (error) {
        // A grant renews once with its token. The one in hand still works until it expires.
        if (error instanceof Failure && error.code === "already_renewed" && live(mine)) return commands.status(flags);
        throw error;
      }
    }
    const seconds = Number(flags.wait ?? 0);
    if (result.state === "pending" && seconds > 0) {
      if (!flags.json) process.stdout.write(`${showPendingText(cfg, result.pending, flags, waited).text}\n\nWaiting up to ${seconds} s for the decision…\n`);
      result = await waitFor(cfg, seconds);
      if (result.state === "pending") {
        // Shown above already; the exit code says it still waits.
        if (flags.json) return showPending(cfg, result.pending, flags, true);
        process.stdout.write("Still waiting. Run `wait` again once the person approved.\n");
        return 2;
      }
    }
    return report(cfg, result, flags, waited);
  },

  async status(flags) {
    const cfg = config({ required: false });
    if (!cfg.issuer) {
      say(flags, { setUp: false }, "Not set up. Ask the person for their shipkey issuer's address, then: setup --issuer https://<issuer>");
      return 0;
    }
    const mine = grantFor(cfg);
    const waiting = waitingFor(cfg);
    const summary = mine ? grantSummary(mine) : null;
    const lines = [
      `Issuer:   ${cfg.issuer}${cfg.name ? ` (${cfg.name})` : ""}`,
      `Gateway:  ${cfg.gateway ?? "not set"}`,
      `Environment name: ${cfg.env}${cfg.profile ? `, profile ${cfg.profile}` : ""}`
    ];
    if (summary) {
      lines.push(summary.live
        ? `Grant:    ${summary.id} (${summary.env}), live for ${duration(left(summary.expiresAt))} more${summary.renewUntil && left(summary.renewUntil) > 0 ? `; renews without the person for ${duration(left(summary.renewUntil))}` : ""}`
        : `Grant:    ${summary.id} expired; run \`ensure\``);
      if (summary.live) {
        if (summary.gatewayProviders.length) lines.push(`  gateway: ${summary.gatewayProviders.join(" ")}`);
        if (summary.services.length) lines.push(`  values:  ${summary.services.join(" ")} (exec --service <name>)`);
        if (summary.cloudflare) lines.push(`  cloudflare token: ${summary.cloudflare}`);
        if (summary.jwtAudiences.length) lines.push(`  jwt for: ${summary.jwtAudiences.join(" ")}`);
        if (summary.sealKeys.length) lines.push(`  seal keys: ${summary.sealKeys.join(" ")}`);
        for (const name of summary.capabilities) lines.push(`  capability ${name}: in the grant (the owner allowed it for this environment)`);
        for (const name of summary.capabilitiesChanged) lines.push(`  capability ${name}: changed since the owner allowed it; left out until approved again (need ${name} --why …)`);
      }
    } else lines.push("Grant:    none; run `ensure`");
    if (waiting) lines.push(`Waiting:  request ${waiting.id}, check code ${waiting.code}: ${approvalLink(cfg, waiting)}`);
    const caps = capabilityFiles(cfg);
    for (const held of caps.held) lines.push(`Capability ${held.name}: held for ${duration(left(held.expiresAt))} more (exec --cap ${held.name} -- <command>)`);
    for (const asked of caps.waiting) lines.push(`Waiting:  capability ${asked.name}, check code ${asked.code}: ${approvalLink(cfg, asked)}`);
    say(flags, {
      setUp: true, issuer: cfg.issuer, name: cfg.name, gateway: cfg.gateway, env: cfg.env, profile: cfg.profile,
      grant: summary,
      pending: waiting ? { id: waiting.id, code: waiting.code, link: approvalLink(cfg, waiting) } : null,
      capabilities: {
        held: caps.held.map((held) => ({ name: held.name, id: held.id, expiresAt: held.expiresAt })),
        waiting: caps.waiting.map((asked) => ({ name: asked.name, id: asked.id, code: asked.code, link: approvalLink(cfg, asked) }))
      }
    }, lines.join("\n"));
    return 0;
  },

  async gateway(flags, args) {
    const cfg = config();
    const grant = grantFor(cfg);
    const mine = live(grant) ? grant : null;
    const routes = gatewayRoutes(cfg, mine);
    let health = null;
    let token = null;
    if (args[0] === "check") {
      if (!cfg.gateway) throw new Failure("no_gateway", "The gateway's address is not set: setup --issuer <issuer> --gateway https://<gateway>");
      const answer = await http("GET", `${cfg.gateway}/healthz`).catch((error) => ({ status: 0, data: null, error }));
      health = answer.status === 200 && answer.data?.service === "shipkey-gateway" ? "up" : answer.status === 0 ? "unreachable" : "not_a_gateway";
      if (health === "up" && mine?.gatewayToken && routes.length) {
        // Any request tells whether the token passes: the gateway refuses a bad one itself, before any provider.
        const probe = await http("GET", `${cfg.gateway}/${routes[0].provider}/`, { headers: { authorization: `Bearer ${mine.gatewayToken}` } }).catch(() => null);
        const refused = ["grant_token_invalid", "grant_token_required", "grant_revoked"].includes(probe?.data?.error);
        token = !probe ? "unknown" : refused ? probe.data.error : "accepted";
      }
    }
    const lines = [`Gateway: ${cfg.gateway ?? "not set (setup --issuer <issuer> --gateway https://<gateway>)"}`];
    if (health) lines.push(`  ${health === "up" ? "it is up" : health === "unreachable" ? "it cannot be reached" : "this address does not answer as a shipkey gateway"}${token ? `; this grant's token: ${token}` : ""}`);
    if (!mine) lines.push("No live grant: run `ensure` first.");
    else if (!routes.length) lines.push("This grant has no gateway providers.");
    else {
      lines.push("", "Use the grant's gateway token as the API key and these as the base URLs (`exec -- <command>` sets them all):", "");
      for (const route of routes) lines.push(`  ${route.provider.padEnd(15)} ${route.baseVariable}=${route.baseUrl ?? "<gateway>/" + route.provider}${route.keyVariable ? `   key: ${route.keyVariable}` : ""}`);
    }
    say(flags, { gateway: cfg.gateway, health, token, routes }, lines.join("\n"));
    return health && health !== "up" ? 1 : token && token !== "accepted" && token !== "unknown" ? 1 : 0;
  },

  async env(flags) {
    const cfg = config();
    const grant = liveGrant(cfg);
    const values = await variables(cfg, grant, [flags.service].flat().filter(Boolean));
    const format = flags.format ?? "shell";
    const real = (name) => (flags.export || flags.write || !isSecret(name) ? values[name] : "<hidden>");
    const render = () => {
      if (format === "json") return `${JSON.stringify(Object.fromEntries(Object.keys(values).map((name) => [name, real(name)])), null, 2)}\n`;
      if (format === "dotenv") return Object.keys(values).map((name) => `${name}=${JSON.stringify(real(name))}\n`).join("");
      if (format === "shell") return Object.keys(values).map((name) => `export ${name}=${shellQuote(real(name))}\n`).join("");
      throw new Failure("usage", "--format shell, dotenv or json", 2);
    };
    if (flags.write) {
      const target = path.resolve(flags.write);
      fs.writeFileSync(target, render(), { mode: 0o600 });
      fs.chmodSync(target, 0o600);
      say(flags, { written: target, variables: Object.keys(values), expiresAt: grant.expiresAt }, `Wrote ${Object.keys(values).length} variables to ${target} (yours alone to read). They stop working at ${grant.expiresAt}; keep the file out of git.`);
      return 0;
    }
    process.stdout.write(render());
    if (!flags.export && format === "shell") process.stdout.write("# Values are hidden. Run a command with them: exec -- <command>   (or, in a shell: eval \"$(… env --export)\")\n");
    return 0;
  },

  async exec(flags, args) {
    const cfg = config();
    if (!args.length) throw new Failure("usage", "exec [--service <name>] [--cap <capability>] -- <command> [arguments]", 2);
    const grant = liveGrant(cfg);
    // A capability's own grant: its credentials over the grant's of the same name (its gateway token, its Cloudflare
    // token), and the values of a service it reads. One the environment's grant carries needs nothing more.
    const held = [];
    for (const name of [flags.cap ?? []].flat()) {
      const cap = capabilityName(name, "exec --cap <capability name> -- <command>");
      if (grant.capabilities?.held?.includes(cap)) continue;
      const own = read(capFiles(cap).grant);
      if (!sameIssuer(cfg, own) || !live(own)) {
        throw new Failure("no_capability", `This environment does not hold the capability ${cap}. Ask for it: need ${cap} --why "<why you need it now>"`, 3);
      }
      held.push(own);
    }
    const services = [flags.service].flat().filter(Boolean);
    const readBy = (service) => held.find((own) => Object.hasOwn(own.read?.keys ?? {}, service));
    const values = await variables(cfg, grant, services.filter((service) => !readBy(service)));
    for (const own of held) Object.assign(values, await variables(cfg, own, services.filter((service) => readBy(service) === own)));
    return new Promise((resolve) => {
      const child = spawn(args[0], args.slice(1), { stdio: "inherit", env: { ...process.env, ...values } });
      child.on("error", (error) => {
        process.stderr.write(`shipkey-agent: could not run ${args[0]}: ${error.code ?? error.message}\n`);
        resolve(127);
      });
      child.on("exit", (code, signal) => resolve(signal ? 128 : code ?? 1));
    });
  },

  async why(flags, args) {
    const cfg = config();
    const text = args.join(" ").replace(/\s+/g, " ").trim().slice(0, 500);
    if (!text) throw new Failure("usage", 'why "<why this environment needs keys now, in a sentence>"', 2);
    write("why.json", { why: text, at: new Date().toISOString() });
    // What already waits is explained now: the owner reads the reason before approving.
    const waiting = [waitingFor(cfg), ...capabilityFiles(cfg).waiting].filter(Boolean);
    const told = [];
    for (const pending of waiting) {
      const answer = await http("POST", `${cfg.issuer}/grants/${encodeURIComponent(pending.id)}/why`, {
        headers: { "x-grant-claim": pending.claim },
        body: { why: text }
      });
      told.push({ id: pending.id, capability: pending.capability ?? pending.name ?? null, ok: answer.status === 200, error: answer.status === 200 ? null : answer.data?.error ?? `http_${answer.status}` });
    }
    const lines = [`Saved: the next requests from here say "${text}" (for 12 hours).`];
    for (const item of told) {
      lines.push(item.ok
        ? `Told the owner about the waiting request ${item.id}${item.capability ? ` (capability ${item.capability})` : ""}.`
        : `Could not add it to ${item.id}: ${item.error}.`);
    }
    say(flags, { why: text, told }, lines.join("\n"));
    return told.every((item) => item.ok) ? 0 : 1;
  },

  async need(flags, args) {
    const cfg = config();
    const usage = 'need <capability> --why "<why this task needs it now>" [--title "<the task>"] [--max-usd <n> --services <a,b>] [--wait <seconds>]';
    const name = capabilityName(args[0], usage);
    const grant = grantFor(cfg);
    const mine = live(grant) ? grant : null;
    if (mine?.capabilities?.held?.includes(name)) {
      say(flags, { capability: name, status: "held", in: "grant", expiresAt: mine.expiresAt },
        `${name}: in this environment's grant (the owner allowed it for this environment). Use it: exec --cap ${name} -- <command>`);
      return 0;
    }
    const where = capFiles(name);
    const held = read(where.grant);
    if (sameIssuer(cfg, held) && live(held)) {
      say(flags, { capability: name, status: "held", in: "capability", expiresAt: held.expiresAt },
        `${name}: held for ${duration(left(held.expiresAt))} more. Use it: exec --cap ${name} -- <command>`);
      return 0;
    }
    const asked = read(where.pending);
    let result = sameIssuer(cfg, asked) ? await collect(cfg, { pending: asked, store: where.pending, into: where.grant }) : { state: "none" };
    const waited = result.state === "pending";
    if (result.state === "ended" && ["rejected", "revoked"].includes(result.status)) return report(cfg, result, flags);
    if (result.state === "none" || result.state === "ended") {
      // Its own reason, always: what the environment said about its grant does not explain this capability.
      const why = flags.why ? whyFor(flags) : null;
      if (!why) throw new Failure("usage", `${usage}\nThe owner reads the reason first: say what you are doing and why it needs ${name}.`, 2);
      if (!mine && !environmentKey()) {
        throw new Failure("no_grant", "A capability is asked for by an environment the owner knows: get the grant first (`ensure`), then ask again.", 3);
      }
      const pending = await ask(cfg, { capability: name, why, title: flags.title, spend: spendFor(flags), note: flags.note ?? `capability ${name}`, renewWith: mine ?? undefined, store: where.pending });
      result = pending.status === "approved" ? await collect(cfg, { pending, store: where.pending, into: where.grant }) : { state: "pending", pending };
    }
    const seconds = Number(flags.wait ?? 0);
    if (result.state === "pending" && seconds > 0) result = await waitFor(cfg, seconds, { pending: result.pending, store: where.pending, into: where.grant });
    if (result.state === "issued") {
      const got = read(where.grant);
      say(flags, { capability: name, status: "held", in: "capability", expiresAt: got?.expiresAt ?? null },
        `${name}: approved, held for ${duration(left(got?.expiresAt))}. Use it: exec --cap ${name} -- <command>`);
      return 0;
    }
    if (result.state === "pending") {
      const pending = result.pending;
      const link = approvalLink(cfg, pending);
      const shown = present(cfg, link, flags, [
        `${waited ? "Still waiting" : "Asked"} for the capability ${name} for "${pending.env}". Check code: ${pending.code}`,
        ...(pending.why ? [`The owner reads first: "${pending.why}"`] : []),
        "Give the person this link. They check the code and what the capability gives, and approve with their passkey:"
      ]);
      say(flags, { capability: name, status: "pending", id: pending.id, code: pending.code, link, opensIn: shown.opensIn, opened: shown.opened },
        `${shown.text}\n\n${waitHint(name)}`);
      return 2;
    }
    return report(cfg, result, flags);
  },

  async link(flags, args) {
    const cfg = config({ required: false });
    const text = args.join(" ");
    if (!text) throw new Failure("usage", "link <an approval link, a check code, a deploy approval id, or text that holds a link>", 2);
    let link = findLink(text, { loopback: true });
    if (!link && cfg.issuer) {
      const code = checkCode(text);
      const id = /^ca-[0-9a-f]{24}$/.test(text.trim()) ? text.trim() : null;
      if (code) link = parseLink(linkFor(cfg.issuer, "grant", code), { loopback: true });
      else if (id) link = parseLink(linkFor(cfg.issuer, "deploy", id), { loopback: true });
    }
    if (!link) {
      throw new Failure("not_a_link", cfg.issuer
        ? "That holds no shipkey approval link, check code or deploy approval id."
        : "That holds no shipkey approval link. (A bare check code or approval id needs `setup` first, to know the issuer.)");
    }
    const known = cfg.issuer ? { ...cfg } : { issuer: link.api, apps: [] };
    // Whether the app opens this link is the link's own issuer's to say, not the configured one's.
    if (!cfg.issuer || new URL(cfg.issuer).origin !== link.origin) {
      const about = await http("GET", `${link.origin}/.well-known/shipkey.json`).catch(() => null);
      known.issuer = link.api;
      known.apps = about?.status === 200 && Array.isArray(about.data?.apps) ? about.data.apps : [];
    }
    const what = link.kind === "grant" ? `A grant request, check code ${link.value}` : link.kind === "deploy" ? `A deploy approval, ${link.value}` : "A pairing link";
    const shown = present(known, link.url, flags, [`${what}, at ${link.api}.`, link.kind === "pair" ? "Give the person this link. Opened on their phone, it pairs the shipkey app with this issuer; they confirm with their passkey:" : "Give the person this link. They approve or reject it with their passkey:"]);
    say(flags, { kind: link.kind, value: link.value, issuer: link.api, link: link.url, opensIn: shown.opensIn, opened: shown.opened }, shown.text);
    return 0;
  },

  async deploy(flags, args) {
    const cfg = config({ required: false });
    const text = args.join(" ");
    let link = findLink(text, { loopback: true });
    if (!link && cfg.issuer && /^ca-[0-9a-f]{24}$/.test(text.trim())) link = parseLink(linkFor(cfg.issuer, "deploy", text.trim()), { loopback: true });
    if (!link || link.kind !== "deploy") throw new Failure("usage", "deploy <a deploy approval link (…/deploy#ca-…) or its id> [--wait <seconds>]", 2);
    const view = async () => {
      const answer = await http("POST", `${link.api}/ci/approvals/${link.value}`, { body: {} });
      if (answer.status !== 200 || !answer.data?.status) throw refuse(answer, "The issuer");
      return answer.data;
    };
    let approval = await view();
    const until = now() + Math.max(0, Number(flags.wait ?? 0)) * 1000;
    const interval = Math.max(0.05, Number(process.env.SHIPKEY_POLL_SECONDS) || 5) * 1000;
    while (approval.status === "pending" && now() + interval <= until) {
      await sleep(interval);
      approval = await view();
    }
    const words = {
      pending: "waits for the owner's passkey",
      approved: `is approved until ${approval.expiresAt}; the workflow gets its token the next time it asks. If the run already stopped waiting, start it again before then${/^[\w.-]+\/[\w.-]+$/.test(approval.repository ?? "") && /^\d+$/.test(approval.runId ?? "") ? ` (gh run rerun ${approval.runId} --failed -R ${approval.repository})` : ""}, unless a newer commit replaced it`,
      used: "was approved and its token was handed out",
      rejected: "was rejected; this commit gets no token (a new commit asks again)",
      lapsed: approval.decidedAt ? "was approved, but no run used it in time; run the workflow again to ask again" : "lapsed without an answer; run the workflow again to ask again"
    };
    const lines = [
      `Deploy approval ${approval.id} ${words[approval.status] ?? `is ${approval.status}`}.`,
      `  rule ${approval.rule}, ${approval.repository}@${String(approval.sha ?? "").slice(0, 12)} (${approval.ref})${approval.actor ? `, started by ${approval.actor}` : ""}`
    ];
    let shown = null;
    if (approval.status === "pending") {
      const about = await http("GET", `${link.origin}/.well-known/shipkey.json`).catch(() => null);
      shown = present({ issuer: link.api, apps: about?.status === 200 && Array.isArray(about.data?.apps) ? about.data.apps : [] }, link.url, flags, [...lines, "", "Tell the person a deploy waits for them, with this link. Do not look for another way to deploy.", waitHint(shellQuote(link.url))]);
    }
    say(flags, { ...approval, link: link.url, opensIn: shown?.opensIn ?? null }, shown?.text ?? lines.join("\n"));
    return approval.status === "pending" ? 2 : approval.status === "approved" || approval.status === "used" ? 0 : 1;
  },

  async app(flags) {
    const cfg = config({ required: false });
    const named = cfg.apps ?? [];
    const install = cfg.appUrl ?? APP_SOURCE;
    const lines = [
      "shipkey for iOS: approve what your agents ask for on your phone, with a passkey and Face ID.",
      "",
      cfg.appUrl
        ? `Install it (this deployment's link): ${cfg.appUrl}`
        : `There is no public App Store listing yet. The deployment's owner invites testers through TestFlight; the source, and how to build your own, is at ${APP_SOURCE}`,
      "",
      !cfg.issuer ? "No deployment is set up here yet (`setup --issuer …`), so nothing can be said about its links."
        : named.length
          ? `Your issuer (${new URL(cfg.issuer).host}) names an app (${named.join(", ")}): with that build installed, approval links open in the app and it uses your passkey directly.`
          : `Your issuer (${new URL(cfg.issuer).host}) names no app, so its links open its approval page. The app still opens them (scan or paste): it shows the issuer's own page inside the app. To approve natively, set APPLE_APP_IDS on the issuer to your build of the app.`,
      "",
      "Once it is installed: open any approval link on the phone, scan its QR code in the app, or paste the link or the check code on the app's first screen."
    ];
    const opened = flags.open ? opener(install) : null;
    const code = qr(install, flags);
    say(flags, { install, source: APP_SOURCE, issuerNamesApp: named.length > 0, apps: named, opened }, [...lines, ...(code ? ["", code] : [])].join("\n"));
    return 0;
  },

  async pair(flags) {
    const cfg = config();
    const link = linkFor(cfg.issuer, "pair");
    const page = await http("GET", link, { headers: { accept: "text/html" } });
    if (page.status !== 200 || !/<html/i.test(page.text)) {
      throw new Failure("no_pairing", `${new URL(cfg.issuer).host} has no pairing page (it answered ${page.status}). Pairing needs a newer issuer; until then the app is opened by an approval link.`);
    }
    const shown = present(cfg, link, flags, [
      `Pairing the shipkey app with ${cfg.name ? `${cfg.name} (${new URL(cfg.issuer).host})` : new URL(cfg.issuer).host}.`,
      "A paired phone is told when a request waits and lists what is waiting; every decision still needs the passkey.",
      "Give the person this link. On the phone it opens the app (0.2.0 or later), which asks for their passkey once:"
    ]);
    say(flags, { kind: "pair", issuer: cfg.issuer, link, opensIn: shown.opensIn, opened: shown.opened }, shown.text);
    return 0;
  },

  async pool(flags, args) {
    const [sub, ...rest] = args;
    const cfg = config();
    if (sub === "list" || sub === undefined) return poolCommands.list(cfg, flags);
    if (["add", "set", "remove"].includes(sub)) return poolCommands.propose(cfg, flags, sub);
    if (sub === "status" || sub === "wait") return poolCommands[sub](cfg, flags, rest);
    throw new Failure("usage", "pool list | add | set | remove | status [<id>] | wait [<id>] (see --help)", 2);
  },

  async "cloud-setup"(flags) {
    const platform = flags.platform ?? (process.env.CLAUDE_CODE_REMOTE === "true" ? "claude" : "generic");
    if (!Object.hasOwn(PLATFORMS, platform)) throw new Failure("usage", `cloud-setup --platform ${Object.keys(PLATFORMS).join("|")} [--ref <commit>]`, 2);
    const cfg = config({ required: false });
    const pin = await pinnedScript(flags.ref);
    const settings = {
      SHIPKEY_ISSUER: cfg.issuer ?? "https://<your issuer>",
      ...(cfg.gateway || !cfg.issuer ? { SHIPKEY_GATEWAY: cfg.gateway ?? "https://<your gateway>" } : {}),
      SHIPKEY_ENV: flags.env ?? `${platform === "generic" ? "agent" : platform}-cloud`,
      ...(cfg.profile ? { SHIPKEY_PROFILE: cfg.profile } : {})
    };
    if (!/^[a-z0-9][a-z0-9-]{0,62}$/.test(settings.SHIPKEY_ENV)) throw new Failure("invalid_env", "--env: lowercase letters, digits and dashes");
    const hosts = [...new Set([settings.SHIPKEY_ISSUER, settings.SHIPKEY_GATEWAY].filter((url) => url && !url.includes("<")).map((url) => new URL(url).host))];
    const plan = PLATFORMS[platform]({ install: installScript(pin, settings), settings, hosts, issuerHost: hosts[0] ?? "<your issuer's host>" });
    if (isNode(cfg)) plan.steps.unshift(TAILNET_STEP);
    say(flags, { platform, ref: pin.ref, files: pin.files, settings, hosts, ...plan }, renderPlan(platform, pin, plan));
    return 0;
  },

  // The issuer's MCP server (<issuer>/mcp) for a host the person uses: where its address and the environment key go.
  async mcp(flags) {
    const host = flags.host ?? "all";
    if (![...Object.keys(MCP_HOSTS), "all"].includes(host)) throw new Failure("usage", `mcp [--host ${Object.keys(MCP_HOSTS).join("|")}]`, 2);
    const cfg = config({ required: false });
    const url = `${cfg.issuer ?? "https://<your issuer>"}/mcp`;
    const shown = host === "all" ? Object.keys(MCP_HOSTS) : [host];
    const plans = Object.fromEntries(shown.map((name) => [name, MCP_HOSTS[name](url)]));
    const text = [
      `The issuer's MCP server: ${url}`,
      cfg.issuer ? "" : "No issuer is set up here: run setup --issuer <url> first, or put the person's issuer in its place.",
      "It asks, explains and waits; it never hands out a credential. The environment key, where it is set (SHIPKEY_ENV_KEY), tells it which environment asks.",
      "",
      ...shown.flatMap((name) => [`${plans[name].title}:`, ...plans[name].lines.map((line) => `  ${line}`), ""])
    ].filter((line, i, all) => line !== "" || all[i - 1] !== "").join("\n");
    say(flags, { url, hosts: plans }, text);
    return 0;
  },

  async forget(flags) {
    remove("grant.json");
    remove("pending.json");
    say(flags, { ok: true }, "Dropped the local grant and request. The grant itself lives until it expires; only its owner can revoke it (the issuer's page, Grants).");
    return 0;
  }
};

// Where each host takes the issuer's MCP server. The plugin declares the demo issuer's; a person with their own issuer
// sets SHIPKEY_ISSUER (Claude Code reads it in the plugin's .mcp.json) or adds a server of their own here. A declaration whose
// URL can fall back to the demo issuer never carries the environment key.
const MCP_HOSTS = {
  claude: (url) => ({
    title: "Claude Code",
    lines: [
      `The plugin's server follows SHIPKEY_ISSUER (set it in the environment Claude Code starts in, e.g. "env" in settings.json) and never sends the environment key, so it cannot reach the demo issuer.`,
      "In Claude Code on the web, the network secret for the issuer's host (cloud-setup) adds the environment key to the plugin's server.",
      "Elsewhere, to send the key, add a server of your own pinned to your issuer (.mcp.json, or ~/.claude.json for every project):",
      JSON.stringify({ mcpServers: { "shipkey-issuer": { type: "http", url, headers: { "x-cloud-env-key": "${SHIPKEY_ENV_KEY}" } } } })
    ]
  }),
  codex: (url) => ({
    title: "Codex (~/.codex/config.toml)",
    lines: ["[mcp_servers.shipkey]", `url = "${url}"`, 'bearer_token_env_var = "SHIPKEY_ENV_KEY"   # only where the variable is set']
  }),
  cursor: (url) => ({
    title: "Cursor (~/.cursor/mcp.json)",
    lines: [JSON.stringify({ mcpServers: { shipkey: { url, headers: { "x-cloud-env-key": "${env:SHIPKEY_ENV_KEY}" } } } })]
  }),
  gemini: (url) => ({
    title: "Gemini CLI (~/.gemini/settings.json)",
    lines: [JSON.stringify({ mcpServers: { shipkey: { httpUrl: url, headers: { "x-cloud-env-key": "$SHIPKEY_ENV_KEY" } } } })]
  }),
  chatgpt: (url) => ({
    title: "ChatGPT (developer mode: Settings, Apps, Create)",
    lines: [`MCP server URL: ${url}`, "Authentication: none. Every request still waits for the person's passkey."]
  })
};

function showPendingText(cfg, pending, flags, reused) {
  const link = approvalLink(cfg, pending);
  return {
    link,
    ...present(cfg, link, flags, [
      `${reused ? "A request already waits" : "Asked"} for a grant as "${pending.env}"${pending.profile ? ` (profile ${pending.profile})` : ""}. Check code: ${pending.code}`,
      "Give the person this link. They check that the code matches and approve with their passkey:"
    ])
  };
}

function showPending(cfg, pending, flags, reused) {
  const shown = showPendingText(cfg, pending, flags, reused);
  say(flags, { status: "pending", id: pending.id, env: pending.env, code: pending.code, link: shown.link, opensIn: shown.opensIn, opened: shown.opened }, `${shown.text}\n\n${waitHint()} An unanswered request lapses (a new environment's after about 30 minutes).`);
  return 2;
}

function report(cfg, result, flags, reused = true) {
  if (result.state === "issued") return commands.status(flags);
  if (result.state === "pending") return showPending(cfg, result.pending, flags, reused);
  if (result.state === "none") {
    say(flags, { status: "none" }, "Nothing waits. Run `ensure` (or `request`).");
    return 1;
  }
  const why = { rejected: "The person rejected the request.", lapsed: "The request lapsed without an answer.", revoked: "The environment was revoked." }[result.status]
    ?? result.message ?? `The request ended (${result.status}).`;
  say(flags, { status: result.status, message: why }, `${why} Do not ask again by yourself unless the person wants you to.`);
  return 1;
}

// ---------------------------------------------------------------------------------------------------------------

const BOOLEAN = new Set(["json", "open", "no-qr", "invert", "export", "new", "help", "version", "pause", "resume"]);

export function parseArgs(argv) {
  const flags = {};
  const args = [];
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === "--") {
      args.push(...argv.slice(i + 1));
      break;
    }
    if (!arg.startsWith("--") || arg.length < 3) {
      args.push(arg);
      continue;
    }
    const [name, inline] = arg.slice(2).split(/=(.*)/s);
    if (BOOLEAN.has(name)) flags[name] = true;
    else {
      const value = inline ?? argv[++i];
      if (value === undefined) throw new Failure("usage", `--${name} needs a value`, 2);
      flags[name] = Object.hasOwn(flags, name) ? [flags[name], value].flat() : value;
    }
  }
  return { flags, args };
}

const USAGE = `shipkey-agent ${VERSION}: grants, approval links and the gateway of a shipkey deployment, for a coding agent.

  setup --issuer <url> [--gateway <url>] [--provisioner <url>] [--env <name>] [--profile <name>] [--app-url <url>]
  ensure [--wait <seconds>] [--why <text>] [--capabilities <a,b>]
                                 a live grant: reuse, renew, collect or ask (prints the approval link)
  request [--why <text>] [--note <text>]   ask for a grant
  wait [<approval link> | <deploy or pool change id> | <capability>] [--timeout <seconds>]
                                 until the person decided (default: the grant); run it in the background
  why <text>                     why this environment asks: sent with the next requests and added to what waits
  need <capability> --why <text> [--title <text>] [--max-usd <n>] [--estimate-usd <n>] [--services <a,b>] [--wait <seconds>]
                                 a capability the grant leaves out, approved for this environment; one that spends
                                 says how much at most, and where
  status                         the deployment, the grant, capabilities, what waits
  gateway [check]                the gateway's base URLs for this grant
  exec [--service <name>] [--cap <capability>] -- <command>
  env [--export] [--format shell|dotenv|json] [--write <file>]
  link <link | check code | approval id | text>   an approval link the person can open, with a QR code
  deploy <link | id> [--wait <seconds>]            a deploy approval's state
  app                            how the person gets the shipkey app
  pair                           the link and QR code that pair the app with the issuer
  forget                         drop the local grant
  cloud-setup [--platform claude|codex|cursor|copilot|generic] [--ref <commit>] [--env <name>]
                                 what to add to a cloud environment's setup so every new container has shipkey
  mcp [--host claude|codex|cursor|gemini|chatgpt]
                                 the issuer's MCP server, and where a host takes it

  pool list                      the deployment's key pools (needs a live grant with the gateway)
  pool add --pool <name> --provider <route> --origin test|prod --id <member> --secret <gateway secret name>
           --kind plan|credit|paid [--account <a>] [--weight <n>] [--expires YYYY-MM-DD] [--credit <text>]
           [--window <text>] [--limit <text>] [--terms <url and date checked>] [--note <text>] [--reason <text>]
  pool set --pool <name> --id <member> [--kind …] [--weight …] [--expires …] [--pause|--resume] [--clear <field>] …
  pool remove --pool <name> --id <member>
  pool status [<id>] | pool wait [<id>] [--timeout <seconds>]
                                 a change waits for the person's passkey: give them the link it prints

  --json  --open  --no-qr  --qr-svg <file>  --invert
Exit codes: 0 done, 2 waiting for the person, 3 no live grant, 1 anything else.
${DOCS}
`;

export async function main(argv) {
  const [command, ...rest] = argv;
  let flags = {};
  try {
    // A command run by `exec` keeps its own flags: only what comes before the command is ours.
    const cut = command === "exec" ? rest.findIndex((arg, i) => arg === "--" || (!arg.startsWith("--") && rest[i - 1] !== "--service" && rest[i - 1] !== "--cap")) : -1;
    const parsed = parseArgs(cut >= 0 ? rest.slice(0, cut) : rest);
    flags = parsed.flags;
    const args = cut >= 0 ? rest.slice(rest[cut] === "--" ? cut + 1 : cut) : parsed.args;
    if (!command || command === "help" || command === "--help" || flags.help) {
      process.stdout.write(USAGE);
      return 0;
    }
    if (command === "--version" || command === "version") {
      process.stdout.write(`${VERSION}\n`);
      return 0;
    }
    if (!Object.hasOwn(commands, command)) throw new Failure("usage", `Unknown command "${command}". Run with --help.`, 2);
    return (await commands[command](flags, args)) ?? 0;
  } catch (error) {
    if (!(error instanceof Failure)) throw error;
    if (flags.json) process.stdout.write(`${JSON.stringify({ error: error.code, message: error.message })}\n`);
    else process.stderr.write(`shipkey-agent: ${error.message}\n`);
    return error.exit;
  }
}

if (process.argv[1] && fs.realpathSync(process.argv[1]) === fs.realpathSync(fileURLToPath(import.meta.url))) {
  main(process.argv.slice(2)).then((code) => { process.exitCode = code; }, (error) => {
    process.stderr.write(`shipkey-agent: ${error?.stack ?? error}\n`);
    process.exitCode = 1;
  });
}
