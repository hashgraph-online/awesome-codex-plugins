import type { FileHandle } from "node:fs/promises";
import { readLoop, READ_HISTORY } from "../read-loop.ts";
import { blobPath, verifiedBlobHandle } from "./blobs.ts";
import { digest, type Catalog } from "./database.ts";
import { member, readable } from "./participants.ts";
import { allowedView, label, requireAccess, requireInput, sharedRange } from "./policy.ts";
import { render, RenderError } from "./render.ts";
import { ProjectError, type ProjectIdentity, type Rendered, type Revision, type View } from "./types.ts";

// Keep the host read precondition out of the SDK, panel and decoder View.
export type ProjectReadView = View & { slot?: string; revision?: number; range?: string };

function splitView(input: ProjectReadView, who?: ProjectIdentity) {
  if (!input || typeof input !== "object" || !("slot" in input || "revision" in input || "range" in input))
    return {view:input};
  requireInput(who && who.host !== "sdk" && !Array.isArray(input) &&
    [Object.prototype,null].includes(Object.getPrototypeOf(input)) &&
    Object.hasOwn(input,"slot") && Object.hasOwn(input,"revision"));
  const {slot,revision,range,...view} = input;
  requireInput(label(slot,60) === slot && typeof revision === "number" && Number.isSafeInteger(revision) && revision > 0);
  requireInput(!Object.hasOwn(input,"range") || (typeof range === "string" && range.length > 0 && range.length <= 64));
  return {view,guard:{slot,revision,...(range ? {range} : {})}};
}

function resolve(c: Catalog, id: string, input: ProjectReadView, who?: ProjectIdentity, shared = false) {
  const m = who && member(c,who);
  const {item,hash,epoch} = c.version(id);
  if (m) requireAccess(readable(m,item));
  const limit = m || shared ? item.sharing.limit : undefined;
  const {view,guard} = splitView(input,who);
  const request = allowedView(item.kind,view,limit,m?.host);
  if (guard) {
    // Only consult decisions after permission and range checks. An unknown,
    // cleared or superseded selection always gets the same response.
    const current = c.choice(guard.slot);
    if (current?.id !== id || current.revision !== guard.revision || sharedRange(limit) !== guard.range)
      throw new ProjectError("conflict","Selection no longer matches. Check the current project selections.");
  }
  // The same bytes still count towards the same read loop even if multiple
  // selections point at them, or a caller alternates with a plain version read.
  const token = digest(epoch,m?.epoch);
  return {item,hash,request,token,limit,guard};
}

export function original(c: Catalog, id: string, who?: ProjectIdentity) {
  return resolve(c,id,who ? {format:"original"} : {},who);
}

// Opaque proof for just one issued App read, never an authority by itself.
export function audioProof(c: Catalog, who: ProjectIdentity, id: string, view: ProjectReadView) {
  requireAccess(who?.host === "antigravity" && who.call && /^[a-f0-9]{32}$/.test(who.call));
  const {token,hash,guard} = resolve(c,id,view,who);
  const binding = guard ? digest(token,guard) : token;
  return who.call + "." + digest(binding,who.call,id,hash,who.session,who.turn);
}

async function originalBytes(file: FileHandle, v: Revision): Promise<Rendered> {
  if (v.bytes > 4 * 1024 ** 2)
    throw new ProjectError("quota","Use original() to stream this version, or request a preview.");
  const data = (await file.readFile()).toString("base64");
  const type = v.kind === "image" || v.kind === "audio" ? v.kind : "document";
  return {summary:"Complete original.",parts:[{type,mimeType:v.mime,data}]};
}

type Hit = { key: string; call?: string };
// Scope includes the caller and user turn. A second agent can always inspect
// the same segment independently. A retry of the same action is idempotent.
function duplicate(c: Catalog, who: ProjectIdentity, token: string, id: string, view: View, save: boolean) {
  const scope = digest(who.host,who.actor,who.session,who.turn);
  const key = digest(token,id,view.format ?? "preview",view.page ?? 1,view.firstLine ?? 1,view.lastLine,
    view.start ?? 0,view.end,view.frames,view.track,view.sound);
  const call = who.call ? digest(who.call) : undefined;
  const now = Date.now(), since = now - 1_800_000;
  const row = c.db.prepare("SELECT reads FROM recent WHERE scope=? AND at>=?").get(scope,since);
  const hits: Hit[] = row ? JSON.parse(String(row.reads)) : [];
  if (call && hits.some(h=>h.call === call && h.key === key)) return false;
  if (readLoop(hits.map(h=>h.key),key)) return true;
  if (save) {
    c.db.prepare("DELETE FROM recent WHERE at<? OR scope IN (SELECT scope FROM recent ORDER BY at DESC LIMIT -1 OFFSET 511)").run(since);
    c.db.prepare("INSERT OR REPLACE INTO recent VALUES(?,?,?)").run(scope,now,
      JSON.stringify([...hits,{key,call}].slice(-READ_HISTORY)));
  }
  return false;
}

export async function readView(c: Catalog, id: string, view: ProjectReadView, who?: ProjectIdentity, shared = false): Promise<Rendered> {
  const repeated = {summary:"Repeated read. This response contains no media.",parts:[],repeated:true};
  const grant = c.tx(()=>{
    const data = resolve(c,id,view,who,shared);
    if (who && duplicate(c,who,data.token,id,data.request,false)) return null;
    return data;
  },true);
  if (!grant) return repeated;
  const {hash,item,request,token,limit,guard} = grant;
  if (request.format === "original" && item.bytes > 4 * 1024 ** 2)
    throw new ProjectError("quota","Use original() to stream this version, or request a preview.");
  if (item.bytes > 64 * 1024 ** 2 && (item.kind === "image" || item.kind === "pdf"))
    throw new ProjectError("quota","Image and PDF previews are limited to 64 MiB sources.");
  try {
    const file = await verifiedBlobHandle(c.dir,hash,item.bytes);
    let response: Rendered;
    try {
      response = request.format === "original" ? await originalBytes(file,item)
        : await render(blobPath(c.dir,hash),item.mime,request,file,limit);
    } finally { await file.close(); }
    // Revalidate the exact selection and grant after the last await. Recheck
    // loop state too, in case another read finished during decoding.
    return c.tx(()=>{
      const check = guard ? {...request,...guard} : view;
      requireAccess(resolve(c,id,check,who,shared).token === token);
      if (who && duplicate(c,who,token,id,request,true)) return repeated;
      if (guard && response.next) response.next = {...response.next,...guard};
      return response;
    },!who);
  } catch (error) {
    if (error instanceof ProjectError) throw error;
    throw new ProjectError("unavailable",error instanceof RenderError ? error.message : "This snapshot is unavailable.");
  }
}
