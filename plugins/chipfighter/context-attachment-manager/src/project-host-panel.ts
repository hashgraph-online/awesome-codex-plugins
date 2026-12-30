// Only the launcher ever receives the owner URL. Neither host can choose a
// directory, request a grant or use this boundary to read a private catalog.
import type { IncomingHttpHeaders } from "node:http";
import { claudeProjectRequest } from "./adapters/claude/panel-web.ts";
import { panelProjectScope, panelProjectSummary } from "./adapters/codex/project-panel.ts";

type Json = Record<string, any>;
export type ProjectLauncher = (root: string, project: string, confirm: boolean) => Promise<boolean>;
const launch: ProjectLauncher = async (root, project, confirm) => {
  const { launchProjectOwner } = await import("./project-control.ts");
  return launchProjectOwner(root, project, confirm);
};

const result = (project: Json) => ({ content: [], _meta: { project } });
export async function codexProjectPanel(root: string, home: string, args: Json, meta?: Json, open = launch) {
  try {
    const who = panelProjectScope(root, home, args, meta);
    if (!who) return result({ status: "denied" });
    if (args.action === "status") return result(await panelProjectSummary(root, who));
    // The launcher also confirms first-time setup for an app-only request.
    return result({ status: await open(root, who.project, false) ? "opened" : "unavailable" });
  } catch { return result({ status: "unavailable" }); }
}

export class ClaudeProjectPanel {
  private readonly project: (session: string) => string;
  private readonly open: ProjectLauncher;
  private readonly root: string;
  private nextOpen = 0;

  constructor(root: string, project: (session: string) => string, open = launch) {
    this.root = root;
    this.project = project;
    this.open = open;
  }

  async request(method: string, url: string, headers: IncomingHttpHeaders, body: string | null) {
    const request = claudeProjectRequest(method, url, headers, body);
    const reply = (status: string) => ({ status: 200, body: { status } });
    if (!request) return { status: 403, body: { error: "forbidden" } };
    if (request.action === "status") return reply("confirm");
    if (performance.now() < this.nextOpen) return reply("unavailable");
    let project: string;
    try { project = this.project(request.session); }
    catch { return reply("denied"); }
    // The same browser is available to Claude. Allow only one outstanding
    // native confirmation and avoid a stream of prompts on repeated clicks.
    this.nextOpen = Infinity;
    try { return reply(await this.open(this.root, project, true) ? "opened" : "unavailable"); }
    catch { return reply("unavailable"); }
    finally { this.nextOpen = performance.now() + 5000; }
  }
}
