// The owner panel is intentionally separate from agent calls. Its URL gives
// control of one project and must never appear in a model's tool results.
import { execFile, spawn } from "node:child_process";
import { lstatSync } from "node:fs";
import { promisify } from "node:util";
import { join } from "node:path";
import type { Lang } from "./core/lang.ts";
import { systemLang } from "./core/language.ts";
import { briefUsage, projectBrief } from "./project-brief.ts";
import { ProjectStore } from "./core/project/store.ts";
import { ProjectError } from "./core/project/types.ts";
import { startProjectPanel } from "./project-panel.ts";
import { watchProjects } from "./project-watcher.ts";

function openBrowser(url: string): Promise<boolean> {
  const [bin,...args] = process.platform === "win32"
    ? [join(process.env.SystemRoot ?? "C:\\Windows","explorer.exe"),url]
    : [process.platform === "darwin" ? "/usr/bin/open" : "xdg-open",url];
  return new Promise(resolve=>{
    const child = spawn(bin,args,{windowsHide:true,stdio:"ignore",detached:true});
    child.once("error",()=>resolve(false));
    child.once("spawn",()=>{ child.unref(); resolve(true); });
  });
}

// Never ask a model-controlled browser to confirm access to a local catalog.
async function approve(dir: string, first: boolean) {
  const zh = systemLang() === "zh";
  const title = zh ? "CAM 项目协作" : "CAM project collaboration";
  const message = [dir,"",first
    ? zh ? "在此文件夹启用本地项目库并打开管理页？新接入的 Agent 仍需你单独授权。"
      : "Set up a local project catalog here and open its controls? Each agent will still need your approval."
    : zh ? "在系统浏览器中打开此项目的本地管理页？" : "Open local controls for this project in your browser?"
  ].join("\n");
  const options = {windowsHide:true,timeout:60000,maxBuffer:4096};
  try {
    const run = promisify(execFile);
    if (process.platform === "win32") {
      const powershell = join(process.env.SystemRoot ?? "C:\\Windows","System32","WindowsPowerShell","v1.0","powershell.exe");
      const script = "Add-Type -AssemblyName System.Windows.Forms\n" +
        "$answer=[System.Windows.Forms.MessageBox]::Show($env:CAM_QUESTION,$env:CAM_TITLE,'YesNo','Question','Button2')\n" +
        "if ($answer -ne 'Yes') { exit 1 }";
      await run(powershell,["-NoProfile","-NonInteractive","-Command",script],
        {...options,env:{SystemRoot:process.env.SystemRoot,CAM_QUESTION:message,CAM_TITLE:title}});
    } else if (process.platform === "darwin") {
      await run("/usr/bin/osascript",["-e","on run argv","-e",
        'display dialog (item 1 of argv) with title (item 2 of argv) buttons {"Cancel","OK"} default button 1 cancel button 1',
        "-e","end run","--",message,title],options);
    } else {
      await run("/usr/bin/zenity",["--question","--default-cancel","--no-markup","--title="+title,"--text="+message],options);
    }
    return true;
  } catch { return false; }
}

function directoryStamp(dir: string) {
  const info = lstatSync(dir,{bigint:true});
  if (!info.isDirectory() || !info.ino || /[\p{Cc}\p{Cf}]/u.test(dir)) throw Error("Invalid project folder");
  return [info.dev,info.ino,info.birthtimeNs].join("-");
}

const panels = new Map<string,Awaited<ReturnType<typeof startProjectPanel>>>();
let asking = false;
export async function launchProjectOwner(data: string, dir: string, confirm: boolean,
    ui = {approve,open:openBrowser,start:startProjectPanel}) {
  if (asking) return false;
  asking = true;
  try {
    const stamp = directoryStamp(dir), key = JSON.stringify([data,dir,stamp]);
    let first = false;
    try { new ProjectStore(data,dir).close(); } catch { first = true; }
    if ((confirm || first) && !await ui.approve(dir,first)) return false;
    if (stamp !== directoryStamp(dir)) return false;
    const previous = panels.get(key);
    if (previous) return await ui.open(previous.url);
    if (panels.size >= 8) return false;
    const store = new ProjectStore(data,dir,first);
    let panel;
    try { panel = await ui.start(store); }
    catch (error) { store.close(); throw error; }
    panels.set(key,panel);
    void panel.closed.finally(()=>{ panels.delete(key); store.close(); });
    if (await ui.open(panel.url)) return true;
    await panel.close();
    return false;
  } catch { return false; }
  finally { asking = false; }
}

export function ownerTerminal(env: NodeJS.ProcessEnv, stdinIsTTY: boolean, stdoutIsTTY: boolean) {
  return stdinIsTTY && stdoutIsTTY && !["CODEX_THREAD_ID","CODEX_SESSION_ID","CODEX_MCP_PARENT_PID",
    "CLAUDECODE","CLAUDE_CODE_SESSION_ID","GEMINI_CLI","ANTIGRAVITY_AGENT","CAM_HOST"].some(key=>env[key]);
}

export async function projectControl(args: string[], data: string, lang: Lang) {
  const t = (zh: string, en: string) => lang === "zh" ? zh : en;
  const [action="open",flag] = args;
  const usage = t("在项目目录运行 cam project [open [--no-browser] | status | off]，在面板中控制共享。",
    "From the project directory run cam project [open [--no-browser] | status | off]. Manage access in the panel.")
    + "\n" + briefUsage + t("  仅预览本机定案引用，--notes 包含备注。","  Preview local selections only. --notes includes decision notes.");
  if (action === "--help" || action === "help") { console.log(usage); return; }
  if (action === "brief" && flag === "--help" && args.length === 2) { console.log(usage); return; }
  try {
    if (action !== "brief" && (args.length > 2 || (flag && (flag !== "--no-browser" || action !== "open")) ||
        !["open","off","status"].includes(action))) throw new ProjectError("invalid",usage);
    if (action !== "status" && !ownerTerminal(process.env,!!process.stdin.isTTY,!!process.stdout.isTTY))
      throw new ProjectError("terminal",t("请在项目目录中打开独立的交互终端，再运行 cam project。",
        "Run cam project from a separate interactive terminal in the project folder."));
    if (action === "brief") {
      console.log(JSON.stringify(projectBrief(data,process.cwd(),args.slice(1),lang),null,2));
      return;
    }
    using project = new ProjectStore(data,process.cwd(),action === "open");
    if (action === "status" || action === "off") {
      const state = action === "off" ? project.manage({op:"enable",enabled:false}) : project.state();
      console.log(JSON.stringify({enabled:state.enabled,versions:state.versions.length,used:state.used,quota:state.quota,
        approved:state.peers.filter(p=>p.access && p.access.expires > Date.now()).length}));
      return;
    }
    const server = await startProjectPanel(project);
    const stopWatching = watchProjects(data,()=>true,process.cwd());
    const stop = () => { void server.close(); };
    process.once("SIGINT",stop);
    process.once("SIGTERM",stop);
    try {
      console.log(t("本地项目面板 · 请勿分享以下链接。按 Ctrl+C 或面板空闲 30 分钟后关闭服务。持续收录请保持 CAM 引擎运行。",
        "Keep this owner link private. The panel stops on Ctrl+C or after 30 idle minutes. Keep the CAM engine running for continuous import."));
      console.log(server.url);
      console.log(t("首次开启后，请重新启动客户端以加载项目工具。关闭面板不会撤销授权，暂停共享请用 cam project off。",
        "Restart clients after first setup to load project tools. Closing the panel preserves access. Use cam project off to revoke."));
      if (flag !== "--no-browser") await openBrowser(server.url);
      await server.closed;
    } finally {
      stopWatching();
      process.off("SIGINT",stop);
      process.off("SIGTERM",stop);
      await server.close();
    }
  } catch (error) {
    console.error(error instanceof ProjectError ? error.message
      : t("无法打开本地项目。请检查目录和文件权限。","Unable to open project. Check local folder permissions."));
    process.exitCode = 1;
  }
}
