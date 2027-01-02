#!/usr/bin/env node
import fs from "node:fs";
import process from "node:process";
import { getGuardLockPath } from "../src/guard/integrity-guard.js";
import { formatMemoryForHook } from "../src/memory/ledger.js";

function readStdinJsonSafe(timeoutMs = 150) {
  if (process.stdin.isTTY) {
    return Promise.resolve(null);
  }
  return new Promise((resolve) => {
    let settled = false;
    let buffer = "";
    const finish = (raw) => {
      if (settled) {
        return;
      }
      settled = true;
      clearTimeout(timer);
      process.stdin.removeListener("data", onData);
      process.stdin.removeListener("end", onEnd);
      process.stdin.removeListener("error", onError);
      process.stdin.pause();
      if (typeof process.stdin.unref === "function") {
        process.stdin.unref();
      }
      const trimmed = raw.trim();
      if (!trimmed) {
        resolve(null);
        return;
      }
      try {
        resolve(JSON.parse(trimmed));
      } catch {
        resolve(null);
      }
    };
    const onData = (chunk) => {
      buffer += chunk;
      // Avoid hanging on callers that keep stdin open after sending one JSON object.
      const trimmed = buffer.trim();
      if (trimmed.startsWith("{") && trimmed.endsWith("}")) {
        try {
          JSON.parse(trimmed);
          finish(trimmed);
        } catch {
          // Incomplete JSON object; wait for more chunks or timeout.
        }
      }
    };
    const onEnd = () => finish(buffer);
    const onError = () => finish("");
    const timer = setTimeout(() => finish(buffer), timeoutMs);
    if (typeof timer.unref === "function") {
      timer.unref();
    }
    process.stdin.setEncoding("utf8");
    process.stdin.on("data", onData);
    process.stdin.on("end", onEnd);
    process.stdin.on("error", onError);
    process.stdin.resume();
  });
}

function resolveWorkspaceDir(stdinPayload) {
  if (stdinPayload && typeof stdinPayload === "object") {
    if (typeof stdinPayload.cwd === "string" && stdinPayload.cwd.trim()) {
      return stdinPayload.cwd.trim();
    }
    if (Array.isArray(stdinPayload.workspacePaths) && typeof stdinPayload.workspacePaths[0] === "string") {
      return stdinPayload.workspacePaths[0];
    }
  }
  return process.cwd();
}

function inspectWorkspace(workspaceDir) {
  let hasGuardLock = false;
  try {
    hasGuardLock = fs.existsSync(getGuardLockPath(workspaceDir));
  } catch {
    hasGuardLock = false;
  }
  const memoryNote = formatMemoryForHook(workspaceDir);
  return { hasGuardLock, memoryNote };
}

function buildContext(workspaceDir, { hasGuardLock, memoryNote }, includeBaseBanner) {
  const parts = [];
  if (includeBaseBanner) {
    parts.push(
      "rust-convert is active. Before porting any codebase to Rust, run `npx rust-convert assess .` and load the matching skill (rust-convert-assess, rust-convert-plan, rust-convert-port, rust-convert-oracle, rust-convert-guard, or rust-convert-cutover).",
      "Never convert UI, ORM glue, or already-compiled native kernels blindly, never bridge hot per-token loops across FFI, and lock test assertions (`npx rust-convert guard lock .`) before editing."
    );
  }
  if (hasGuardLock) {
    parts.push(
      "A guard lockfile (.rust-convert/guard-lock.json) is active: run `npx rust-convert guard verify .` before claiming any port complete."
    );
  }
  if (memoryNote) {
    parts.push(memoryNote);
  }
  return parts.join(" ");
}

const stdinPayload = await readStdinJsonSafe();
const workspaceDir = resolveWorkspaceDir(stdinPayload);
const state = inspectWorkspace(workspaceDir);

const isAntigravity = Boolean(process.env.PLUGIN_ROOT) && !process.env.CLAUDE_PLUGIN_ROOT && !process.env.CURSOR_PLUGIN_ROOT;
const isCursorOnly = Boolean(process.env.CURSOR_PLUGIN_ROOT) && !process.env.CLAUDE_PLUGIN_ROOT;

if (isAntigravity) {
  // Standing rules are already loaded from rules/AGENTS.md; inject SessionStart context only when
  // this workspace has an active guard lock or Loop-3 memory ledger so unrelated repos stay quiet.
  const msg = buildContext(workspaceDir, state, false);
  if (!msg) {
    process.stdout.write("{}\n");
  } else {
    process.stdout.write(
      `${JSON.stringify({
        injectSteps: [
          {
            systemMessage: {
              systemMessage: msg,
            },
          },
        ],
      })}\n`
    );
  }
} else if (isCursorOnly) {
  const contextText = buildContext(workspaceDir, state, true);
  process.stdout.write(`${JSON.stringify({ additional_context: contextText })}\n`);
} else {
  const contextText = buildContext(workspaceDir, state, true);
  process.stdout.write(
    `${JSON.stringify({
      hookSpecificOutput: {
        hookEventName: "SessionStart",
        additionalContext: contextText,
      },
    })}\n`
  );
}
