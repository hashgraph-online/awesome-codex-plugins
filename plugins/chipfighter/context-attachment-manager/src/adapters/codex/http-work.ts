// The worker sees the request body and its local history, never transport credentials.
// Each port belongs to a single exchange. Only the engine may commit a receipt.
import type { MessagePort } from "node:worker_threads";
import type { BodyTiming } from "../../core/engine/request-body.ts";
import type { ReplayReceipt } from "./replay.ts";
import type { ForkWitness } from "./thread-index.ts";

export type Work = {
  thread: string; turn: string | null; fork: string | null; sessions: string; dir: string;
  path: string; encoding?: string; limit: number; historyLimit: number; replayLimit?: number;
  native: boolean; resumeGroups: boolean;
  forkHeader?: string;
  largeForkHint?: boolean;
};
export type Start = { port: MessagePort; work: Work };
// Process-relative marks shared only within this exchange. The pool turns
// them into elapsed times before returning to the HTTP server.
export type WorkerTiming = BodyTiming & { startedAt: number; eofAt: number; readAt: number };
export type Prepared = {
  decodedBytes: number | null; details: Record<string, unknown>; imageSizes?: Record<string, number>;
  body: Uint8Array; edited: boolean; fallback?: Uint8Array; report: Record<string, any>;
  receipt?: ReplayReceipt; rewriteMs: number; standaloneForStats?: boolean;
  forkProof?: { witness: ForkWitness; selection: string };
  directForkForStats?: boolean;
};
export type Reply =
  | { type: "credit"; bytes: number }
  | { type: "selection" }
  | { type: "error"; large: boolean; limit?: number }
  | { type: "prepared"; value: Prepared; timing?: WorkerTiming };
export type Input = Uint8Array | null | number;
