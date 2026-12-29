// Host evidence only. There is no field for a model-authored task list,
// subject, version number, identity, file path or image data.
export type ProjectReviewInput = {
  /** Direct user message from this turn, without tools or retrieved context. */
  user: string;
  /** Complete ordered V- IDs shown for this choice, before the user spoke. */
  pictures?: readonly string[];
  /** Optional final assistant text from the same turn. */
  reply?: string;
  /** Restore the host's last observation when reconnecting. */
  previous?: { key: string; base: number };
};
