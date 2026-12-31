// Parsed language is evidence, never a permission. Numbers are one-based.
export type Reference = { nth: number } | { id: string } | { label:string } |
  { relative: "this" | "latest" | "previous" | "first" | "last" | "selected" };
export type TaskUpdate = {
  op: "add" | "done" | "reopen" | "drop" | "verify";
  text?: string;        // Exact feedback or the user's named task (no invented summaries).
  items?: number[];     // Permanent feedback numbers on the anchored version.
  scope?: "all" | "remaining" | "last" | "ambiguous";
};
export type ReviewIntent = {
  kind: "none" | "review" | "private" | "fresh";
  choice?: Reference | "clear" | "ambiguous";
  focus?: Reference;    // Identified for feedback/inspection but NOT selected.
  updates: TaskUpdate[];
  remarks?: {text:string;version?:number}[];
  query?: "status" | "inspect" | "continue";
  subject?: string;     // Only an explicit short name such as 登录页, not a guess.
  uncertain?: boolean;
};

// Only host-side adapters build these records. Retain references, never base64 in the state.
export type ReviewPicture = {
  id: string;                   // stable native id in the source session, or V- for a catalog revision
  digest: string;               // stable content identifier (opaque to the reducer)
  note?: string | null;         // narrow display hint
  label?: string | null;
  kind?: "upload" | "generated" | "view" | "tool" | "project";
  supported: boolean;
  data?: () => string | null;   // verified original PNG base64 for this snapshot, or absent
};
export type ReviewTurn = {
  id: string;                   // host turn id
  prompt: string;               // direct user-authored text, never retrieved documents
  complete: boolean;
  reply?: string;               // final response only; never authoritative
  pictures: ReviewPicture[];
  outputs?: ReviewPicture[];
  calls?: {id:string;callId:string;name:string}[];
  receipts?: {marker:string;ids:string[]}[];
  promptId?: string;
  at?: number;
};
export type ReviewSession = {
  project:string; stamp:string; owner?:{user:string;account:string}; startedAt?:string; step?:number;
  turns: ReviewTurn[];
};

export type ReviewStatus = "open" | "verify" | "done" | "dropped";
export type ReviewItem = {
  number: number;
  text: string;
  status: ReviewStatus;
  // Index in this review's pictures (zero-based), including earlier drafts.
  origin: number;
};
export type ReviewState = {
  pictures: ReviewPicture[];  // references to evidence, not copies of bytes
  lastBatch?: number;         // Newly shown pictures awaiting an explicit reference.
  choice: number | null;      // index of explicit choice, independent of focus
  focus: number | null;
  items: ReviewItem[];
  remarks?: {text:string;origin:number}[];
  reported?: {done:number;origin:number;total:number};
  subject?: string;
  uncertain?: boolean;
  taskUncertain?: boolean;
  unresolved?: string[];       // Local clarification only. Never include in a SharedReview.
  cleared?: boolean;
};

// A project review points to a single explicitly selected project original.
// The version number records its position in the author's visual work.
export type SharedTask = { number:number; text:string; status:ReviewStatus };
export type SharedReview = {
  key:string; revision:number; subject:string; version:number;
  id:string; by:"codex"|"claude"|"antigravity"|"sdk"; at:number; items:SharedTask[];
};
export type ShareReview = {
  key:string; base:number; subject:string; version:number; id?:string;
  items:SharedTask[]; clear?:boolean;
};
