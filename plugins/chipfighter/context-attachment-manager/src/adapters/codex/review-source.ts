// One main Codex conversation. A user event proves authorship, while the
// matching response item proves the ordered image occurrences and their IDs.
import { createHash } from "node:crypto";
import { lstatSync, realpathSync } from "node:fs";
import { isAbsolute, relative } from "node:path";
import { safeField } from "../../core/handoff/match.ts";
import { nativeReadBudget, validPng } from "../../core/handoff/native.ts";
import { addNotes, withoutRecords, type Notes } from "../../core/notes.ts";
import { selectionDirOf } from "../../core/paths.ts";
import { decodePng } from "../../core/png.ts";
import { reviewSelection } from "../../core/review/selection.ts";
import type { ReviewPicture, ReviewSession, ReviewTurn } from "../../core/review/types.ts";
import type { Selection } from "../../core/selection.ts";
import { hostMarkup, imageTag } from "../protocols/handoff.ts";
import { record } from "../protocols/json-fields.ts";
import { isUserThread } from "./binding.ts";
import { pureGeneration } from "./generated.ts";
import { PLUGIN, SERVER_NAME } from "./install.ts";
import { nativeOwner } from "./native-boundary.ts";
import { check, reviewPng, reviewRollout } from "./review-rollout.ts";
import { buildIndex, verifiedImages, type IndexedImage, type Parsed } from "./thread-index.ts";

type Json = Record<string, any>;
const token = (v: unknown): v is string => typeof v === "string" && /^[\w.:@-]{1,256}$/.test(v);
const ok = (p: Json) => (p.status == null || p.status === "completed") && !p.error && !p.aborted && !p.isError && !p.is_error;

function pictures(rows: Parsed[], session: string, marks: Selection["unchecked"], current: () => boolean) {
  const index = buildIndex(session, rows, { strict: true, chronologicalNames: true });
  const originals = rows.filter(row => row.type === "response_item");
  const excluded = new Set<string>();
  for (const [key, mark] of Object.entries(marks)) {
    excluded.add(index.copies.get(key)?.of ?? index.byKey.get(key)?.id ?? mark.id);
    excluded.add(index.aliases?.get(mark.id)?.id ?? mark.id);
  }
  const blocked = new Set<string>();
  const byItem = new Map<number, IndexedImage[]>();
  for (const image of index.images) {
    if (excluded.has(image.id)) {
      blocked.add(image.contentId);
      if (image.pixelSha256) blocked.add(image.pixelSha256);
    }
    const list = byItem.get(image.item) ?? [];
    list.push(image);
    byItem.set(image.item, list);
  }
  return (item: number, kind: ReviewPicture["kind"]) => {
    const found: ReviewPicture[] = [];
    for (const image of byItem.get(item) ?? []) {
      if (index.nativeVideoKeys?.has(image.key) || image.fetchedId) continue;
      if (kind === "upload") check(image.source === "upload");
      const supported = image.mime === "image/png" && !!image.pixelSha256 &&
        !blocked.has(image.contentId) && !blocked.has(image.pixelSha256) && reviewPng(originals[item], image.part);
      const picture: ReviewPicture = { id: image.id, digest: image.contentId, kind, supported, label: image.label };
      if (supported) picture.data = () => {
        try {
          if (!current()) return null;
          const data = verifiedImages(index).data(image);
          if (!data) return null;
          const bytes = Buffer.from(data, "base64");
          return validPng(data, bytes) && decodePng(bytes).pixelSha256 === image.pixelSha256 ? data : null;
        } catch { return null; }
      };
      found.push(picture);
    }
    return found;
  };
}

function namespace(previous: boolean, p: Json, turn: string) {
  const info = p.internal_chat_message_metadata_passthrough;
  if (info?.turn_id !== turn || !Array.isArray(p.content)) return previous;
  for (const [i, part] of p.content.entries()) {
    const origin = info.content_item_metadata?.[i]?.provenance;
    if (info.content_item_kinds?.[i] !== "tools.deferred_namespaces" ||
        origin?.type !== "tool" || origin.namespace !== "tool_search") continue;
    check(part.type === "input_text" && typeof part.text === "string");
    const lines = part.text.trim().split(/\r?\n/);
    check(lines[0] === "<tools>" && lines.indexOf("</tools>") === lines.length - 1);
    const present = lines.includes("- mcp__" + SERVER_NAME);
    if (lines[1] === "Deferred tool namespaces:") previous = present;
    else if (lines[1] === "Added deferred tool namespaces:") previous ||= present;
    else if (lines[1] === "Removed deferred tool namespaces:") previous &&= !present;
    else return false;
  }
  return previous;
}

type Witness = { text: string; images?: number };
function eventPrompt(p: Json): Witness {
  if (p.type === "user_message") {
    check(typeof p.message === "string");
    const count = p.images == null && p.local_images == null ? undefined : (p.images ?? 0) + (p.local_images ?? 0);
    return { text: p.message, images: count };
  }
  const parts: Json[] = p.item.content;
  check(parts.every(part => (part.type === "text" && typeof part.text === "string") ||
    part.type === "image" || part.type === "local_image"));
  const words = parts.filter(part => part.type === "text");
  return { text: words.map(part => part.text).join("\n"), images: parts.length - words.length };
}

function userPrompt(p: Json): Witness | undefined {
  const info = p.internal_chat_message_metadata_passthrough;
  const kinds = info?.content_item_kinds;
  const metadata = info?.content_item_metadata;
  const parts: Json[] = p.content;
  if (!Array.isArray(parts) || !ok(p) ||
      (kinds != null && (!Array.isArray(kinds) || kinds.length !== parts.length ||
        !kinds.every(k => k === "user.text" || k === "user.image"))) ||
      (metadata != null && (!Array.isArray(metadata) || metadata.length !== parts.length ||
        !metadata.every(m => m?.provenance?.type === "user")))) return;
  const words: string[] = [];
  let images = 0;
  for (const part of parts) {
    if (part?.type === "input_image") images++;
    else if (part?.type === "input_text" && typeof part.text === "string") {
      if (!imageTag.test(part.text)) words.push(part.text);
    } else return;
  }
  const text = words.join("\n");
  if (!hostMarkup.test(text) && (text.trim() || images)) return { text, images };
}

type Task = {
  id: string; turns: ReviewTurn[]; events: (Witness & { type: string })[];
  allowed: boolean; disabled: boolean; done: boolean; interrupted: boolean; compacted?: boolean;
  reply?: string; pending: Map<string, Json>;
};

function outputKind(call: Json) {
  if (call.type === "function_call") {
    if (call.name === "view_image") return "view";
    if (pureGeneration(call)) return "generated";
    return "tool";
  }
  if (call.name !== "exec" || (call.namespace != null && call.namespace !== "functions") ||
      typeof call.input !== "string") return "tool";
  const input = call.input.replace(/^\/\/ @exec:[^\n]*\n/, "");
  if (pureGeneration({ ...call, input })) return "generated";
  return /^\s*image\(\s*await\s+tools\.view_image\s*\(/.test(input) ? "view" : "tool";
}

function standaloneCompaction(task: Task) {
  return task.compacted && task.done && !task.interrupted && !task.disabled &&
    !task.events.length && !task.turns.length;
}

function readTurns(rows: Parsed[], session: string, cwd: string, get: ReturnType<typeof pictures>) {
  const calls = new Set<string>(), ids = new Set<string>(), seen = new Set<string>();
  const turns: ReviewTurn[] = [];
  let active: Task | undefined;
  let enabled = false, item = -1;
  function commit(task: Task) {
    if (enabled && standaloneCompaction(task)) return;
    if (task.disabled || !enabled || !task.allowed) {
      turns.length = 0;
      return;
    }
    const { events } = task;
    if (!events.length && !task.turns.length) return;
    // Some writers emit both events for each action. They must agree in
    // order, even when the same text occurs more than once during steering.
    const streams = events.length === task.turns.length ? [events] :
      ["user_message", "item_completed"].map(type => events.filter(e => e.type === type));
    for (const stream of streams) {
      check(stream.length === task.turns.length && stream.every((e, i) =>
        e.text === task.turns[i].prompt && (e.images == null || e.images === task.turns[i].pictures.length)));
    }
    const last = task.turns.at(-1)!;
    if (task.done && !task.interrupted) {
      for (const turn of task.turns) turn.complete = true;
      if (task.reply) last.reply = task.reply;
    }
    if (task.interrupted) for (const turn of task.turns) turn.calls = [];
    turns.push(...task.turns);
  }
  for (let i = 1; i < rows.length; i++) {
    const { type, payload: p, timestamp } = rows[i];
    check(type !== "session_meta");
    if (type === "event_msg" && p.type === "task_started") {
      if (active) commit(active);
      const id = p.turn_id;
      check(token(id) && !seen.has(id) && nativeOwner(session, p, id) &&
        (p.turn_attribution == null || record(p.turn_attribution) && nativeOwner(session, p.turn_attribution, id)));
      seen.add(id);
      active = { id, turns: [], events: [], allowed: false, disabled: false,
        done: false, interrupted: false, pending: new Map() };
      continue;
    }
    if (type === "response_item") item++;
    check(active && nativeOwner(session, p, active.id));
    if (type === "turn_context") {
      check(p.cwd == null || p.cwd === cwd);
      const disabled = p.disabled_plugin_ids;
      check(disabled == null || (Array.isArray(disabled) && disabled.every(token)));
      active.disabled ||= !!disabled?.some((id: string) => id.split("@")[0] === PLUGIN);
      active.allowed = p.turn_id === active.id && Array.isArray(disabled);
      continue;
    }
    if (type === "token_usage_record") {
      check(p.thread_id === session && p.turn_id === active.id);
      continue;
    }
    if (type === "compacted") { active.compacted = true; continue; }
    if (type === "event_msg") {
      if (p.type === "user_message" || p.type === "item_completed") {
        check(!active.done);
        active.events.push({ type: p.type, ...eventPrompt(p) });
      } else if (p.type === "task_complete") {
        check(!active.done && p.turn_id === active.id);
        active.done = true;
        active.interrupted ||= !ok(p);
        if (p.last_agent_message != null && p.last_agent_message !== active.reply) active.reply = undefined;
      } else {
        check(!/rollback|rolled_back|entered_review_mode/.test(p.type));
        active.interrupted = true;
      }
      continue;
    }
    const info = p.internal_chat_message_metadata_passthrough;
    check(info == null || record(info) && nativeOwner(session, info, active.id));
    if (p.type === "message" && p.role === "developer") {
      enabled = namespace(enabled, p, active.id);
      if (!enabled) turns.length = 0;
      continue;
    }
    if (p.type === "message" && p.role === "user") {
      const prompt = userPrompt(p);
      if (!prompt) continue;
      check(!active.done);
      const uploads = get(item, "upload");
      check(uploads.length === prompt.images);
      const at = Date.parse(timestamp ?? "");
      active.turns.push({ id: active.id, promptId: token(p.id) ? p.id : String(item), prompt: prompt.text,
        ...(Number.isFinite(at) ? { at } : {}), complete: false, pictures: uploads, outputs: [], calls: [] });
      active.reply = undefined;
      continue;
    }
    const turn = active.turns.at(-1);
    if (p.type === "message" && p.role === "assistant") {
      check(!active.done);
      active.reply = undefined;
      if (turn && ok(p) && (p.phase == null || p.phase === "final_answer") && Array.isArray(p.content) &&
          p.content.every((part: Json) => part?.type === "output_text" && typeof part.text === "string")) {
        active.reply = p.content.map((part: Json) => part.text).join("\n");
      }
    } else if (p.type === "function_call" || p.type === "custom_tool_call") {
      check(!active.done && token(p.call_id) && !calls.has(p.call_id) && token(p.name));
      calls.add(p.call_id);
      if (p.id != null) {
        check(token(p.id) && !ids.has(p.id));
        ids.add(p.id);
      }
      active.reply = undefined;
      if (!turn || !ok(p)) continue;
      active.pending.set(p.call_id, p);
      turn.calls!.push({ id: p.id ?? "", callId: p.call_id, name: p.name });
    } else if (p.type === "function_call_output" || p.type === "custom_tool_call_output") {
      const call = active.pending.get(p.call_id);
      active.pending.delete(p.call_id);
      if (!call || !turn || !ok(p) || p.type !== call.type + "_output") continue;
      check(!active.done);
      if (/(?:^|__)cam_view_image$/.test(call.name) || (call.type === "custom_tool_call" &&
          typeof call.input === "string" && call.input.includes("cam_view_image"))) continue;
      turn.outputs!.push(...get(item, outputKind(call)));
    } else if (p.type === "image_generation_call" && turn && ok(p)) {
      check(!active.done);
      active.reply = undefined;
      turn.outputs!.push(...get(item, "generated"));
    }
  }
  check(active && !active.interrupted);
  commit(active);
  check(turns.length > 0 && (turns.at(-1)!.id === active.id || standaloneCompaction(active)));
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
  return turns;
}

export function codexReview(home: string, session: string, root: string,
    budget = nativeReadBudget(512 * 1024 ** 2)): ReviewSession | null {
  try {
    const source = reviewRollout(home, session, budget);
    const { rows } = source;
    const meta = rows[0].payload;
    check(rows[0].type === "session_meta" && rows[0].offset === 0 && meta.id === session &&
      isUserThread(meta) && nativeOwner(session, meta) && meta.history_base == null &&
      (["cli", "vscode", "appServer", "app_server", "desktop"].includes(meta.source) ||
       (meta.source?.custom === "desktop" && Object.keys(meta.source).length === 1)));
    const { cwd, creator_user_id: user, creator_account_id: account } = meta;
    check(token(user) && token(account) && isAbsolute(cwd) && !/^[\\/]{2}/.test(cwd) &&
      !cwd.split(/[\\/]/).includes("..") && lstatSync(cwd).isDirectory());
    const project = realpathSync.native(cwd);
    check(!relative(cwd, project));
    const started = meta.timestamp ?? rows[0].timestamp;
    const startedAt = typeof started === "string" && Number.isFinite(Date.parse(started)) ? started : undefined;
    const read = () => reviewSelection(selectionDirOf(root), session, startedAt ?? null);
    const { marks, proof } = read();
    const stamp = createHash("sha256").update(JSON.stringify([source.file, source.key, source.digest, proof])).digest("hex");
    const current = () => read().proof === proof && realpathSync.native(cwd) === project && source.current();
    const turns = readTurns(rows, session, cwd, pictures(rows, session, marks, current));
    return { owner: { user, account }, stamp, project, startedAt, turns };
  } catch { return null; }
}
