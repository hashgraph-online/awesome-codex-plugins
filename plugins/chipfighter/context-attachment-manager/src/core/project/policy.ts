// Data crossing a trust boundary is validated again at the store, including
// inputs from the panel and SDK. Plain descriptions never become instructions.
import { kinds, projectHosts, ProjectError, type Access, type Kind, type ProjectHost, type Sharing, type Slice, type View } from "./types.ts";

export function requireInput(ok: unknown, reason = "Invalid project request."): asserts ok {
  if (!ok) throw new ProjectError("invalid", reason);
}
export function requireAccess(ok: unknown): asserts ok {
  if (!ok) throw new ProjectError("access", "This action is outside the current project permission.");
}
export function fields(value: unknown, allowed: string[]) {
  requireInput(value && typeof value === "object" && !Array.isArray(value) &&
    [Object.prototype, null].includes(Object.getPrototypeOf(value)) &&
    Object.keys(value).every(k => allowed.includes(k)));
}
export function label(value: unknown, max: number, empty = false): string {
  requireInput(typeof value === "string" && value.length <= max && (empty || value.trim().length) &&
    value.isWellFormed() && !/[\p{Cc}\p{Cf}\p{Zl}\p{Zp}]|(?:^|\s)(?:[a-z]:[\\/]|\/|\\\\)/iu.test(value),
    "Use a short single-line label without local paths.");
  return value.trim().normalize("NFC");
}
export function fileKind(name: string): Kind {
  requireInput(typeof name === "string" && !/[\\/:\x00-\x1F]/.test(name) && name.length <= 255 && !name.startsWith("."),
    "Supply only a filename, without a folder.");
  const ext = name.split(".").at(-1)?.toLowerCase();
  switch (ext) {
    case "png": case "jpeg": case "jpg": case "webp": case "gif": return "image";
    case "wav": case "mp3": return "audio";
    case "mp4": return "video";
    case "pdf": return "pdf";
    case "log": case "txt": return "log";
    default: throw new ProjectError("invalid", "Unsupported file type.");
  }
}

export function validateAccess(a: Access, now: number) {
  fields(a, ["list","read","publish","decide","expires","review"]);
  for (const set of [a.list,a.read,a.publish]) {
    requireInput(Array.isArray(set) && set.length <= kinds.length && set.every(k => kinds.includes(k)) && new Set(set).size === set.length);
  }
  requireInput(a.publish.every(k => a.read.includes(k)) && a.read.every(k => a.list.includes(k)) &&
    typeof a.decide === "boolean", "Publish requires read permission. Reading requires catalog permission.");
  requireInput(a.review === undefined || a.review === false || (a.review === true && a.read.includes("image")),
    "Automatic review requires image read permission.");
  requireInput(Number.isSafeInteger(a.expires) && a.expires > now && a.expires <= now + 365 * 86_400_000,
    "Set an expiry within the next 365 days.");
}
function positive(n: number) { return Number.isSafeInteger(n) && n > 0; }
function seconds(n: number) {
  return Number.isFinite(n) && n >= 0 && n <= 31_536_000 && Math.round(n * 1000) / 1000 === n;
}

export function validateSharing(sharing: Sharing, kind: Kind) {
  fields(sharing, ["hosts", "limit"]);
  const {hosts, limit} = sharing;
  requireInput(Array.isArray(hosts) && hosts.length <= projectHosts.length &&
    hosts.every(h => projectHosts.includes(h)) && new Set(hosts).size === hosts.length);
  if (limit === undefined) return;
  if (kind === "pdf") {
    fields(limit, ["page"]);
    requireInput("page" in limit && positive(limit.page));
  } else if (kind === "log") {
    fields(limit, ["firstLine","lastLine"]);
    requireInput("firstLine" in limit && positive(limit.firstLine) && positive(limit.lastLine) && limit.firstLine <= limit.lastLine);
  } else {
    fields(limit, ["start","end"]);
    requireInput((kind === "audio" || kind === "video") && "start" in limit &&
      seconds(limit.start) && seconds(limit.end) && limit.end > limit.start);
  }
}

// Project hooks accept flat scalar arguments. Bind a selection to the same
// shared slice across hosts without embedding any host or participant ID.
export function sharedRange(limit?: Slice) {
  if (!limit) return undefined;
  if ("page" in limit) return "page " + limit.page;
  if ("firstLine" in limit) return "lines " + limit.firstLine + "-" + limit.lastLine;
  return "seconds " + limit.start + "-" + limit.end;
}

// Fill the starting point only. Leave an omitted end open so the renderer
// can stop at the earliest of EOF, the grant and the preview budget.
export function allowedView(kind: Kind, requested: View, limit?: Slice, host?: ProjectHost): View {
  const keys = kind === "pdf" ? ["page"] : kind === "log" ? ["firstLine","lastLine"]
    : kind === "audio" ? ["start","end","sound"] : kind === "video" ? ["start","end","frames","sound","track"] : [];
  fields(requested, ["format", ...keys]);
  const {format = "preview"} = requested;
  if (format !== "preview") {
    requireAccess(!limit && host === "sdk" && (format === "original" || (kind === "pdf" && format === "pdf")));
    if (format === "original") fields(requested, ["format"]);
  }
  const view = {...requested};
  // Audio always includes sound. Some clients explicitly request it even
  // for WAV. Normalize the redundant flag before checking repeat reads.
  if (kind === "audio" && "sound" in view) {
    requireInput(view.sound === true, "An audio file cannot be read without sound.");
    delete view.sound;
  }
  for (const k of ["page","firstLine","lastLine","frames"] as const) {
    if (k in view) requireInput(positive(view[k]!));
  }
  for (const k of ["start","end"] as const) {
    if (k in view) requireInput(seconds(view[k]!), "Use seconds with at most three decimal places.");
  }
  if ("sound" in view) requireInput(typeof view.sound === "boolean");
  if ("track" in view) requireInput(Number.isSafeInteger(view.track) && view.track! >= 0);
  if (limit) {
    if ("page" in limit) {
      view.page ??= limit.page;
      requireAccess(view.page === limit.page);
    } else if ("firstLine" in limit) {
      view.firstLine ??= limit.firstLine;
      requireAccess(view.firstLine >= limit.firstLine && view.firstLine <= limit.lastLine &&
        (view.lastLine === undefined || view.lastLine <= limit.lastLine));
    } else {
      view.start ??= limit.start;
      requireAccess(view.start >= limit.start && view.start < limit.end &&
        (view.end === undefined || view.end <= limit.end));
    }
  }
  if (view.lastLine !== undefined) requireInput(view.lastLine >= (view.firstLine ?? 1));
  if (view.end !== undefined) requireInput(view.end > (view.start ?? 0));
  return view;
}
