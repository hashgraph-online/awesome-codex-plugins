// Discover Codex readers for omitted conversation history.
import { lastCompaction } from "../protocols/openai-responses/compaction.ts";
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, readdirSync, statSync, unlinkSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import type { Selection } from "../../core/selection.ts";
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

function liveReader(dir: string, audio: boolean) {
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

  function notices(items: Json[], from: number) {
    const chain = [];
    const close = "\n</tools>";
    for (let i = items.length - 1; i >= from; i--) {
      const item = items[i];
      if (item?.type !== "message" || item.role !== "developer" || !Array.isArray(item.content)) continue;
      for (let j = item.content.length - 1; j >= 0; j--) {
        const part = item.content[j];
        if (part?.type !== "input_text" || typeof part.text !== "string" || !part.text.startsWith("<tools>")) continue;
        const text: string = part.text;
        const source = item.internal_chat_message_metadata_passthrough?.turn_id;
        if (!source || !index.turnNumbers.has(source) || !text.endsWith(close) || chain.length >= 64) return;
        const [open, kind, ...rows] = text.slice(0, -close.length).split("\n");
        if (open !== "<tools>" || !rows.length || rows.some(s => !s.startsWith("- "))) return;
        const full = kind === "Deferred tool namespaces:";
        if (!full && kind !== "Added deferred tool namespaces:" && kind !== "Removed deferred tool namespaces:") return;
        const name = "- mcp__codex_attachment_manager";
        const own = rows.filter(line => line.trimStart().startsWith(name));
        if (own.length > 1 || own.some(line => line !== name)) return;
        chain.push({ id: item.id, source, text,
          enabled: own.length ? kind !== "Removed deferred tool namespaces:" : undefined });
        if (full) return chain;
      }
    }
  }

  // Codex can retain the original tool notices before the compaction marker.
  // For audio, compare their complete chain with the original rollout too.
  const wire = notices(json.input, audio ? 0 : lastCompaction(json.input, index.compaction?.marker) + 1);
  if (!wire || !wire.find(n => n.enabled !== undefined)?.enabled || index.turnNumbers.get(turn) !== index.turns) return false;
  const stored = notices(index.items ?? [], audio ? 0 : index.compaction?.before ?? 0);
  return !!stored && stored.length === wire.length && wire.every((n, i) => {
    const local = stored[i];
    return n.source === local.source && n.text === local.text && (!n.id || !local.id || n.id === local.id);
  }) && liveReader(dir, audio);
}

export function hasCopyReader(json: Json, index: ThreadIndex, turn: string, dir: string) {
  if (json.tool_choice != null && json.tool_choice !== "auto") return false;
  const explicit = Array.isArray(json.tools) && json.tools.some((tool: Json) => {
    const required = tool?.parameters?.required, ids = tool?.parameters?.properties?.ids;
    return tool?.type === "function" && !tool.namespace &&
      ["cam_view_image", "mcp__codex_attachment_manager__cam_view_image"].includes(tool.name) &&
      tool.parameters?.type === "object" && Array.isArray(required) && required.length === 1 && required[0] === "ids" &&
      ids?.type === "array" && ids.items?.type === "string";
  });
  return explicit || deferredReader(json, index, turn, dir);
}
