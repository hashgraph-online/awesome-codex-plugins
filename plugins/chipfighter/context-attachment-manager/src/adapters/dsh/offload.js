// Purpose: v0.11 — what the dsh plugin (index.js) decides, apart from dsh itself so it can be tested without it: which
// image occurrences to mark as offloaded, and whether a step starts a new turn.
// Input: a dsh session (eventAt, deriveEventMessage, append) and its surface's event sequence numbers. Output: one
// image/offload event.

// Mark exactly `count` retained input images in request order, or all of them at a turn boundary.
// Image indexes count every image of a message, marked ones included, as dsh's own plugin does.
export function offloadImages(session, seqs, count) {
  const targets = [];
  const seen = new Set();
  for (const seq of seqs) {
    if (count <= 0) break;
    if (seen.has(seq)) continue;
    const event = session.eventAt(seq);
    if (!event || (event.type !== "user/message" && event.type !== "tool/result")) continue;
    const message = session.deriveEventMessage(event);
    if (!message) continue;
    const imageIndexes = [];
    let index = 0;
    for (const block of message.content) {
      if (count <= 0) break;
      if (block.type !== "image") continue;
      if (block.offloaded !== true) { imageIndexes.push(index); count--; }
      index++;
    }
    if (imageIndexes.length) {
      seen.add(seq);
      targets.push({ seq, imageIndexes });
    }
  }
  // A partial offload would persist even when the retry cannot meet the reported budget.
  if (!targets.length || (count !== Number.POSITIVE_INFINITY && count !== 0)) return false;
  session.append("image/offload", { targets });
  return true;
}

// A new turn starts when the agent's turn differs from the one it was last in (the first step seen counts too: on a
// resumed session every image on the surface is from before).
export function startsTurn(turnOf, agent, turn) {
  if (turnOf.get(agent) === turn) return false;
  turnOf.set(agent, turn);
  return true;
}
