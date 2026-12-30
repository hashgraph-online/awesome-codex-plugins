// One private catalog per physical project, shared by the installed MCP
// workers, the owner panel and the optional SDK bridge. Only the owner can
// create a catalog. No cross-client operation discovers arbitrary sessions.
import { basename } from "node:path";
import { exportBlob, stageFile, stageInbox, stageStream, verifiedBlobHandle, type Staged } from "./blobs.ts";
import { Catalog } from "./database.ts";
import { catalog, fingerprint, member, memberKey } from "./participants.ts";
import { fields, fileKind, label, requireAccess, requireInput } from "./policy.ts";
import { ProjectError, type Access, type CatalogQuery, type Choice, type Management, type ProjectIdentity, type ProjectState,
  type Publication, type Rendered, type Revision, type View } from "./types.ts";
import { administer, choose, commitVersion, publisher } from "./versions.ts";
import { audioProof, original, readView, type ProjectReadView } from "./views.ts";
import { commitInbox, configureWatch, watchSettings } from "./watch.ts";
import { publishable } from "./watch-contract.ts";
import { approved, entries } from "./review-access.ts";
import { saveReview } from "./review-exchange.ts";
import type { ShareReview, SharedReview } from "../review/types.ts";

type UploadOptions = Omit<Publication,"file">;

export class ProjectStore {
  readonly #c: Catalog;
  constructor(dataRoot: string, projectDir: string, create = false) {
    try { this.#c = new Catalog(dataRoot,projectDir,create); }
    catch (error) {
      if (error instanceof ProjectError) throw error;
      throw new ProjectError("unavailable","Project unavailable. Open the panel in a local project folder.");
    }
  }
  close() { this.#c.db.close(); }
  [Symbol.dispose]() { this.close(); }

  // Owner-only operations. Intentionally absent from the protocol adapters.
  state(): ProjectState {
    const c = this.#c;
    return c.tx(()=>{
      const {enabled,quota,inbox} = c.config();
      const watch = watchSettings(c), now = Date.now();
      const peers = c.peers().map(p=>({...p,publishable:enabled && inbox && p.access && p.access.expires > now
        ? publishable(p.host,p.access.publish,watch) : []}));
      const active = enabled ? entries(c) : [];
      const versions = c.versions(), reviews = active.map(r=>r.review);
      for (const v of versions) if (v.reviewOnly) {
        v.sharing.hosts = active.find(r=>r.review.id === v.id)?.hosts ?? [];
      }
      return {name:basename(c.pin.path),enabled,quota,inbox:!!inbox,watch,used:c.used(),peers,
        versions,decisions:c.decisions(),history:c.decisions(true),...(reviews.length ? {reviews} : {})};
    },true);
  }
  manage(input: Management) {
    this.#c.tx(()=>{
      if (input?.op === "watch") {
        fields(input,["op","settings"]);
        configureWatch(this.#c,input.settings);
        return;
      }
      administer(this.#c,input);
      if (input.op === "inbox" || (input.op === "enable" && !input.enabled)) configureWatch(this.#c,null);
    });
    if (input.op === "forget") {
      try { this.#c.tx(()=>administer(this.#c,{op:"gc"})); }
      catch { /* A busy file can be collected on the next explicit cleanup. */ }
    }
    return this.state();
  }
  async #stage(file: string, options: UploadOptions, prepare: () => Promise<Staged>, who?: ProjectIdentity) {
    fields(options,["asset","title"]);
    const kind = fileKind(file);
    if (options.title !== undefined) label(options.title,120);
    if (options.asset !== undefined) requireInput(typeof options.asset === "string" && !!options.asset && options.asset.length <= 128);
    const c = this.#c;
    const expected = who ? c.tx(()=>publisher(c,who,kind,options.asset,file),true) : null;
    const staged = await prepare().catch(()=>{
      throw new ProjectError("unavailable","Use a supported, complete file. Check the filename, location and size.");
    });
    try {
      return c.tx(()=>{
        if (who) {
          requireAccess(expected?.token === publisher(c,who,kind,options.asset,file).token);
          return commitInbox(c,{file,...options},kind,staged,who,expected?.stamp);
        }
        return commitVersion(c,{file,...options},kind,staged);
      });
    } finally { staged.discard(); }
  }
  upload(name: string, source: AsyncIterable<Uint8Array>, options: UploadOptions = {}) {
    return this.#stage(name,options,()=>stageStream(this.#c.dir,name,source));
  }
  importFile(path: string, options: UploadOptions = {}) {
    return this.#stage(basename(path),options,()=>stageFile(this.#c.dir,path));
  }
  async exportFile(id: string, destination: string) {
    const {item,hash} = this.#c.tx(()=>this.#c.version(id),true);
    await exportBlob(this.#c.dir,hash,item.bytes,destination);
  }
  preview(id: string, view: View = {}, shared = false): Promise<Rendered> {
    return readView(this.#c,id,view,undefined,shared);
  }

  // Only trusted host code constructs the identity. A new peer can request
  // enrollment through list(), never through a read or write attempt.
  fingerprint(who: ProjectIdentity) {
    return fingerprint(memberKey(this.#c,who));
  }
  list(who: ProjectIdentity, query: CatalogQuery = {}) {
    return catalog(this.#c,who,query);
  }
  reviewAccess(who: ProjectIdentity): Access | null {
    try {
      return this.#c.tx(()=>{
        const {access} = member(this.#c,who);
        return approved(access) ? access : null;
      },true);
    } catch (error) {
      if (error instanceof ProjectError && ["access","disabled"].includes(error.code)) return null;
      throw error;
    }
  }
  reviews(who: ProjectIdentity): SharedReview[] {
    return this.#c.tx(()=>{
      const m = member(this.#c,who);
      requireAccess(approved(m.access));
      return m.reviews().map(r=>r.review);
    },true);
  }
  saveReview(who: ProjectIdentity, input: ShareReview, png?: Buffer): Promise<SharedReview | null> {
    return saveReview(this.#c,who,input,png);
  }
  read(who: ProjectIdentity, id: string, view: ProjectReadView = {}): Promise<Rendered> {
    requireAccess(who);
    return readView(this.#c,id,view,who);
  }
  audioProof(who: ProjectIdentity, id: string, view: ProjectReadView) {
    return this.#c.tx(()=>audioProof(this.#c,who,id,view),true);
  }
  decide(who: ProjectIdentity, input: Choice) {
    return this.#c.tx(()=>choose(this.#c,input,member(this.#c,who)));
  }
  async publish(who: ProjectIdentity, input: Publication): Promise<Revision> {
    requireAccess(who);
    fields(input,["file","asset","title"]);
    const {file,...options} = input;
    const c = this.#c;
    const {inbox} = c.tx(()=>publisher(c,who,fileKind(file),options.asset),true);
    return this.#stage(file,options,()=>stageInbox(c.dir,c.pin,inbox,file),who);
  }
  async download(id: string, who?: ProjectIdentity) {
    const c = this.#c;
    const {item,hash,token} = c.tx(()=>original(c,id,who),true);
    const file = await verifiedBlobHandle(c.dir,hash,item.bytes);
    try {
      const check = () => c.tx(()=>requireAccess(original(c,id,who).token === token),true);
      check();
      return {version:item,file,check};
    } catch (error) { await file.close(); throw error; }
  }
}
