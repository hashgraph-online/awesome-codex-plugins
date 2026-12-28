// Optional Code Mode header. Extra stdout is an observation of its own.
export const scriptHeader = /^Script completed(?:\r?\nWall time:? \d+(?:\.\d+)? seconds?\r?\nOutput:)?\s*$/;

export function onlyText(value: unknown): string | undefined {
  if (typeof value === "string") return value;
  if (!Array.isArray(value) || !value.every(p => p?.type === "input_text" && typeof p.text === "string")) return;
  if (value.length === 1 || (value.length === 2 && scriptHeader.test(value[0].text))) return value.at(-1).text;
}
