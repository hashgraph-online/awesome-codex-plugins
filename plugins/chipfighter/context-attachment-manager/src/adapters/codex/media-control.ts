// Local operator entry point. The thread only selects a verified directory
// and account. It never grants access by itself. No MCP tool calls this code.
import { randomBytes } from "node:crypto";
import { createInterface } from "node:readline/promises";
import type { Lang } from "../../core/lang.ts";
import { say } from "../../core/messages.ts";
import { MediaStore } from "../../core/media/store.ts";
import { pinProject } from "../../core/media/source.ts";
import { codexProject } from "./media-scope.ts";

type Command = "media" | "video";

// Share the operator checks, never the grant or snapshot database.
async function openStore(command: Command, root: string, edit: boolean) {
  if (command === "media") return new MediaStore(root);
  const { VideoStore, videoAvailable } = await import("../../core/media/video-store.ts");
  if (!edit && !videoAvailable(root)) return null;
  return new VideoStore(root, { readOnly: !edit });
}

export async function mediaControl(args: string[], home: string, root: string, lang: Lang, command: Command = "media") {
  const t = (k: "usage" | "all" | "grant" | "revoke" | "clear" | "unavailable") => say(lang, `cli.${command}.${k}`);
  const [action, thread] = args;
  if (args.length !== 2 || (action !== "grant" && action !== "revoke" && action !== "status" && action !== "clear") ||
      (thread === "--all" && action !== "revoke" && action !== "clear")) throw Error(t("usage"));
  try {
    const edit = action !== "status";
    if (edit && (!process.stdin.isTTY || !process.stdout.isTTY ||
        process.env.CODEX_THREAD_ID || process.env.CODEX_SESSION_ID || process.env.CODEX_MCP_PARENT_PID))
      throw Error();
    const target = thread === "--all" ? "all" : codexProject(home,thread);
    using store = await openStore(command, root, edit);
    if (!store) {
      console.log(JSON.stringify({command, action, active:false, versions:0, bytes:0}));
      return;
    }
    if (edit && !(action === "grant" && target !== "all" && store.access(target))) {
      const pin = action === "grant" && target !== "all" ? pinProject(target.project) : undefined;
      const description = target === "all" ? t("all") : target.project;
      if (/[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]/.test(description)) throw Error();
      console.log(description);
      console.log(t(action));
      const code = randomBytes(3).toString("hex");
      const prompt = createInterface({input:process.stdin,output:process.stdout});
      try {
        if ((await prompt.question(say(lang,"cli.media.confirm",{code}) + " ")).trim() !== code) {
          console.log(say(lang,"cli.media.cancelled"));
          return;
        }
      } finally { prompt.close(); }
      if (target !== "all") {
        const now = codexProject(home,thread);
        if (now.actor !== target.actor || now.project !== target.project) throw Error();
      }
      if (action === "grant" && target !== "all" && pin) store.grant(target,pin);
      else if (action === "revoke") store.revoke(target);
      else if (action === "clear") store.clear(target);
      else throw Error();
    }
    const status = target === "all" ? {all:true, active:false} : store.status(target);
    const next = command === "video" && action === "grant" && status.active ? say(lang, "cli.video.next") : undefined;
    console.log(JSON.stringify({command, action, ...status, next}));
  } catch { throw Error(t("unavailable")); }
}
