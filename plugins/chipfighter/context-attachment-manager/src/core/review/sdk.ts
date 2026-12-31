// One instance per authenticated bridge connection. Retain only observed
// revisions and the host's display order. Recheck visibility on every lookup.
import { createHash } from "node:crypto";
import { forgetReview } from "../handoff/match.ts";
import { fields, requireInput } from "../project/policy.ts";
import type { ProjectStore } from "../project/store.ts";
import { ProjectError, type ProjectIdentity } from "../project/types.ts";
import { parseReview } from "./intent.ts";
import { applyReview } from "./reduce.ts";
import { continuesAfter, crossQuestion, relevant, reviewPrompt, sameSubject, visualAnchor, withdrawSharing } from "./route.ts";
import type { ProjectReviewInput } from "./sdk-types.ts";
import type { ReviewState, ReviewTurn, SharedReview } from "./types.ts";

function validate(input: ProjectReviewInput) {
  fields(input, ["user", "reply", "pictures", "previous"]);
  const { user, reply, pictures, previous } = input;
  requireInput(typeof user === "string" && (reply === undefined || typeof reply === "string"));
  if (pictures !== undefined) {
    requireInput(Array.isArray(pictures) && pictures.length < 128 && new Set(pictures).size === pictures.length &&
      pictures.every(id => typeof id === "string" && /^V-[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(id)));
  }
  if (previous !== undefined) {
    fields(previous, ["key", "base"]);
    requireInput(typeof previous.key === "string" && /^[a-f0-9-]{16,64}$/i.test(previous.key) &&
      Number.isSafeInteger(previous.base) && previous.base > 0);
  }
}

function conflict(): never {
  throw new ProjectError("conflict", "Review changed or unavailable. Check the current selection before editing.");
}

function sameOrder(a: readonly string[], b: readonly string[]) {
  return a.length === b.length && a.every((id, i) => id === b[i]);
}

function initial(ids: readonly string[], current?: SharedReview): ReviewState {
  const pictures = ids.map(id => ({ id, digest: id, kind: "project" as const, supported: true }));
  const origin = current ? ids.indexOf(current.id) : -1;
  if (!current || origin < 0) return { pictures, choice: null, focus: null, items: [] };
  return { pictures, subject: current.subject, choice: origin, focus: origin,
    items: current.items.map(item => ({ ...item, origin })) };
}

export function sdkReview(store: ProjectStore) {
  let seen: ProjectReviewInput["previous"];
  let group: readonly string[] = [];
  let pending: readonly string[] | undefined;
  let interrupted = false;
  let detached = false;
  let uncertain = false;
  const recent = new Map<string, NonNullable<typeof seen>>();
  function unresolved() {
    uncertain = true;
    return null;
  }
  function reset() {
    seen = undefined;
    group = [];
    pending = undefined;
    interrupted = uncertain = false;
    detached = true;
    return null;
  }
  return async (who: ProjectIdentity, input: ProjectReviewInput): Promise<SharedReview | null> => {
    validate(input);
    const user = reviewPrompt(input.user);
    if (forgetReview(input.user) || withdrawSharing(input.user)) {
      // A private aside is just a context boundary. An explicit request
      // to forget the review can also withdraw this exact observed revision.
      const anchor=input.previous ?? (!interrupted && !pending && !input.pictures ? seen : undefined);
      reset();
      if (!anchor) return null;
      const row=store.reviews(who).find(r=>r.key===anchor.key);
      if (!row) return null;
      if (row.revision!==anchor.base) conflict();
      await store.saveReview(who,{key:row.key,base:row.revision,subject:row.subject,
        version:row.version,items:[],clear:true});
      return null;
    }
    if (user.kind === "private" || user.kind === "fresh") return reset();
    const turn: ReviewTurn = { id: who.turn, prompt: input.user, pictures: [],
      complete: input.reply !== undefined, reply: input.reply };
    // A display is host evidence even if this message only inspects a draft
    // or leaves its selection unresolved. Keep it separate from the last pick.
    if (input.pictures) pending = input.pictures;
    if (input.pictures?.length) interrupted = !relevant(input.user);
    if (user.kind !== "review") {
      if (!input.pictures?.length && !continuesAfter(turn)) interrupted = true;
      return null;
    }
    const ref = user.choice ?? user.focus;
    const relative = typeof ref === "object" && "relative" in ref ? ref.relative : undefined;
    const recall = crossQuestion(input.user, user);
    const version = typeof ref === "object" && "nth" in ref && /版|\bversion\b/i.test(input.user);
    // A topic change suspends implicit replies until a visual reference or
    // an explicit host binding reestablishes the subject.
    const explicit = input.previous || user.subject || ref === "clear" || relative === "selected" || version || recall;
    if (interrupted && !explicit && !visualAnchor(input.user)) return null;
    if (user.uncertain || user.choice === "ambiguous") return unresolved();
    const write = !!user.choice || !!user.updates.length;
    if (!write && !user.query) return user.focus ? unresolved() : null;
    if (uncertain && write && !user.choice && !user.focus && !input.previous) return null;
    const records = store.reviews(who);
    const anchor = input.previous ?? seen;
    // A delayed final answer for an earlier turn must not reopen a task
    // the user has since accepted, even on the same connection.
    const prior = recent.get(who.turn);
    if (write && prior && (prior.key !== anchor?.key || prior.base !== anchor.base)) conflict();
    let current = anchor && records.find(row => row.key === anchor.key);
    if (anchor && (!current || write && current.revision !== anchor.base)) {
      if (write) conflict();
      return null;
    }
    if (current && user.subject && !sameSubject(user.subject, current.subject)) {
      if (input.previous) return unresolved();
      current = undefined;
    }
    if (!current && !write) {
      if (detached) return null;
      const matches = records.filter(row => !user.subject || sameSubject(user.subject, row.subject));
      if (matches.length !== 1) return unresolved();
      current = matches[0];
    }
    // A bare feedback number can never select an unrelated project review.
    if (!current && (!user.choice || user.choice === "clear")) return unresolved();
    const original = current && current.key === seen?.key && current.revision === seen.base ? group : [];
    let ids = pending ?? original;
    if (current && pending && !sameOrder(pending, original)) {
      // Showing other drafts never redirects their feedback to the old pick.
      // A direct reference to the selected original can still recover it.
      const contains = ids.includes(current.id);
      if (ids.length > 1 && relative === "this") return null;
      if (user.choice && user.choice !== "clear") {
        if (!contains && !input.previous && !user.subject) current = undefined;
      } else if (!contains) {
        const restore = !input.pictures && !user.focus && (input.previous || recall && !write);
        if (relative !== "selected" && !restore) return null;
        ids = original;
      } else if (ids.length > 1 && !ref && !input.previous && !recall) {
        return null;
      }
    }

    // A shared record has exactly one original. Its ordinal in the source
    // session does not prove the identity of any of the other drafts.
    if (!ids.length && typeof ref === "object" && relative !== "this" && relative !== "selected" &&
        !("nth" in ref && ref.nth === current?.version && !user.choice)) return unresolved();
    const state = initial(ids.length ? ids : current ? [current.id] : [], current);
    const assistant = input.reply ? parseReview(input.reply, "assistant") : undefined;
    const intent = !ids.length && user.focus && "nth" in user.focus ? { ...user, focus: undefined } : user;
    const next = applyReview(state, turn, intent, assistant);
    if (!next) return unresolved();
    if (next.cleared && current) {
      await store.saveReview(who, { key: current.key, base: current.revision, subject: current.subject,
        version: current.version, items: [], clear: true });
      return reset();
    }
    const choice = next.choice;
    if (next.uncertain || choice === null || next.focus !== choice) return unresolved();
    if (write) {
      const id = next.pictures[choice].id;
      const items = next.items.filter(item => item.origin === choice)
        .map(({ number, text, status }) => ({ number, text, status }));
      // A stable first-write key prevents a retried turn from creating a
      // second copy or restoring a review after withdrawal.
      const key = current?.key ?? createHash("sha256")
        .update(JSON.stringify(["sdk-review", who.actor, who.session, who.turn])).digest("hex");
      current = await store.saveReview(who, { key, base: current?.revision ?? 0,
        subject: current?.subject ?? next.subject ?? "Design", id, items,
        version: current?.id === id ? current.version : choice + 1 }) ?? undefined;
    }
    if (!current) return null;
    seen = { key: current.key, base: current.revision };
    recent.set(who.turn, seen);
    if (recent.size > 64) recent.delete(recent.keys().next().value!);
    group = ids;
    pending = undefined;
    interrupted = false;
    uncertain = false;
    detached = false;
    return current;
  };
}
