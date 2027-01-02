// Strict checks for protocol objects we are about to modify.
type Json = Record<string, any>;
export const record = (value: unknown): value is Json => !!value && typeof value === "object" && !Array.isArray(value);
export const onlyFields = (value: unknown, ...keys: string[]) =>
  record(value) && Object.keys(value).every(key => keys.includes(key));

// As in the streaming reader, check that parsing did not silently discard a
// duplicate key. Count separators outside strings.
export function unambiguousJson(text: string, body: Json) {
  let quoted = false, members = 0;
  const tokens = /["\\:]/g;
  for (let hit = tokens.exec(text); hit; hit = tokens.exec(text)) {
    if (hit[0] === "\\") tokens.lastIndex++;
    else if (hit[0] === '"') quoted = !quoted;
    else if (!quoted) members++;
  }
  return matchesMemberCount(body, members);
}

// For bounded readers which already counted the separators outside
// strings while enforcing nesting and structure limits.
export function matchesMemberCount(body: Json, members: number) {
  const pending = [body];
  while (pending.length) {
    const item = pending.pop()!;
    if (!Array.isArray(item)) members -= Object.keys(item).length;
    for (const value of Object.values(item)) {
      if (value && typeof value === "object") pending.push(value);
      if (typeof value === "number" && (!Number.isFinite(value) || Number.isInteger(value) && !Number.isSafeInteger(value))) return false;
    }
  }
  return members === 0;
}
