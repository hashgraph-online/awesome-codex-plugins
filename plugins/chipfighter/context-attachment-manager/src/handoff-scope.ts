// Project, profile and host evidence. Only direct, signed-in first-party requests.
// Login files are never opened. Any profile replacement or update invalidates
// both bindings, even if it was only a routine credential refresh.
import { lstatSync, readFileSync, realpathSync } from "node:fs";
import type { IncomingHttpHeaders } from "node:http";
import { isAbsolute, join, relative } from "node:path";
import { CLAUDE_HOST, claudeIdentity } from "./adapters/claude/engine.ts";
import { CODEX_BASE, UPSTREAM_HOST, requestIdentity } from "./adapters/codex/engine.ts";
import { nativeOwner } from "./adapters/codex/native-boundary.ts";
import { claudeSelectionDirOf, dataDir, selectionDirOf } from "./core/paths.ts";
import { THREAD_ID, autoDefaultSince, readSelection, withAutoDefault } from "./core/selection.ts";
import { seal, type Host, type Pair } from "./core/handoff/store.ts";
import type { NativeSession, Peer } from "./core/handoff/native.ts";
import type { ForwardRoute } from "./proxy.ts";

export type Homes = { codex: string; claude: string; antigravity?: string };
export type { Peer };
const valid = (s: unknown): s is string => typeof s === "string" && /^[a-zA-Z0-9_-]{1,180}$/.test(s);

export function handoffPeer(route: ForwardRoute, headers: IncomingHttpHeaders, ws = false): Peer | null {
  return providerPeer(route,headers,ws,false);
}

// Project tools can run on a resumed main thread. The automatic visual
// handoff still requires observing the initial user prompt.
export function projectPeer(route: ForwardRoute, headers: IncomingHttpHeaders, ws = false): Peer | null {
  return providerPeer(route,headers,ws,true);
}

function providerPeer(route: ForwardRoute, headers: IncomingHttpHeaders, ws: boolean, project: boolean): Peer | null {
  if (route.protocol && route.protocol !== "https:" || route.port && route.port !== 443 ||
      headers["x-api-key"] || headers.origin || typeof headers.authorization !== "string" ||
      !headers.authorization.startsWith("Bearer ")) return null;
  if (route.host === UPSTREAM_HOST && route.url === CODEX_BASE + "responses" && !route.platform) {
    if (/^Bearer sk-/i.test(headers.authorization)) return null;
    const { threadId, turnId, forkedFrom, parentThreadId, subagentKind, turnTrigger } = requestIdentity(headers);
    const account = headers["chatgpt-account-id"];
    if (!threadId || !THREAD_ID.test(threadId) || (!ws && (!turnId || !THREAD_ID.test(turnId))) ||
        !valid(account) || forkedFrom || parentThreadId || subagentKind || (!project && turnTrigger)) return null;
    try {
      const meta = JSON.parse(String(headers["x-codex-turn-metadata"]));
      if ([meta.thread_id, meta.session_id, headers["thread-id"]].some(id => id != null && id !== threadId)) return null;
      if (project && (headers["x-openai-subagent"] != null || !nativeOwner(threadId,meta,turnId ?? undefined))) return null;
    } catch { return null; }
    return { host: "codex", session: threadId, account, turn: turnId ?? undefined };
  }
  if (!project && !ws && route.host === CLAUDE_HOST && route.platform === "claude" && /^Bearer sk-ant-oat[0-9]+-/.test(headers.authorization)
      && /^\/v1\/messages(?:\?beta=true)?$/.test(route.url)) {
    const { sessionId, agentId } = claudeIdentity(headers);
    if (sessionId && THREAD_ID.test(sessionId) && !agentId && headers["x-claude-code-session-id"] === sessionId)
      return { host: "claude", session: sessionId };
  }
  return null;
}

// Profile generations are only revocation evidence. Require a separate native
// user + workspace match for Codex, and a host-bound Claude account UUID.
export function profileStamp(homes: Homes, pair: Pair = "claude", root?: string) {
  return (["codex", pair] as const).map(host => {
    const dir = homes[host];
    if (!dir) throw Error("missing profile");
    if (!isAbsolute(dir) || !lstatSync(dir).isDirectory()) throw Error("missing profile");
    if (host === "antigravity") {
      if (!root || !lstatSync(join(dir,"antigravity")).isDirectory() || !lstatSync(join(dir,"config")).isDirectory())
        throw Error("missing App profile");
      const file = join(dir,"config","mcp_config.json");
      const info = lstatSync(file,{bigint:true});
      if (!info.isFile() || info.nlink !== 1n || info.size > 1024n * 1024n) throw Error("invalid App config");
      const server = JSON.parse(readFileSync(file,"utf8")).mcpServers?.["context-attachment-manager"];
      const target = server?.env?.CAM_DATA_DIR ?? dataDir({});
      if (server?.env?.CAM_HOST !== host || server.disabled || !isAbsolute(target) || relative(root,target))
        throw Error("inactive App integration");
      const install = lstatSync(join(dir,"antigravity","installation_id"),{bigint:true});
      if (!install.isFile() || !install.ino || install.nlink !== 1n || !install.size) throw Error("invalid App profile");
      return [realpathSync.native(dir), install.dev, install.ino, install.birthtimeNs, install.ctimeNs,
        info.dev, info.ino, info.ctimeNs].join(":");
    }
    const info = lstatSync(join(dir, host === "codex" ? "auth.json" : ".credentials.json"), { bigint: true });
    if (!info.isFile() || !info.ino || info.nlink !== 1n || !info.size) throw Error("invalid profile");
    return [realpathSync.native(dir), info.dev, info.ino, info.size, info.birthtimeNs, info.mtimeNs, info.ctimeNs].join(":");
  });
}

export function actorFor(peer: Peer, session: Pick<NativeSession,"owner"|"step">, key: Buffer, json: Record<string, any>) {
  const owner = session.owner;
  if (json.tool_choice != null && json.tool_choice !== "auto" && json.tool_choice?.type !== "auto") return null;
  if (peer.host === "codex") {
    if (!owner || !valid(peer.account) || owner.account !== peer.account) return null;
    return seal(key, "codex", owner.user, owner.account);
  }
  if (peer.host === "antigravity")
    return owner && peer.account && peer.step === session.step ? seal(key,"antigravity",peer.account) : null;
  if (!Array.isArray(json.tools) || !json.tools.some((t: any) =>
    t?.name === "mcp__plugin_codex-attachment-manager_codex_attachment_manager__cam_view_image")) return null;
  try {
    const meta = JSON.parse(json.metadata.user_id);
    if (meta.session_id !== peer.session || !THREAD_ID.test(meta.account_uuid) ||
        meta.parent_session_id || meta.agent_id || !owner || owner.user !== meta.account_uuid) return null;
    return seal(key, "claude", owner.user, owner.account);
  } catch { return null; }
}

export function selectionProof(root: string, host: Host, session: string, view: NativeSession) {
  if (host === "antigravity") return ["automatic"];
  const dir = host === "codex" ? selectionDirOf(root) : claudeSelectionDirOf(root);
  const selection = withAutoDefault(readSelection(session, dir), view.startedAt ?? null, autoDefaultSince(dir));
  if (selection.threadId !== session || !selection.auto || selection.inheritedFrom) throw Error("inactive selection");
  return [selection.autoAt, selection.autoSince, Object.keys(selection.unchecked).sort()];
}
