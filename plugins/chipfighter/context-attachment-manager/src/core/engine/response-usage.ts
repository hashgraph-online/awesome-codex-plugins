// A passive observer for a successful upstream response. The caller owns the stream
// and calls finish only on successful delivery. No response text leaves this module.
export type ResponseUsage = {
  inputTokens: number;
  cachedTokens?: number;
  outputTokens?: number;
  cacheWriteTokens?: number;
};
type Json = Record<string, any>;
type Format = "responses" | "chat" | "messages";
type Observer<T = ResponseUsage> = {
  push(chunk: Uint8Array): void;
  finish(): T | undefined;
  abort(): void;
};

const record = (value: unknown): value is Json => !!value && typeof value === "object" &&
  (Object.getPrototypeOf(value) === Object.prototype || Object.getPrototypeOf(value) === null);
const count = (value: unknown): value is number => Number.isSafeInteger(value) && (value as number) >= 0;
const clean = (v: Json) => v.error == null && v.incomplete_details == null;

// OpenAI includes reads in input. Only its protocol-specific details object
// supplies a cache count. In particular, do not infer a miss from its absence.
function openAI(usage: unknown, chat = false): ResponseUsage | undefined {
  if (!record(usage)) return;
  const inputTokens = chat ? usage.prompt_tokens : usage.input_tokens;
  const outputTokens = chat ? usage.completion_tokens : usage.output_tokens;
  const details = chat ? usage.prompt_tokens_details : usage.input_tokens_details;
  if (!count(inputTokens) || (outputTokens !== undefined && !count(outputTokens))) return;
  if (usage.total_tokens !== undefined && (!count(usage.total_tokens) || usage.total_tokens < inputTokens ||
      (outputTokens !== undefined && inputTokens + outputTokens !== usage.total_tokens))) return;
  const result: ResponseUsage = { inputTokens };
  if (outputTokens !== undefined) result.outputTokens = outputTokens;
  if (details != null) {
    if (!record(details)) return;
    if (Object.hasOwn(details, "cached_tokens")) {
      if (!count(details.cached_tokens) || details.cached_tokens > inputTokens) return;
      result.cachedTokens = details.cached_tokens;
    }
  }
  return result;
}

// Shared by HTTP JSON, SSE response.completed and the already matched WS response.
export function completedResponse(response: unknown): response is Json {
  return record(response) && response.status === "completed" && clean(response) &&
    (response.type === undefined || response.type === "response") &&
    (response.object === undefined || response.object === "response");
}

export function completedUsage(response: unknown): ResponseUsage | undefined {
  if (completedResponse(response)) return openAI(response.usage);
}

// Messages reports base input, cache reads and cache writes separately.
// If a component is absent, we cannot reconstruct the full input denominator.
function anthropic(usage: unknown): ResponseUsage | undefined {
  if (!record(usage)) return;
  const { input_tokens: base, cache_read_input_tokens: cachedTokens,
    cache_creation_input_tokens: cacheWriteTokens, output_tokens: outputTokens } = usage;
  if (!count(base) || !count(cachedTokens) || !count(cacheWriteTokens) ||
      (outputTokens !== undefined && !count(outputTokens))) return;
  const inputTokens = base + cachedTokens + cacheWriteTokens;
  if (!count(inputTokens)) return;
  return { inputTokens, cachedTokens, cacheWriteTokens, ...(outputTokens !== undefined ? { outputTokens } : {}) };
}

const stopped = (reason: unknown) => reason === "stop" || reason === "tool_calls" || reason === "function_call";
const ended = (reason: unknown) => reason === "end_turn" || reason === "stop_sequence" || reason === "tool_use";
const message = (v: unknown): v is Json =>
  record(v) && v.type === "message" && v.role === "assistant" && clean(v) &&
  (v.status === undefined || v.status === "completed");
function whole(format: Format, v: Json): ResponseUsage | undefined {
  if (!clean(v) || (v.status !== undefined && v.status !== "completed")) return;
  if (format === "responses") return completedUsage(v);
  if (format === "messages") return message(v) && ended(v.stop_reason) ? anthropic(v.usage) : undefined;
  if (v.object === "chat.completion" && Array.isArray(v.choices) && v.choices.length &&
      v.choices.every((c: Json) => stopped(c?.finish_reason))) return openAI(v.usage, true);
}

// JSON.parse silently overwrites duplicate fields. Reject ambiguous objects,
// including escaped spellings of a key. Skip quoted values without rescanning.
export function parseResponseObject(text: string): Json {
  const value = JSON.parse(text);
  if (!record(value)) throw Error();
  const stack: Set<string>[] = [];
  const tokens = /[{}"]/g, delimiter = /["\\]/g, colon = /\s*:\s*/y, decimal = /-?\d+[.eE]/y;
  let keys = 0;
  for (let token = tokens.exec(text); token; token = tokens.exec(text)) {
    if (token[0] === "{") {
      if (stack.length >= 64) throw Error();
      stack.push(new Set());
    } else if (token[0] === "}") stack.pop();
    else {
      delimiter.lastIndex = tokens.lastIndex;
      while (delimiter.exec(text)?.[0] === "\\") delimiter.lastIndex++;
      tokens.lastIndex = colon.lastIndex = delimiter.lastIndex;
      if (!colon.test(text)) continue;
      const raw = text.slice(token.index + 1, tokens.lastIndex - 1);
      const key = raw.includes("\\") ? JSON.parse(text.slice(token.index, tokens.lastIndex)) : raw;
      const seen = stack.at(-1)!;
      if (++keys > 16384 || seen.has(key)) throw Error();
      seen.add(key);
      // Reject fractional/exponent spellings that could round to an integer or zero.
      decimal.lastIndex = colon.lastIndex;
      if (key.endsWith("_tokens") && decimal.test(text)) throw Error();
    }
  }
  return value;
}

// Keep only validated numbers between events. A later error, duplicate or
// unfinished frame cancels the entire observation, even after a completion.
class Events {
  result?: ResponseUsage;
  start?: ResponseUsage;
  created = false;
  chatStopped = false;
  done = false;

  accept(format: Format, event: string, data: string) {
    if (this.done) throw Error();
    if (data === "[DONE]") {
      if (event || !this.result || format === "messages") throw Error();
      this.done = true;
      return;
    }
    const v = parseResponseObject(data);
    if (!clean(v) || (event && event !== v.type) || (v.status != null && v.status !== "completed")) throw Error();
    if (format === "responses") {
      if (this.result || typeof v.type !== "string" || !v.type.startsWith("response.") ||
          ["response.failed", "response.incomplete", "response.cancelled", "response.error"].includes(v.type) ||
          (v.response && (!clean(v.response) || ["failed", "incomplete", "cancelled"].includes(v.response.status)))) throw Error();
      if (v.type === "response.created") {
        if (this.created) throw Error();
        this.created = true;
      }
      if (v.type === "response.completed") {
        this.result = completedUsage(v.response);
        if (!this.result) throw Error();
      }
    } else if (format === "chat") {
      if (this.result || v.object !== "chat.completion.chunk" || !Array.isArray(v.choices) || v.choices.length > 1) throw Error();
      if (v.choices.length) {
        const choice = v.choices[0];
        if (this.chatStopped || choice?.index !== 0) throw Error();
        if (choice.finish_reason != null) {
          if (!stopped(choice.finish_reason)) throw Error();
          this.chatStopped = true;
        }
      }
      if (v.usage != null) {
        this.result = openAI(v.usage, true);
        if (!this.chatStopped || !this.result) throw Error();
      }
    } else if (v.type === "message_start") {
      if (this.start || !message(v.message) || v.message.stop_reason != null) throw Error();
      this.start = anthropic(v.message.usage);
      if (!this.start) throw Error();
    } else if (v.type === "message_delta") {
      if (!this.start || this.result || !ended(v.delta?.stop_reason) || !count(v.usage?.output_tokens)) throw Error();
      const { output_tokens, ...rest } = v.usage;
      const first = this.start;
      if (output_tokens < (first.outputTokens ?? 0) ||
          ("input_tokens" in rest && rest.input_tokens !== first.inputTokens - first.cachedTokens! - first.cacheWriteTokens!) ||
          ("cache_read_input_tokens" in rest && rest.cache_read_input_tokens !== first.cachedTokens) ||
          ("cache_creation_input_tokens" in rest && rest.cache_creation_input_tokens !== first.cacheWriteTokens)) throw Error();
      this.result = { ...first, outputTokens: output_tokens };
    } else if (v.type === "message_stop") {
      if (!this.result || v.usage != null) throw Error();
      this.done = true;
    } else if (v.type !== "ping" && (!this.start || this.result ||
        !["content_block_start", "content_block_delta", "content_block_stop"].includes(v.type))) throw Error();
  }
}

// One bounded JSON document or SSE frame at a time. Also cap cumulative
// decoding work, even for a stream of tiny keepalives. No stream listeners,
// queue, decompression, asynchronous work or backpressure on the proxy.
const FRAME = 512 * 1024;
export const RESPONSE_LIMIT = 8 * 1024 * 1024;
export function responseUsage(path: string, headers: Record<string, string | string[] | undefined>): Observer | undefined {
  const format = /\/responses$/.test(path) ? "responses" : /\/chat\/completions$/.test(path) ? "chat" :
    /\/messages$/.test(path) ? "messages" : undefined;
  const type = headers["content-type"], encoding = headers["content-encoding"], length = headers["content-length"];
  if (!format || typeof type !== "string" || (encoding !== undefined && encoding !== "identity")) return;
  const events = new Events();
  return observeResponseBody(type, {
    accept: (event, data) => events.accept(format, event, data),
    json: value => whole(format, value),
    finish: () => events.done || format === "responses" ? events.result : undefined,
  }, length);
}

// The cache sampler and audio delivery have separate state and success criteria.
// Only the bounded UTF-8, JSON and SSE framing is shared.
export function observeResponseBody<T>(type: string, sink: {
  accept(event: string, data: string): void;
  json(value: Json): T | undefined;
  finish(): T | undefined;
}, length?: string | string[]): Observer<T> | undefined {
  const mime = /^(application\/json|text\/event-stream)(?:\s*;\s*charset\s*=\s*(?:utf-8|"utf-8"))?$/i.exec(type.trim());
  if (!mime) return;
  const sse = mime[1].toLowerCase() === "text/event-stream";
  const limit = sse ? RESPONSE_LIMIT : FRAME;
  if (length !== undefined && (typeof length !== "string" || !/^\d+$/.test(length) ||
      Number(length) > limit)) return;
  const expected = length === undefined ? undefined : Number(length);
  const decoder = new TextDecoder("utf-8", { fatal: true });
  let active = true;
  let total = 0, frame = 0, fields = 0, frames = 0;
  let line = "", event = "", data = "", cr = false;
  const abort = () => { active = false; line = event = data = ""; };
  function endLine() {
    if (!line) {
      if (data) {
        if (++frames > 32768) throw Error();
        sink.accept(event, data.slice(0, -1));
      } else if (event) throw Error();
      event = data = "";
      fields = frame = 0;
    } else {
      if (++fields > 4096) throw Error();
      const index = line.indexOf(":");
      const key = index < 0 ? line : line.slice(0, index);
      const value = index < 0 ? "" : line.slice(index + 1).replace(/^ /, "");
      if (key === "data") data += value + "\n";
      else if (key === "event") {
        if (event || !value) throw Error();
        event = value;
      } else if (key !== "" && key !== "id" && key !== "retry") throw Error();
    }
    line = "";
  }
  function consume(text: string) {
    if (!sse) { data += text; return; }
    if (!text) return;
    let start = cr && text.startsWith("\n") ? 1 : 0;
    cr = text.endsWith("\r");
    const breaks = /\r\n?|\n/g;
    breaks.lastIndex = start;
    for (let end = breaks.exec(text); end; end = breaks.exec(text)) {
      const piece = text.slice(start, end.index);
      frame += Buffer.byteLength(piece) + end[0].length;
      if (frame > FRAME) throw Error();
      line += piece;
      endLine();
      start = breaks.lastIndex;
    }
    const tail = text.slice(start);
    frame += Buffer.byteLength(tail);
    if (frame > FRAME) throw Error();
    line += tail;
  }
  return {
    abort,
    push(chunk) {
      if (!active) return;
      try {
        total += chunk.byteLength;
        if (total > limit || (expected !== undefined && total > expected)) return abort();
        for (let i = 0; i < chunk.byteLength; i += 16384)
          consume(decoder.decode(chunk.subarray(i, i + 16384), { stream: true }));
      } catch { abort(); }
    },
    finish() {
      if (!active) return;
      try {
        if (!total || (expected !== undefined && total !== expected)) return;
        consume(decoder.decode());
        if (!sse) return sink.json(parseResponseObject(data));
        if (line || fields) return;
        return sink.finish();
      } catch { return; }
      finally { abort(); }
    },
  };
}
