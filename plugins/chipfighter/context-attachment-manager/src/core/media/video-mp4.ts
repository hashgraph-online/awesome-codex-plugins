// The decoder only receives an owned pipe buffer. In particular, ordinary
// camera/export files often have their sample tables *after* the media.
// Move a trailing moov in memory instead of writing a seekable temporary file.
type Box = { type: string; pos: number; body: number; end: number };

function check(ok: unknown): asserts ok {
  if (!ok) throw Error("Invalid or unsupported self-contained MP4");
}

function boxes(data: Buffer, { body, end }: Pick<Box, "body" | "end">) {
  const result: Box[] = [];
  for (let pos = body; pos < end;) {
    check(pos + 8 <= end && result.length < 4096);
    const type = data.toString("latin1", pos + 4, pos + 8);
    const size = data.readUInt32BE(pos);
    const start = pos + (size === 1 ? 16 : 8);
    check(start <= end);
    const next = size === 1 ? pos + Number(data.readBigUInt64BE(pos + 8)) : size ? pos + size : end;
    check(next >= start && next <= end);
    result.push({ type, pos, body: start, end: next });
    pos = next;
  }
  return result;
}

function one(list: Box[], type: string) {
  const items = list.filter(box => box.type === type);
  check(items.length === 1);
  return items[0];
}

// Only an optional initial delay and one normal-speed interval are mapped.
// In particular a dwell, a repeated edit or a speed change cannot be described
// by one track start and a contiguous range of source samples.
function edits(data: Buffer, track: Box) {
  const list = boxes(data, track).filter(b => b.type === "edts");
  if (!list.length) return;
  check(list.length === 1);
  const { body, end } = one(boxes(data, list[0]), "elst");
  check(body + 8 <= end && data[body] <= 1);
  const wide = data[body] === 1, size = wide ? 20 : 12, count = data.readUInt32BE(body + 4);
  check((count === 1 || count === 2) && body + 8 + count * size === end);
  for (let pos = body + 8; pos < end; pos += size) {
    const media = wide ? Number(data.readBigInt64BE(pos + 8)) : data.readInt32BE(pos + 4);
    check(data.readUInt32BE(pos + size - 4) === 0x10000 && (pos + size === end ? media >= 0 : media === -1));
  }
}

function relocate(data: Buffer, table: Box, media: Box, shift: number) {
  const { body, end } = table, stride = table.type === "co64" ? 8 : 4;
  check(body + 8 <= end && body + 8 + stride * data.readUInt32BE(body + 4) === end);
  for (let pos = body + 8; pos < end; pos += stride) {
    const offset = stride === 8 ? Number(data.readBigUInt64BE(pos)) : data.readUInt32BE(pos);
    check(offset >= media.body && offset < media.end);
    // The entire source is <= 64 MiB, so the high half of co64 remains zero.
    data.writeUInt32BE(offset + shift, pos + stride - 4);
  }
}

export function mp4Pipe(source: Buffer) {
  check(Buffer.isBuffer(source) && source.length <= 64 * 1024 * 1024);
  const data = Buffer.from(source);
  const top = boxes(data, { body: 0, end: data.length });
  const brand = one(top, "ftyp"), movie = one(top, "moov"), media = top.find(box => box.type === "mdat");
  check(brand.pos === 0 && brand.body + 8 <= brand.end && media &&
    /^(isom|iso[2-9]|mp4[12]|avc1|dash|M4V )$/.test(data.toString("latin1", brand.body, brand.body + 4)));
  const move = media.pos < movie.pos;
  if (move) check(one(top, "mdat") === media && !top.some(box => box.type === "moof") && data.readUInt32BE(movie.pos));
  const tracks = boxes(data, movie).filter(box => box.type === "trak");
  check(tracks.length && tracks.length <= 5);
  const child = (parent: Box, type: string) => one(boxes(data, parent), type);
  for (const track of tracks) {
    edits(data, track);
    const info = child(child(track, "mdia"), "minf");
    const ref = child(child(info, "dinf"), "dref");
    // One self-contained url entry, no filename, URL or alias payload.
    check(ref.end - ref.body === 20 && data.readUInt32BE(ref.body + 4) === 1 &&
      data.readUInt32BE(ref.body + 8) === 12 && data.toString("latin1", ref.body + 12, ref.body + 16) === "url " &&
      data.readUInt32BE(ref.body + 16) === 1);
    const table = boxes(data, child(info, "stbl")), sample = one(table, "stsd");
    check(sample.body + 24 <= sample.end && data.readUInt32BE(sample.body + 4) === 1 &&
      data.readUInt16BE(sample.body + 22) === 1 &&
      ["avc1", "avc3", "mp4v", "mp4a", "alac"].includes(data.toString("latin1", sample.body + 12, sample.body + 16)));
    if (move) {
      const offsets = table.filter(box => box.type === "stco" || box.type === "co64");
      check(offsets.length === 1);
      relocate(data, offsets[0], media, movie.end - movie.pos);
    }
  }
  if (!move) return data;
  return Buffer.concat([data.subarray(0, media.pos), data.subarray(movie.pos, movie.end),
    data.subarray(media.pos, movie.pos), data.subarray(movie.end)]);
}
