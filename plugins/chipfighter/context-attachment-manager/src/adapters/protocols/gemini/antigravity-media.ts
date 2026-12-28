// Antigravity replays native read_file results in Gemini history. Only edit the outgoing copy.
// A path is an opaque key from a tool call. Never open it, resolve it or include it in diagnostics.
import type { Lang } from "../../../core/lang.ts";
import { isGeminiPrompt } from "./rewrite.ts";
import type { InlinePayloads } from "./request-reader.ts";

type Json = Record<string, any>;
type Read = { part: Json; source: string; data: string; mime: string };

export function canReadMedia(request: Json): boolean {
  const config = request.toolConfig ?? request.tool_config;
  const choice = config?.functionCallingConfig ?? config?.function_calling_config;
  const allowed = choice?.allowedFunctionNames ?? choice?.allowed_function_names;
  if (String(choice?.mode).toUpperCase() === "NONE") return false;
  if (allowed != null && (!Array.isArray(allowed) || (allowed.length && !allowed.includes("read_file")))) return false;
  return Array.isArray(request.tools) && request.tools.some((tool: Json) => {
    const declarations = tool?.functionDeclarations ?? tool?.function_declarations;
    return Array.isArray(declarations) && declarations.some(d => d?.name === "read_file");
  });
}

function sourceOf(call: Json): string | null {
  const args = call.args;
  if (!args || typeof args !== "object") return null;
  const source = args.Path ?? args.path ?? args.file_path ?? args.filePath ?? args.absolute_path ?? args.absolutePath ?? args.AbsolutePath;
  // A relative name can refer to a different file after a working-directory change.
  if (typeof source !== "string" || !/^(?:[a-z]:[\\/]|\/(?![\\/]))/i.test(source)
    || /[\x00-\x1f\x7f]/.test(source) || source.split(/[\\/]/).includes("..")) return null;
  return /^[a-z]:/i.test(source) ? source.replaceAll("\\", "/").toLowerCase() : source;
}

// An adjacent singleton needs no id. Parallel calls need unique ids on both sides; never pair by position.
function matchResults(calls: Json[], result: Json | undefined): Json[] | null {
  if (!result || !["model", "user", "function"].includes(result.role) || !Array.isArray(result.parts)
    || result.parts.length !== calls.length || !result.parts.every((p: Json) =>
      p?.functionResponse?.response && !p.functionResponse.willContinue)) return null;
  const parts: Json[] = result.parts;
  if (calls.length === 1 && calls[0].id == null && parts[0].functionResponse.id == null) {
    return calls[0].name === parts[0].functionResponse.name ? parts : null;
  }
  const byId = new Map(parts.map(p => [p.functionResponse.id, p]));
  if (byId.size !== calls.length) return null;
  const ordered: Json[] = [];
  for (const call of calls) {
    const part = byId.get(call.id);
    if (!part || typeof call.id !== "string" || !call.id || call.name !== part.functionResponse.name) return null;
    ordered.push(part);
    byId.delete(call.id);
  }
  return ordered;
}

function mediaOf(part: Json, source: string, payloads?: InlinePayloads): Read | null {
  const fn = part.functionResponse;
  const output = fn.response?.output;
  if (Object.keys(part).length !== 1 || typeof output !== "string" || Object.keys(fn.response).length !== 1
    || fn.thoughtSignature || fn.error || !Array.isArray(fn.parts) || fn.parts.length !== 1) return null;
  const only = fn.parts[0];
  const inline = only?.inlineData;
  if (!inline || Object.keys(inline).some(k => k !== "data" && k !== "mimeType")) return null;
  const { data, mimeType: mime } = inline;
  if (mime === "video/mp4" ? !/\.mp4$/i.test(source)
    : !["audio/mpeg", "audio/mp3"].includes(mime) || !/\.mp3$/i.test(source)) return null;
  // App 2.40 requests both layers even for a silent MP4. The requested layers don't
  // describe the actual tracks. Keep ranges, references and unfamiliar metadata.
  if (Object.keys(only).length !== 1) {
    const meta = only.videoMetadata;
    const layers = meta?.contentLayers;
    const knownLayers = Array.isArray(layers) && layers[0] === "FRAMES"
      && (layers.length === 1 || (layers.length === 2 && layers[1] === "AUDIO"));
    if (mime !== "video/mp4" || Object.keys(only).length !== 3 || only.mediaProcessing !== "STATIC"
      || !knownLayers || Object.keys(meta).length !== 1) return null;
  }
  // Streamed markers are keyed by the same base64 digest for the whole request.
  // Only accept one if the reader holds its verified original.
  const stored = payloads?.get(data);
  if (typeof data !== "string" || !data || (stored?.length ?? data.length) % 4) return null;
  if (!stored && !/^[A-Za-z0-9+/]+={0,2}$/.test(data)) return null;
  return { part, source, data, mime };
}

function omit(part: Json, lang: Lang) {
  const fn = part.functionResponse;
  const note = lang === "zh"
    ? "[CAM 已省略先前读过的音视频。需要核对细节时，用 read_file 按原调用的路径重读。]"
    : "[CAM omitted previously read media. To check details, use read_file again with the original path.]";
  const output = fn.response.output ? fn.response.output + "\n" + note : note;
  return { functionResponse: { ...fn, response: { output }, parts: [] } };
}

export function foldReadMedia(contents: Json[], lang: Lang, payloads?: InlinePayloads) {
  const versions = new Map<string, Read>();
  const uncertain = new Set<string>();
  const eligible: Read[] = [];
  let pending: Read[] = [];
  let answered = false;
  let inTurn = false;
  for (const [index, content] of contents.entries()) {
    if (isGeminiPrompt(content)) {
      if (answered) eligible.push(...pending);
      pending = [];
      answered = false;
      inTurn = true;
      continue;
    }
    if (!inTurn || content?.role !== "model" || !Array.isArray(content.parts)) continue;
    const parts: Json[] = content.parts;
    const calls = parts.flatMap(p => p?.functionCall ? [p.functionCall] : []);
    if (!calls.length) {
      if (!parts.some(p => p?.functionResponse) && parts.some(p => !p?.thought && typeof p?.text === "string" && p.text.trim())) answered = true;
      continue;
    }
    // Text before another action was progress. Only a reply after the last tool
    // followed by a new user prompt can retire the current turn's media.
    answered = false;
    if (!calls.some(c => c.name === "read_file")) continue;
    const matches = matchResults(calls, contents[index + 1]);
    for (const [i, call] of calls.entries()) {
      if (call.name !== "read_file") continue;
      const source = sourceOf(call);
      if (!source) continue;
      // Extra arguments may select only a range. Preserve the previous complete result too.
      const keys = Object.keys(call.args).filter(key => key !== "toolSummary" || typeof call.args[key] !== "string");
      const read = matches && keys.length === 1 && mediaOf(matches[i], source, payloads);
      const previous = versions.get(source);
      // A failed or changed re-read restores all originals still present for this source.
      if (!read || (previous && (previous.mime !== read.mime || previous.data !== read.data))) {
        uncertain.add(source);
        continue;
      }
      versions.set(source, read);
      pending.push(read);
    }
  }
  const omitParts = new Set(eligible.filter(r => !uncertain.has(r.source)).map(r => r.part));
  if (!omitParts.size) return { contents, count: 0 };
  const next = contents.map(content => {
    if (!Array.isArray(content?.parts) || !content.parts.some((p: Json) => omitParts.has(p))) return content;
    return { ...content, parts: content.parts.map((part: Json) => omitParts.has(part) ? omit(part, lang) : part) };
  });
  return { contents: next, count: omitParts.size };
}
