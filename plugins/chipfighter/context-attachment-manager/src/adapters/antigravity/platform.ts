// Antigravity desktop keeps its Google login and points the current App launch at a CAM provider route.
import { existsSync } from "node:fs";
import { homedir } from "node:os";
import { join, posix, resolve } from "node:path";
import { say } from "../../core/messages.ts";
import { MCP_NAME, type ConnectInfo, type CorePlatform } from "../../core/platform.ts";
import { ANTIGRAVITY_GOOGLE_ENDPOINT } from "../../core/routes.ts";

const geminiRoot = (home: string, env: NodeJS.ProcessEnv): string => resolve(env.GEMINI_HOME?.trim() || join(home, ".gemini"));
const configFile = (root: string): string => join(root, "config", "mcp_config.json");
const server = (mcp: ConnectInfo["mcp"]) => ({ ...mcp, tools: { cam_view_image: { eager: true } } });

function macExecutable(): string {
  const candidates = ["/Applications", posix.join(homedir(), "Applications")].flatMap(dir =>
    ["Antigravity", "Electron"].map(bin => posix.join(dir, "Antigravity.app/Contents/MacOS", bin)));
  return candidates.find(path => existsSync(path)) ?? candidates[0];
}

function launch(info: ConnectInfo, customRoot?: string): string[] {
  const lang = info.lang ?? "en";
  const windows = process.platform === "win32";
  const shell = windows ? "PowerShell" : "Terminal";
  const quote = (value: string) => `'${value.replaceAll("'", windows ? "''" : "'\\''")}'`;
  const port = Number(new URL(info.url).port) - 1;
  const proxy = resolve(import.meta.dirname, "../../proxy.ts");
  const cli = resolve(import.meta.dirname, "../../cam.ts");
  const data = info.mcp.env.CAM_DATA_DIR;
  const setData = windows && data ? [`$env:CAM_DATA_DIR = ${quote(data)}`] : [];
  const node = (windows ? "& " : data ? `CAM_DATA_DIR=${quote(data)} ` : "") + quote(info.mcp.command);
  // Launch the executable directly so the App inherits these variables, even on macOS.
  const app = windows ? [
    ...(customRoot ? [`$env:GEMINI_HOME = ${quote(customRoot)}`] : []),
    `$env:CLOUD_CODE_URL = ${quote(info.url)}`,
    "& (Join-Path $env:LOCALAPPDATA 'Programs/antigravity/Antigravity.exe')",
  ] : [[
    ...(customRoot ? [`GEMINI_HOME=${quote(customRoot)}`] : []),
    `CLOUD_CODE_URL=${quote(info.url)}`,
    process.platform === "darwin" ? quote(macExecutable()) : "antigravity",
  ].join(" ")];
  return [
    say(lang, "cli.antigravity.startEngine", { shell }),
    ...setData,
    `${node} ${quote(proxy)} --port ${port} --stay`,
    say(lang, "cli.antigravity.startApp", { shell }),
    ...app,
    say(lang, "cli.antigravity.undo", { shell }),
    ...setData,
    `${node} ${quote(cli)} disconnect antigravity`,
  ];
}

export const antigravity: CorePlatform = {
  name: "antigravity",
  title: "Antigravity Desktop",
  upstream: ANTIGRAVITY_GOOGLE_ENDPOINT,
  setup: ({ home, env }) => {
    const root = geminiRoot(home, env);
    return {
      current: env.CLOUD_CODE_URL?.trim() || null,
      fallback: ANTIGRAVITY_GOOGLE_ENDPOINT,
      edits: ({ mcp }) => [{ file: configFile(root), json: ["mcpServers", MCP_NAME], value: server(mcp) }],
      launch: (info) => launch(info, env.GEMINI_HOME?.trim() ? root : undefined),
    };
  },
  connect: (info) => {
    const root = geminiRoot(homedir(), process.env);
    return [
      say(info.lang ?? "en", "cli.antigravity.mcp", { file: configFile(root) }),
      JSON.stringify({ [MCP_NAME]: server(info.mcp) }),
      ...launch(info, process.env.GEMINI_HOME?.trim() ? root : undefined),
    ];
  },
};
