// Purpose: v0.11 — pi (earendil-works/pi): the core alone, no panel. Each provider in ~/.pi/agent/models.json takes
// its own `baseUrl`, so the route is for one provider: the one named, else the one pi uses now (PI_PROVIDER, which pi
// sets for shell commands with PI_SESSION_ID); without a baseUrl of its own a provider uses pi's built-in address (the
// defaults below, from pi's provider code). The request format follows the provider. Our pi extension (extension.ts),
// listed under "extensions" in ~/.pi/agent/settings.json, names each request's session in `x-cam-session` and registers
// the plugin's MCP service. Not tested live.
// Input: the environment, the settings files. Output: the platform's entry (core/platform.ts).

import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { jsonAt } from "../../core/config-edit.ts";
import type { CorePlatform } from "../../core/platform.ts";

const DEFAULTS: Record<string, string> = {
  anthropic: "https://api.anthropic.com",
  openai: "https://api.openai.com/v1",
  google: "https://generativelanguage.googleapis.com/v1beta",
  deepseek: "https://api.deepseek.com",
};
const extension = () => fileURLToPath(new URL("./extension.ts", import.meta.url));
export const PI_MCP_SETTINGS = "contextAttachmentManager";

export function piSettingsFile(home = homedir(), env = process.env): string {
  const configured = env.PI_CODING_AGENT_DIR;
  const dir = configured ? resolve(configured.replace(/^~(?=$|[\\/])/, () => home)) : join(home, ".pi", "agent");
  return join(dir, "settings.json");
}

export const pi: CorePlatform = {
  name: "pi",
  title: "pi",
  upstream: null,
  detect: (env) => !!(env.PI_SESSION_ID || env.PI_PROVIDER),
  setup: ({ home, env, provider }) => {
    const settings = piSettingsFile(home, env);
    const name = provider ?? env.PI_PROVIDER?.trim() ?? null;
    if (!name) throw new Error("pi: name the provider whose requests should go through the engine, e.g. --provider anthropic");
    const models = join(dirname(settings), "models.json");
    const set = jsonAt(models, ["providers", name, "baseUrl"]);
    return {
      current: typeof set === "string" ? set : null,
      fallback: DEFAULTS[name] ?? null,
      edits: ({ url, mcp }) => [
        { file: models, json: ["providers", name, "baseUrl"], value: url },
        { file: settings, add: ["extensions"], value: extension() },
        { file: settings, json: [PI_MCP_SETTINGS], value: mcp.env },
      ],
    };
  },
  connect: ({ url, mcp }) => {
    const settings = piSettingsFile();
    return [
      `In ${join(dirname(settings), "models.json")}, set your provider's "baseUrl": "${url}"`,
      `In ${settings}, add to "extensions": ${JSON.stringify(extension())}`,
      `In the same settings, add: "${PI_MCP_SETTINGS}": ${JSON.stringify(mcp.env)}`,
      "Restart pi.",
    ];
  },
};
