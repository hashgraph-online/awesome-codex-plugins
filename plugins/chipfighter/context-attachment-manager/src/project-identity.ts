// Project tools never select a session, account or directory. The engine
// joins the host's own MCP claims with its current native main conversation.
import { isUtf8 } from "node:buffer";
import { createHash } from "node:crypto";
import { existsSync, lstatSync, realpathSync } from "node:fs";
import { isAbsolute, join, relative } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { isDeepStrictEqual } from "node:util";
import { agTurn, type GoogleSession } from "./adapters/antigravity/handoff-profile.ts";
import { nativeProject } from "./adapters/antigravity/native-project.ts";
import { ClaudeFetchBindings } from "./adapters/claude/fetch-binding.ts";
import { CodexProjectCalls } from "./adapters/codex/project-worker.ts";
import { unambiguousJson } from "./adapters/protocols/json-fields.ts";
import { readLines } from "./core/jsonl.ts";
import { LruCache } from "./core/memory.ts";
import type { ProjectIdentity } from "./core/project/types.ts";
import { THREAD_ID } from "./core/selection.ts";
import { nativeSession } from "./handoff-native.ts";
import type { Homes, Peer } from "./handoff-scope.ts";
import { identityHandler } from "./project-identity-rpc.ts";
import { AppAudio } from "./project-app-audio.ts";
import { ClaudeProjectPanel, type ProjectLauncher } from "./project-host-panel.ts";
export { projectIdentity } from "./project-identity-rpc.ts";

type Json = Record<string, any>;
const fields = new Map([
  ["cam_project_list", ["kind", "query", "offset"]],
  ["cam_project_read", ["id", "page", "firstLine", "lastLine", "start", "end", "frames", "sound", "track"]],
  ["cam_project_publish", ["file", "asset", "title"]],
  ["cam_project_decide", ["slot", "id", "base", "note"]],
]);
const record = (v: unknown): v is Json => !!v && typeof v === "object" && !Array.isArray(v);
const uuid = (v: unknown): v is string => typeof v === "string" && THREAD_ID.test(v);
const hash = (...parts: string[]) => createHash("sha256").update(JSON.stringify(["cam/project/v1", ...parts])).digest("hex");
function check(ok: unknown): asserts ok {
  if (!ok) throw Error("Project identity unavailable");
}

function physical(path: string) {
  check(isAbsolute(path) && !/^[\\/]{2}/.test(path) && !path.split(/[\\/]/).includes("..") &&
    (process.platform !== "win32" || /^[a-z]:[\\/]/i.test(path)) && lstatSync(path).isDirectory());
  const real = realpathSync.native(path);
  check(!relative(path, real));
  return real;
}

// Hooks or the App's planner may run before the native writer commits a
// complete line. Retry only missing evidence, never contradictory claims.
async function committed(resolve: () => ProjectIdentity | undefined) {
  const deadline = performance.now() + 1000;
  for (const delay of [0, 40, 80, 160, 280, 400]) {
    if (delay) {
      if (performance.now() + delay > deadline) break;
      await sleep(delay);
      check(performance.now() <= deadline);
    }
    const identity = resolve();
    if (identity) return identity;
  }
  throw Error("Project identity unavailable");
}

type AppRequest = { turn: string; account: string; step: number; epoch: number };
// The App supplies a conversation pair but no per-call identifier. Compare
// its current user step with the original Google request. The planner may
// have appended its next tool call before MCP runs, but never its result.
function appProject(home: string, session: string, request: AppRequest, name: string, args: Json, output?: string) {
  const context = nativeProject(home, session);
  if (!context) return;
  const file = join(context.logs, "transcript_full.jsonl");
  const before = lstatSync(file, { bigint: true, throwIfNoEntry: false });
  if (!before) return;
  check(before.isFile() && before.nlink === 1n && before.size <= 8n * 1024n ** 2n);
  let step = -1, turn = "";
  const size = Number(before.size);
  const end = readLines(file, 0, size, line => {
    check(isUtf8(line));
    const row = JSON.parse(line.toString());
    check(row.step_index === ++step && step < 20_000 && row.status === "DONE");
    if (output && step === request.step - 1) {
      check(row.type === "PLANNER_RESPONSE" && row.source === "MODEL" &&
        row.tool_calls?.length === 1 && row.tool_calls[0].name === "mcp_context-attachment-manager_" + name &&
        isDeepStrictEqual(row.tool_calls[0].args,args));
    } else if (output && step === request.step) {
      check(row.type === "GENERIC" && typeof row.content === "string" &&
        row.content.replaceAll("\r\n","\n").split("\n").at(-1) === output);
    } else if (step > request.step) {
      check(!output);
      check(step === request.step + 1 && row.type === "PLANNER_RESPONSE" && row.source === "MODEL" &&
        Array.isArray(row.tool_calls) && row.tool_calls.filter((call: Json) => {
          if (call.name !== "mcp_context-attachment-manager_" + name || !record(call.args)) return false;
          // The App removes its own short summary before calling MCP.
          const { toolSummary, ...input } = call.args;
          return (toolSummary === undefined || typeof toolSummary === "string") && isDeepStrictEqual(input, args);
        }).length === 1);
    } else if (row.type === "USER_INPUT") {
      check(row.source === "USER_EXPLICIT" && typeof row.content === "string");
      turn = agTurn(row.content);
    }
  });
  const after = lstatSync(file, { bigint: true });
  check(before.dev === after.dev && before.ino === after.ino);
  if (step < request.step || end !== size || before.size !== after.size ||
      before.ctimeNs !== after.ctimeNs || before.mtimeNs !== after.mtimeNs) return;
  check(turn === request.turn && isDeepStrictEqual(nativeProject(home, session), context));
  return context.project;
}

export class ProjectIdentities {
  private readonly audio = new AppAudio();
  private readonly root: string;
  readonly claude = new ClaudeFetchBindings();
  readonly panel: ClaudeProjectPanel;
  readonly handle: ReturnType<typeof identityHandler>;
  private readonly homes: Homes;
  private readonly google: GoogleSession;
  private readonly projects: string;
  private readonly prompts = new LruCache<{ id: string; account?: string; tools: boolean }>(256);
  private readonly completed = new LruCache<{ id: string; account: string; until: number }>(256);
  private readonly accounts = new LruCache<string>(512);
  private readonly codex = new CodexProjectCalls();
  // A conflict must survive eviction of the positive observation. Retain
  // only opaque turn hashes for these exceptional cases, for this engine.
  private readonly disputed = new Set<string>();
  private readonly app = new LruCache<AppRequest>(256);

  constructor(homes: Homes, google: GoogleSession, root: string, active = () => true, launch?: ProjectLauncher) {
    this.homes = homes;
    this.root = root;
    this.google = google;
    this.projects = join(root, "state", "projects", "v1");
    this.panel = new ClaudeProjectPanel(root, session => {
      check(active());
      const prompt = this.prompts.get(session) ?? this.completed.get(session);
      check(prompt?.account && (!("until" in prompt) || prompt.until > performance.now()));
      const view = nativeSession("claude", session, this.homes.claude);
      const last = view?.turns.at(-1);
      check(view?.owner?.user === prompt.account && last?.promptId === prompt.id &&
        (!("until" in prompt) || last.complete) && active());
      return physical(view.project);
    }, launch);
    this.handle = identityHandler(root, async input => {
      check(active());
      const identity = await this.resolve(input);
      check(active());
      return identity;
    });
  }

  // Only events already accepted by the Claude prompt endpoint.
  event({ session, event, promptId }: Json) {
    if (event === "prompt") {
      this.completed.delete(session);
      this.prompts.set(session, { id: promptId, tools: existsSync(this.projects) });
    } else if (event === "clear") {
      this.completed.delete(session);
      this.prompts.delete(session);
    } else {
      const current = this.prompts.get(session);
      if (!current || current.id !== promptId) return;
      this.prompts.delete(session);
      // A user can still click the panel after the reply finishes. This
      // short-lived observation can never satisfy a model's tool binding.
      if (event === "end" && current.account) this.completed.set(session,
        { id: current.id, account: current.account, until: performance.now() + 5 * 60_000 });
    }
  }

  // Called only with first-party peers verified by the proxy. Never retain
  // an authorization header, user text or any part of an uploaded file.
  observe(peer: Peer | null, json: Json) {
    if (!peer) {
      // A new App request whose main-conversation claims could not be
      // verified cannot reuse the previous observation of this session.
      const id = json?.userAgent === "antigravity" && json.request?.labels?.cascade_id;
      if (uuid(id)) this.app.delete(id);
      return;
    }
    if (!uuid(peer.session) || (peer.host !== "claude" && !existsSync(this.projects))) return;
    const { host, session, account, turn, step } = peer;
    if (host === "codex") {
      if (typeof turn !== "string" || !/^[\w.:@-]{1,256}$/.test(turn)) return;
      const key = hash(host, session, turn);
      if (this.disputed.has(key)) return;
      const previous = this.accounts.get(key);
      if (typeof account !== "string" || !/^[\w-]{1,180}$/.test(account) ||
          (previous !== undefined && previous !== account)) {
        this.accounts.delete(key);
        this.disputed.add(key);
      } else this.accounts.set(key, account);
      return;
    }
    if (host === "antigravity" && account && turn && step !== undefined && account === this.google.account)
      this.app.set(session, { turn, account, step, epoch: this.google.epoch });
    const prompt = host === "claude" && this.prompts.get(session);
    if (!prompt) return;
    try {
      const user = JSON.parse(json.metadata.user_id);
      const previous = prompt.account;
      check(user.session_id === session && uuid(user.account_uuid) && !user.agent_id && !user.parent_session_id &&
        unambiguousJson(json.metadata.user_id, user) &&
        (previous === undefined || previous === user.account_uuid));
      prompt.account = user.account_uuid;
    } catch { prompt.account = ""; }
  }

  prepareAudio(peer: Peer, json: Json) {
    const request = this.app.get(peer.session), home = this.homes.antigravity;
    if (!request || !home || peer.host !== "antigravity" || request.account !== peer.account) return null;
    return this.audio.prepare(this.root,peer,json,request.epoch,(project,args,output) => {
      const live = this.app.get(peer.session);
      return !!live && isDeepStrictEqual(request,live) && request.account === this.google.account &&
        request.epoch === this.google.epoch && appProject(home,peer.session,request,"cam_project_read",args,output) === project;
    });
  }

  private async resolve({ host, name, args, meta, owner }: Json): Promise<ProjectIdentity> {
    check(record(meta));
    // A changed input (even an extra identity field) also burns its binding.
    const call = meta["claudecode/toolUseId"];
    const bound = host === "claude" && this.claude.takeProject(owner, call, name, args);
    const allowed = fields.get(name);
    check(existsSync(this.projects) && allowed && record(args) &&
      Object.keys(args).every(key => allowed.includes(key)));
    if (host === "codex") {
      const session = meta.threadId, turn = meta["x-codex-turn-metadata"]?.turn_id;
      check(uuid(session) && typeof turn === "string");
      const key = hash(host, session, turn);
      const account = this.accounts.get(key);
      check(account);
      const identity = await this.codex.verify(this.homes.codex, name, args, meta, account);
      // A conflicting first-party observation may have revoked this turn
      // while its native history was being read.
      check(identity && this.accounts.get(key) === account && existsSync(this.projects));
      return identity;
    }
    if (host === "claude") {
      check(bound && !meta["claudecode/agentId"]);
      const { session, prompt: turn } = bound;
      const prompt = this.prompts.get(session);
      check(prompt?.tools && prompt.id === turn && prompt.account);
      const account = prompt.account;
      return committed(() => {
        check(bound.live() && this.prompts.get(session) === prompt && prompt.account === account);
        const view = nativeSession("claude", session, this.homes.claude);
        if (!view?.owner) return;
        check(view.owner.user === account);
        const latest = view.turns.at(-1);
        if (latest?.promptId !== turn) {
          check(!view.turns.some(t => t.promptId === turn));
          return;
        }
        check(!latest.complete && bound.live() && existsSync(this.projects));
        const actor = hash(host, account, view.owner.account);
        return { host, project: physical(view.project), actor, session, turn, call };
      });
    }
    const session = meta["antigravity.google/conversation_id"];
    check(host === "antigravity" && uuid(session) && meta["antigravity.google/root_conversation_id"] === session);
    const request = this.app.get(session);
    const home = this.homes.antigravity;
    check(home && request);
    return committed(() => {
      check(this.app.get(session) === request && request.account === this.google.account &&
        request.epoch === this.google.epoch && existsSync(this.projects));
      const project = appProject(home, session, request, name, args);
      if (project) {
        const who = { host, project, actor: hash(host, request.account), session, turn: request.turn };
        return name === "cam_project_read" ? this.audio.issue(who,args,request.step,request.epoch) : who;
      }
    });
  }
}
