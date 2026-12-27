// The host adapter supplies these fields. They must never be taken from tool
// arguments. A project grant may span sessions. Its recordings cannot.
export type MediaProject = { host: "codex"; actor: string; project: string };
export type MediaScope = MediaProject & {
  thread: string;
  turn: string;
  window: string; // history branch, stable across compaction
  cutoff: number; // inclusive position of the verified host item
};
export type Recovery = "history" | "snapshot" | "unavailable";
export type AudioScope = MediaScope & { epoch: string };
export type AudioCall = AudioScope & {
  item: string; call: string; nested?: string; route: string; model: string; engine: string;
};
export type AudioChoice = (
  | { file: string; revision?: number }
  | { version: string }
) & { start?: number; end?: number };
export type AudioVersion = {
  version: string; file: string; revision: number;
  rate: number; channels: number; frames: number;
  at: number; cutoff: number; bytes: number;
};
export type AudioView = AudioVersion & {
  occurrence: string; part: number; first: number; last: number;
  exact: boolean; recovery: "snapshot"; digest: string; renderedBytes?: number;
};
export type AudioGroup = { receipt: string; expires: number; views: AudioView[] };
