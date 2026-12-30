// The worker sees the request body and its local history, never transport credentials.
// Each port belongs to a single exchange. Only the engine may commit a receipt.
import type { MessagePort } from "node:worker_threads";
import type { ReplayReceipt } from "./replay.ts";

export type Work = {
  thread: string; turn: string | null; fork: string | null; sessions: string; dir: string;
  path: string; encoding?: string; limit: number; historyLimit: number; replayLimit?: number;
  native: boolean; resumeGroups: boolean;
};
export type Start = { port: MessagePort; work: Work };
export type Prepared = {
  decodedBytes: number | null; details: Record<string, unknown>; imageSizes?: Record<string, number>;
  body: Uint8Array; edited: boolean; fallback?: Uint8Array; report: Record<string, any>;
  receipt?: ReplayReceipt; rewriteMs: number;
};
export type Reply =
  | { type: "credit"; bytes: number }
  | { type: "selection" }
  | { type: "error"; large: boolean; limit?: number }
  | { type: "prepared"; value: Prepared };
export type Input = Uint8Array | null | number;
