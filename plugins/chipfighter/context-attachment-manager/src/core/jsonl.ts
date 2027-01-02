// Read complete JSONL records up to the size observed by the caller. An incomplete last line is retried on append.
// Memory for plain transcripts scales with the longest record, including when an old transcript is opened cold.
import { closeSync, openSync, readSync } from "node:fs";

export type VisitLine = (line: Buffer, offset: number) => void;

// The descriptor and the slice passed to visit are borrowed. Keep one window
// across reads so multi-megabyte media lines do not need a copy of every
// chunk followed by another copy of the entire line. Use explicit positions.
export function readLines(file: string | number, start: number, end: number, visit: VisitLine): number {
  if (start >= end) return start;
  const fd = typeof file === "number" ? file : openSync(file, "r");
  try {
    const block = 256 * 1024;
    let buffer = Buffer.allocUnsafe(Math.min(end - start, block));
    let position = start, pending = 0;
    while (position < end) {
      if (pending === buffer.length) {
        const larger = Buffer.allocUnsafe(pending + Math.min(pending, end - position));
        buffer.copy(larger);
        buffer = larger;
      }
      const read = readSync(fd, buffer, pending, Math.min(block, buffer.length - pending, end - position), position);
      if (!read) break;
      const chunk = buffer.subarray(0, pending + read);
      let from = 0;
      for (let newline = chunk.indexOf(10, pending); newline >= 0; newline = chunk.indexOf(10, from)) {
        visit(chunk.subarray(from, newline), position - pending + from);
        from = newline + 1;
      }
      if (from && from < chunk.length) chunk.copyWithin(0, from);
      pending = chunk.length - from;
      position += read;
    }
    return position - pending;
  } finally { if (typeof file !== "number") closeSync(fd); }
}

export function readRecord(file: string, offset: number, length: number,
  parse?: (bytes: Buffer) => Record<string, any>): Record<string, any> {
  const fd = openSync(file, "r");
  try {
    const buffer = Buffer.allocUnsafe(length);
    for (let read = 0; read < length;) {
      const count = readSync(fd, buffer, read, length - read, offset + read);
      if (!count) throw new Error("incomplete transcript record");
      read += count;
    }
    return parse ? parse(buffer) : JSON.parse(buffer.toString("utf8"));
  } finally { closeSync(fd); }
}
