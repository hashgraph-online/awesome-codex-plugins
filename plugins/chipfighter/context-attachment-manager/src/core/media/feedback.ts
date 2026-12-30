// Across worker and RPC boundaries pass only these codes, never exception text.
export const mediaPrepareMs = { audio: 20_000, video: 55_000 };
export const duplicateMedia: [string, string] = ["同一组片段已多次交付，本次未重复附加。",
  "These clips have already been delivered several times. No new media was attached."];
const videoErrors = ["noAudio", "selectTrack", "videoRange", "videoPage", "videoCursor"] as const;
export type MediaFeedback = "audioRange" | typeof videoErrors[number] | "duplicate";
export type MediaResult = string | { feedback: MediaFeedback } | null;

export function isMediaFeedback(kind: "audio" | "video", value: unknown): value is MediaFeedback {
  return value === "duplicate" || (kind === "audio" ? value === "audioRange" : videoErrors.some(v => v === value));
}

export class MediaRequestError extends Error {
  readonly feedback: MediaFeedback;
  constructor(feedback: MediaFeedback, message: string = feedback) {
    super(message);
    this.feedback = feedback;
  }
}
