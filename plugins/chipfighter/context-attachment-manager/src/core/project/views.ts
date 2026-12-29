import type { FileHandle } from "node:fs/promises";
import { readLoop, READ_HISTORY } from "../read-loop.ts";
import { blobPath, verifiedBlobHandle } from "./blobs.ts";
import { digest, type Catalog } from "./database.ts";
import { member, readable } from "./participants.ts";
import { allowedView, requireAccess } from "./policy.ts";
import { render, RenderError } from "./render.ts";
import { ProjectError, type ProjectIdentity, type Rendered, type Revision, type View } from "./types.ts";

function resolve(c: Catalog, id: string, view: View, who?: ProjectIdentity, shared = false) {
  const m = who && member(c,who);
  const {item,hash,epoch} = c.version(id);
  if (m) requireAccess(readable(m,item));
  const limit = m || shared ? item.sharing.limit : undefined;
  const request = allowedView(item.kind,view,limit,m?.host);
  const token = digest(epoch,m?.epoch);
  return {item,hash,request,token,limit};
}

export function original(c: Catalog, id: string, who?: ProjectIdentity) {
  return resolve(c,id,who ? {format:"original"} : {},who);
}

// Opaque proof for just one issued App read, never an authority by itself.
export function audioProof(c: Catalog, who: ProjectIdentity, id: string, view: View) {
  requireAccess(who?.host === "antigravity" && who.call && /^[a-f0-9]{32}$/.test(who.call));
  const {token,hash} = resolve(c,id,view,who);
  return who.call + "." + digest(token,who.call,id,hash,who.session,who.turn);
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

export async function readView(c: Catalog, id: string, view: View, who?: ProjectIdentity, shared = false): Promise<Rendered> {
  const repeated = {summary:"Repeated read. This response contains no media.",parts:[],repeated:true};
  const grant = c.tx(()=>{
    const data = resolve(c,id,view,who,shared);
    if (who && duplicate(c,who,data.token,id,data.request,false)) return null;
    return data;
  },true);
  if (!grant) return repeated;
  const {hash,item,request,token,limit} = grant;
  if (request.format === "original" && item.bytes > 4 * 1024 ** 2)
    throw new ProjectError("quota","Use original() to stream this version, or request a preview.");
  if (item.bytes > 64 * 1024 ** 2 && (item.kind === "image" || item.kind === "pdf"))
    throw new ProjectError("quota","Image and PDF previews are limited to 64 MiB sources.");
  try {
    const file = await verifiedBlobHandle(c.dir,hash,item.bytes);
    try {
      const response = request.format === "original" ? await originalBytes(file,item)
        : await render(blobPath(c.dir,hash),item.mime,request,file,limit);
      // A revocation, edit to a range, or a new grant while decoding voids
      // the pending result. Recheck loop state after concurrent submissions.
      return c.tx(()=>{
        requireAccess(resolve(c,id,view,who,shared).token === token);
        if (who && duplicate(c,who,token,id,request,true)) return repeated;
        return response;
      },!who);
    } finally { await file.close(); }
  } catch (error) {
    if (error instanceof ProjectError) throw error;
    throw new ProjectError("unavailable",error instanceof RenderError ? error.message : "This snapshot is unavailable.");
  }
}
