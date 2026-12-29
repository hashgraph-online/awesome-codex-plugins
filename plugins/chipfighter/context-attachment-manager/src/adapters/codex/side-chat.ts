// A side chat has no rollout. Its MCP process cannot see the proxy's request,
// so share only the first verified cutoff and a digest of the resulting index.
// A changed prefix or a different source must not retarget an existing id.
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { sessionKeyOf } from "../../core/selection.ts";
import { inheritedCompaction } from "./request-index.ts";
import { buildIndex, readVerifiedThreadHistory, type ThreadIndex } from "./thread-index.ts";

function fingerprint(index: ThreadIndex): string {
  return createHash("sha256").update(JSON.stringify([
    index.threadId, index.images, [...index.copies], [...index.notes],
    index.compaction && [index.compaction.before, [...index.compaction.notes]],
  ])).digest("hex");
}

export function sideChatIndex(sessionsDir: string, dir: string, threadId: string, origin: string,
  input?: Record<string, any>[]): ThreadIndex {
  const folder = join(dir, "side-chats");
  const file = join(folder, sessionKeyOf(threadId) + ".json");
  let saved: { end: number; digest: string } | undefined;
  try {
    saved = JSON.parse(readFileSync(file, "utf8"));
    if (!saved || !Number.isSafeInteger(saved.end) || saved.end < 0) throw new Error("invalid side chat cutoff");
  } catch (error) {
    if (!input || (error as NodeJS.ErrnoException).code !== "ENOENT") throw error;
  }
  const history = readVerifiedThreadHistory(sessionsDir, origin);
  if (saved && saved.end > history.length) throw new Error("missing inherited records");
  if (saved) history.length = saved.end;
  const inherited = input ? inheritedCompaction(history, input) : { end: history.length };
  const end = inherited.end;
  if (saved && saved.end !== end) throw new Error("unverified side chat prefix");
  const index = buildIndex(origin, history.slice(0, end), { chronologicalNames: true, strict: true });
  if (index.compaction && inherited.marker) index.compaction.marker = inherited.marker;
  // Freeze even an empty prefix. Later the two branches could happen to
  // receive the same upload and text without sharing that occurrence.
  const digest = fingerprint(index);
  if (saved) {
    if (saved.digest !== digest) throw new Error("changed side chat history");
  } else {
    mkdirSync(folder, { recursive: true });
    writeFileSync(file, JSON.stringify({ end, digest }), { flag: "wx" });
  }
  return index;
}
