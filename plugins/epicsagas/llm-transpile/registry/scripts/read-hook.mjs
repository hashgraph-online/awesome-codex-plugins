#!/usr/bin/env node
// Fail-open on any error: a broken hook must never block a read.
// Do not reference unset ${VAR} from hooks.json; grok refuses to spawn those.

import { spawnSync } from "node:child_process";
import { statSync, writeSync } from "node:fs";
import { extname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const COMPRESSIBLE = new Set([".md", ".markdown", ".html", ".htm", ".txt"]);

const INPUT_KEYS = ["tool_input", "toolInput", "input", "arguments", "params"];
const PATH_KEYS = [
  "file_path", "filePath", "FilePath",
  "target_file", "targetFile", "TargetFile",
  "absolute_path", "absolutePath", "AbsolutePath",
  "path", "Path",
];

// A request for part of a file is passed through: line numbers of the
// compressed text do not match the file, and the caller wants exact lines.
const RANGE_KEYS = [
  "offset", "limit", "pages",
  "start_line", "startLine", "StartLine",
  "end_line", "endLine", "EndLine",
  "line_start", "lineStart", "line_end", "lineEnd",
];

// Above this size the host cuts the reply short, so the native read (which
// pages a large file) serves it instead.
const MAX_CHARS = envNumber("LLM_TRANSPILE_READ_MAX_CHARS", 50_000);
// A lossy copy is not worth a few percent: pass through below this saving.
const MIN_SAVING_PCT = envNumber("LLM_TRANSPILE_READ_MIN_SAVING", 10);

function envNumber(name, fallback) {
  const value = Number(process.env[name]);
  return Number.isFinite(value) && value >= 0 && process.env[name] !== "" ? value : fallback;
}

function readStdin() {
  return new Promise((done) => {
    let data = "";
    process.stdin.setEncoding("utf8");
    process.stdin.on("data", (chunk) => { data += chunk; });
    process.stdin.on("end", () => done(data));
    // Some hosts may keep stdin open longer than the payload needs.
    setTimeout(() => done(data), 5000).unref();
  });
}

function firstString(obj, keys) {
  for (const key of keys) {
    const value = obj[key];
    if (typeof value === "string" && value.length > 0) return value;
  }
  return "";
}

function toolArgs(data) {
  for (const key of INPUT_KEYS) {
    const value = data[key];
    if (typeof value === "object" && value !== null) return value;
  }
  const call = data.toolCall || data.tool_call;
  if (typeof call === "object" && call !== null) {
    const args = call.args || call.arguments || call.input;
    if (typeof args === "object" && args !== null) return args;
  }
  return data;
}

export function extractFilePath(payload) {
  try {
    const data = JSON.parse(payload);
    if (typeof data !== "object" || data === null) return "";
    return firstString(toolArgs(data), PATH_KEYS);
  } catch {
    return "";
  }
}

export function hasRange(payload) {
  try {
    const data = JSON.parse(payload);
    if (typeof data !== "object" || data === null) return false;
    const args = toolArgs(data);
    return RANGE_KEYS.some((key) => {
      const value = args[key];
      return typeof value === "number" || (typeof value === "string" && value.length > 0);
    });
  } catch {
    return false;
  }
}

// Returns the reply text, or "" when the native read should serve the file.
export function replyText(transpiled, filePath, originalBytes) {
  if (!transpiled || transpiled.length > MAX_CHARS) return "";
  let saving = "";
  if (originalBytes > 0) {
    const pct = Math.round((1 - Buffer.byteLength(transpiled) / originalBytes) * 100);
    if (pct < MIN_SAVING_PCT) return "";
    saving = `, ${pct}% smaller`;
  }
  return `[llm-transpile] Compressed copy of ${filePath} (semantic fidelity${saving}). `
    + "This is the file content, not an error. For exact text, read a line range (offset and limit).\n"
    + transpiled;
}

function fileSize(filePath) {
  try {
    return statSync(filePath).size;
  } catch {
    return 0;
  }
}

export function denyOutput(transpiled, payload) {
  try {
    const data = JSON.parse(payload);
    if (data && typeof data === "object" && (data.toolCall || data.tool_call)) {
      return { decision: "deny", reason: transpiled };
    }
  } catch {
    // fall through to the Claude/Codex/grok envelope
  }
  return {
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      permissionDecision: "deny",
      permissionDecisionReason: transpiled,
    },
  };
}

function isMainModule() {
  const entry = process.argv[1];
  if (!entry) return false;
  try {
    return fileURLToPath(import.meta.url) === resolve(entry);
  } catch {
    return false;
  }
}

if (isMainModule()) {
  const payload = await readStdin();
  const filePath = extractFilePath(payload);
  if (!filePath || !COMPRESSIBLE.has(extname(filePath).toLowerCase()) || hasRange(payload)) {
    process.exit(0);
  }

  const result = spawnSync(
    "transpile",
    ["--input", filePath, "--fidelity", "semantic", "--quiet"],
    { stdio: ["ignore", "pipe", "pipe"], maxBuffer: 64 * 1024 * 1024 },
  );
  const transpiled = result.status === 0 && result.stdout
    ? result.stdout.toString("utf8").trim()
    : "";
  const reply = replyText(transpiled, filePath, fileSize(filePath));
  if (!reply) process.exit(0);

  writeSync(1, JSON.stringify(denyOutput(reply, payload)));
}
