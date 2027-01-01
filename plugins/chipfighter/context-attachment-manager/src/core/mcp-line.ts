// The Codex stdio reader has a per-line limit. Include the actual JSON-RPC
// request ID (which can be a string), all UTF-8 escaping and the newline.
export const CODEX_IMAGE_LINE_BYTES = 16 * 1024 * 1024;
export const mcpLine = (message: object) => JSON.stringify({ jsonrpc: "2.0", ...message }) + "\n";

export function codexImageResultBudget(id: unknown = 0): number {
  // Subtract the envelope only. Its placeholder zero occupies one byte.
  return CODEX_IMAGE_LINE_BYTES - Buffer.byteLength(mcpLine({ id, result: 0 })) + 1;
}
