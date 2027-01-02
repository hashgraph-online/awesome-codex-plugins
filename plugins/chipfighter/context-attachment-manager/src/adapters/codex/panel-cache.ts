// Sparse read hints for the Codex grid. Each hit still parses the JSON from
// the host's file, including names, annotations, actions and branch metadata.
// The disk format contains no text, paths, media samples or JSON fragments.
import { createHash, randomUUID } from "node:crypto";
import { closeSync, fstatSync, lstatSync, mkdirSync, openSync, readFileSync, readSync, realpathSync, renameSync, statSync, unlinkSync, writeFileSync, type Stats } from "node:fs";
import { join, resolve } from "node:path";
import { cachedFile, CONTENT_DIGEST } from "../../core/disk-cache.ts";
import { readLines } from "../../core/jsonl.ts";
import { panelCacheDirOf } from "../../core/paths.ts";
import type { ImageDigest } from "../../core/images.ts";

const MiB = 1024 ** 2;
const MIN_PAGE = 8 * MiB, MAX_INDEX = 4 * MiB, MAX_FIELDS = 32_768;
const HEAD = 512, TAIL = 256;
const digest = (s: string) => createHash("sha256").update(s).digest("hex");
type Picture = [string, string | null, number | null, number | null];
type Gap = [start: number, bytes: number, image?: Picture];
type Row = [offset: number, length: number, gaps: Gap[], check: string, kept?: string[]];
type Guide = { source: string; size: number; mtime: number; ctime: number; end: number; rows: Row[] };
export type PanelSlice = { length: number; event: boolean; kept?: string[]; images: Map<string, { bytes: number; image: Picture }> };
export const panelKeyDigest = digest;
type Visit = (line: Buffer, offset: number, slice?: PanelSlice) => void;

// Normal history readers may supply hints during their own scans. They never
// consult a saved index, including when verifying model or project access.
let producer: string | undefined;
export function setPanelCacheProducer(root: string | undefined) { producer = root; }

function directory(root: string, create: boolean) {
  if (create) mkdirSync(root, { recursive: true, mode: 0o700 });
  const base = realpathSync(root);
  const dir = panelCacheDirOf(base);
  for (const path of [join(base, "cache"), dir]) {
    if (create && !lstatSync(path, { throwIfNoEntry: false })) mkdirSync(path, { mode: 0o700 });
    if (!lstatSync(path).isDirectory() || realpathSync(path) !== path) throw Error("Unexpected panel cache directory");
  }
  return dir;
}

function check(ok: unknown): asserts ok {
  if (!ok) throw Error("Stale panel cache");
}

const count = (n: number) => Number.isSafeInteger(n) && n >= 0;
const hex = (value: unknown) => typeof value === "string" && CONTENT_DIGEST.test(value);

function validate(row: Row, from: number, end: number) {
  const [offset, length, fields, hash, kept] = row;
  check(count(offset) && offset >= from && count(length) && length >= 65536 && offset + length < end && hex(hash));
  check(Array.isArray(fields) && fields.length <= MAX_FIELDS);
  if (kept !== undefined) check(!fields.length && Array.isArray(kept) && kept.length <= MAX_FIELDS && kept.every(hex));
  let last = 0;
  for (const [start, bytes, image] of fields) {
    check(count(start) && start > last && count(bytes) && bytes >= 65536 && start + bytes < length);
    if (image !== undefined) {
      check(Array.isArray(image) && image.length === 4 && hex(image[0]) && (image[1] === null || hex(image[1])) &&
        (image[2] === null || count(image[2])) && (image[3] === null || count(image[3])));
    }
    last = start + bytes;
  }
}

// Omit only interiors of unescaped ASCII strings already parsed on a full
// scan. Duplicate events and compaction markers have no live fields.
// Keep both edges, including the exact bytes used by append verification.
function ranges(length: number, fields: Gap[], visit: (start: number, end: number, gap?: Gap) => void) {
  if (!fields.length) {
    visit(0, HEAD);
    visit(length - TAIL, length);
    return;
  }
  let from = 0;
  for (const field of fields) {
    visit(from, field[0] + HEAD, field);
    from = field[0] + field[1] - TAIL;
  }
  visit(from, length);
}

function restoreRow(fd: number, row: Row, visit: Visit) {
  const [offset, length, fields, checkSum, keys] = row;
  const parts: Buffer[] = [];
  const slice: PanelSlice = { length, event: !fields.length && !keys, kept: keys, images: new Map() };
  const hash = createHash("sha256");
  let kept = 0;
  ranges(length, fields, (start, end, gap) => {
    const last = end === length;
    const size = end - start + Number(last);
    kept += size;
    check(kept <= 32 * MiB);
    const data = Buffer.allocUnsafe(size);
    for (let i = 0; i < size;) {
      const n = readSync(fd, data, i, size - i, offset + start + i);
      check(n);
      i += n;
    }
    check(data.indexOf(10) === (last ? size - 1 : -1));
    const chunk = last ? data.subarray(0, -1) : data;
    hash.update(chunk);
    parts.push(chunk);
    if (gap?.[2]) {
      // A unique marker disambiguates pictures with identical first and last
      // bytes. It never leaves this synchronous parse.
      const token = randomUUID();
      slice.images.set(token, { bytes: gap[1], image: gap[2] });
      parts.push(Buffer.from(token));
    }
  });
  check(hash.digest("hex") === checkSum);
  visit(Buffer.concat(parts), offset, slice);
  check(!slice.images.size);
}

export function restoredPicture(slice: PanelSlice | undefined, field: string) {
  if (!slice?.images.size || field.length !== HEAD + 36 + TAIL) return;
  const token = field.slice(HEAD, HEAD + 36);
  const result = slice.images.get(token);
  if (result) slice.images.delete(token);
  return result;
}

export class PanelCacheMiss extends Error {}

export class PanelCache {
  private rows: Row[] = [];
  private pending: Gap[] = [];
  private fields = 0;
  private saved = 0;
  private readonly root: string;
  private readonly file: string;
  private readonly stat: Stats;
  private source: string;
  private constructor(root: string, file: string, stat: Stats) {
    this.root = root;
    this.file = file;
    this.stat = stat;
    this.source = digest(JSON.stringify([1, resolve(file), stat.dev, stat.ino, stat.birthtimeMs]));
  }

  static start(file: string, stat: Stats, end: number, root = producer) {
    if (!root || end < MIN_PAGE || !stat.isFile() || !stat.ino || stat.nlink !== 1) return;
    return new PanelCache(root, file, stat);
  }

  private load(): Guide | undefined {
    try {
      const path = join(directory(this.root, false), this.source);
      if (!cachedFile(path, MAX_INDEX) || lstatSync(path).nlink !== 1) return;
      const raw = readFileSync(path, "utf8");
      check(raw[64] === "\n" && digest(raw.slice(65)) === raw.slice(0, 64));
      const guide: Guide = JSON.parse(raw.slice(65));
      const { size, mtime, ctime } = this.statStamp();
      check(guide.source === this.source && count(guide.size) && count(guide.end) && guide.end <= guide.size);
      check(size > guide.size || (size === guide.size && mtime === guide.mtime && ctime === guide.ctime));
      check(Array.isArray(guide.rows) && guide.rows.length && guide.rows.length <= MAX_FIELDS);
      let position = 0, fields = 0;
      for (const row of guide.rows) {
        validate(row, position, guide.end);
        fields += row[2].length || 1 + (row[4]?.length ?? 0);
        check(fields <= MAX_FIELDS);
        position = row[0] + row[1] + 1;
      }
      cachedFile(path, MAX_INDEX, true);
      return guide;
    } catch { return; }
  }

  // A rejected hint must restart into a fresh, unpublished page, including
  // when earlier rows in the same file had already been decoded successfully.
  restore(end: number, visit: Visit): number {
    const guide = this.load();
    if (!guide) return 0;
    const through = Math.min(end, guide.end);
    try {
      const fd = openSync(this.file, "r");
      try {
        let position = 0;
        for (const row of guide.rows) {
          if (row[0] + row[1] >= through) break;
          this.fields += row[2].length || 1 + (row[4]?.length ?? 0);
          check(readLines(fd, position, row[0], visit) === row[0]);
          restoreRow(fd, row, visit);
          position = row[0] + row[1] + 1;
          this.rows.push(row);
        }
        check(readLines(fd, position, through, visit) === through);
        check(this.sameFile(fstatSync(fd)) && this.sameFile(statSync(this.file)));
      } finally { closeSync(fd); }
    } catch { throw new PanelCacheMiss(); }
    this.saved = this.rows.length;
    return through;
  }

  private statStamp() {
    return { size: this.stat.size, mtime: this.stat.mtimeMs, ctime: this.stat.ctimeMs };
  }
  private sameFile(current: Stats) {
    const s = this.stat;
    return current.ino === s.ino && current.dev === s.dev && current.birthtimeMs === s.birthtimeMs &&
      current.nlink === 1 && (current.size > s.size || (current.size === s.size &&
        current.mtimeMs === s.mtimeMs && current.ctimeMs === s.ctimeMs));
  }

  skip(line: Buffer, field: Buffer, image?: ImageDigest, pixels?: string | null) {
    if (this.fields >= MAX_FIELDS || field.length < 65536) return;
    const start = field.byteOffset - line.byteOffset;
    if (field.buffer !== line.buffer || start < 1 || line[start-1] !== 34 || line[start+field.length] !== 34) return;
    this.pending.push(image ? [start, field.length, [image.contentId, pixels ?? null, image.width, image.height]] : [start, field.length]);
    this.fields++;
  }

  finishLine(line: Buffer, offset: number, marker?: "event" | string[]) {
    if (!marker && !this.pending.length) return;
    const fields = marker ? [] : this.pending;
    this.pending = [];
    if (marker) {
      this.fields += 1 + (marker === "event" ? 0 : marker.length);
      if (this.fields > MAX_FIELDS || line.length < 65536) return;
    }
    fields.sort((a, b) => a[0] - b[0]);
    const hash = createHash("sha256");
    ranges(line.length, fields, (start, end) => hash.update(line.subarray(start, end)));
    const row: Row = [offset, line.length, fields, hash.digest("hex")];
    if (Array.isArray(marker)) row.push(marker.map(digest));
    this.rows.push(row);
  }

  save(start: number, end: number, invalidated = false) {
    if (this.rows.length === this.saved || this.fields > MAX_FIELDS) return;
    try {
      if (!this.sameFile(statSync(this.file))) return;
      // Preserve a longer parent unless its hints failed verification. A
      // fresh scan of a short fork can then replace the bad prefix safely.
      let rows = this.rows;
      if (start || (!invalidated && end < this.stat.size)) {
        const old = this.load();
        if (old && old.end > end) return;
        if (start && old) rows = old.rows.filter(([at, length]) => at + length < start).concat(rows);
        if (start >= MIN_PAGE && !old) return;
      }
      const guide: Guide = { source: this.source, ...this.statStamp(), end, rows };
      const body = JSON.stringify(guide);
      if (body.length + 65 > MAX_INDEX) return;
      const path = join(directory(this.root, true), this.source);
      const temp = path + "." + randomUUID() + ".tmp";
      writeFileSync(temp, digest(body) + "\n" + body, { flag: "wx", mode: 0o600 });
      try { renameSync(temp, path); }
      finally { try { unlinkSync(temp); } catch { /* already published */ } }
    } catch { /* Hints are disposable, also on read-only installations. */ }
  }
}
