// Check the tools offered on this request. Neither gate proves an App session
// or grants access to any file. Conflicting protocol spellings are ambiguous.
import { onlyFields, record } from "../json-fields.ts";

type Json = Record<string, any>;

function field(item: Json, camel: string, snake: string) {
  if (Object.hasOwn(item, camel)) return Object.hasOwn(item, snake) ? null : item[camel];
  return item[snake];
}

// Turn and pairing logic recognizes App's camelCase calls and results only.
// A second spelling could otherwise hide the last action or a failed reread.
export function knownAppParts(contents: Json[]) {
  return contents.every(row => Array.isArray(row?.parts) && row.parts.every((part: Json) =>
    record(part) && !("function_call" in part || "function_response" in part ||
      "inline_data" in part || "file_data" in part)));
}

export function appAllows(request: Json, names: Set<string>): boolean {
  const config = field(request, "toolConfig", "tool_config");
  if (config !== undefined && !record(config)) return false;
  const choice = field(config ?? {}, "functionCallingConfig", "function_calling_config");
  if (choice !== undefined && !record(choice)) return false;
  const mode = choice?.mode;
  if (mode !== undefined && !["AUTO", "ANY", "VALIDATED"].includes(mode)) return false;
  const allowed = field(choice ?? {}, "allowedFunctionNames", "allowed_function_names");
  if (allowed !== undefined && (!Array.isArray(allowed) || allowed.some(n => typeof n !== "string" || !n))) return false;
  if (!Array.isArray(request.tools)) return false;
  const seen = new Set<string>();
  for (const tool of request.tools) {
    if (!record(tool)) return false;
    const declarations = field(tool, "functionDeclarations", "function_declarations");
    if (declarations === undefined) continue;
    if (!Array.isArray(declarations)) return false;
    for (const item of declarations) {
      if (!names.has(item?.name)) continue;
      if (seen.has(item.name)) return false;
      seen.add(item.name);
    }
  }
  return [...seen].some(name => !allowed?.length || allowed.includes(name));
}

export function plainResult(part: Json): boolean {
  const fn = part?.functionResponse;
  return onlyFields(part, "functionResponse") && onlyFields(fn, "name", "id", "response", "parts", "willContinue")
    && typeof fn.name === "string" && !!fn.name && (fn.id === undefined || typeof fn.id === "string" && !!fn.id)
    && (fn.willContinue === undefined || fn.willContinue === false)
    && onlyFields(fn.response, "output") && typeof fn.response.output === "string";
}

function plainImage(part: Json) {
  return onlyFields(part, "inlineData") && onlyFields(part.inlineData, "mimeType", "data")
    && typeof part.inlineData.mimeType === "string" && part.inlineData.mimeType.startsWith("image/")
    && typeof part.inlineData.data === "string" && !!part.inlineData.data;
}

// A signed response, a native reference or an image bundled with a clip is one
// opaque unit. Apply this also before reconstructing an offloaded image batch.
export function appImageResult(part: Json): boolean {
  if (!plainResult(part)) return false;
  const parts = part.functionResponse.parts;
  return parts === undefined || Array.isArray(parts) && parts.every(plainImage);
}

export function appImageFilter(content: Json) {
  if (!onlyFields(content, "role", "parts")) return () => false;
  const direct = content.parts.every((p: Json) => plainImage(p) || onlyFields(p, "text") && typeof p.text === "string");
  return (p: Json) => direct || appImageResult(p);
}
