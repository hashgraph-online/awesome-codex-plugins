// Fold one host-verified turn from the same review. Selection, the picture
// under discussion and the source of a request may all be different.
import { reconcile, maxItems, unresolved } from "./reconcile.ts";
import { addRemarks, reportedCount } from "./remarks.ts";
import { norm, numberOf } from "./parse-text.ts";
import type { Reference, ReviewIntent, ReviewState, ReviewTurn } from "./types.ts";

const maxPictures = 128;

function unresolvedVersion(state: ReviewState, user?: ReviewIntent) {
  state.uncertain = true;
  delete state.taskUncertain;
  if (user) for (const update of user.updates) unresolved(state, update.text);
}

function clarified(state: ReviewState) {
  delete state.uncertain;
  delete state.taskUncertain;
  delete state.unresolved;
  delete state.reported;
}

function reference(state: ReviewState, ref: Reference, batch: number): number | null {
  const { pictures, focus, choice } = state;
  const count = pictures.length;
  let index: number | null;
  if ("nth" in ref) {
    // A second batch can introduce a competing meaning for "the second".
    if (batch > 1 && batch < count && ref.nth <= batch) return null;
    index = ref.nth - 1;
  } else if ("id" in ref || "label" in ref) {
    index = null;
    for (const [i, picture] of pictures.entries()) {
      const match = "id" in ref ? picture.id.toUpperCase() === ref.id.toUpperCase()
        : picture.label?.toLowerCase() === ref.label.toLowerCase();
      if (!match) continue;
      if (index !== null) return null;
      index = i;
    }
  } else {
    switch (ref.relative) {
      case "this":
        if (!batch && state.uncertain && !state.taskUncertain) return null;
        index = batch > 1 ? null : batch === 1 || count === 1 ? count - 1 : focus ?? choice;
        break;
      case "selected": index = state.uncertain && !state.taskUncertain ? null : choice; break;
      case "first": index = 0; break;
      case "latest":
      case "last": index = count - 1; break;
      case "previous": index = count - 2; break;
    }
  }
  return index !== null && Number.isInteger(index) && pictures[index]?.supported ? index : null;
}

// An aggregate report may refer to a different list. If a total is given,
// require it to describe exactly the requests on the current picture.
function matchesTotal(text: string, total: number) {
  const match = norm(text).match(/([一二两三四五六七八九十\d]+)[项处条点个](?:地方|问题|里|中)?(?:已经?)?(?:改|做|处理|解决|完成)|\bof (?:the )?(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b/);
  return !match || numberOf((match[1] || match[2]).replace("两", "二")) === total;
}

function applyIntent(state: ReviewState, uploads: number, user: ReviewIntent, assistant?: ReviewIntent) {
  if (uploads) state.lastBatch = uploads;
  if (user.kind !== "review") return;
  if (user.subject) state.subject = user.subject;
  if (user.choice === "clear") {
    state.choice = state.focus = null;
    delete state.lastBatch;
    state.cleared = true;
    clarified(state);
    return;
  }
  if (user.choice === "ambiguous" || user.uncertain) {
    unresolvedVersion(state, user);
    return;
  }
  const ref = user.choice ?? user.focus;
  const former = user.choice ? state.choice ?? state.focus : null;
  if (ref || user.updates.length) {
    // "Use this one" may follow the upload on the very next turn. Ordinary
    // status updates still concern the last explicitly discussed picture.
    const target = reference(state, ref ?? { relative: "this" }, ref ? state.lastBatch ?? 0 : uploads);
    if (target === null) {
      // Keep the last confirmed selection for disambiguation. Never fall
      // back to it to apply an edit intended for an inaccessible picture.
      unresolvedVersion(state, user);
      return;
    }
    if (user.choice) {
      state.choice = target;
      delete state.cleared;
      clarified(state);
    }
    state.focus = target;
    delete state.lastBatch;
  }
  if (state.focus === null || (state.uncertain && !state.taskUncertain && !ref)) return;
  // "The title looks good" might refer to two different requests. A
  // numbered clarification can resolve that, but never a disputed choice.
  if (state.taskUncertain && user.updates.some(update => update.items?.length)) clarified(state);
  const knownVersion = !state.uncertain;
  reconcile(state, state.focus, user.updates, false, former);
  if (user.updates.length) {
    delete state.reported;
    const update=user.updates[0];
    if (user.updates.length===1 && update.op==="done" && update.scope==="ambiguous" && update.text) {
      const done=reportedCount(update.text);
      const active=state.items.filter(t=>t.origin===state.focus && t.status!=="dropped");
      if (done && done<active.length && matchesTotal(update.text, active.length) && !active.some(t=>t.status==="done"))
        state.reported={done,origin:state.focus,total:active.length};
    }
  }
  if (knownVersion && state.uncertain) state.taskUncertain = true;
  if (assistant?.kind === "review" && !assistant.uncertain && !state.uncertain &&
      !(user.query && !user.updates.length)) {
    reconcile(state, state.focus, assistant.updates, true);
  }
}

export function applyReview(previous: ReviewState | null, turn: ReviewTurn, user: ReviewIntent,
  assistant?: ReviewIntent): ReviewState | null {
  if (user.kind === "private" || user.kind === "fresh") return null;
  const outputs = turn.complete ? turn.outputs ?? [] : [];
  if (!previous && !turn.pictures.length && !outputs.length) return null;
  const state: ReviewState = previous
    ? { ...previous, pictures: previous.pictures.slice(), items: previous.items.map(item => ({ ...item })) }
    : { pictures: [], choice: null, focus: null, items: [] };

  // Never evict and renumber old evidence. At capacity, freeze the prefix
  // until a new group starts, even when a later turn has no attachments.
  state.pictures.push(...turn.pictures.slice(0, maxPictures - state.pictures.length));
  if ((state.pictures.length < maxPictures && state.items.length < maxItems) || user.choice === "clear") {
    applyIntent(state, turn.pictures.length, user, turn.complete ? assistant : undefined);
    addRemarks(state,user,turn.pictures.length);
  }
  // A user cannot have referred to an image generated later in the turn.
  state.pictures.push(...outputs.slice(0, maxPictures - state.pictures.length));
  if (outputs.length) state.lastBatch = outputs.length;
  if (state.pictures.length >= maxPictures || state.items.length >= maxItems) unresolvedVersion(state);
  return state;
}
