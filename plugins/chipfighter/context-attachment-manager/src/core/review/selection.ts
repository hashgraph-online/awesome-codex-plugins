// A review reference can outlive both the source turn and a selection
// change. Read the small selection file afresh even on a timestamp tie.
import { lstatSync, readFileSync } from "node:fs";
import { autoDefaultSince, fileFor, withAutoDefault, type Selection } from "../selection.ts";

export function reviewSelection(dir: string, session: string, started: string | null) {
  const file = fileFor(session, dir);
  const stat = lstatSync(file, { throwIfNoEntry: false });
  let own: Selection = { threadId: session, unchecked: {} };
  if (stat) {
    if (!stat.isFile() || stat.nlink !== 1 || stat.size > 8 * 1024 ** 2) throw Error("invalid selection");
    own = JSON.parse(readFileSync(file, "utf8"));
    if (own?.threadId !== session || !own.unchecked || typeof own.unchecked !== "object" ||
        Array.isArray(own.unchecked) || Object.values(own.unchecked).some(mark => typeof mark?.id !== "string") ||
        (own.auto !== undefined && typeof own.auto !== "boolean")) throw Error("invalid selection");
  }
  const since = started && autoDefaultSince(dir);
  const value = withAutoDefault(own, started, since && Number.isFinite(Date.parse(since)) ? since : null);
  if (!value.auto || value.inheritedFrom) throw Error("inactive selection");
  return { marks: value.unchecked, proof: JSON.stringify([value.autoSince, value.autoAt, value.unchecked]) };
}
