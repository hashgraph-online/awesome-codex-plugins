// The panel never chooses its thread. An ordinary cam_panel result can also
// reach a model, so project summaries have their own app-only request.
import { basename } from "node:path";
import { bindingsDirOf } from "../../core/paths.ts";
import { THREAD_ID } from "../../core/selection.ts";
import { boundThread } from "./binding.ts";
import { PLUGIN_ID } from "./install.ts";
import { codexProject } from "./media-scope.ts";

type Json = Record<string, any>;
export const projectPanelDeclaration = (zh: boolean) => ({
  name: "cam_panel_project",
  title: zh ? "项目协作" : "Project collaboration",
  description: zh ? "仅供本机素材面板查看本项目状态并打开管理页。" :
    "Show project status or open local management from the assets panel.",
  inputSchema: { type: "object", required: ["action"], additionalProperties: false, properties: {
    action: { type: "string", enum: ["status", "open"] }, lang: { type: "string" },
  } },
  _meta: { ui: { visibility: ["app"] } },
});

export function panelProjectScope(root: string, home: string, args: Json, meta?: Json) {
  const thread = meta?.threadId ?? meta?.thread_id;
  if (!meta || typeof thread !== "string" || !THREAD_ID.test(thread) ||
      Object.keys(meta).some(key => !["threadId","thread_id","sessionId","session_id","plugin_id","progressToken"].includes(key)) ||
      ["threadId","thread_id","sessionId","session_id"].some(key => key in meta && meta[key] !== thread) ||
      ("plugin_id" in meta && meta.plugin_id !== PLUGIN_ID) ||
      !args || !["status","open"].includes(args.action) || Object.keys(args).some(key => !["action","lang"].includes(key)) ||
      ("lang" in args && typeof args.lang !== "string") || boundThread(thread, bindingsDirOf(root))) return;
  return { ...codexProject(home, thread), session: thread, turn: "panel" };
}

// A check of an unopened project must not create a catalog. In particular
// list() would enroll an unknown participant, so only query an existing grant.
export async function panelProjectSummary(root: string, who: NonNullable<ReturnType<typeof panelProjectScope>>) {
  const { Catalog } = await import("../../core/project/database.ts");
  const { member, memberKey, visible, visibleChoices } = await import("../../core/project/participants.ts");
  let catalog;
  try { catalog = new Catalog(root, who.project, false); }
  catch (error) {
    const code = (error as { code?: string }).code;
    return { status: code === "missing" || code === "ENOENT" ? "available" : "unavailable" };
  }
  try {
    return catalog.tx(() => {
      if (!catalog.config().enabled) return { status: "disabled" };
      const peer = catalog.peer(memberKey(catalog, who));
      if (!peer) return { status: "available" };
      if (!peer.item.access) return { status: "pending" };
      if (peer.item.access.expires <= Date.now()) return { status: "available" };
      const current = member(catalog, who);
      const visibleVersions = catalog.versions().filter(v => visible(current, v));
      const decisions = visibleChoices(visibleVersions, catalog.decisions());
      return { status: "active", name: basename(who.project), versions: visibleVersions.length, decisions: decisions.length };
    }, true);
  } finally { catalog.db.close(); }
}
