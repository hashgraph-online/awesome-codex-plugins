// Both full-history proxies and SDK hosts must honor the client's tool choices.
// Callers separately check the declaration schema or the MCP reference marker.
import { acceptsImageIds } from "../../core/session.ts";
import type { Format } from "./turns.ts";

type Json = Record<string, any>;

// MCP bridges sometimes elide the schema but retain the reference marker.
// An explicit incompatible declaration cannot be used to recover an image.
export function acceptsImageReferences(tool: Json) {
  const schemas = [tool.parameters, tool.input_schema, tool.inputSchema, tool.parametersJsonSchema, tool.parameters_json_schema]
    .filter(s => s !== undefined);
  if (!schemas.length) return true;
  if (schemas.length !== 1) return false;
  const schema = schemas[0], ids = schema?.properties?.ids;
  if (!ids || !ids.items) return false;
  // Normalize the Gemini spelling and bounds that admit one ID. Use
  // the native adapters' constraints for everything else.
  const { maxItems, ...array } = ids;
  if (maxItems !== undefined && (!Number.isSafeInteger(maxItems) || maxItems < 1)) return false;
  if (array.minItems === 0) delete array.minItems;
  const type = (value: unknown) => typeof value === "string" ? value.toLowerCase() : undefined;
  const { $schema: _, ...object } = schema;
  return acceptsImageIds({
    ...object, type: type(schema.type), required: schema.required === undefined ? ["ids"] : schema.required,
    properties: { ids: { ...array, type: type(ids.type), items: { ...ids.items, type: type(ids.items.type) } } },
  });
}

export function declarations(format: Format, request: Json): Json[] {
  if (!Array.isArray(request?.tools)) return [];
  return request.tools.flatMap((tool: Json) => {
    if (format === "gemini") {
      if (tool?.functionDeclarations !== undefined && tool?.function_declarations !== undefined) return [];
      const entries = tool?.functionDeclarations ?? tool?.function_declarations;
      return Array.isArray(entries) ? entries : [];
    }
    if (format === "anthropic-messages") return [tool];
    return tool?.type === "function" ? [format === "openai-chat" ? tool.function : tool] : [];
  });
}

function allowsGemini(request: Json, names: ReadonlySet<string>): boolean {
  if (request.toolConfig !== undefined && request.tool_config !== undefined) return false;
  const config = request.toolConfig ?? request.tool_config;
  if (config === undefined) return true;
  if (!config || typeof config !== "object" || Array.isArray(config)) return false;
  if (config.functionCallingConfig !== undefined && config.function_calling_config !== undefined) return false;
  const choice = config.functionCallingConfig ?? config.function_calling_config;
  if (choice === undefined) return true;
  if (!choice || typeof choice !== "object" || Array.isArray(choice)) return false;
  const mode = choice.mode ?? "AUTO";
  if (!["AUTO", "ANY", "VALIDATED", "MODE_UNSPECIFIED"].includes(mode)) return false;
  if (choice.allowedFunctionNames !== undefined && choice.allowed_function_names !== undefined) return false;
  const allowed = choice.allowedFunctionNames ?? choice.allowed_function_names;
  return allowed === undefined || (mode === "ANY" && Array.isArray(allowed) && allowed.some(n => names.has(n)));
}

export function allowsTool(format: Format, request: Json, names: ReadonlySet<string>): boolean {
  if (format === "gemini") return allowsGemini(request, names);
  const choice = request.tool_choice;
  if (choice === undefined) return true;
  if (format === "anthropic-messages") {
    return choice?.type === "auto" || choice?.type === "any" || (choice?.type === "tool" && names.has(choice.name));
  }
  if (choice === "auto" || choice === "required") return true;
  const chat = format === "openai-chat";
  const matches = (tool: Json) => tool?.type === "function" && names.has(chat ? tool.function?.name : tool.name);
  if (choice?.type !== "allowed_tools") return matches(choice);
  // Chat wraps the allowlist. Responses puts it on the choice itself.
  if (chat ? choice.tools !== undefined || choice.mode !== undefined : choice.allowed_tools !== undefined) return false;
  const allowed = chat ? choice.allowed_tools : choice;
  return (allowed?.mode === "auto" || allowed?.mode === "required")
    && Array.isArray(allowed.tools) && allowed.tools.some(matches);
}
