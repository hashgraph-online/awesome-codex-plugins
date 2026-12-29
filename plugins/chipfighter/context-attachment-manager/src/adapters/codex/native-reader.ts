// Recover audio already in this conversation. Project file access uses cam_listen.
import type { Lang } from "../../core/lang.ts";
import type { ThreadIndex } from "./thread-index.ts";
import { codeModeSignature, declaresTool, deferredReader } from "./history-readers.ts";

type Json = Record<string, any>;
const names = ["cam_read_audio", "mcp__codex_attachment_manager__cam_read_audio"];
const forward = 'const c = result.content[0]; c.type === "audio" ? audio(c) : text(c.text)';

export function nativeToolFor(lang: Lang) {
  return {
    name: names[0], title: lang === "zh" ? "回听对话音频" : "Replay conversation audio",
    description: lang === "zh"
      ? "按 ID 回听本对话中省略的音频，每次最多 4 MiB。WAV 可同时传 startMs 和 endMs 指定毫秒区间，MP3 仅支持整段。Code Mode 按类型转发音频、状态或错误信息。" + forward
      : "Replay omitted conversation audio by ID, up to 4 MiB. For WAV excerpts, pass both startMs and endMs in milliseconds. MP3 requires full playback. In Code Mode, forward audio, status or errors by type. " + forward,
    inputSchema: { type: "object", additionalProperties: false, required: ["id"], properties: {
      id: { type: "string" }, startMs: { type: "integer", minimum: 0 }, endMs: { type: "integer", minimum: 1 },
    } },
    annotations: { readOnlyHint: true },
  };
}

export function hasNativeReader(json: Json, index: ThreadIndex, turn: string, dir: string): boolean {
  if (!Array.isArray(json.input) || (json.tool_choice != null && json.tool_choice !== "auto")) return false;
  let declared = false;
  const available = declaresTool(json, t => {
    if (!t || (t.namespace && (t.type !== "custom" || t.namespace !== "functions"))) return false;
    if (t.type === "function" && names.includes(t.name)) {
      declared = true;
      const { properties: p, required, type } = t.parameters ?? {};
      return type === "object" && Array.isArray(required) && required.length === 1 && required[0] === "id" &&
        p?.id?.type === "string" && p.startMs?.type === "integer" && p.endMs?.type === "integer" &&
        Object.keys(p.id).every(k => k === "type" || k === "description") &&
        ["startMs", "endMs"].every((k, i) => (p[k].minimum == null || p[k].minimum === i) &&
          Object.keys(p[k]).every(name => ["type", "minimum", "description"].includes(name))) &&
        Object.keys(p).length === 3;
    }
    if (t.type !== "custom" || t.name !== "exec" || typeof t.description !== "string") return false;
    const description: string = t.description;
    return names.some(name => {
      const signature = codeModeSignature(description, name);
      if (!signature) return false;
      declared = true;
      const { at, args } = signature;
      // Some hosts render JSON Schema constraints as inline TS comments.
      const bound = (key: "startMs" | "endMs") => {
        const field = key + "?: number";
        const min = nativeToolFor("en").inputSchema.properties[key].minimum;
        return args.includes(field) || args.includes(field + " /* minimum: " + min + " */");
      };
      return /\baudio\(/.test(description.slice(0, at)) && args.length === 3 &&
        args.includes("id: string") && bound("startMs") && bound("endMs");
    });
  });
  // A mismatched direct signature overrides weaker evidence from a namespace.
  return available || (!declared && deferredReader(json, index, turn, dir, true));
}
