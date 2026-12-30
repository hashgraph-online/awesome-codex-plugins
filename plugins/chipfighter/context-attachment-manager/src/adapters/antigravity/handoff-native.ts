// A user-supplied design is either attached to the user step or explicitly
// named by that user in the project. A model finding a file is not sufficient.
// The only PNGs ever opened here are the App's fixed, numbered log artifacts.
import { isUtf8 } from "node:buffer";
import { lstatSync, readFileSync, realpathSync } from "node:fs";
import { isAbsolute, join, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { privateOnly, safeField } from "../../core/handoff/match.ts";
import { isRefList } from "../../core/handoff/receipt.ts";
import { maxBatchSize } from "../../core/handoff/registry.ts";
import { imageDigest } from "../../core/images.ts";
import { decodePng } from "../../core/png.ts";
import { nativeReadBudget, validPng, type NativeSession, type NativeTurn } from "../../core/handoff/native.ts";
import { agFetchName, agPrompt, agText } from "../protocols/gemini/handoff.ts";
import { unambiguousJson } from "../protocols/json-fields.ts";
import { agTurn } from "./handoff-profile.ts";
import { nativeProject } from "./native-project.ts";

type Json = Record<string,any>;
type Budget = ReturnType<typeof nativeReadBudget>;
type Upload = NativeTurn["uploads"][number];

function check(condition: unknown): asserts condition {
  if (!condition) throw Error("unverified App evidence");
}

function request(text: string) {
  const files: string[] = [];
  const prompt = text.split(/\r?\n/).filter(line => {
    const value = line.trim();
    if (!/\.png$/i.test(value)) return true;
    files.push(value);
    return false;
  }).join("\n").trim();
  return { files, prompt: files.length && !privateOnly(text) ? prompt : text };
}

// A short subject from the user's own caption replaces the model's private
// feature lines on this host. Do not forward paths, filenames or tool text.
function subject(prompt: string) {
  const zh = /^(?:这是|请看|看看|看一下|下面是|这是我的)?([\p{L}\d· ]{1,36}?(?:页面?|界面|海报|图标|分镜))(?:的)?(?:[一二三四五六七八九十几多\d]+[套个版张份种]?)?(?:设计稿?|方案|截图|草稿|版本|[。 ，,：:\n]|$)/u.exec(prompt);
  const en = /^(?:(?:here|these) are |please (?:read|review) |review |check )?(?:the )?(?:(?:one|two|three|four|five|six|seven|eight|nine|ten|\d+) )?(?:(?:designs?|drafts?|screenshots?|mockups?|versions?) (?:for|of) (?:the )?)?([\p{L}\d -]{1,44}? (?:page|screen|poster|logo|storyboard))\b/iu.exec(prompt);
  let title = zh?.[1] ?? en?.[1];
  if (!title || !safeField(title) || /(?:^| )\d{4,}(?: |$)/.test(title)) return null;
  if (!title.includes("·")) title = title.replace(/(.+?)(审核页|登录页|首页|详情页|商品页|支付页|结算页|设置页)$/u,"$1·$2")
    .replace(/^(.+?) (review|login|home|settings|product|checkout|payment) (page|screen)$/i,"$1 - $2 $3");
  const note = zh ? "界面:"+title : "screen: "+title;
  return safeField(note) ? note : null;
}

function timestamp(file: string) {
  const s = lstatSync(file,{bigint:true});
  check(s.isFile() && s.nlink === 1n && s.size > 0n);
  return { size:Number(s.size), stamp:[s.dev,s.ino,s.size,s.ctimeNs,s.mtimeNs,s.birthtimeNs].join(":") };
}
function read(file: string, budget: Budget, max: number) {
  const {size,stamp} = timestamp(file);
  if (size > max || size > budget.remaining || budget.exceeded) {
    budget.exceeded = true;
    throw Error("App read limit");
  }
  budget.remaining -= size;
  const bytes = readFileSync(file);
  check(bytes.length === size && timestamp(file).stamp === stamp);
  return bytes;
}

const batches = new WeakMap<Upload, NativeTurn>();
// The signed witness can record that a larger set exists without reading
// pixels. Bind the source kind and position on both sides of the observation.
function excess(kind: "media" | "read", count: number, index: number) {
  return count > maxBatchSize ? "oversized-" + kind + ":" + index : undefined;
}
function picture(logs: string, step: number, part: number, media: Json, budget: Budget, turn: NativeTurn,
  note: string | null, marker?: string): Upload {
  const dir = join(logs,"media"), file = join(dir,"step_"+step+"_media_"+part+".png");
  check(media?.mime_type === "image/png" && typeof media.uri === "string" &&
    /^file:\/\/\/[^/]/i.test(media.uri) && !/[?#]/.test(media.uri) && relative(fileURLToPath(media.uri),file) === "");
  const id = "step_"+step+"_"+part;
  if (marker) return Object.freeze({id, digest:marker, note, supported:false, data:()=>null});
  check(lstatSync(dir).isDirectory());
  const get = (limit: Budget) => {
    check(relative(file,realpathSync.native(file)) === "" && lstatSync(dir).isDirectory());
    return read(file,limit,18 * 1024 ** 2);
  };
  const png = get(budget), data = png.toString("base64"), digest = agTurn(data);
  check(validPng(data,png));
  const upload: Upload = {
    id, digest, note, supported:!!note,
    data() {
      try {
        const bytes = get(nativeReadBudget()), encoded = bytes.toString("base64");
        if (agTurn(encoded) !== digest || !validPng(encoded,bytes)) return null;
        decodePng(bytes);
        return encoded;
      } catch { return null; }
    },
  };
  batches.set(upload,turn);
  return Object.freeze(upload);
}

export function readAgBatch(uploads: Upload[]): string[] | null {
  const batch = batches.get(uploads[0]);
  if (!batch || !uploads.length || uploads.length > maxBatchSize || new Set(uploads).size !== uploads.length) return null;
  const images: string[] = [];
  let size = 0;
  for (const u of uploads) {
    if (!u.supported || !u.note || batches.get(u) !== batch) return null;
    const data = u.data();
    if (!data || (size += data.length) > 24 * 1024 ** 2) return null;
    images.push(data);
  }
  return images;
}

function pathIn(project: string, value: unknown): string {
  check(typeof value === "string" && !/^[\\/]{2}|[\0-\x1f]|(?:^|[\\/])\.\.(?:[\\/]|$)/.test(value));
  const path = relative(project,resolve(project,value));
  check(path && !isAbsolute(path) && !path.startsWith(".."+sep) && !/[:*?"<>|]/.test(path) && /\.png$/i.test(path));
  return process.platform === "win32" ? path.toLowerCase() : path;
}

// File names are never opened, nor can a tool introduce a new one. Require
// one unambiguous response per requested file, then restore the user's order.
function order<T>(files: string[], reads: { path:string; data:T }[], project: string) {
  check(files.length === reads.length);
  const index = new Map(reads.map(r=>[pathIn(project,r.path),r.data]));
  const paths = files.map(p=>pathIn(project,p));
  check(index.size === files.length && new Set(paths).size === files.length && paths.every(p=>index.has(p)));
  return paths.map(p=>index.get(p)!);
}

export function agWire(contents: Json[], project?: string | (()=>string|undefined)) {
  try {
    const wire = agPrompt(contents);
    if (!wire) return null;
    const {files,prompt} = request(wire.prompt);
    if (!files.length) return {...wire,prompt,
      uploads:wire.uploads.map((digest,i)=>excess("media",wire.uploads.length,i) ?? digest)};
    if (wire.uploads.length || contents.length - wire.message - 1 !== files.length * 2 || !subject(prompt)) return null;
    if (typeof project === "function") project = project();
    if (!project) return null;
    const reads: { path:string; data:string }[] = [];
    for (let i = wire.message + 1; i < contents.length; i += 2) {
      const a = contents[i], b = contents[i+1];
      const call = a?.parts?.[0]?.functionCall, response = b?.parts?.[0]?.functionResponse;
      check(a?.role === "model" && b?.role === "model" && a.parts.length === 1 && b.parts.length === 1 &&
        call?.name === "read_file" && response?.name === call.name && call.id && response.id === call.id &&
        response.response?.output === "Showing binary file of type image/png" && response.parts?.length === 1);
      const part = response.parts[0], image = part.inlineData;
      check(image?.mimeType === "image/png" && typeof image.data === "string");
      reads.push({path:call.args.Path,data:excess("read",files.length,reads.length) ??
        imageDigest(part,image.data,image.mimeType).contentId});
    }
    return {...wire,prompt,initial:true,uploads:order(files,reads,project)};
  } catch { return null; }
}

export function agNative(session: string, home: string, budget: Budget): NativeSession | null {
  return agEvidence(session, home, budget, false)?.view ?? null;
}

export function agEvidence(session: string, home: string, budget: Budget, review = true) {
  try {
    const context = nativeProject(home,session);
    if (!context) return null;
    const { project, projectId, logs } = context;
    const file = join(logs,"transcript_full.jsonl");
    if (++budget.files > 33) { budget.exceeded = true; return null; }
    const bytes = read(file,budget,8 * 1024 ** 2);
    check(isUtf8(bytes) && bytes.at(-1) === 10);
    const lines = bytes.toString("utf8").trimEnd().split(/\r?\n/);
    check(lines.length && lines.length <= 20_000);
    const turns: NativeTurn[] = [];
    const seen = new Set<string>();
    let current: NativeTurn | undefined, pending: Json | undefined, note: string | null = null;
    let wanted:string[] = [], reads: {path:string; data:Upload}[] = [];
    function finish() {
      if (!current || !wanted.length) return;
      current.uploads = order(wanted,reads,project);
    }
    for (const [step,line] of lines.entries()) {
      const row = JSON.parse(line);
      check(row.step_index === step && row.status === "DONE");
      if (review) check(unambiguousJson(line, row) && !row.error && !row.is_error);
      if (row.type === "USER_INPUT") {
        check(row.source === "USER_EXPLICIT" && !pending && (!current || current.complete));
        finish();
        const text = agText(row.content);
        check(text);
        const {files,prompt} = request(text);
        const id = agTurn(row.content);
        check(!seen.has(id));
        seen.add(id);
        current = {id,prompt,uploads:[],complete:false};
        if (review && typeof row.created_at === "string" && Number.isFinite(Date.parse(row.created_at)))
          current.at = Date.parse(row.created_at);
        turns.push(current);
        wanted = files;
        reads = [];
        note = subject(prompt);
        if (row.media != null) {
          check(Array.isArray(row.media) && !files.length);
          const turn = current;
          turn.uploads = row.media.map((m:Json,i:number)=>picture(logs,step,i,m,budget,turn,note,
            excess("media",row.media.length,i)));
        }
        continue;
      }
      check(current && row.source === "MODEL");
      if (row.type === "PLANNER_RESPONSE") {
        check(!pending && !current.complete);
        if (review) check(row.tool_calls == null || Array.isArray(row.tool_calls));
        if (row.tool_calls?.length) {
          check(Array.isArray(row.tool_calls) && row.tool_calls.length === 1);
          pending = row.tool_calls[0];
        } else {
          check(typeof row.content === "string" && row.content.trim());
          current.complete = true;
          if (review) current.reply = row.content;
        }
      } else {
        check(row.type === "GENERIC" && pending);
        if (wanted.length) {
          check(pending.name === "read_file" && row.media?.length === 1 &&
            row.content?.endsWith("\nShowing binary file of type image/png"));
          reads.push({path:pending.args.Path,data:picture(logs,step,0,row.media[0],budget,current,note,
            excess("read",wanted.length,reads.length))});
        } else if (pending.name === agFetchName && isRefList(pending.args?.ids)) {
          const marker = /^Created At: [^\r\n]+\r?\nCompleted At: [^\r\n]+\r?\n(\[CAM_REF_V1 [^\[\]\r\n]+\])$/.exec(row.content)?.[1];
          check(marker && !row.media);
          (current.receipts ??= []).push({marker,ids:pending.args.ids});
        }
        pending = undefined;
      }
    }
    finish();
    check(current && !pending);
    const stamp = agTurn(lines.join("\n"));
    const view: NativeSession = {project,stamp,owner:{user:projectId,account:session},turns,step:lines.length-1};
    // The media file alone cannot establish that this user still asked for it.
    const currentSnapshot = () => {
      const latest = nativeProject(home, session);
      if (latest?.project !== project || latest.projectId !== projectId || latest.logs !== logs) return false;
      const bytes = read(file, nativeReadBudget(), 8 * 1024 ** 2);
      return isUtf8(bytes) && bytes.at(-1) === 10 &&
        agTurn(bytes.toString("utf8").trimEnd().split(/\r?\n/).join("\n")) === stamp;
    };
    return {view, current:currentSnapshot};
  } catch { return null; }
}
