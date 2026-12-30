// Reuse the strict main-session readers. This path has its own references,
// independent of the labelled upload batches used for visual handoff.
import { createHash } from "node:crypto";
import { realpathSync } from "node:fs";
import { relative } from "node:path";
import { agEvidence } from "./adapters/antigravity/handoff-native.ts";
import { claudeImageData, type ClaudeImage } from "./adapters/claude/claude-index.ts";
import { safeField } from "./core/handoff/match.ts";
import { nativeReadBudget, validPng } from "./core/handoff/native.ts";
import { addNotes, withoutRecords, type Notes } from "./core/notes.ts";
import { claudeSelectionDirOf } from "./core/paths.ts";
import { decodePng } from "./core/png.ts";
import { reviewSelection } from "./core/review/selection.ts";
import type { ReviewPicture, ReviewSession, ReviewTurn } from "./core/review/types.ts";
import { THREAD_ID } from "./core/selection.ts";
import { claudeEvidence } from "./handoff-native.ts";

type Budget = ReturnType<typeof nativeReadBudget>;
type Json = Record<string, any>;
const stampOf = (...parts: unknown[]) => createHash("sha256").update(JSON.stringify(parts)).digest("hex");
function check(ok: unknown): asserts ok {
  if (!ok) throw Error("unverified review evidence");
}

function app(home: string, session: string, budget: Budget): ReviewSession | null {
  const source = agEvidence(session, home, budget);
  if (!source) return null;
  const { view, current } = source;
  const turns = view.turns.map(({ uploads, reply, ...turn }) => {
    const pictures = uploads.map(({ id, digest, note, data }): ReviewPicture => {
      // An oversized batch has ordinal markers but no verified media. A
      // regular attachment does not need a caption to be selected locally.
      const supported = /^[a-f0-9]{64}$/.test(digest);
      const picture: ReviewPicture = { id, digest, kind: "upload", supported };
      if (supported) {
        if (note && safeField(note)) picture.note = note;
        picture.data = () => {
          try { return current() ? data() : null; } catch { return null; }
        };
      }
      return picture;
    });
    return { ...turn, pictures, ...(reply ? { reply: withoutRecords(reply) } : {}) };
  });
  const stamp = stampOf(view.owner, view.stamp, turns.map(t => t.pictures.map(p => p.digest)));
  return { ...view, stamp, turns };
}

function claude(home: string, session: string, root: string, budget: Budget): ReviewSession {
  const { view, index, current, resultPng } = claudeEvidence(home, session, budget);
  const { owner, startedAt } = view;
  check(owner && THREAD_ID.test(owner.user) && !/^[\\/]{2}/.test(view.project) &&
    !view.project.split(/[\\/]/).includes(".."));
  const project = realpathSync.native(view.project);
  check(!relative(project, view.project));
  const selection = () => reviewSelection(claudeSelectionDirOf(root), session, startedAt ?? null);
  const { marks, proof } = selection();
  const excluded = new Set<string>();
  for (const [key, mark] of Object.entries(marks)) {
    excluded.add(index.copies.get(key)?.of ?? index.byKey.get(key)?.id ?? mark.id);
    excluded.add(mark.id);
  }
  const blocked = new Set<string>();
  const byId = new Map<string, ClaudeImage>();
  for (const image of index.images) {
    byId.set(image.id, image);
    if (excluded.has(image.id)) {
      blocked.add(image.contentId);
      if (image.pixelSha256) blocked.add(image.pixelSha256);
    }
  }
  function picture(image: ClaudeImage, supported: boolean): ReviewPicture {
    const { id, contentId: digest, pixelSha256 } = image;
    supported &&= image.mime === "image/png" && image.base64Chars <= 24 * 1024 ** 2 &&
      !!pixelSha256 && !blocked.has(digest) && !blocked.has(pixelSha256);
    const pic: ReviewPicture = { id, digest, kind: image.source === "view" ? "view" : "upload", supported };
    if (supported) pic.data = () => {
      try {
        check(current() && selection().proof === proof && realpathSync.native(view.project) === project);
        const data = claudeImageData(index, image);
        check(data);
        const bytes = Buffer.from(data, "base64");
        return validPng(data, bytes) && decodePng(bytes).pixelSha256 === pixelSha256 ? data : null;
      } catch { return null; }
    };
    return pic;
  }

  const turns: ReviewTurn[] = view.turns.map(({ uploads, ...turn }) =>
    ({ ...turn, pictures: uploads.map(u => picture(byId.get(u.id)!, u.supported)), outputs: [] }));
  const prompts = new Map(turns.map(turn => [turn.id, turn]));
  const calls = new Set<string>(), reads = new Set<string>();
  const results = new Map<string, { turn: ReviewTurn; row: string }>();
  const answered = new Set<string>();
  let active: ReviewTurn | undefined;
  for (const row of index.chain) {
    const parts: Json[] = row.message?.content;
    if (row.type === "user" && prompts.has(row.uuid!)) {
      check((!row.origin || row.origin.kind === "user") && (!row.madeBy || row.madeBy === "user") &&
        !row.isSynthetic && !row.isApiErrorMessage && !row.sourceToolAssistantUUID);
      active = prompts.get(row.uuid!)!;
      const at = Date.parse(row.timestamp);
      if (Number.isFinite(at)) active.at = at;
      reads.clear();
    } else if (active && row.type === "assistant") {
      for (const part of parts) if (part.type === "tool_use") {
        check(typeof part.id === "string" && part.id && !calls.has(part.id));
        calls.add(part.id);
        if (part.name === "Read" && typeof part.input?.file_path === "string" && part.input.file_path)
          reads.add(part.id);
      }
      if (active.complete && row.message.stop_reason === "end_turn")
        active.reply = parts.filter(p => p.type === "text").map(p => p.text).join("\n");
    } else if (active && row.type === "user" && Array.isArray(parts)) {
      for (const part of parts) if (part.type === "tool_result") {
        const id = part.tool_use_id;
        check(typeof id === "string" && !answered.has(id));
        answered.add(id);
        if (reads.delete(id) && !part.is_error && !row.isMeta && !row.toolUseResult?.error)
          results.set(id, { turn: active, row: row.uuid! });
      }
    }
  }
  // Read results are outputs only. Never treat their text, a CAM fetch or a
  // different tool's image as the user's design or their selection.
  for (const image of index.images) {
    if (image.source !== "view" || !image.toolUseId || image.fetchedId) continue;
    const result = results.get(image.toolUseId);
    if (result?.row === image.recordUuid) result.turn.outputs!.push(picture(image, resultPng(image)));
  }
  const notes = new Map<string, Notes>(), known = new Set<string>();
  for (const [i, turn] of turns.entries()) {
    for (const pic of [...turn.pictures, ...turn.outputs!]) if (pic.supported) known.add(pic.id);
    if (!turn.reply) continue;
    addNotes(notes, turn.reply, i + 1, id => known.has(id) ? id : null);
    turn.reply = withoutRecords(turn.reply);
  }
  for (const turn of turns) for (const pic of [...turn.pictures, ...turn.outputs!]) {
    const line = notes.get(pic.id)?.line;
    if (line && safeField(line)) pic.note = line;
  }
  return { project, stamp: stampOf(view.stamp, proof), owner, startedAt, turns };
}

export function reviewNative(home: string, host: "claude" | "antigravity", session: string, root: string,
    budget = nativeReadBudget()): ReviewSession | null {
  try {
    if (host === "claude") return claude(home, session, root, budget);
    return host === "antigravity" ? app(home, session, budget) : null;
  } catch { return null; }
}
