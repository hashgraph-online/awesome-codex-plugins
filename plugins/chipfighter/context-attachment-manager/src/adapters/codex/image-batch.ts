// Plan before materializing originals. Base64 from verifiedImages is ASCII
// without JSON escapes. Only the small text and MIME fields need encoding.
import type { Lang } from "../../core/lang.ts";
import { CODEX_IMAGE_LINE_BYTES } from "../../core/mcp-line.ts";
import { fetchedLabel, type Described } from "../../core/words.ts";

type Entry = { id: string; label: string; image?: { mime: string | null; base64Chars: number } };
type Step = { ids: string[] } | { tooLarge: string };
const bytes = (value: unknown) => Buffer.byteLength(JSON.stringify(value));
const success = bytes({ content: [], isError: false });
const failure = bytes({ content: [], isError: true });
const textBytes = (text: string) => bytes({ type: "text", text });
const planTag = "[CAM cam_view_image too_large]";

// Even an opaque Code Mode helper can forward just the batching notice.
// Treat it as part of the fetch, never as proof that a comparison ended.
export function hasBatchNotice(output: unknown): boolean {
  const notice = (text: unknown) => typeof text === "string" &&
    (text.includes(planTag) || text.includes('"status":"too_large","steps":') || text.includes('"status":"too_large","splitAt":'));
  return Array.isArray(output) ? output.some(part => part?.type === "input_text" && notice(part.text)) : notice(output);
}

export function imageResultBytes(label: string, mime: string, base64Chars: number): number {
  return success + textBytes(label) + 1 + bytes({ type: "image", data: "", mimeType: mime }) + base64Chars;
}

// The future RPC ID is unknown. Reserve space for the envelope, in
// either host language. Avoid rendering labels for ordinary small images.
export function fitsImageLine(image: Described & { mime: string | null; base64Chars: number }) {
  const { mime, base64Chars } = image;
  if (!mime || !base64Chars || base64Chars >= CODEX_IMAGE_LINE_BYTES) return false;
  if (base64Chars < 15 * 1024 ** 2 && (image.name?.length ?? 0) + mime.length < 65536) return true;
  return (["zh", "en"] as const).every(lang =>
    imageResultBytes(fetchedLabel(image, lang), mime, base64Chars) <= CODEX_IMAGE_LINE_BYTES - 1024);
}

// Never return a prefix of images with a continuation note. A Code Mode
// caller forwarding only the image blocks would silently lose the suffix.
// Reissuing each step through the original tool rechecks all permissions.
export function imageBatchPlan(entries: Entry[], budget: number, lang: Lang) {
  const steps: Step[] = [];
  let ids: string[] = [], parts = 0, hasImage = false;
  const flush = () => {
    if (ids.length) steps.push({ ids });
    ids = [];
    parts = 0;
    hasImage = false;
  };
  for (const { id, label, image } of entries) {
    const picture = !!image?.mime;
    const size = image?.mime ? imageResultBytes(label, image.mime, image.base64Chars) - success : textBytes(label);
    if (ids.length && (hasImage || picture ? success : failure) + parts + 1 + size > budget) flush();
    if ((picture ? success : failure) + size > budget) {
      steps.push({ tooLarge: id });
      continue;
    }
    parts += (ids.length ? 1 : 0) + size;
    ids.push(id);
    hasImage ||= picture;
  }
  if (!steps.length) return null;
  flush();
  const zh = lang === "zh";
  const notice = zh
    ? "本次回复超过 16 MiB，未附图。请按下列顺序逐组用 ids 调用 cam_view_image，保留每组的编号、图片和缺项。tooLarge 表示单项超限，标明缺项并跳过。不要原样重试。"
    : "Reply exceeds 16 MiB. No images attached. Call cam_view_image for each ids group in order. Forward all labels, images and missing items. Report and skip each tooLarge item. Do not repeat this request unchanged.";
  const result = {
    isError: true,
    content: [{ type: "text", text: planTag + " " + notice + "\n" + JSON.stringify(steps) }],
    structuredContent: { status: "too_large", steps },
  };
  if (bytes(result) <= budget) return result;
  // A pathological list of IDs can itself exceed the line limit. Refer to
  // positions instead of echoing it. Both halves strictly reduce the input.
  const splitAt = entries.length > 1 ? Math.ceil(entries.length / 2) : null;
  const text = splitAt
    ? zh ? `未附图。清单过长，请在第 ${splitAt} 项后分成两组，按序取回。`
         : `No images attached. Split the long list after item ${splitAt} and fetch both halves in order.`
    : zh ? "未附图。单项超限，请勿重试。" : "No image attached. Single item too large. Do not retry.";
  return { isError: true, content: [{ type: "text", text: planTag + " " + text }], structuredContent: { status: "too_large", splitAt } };
}
