// Purpose: v0.11 — the Gemini generateContent request format (Gemini CLI, and the Google provider of other clients;
// docs/history/v0.11/plan.md 3.8): where its images are, which turn each belongs to, and the core's plan put into the contents.
// Inline images may be in user content or nested inside function responses. Antigravity with Google sign-in sends
// function responses as model content. A turn starts with user content that has text and answers no call. Placeholder
// text for nested images stays in the function response's JSON output. Code Assist wraps contents inside `request`.
// Input: the request's contents. Output: its images with their turns; new contents and a report.

import { CAM_FETCH_NAME, fetchedIdIn, imageDigest, type ImageDigest, type ImageKind } from "../../../core/images.ts";
import { planRewrite, type PlanOptions, type RewriteReport } from "../../../core/plan.ts";
import { autoNote, featureNote, omissionNote, type Described } from "../../../core/words.ts";

type Json = Record<string, any>;
export type GeminiImage = ImageDigest & { key: string; kind: ImageKind; name: null; label: null; replaceable: true; msg: number; part: number; responsePart: number | null; turn: number; fetchedOf: string | null; data: string };

const textOf = (part: Json): string => (typeof part?.text === "string" && !part.thought ? part.text : "");
const outputOf = (part: Json | null): string => {
  const output = part?.functionResponse?.response?.output;
  return typeof output === "string" ? output : "";
};
export const withoutToolWrapper = (text: string): string => text.replace(/^\s*<untrusted_context>\s*/, "");
export const isGeminiPrompt = (content: Json) => content?.role === "user" && Array.isArray(content.parts) && content.parts.some((part: Json) => textOf(part).trim() !== "") && !content.parts.some((part: Json) => part?.functionResponse);

// Even an empty or unfamiliar signature is opaque. A nested result is edited
// as one unit: its output carries the references for all of its media.
const protectedPart = (part: Json) => part != null &&
  (!!part.thought || Object.hasOwn(part, "thoughtSignature") || Object.hasOwn(part, "thought_signature"));
const protectedImage = (part: Json) => protectedPart(part) || protectedPart(part?.inlineData);

export function geminiImageFilter(content: Json) {
  if (protectedPart(content)) return () => false;
  return (part: Json) => {
    const fn = part?.functionResponse;
    return !protectedImage(part) && !protectedPart(fn) && !protectedPart(fn?.response)
      && !(Array.isArray(fn?.parts) && fn.parts.some(protectedImage));
  };
}

type InlineImage = { mimeType: string; data: string; displayName?: string };
function inlineImageOf(part: Json): InlineImage | null {
  const inline = part?.inlineData;
  return inline && typeof inline.data === "string" && typeof inline.mimeType === "string" && inline.mimeType.startsWith("image/") ? inline : null;
}

// A JSON $ref to a part's displayName must continue to resolve at the provider.
function mediaReferences(response: unknown): Set<string> {
  const names = new Set<string>();
  const pending = [response];
  while (pending.length) {
    const value = pending.pop();
    if (!value || typeof value !== "object") continue;
    for (const [key, child] of Object.entries(value)) {
      if (key === "$ref" && typeof child === "string") names.add(child);
      if (child && typeof child === "object") pending.push(child);
    }
  }
  return names;
}

// Where the contents are: at the top, or inside `request` (Code Assist).
export function geminiContents(body: Json): Json[] | null {
  if (Array.isArray(body?.contents)) return body.contents;
  if (Array.isArray(body?.request?.contents)) return body.request.contents;
  return null;
}
export function withContents(body: Json, contents: Json[]): Json {
  return Array.isArray(body?.contents) ? { ...body, contents } : { ...body, request: { ...body.request, contents } };
}

export function geminiImages(contents: Json[], allowRef = false, select?: (content: Json) => (part: Json) => boolean): { images: GeminiImage[]; turns: number; first: string } {
  const images: GeminiImage[] = [];
  let turns = 0;
  let first = "";
  contents.forEach((content, msg) => {
    const prompt = isGeminiPrompt(content);
    if (prompt) {
      turns++;
      if (turns === 1) first = content.parts.map(textOf).join("\n");
    }
    const user = content?.role === "user";
    if (!Array.isArray(content?.parts) || (!user && content.role !== "model")) return;
    const addImage = (imagePart: Json, inline: InlineImage, at: number, responsePart: number | null, fetchedOf: string | null) => {
      const key = `c${msg}:p${at}${responsePart === null ? "" : `:r${responsePart}`}`;
      images.push({ ...imageDigest(imagePart, inline.data, inline.mimeType), key, kind: prompt ? "upload" : "tool", name: null, label: null, replaceable: true, msg, part: at, responsePart, turn: Math.max(turns, 1), fetchedOf, data: inline.data });
    };
    const accepted = select?.(content);
    content.parts.forEach((part: Json, at: number) => {
      if (accepted && !accepted(part)) return;
      const inline = user ? inlineImageOf(part) : null;
      if (inline) {
        const prev = content.parts[at - 1];
        addImage(part, inline, at, null, fetchedIdIn(withoutToolWrapper(textOf(prev) || outputOf(prev)), allowRef));
      }
      const fn = part?.functionResponse;
      if (!Array.isArray(fn?.parts)) return;
      const nested = (fn.parts as Json[]).flatMap((imagePart, sub) => {
        const data = inlineImageOf(imagePart);
        return data ? [{ imagePart, sub, data }] : [];
      });
      if (!nested.length) return;
      const referenced = nested.some(({ data }) => typeof data.displayName === "string") ? mediaReferences(fn.response) : null;
      const fetched = typeof fn.name === "string" && CAM_FETCH_NAME.test(fn.name) ? withoutToolWrapper(outputOf(part)).split(/\r?\n/)
        .flatMap((line) => fetchedIdIn(withoutToolWrapper(line.trimStart()), allowRef) ?? []) : [];
      nested.forEach(({ imagePart, sub, data }, index) => {
        if (data.displayName && referenced?.has(data.displayName)) return;
        addImage(imagePart, data, at, sub, fetched.length === nested.length ? fetched[index] : null);
      });
    });
  });
  return { images, turns: Math.max(turns, 1), first };
}

type Edit = { responsePart: number | null; remove: number; text: string };

function editFunctionResponse(part: Json, edits: Edit[], note: string | undefined): Json {
  const fn = part.functionResponse;
  const response = { ...fn.response };
  const ordered = edits.sort((a, b) => a.responsePart! - b.responsePart!);
  const removed = new Set(ordered.filter((edit) => edit.remove).map((edit) => edit.responsePart));
  // FunctionResponsePart accepts media only. Keep the reference visible to readers of Antigravity's string output.
  const notes = [...(note ? [note] : []), ...ordered.map((edit) => edit.text)].join("\n");
  if (typeof response.output === "string") {
    response.output = response.output ? `${response.output}\n${notes}` : notes;
  } else {
    // Preserve the structure of JSON results, including any media references.
    let key = "camImageNotes";
    for (let i = 2; Object.hasOwn(response, key); i++) key = `camImageNotes${i}`;
    response[key] = notes;
  }
  return { ...part, functionResponse: { ...fn, response, parts: fn.parts.filter((_: Json, at: number) => !removed.has(at)) } };
}

export function rewriteGemini(
  contents: Json[],
  images: GeminiImage[],
  describe: (image: GeminiImage) => Described | undefined,
  leaveOut: Set<string>,
  pixelHash: (image: GeminiImage) => string | null,
  options: PlanOptions<GeminiImage> = {},
): { contents: Json[]; report: RewriteReport } {
  const { lang = "zh", auto } = options;
  const plan = planRewrite(images, describe, leaveOut, pixelHash, options);
  const { report } = plan;
  if (!plan.changed) return { contents, report };
  const edits = new Map<number, Map<number, Edit[]>>();
  for (const { slot, what, text } of plan.actions) {
    const image = images[slot];
    const groups = edits.get(image.msg) ?? new Map<number, Edit[]>();
    const group = groups.get(image.part) ?? [];
    group.push({ responsePart: image.responsePart, remove: what === "label" ? 0 : 1, text });
    groups.set(image.part, group);
    edits.set(image.msg, groups);
  }
  // Put the note at the first omitted image, leaving earlier text parts in
  // place. Nested media can only carry notes inside their function result.
  const firstOmitted = plan.plain.length ? images[plan.plain[0].slot] : null;
  const noteIn = firstOmitted?.msg ?? null;
  const note = noteIn === null ? undefined : auto ? autoNote(lang) : omissionNote(lang);
  const prompts = contents.flatMap((content, msg) => (isGeminiPrompt(content) ? [msg] : []));
  const featureIn = plan.first !== null ? prompts[images[plan.first].turn - 1] ?? images[plan.first].msg : null;
  const next = contents.map((content, msg) => {
    const groups = edits.get(msg);
    if (!groups && msg !== featureIn) return content;
    const parts: Json[] = [...content.parts];
    for (const [at, group] of [...(groups ?? [])].sort(([a], [b]) => b - a)) {
      const here = msg === noteIn && firstOmitted?.part === at ? note : undefined;
      if (group[0].responsePart !== null) {
        parts[at] = editFunctionResponse(parts[at], group, here);
      } else {
        for (const { remove, text } of group.sort((a, b) => b.remove - a.remove)) parts.splice(at, remove, { text });
        if (here) parts.splice(at, 0, { text: here });
      }
    }
    if (msg === featureIn) parts.unshift({ text: featureNote(lang) });
    return { ...content, parts };
  });
  if (noteIn !== null) report.noteAt = noteIn;
  if (featureIn !== null) report.featureAt = featureIn;
  return { contents: next, report };
}
