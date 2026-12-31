// The App already loads its Code Assist profile at startup. Match its regular
// model traffic to that successful response without requesting any new scope,
// reading a login file or retaining bearer values. A fresh engine must see the
// bootstrap again. The consumer project alone is not proof of a signed-in App.
import { createHash, createHmac, randomBytes } from "node:crypto";
import type { IncomingHttpHeaders } from "node:http";
import { decodeBody } from "../../core/engine/transport.ts";
import { CORE_FETCH_REF_MARKER } from "../../core/request-index.ts";
import { THREAD_ID } from "../../core/selection.ts";
import type { Peer } from "../../core/handoff/native.ts";
import type { ForwardRoute } from "../../core/routes.ts";
import { agFetchName, agPrompt } from "../protocols/gemini/handoff.ts";
import { appAllows, knownAppParts } from "../protocols/gemini/antigravity-parts.ts";
import { unambiguousJson } from "../protocols/json-fields.ts";

type Json = Record<string, any>;
export const profileLimit = 256 * 1024;
export const agTurn = (raw: string) => createHash("sha256").update(raw).digest("hex");
const generation = /^\/v1internal:(?:streamGenerateContent|generateContent)(?:\?alt=sse)?$/;
const projectName = (s: unknown): s is string => typeof s === "string" && /^[a-z][a-z0-9-]{4,62}[a-z0-9]$/.test(s);

function mainRequest(body: Json) {
  const { request, requestId, requestType, userAgent, model } = body;
  if (requestType !== "agent" || userAgent !== "antigravity" || typeof requestId !== "string" ||
      typeof model !== "string" || !/^gemini-[a-z0-9.-]+$/i.test(model) || body.contents != null ||
      !Array.isArray(request?.contents) || !Array.isArray(request.tools)) return null;
  const [kind, session, time, trajectory, offset, ...rest] = requestId.split("/");
  const labels = request.labels;
  if (rest.length || kind !== "agent" || !THREAD_ID.test(session) || !THREAD_ID.test(trajectory) || !/^\d{13}$/.test(time) ||
      !/^[1-9]\d{0,6}$/.test(offset) || labels?.cascade_id !== session || labels.root_cascade_id !== session ||
      labels.trajectory_id !== trajectory || labels.last_step_index !== String(Number(offset) - 1) ||
      !/^CORTEX_TRAJECTORY_SOURCE_(?:AGENT_API|IDE|APP)$/.test(labels.trajectory_source)) return null;
  const tools = request.tools.flatMap((t: Json) => t?.functionDeclarations ?? []).filter((f: Json) => f?.name === agFetchName);
  const config = request.toolConfig?.functionCallingConfig;
  if (tools.length !== 1 || typeof tools[0].description !== "string" || !tools[0].description.includes(CORE_FETCH_REF_MARKER) ||
      !appAllows(request, new Set([agFetchName])) || request.tool_config || request.toolConfig?.function_calling_config ||
      config && (config.mode && config.mode !== "AUTO" || config.allowedFunctionNames?.length || config.allowed_function_names !== undefined)
      || !knownAppParts(request.contents)) return null;
  const wire = agPrompt(request.contents);
  return wire && { session, turn:agTurn(wire.raw), step:Number(offset) - 1 };
}

export class GoogleSession {
  // An ephemeral equality check between requests, discarded on engine exit.
  readonly #key = randomBytes(32);
  #bound?: { account: string; tag: string };
  #epoch = 0;
  get account() { return this.#bound?.account; }
  // Project tools must observe a fresh model request after every bootstrap,
  // including a refresh that resolves to the same consumer project.
  get epoch() { return this.#epoch; }

  private tag(route: ForwardRoute, headers: IncomingHttpHeaders) {
    const auth = headers.authorization;
    if (route.platform !== "antigravity" || route.protocol !== "https:" || route.port !== 443 ||
        !/^(?:daily-)?cloudcode-pa\.googleapis\.com$/.test(route.host) || headers.origin ||
        headers["x-api-key"] || headers["x-goog-api-key"] || headers["x-cam-session"] ||
        typeof auth !== "string" || !/^Bearer (?!sk-)\S+$/.test(auth)) return null;
    return createHmac("sha256",this.#key).update(route.host).update("\0").update(auth).digest("hex");
  }

  bootstrap(route: ForwardRoute, headers: IncomingHttpHeaders) {
    if (route.url !== "/v1internal:loadCodeAssist") return null;
    const tag = this.tag(route,headers);
    if (!tag) return null;
    const epoch = ++this.#epoch;
    this.#bound = undefined;
    return (status: number, response: Buffer, encoding?: string) => {
      if (epoch !== this.#epoch || status !== 200 || response.length > profileLimit) return;
      try {
        const raw = decodeBody(response,encoding,profileLimit);
        const profile = raw && JSON.parse(raw.toString("utf8"));
        const project = profile?.cloudaicompanionProject;
        if (projectName(project) && profile.gcpManaged === false && profile.isWorkspaceUser === false)
          this.#bound = { account:agTurn(project), tag };
      } catch { /* missing or unfamiliar profile */ }
    };
  }

  peer(route: ForwardRoute, headers: IncomingHttpHeaders, body: Json, bufferedText?: string): Peer | null {
    try {
      if (!this.#bound || !generation.test(route.url)) return null;
      const tag = this.tag(route,headers);
      if (!tag) return null;
      // A changed login also revokes outgoing transfers to Codex until the
      // App confirms the new profile through its own normal bootstrap.
      if (tag !== this.#bound.tag || !projectName(body?.project) || agTurn(body.project) !== this.account) {
        this.#bound = undefined;
        return null;
      }
      // A streamed body already passed this check. Do not open an offer for
      // duplicate keys that would later prevent a safe buffered rewrite.
      if (bufferedText !== undefined && !unambiguousJson(bufferedText, body)) return null;
      const request = mainRequest(body);
      return request && {host:"antigravity", account:this.account, ...request};
    } catch { return null; }
  }
}
