// One observer per HTTP Responses attempt. The caller separately checks the
// status code and full delivery to the client before committing the result.
import { createGunzip } from "node:zlib";
import {
  completedResponse, completedUsage, observeResponseBody, parseResponseObject,
  RESPONSE_LIMIT, type ResponseUsage,
} from "./response-usage.ts";

type Result = { ok: boolean; usage?: ResponseUsage };
type Observer = {
  push(chunk: Uint8Array): void;
  finish(): Promise<Result>;
  abort(): void;
};

function responses(requireOpening: boolean) {
  let id: string | undefined, result: Result | undefined;
  let created = false, done = false;

  // Only response IDs belong to this namespace. Events, output items and
  // previous responses have independent IDs.
  function match(value: unknown) {
    if (value === undefined) return;
    if (typeof value !== "string" || !value.trim() || value.length >= 512 || (id && id !== value)) throw Error();
    id = value;
  }
  function complete(response: unknown): Result {
    if (!completedResponse(response) || (id && response.id !== id)) throw Error();
    match(response.id);
    const usage = completedUsage(response);
    return usage ? { ok: true, usage } : { ok: true };
  }
  return {
    json(value: Record<string, unknown>) {
      if (value.object === "response") return complete(value);
    },
    accept(event: string, data: string) {
      if (done) throw Error();
      if (data === "[DONE]" && !event && result) { done = true; return; }
      if (result) throw Error();
      const v = parseResponseObject(data);
      if (typeof v.type !== "string" || !v.type.startsWith("response.") || (event && event !== v.type) ||
          /\.(?:failed|incomplete|cancelled|canceled|error)$/.test(v.type) ||
          v.error != null || v.incomplete_details != null) throw Error();
      match(v.response_id);
      const response = v.response;
      match(response?.id);
      if (v.type === "response.completed") {
        if (v.status != null && v.status !== "completed") throw Error();
        result = complete(response);
        return;
      }
      if (v.type === "response.created") {
        if (created || (requireOpening && (!response?.id || response.status !== "in_progress"))) throw Error();
        created = true;
      }
      if (requireOpening && !created) throw Error();
      if (response !== undefined && (!response || typeof response !== "object" || Array.isArray(response) ||
          response.error != null || response.incomplete_details != null)) throw Error();
      for (const status of [v.status, response?.status]) {
        if (status != null && status !== "in_progress" && status !== "queued") throw Error();
      }
    },
    finish: () => requireOpening && !created ? undefined : result,
  };
}

export function audioCompletion(contentType: string | undefined, contentEncoding: string | undefined): Observer {
  // The official streaming endpoint can omit Content-Type. In that case
  // accept only SSE with a matching opening and terminal response identity.
  const type = contentType === undefined ? "text/event-stream" : contentType;
  const body = typeof type === "string" ? observeResponseBody(type, responses(contentType === undefined)) : undefined;
  if (!body || (contentEncoding !== undefined && contentEncoding !== "identity" && contentEncoding !== "gzip"))
    return { push() {}, abort() {}, async finish() { return { ok: false }; } };

  // The observer never pauses the HTTP stream. Give up if decompression falls
  // behind, exceeds either byte budget, or fails to consume the entire body.
  const gzip = contentEncoding === "gzip" ? createGunzip() : undefined;
  let input = 0, output = 0, pending = 0, stopped = false, finishing = false;
  function abort() {
    stopped = true;
    body?.abort();
    gzip?.destroy();
  }
  const closed = gzip && new Promise<void>(resolve => {
    gzip.once("close", resolve);
    gzip.once("error", abort);
    gzip.on("data", (bytes: Buffer) => {
      output += bytes.length;
      if (output > RESPONSE_LIMIT) abort();
      else body.push(bytes);
    });
  });
  return {
    abort,
    push(chunk) {
      if (stopped || !chunk.byteLength) return;
      if (finishing) return abort();
      if (!gzip) return body.push(chunk);
      input += chunk.byteLength;
      if (input > RESPONSE_LIMIT || gzip.writableLength + chunk.byteLength > 512 * 1024 || ++pending > 8192)
        return abort();
      gzip.write(chunk, () => { pending--; });
    },
    async finish() {
      if (stopped || finishing) return { ok: false };
      finishing = true;
      if (gzip) {
        gzip.end();
        await closed;
        if (!gzip.readableEnded || !gzip.writableFinished || gzip.bytesWritten !== input) abort();
      }
      return body.finish() ?? { ok: false };
    },
  };
}
