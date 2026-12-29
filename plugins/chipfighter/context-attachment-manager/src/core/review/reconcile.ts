import { safeField } from "../handoff/match.ts";
import { safeFeedback } from "./feedback.ts";
import { conflictingAction, keys, named, replaced, sameRequest } from "./reconcile-text.ts";
import type { ReviewItem, ReviewState, TaskUpdate } from "./types.ts";

export const maxItems = 64;

// Keep short, direct clauses for clarification in this session only. Do not
// carry raw prompts, private remarks, contact details or filenames onward.
export function unresolved(state: ReviewState, text?: string) {
  state.uncertain = true;
  if (!text || !safeField(text) || !safeFeedback(text)) return;
  const sensitive = /(?:\d[\s().+-]*){7}|姓名|身份证|地址|电话|手机|微信|邮箱|联系人|住址|(?:\w|\p{Script=Han})\.[a-z]{2,}\b|\b(?:e-?mail|phone|name|address|contact|ssn|passport|private|file)\b/iu;
  if (sensitive.test(text.normalize("NFKC")) || state.unresolved?.includes(text)) return;
  state.unresolved = [...state.unresolved ?? [], text].slice(-8);
}

// A first report such as "the title is still wrong" can look like a
// correction. Don't fabricate a new item when there are competing targets.
function firstReport(items: ReviewItem[], update: TaskUpdate) {
  if (update.op !== "reopen" || !update.text || update.items || update.scope) return false;
  const words = keys(update.text);
  return words.length > 0 && !items.some(item => keys(item.text).some(word => words.includes(word)));
}

function add(items: ReviewItem[], state: ReviewState, origin: number, update: TaskUpdate) {
  const { text } = update;
  if (!text || !safeFeedback(text) || update.items || update.scope) return null;
  const repeated = items.find(item => sameRequest(item.text, text));
  if (repeated) return repeated;
  // Imported reviews may have gaps where another version's requests were
  // omitted. Never use the number of visible requests as the last number.
  const number = Math.max(0, ...state.items.map(item => item.number)) + 1;
  if (number > maxItems) return null;
  const old = replaced(items, text);
  if (old) old.status = "dropped";
  else if (old === null && items.length) unresolved(state, text);
  const item: ReviewItem = { number, origin, text, status: "open" };
  state.items.push(item);
  items.push(item);
  return item;
}

function resolve(items: ReviewItem[], update: TaskUpdate, touched: Set<number>): ReviewItem[] | null {
  if (update.scope === "ambiguous") return null;
  if (update.items) {
    const numbers = new Set(update.items);
    const matches = items.filter(item => numbers.has(item.number));
    if (update.text && matches.length === 1) {
      const present = keys(matches[0].text);
      if (keys(update.text).some(word => !present.includes(word))) return null;
    }
    return matches.length === numbers.size ? matches : null;
  }
  switch (update.scope) {
    case "all":
      if (update.text && /、|[一二两三四五六七八九十\d]+处/.test(update.text)) return named(items, update.text);
      return items.filter(item => item.status !== "dropped");
    case "remaining":
      return items.filter(item => !touched.has(item.number) && (item.status === "open" || item.status === "verify"));
    case "last": return items.slice(-1);
    default: return update.text ? named(items, update.text) : null;
  }
}

// Called only on the reducer's private copy. Numbers stay unique across a
// review, including cancelled items. A number alone cannot cross versions.
export function reconcile(state: ReviewState, origin: number, updates: TaskUpdate[], assistant: boolean,
  former: number | null = null) {
  const items = state.items.filter(item => item.origin === origin);
  const earlier = former === origin ? [] : state.items.filter(item => item.origin === former);
  const touched = new Set<number>();
  let ambiguous = false;
  for (const update of updates) {
    const { op } = update;
    if (assistant && op !== "verify" && op !== "done") continue;
    if (op === "add" || firstReport(items, update)) {
      const item = add(items, state, origin, update);
      if (!item) {
        state.uncertain = true;
        return;
      }
      item.status = "open";
      touched.add(item.number);
      continue;
    }
    // "I fixed the title. Switch to this one." Only an explicit name may
    // close an old request during a switch. Additions always use the new one.
    if (ambiguous && update.scope === "remaining") continue;
    const closing = earlier.length && !update.scope && !update.items && (op === "done" || op === "drop");
    const withdrawLast = op === "drop" && (update.scope === "last" || update.scope === "ambiguous") &&
      earlier.length === 1 && !items.length;
    const matches = withdrawLast ? earlier : resolve(closing ? [...items, ...earlier] : items, update, touched);
    const contradiction = (op === "done" || op === "verify") && update.text && matches?.length === 1 &&
      conflictingAction(matches[0], update.text);
    if (!matches || contradiction || !matches.length && update.scope !== "remaining") {
      // In "A is fixed, drop the rest", an unresolved A also leaves the
      // meaning of "the rest" unresolved.
      if (!assistant) unresolved(state, update.text);
      ambiguous = true;
      continue;
    }
    for (const item of matches) {
      touched.add(item.number);
      if (assistant) {
        if (item.status === "open") item.status = "verify";
      } else if (op === "reopen") {
        item.status = "open";
      } else if (item.status !== "dropped") {
        item.status = op === "drop" ? "dropped" : op;
      }
    }
  }
}
