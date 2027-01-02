// Purpose: v0.11 — the pi extension (loaded by pi, not by the engine; docs/history/v0.11/plan.md 3.8). Two jobs: each model
// request names its pi session in `x-cam-session`, which the engine takes as the session (it never goes further: the
// engine drops x-cam- headers), and the plugin's MCP service is registered, so the model has cam_view_image and the
// engine keeps running while pi does. The model requests reach the engine through the provider's baseUrl in
// ~/.pi/agent/models.json (`cam connect pi`). Written against pi's extension docs (before_provider_headers,
// session_start and registerMcpServer).
// Input: pi's extension API. Output: a header on each request, one MCP server for the session.

import { fileURLToPath } from "node:url";
import { jsonAt } from "../../core/config-edit.ts";
import { PI_MCP_SETTINGS, piSettingsFile } from "./platform.ts";

type SessionContext = { sessionManager: { getSessionId(): string } };
type Pi = {
  on(event: "session_start", handler: (event: unknown, ctx: SessionContext) => void): void;
  on(event: "before_provider_headers", handler: (event: { headers: Record<string, string | null> }, ctx: SessionContext) => void): void;
  registerMcpServer(name: string, config: { command: string; args: string[]; env: Record<string, string>; exposure: "direct" }): void;
};

export default function contextAttachmentManager(pi: Pi): void {
  pi.on("before_provider_headers", (event, ctx) => {
    const id = ctx.sessionManager.getSessionId();
    if (id) event.headers["x-cam-session"] = id;
  });
  // Pi starts or reloads the extension runtime on startup, resume, new sessions and forks.
  pi.on("session_start", (_event, ctx) => {
    const id = ctx.sessionManager.getSessionId();
    if (!id) return;
    const settings = jsonAt(piSettingsFile(), [PI_MCP_SETTINGS]) as Record<string, unknown> | undefined;
    const env: Record<string, string> = { CAM_HOST: "pi", CAM_SESSION_ID: id };
    for (const key of ["CAM_ENGINE_PORT", "CAM_DATA_DIR"]) {
      const value = settings?.[key];
      if (typeof value === "string" && value) env[key] = value;
    }
    pi.registerMcpServer("context_attachment_manager", {
      command: "node",
      args: [fileURLToPath(new URL("../../plugin-server.ts", import.meta.url))],
      env,
      exposure: "direct",
    });
  });
}
