// Discover Codex readers for omitted conversation history.
import { lastCompaction } from "../protocols/openai-responses/compaction.ts";
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, readdirSync, statSync, unlinkSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import type { Selection } from "../../core/selection.ts";
import { acceptsImageIds } from "../../core/session.ts";
import type { ThreadIndex } from "./thread-index.ts";

type Json = Record<string, any>;

export function historyScope(selection: Selection) {
  const fields = [selection.threadId, selection.autoSince, selection.autoAt];
  return createHash("sha256").update(JSON.stringify(fields)).digest("hex");
}

const legacyReaders = "cam_read_log/1";
const currentReaders = legacyReaders + "\ncam_read_audio/1";
export function announceReaders(dir: string) {
  const file = join(dir, "readers", String(process.pid));
  const renew = () => {
    try {
      mkdirSync(dirname(file), { recursive: true });
      writeFileSync(file, currentReaders, { mode: 0o600 });
    } catch { /* No advertisement on a read-only installation. */ }
  };
  renew();
  setInterval(renew, 30_000).unref();
  process.once("exit", () => { try { unlinkSync(file); } catch { /* Already gone. */ } });
}

export function liveReader(dir: string, audio: boolean) {
  const folder = join(dir, "readers");
  try {
    return readdirSync(folder).some(name => {
      if (!/^[1-9]\d{0,9}$/.test(name)) return false;
      try {
        const file = join(folder, name), stat = statSync(file);
        const age = Date.now() - stat.mtimeMs;
        if (!stat.isFile() || age < -1000 || age > 90_000 ||
           (stat.size !== currentReaders.length && (audio || stat.size !== legacyReaders.length))) return false;
        process.kill(+name, 0);
        const readers = readFileSync(file, "utf8");
        return readers === currentReaders || (!audio && readers === legacyReaders);
      } catch { return false; }
    });
  } catch { return false; }
}

// Codex can expose functions directly or through the current Code Mode
// declaration. Never use a mention in user, assistant or tool result text.
// A later additional_tools replaces the earlier list.
export function declaresTool(json: Json, match: (tool: Json) => boolean) {
  const added = json.input.findLast((i: Json) => i?.type === "additional_tools");
  const available = (t: Json) => match(t) ||
    (t?.type === "namespace" && t.name === "functions" && Array.isArray(t.tools) && t.tools.some(match));
  return (Array.isArray(json.tools) && json.tools.some(available)) ||
    (added?.role === "developer" && Array.isArray(added.tools) && added.tools.some(available));
}

// A heading with a malformed signature is distinct from a missing tool.
export function codeModeSignature(description: string, name: string) {
  const at = description.indexOf("### `" + name + "`");
  if (at < 0) return;
  const block = description.slice(at, at + 4096).split("\n### ")[0];
  const declaration = block.split("declare const tools: { " + name + "(args: {")[1];
  const fields = declaration?.match(/^([^{}]*)}\s*\)/)?.[1];
  const args: string[] = [];
  if (fields) {
    // Keep schema comments intact for each reader to check, including
    // bounds separated by commas inside a single /* ... */ comment.
    let start = 0;
    for (const token of fields.matchAll(/\/\*[\s\S]*?\*\/|[,;]/g)) {
      if (token[0].startsWith("/*")) continue;
      args.push(fields.slice(start, token.index).trim());
      start = token.index + 1;
    }
    const last = fields.slice(start).trim();
    if (last) args.push(last);
  }
  return { at, args };
}

// A slow MCP startup can introduce the namespace as an addition while
// a command is running. Require the entire chain back to the last complete
// declaration in both histories, as well as a running server.
export function deferredReader(json: Json, index: ThreadIndex, turn: string, dir: string, audio = false) {
  if (!declaresTool(json, t => {
    if (t?.type !== "custom" || t.name !== "exec") return false;
    return !audio || ((!t.namespace || t.namespace === "functions") && typeof t.description === "string" &&
      /\baudio\(/.test(t.description) && /\bALL_TOOLS\b/.test(t.description));
  })) return false;
  return matchingNamespace(json, index, turn, audio ? "audio" : "recent") && liveReader(dir, audio);
}

function matchingNamespace(json: Json, index: ThreadIndex, turn: string, mode: "recent" | "audio" | "image") {
  function notices(items: Json[], from: number, summaryEnd = 0) {
    const chain = [];
    const close = "\n</tools>";
    for (let i = items.length - 1; i >= from; i--) {
      const item = items[i];
      if (item?.type !== "message" || item.role !== "developer" || !Array.isArray(item.content)) continue;
      for (let j = item.content.length - 1; j >= 0; j--) {
        const part = item.content[j];
        if (part?.type !== "input_text" || typeof part.text !== "string" || !part.text.startsWith("<tools>")) continue;
        const text: string = part.text;
        const summary = i < summaryEnd;
        const meta = item.internal_chat_message_metadata_passthrough;
        const inner = meta?.turn_id;
        const source = mode === "image" ? inner ?? item.turn_id : inner;
        if (mode === "image") {
          const kind = meta?.content_item_kinds?.[j], origin = meta?.content_item_metadata?.[j]?.provenance;
          if ((item.turn_id != null && source !== item.turn_id) ||
              (kind != null && kind !== "tools.deferred_namespaces") ||
              (origin != null && (origin.type !== "tool" || origin.namespace !== "tool_search"))) return;
        }
        if (!(summary && source == null) && (!source || !index.turnNumbers.has(source))) return;
        if (!text.endsWith(close) || chain.length >= 64) return;
        const [open, kind, ...rows] = text.slice(0, -close.length).split("\n");
        if (open !== "<tools>" || !rows.length || rows.some(s => !s.startsWith("- "))) return;
        const full = kind === "Deferred tool namespaces:";
        if (!full && kind !== "Added deferred tool namespaces:" && kind !== "Removed deferred tool namespaces:") return;
        const name = "- mcp__codex_attachment_manager";
        const own = rows.filter(line => line.trimStart().startsWith(name));
        if (own.length > 1 || own.some(line => line !== name)) return;
        chain.push({ id: item.id, source, text, summary,
          enabled: own.length ? kind !== "Removed deferred tool namespaces:" : undefined });
        if (full) return chain;
      }
    }
  }

  // A rebuilt tools header can lack turn metadata. Only pair such notices
  // inside the matched replacement, never with the pre-compaction rollout.
  const marker = mode === "audio" ? -1 : lastCompaction(json.input, index.compaction?.marker);
  const wire = notices(json.input, mode === "recent" ? marker + 1 : 0, mode === "image" ? marker : 0);
  if (!wire || !wire.find(n => n.enabled !== undefined)?.enabled || index.turnNumbers.get(turn) !== index.turns) return false;
  const before = index.compaction?.before ?? 0;
  const items = index.items ?? [];
  const replacement = index.compaction?.replacement ?? [];
  const stored = mode === "image" ? notices([...replacement, ...items.slice(before)], 0, replacement.length)
    : notices(items, mode === "recent" ? before : 0);
  return !!stored && stored.length === wire.length && wire.every((n, i) => {
    const local = stored[i];
    const sameTurn = n.source === local.source || (n.summary && local.summary && (n.source == null || local.source == null));
    return sameTurn && n.text === local.text && (!n.id || !local.id || n.id === local.id);
  });
}

const imageNamespace = "mcp__codex_attachment_manager";
const imageNames = ["cam_view_image", imageNamespace + "__cam_view_image"];

// Codex may deliver a namespace change alongside unrelated developer
// instructions. A stale request must not reuse a superseded reader list.
export function changesReaderTools(item: Json): boolean {
  if (item?.type === "additional_tools") return true;
  if (item?.type !== "message" || item.role !== "developer") return false;
  const kinds = item.internal_chat_message_metadata_passthrough?.content_item_kinds;
  return (Array.isArray(kinds) && kinds.includes("tools.deferred_namespaces")) ||
    (Array.isArray(item.content) && item.content.some((p: Json) =>
      p?.type === "input_text" && typeof p.text === "string" && p.text.startsWith("<tools>")));
}

// Both early removal of copies and retirement after compaction require
// an actionable IDs schema. A broken declaration overrides discovery.
function imageDeclaration(json: Json, unique = false) {
  let declarations = 0, usable = 0, discoverable = false;
  const found = (valid: boolean) => {
    declarations++;
    if (valid) usable++;
    // With unique=true, visit every declaration, even after a match.
    return valid && !unique;
  };
  function direct(t: Json, deferred = false) {
    if (t?.type !== "function" || !imageNames.includes(t.name) ||
        (t.namespace != null && !(t.namespace === imageNamespace && t.name === imageNames[0]))) return false;
    return found((!unique || (!deferred && !t.defer_loading)) && acceptsImageIds(t.parameters));
  }
  declaresTool(json, t => {
    if (t?.type === "namespace" && t.name === imageNamespace && Array.isArray(t.tools))
      return t.tools.some((fn: Json) => fn?.name === imageNames[0] && direct(fn, !!t.defer_loading));
    if (t?.type !== "custom" || t.name !== "exec") return direct(t);
    if ((t.namespace && t.namespace !== "functions") || typeof t.description !== "string") return false;
    if (unique && t.defer_loading) return found(false);
    const description: string = t.description;
    if (/\bimage\(/.test(description) && /\bALL_TOOLS\b/.test(description)) discoverable = true;
    return imageNames.some(name => {
      const signature = codeModeSignature(description, name);
      if (!signature) return false;
      const { at, args } = signature;
      if (unique && description.indexOf("### `" + name + "`", at + 1) >= 0)
        return found(false);
      return found(/\bimage\(/.test(description.slice(0, at)) && args.length === 1 &&
        /^ids:\s*(?:string\[\]|Array<string>)(?: \/\* minItems: 1 \*\/)?$/.test(args[0]));
    });
  });
  return { available: usable > 0 && (!unique || declarations === 1), declared: declarations > 0, discoverable };
}

// Without a matching rollout and a live server, only an explicit,
// unambiguous declaration may authorize a generated-image replay.
export function hasGeneratedReader(json: Json, index?: ThreadIndex, turn?: string, dir?: string): boolean {
  if (!Array.isArray(json.input) || (json.tool_choice != null && json.tool_choice !== "auto")) return false;
  const { available, declared, discoverable } = imageDeclaration(json, true);
  return available || (!declared && discoverable && !!index && !index.readerToolsChanged && !!turn && !!dir &&
    matchingNamespace(json, index, turn, "recent") && liveReader(dir, false));
}

export function hasCompactionReader(json: Json, index: ThreadIndex, turn: string, dir: string): boolean {
  if (!Array.isArray(json.input) || (json.tool_choice != null && json.tool_choice !== "auto") ||
      !index.compaction?.marker || index.readerDisabled || !json.input.includes(index.compaction.marker) ||
      !index.requestTurn?.compactionThrough || index.requestAmbiguous ||
      index.turnNumbers.get(turn) !== index.turns ||
      index.requestTurn.disabled?.some(id => id.split("@")[0] === "codex-attachment-manager")) return false;
  const { available, declared, discoverable } = imageDeclaration(json);
  return available || (!declared && discoverable && !!dir && matchingNamespace(json, index, turn, "image") && liveReader(dir, false));
}

export function hasCopyReader(json: Json, index: ThreadIndex, turn: string, dir: string) {
  if (!Array.isArray(json.input) || (json.tool_choice != null && json.tool_choice !== "auto") ||
      index.readerDisabled || index.requestAmbiguous || index.turnNumbers.get(turn) !== index.turns ||
      index.requestTurn?.disabled?.some(id => id.split("@")[0] === "codex-attachment-manager")) return false;
  const explicit = Array.isArray(json.tools) ? json.tools.filter((tool: Json) =>
    tool?.type === "function" && !tool.namespace && imageNames.includes(tool.name)) : [];
  if (explicit.length) return explicit.length === 1 && acceptsImageIds(explicit[0].parameters);
  const { available, declared, discoverable } = imageDeclaration(json);
  // Copies retained by the client still need authorization in the live
  // suffix. A tool notice found only in a summary cannot retire them.
  return available || (!declared && discoverable && !!dir && matchingNamespace(json, index, turn, "recent") && liveReader(dir, false));
}
