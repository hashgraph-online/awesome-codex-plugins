// Purpose: v0.11 — the rewrite for a platform that uses the core alone, without a panel (docs/history/v0.11/plan.md 3.8),
// whatever request format it speaks: the format is told by the path, the images and their turns by the format's
// translator, their ids by the session's request index (core/request-index.ts). Automatic selection is always on there:
// earlier images and older batches of verified screenshots go out as placeholders. A copy
// it fetched is sent in its own turn only. Feature lines stay off: the model's record lines would show as text in a
// terminal.
// Input: the request path and body, the platform, the session its headers name (if any). Output: the body to send, a
// report, the session.

import { createHash } from "node:crypto";
import { BodyTooLarge } from "../../core/engine/request-body.ts";
import { decodeBody, encodeBody, hasUnsafeInteger, type ParsedBody } from "../../core/engine/transport.ts";
import { CAM_FETCH_NAME, CORE_FETCH_ID, fetchedIdIn, type ImageDigest, type ImageKind } from "../../core/images.ts";
import type { Lang } from "../../core/lang.ts";
import type { RewriteReport } from "../../core/plan.ts";
import { pixelHashOfData } from "../../core/pixels.ts";
import { CORE_FETCH_REF_MARKER, ensureImageReference, hasStoredImage, namedRequestSession, openRequestIndex, remember, saveRequestIndex, seenImage, verifiedRequestImage, type RequestIndex } from "../../core/request-index.ts";
import { copyNote, omittedFetchNote, type Described } from "../../core/words.ts";
import type { Offer } from "./handoff.ts";
import { canReadMedia, foldReadMedia } from "./gemini/antigravity-media.ts";
import { onlyFields, unambiguousJson } from "./json-fields.ts";
import { appAllows, appImageFilter, appImageResult, knownAppParts } from "./gemini/antigravity-parts.ts";
import { applyAgHandoff } from "./gemini/handoff.ts";
import type { antigravityRequestReader, InlinePayloads } from "./gemini/request-reader.ts";
import { imageBlocks, rewriteBlocks } from "./anthropic-messages/rewrite.ts";
import { geminiContents, geminiImageFilter, geminiImages, isGeminiPrompt, rewriteGemini, withContents, withoutToolWrapper, type GeminiImage } from "./gemini/rewrite.ts";
import { chatImages, rewriteChat, type ChatImage } from "./openai-chat/rewrite.ts";
import { foldChatImageLoop } from "./openai-chat/image-loop.ts";
import { findImages, type ImageRef } from "./openai-responses/images.ts";
import { rewriteItems } from "./openai-responses/rewrite.ts";
import { screenshotOmissions, signedThrough } from "./screenshots.ts";
import { assignGeminiTurns, responseItems, userTurns, type Format } from "./turns.ts";
import { acceptsImageReferences, allowsTool, declarations } from "./tool-choice.ts";

type Json = Record<string, any>;
export type FormatName = Format;

export function formatOf(path: string): FormatName | null {
  if (/\/chat\/completions$/.test(path)) return "openai-chat";
  if (/\/responses$/.test(path)) return "openai-responses";
  if (/\/messages$/.test(path)) return "anthropic-messages";
  if (/:(stream)?[Gg]enerateContent$/.test(path)) return "gemini";
  return null;
}

// What every format's reader gives: each image with its key, turn and data, and the first prompt (to tell sessions
// apart when the platform names none).
type AnyImage = ImageDigest & { msg?: number; item?: number; part?: number | null; key: string; kind: ImageKind; replaceable: boolean; turn: number; fetchedOf: string | null; data: string | null };
type Rewrite = (describe: (image: AnyImage) => Described | undefined, leaveOut: Set<string>, pixels: (image: AnyImage) => string | null, options: { lang: Lang; copies: Map<string, string>; auto: { currentTurn: number; numberedScreens: boolean }; fetched: (image: AnyImage) => boolean }) => { body: Json; report: RewriteReport };
type Read = { at?: number[]; images: AnyImage[]; turns: number; first: string; rewrite: Rewrite };

const DATA_URL = /^data:[^;,]+;base64,(.*)$/s;

// A tool definition comes from this request's actual MCP client. Older stdio versions can only fetch bare ids.
export function canFetch(format: FormatName, json: Json, app: boolean): boolean {
  const request = format === "gemini" && !Array.isArray(json?.contents) ? json?.request : json;
  const names = new Set<string>();
  // A second declaration with the same name could point at another tool.
  const seen = new Set<string>();
  for (const tool of declarations(format, request)) {
    if (typeof tool?.name !== "string" || !CAM_FETCH_NAME.test(tool.name)) continue;
    if (seen.has(tool.name)) return false;
    seen.add(tool.name);
    if (typeof tool.description === "string" && tool.description.includes(CORE_FETCH_REF_MARKER) &&
        acceptsImageReferences(tool)) names.add(tool.name);
  }
  if (!names.size) return false;

  return app && format === "gemini" ? appAllows(request, names) : allowsTool(format, request, names);
}

export function readRequest(format: FormatName, json: Json, app: boolean): Read | null {
  if (format === "openai-chat") {
    if (!Array.isArray(json.messages)) return null;
    const found = chatImages(json.messages, true);
    return { ...found, rewrite: (describe, leaveOut, pixels, options) => {
      const out = rewriteChat(json.messages, found.images, describe as (image: ChatImage) => Described | undefined, leaveOut, pixels as (image: ChatImage) => string | null, options as never);
      return { body: { ...json, messages: out.messages }, report: out.report };
    } };
  }
  if (format === "gemini") {
    const contents = geminiContents(json);
    if (!contents) return null;
    const found = geminiImages(contents, true, app ? appImageFilter : geminiImageFilter);
    found.turns = assignGeminiTurns(contents, found.images, app);
    return { ...found, rewrite: (describe, leaveOut, pixels, options) => {
      const out = rewriteGemini(contents, found.images, describe as (image: GeminiImage) => Described | undefined, leaveOut, pixels as (image: GeminiImage) => string | null, options as never);
      return { body: withContents(json, out.contents), report: out.report };
    } };
  }
  if (format === "anthropic-messages") {
    if (!Array.isArray(json.messages)) return null;
    const messages: Json[] = json.messages;
    const { at, turns, firstPrompt } = userTurns(messages, format);
    const refs = imageBlocks(messages).filter(ref => ref.block.source.type === "base64").map((ref) => {
      const list: Json[] = ref.sub === null ? messages[ref.msg].content : messages[ref.msg].content[ref.part].content;
      const before = list[(ref.sub ?? ref.part) - 1];
      const fetchedOf = before?.type === "text" ? fetchedIdIn(String(before.text ?? ""), true) : null;
      return Object.assign(ref, { key: ref.key ?? `m${ref.msg}:p${ref.part}`, turn: at[ref.msg], fetchedOf, data: String(ref.block.source.data) });
    });
    if (new Set(refs.map(ref => ref.key)).size !== refs.length) return null;
    const first = firstPrompt >= 0 ? textOfAnthropic(messages[firstPrompt].content) : "";
    return { images: refs, turns, first, rewrite: (describe, leaveOut, pixels, options) => {
      const out = rewriteBlocks(messages, refs, describe, leaveOut, pixels, options);
      return { body: { ...json, messages: out.messages }, report: out.report };
    } };
  }
  if (!Array.isArray(json.input) || json.previous_response_id != null || json.conversation != null) return null;
  const normalized = responseItems(json.input);
  if (!normalized) return null;
  const { items, restore } = normalized;
  const { at, turns, firstPrompt } = userTurns(items, format);
  const refs = findImages(items, true);
  const dataOf = (ref: ImageRef): string | null => {
    const item = items[ref.item];
    if (ref.part === null) return typeof item.result === "string" ? item.result : null;
    const part = (item.type === "message" ? item.content : item.output)?.[ref.part];
    const url = typeof part?.image_url === "string" ? part.image_url : "";
    return DATA_URL.exec(url)?.[1] ?? null;
  };
  const images: AnyImage[] = refs.map((ref) => ({ ...ref, turn: at[ref.item], fetchedOf: ref.fetchedId, data: dataOf(ref) }));
  const byKey = new Map(images.map((image) => [image.key, image]));
  if (images.length !== byKey.size) return null;
  const content = items[firstPrompt]?.content;
  const first = typeof content === "string" ? content : Array.isArray(content)
    ? content.filter((part: Json) => part?.type === "input_text").map((part: Json) => String(part.text)).join("\n") : "";
  return { images, turns, first, rewrite: (describe, leaveOut, pixels, options) => {
    // The translator finds the images again; the same keys name them.
    const out = rewriteItems(items, (ref) => { const image = byKey.get(ref.key); return image ? describe(image) : undefined; }, leaveOut, (ref) => { const image = byKey.get(ref.key); return image ? pixels(image) : null; }, { lang: options.lang, copies: options.copies, auto: options.auto, allowRef: true });
    return { body: { ...json, input: restore(out) }, report: out.report };
  } };
}

const textOfAnthropic = (content: unknown): string => (typeof content === "string" ? content : Array.isArray(content) ? content.filter((block: Json) => block?.type === "text").map((block: Json) => String(block.text)).join("\n") : "");

// Historical copy notices need only the index entry, never the image bytes.
function knownFetch(index: RequestIndex, id: string, ref: string): boolean {
  for (const entry of index.images.values()) if (entry.id === id && entry.ref === ref) return true;
  return false;
}

// Some Chat Completions clients (e.g. WorkBuddy) deduplicate identical images inside a request before sending,
// replacing a tool result's fetched copy with "[Image unchanged] ..." because the earlier user turn still holds
// the original in client memory. When CAM omits that earlier original on the wire, restore the current turn's
// fetched copy from this session's index so the model sees the image it asked for.
function restoreDedupedChatFetches(messages: Json[], positions: number[], current: number, index: RequestIndex, root: string, lang: Lang): { messages: Json[]; restored: number } {
  let restored = 0;
  const next = messages.map((message, msg) => {
    if (message?.role !== "tool" || !Array.isArray(message.content)) return message;
    let changed = false;
    const parts = message.content.map((part: Json, at: number) => {
      if (part?.type !== "text" || typeof part.text !== "string" || !part.text.startsWith("[Image unchanged]")) return part;
      const prev = at > 0 ? message.content[at - 1] : null;
      const fetched = prev?.type === "text" && typeof prev.text === "string" ? fetchedIdIn(prev.text, true) : null;
      const parsed = fetched ? CORE_FETCH_ID.exec(fetched) : null;
      if (!parsed) return part;
      const [, bareId, ref] = parsed;
      if (positions[msg] !== current) {
        // A client deduplication notice can point at an original that CAM has now omitted.
        if (part.text.trim() !== "[Image unchanged] An identical image is included elsewhere in this request."
          || !ref || !knownFetch(index, bareId, ref)) return part;
        changed = true;
        return { ...part, text: copyNote(parsed[0], lang) };
      }
      const stored = seenImage(index, bareId, root);
      if (!stored?.data || (ref && stored.seen.ref !== ref)) return part;
      changed = true;
      restored++;
      return { type: "image_url", image_url: { url: `data:${stored.seen.mime ?? "image/png"};base64,${stored.data}` } };
    });
    return changed ? { ...message, content: parts } : message;
  });
  return { messages: next, restored };
}

const OFFLOADED_RESOURCE_LINE = /^\s*\[Resource offloaded to file:\/\/[^\r\n\]]+\]\s*$/;

// Some Gemini clients (e.g. Antigravity App) offload MCP tool-returned images to local files before sending the next
// model request, leaving only `[Resource offloaded to file://...]` in `functionResponse.response.output`. Restore the
// verified originals inline on the current turn so the model sees them directly, while removing the offloaded path
// notices across turns so the text prefix stays stable for caching.
function restoreOffloadedGeminiFetches(contents: Json[], current: number, index: RequestIndex, root: string, lang: Lang): { contents: Json[]; restored: number; cleaned: boolean } {
  let turns = 0;
  let restored = 0;
  let cleaned = false;
  const next = contents.map((content) => {
    if (isGeminiPrompt(content)) turns++;
    const turn = Math.max(turns, 1);
    if ((content?.role !== "user" && content?.role !== "model") || !Array.isArray(content.parts)) return content;
    if (!onlyFields(content, "role", "parts")) return content;
    let contentChanged = false;
    const parts = content.parts.map((part: Json) => {
      const fn = part?.functionResponse;
      if (!appImageResult(part) || !CAM_FETCH_NAME.test(fn.name)) return part;
      const lines = fn.response.output.split(/\r?\n/);
      const missing = lines.filter((line: string) => OFFLOADED_RESOURCE_LINE.test(line)).length;
      if (!missing) return part;
      const inline = fn.parts ?? [];
      if (!Array.isArray(inline) || !inline.every(p => typeof p?.inlineData?.mimeType === "string" && p.inlineData.mimeType.startsWith("image/")
        && typeof p.inlineData.data === "string" && !p.inlineData.displayName)) return part;
      const fetched = lines.flatMap((line: string) => fetchedIdIn(withoutToolWrapper(line.trimStart()), true) ?? []);
      if (fetched.length !== missing + inline.length) return part;
      // A mixed result may have been re-encoded by the client. Rebuild the whole batch in the
      // tool's declared order. If any entry cannot be verified, keep the complete client result.
      const inlineParts = [];
      for (const id of fetched) {
        const parsed = CORE_FETCH_ID.exec(id);
        if (!parsed) return part;
        const [, bareId, ref] = parsed;
        if (turn !== current) {
          if (!knownFetch(index, bareId, ref)) return part;
          continue;
        }
        const stored = seenImage(index, bareId, root);
        if (!stored?.data || stored.seen.ref !== ref) return part;
        inlineParts.push({ inlineData: { mimeType: stored.seen.mime ?? "image/png", data: stored.data } });
      }
      contentChanged = true;
      cleaned = true;
      const cleanedOutput = lines.filter((line: string) => !OFFLOADED_RESOURCE_LINE.test(line)).join("\n");
      const response = { ...fn.response, output: cleanedOutput };
      if (turn !== current) {
        response.output += "\n" + omittedFetchNote(lang);
        return { ...part, functionResponse: { ...fn, response, ...(inline.length ? { parts: [] } : {}) } };
      }
      restored += missing;
      return {
        ...part,
        functionResponse: {
          ...fn,
          response,
          parts: inlineParts,
        },
      };
    });
    return contentChanged ? { ...content, parts } : content;
  });
  return { contents: cleaned ? next : contents, restored, cleaned };
}

// The session a request belongs to: the one its headers name, else its first prompt (the same first prompt on the same
// platform counts as the same session; ids go by content anyway).
export function sessionOfRequest(platform: string, named: string | null, first: string): string | null {
  if (named) return namedRequestSession(platform, named);
  if (!first.trim()) return null;
  return createHash("sha256").update(`${platform}\nfirst prompt\n${first}`).digest("hex").slice(0, 32);
}

export type PlatformRewrite = { body: Buffer; raw?: Buffer; report: Json; session: string | null };

export function rewritePlatformRequest(platform: string, path: string, original: Buffer, encoding: string | undefined, named: string | null,
  root: string, lang: Lang, pre?: ParsedBody, deferEncode = false, offer?: Offer | null, known?: ReadonlyMap<string, string>): PlatformRewrite {
  const asIs = (report: Json, session: string | null = null): PlatformRewrite => ({ body: original, report, session });
  const format = formatOf(path);
  if (!format) return asIs({ skipped: "not a model request" });
  const decoded = pre?.decoded ?? decodeBody(original, encoding);
  if (!decoded) return asIs({ skipped: "undecodable body" });
  const text = pre?.text ?? decoded.toString("utf8");
  let json: Json;
  try { json = pre?.json ?? JSON.parse(text); } catch { return asIs({ skipped: "unparsable body" }); }
  const result = planPlatformRequest(platform, format, json, text, named, root, lang, offer, undefined, known);
  if (!result.changed) return asIs(result.report, result.session);
  const next = Buffer.from(JSON.stringify(result.changed), "utf8");
  const report = { ...result.report, decodedBefore: decoded.length, decodedAfter: next.length, encodedBefore: original.length };
  if (deferEncode) return { body: next, raw: next, report, session: result.session };
  const body = encodeBody(next, encoding);
  return { body, report: { ...report, encodedAfter: body.length }, session: result.session };
}

// A streamed request has no fallback buffer. Never serialize its reduced JSON
// through the ordinary buffered path or pass internal markers to the provider.
export function rewriteAntigravityStream(reader: ReturnType<typeof antigravityRequestReader>, parsed: Pick<ParsedBody, "json" | "text">,
  named: string | null, root: string, lang: Lang, limit: number, offer?: Offer | null, known?: ReadonlyMap<string, string>) {
  const result = planPlatformRequest("antigravity", "gemini", parsed.json, parsed.text, named, root, lang, offer, reader.payloads, known);
  const materialize = (plan: PlatformPlan) => ({
    raw: reader.materialize(plan.changed ? JSON.stringify(plan.changed) : parsed.text, limit), report: plan.report,
  });
  try { return materialize(result); }
  catch (error) {
    // The optional transfer may put an otherwise valid request over the limit.
    if (!(error instanceof BodyTooLarge) || !result.ordinary) throw error;
    return materialize(result.ordinary);
  }
}

type PlatformPlan = { changed?: Json; report: Json; session: string | null };
function planPlatformRequest(platform: string, format: FormatName, json: Json, text: string, named: string | null,
  root: string, lang: Lang, offer?: Offer | null, payloads?: InlinePayloads, known?: ReadonlyMap<string, string>): PlatformPlan & { ordinary?: PlatformPlan } {
  const asIs = (report: Json, session: string | null = null): PlatformPlan => ({ report, session });
  const imagesEnabled = canFetch(format, json, platform === "antigravity");
  const contents = platform === "antigravity" && format === "gemini" ? geminiContents(json) : null;
  if (contents && (!knownAppParts(contents) || Array.isArray(json.contents) && Array.isArray(json.request?.contents)
    || !payloads && !unambiguousJson(text, json))) return asIs({ skipped: "ambiguous App request" });
  const mediaEnabled = contents && canReadMedia(Array.isArray(json.contents) ? json : json.request);
  if (!imagesEnabled && !mediaEnabled) return asIs({ skipped: "no compatible image fetch tool" });
  // The streaming reader checks numbers even when no tools are available.
  if (!payloads && hasUnsafeInteger(text)) return asIs({ skipped: "integer beyond 2^53 would change when re-serialized" });
  const media = contents && mediaEnabled ? foldReadMedia(contents, lang, payloads) : null;
  if (media?.count) json = withContents(json, media.contents);
  const changed = (finalBody: Json, summary: Json, session: string | null): PlatformPlan => ({
    changed: finalBody, report: { ...summary, ...(media?.count ? { omittedMedia: media.count } : {}) }, session,
  });
  // Native read_file is independent of the MCP image tool. Never omit images or open an
  // image index on the strength of a read_file declaration alone.
  if (!imagesEnabled) {
    const summary = { format, auto: true, images: 0, replaced: [] };
    return media?.count ? changed(json, summary, null) : asIs(summary);
  }
  let read = readRequest(format, json, !!contents);
  if (!read) return asIs({ skipped: `no ${format} history` });
  const session = sessionOfRequest(platform, named, read.first);
  if (!session) return asIs({ skipped: "no session" });
  const inputImages = read.images.length;
  // Only the verified read_file edits in json are independent of this index.
  // Discard image edits, offload repairs and any proposed handoff together.
  const indexFailure = (reason: string) => media?.count
    ? changed(json, { format, auto: true, images: inputImages, replaced: [], imagesSkipped: reason }, session)
    : asIs({ skipped: reason }, session);
  let index: RequestIndex;
  try { index = openRequestIndex(platform, session, root); } catch {
    return indexFailure("request index could not be opened");
  }
  if (known && index.firstPrompt !== !named) return indexFailure("request index changed");
  if (index.firstPrompt !== !named) { index.firstPrompt = !named; index.changed = true; }
  const current = read.turns;
  let offloadedCopies = 0;
  let restored = 0;
  let cleaned = false;
  if (platform === "antigravity" && format === "gemini" && text.includes("[Resource offloaded to file://")) {
    const fixed = restoreOffloadedGeminiFetches(geminiContents(json)!, current, index, root, lang);
    if (fixed.cleaned) {
      json = withContents(json, fixed.contents);
      read = readRequest(format, json, true)!;
      restored = fixed.restored;
      // Mixed tool results can drop earlier inline copies and restore current
      // ones before planRewrite sees them. Paths alone never count as images.
      offloadedCopies = inputImages + restored - read.images.length;
      cleaned = true;
    }
  }
  const ids = new Map<string, Described>();
  for (const image of read.images) {
    if (image.fetchedOf || image.data === null) continue;
    let id: string | null;
    if (known) {
      // Over budget: neither a rejected request nor a new upload can create
      // the very reference being used to justify an omission.
      const seen = index.images.get(image.contentId);
      id = known.get(image.contentId) ?? null;
      if (!seen?.ref || seen.mime !== image.mime || id !== `${seen.id}-${seen.ref}`) continue;
    } else {
      const stored = payloads?.get(image.data);
      const seen = remember(index, image, stored ? stored.base64() : image.data, image.turn, root);
      id = hasStoredImage(root, platform, image.contentId) ? ensureImageReference(index, image.contentId, seen, root) : null;
    }
    if (id) ids.set(image.key, { id, name: null, label: null, kind: image.kind, turn: image.turn, width: image.width, height: image.height });
  }
  try { if (!known) saveRequestIndex(index, root); }
  catch {
    return indexFailure("request index could not be saved");
  }
  const through = signedThrough(format, json);
  const editable = (im: AnyImage) => through < 0 || (im.msg ?? -1) > through;
  const fetchable = (image: AnyImage) => editable(image) && hasStoredImage(root, platform, image.contentId);
  const copies = new Map(read.images.filter((image) => image.fetchedOf && image.turn < current && fetchable(image)).map((image) => [image.key, image.fetchedOf!]));
  const checked = new Map<string, string | null>();
  const retrievable = (im: AnyImage) => {
    const id = ids.get(im.key)?.id;
    if (!id || index.images.get(im.contentId)?.mime !== im.mime) return false;
    if (!checked.has(im.contentId)) checked.set(im.contentId, verifiedRequestImage(index, im.contentId, im.base64Chars, root));
    return checked.get(im.contentId) === id;
  };
  const leaveOut = new Set(read.images.filter(im => editable(im) && im.replaceable && !im.fetchedOf &&
    im.turn < current && retrievable(im)).map(im => im.key));
  for (const key of screenshotOmissions(format, json, read.images, current, retrievable,
    known ? im => !index.images.has(im.contentId) && !!im.data : undefined)) leaveOut.add(key);
  const out = read.rewrite((image) => editable(image) ? ids.get(image.key) : undefined, leaveOut, (image) => {
    if (image.data === null) return null;
    const stored = payloads?.get(image.data);
    return pixelHashOfData(image, stored ? () => stored.bytes() : image.data);
  }, { lang, copies, auto: { currentTurn: current, numberedScreens: true }, fetched: (image) => !!image.fetchedOf });
  const { report } = out;
  let finalBody = out.body;
  if (format === "openai-chat" && read.at && report.replaced.length > 0 && Array.isArray(finalBody?.messages)) {
    const fixed = restoreDedupedChatFetches(finalBody.messages, read.at, current, index, root, lang);
    finalBody = { ...finalBody, messages: fixed.messages };
    restored = fixed.restored;
  }
  if (format === "openai-chat") {
    const messages = foldChatImageLoop(json, text, finalBody.messages, index, root, report, lang);
    if (messages !== finalBody.messages) finalBody = { ...finalBody, messages };
  }
  const summary: Json = { format, auto: true, images: inputImages, replaced: report.replaced.map(({ key: _key, ...rest }) => rest),
    sentImageHashes: report.sentContentIds.map((id) => id.slice(0, 16)), ...(report.copies.length ? { copies: report.copies } : {}),
    ...(restored ? { restoredFetches: restored } : {}), ...(offloadedCopies ? { offloadedCopies } : {}),
    ...(cleaned ? { cleanedFetches: true } : {}) };
  const ordinary = report.replaced.length || report.copies.length || restored || cleaned || media?.count
    ? changed(finalBody, summary, session) : asIs(summary, session);
  // Only the App's Gemini requests with CAM fetch enabled reach here with contents.
  // Keep the brief and verified PNGs out of both the session index and image hashes.
  if (!contents || !offer || report.unknown) return ordinary;
  const transfer = applyAgHandoff(geminiContents(finalBody)!, offer);
  if (!transfer) return ordinary;
  return {
    changed: withContents(finalBody, transfer.list), report: { ...ordinary.report, handoff: { images: transfer.images } },
    session, ordinary,
  };
}
