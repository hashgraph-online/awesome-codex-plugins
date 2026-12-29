// Recovery is local to one interactive ChatGPT thread in this engine. No changes to the
// user's endpoint, plugin settings or transcript. Keep neither request data nor errors.
import { constants } from "node:http2";
import { LruCache } from "../../core/memory.ts";
import { upstreamKey, type Target } from "../../core/engine/upstream.ts";
import type { Lang } from "../../core/lang.ts";
import { hasUnsafeInteger, type ParsedBody } from "../../core/engine/transport.ts";
import { effectiveSelection } from "./selection.ts";
import { readVerifiedThreadHistory } from "./thread-index.ts";
import { managedThread } from "./ws-input.ts";

type Incident = { until: number; notice: "pending" | "sending" | "sent"; keepSelection?: boolean };
type Failures = { since: number; count: number; incident?: Incident };
const WINDOW = 5 * 60_000;
const PAUSE = 2 * 60_000;

type Link =
  | { mode: "normal"; minimum?: number; until?: number }
  | { mode: "fresh" | "probe"; until: number }
  | { mode: "http1"; until: number; wait: number; probeAt?: number };
type Result = "failure" | "cancel" | "unknown-cancel" | "complete" | "cut";
const COOLDOWN = 30_000;
const MAX_COOLDOWN = 120_000;
const MAX_ISOLATION = 5 * 60_000;

export class CodexRecovery {
  private threads = new LruCache<Failures>(128);
  private notices = new LruCache<Incident>(128);
  private links = new LruCache<Link>(128);

  // Decide at dispatch, after request preparation. Only a new client request
  // can test a connection. A protocol reset never disables attachment selection.
  connection(thread: string, target: Target, now = Date.now()) {
    const key = thread + "|" + upstreamKey(target);
    let link = this.links.get(key);
    if (!link || (link.until !== undefined && now >= link.until)) {
      link = { mode: "normal" };
      this.links.set(key, link);
    }
    // Claim the probe synchronously. Other requests can continue over HTTP/1
    // but neither their results nor results from older generations can win.
    const current = link;
    const probe = current.mode === "fresh" ||
      (current.mode === "http1" && current.probeAt !== undefined && now >= current.probeAt);
    const owner: Link = probe ? { mode: "probe", until: current.until } : current;
    if (probe) this.links.set(key, owner);
    const options: Pick<Target, "http1Only" | "h2Connection"> = current.mode === "normal" ? { h2Connection: current.minimum }
      : probe ? { h2Connection: "fresh" } : { http1Only: true };
    let settled = false;
    const headers = (at = Date.now()) => {
      if (!settled && current.mode !== "probe" && this.links.get(key) === owner) this.record(thread, false, at);
    };
    const finish = (result: Result, details: Record<string, unknown>, at = Date.now()) => {
      if (settled || current.mode === "probe" || this.links.get(key) !== owner) return;
      settled = true;
      if (probe) this.links.set(key, current);
      const reset = result === "failure" && details.proto === "h2" &&
        details.rstCode === constants.NGHTTP2_PROTOCOL_ERROR && details.resetSource !== "local";
      if (current.mode === "http1" && !probe) {
        // Start cooling down only after a full transfer. Successes never
        // extend the deadline. An unusable fallback merits an earlier probe.
        if (result === "complete") current.probeAt ??= at + current.wait;
        if (result === "failure" || result === "cut") current.probeAt = Math.min(current.probeAt ?? Infinity, at + 5000);
      } else if (result === "complete" && current.mode !== "normal" &&
          details.proto === "h2" && typeof details.connectionId === "number") {
        this.links.set(key, { mode: "normal", minimum: details.connectionId, until: at + MAX_ISOLATION });
      } else if (result === "complete" && current.mode !== "normal" && details.proto === "http/1.1") {
        // The new handshake did not negotiate H2. Keep this result local.
        this.links.set(key, { mode: "http1", until: current.until, wait: COOLDOWN, probeAt: at + COOLDOWN });
      } else if (current.mode === "http1") {
        const wait = result === "cancel" ? current.wait : Math.min(MAX_COOLDOWN, current.wait * 2);
        this.links.set(key, { mode: "http1", until: current.until, wait,
          probeAt: result === "cancel" ? at : undefined });
      } else if (reset || (current.mode === "fresh" && result === "unknown-cancel")) {
        this.record(thread, false, at);
        this.links.set(key, current.mode === "normal"
          ? { mode: "fresh", until: at + MAX_ISOLATION }
          : { mode: "http1", until: at + MAX_ISOLATION, wait: COOLDOWN });
      } else if (result === "failure" && this.record(thread, true, at)) {
        this.links.delete(key);
        return true;
      }
    };
    return { options, headers, finish };
  }

  // The next user message may arrive after the transport has already recovered.
  pending(thread: string, now = Date.now()) {
    const incident = this.notices.get(thread);
    if (incident && incident.notice === "pending" && now < incident.until + 13 * 60_000) return incident;
  }

  active(thread: string, now = Date.now()) {
    const entry = this.threads.get(thread);
    if (entry?.incident && now >= entry.incident.until) {
      this.threads.delete(thread);
      return;
    }
    return entry?.incident;
  }

  // Count terminal failures of distinct client requests, never the transport's internal
  // attempts. A valid HTTP response, even a provider error, breaks the streak.
  record(thread: string, failed: boolean, now = Date.now()) {
    if (this.active(thread, now)) return;
    if (!failed) { this.threads.delete(thread); return; }
    let entry = this.threads.get(thread);
    if (!entry || now - entry.since > WINDOW) {
      entry = { since: now, count: 0 };
      this.threads.set(thread, entry);
    }
    if (++entry.count === 3) {
      entry.incident = { until: now + PAUSE, notice: "pending" };
      this.notices.set(thread, entry.incident);
      return true;
    }
  }
}

// A recovery attempt may skip automatic selection, never a manual exclusion. Check
// again after compression, while the original input is still available for normal handling.
export function canPause(thread: string, sessions: string, dir: string) {
  try {
    const selection = effectiveSelection(thread, sessions, dir);
    return selection.auto === true && !Object.keys(selection.unchecked).length &&
      managedThread(sessions, thread) === true;
  } catch { return false; }
}

// The one optional message is fixed application text. Only the outbound copy gets it.
// A tool result, a constrained response, a disabled turn or an uncertain owner must not
// be asked to produce a user-facing aside.
export function recoveryNotice(parsed: Pick<ParsedBody, "json" | "text">, thread: string, turn: string,
  sessions: string, lang: Lang, limit: number): Buffer | undefined {
  try {
    const { json, text } = parsed;
    if (!Array.isArray(json.input) || json.previous_response_id ||
        json.input.findLast((item: any) => item?.role !== "developer")?.role !== "user" ||
        (json.text?.format?.type && json.text.format.type !== "text") || json.response_format ||
        (json.tool_choice && !["auto", "none"].includes(json.tool_choice)) || hasUnsafeInteger(text)) return;
    const history = readVerifiedThreadHistory(sessions, thread);
    const start = history.findLastIndex(row => row.type === "event_msg" && row.payload.type === "task_started");
    if (start < 0 || history[start].payload.turn_id !== turn) return;
    const contexts = history.slice(start).filter(row => row.type === "turn_context");
    if (!contexts.length || !contexts.every(({ payload }) => payload.turn_id === turn &&
        Array.isArray(payload.disabled_plugin_ids) && payload.disabled_plugin_ids.every((id: unknown) =>
          typeof id === "string" && id.split("@")[0] !== "codex-attachment-manager"))) return;
    const message = lang === "zh"
      ? "CAM 状态通知。若回复格式允许，请在正常答复中顺带告知用户，CAM 刚才连续转发失败，已为本对话临时切换连接，自动附件处理可能短暂停用。只提醒这一次。"
      : "CAM status update. If the requested format permits, mention once in your reply that CAM switched connections after repeated forwarding failures in this chat. Automatic attachment processing may have paused briefly.";
    const note = { type: "message", role: "developer", content: [{ type: "input_text", text: message }] };
    const raw = Buffer.from(JSON.stringify({ ...json, input: [...json.input, note] }));
    if (raw.length <= limit) return raw;
  } catch { /* The notice is optional. */ }
}
