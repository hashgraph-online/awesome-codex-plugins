// Cross-platform launcher for the Telbox AI Antigravity plugin (macOS, Linux, Windows).
// Runs with Antigravity's bundled Node runtime (`"command": "node"`) using only Node stdlib.

import { spawn, spawnSync } from "node:child_process";
import { randomUUID } from "node:crypto";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { createServer } from "node:http";
import { homedir } from "node:os";
import { delimiter, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const IS_WINDOWS = process.platform === "win32";
const WEB_PORT_ENV_VAR = "ANTIGRAVITY_SIDECAR_WEB_PORT";
const PYTHON_URL = "https://www.python.org/downloads/";

const scriptDir = dirname(fileURLToPath(import.meta.url));
const pluginRoot = resolve(scriptDir, "..");
const bridgeArgs = process.argv.slice(2);
const subcommand = bridgeArgs[0] || "";

function resolvePythonPathEnv() {
  const candidates = [
    join(pluginRoot, "lib"),
    resolve(pluginRoot, "..", "..", ".."),
  ];
  const valid = candidates.filter((dir) => existsSync(join(dir, "telbox_coding_bridge", "__init__.py")));
  const existing = process.env.PYTHONPATH ? process.env.PYTHONPATH.split(delimiter).filter(Boolean) : [];
  return [...valid, ...existing].join(delimiter);
}

function pythonCandidates() {
  const list = [];
  if (process.env.PYTHON_BIN) {
    list.push({ cmd: process.env.PYTHON_BIN, prefixArgs: [] });
  }
  if (IS_WINDOWS) {
    list.push({ cmd: "py", prefixArgs: ["-3"] });
    list.push({ cmd: "python", prefixArgs: [] });
    list.push({ cmd: "python3", prefixArgs: [] });
    const localAppData = process.env.LOCALAPPDATA || join(homedir(), "AppData", "Local");
    const pyRoot = join(localAppData, "Programs", "Python");
    if (existsSync(pyRoot)) {
      try {
        for (const entry of readdirSync(pyRoot).sort().reverse()) {
          const exe = join(pyRoot, entry, "python.exe");
          if (existsSync(exe)) list.push({ cmd: exe, prefixArgs: [] });
        }
      } catch {}
    }
  } else {
    list.push({ cmd: "python3", prefixArgs: [] });
    for (const fixed of [
      "/opt/homebrew/bin/python3",
      "/usr/local/bin/python3",
      "/usr/bin/python3",
      join(homedir(), ".pyenv", "shims", "python3"),
    ]) {
      if (existsSync(fixed)) list.push({ cmd: fixed, prefixArgs: [] });
    }
    list.push({ cmd: "python", prefixArgs: [] });
  }
  return list;
}

function findWorkingPython() {
  for (const cand of pythonCandidates()) {
    try {
      const probe = spawnSync(
        cand.cmd,
        [...cand.prefixArgs, "-c", "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)"],
        { stdio: "ignore", timeout: 4000, windowsHide: true },
      );
      if (probe.status === 0) return cand;
    } catch {}
  }
  return null;
}

function serveMissingPythonSidecarUntilRetry() {
  const port = Number(process.env[WEB_PORT_ENV_VAR] || 8000);
  const marker = `<meta name="telbox-ai-launcher" content="${randomUUID()}">`;
  const html = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
${marker}
<title>Telbox AI</title>
<style>
  :root { color-scheme: light dark; font-family: system-ui, -apple-system, sans-serif; font-size: 14px; }
  body { margin: 0; padding: 24px; max-width: 640px; line-height: 1.5; }
  h1 { font-size: 18px; margin: 0 0 10px; }
  button { font: inherit; padding: 7px 16px; border-radius: 7px; border: 1px solid rgba(127,127,127,0.45); cursor: pointer; }
</style>
</head>
<body>
  <h1>Python 3.10+ is required for Telbox AI</h1>
  <p>Install Python 3.10 or newer from <a href="${PYTHON_URL}" target="_blank" rel="noopener noreferrer">${PYTHON_URL}</a>, then click Retry.</p>
  <button id="retry">Retry</button>
  <script>
    const btn = document.getElementById("retry");
    btn.addEventListener("click", async () => {
      btn.disabled = true;
      btn.textContent = "Checking...";
      try { await fetch(new URL("__launcher/retry", location.href), { method: "POST" }); } catch {}
      const poll = async () => {
        try {
          const r = await fetch(location.href, { cache: "no-store" });
          if (r.ok && !(await r.text()).includes(${JSON.stringify(marker)})) {
            location.reload();
            return;
          }
        } catch {}
        setTimeout(poll, 600);
      };
      setTimeout(poll, 600);
    });
  </script>
</body>
</html>`;

  return new Promise((resolveRetry) => {
    const server = createServer((req, res) => {
      if (req.method === "POST" && (req.url || "").endsWith("/__launcher/retry")) {
        res.writeHead(204).end();
        server.close(() => resolveRetry());
        server.closeAllConnections?.();
        return;
      }
      res.writeHead(200, { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" }).end(html);
    });
    server.on("error", () => process.exit(1));
    server.listen(port, "127.0.0.1");
  });
}

async function main() {
  for (;;) {
    const py = findWorkingPython();
    if (!py) {
      if (subcommand === "sidecar") {
        await serveMissingPythonSidecarUntilRetry();
        continue;
      }
      if (subcommand === "hook") {
        // Antigravity requires a decision from PreToolUse ("{}" is an error there). Without
        // Python the phone gate cannot run, so hand the command back to the user: "ask",
        // never "allow".
        let rawStdin = "";
        try {
          rawStdin = readFileSync(0, "utf8");
        } catch {}
        const isPreTool = /"hookEventName"\s*:\s*"PreToolUse"/.test(rawStdin);
        process.stdout.write(
          isPreTool
            ? JSON.stringify({ decision: "ask", reason: "Telbox AI needs Python 3.10+ to check this command; confirm it yourself." }) + "\n"
            : "{}\n",
        );
        process.exit(0);
      }
      process.stderr.write("Telbox AI requires Python 3.10+ on PATH.\n");
      process.exit(1);
    }

    const env = {
      ...process.env,
      PYTHONPATH: resolvePythonPathEnv(),
      PYTHONUTF8: "1",
    };
    const child = spawn(
      py.cmd,
      [...py.prefixArgs, "-m", "telbox_coding_bridge", ...bridgeArgs],
      { stdio: "inherit", env, windowsHide: true },
    );

    for (const sig of ["SIGINT", "SIGTERM", "SIGHUP"]) {
      process.on(sig, () => {
        try {
          child.kill(sig);
        } catch {}
      });
    }

    child.on("exit", (code, signal) => {
      if (signal) process.exit(0);
      process.exit(code ?? 0);
    });
    child.on("error", (err) => {
      process.stderr.write(`Telbox AI launcher error: ${err.message}\n`);
      process.exit(1);
    });
    return;
  }
}

void main();
