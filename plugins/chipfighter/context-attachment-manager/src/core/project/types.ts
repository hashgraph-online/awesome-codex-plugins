// Local project collaboration. Host-proven identity never comes from tool arguments.
import type { SharedReview } from "../review/types.ts";
export const projectHosts = ["codex", "claude", "antigravity", "sdk"] as const;
export type ProjectHost = typeof projectHosts[number];
export const kinds = ["image", "pdf", "audio", "video", "log"] as const;
export type Kind = typeof kinds[number];
export type ProjectIdentity = {
  project: string; host: ProjectHost; actor: string; session: string; turn: string; call?: string;
};
export type View = {
  page?: number; firstLine?: number; lastLine?: number; start?: number; end?: number;
  frames?: number; track?: number; sound?: boolean; format?: "preview" | "original" | "pdf";
};
export type MediaPart = { type: "text"; text: string } | {
  type: "image" | "audio" | "document"; mimeType: string; data: string;
};
export type Rendered = {
  parts: MediaPart[]; summary: string; next?: View; repeated?: boolean;
  media?: { times?: number[]; stream?: number; start?: number; end?: number; rate?: number; channels?: number };
};
export type Access = {
  list: Kind[]; read: Kind[]; publish: Kind[]; decide: boolean; expires: number; review?: boolean;
};
export type Participant = {
  key: string; host: ProjectHost; fingerprint: string; requested: number; access: Access | null;
};
// A restriction authorizes one PDF page, a contiguous range of log lines, or
// a half-open time interval. Even a participant with original access must obey it.
export type Slice = { page: number } | { firstLine: number; lastLine: number } | { start: number; end: number };
export type Sharing = { hosts: ProjectHost[]; limit?: Slice };
export type WatchSettings = { hosts: ProjectHost[]; kinds: Kind[] };
export type Revision = {
  id: string; asset: string; title: string; version: number; kind: Kind; mime: string; bytes: number;
  source: ProjectHost | "owner"; at: number; sharing: Sharing; reviewOnly?: true;
};
export type Decision = {
  slot: string; id: string; revision: number; note: string; by: ProjectHost | "owner"; at: number;
};
export type ProjectState = {
  reviews?: SharedReview[];
  watch?: WatchSettings | null;
  name: string; enabled: boolean; used: number; quota: number; inbox: boolean;
  peers: (Participant & {publishable: Kind[]})[]; versions: Revision[]; decisions: Decision[]; history: Decision[];
};
export type Management =
  | { op: "clearReview"; key: string; base: number }
  | { op: "watch"; settings: WatchSettings | null }
  | { op: "enable"; enabled: boolean }
  | { op: "access"; key: string; access: Access | null }
  | { op: "share"; id: string; sharing: Sharing }
  | { op: "decide"; slot: string; id: string; base: number; note?: string }
  | { op: "quota"; bytes: number }
  | { op: "inbox"; enabled: boolean; create?: boolean }
  | { op: "forget"; id: string }
  | { op: "gc" };
export type ProjectAction = "list" | "read" | "decide" | "publish";
export type CatalogQuery = { query?: string; kind?: Kind; offset?: number };
export type Publication = { file: string; title?: string; asset?: string };
export type Choice = { slot: string; id: string; base: number; note?: string };
export type Listing = {
  reviews?: SharedReview[];
  versions: (Omit<Revision, "sharing"> & { readable: boolean; limit?: Slice })[];
  decisions: Decision[]; next: number | null; write: { decide: boolean; publish: Kind[] };
};
export class ProjectError extends Error {
  readonly code: string;
  constructor(code: string, message: string) { super(message); this.code = code; }
}
