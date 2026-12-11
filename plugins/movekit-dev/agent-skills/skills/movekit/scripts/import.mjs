/**
 * Download MoveKit videos and posters to assets/ and write catalog.json, status.json
 * and README.md (how an app serves and plays the files).
 * movekit-import version 2026.11.29.2
 * Save it as movekit/import.mjs and run it from the project root (Node 20 or newer, no packages):
 *   node movekit/import.mjs
 * Its folders are relative to the folder it is run from, wherever the script is. With --install
 * it only puts a copy of itself at movekit/import.mjs: when there is none there, or an older one.
 * With no key it imports the sample exercises. With a key it imports what the
 * account owns, plus any sample exercise the account does not own.
 * The key is MOVEKIT_API_KEY from the environment, or a MOVEKIT_API_KEY= line
 * in .env.local, then .env, in the current folder. Optional environment variables:
 * MOVEKIT_API_BASE_URL (https://api.movekit.com/v1),
 * MOVEKIT_IMPORT_DIR (./movekit), MOVEKIT_IMPORT_LIMIT (0 for all files),
 * MOVEKIT_ASSETS_DIR (<import dir>/assets: where the videos and posters go, for example
 * a web app's public/movekit, while catalog.json stays in the import folder).
 * The shipped app must read these local files and never call the API at runtime.
 */
import { createHash, randomBytes } from "node:crypto"
import { constants as fsConstants, createReadStream, lstatSync, readdirSync, readFileSync, realpathSync, renameSync, writeFileSync } from "node:fs"
import { copyFile, lstat, mkdir, open, readFile, rename, rm, stat, writeFile } from "node:fs/promises"
import path from "node:path"
import { fileURLToPath } from "node:url"
// A closed pipe (| head) stops the output, never the run.
for (const stream of [process.stdout, process.stderr])
  stream.on("error", () => {})
const KEY = readKey()
const API_KEY = KEY.value
// Round sixteen (M3): whatever escapes main once the key is read (a timer or a callback that throws, a rejected promise
// no one awaits) is said through say() too, and the run ends 1; Node never prints it itself.
process.on("uncaughtException", escaped)
process.on("unhandledRejection", escaped)
const API_BASE = trimSlash(process.env.MOVEKIT_API_BASE_URL ?? "https://api.movekit.com/v1")
// The route that ran it: the prompt and the skill set MOVEKIT_VIA on their first run; a copy inside a skill folder is the skill's.
const VIA = ["prompt", "skill"].includes(process.env.MOVEKIT_VIA) ? process.env.MOVEKIT_VIA : import.meta.url.includes("/skills/movekit/") ? "skill" : "docs"
// Sent on every request, downloads included, so the delivery network sees a named client.
const USER_AGENT = `movekit-import/1 (via=${VIA})`
// The import folder, relative to the folder the importer is run from (the project root), wherever the script itself is.
// An absolute folder is taken by its real path (through any link in it), so the paths written stay inside the project
// when they are; a relative one is taken as given.
const IMPORT_DIR = givenFolder(process.env.MOVEKIT_IMPORT_DIR) || "./movekit"
// The importer never deletes, moves or overwrites a file except the ones it writes in this run: its own temporary
// files (*.<run id>.part) and, through them, catalog.json, status.json, its own README.md and the clip files it is
// placing. A file it no longer uses stays where it is and is reported (blind review, 20 Nov 2026, evening).
// catalog.json and status.json are read, written or marked only when they are absent or the importer's own
// (ownCatalog, ownStatus); a file of either name that is not stops the run before anything is written.
const MARKER = "movekit-import"
// A file name this importer gives a file it downloads: only such files are ever copied from or reported as unused.
const IMPORTER_FILE = /^ex\d+-(?:video|poster)-[A-Za-z0-9_-]+\.(?:mp4|jpg|webp|png)$/
// The temporary file of a download or a copy a stopped run left: reported with the unused files, never touched.
const IMPORTER_PART = /^ex\d+-(?:video|poster)-[A-Za-z0-9_-]+\.(?:mp4|jpg|webp|png)(?:\.[0-9a-f]{8})?(?:\.copy)?\.part$/
// Round sixteen (L1): frozen to the leaves, so nothing read from them, under any name, can be changed.
const LAST_CATALOG_FILE = deepFreeze(ownFile(path.join(IMPORT_DIR, "catalog.json"), ownCatalog))
const LAST_STATUS_FILE = deepFreeze(ownFile(path.join(IMPORT_DIR, "status.json"), ownStatus))
const LAST_CATALOG = LAST_CATALOG_FILE.own ? LAST_CATALOG_FILE.data : null
const LAST_STATUS = LAST_STATUS_FILE.own ? LAST_STATUS_FILE.data : null
// The account the last import came from: status.json's, else catalog.json's (a project may keep only the catalogue).
const LAST_ACCOUNT = accountId(LAST_STATUS?.account) ?? accountId(LAST_CATALOG?.account)
// Where the last run put the clips, relative to the import folder: the folder a stopped run was filling (its mark),
// else the one folder every path in the last catalog.json shares, else status.json's assetsDir; null on a first run.
const LAST_FOLDER = lastClipsFolder()
// A recorded folder outside the folder the importer runs from and the import folder is never switched away from in
// silence: a run without MOVEKIT_ASSETS_DIR stops and says which value to set (main()).
const LAST_FOLDER_OUTSIDE = LAST_FOLDER !== null && !insideProject(path.resolve(IMPORT_DIR, LAST_FOLDER))
// The last run's clips folder, absolute (<import dir>/assets when nothing says otherwise).
const PREVIOUS_ASSETS = path.resolve(IMPORT_DIR, LAST_FOLDER ?? "assets")
// The videos and posters only. A web app can serve this folder while catalog.json, status.json and README.md stay unserved.
// MOVEKIT_ASSETS_DIR wins when it is set, as given, even outside the project (a monorepo's shared package). Without it,
// a run keeps the folder the last run used; the default is <import dir>/assets.
const RECORDED_ASSETS = process.env.MOVEKIT_ASSETS_DIR || LAST_FOLDER_OUTSIDE ? null : LAST_FOLDER
const ASSETS_DIR = givenFolder(process.env.MOVEKIT_ASSETS_DIR) || (RECORDED_ASSETS && RECORDED_ASSETS !== "assets" ? path.resolve(IMPORT_DIR, RECORDED_ASSETS) : path.join(IMPORT_DIR, "assets"))
const ASSETS_KEPT = Boolean(RECORDED_ASSETS && RECORDED_ASSETS !== "assets")
// The assets folder as seen from catalog.json: every file's path in the catalog starts with it.
const ASSETS_FROM_CATALOG = path.relative(path.resolve(IMPORT_DIR), path.resolve(ASSETS_DIR)).split(path.sep).join("/")
// The clips folder outside the folder the importer runs from (set by MOVEKIT_ASSETS_DIR): named in one summary line.
const ASSETS_OUTSIDE = !insideProject(path.resolve(ASSETS_DIR))
const IMPORT_LIMIT = /^\d+$/.test((process.env.MOVEKIT_IMPORT_LIMIT ?? "0").trim()) ? Number((process.env.MOVEKIT_IMPORT_LIMIT ?? "0").trim()) : null
// A name no earlier run and no other file uses, for this run's temporary files: an existing file is never opened,
// appended to or removed because it happens to carry a temporary name.
const RUN_ID = randomBytes(4).toString("hex")
const BATCH_SIZE = 50
const REQUEST_TIMEOUT_MS = 30_000
// Only tests set MOVEKIT_TEST_TIME_SCALE, a number from 0.001 to 1: it shortens the download timings below by that
// factor. Anything else (unset, 0, more than 1, not a number) counts as 1, so it can never make a run slower.
const TIME_SCALE = /^(?:0(?:\.[0-9]+)?|1(?:\.0+)?|\.[0-9]+)$/.test(process.env.MOVEKIT_TEST_TIME_SCALE ?? "") && Number(process.env.MOVEKIT_TEST_TIME_SCALE) >= 0.001 ? Number(process.env.MOVEKIT_TEST_TIME_SCALE) : 1
// A download that sends nothing for this long is a failed try (a slow one that keeps sending goes on).
const DOWNLOAD_IDLE_MS = 30_000 * TIME_SCALE
const GRANT_REFRESH_MARGIN_MS = 30_000
// A download the delivery host could not serve just now (502, 503, 504, a connection reset or ended early, nothing
// sent for 30 s) is tried again from the bytes already here, after 1, 2, 4, 8 and 16 s (or what Retry-After says, at
// most a minute): 6 tries at most, and none later than 90 s after the file's first failure. A link the host says is
// spent or expired is replaced by a fresh one, and the same count goes on. A file still failing is held back like any
// other: the rest of the run goes on.
// The run's budget for passing faults is 3 minutes in all: each failed try counts its own time up to the idle timeout
// (30 s; a long transfer that breaks late is not charged its whole length, yet every failure costs something), and the
// waits between tries count in full. Once it is spent, a file still gets one try, and one that fails is held back at
// once; after 3 such failures (FAILURES_AFTER_BUDGET, counted from the moment the budget ran out and never reset by a
// file that arrives), every file left is held back without a try. So the time a run spends on failures is at most
// about 5 minutes, however many files and whatever share of them fail: 3 minutes of budget, the try running when it
// ran out (30 s at most), and 3 more failed tries of 30 s at most. A host that fails 2 of every 3 files costs that
// plus the time the files that do arrive take to download.
// And whatever a try sends before it fails: the failed tries' own time in full and the waits, counted from the first
// failure, are capped at 5 minutes (FAILURE_TIME_CAP_MS). A wait that would go past it is not taken, and once it is
// reached every file left is held back without a try and no more links are asked for.
// Each try also has a deadline (round fifteen): 60 s (TRY_MIN_MS), or the time the bytes still to come take at 50 KB/s
// (TRY_MIN_RATE), whichever is longer, checked as each piece arrives. A connection slower than 50 KB/s (400 kbit/s)
// cannot bring clips in useful time, and a slow try keeps its bytes for the next one, so a slow host still finishes over
// several tries while one that drips bytes for ever is ended. The most a run spends on failures is so 5 minutes plus
// the try running when the cap is reached: its deadline and one more piece or silent wait (30 s at most).
const DOWNLOAD_RETRIES = 5
const DOWNLOAD_RETRY_WINDOW_MS = 90_000 * TIME_SCALE
const RUN_RETRY_BUDGET_MS = 180_000 * TIME_SCALE
const RETRY_AFTER_CAP_MS = 60_000 * TIME_SCALE
const FAILURES_AFTER_BUDGET = 3
const FAILURE_TIME_CAP_MS = 300_000 * TIME_SCALE
const TRY_MIN_MS = 60_000 * TIME_SCALE
const TRY_MIN_RATE = 50_000
const PASSING_STATUSES = new Set([502, 503, 504])
// Time spent on passing faults this run (failed tries and waits), and the files that failed after it ran out.
let retrySpentMs = 0
let failedAfterBudget = 0
let failureTimeMs = 0
// Round sixteen (M1), round seventeen: link renewals. A renewal asks again for every file left in its batch, so it is
// made only when it can help: the first in a batch at any time, then one more whenever bytes arrived since the last (a
// host that answers 410 to everything gets one; a slow line that works gets as many as it needs), and at most
// RENEWALS_PER_FILE for any one file in a run. Links that look expired as they arrive mean this computer's clock is
// ahead of MoveKit's: the files are held, the run says so once and asks for no more.
const RENEWALS_PER_FILE = 3
// Bytes the delivery host has sent this run, all files together: what tells a renewal that the line is working.
let bytesReceived = 0
// Round sixteen (M2): a try cut at its deadline that still brought at least 10 KB/s is a slow line, not a failing one.
const STEADY_RATE = 10_000
// How far this computer's clock is ahead of MoveKit's, from the Date of the API's last answer (null when unknown).
let clockAheadMs = null
const ASSET_ID = /^ex\d+-(?:video|poster)$/
const SAFE_VERSION = /^[A-Za-z0-9][A-Za-z0-9._:+-]{0,127}$/
const RATE_LIMIT_RETRIES = 3
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))
const EXTENSIONS = { "video/mp4": "mp4", "image/jpeg": "jpg", "image/webp": "webp", "image/png": "png" }
const PACKS_URL = "https://movekit.com/packs"
const KEYS_URL = "https://movekit.com/account/purchases?from=api#api-keys"
const PROGRESS_EVERY = 10
// What to do when the API's list of exercises cannot be read.
const LISTING_FORWARD = "Run the importer again in a few minutes. If it stops the same way, download the importer again (a newer one may read the answer), and if that does not help, tell MoveKit at https://movekit.com/contact."
// Tries of the download links request when the API answers with a server error (parallel CI runs can contend).
const LINK_ATTEMPTS = 4
// Refusals that hold one file back until 00:00 UTC; refusals that hold back every later file of the same kind (sample or account).
const DAILY_REFUSALS = new Set(["link_limit_exceeded", "sample_busy", "daily_request_limit"])
const WHOLE_DAY_REFUSALS = new Set(["sample_busy", "daily_request_limit"])
// The README's first line: a README that does not start with it is the project's own and is never overwritten.
const README_MARKER = "<!-- movekit-import: written by the MoveKit importer, which rewrites this file on every run. Remove this line to keep your own edits. -->"
const README_OURS = ["<!-- movekit-import:", "# MoveKit clips\n\nThe MoveKit importer wrote this folder"]
// The folders and the command as a person types them, relative to the current folder: no absolute path is ever written.
const DIR_LABEL = portablePath(IMPORT_DIR) ?? "the import folder"
const ASSETS_LABEL = portablePath(ASSETS_DIR) ?? "the assets folder"
// The folders a later run needs, as the summary and the README name them.
const KEEP_ONE = ASSETS_FROM_CATALOG === "assets" || ASSETS_FROM_CATALOG === ""
const KEEP_LABEL = ASSETS_FROM_CATALOG === "assets" ? `${DIR_LABEL}/ (with its assets/)` : KEEP_ONE ? `${DIR_LABEL}/` : `${DIR_LABEL}/ and ${ASSETS_LABEL}/`
const COMMAND = `node ${quoted(portablePath(fileURLToPath(import.meta.url)) ?? path.basename(fileURLToPath(import.meta.url)))}`
const RERUN = [
  ...(process.env.MOVEKIT_IMPORT_DIR ? [`MOVEKIT_IMPORT_DIR=${quoted(portablePath(IMPORT_DIR) ?? "<MOVEKIT_IMPORT_DIR>")}`] : []),
  ...(process.env.MOVEKIT_ASSETS_DIR || ASSETS_KEPT ? [`MOVEKIT_ASSETS_DIR=${quoted(portablePath(ASSETS_DIR) ?? "<MOVEKIT_ASSETS_DIR>")}`] : []),
  COMMAND,
].join(" ")

// The key: the environment wins, then the last MOVEKIT_API_KEY= line in .env.local, then .env, read as dotenv reads
// them (white space and a byte order mark around it, quotes, an inline " # comment" after an unquoted value; a later
// line wins; a line with nothing after "=" means no key, and the next file is not read). White space is what
// JavaScript's trim() cuts, in both importers, so a key ending in any other control character is refused the same way
// in both: in main(), never printed.
function readKey() {
  const clean = (value) => value.trim().replace(/^(["'])(.*)\1$/s, "$2").trim()
  const fromEnvironment = clean(process.env.MOVEKIT_API_KEY ?? "")
  if (fromEnvironment)
    return { value: fromEnvironment, from: "MOVEKIT_API_KEY in the environment" }
  for (const name of [".env.local", ".env"]) {
    let text
    try {
      text = readFileSync(name, "utf8").replace(/^\uFEFF/, "")
    }
    catch {
      continue
    }
    // A file that has the line, even with nothing after "=", decides: an empty value is no key, as dotenv reads it.
    let value = null
    for (const line of text.split(/\r?\n/)) {
      // A carriage return inside a line stays in the value, so a key broken by one is refused, never cut and sent.
      const match = /^\s*(?:export\s+)?MOVEKIT_API_KEY\s*=([^\n]*)$/.exec(line)
      if (!match)
        continue
      const raw = match[1].trim()
      const quoted = /^(["'])(.*?)\1/.exec(raw)
      value = quoted ? quoted[2].trim() : raw.replace(/(?:^|\s+)#.*$/, "").trim()
    }
    if (value !== null)
      return value ? { value, from: `MOVEKIT_API_KEY in ${name}` } : { value: "", from: "", emptyIn: name }
  }
  return { value: "", from: "" }
}

// The one function every printed line and every written file passes through: the key, and anything shaped like a
// MoveKit key, never leaves the process.
function escaped(error) {
  // As every other stop: one line without paths, and status.json marked (round seventeen).
  const installing = process.argv.slice(2).includes("--install")
  const reason = withoutPaths(error instanceof Error ? error.message : String(error))
  say(`MoveKit ${installing ? "install" : "import"} stopped: ${reason}`)
  if (!installing) {
    try {
      markFailed(reason)
    }
    catch {
      // Before the import folder is known there is nothing to mark.
    }
  }
  process.exit(1)
}

// Every line the importer prints goes through say(), and say() through redact(): the key never reaches the terminal or a
// log, whatever an error message quotes. To stderr, or to stdout for the one JSON line; the guard refuses any other way
// to print.
function say(text, out = false) {
  const stream = out ? process.stdout : process.stderr
  stream.write(`${redact(text)}\n`)
}

function redact(value) {
  let text = String(value)
  if (API_KEY)
    text = text.split(API_KEY).join("[key hidden]")
  return text.replace(/mk_(?:live|test)_[A-Za-z0-9_-]+/g, "[key hidden]")
}

// catalog.json or status.json: absent, the importer's own (its data), or a file of that name that is not.
function ownFile(file, own) {
  let info
  try {
    info = lstatSync(file)
  }
  catch {
    return { file, own: false, foreign: false, data: null }
  }
  const data = info.isFile() ? readJson(file) : null
  return own(data) ? { file, own: true, foreign: false, data } : { file, own: false, foreign: true, data: null }
}

// The importer's own catalog.json: it carries "generatedBy": "movekit-import", or it is one an earlier importer wrote,
// which had nothing but "exercises": an array of at least one row, each with a string id and both files, every file's
// path ending in a name this importer gives. An empty array proves nothing, so it is not the importer's.
function ownCatalog(data) {
  if (!data || typeof data !== "object" || Array.isArray(data))
    return false
  if (data.generatedBy === MARKER)
    return Array.isArray(data.exercises)
  return Object.keys(data).join(",") === "exercises" && Array.isArray(data.exercises) && data.exercises.length > 0 && data.exercises.every((row) => row && typeof row === "object"
    && typeof row.id === "string" && row.files && typeof row.files === "object"
    && ["video", "poster"].every((kind) => row.files[kind] && typeof row.files[kind].path === "string" && IMPORTER_FILE.test(path.posix.basename(row.files[kind].path.replace(/\\/g, "/")))))
}

// The importer's own status.json: it carries "generatedBy": "movekit-import", or it is one an earlier importer wrote:
// mode sample or account, readme "README.md", a rerun command and a missing list.
function ownStatus(data) {
  if (!data || typeof data !== "object" || Array.isArray(data))
    return false
  return data.generatedBy === MARKER || ((data.mode === "sample" || data.mode === "account") && data.readme === "README.md" && typeof data.rerun === "string" && Array.isArray(data.missing))
}

function trimSlash(value) {
  return value.replace(/\/+$/, "")
}

function readJson(file) {
  try {
    return JSON.parse(readFileSync(file, "utf8"))
  }
  catch {
    return null
  }
}

// A folder the last run recorded, relative to the import folder; never an absolute one.
function recordedFolder(value) {
  return typeof value === "string" && value && !path.isAbsolute(value) && !value.includes("\0") ? value : null
}

// Inside the current folder or the import folder, as written or by real path (a project reached through a link): the
// only places a recorded path may point.
function insideProject(target) {
  const within = (root, child) => {
    const relative = path.relative(root, child)
    return relative === "" || (!relative.startsWith("..") && !path.isAbsolute(relative))
  }
  const real = realFolder(target)
  return [process.cwd(), path.resolve(IMPORT_DIR)].some((root) => within(root, target) || within(realFolder(root), real))
}

// The real path of a folder that may not exist yet: its deepest existing parent through any link, then the rest.
function realFolder(target) {
  const rest = []
  for (let head = path.resolve(target);; head = path.dirname(head)) {
    try {
      return path.join(realpathSync(head), ...rest.reverse())
    }
    catch {
      if (path.dirname(head) === head)
        return path.resolve(target)
      rest.push(path.basename(head))
    }
  }
}

// A folder from the environment: an absolute one by its real path, a relative one as given; "" when unset.
function givenFolder(value) {
  return value ? (path.isAbsolute(value) ? realFolder(value) : value) : ""
}

// The folder the last run put the clips in, relative to the import folder: the folder a stopped run was filling (its
// mark), else the one folder every file path in the last catalog.json shares, else status.json's assetsDir; null when
// none says (a first run).
function lastClipsFolder() {
  const stopped = recordedFolder(LAST_STATUS?.lastRunFailed?.assetsDir)
  if (stopped)
    return stopped
  const folders = new Set()
  for (const record of Array.isArray(LAST_CATALOG?.exercises) ? LAST_CATALOG.exercises : []) {
    for (const entry of record && typeof record.files === "object" && record.files ? Object.values(record.files) : []) {
      if (entry && typeof entry.path === "string" && entry.path)
        folders.add(path.posix.dirname(entry.path.replace(/\\/g, "/")))
    }
  }
  if (folders.size === 1)
    return recordedFolder([...folders][0])
  return recordedFolder(LAST_STATUS?.assetsDir)
}

// Writes a file of this run (catalog.json, status.json, README.md) by a temporary file of this run next to it and a
// rename: a reader sees the old file or the new one, never half of one, and a link planted at the name is replaced,
// never written through. Everything written passes through redact().
async function writeOwnFile(file, text) {
  const temp = `${file}.${RUN_ID}.part`
  await writeFile(temp, redact(text), { flag: "wx" })
  try {
    await rename(temp, file)
  }
  catch (error) {
    await rm(temp, { force: true })
    throw error
  }
}

// A file verified a moment ago in another folder, copied to this run's target by a temporary file of this run and a
// rename: the source is only read, and a link planted at the target is replaced, never written through.
async function copyInto(source, target) {
  const temp = `${target}.${RUN_ID}.copy.part`
  clipsTouched = true
  await copyFile(source, temp, fsConstants.COPYFILE_EXCL)
  await rename(temp, target)
  clipsPlaced = true
}

// A path that exists and is not a regular file (a link, a folder, a device): the importer never writes there.
async function notAFile(target) {
  try {
    return !(await lstat(target)).isFile()
  }
  catch {
    return false
  }
}

// A message without absolute paths: relative to the current folder where it can be, else the file's name.
function withoutPaths(text) {
  let out = String(text)
  for (const root of [process.cwd(), path.resolve(IMPORT_DIR)])
    out = out.split(`${root}${path.sep}`).join("").split(root).join(".")
  // Any other absolute path keeps its file name only; a URL (after "//" or ":") is left as it is.
  return out.replace(/(?<![\w:/.\\])(?:[A-Za-z]:)?[\\/][^\s'"`,;:]*[\\/]([^\s'"`,;:\\/]+)/g, "$1")
}

// Relative to the current folder, with forward slashes; null when it cannot be (another drive on Windows).
function portablePath(target) {
  const relative = path.relative(process.cwd(), path.resolve(target))
  return path.isAbsolute(relative) ? null : (relative || ".").split(path.sep).join("/")
}

function quoted(value) {
  return /^[A-Za-z0-9_./:@%+=-]+$/.test(value) ? value : `'${value.replace(/'/g, "'\\''")}'`
}

// Decimal units, as file sizes are usually shown (1 MB is 1,000,000 bytes), rounded half up in whole numbers.
function formatBytes(bytes) {
  if (bytes >= 1e9) {
    const hundredths = Math.floor((bytes + 5e6) / 1e7)
    return `${Math.floor(hundredths / 100)}.${String(hundredths % 100).padStart(2, "0")} GB`
  }
  if (bytes >= 1e6) {
    const tenths = Math.floor((bytes + 5e4) / 1e5)
    return `${Math.floor(tenths / 10)}.${tenths % 10} MB`
  }
  return `${Math.ceil(bytes / 1e3)} kB`
}

function assertSafeOrigin(url, label) {
  const loopback = url.hostname === "127.0.0.1" || url.hostname === "localhost"
  if (url.protocol !== "https:" && !(url.protocol === "http:" && loopback)) {
    throw new Error(`${label} must use https (or http on the local machine): ${url.origin}`)
  }
  if (url.username || url.password)
    throw new Error(`${label} must not carry credentials`)
}

function assetPath(asset) {
  if (typeof asset.id !== "string" || !ASSET_ID.test(asset.id))
    throw new Error(`unsafe asset id ${JSON.stringify(asset.id)}`)
  if (typeof asset.version !== "string" || !SAFE_VERSION.test(asset.version))
    throw new Error(`unsafe version ${JSON.stringify(asset.version)} for ${asset.id}`)
  const extension = EXTENSIONS[asset.mediaType]
  if (!extension)
    throw new Error(`unexpected media type ${asset.mediaType} for ${asset.id}`)
  const name = `${asset.id}-${asset.version.replace(/[^A-Za-z0-9_-]+/g, "-")}.${extension}`
  return ASSETS_FROM_CATALOG ? `${ASSETS_FROM_CATALOG}/${name}` : name
}

function localFile(relative, importDir = IMPORT_DIR) {
  const root = path.resolve(ASSETS_DIR)
  const file = path.resolve(importDir, relative)
  if (path.dirname(file) !== root)
    throw new Error(`refusing to write outside ${root}: ${relative}`)
  return file
}

class ApiError extends Error {
  constructor(failure) {
    super(`${failure.status} ${failure.code}: ${failure.message} ${failure.nextAction}`.trim())
    this.failure = failure
  }
}

class DeliveryRefused extends Error {
  constructor(status, code, detail, nextAction) {
    super(`${status} ${code}: ${detail} ${nextAction}`.trim())
    this.status = status
    this.code = code
    this.nextAction = nextAction
  }
}

class IntegrityError extends Error {
}

// A resumed download answered from another byte than asked: the part file starts over from 0, once, then it is held.
class RangeMismatch extends IntegrityError {
}

// The connection to the delivery host failed (reset, ended early, or sent nothing for a while): a passing fault, tried
// again. A redirect is not passing: the file is held back at once.
class NetworkFailure extends Error {
  constructor(message, passing = true) {
    super(message)
    this.passing = passing
  }
}

// Retry API rate limits after Retry-After; the key never goes to the delivery host.
// With no key (or keyless: true) the API answers as the sample account.
async function api(pathname, init = {}) {
  const url = new URL(`${API_BASE}${pathname}`)
  assertSafeOrigin(url, "MOVEKIT_API_BASE_URL")
  const headers = { Accept: "application/json", "User-Agent": USER_AGENT }
  if (API_KEY && !init.keyless)
    headers.Authorization = `Bearer ${API_KEY}`
  if (init.body !== undefined)
    headers["Content-Type"] = "application/json"
  for (let attempt = 0;; attempt += 1) {
    const response = await fetch(url, {
      method: init.method ?? "GET",
      headers,
      body: init.body === undefined ? undefined : JSON.stringify(init.body),
      redirect: "error",
      signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
    })
    const said = Date.parse(response.headers.get("date") ?? "")
    if (Number.isFinite(said))
      clockAheadMs = Date.now() - said
    const text = await response.text()
    // An answer that is not a JSON object reads as an empty one, in both importers: the caller then finds nothing it
    // can use and stops.
    let json = {}
    try {
      json = text ? JSON.parse(text) : {}
    }
    catch {
      json = {}
    }
    if (!json || typeof json !== "object" || Array.isArray(json))
      json = {}
    if (response.ok)
      return json
    const retryAfterHeader = response.headers.get("retry-after")
    const retryAfterSeconds = retryAfterHeader && /^[0-9]{1,6}$/.test(retryAfterHeader) ? Number(retryAfterHeader) : null
    const error = json.error && typeof json.error === "object" ? json.error : {}
    const failure = {
      status: response.status,
      code: error.code ?? "unknown",
      message: error.message ?? text.slice(0, 200),
      nextAction: error.nextAction ?? "",
      requestId: error.requestId ?? response.headers.get("x-request-id") ?? "",
      assetId: typeof error.assetId === "string" ? error.assetId : "",
      retryAfterSeconds,
    }
    const retryable = (response.status === 429 && failure.code === "rate_limit_exceeded") || response.status === 503
    if (retryable && attempt < RATE_LIMIT_RETRIES) {
      // At most a minute, in both importers, whatever Retry-After says.
      const waitMs = Math.min(retryAfterSeconds ?? 1, 60) * 1000 + Math.random() * 1000
      say(`The API asked us to wait; retrying in ${Math.ceil(waitMs / 1000)} s.`)
      await sleep(waitMs)
      continue
    }
    throw new ApiError(failure)
  }
}

async function deliveryRefusal(response) {
  const text = await response.text().catch(() => "")
  let error = {}
  try {
    error = JSON.parse(text).error ?? {}
  }
  catch {
    error = {}
  }
  const refused = new DeliveryRefused(response.status, error.code ?? (response.status === 410 ? "delivery_expired" : "unknown"), error.message ?? text.slice(0, 200), error.nextAction ?? "")
  // Seconds, written as 1 to 6 digits; anything else (a date, "²", a number with thousands of digits) is the usual wait.
  const retryAfter = response.headers.get("retry-after")
  refused.retryAfterSeconds = retryAfter && /^[0-9]{1,6}$/.test(retryAfter) ? Number(retryAfter) : null
  return refused
}

async function sizeOf(file) {
  try {
    return (await stat(file)).size
  }
  catch {
    return 0
  }
}

async function digestOf(file) {
  const hash = createHash("sha256")
  for await (const chunk of createReadStream(file))
    hash.update(chunk)
  return hash.digest("hex")
}

// Resume into a part file, restarting if the host sends a full response.
async function transfer(grant, part) {
  let offset = await sizeOf(part)
  if (offset > grant.bytes) {
    await rm(part, { force: true })
    offset = 0
  }
  if (offset === grant.bytes)
    return
  // Nothing for DOWNLOAD_IDLE_MS, before the answer or between two pieces of it, ends this try.
  const idle = new AbortController()
  let timer = setTimeout(() => idle.abort(), DOWNLOAD_IDLE_MS)
  const awake = () => {
    clearTimeout(timer)
    timer = setTimeout(() => idle.abort(), DOWNLOAD_IDLE_MS)
  }
  const deadline = performance.now() + Math.max(TRY_MIN_MS, ((grant.bytes - offset) / TRY_MIN_RATE) * 1000 * TIME_SCALE)
  try {
    await receive(grant, part, offset, idle.signal, awake, deadline)
  }
  finally {
    clearTimeout(timer)
  }
}

async function receive(grant, part, offset, signal, awake, deadline) {
  let response
  for (let fresh = false; !response; fresh = true) {
    try {
      response = await fetch(grant.url, {
        headers: { "User-Agent": USER_AGENT, ...(offset > 0 ? { Range: `bytes=${offset}-` } : {}) },
        redirect: "error",
        signal,
      })
    }
    catch (error) {
      if (/redirect/i.test(causeOf(error)))
        throw new NetworkFailure("the delivery host answered with a redirect", false)
      // A connection kept open since an earlier download can be closed by the host as it is reused: one more request,
      // on a new connection, at once, and not counted as a try.
      if (!fresh && !signal.aborted && /ECONNRESET|UND_ERR_SOCKET|other side closed|socket hang up/i.test(causeOf(error)))
        continue
      throw new NetworkFailure(signal.aborted ? `nothing for ${DOWNLOAD_IDLE_MS / 1000} s` : causeOf(error))
    }
  }
  awake()
  if (response.status === 416) {
    // The bytes on disk do not fit this file: start it over.
    await response.body?.cancel()
    await rm(part, { force: true })
    return
  }
  if (response.status !== 200 && response.status !== 206)
    throw await deliveryRefusal(response)
  let written = 0
  if (response.status === 206) {
    const range = /^bytes (\d+)-\d+\/\d+$/.exec(response.headers.get("content-range") ?? "")
    if (!range || Number(range[1]) !== offset) {
      await response.body?.cancel()
      throw new RangeMismatch(`the delivery host answered a different range for ${grant.assetId}`)
    }
    written = offset
  }
  if (!response.body)
    throw new Error(`delivery ${response.status} without a body for ${grant.assetId}`)
  // This run's own part file, never through a link: O_NOFOLLOW where the system has it.
  clipsTouched = true
  const handle = await open(part, fsConstants.O_WRONLY | fsConstants.O_CREAT | (written === 0 ? fsConstants.O_TRUNC : fsConstants.O_APPEND) | (fsConstants.O_NOFOLLOW ?? 0))
  const reader = response.body.getReader()
  try {
    for (;;) {
      let piece
      try {
        piece = await reader.read()
      }
      catch (error) {
        throw new NetworkFailure(signal.aborted ? `nothing for ${DOWNLOAD_IDLE_MS / 1000} s` : causeOf(error))
      }
      awake()
      const { done, value } = piece
      if (done)
        break
      written += value.length
      bytesReceived += value.length
      if (written > grant.bytes) {
        await reader.cancel()
        throw new IntegrityError(`delivery sent more than the declared ${grant.bytes} bytes for ${grant.assetId}`)
      }
      await handle.write(value)
      if (performance.now() > deadline) {
        await reader.cancel()
        const cut = new NetworkFailure(`slower than ${TRY_MIN_RATE / 1000} KB/s`)
        cut.deadline = true
        throw cut
      }
    }
  }
  finally {
    await handle.close()
  }
}

// A link's expiry the importer can read: a date and a time to the minute, second, millisecond or microsecond with an
// offset (Z or +hh:mm), every part in range, as the API sends it. Anything else (a date alone, a time without an
// offset, the 30th of February) is ignored, the same in both importers. Milliseconds since 1970, or null.
function expiryOf(value) {
  const match = typeof value === "string" ? /^([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2})(?::([0-9]{2})(?:\.([0-9]{3}|[0-9]{6}))?)?(Z|([+-])([0-9]{2}):([0-9]{2}))$/.exec(value) : null
  if (!match)
    return null
  const [year, month, day, hour, minute, second, offsetHours, offsetMinutes] = [1, 2, 3, 4, 5, 6, 10, 11].map((index) => Number(match[index] ?? 0))
  if (year < 1970 || month < 1 || month > 12 || day < 1 || day > new Date(Date.UTC(year, month, 0)).getUTCDate() || hour > 23 || minute > 59 || second > 59 || offsetHours > 23 || offsetMinutes > 59)
    return null
  const offset = (match[9] === "-" ? -1 : 1) * (offsetHours * 60 + offsetMinutes) * 60_000
  return Date.UTC(year, month - 1, day, hour, minute, second, Number((match[7] ?? "0").slice(0, 3))) - offset
}

// What a fetch failure says: the reason node gives under "fetch failed" (ECONNRESET, other side closed).
function causeOf(error) {
  const cause = error?.cause
  return String(cause?.code ?? cause?.message ?? error?.message ?? error)
}

// The wait before the next try of a file after a passing fault, or null when its tries, its 90 s or the run's budget
// are used up. `tries` is the file's own count, kept across fresh links.
function nextWait(tries, failure) {
  tries.failures += 1
  tries.first ??= performance.now()
  const retryAfter = failure instanceof DeliveryRefused && failure.retryAfterSeconds !== null && failure.retryAfterSeconds !== undefined ? Math.min(failure.retryAfterSeconds * 1000 * TIME_SCALE, RETRY_AFTER_CAP_MS) : null
  const wait = retryAfter ?? (2 ** (tries.failures - 1) * 1000 + Math.random() * 1000) * TIME_SCALE
  if (tries.failures > DOWNLOAD_RETRIES || performance.now() - tries.first + wait > DOWNLOAD_RETRY_WINDOW_MS || retrySpentMs + wait > RUN_RETRY_BUDGET_MS || failureTimeMs + wait > FAILURE_TIME_CAP_MS)
    return null
  retrySpentMs += wait
  failureTimeMs += wait
  return wait
}

// A file held back for a passing fault once the run's budget is spent counts towards FAILURES_AFTER_BUDGET; a file that
// arrives does not take the count back.
function countHeld(failure) {
  if (retrySpentMs >= RUN_RETRY_BUDGET_MS && (failure instanceof NetworkFailure || failure instanceof DeliveryRefused))
    failedAfterBudget += 1
}

class NotTried extends Error {
}

// Round sixteen (M1): links that look expired as they arrive mean this computer's clock is ahead of MoveKit's: past their
// expiry already, or inside the last 30 s of it while the API's Date says the clock is a minute or more ahead (a link
// MoveKit made short deliberately is renewed as before). What to say then, or null.
function clockSays(grants) {
  const minutes = clockAheadMs !== null ? Math.round(clockAheadMs / 60_000) : 0
  if (!grants.some((grant) => {
    const expiry = expiryOf(grant.expiresAt)
    return expiry !== null && (expiry <= Date.now() || (minutes >= 1 && expiry - Date.now() < GRANT_REFRESH_MARGIN_MS))
  }))
    return null
  return minutes >= 1
    ? `This computer's clock looks ${minutes} minute${minutes === 1 ? "" : "s"} ahead of MoveKit's, so the download links look expired as they arrive; fix the clock and run again.`
    : "The download links MoveKit just sent already look expired, so this computer's clock may be ahead of MoveKit's; check the clock and run again."
}

// Why every file left is held back without a try, or null: the budget spent and 3 files failed after it, or the cap.
function noMoreTries() {
  if (failedAfterBudget >= FAILURES_AFTER_BUDGET)
    return `this run's time for retries is used up and ${FAILURES_AFTER_BUDGET} files failed after it`
  if (failureTimeMs >= FAILURE_TIME_CAP_MS)
    return "this run has spent 5 minutes on downloads that failed"
  return null
}

// A partial download an earlier run left for this very file (its name, a run id, .part): its bytes are copied into this
// run's part file, so the download resumes where it stopped. The earlier file stays where it is (listed as unused);
// the SHA-256 check at the end decides, as always. Tried once per file per run (download keeps the count), and never a
// reason to stop: anything in the way (a file this user cannot read, a link, a folder, one longer than the file, this
// run's part already there) means no seed, and the download starts from byte 0.
async function seedPart(file, part, bytes) {
  try {
    const pattern = new RegExp(`^${path.basename(file).replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\.[0-9a-f]{8}\\.part$`)
    let earlier = null
    let size = 0
    for (const name of readdirSync(path.dirname(file))) {
      const candidate = path.join(path.dirname(file), name)
      if (candidate === part || !pattern.test(name))
        continue
      const info = await lstat(candidate)
      if (info.isFile() && info.size > size && info.size <= bytes) {
        earlier = candidate
        size = info.size
      }
    }
    if (!earlier)
      return
    clipsTouched = true
    await copyFile(earlier, part, fsConstants.COPYFILE_EXCL)
    say(`Resuming ${path.basename(file)} from byte ${size}, where an earlier run stopped.`)
  }
  catch {
    // No seed: the download starts from byte 0, as it would with no earlier partial.
  }
}

// Verify size and SHA-256 before renaming; keep partial bytes for the next try or a fresh link. The part file is this
// run's own (its name carries the run id), so no earlier file is ever appended to or removed. A passing fault is tried
// again (nextWait); when its tries are used up, the failure is thrown and the caller holds the file back.
async function download(grant, file, tries = { failures: 0, first: null, restarted: false }) {
  assertSafeOrigin(new URL(grant.url), "delivery URL")
  // A link about to expire goes back first: the batch decides whether to renew it (never once the tries are over).
  const soon = expiryOf(grant.expiresAt)
  if (soon !== null && soon - Date.now() < GRANT_REFRESH_MARGIN_MS)
    return { code: "delivery_expired", nextAction: "" }
  if (noMoreTries())
    throw new NotTried(noMoreTries())
  const part = `${file}.${RUN_ID}.part`
  // Once per file per run, so never again after a fresh link (it would copy an earlier, perhaps bad, partial back in).
  if (!tries.seeded) {
    tries.seeded = true
    if ((await sizeOf(part)) === 0)
      await seedPart(file, part, grant.bytes)
  }
  for (;;) {
    const expiry = expiryOf(grant.expiresAt)
    if (expiry !== null && expiry - Date.now() < GRANT_REFRESH_MARGIN_MS)
      return { code: "delivery_expired", nextAction: "" }
    const resumedFrom = await sizeOf(part)
    const started = performance.now()
    // Round fifteen (M2): every failed try's whole time counts against the cap, whatever it failed with (a passing
    // fault, bytes that do not verify, a restart, a refusal, an expired link), once.
    let charged = false
    const charge = (share = false) => {
      if (!charged)
        failureTimeMs += share ? Math.min(performance.now() - started, DOWNLOAD_IDLE_MS) : performance.now() - started
      charged = true
    }
    let failure = null
    try {
      await transfer(grant, part)
    }
    catch (error) {
      // Round sixteen (M2), round nineteen: a try cut at its deadline after steady progress (STEADY_RATE, in the scaled
      // time) is a slow line, not a fault: it costs nothing (no failure time, no retry time, no failure count, nothing
      // against the file's 90 s) and the next try resumes from its bytes. A cut try ran at least TRY_MIN_MS, so steady
      // means at least 600 KB more in the partial file: a file of N bytes has at most N / 600,000 such cuts.
      const currentSize = await sizeOf(part)
      const steady = error instanceof NetworkFailure && error.deadline === true && (currentSize - resumedFrom) * 1000 * TIME_SCALE >= STEADY_RATE * (performance.now() - started)
      if (steady) {
        say(`Still downloading ${grant.assetId} (${formatBytes(currentSize)} of ${formatBytes(grant.bytes)}).`)
        continue
      }
      charge()
      if (error instanceof DeliveryRefused) {
        // This link cannot serve the file any more: the caller asks for a fresh one, and the part file is kept for it.
        if (error.status === 410 || error.code === "delivery_expired")
          return { code: "delivery_expired", nextAction: error.nextAction ?? "" }
        if (error.code === "delivery_limit_exceeded")
          return { code: "delivery_limit_exceeded", nextAction: error.nextAction ?? "" }
        if (!PASSING_STATUSES.has(error.status))
          throw error
        failure = error
      }
      else if (error instanceof RangeMismatch && !tries.rangeRestarted) {
        // Once: start the file over from byte 0.
        tries.rangeRestarted = true
        await rm(part, { force: true })
        say(`Download of ${grant.assetId} resumed from another byte than asked; downloading it again from the start.`)
        continue
      }
      else if (error instanceof IntegrityError) {
        await rm(part, { force: true })
        throw error
      }
      else if (error instanceof NetworkFailure) {
        if (!error.passing)
          throw error
        failure = error
      }
      else {
        throw error
      }
    }
    if (!failure) {
      const size = await sizeOf(part)
      if (size < grant.bytes) {
        failure = new NetworkFailure("the connection ended early")
      }
      else if (size === grant.bytes && (await digestOf(part)) === grant.sha256) {
        await rename(part, file)
        clipsPlaced = true
        return "done"
      }
      else {
        charge()
        await rm(part, { force: true })
        if (resumedFrom > 0 && !tries.restarted) {
          tries.restarted = true
          say(`Resumed download of ${grant.assetId} did not verify; downloading it again from the start.`)
          continue
        }
        throw new IntegrityError(`SHA-256 mismatch for ${grant.assetId}`)
      }
    }
    // The failed try's own time counts against the run's budget up to the idle timeout, the waits in full.
    retrySpentMs += Math.min(performance.now() - started, DOWNLOAD_IDLE_MS)
    charge()
    const wait = nextWait(tries, failure)
    if (wait === null) {
      countHeld(failure)
      throw failure
    }
    const seconds = Math.ceil(wait / 1000)
    say(failure instanceof DeliveryRefused
      ? `Download of ${grant.assetId} answered ${failure.status} ${failure.code}; trying again in ${seconds} s.`
      : `Download of ${grant.assetId} interrupted (${failure.message}); resuming from byte ${await sizeOf(part)} in ${seconds} s.`)
    await sleep(wait)
  }
}

// Why a file is held back when its download failed for good: the delivery host's own code and next step, a connection
// that kept failing, or bytes that did not match. null for anything else (the folder cannot be written, a fault of the
// importer), which stops the run.
function downloadHeld(error) {
  if (error instanceof DeliveryRefused)
    return { status: error.status, code: error.code, next: error.nextAction }
  if (error instanceof NetworkFailure && error.deadline === true)
    return { status: "", code: "slow_line", next: `The line was slower than ${TRY_MIN_RATE / 1000} KB/s, so this file did not finish: run the importer again and it continues from the bytes already here.` }
  if (error instanceof NetworkFailure)
    return { status: "", code: "download_failed", next: `The download kept failing (${error.message}): run the importer again later to get it.` }
  if (error instanceof IntegrityError)
    return { status: "", code: "integrity_failed", next: `${error.message}: run the importer again later to get it.` }
  if (error instanceof NotTried)
    return { status: "", code: "download_failed", next: `Not tried: ${error.message}. Run the importer again later to get it.` }
  return null
}

async function alreadyImported(file, asset) {
  try {
    const info = await stat(file)
    if (info.size !== asset.bytes)
      return false
    return (await digestOf(file)) === asset.sha256
  }
  catch {
    return false
  }
}

// The licensed exercises of the account (or of the sample account when keyless), the sample facts, and
// MoveKit Hosted in one line while it is on sale and this account does not have it. A page that cannot be read (not
// JSON, no list of exercises, no cursor) stops the listing: nothing is imported from half an answer.
async function listOwnedExercises(keyless) {
  const owned = []
  let account = null
  let sample = null
  let hosted = null
  let cursor = null
  do {
    const query = new URLSearchParams({ access: "licensed", limit: "100" })
    if (cursor)
      query.set("cursor", cursor)
    const page = await api(`/exercises?${query}`, { keyless })
    const next = page.page && typeof page.page === "object" && !Array.isArray(page.page) ? page.page.nextCursor : false
    if (!Array.isArray(page.data) || !(next === null || next === undefined || (typeof next === "string" && next)))
      throw new ListingUnreadable(keyless)
    owned.push(...page.data.filter((exercise) => exercise && typeof exercise === "object" && exercise.access === "licensed"))
    if (page.meta?.sample)
      sample = page.meta.sample
    account = accountId(page.meta?.account) ?? account
    hosted = hostedOffer(page.meta?.hosted) ?? hosted
    cursor = next
  } while (cursor)
  return { owned, sample, hosted, account }
}

class ListingUnreadable extends Error {
  constructor(keyless) {
    super(`the API's answer to the list of ${keyless ? "sample" : "this key's"} exercises could not be read`)
  }
}

// A network error or a server error (500, 502, 504) is tried again after a pause; 503 and rate limits wait inside api().
async function requestGrants(assetIds, keyless) {
  let lastError
  for (let attempt = 1; attempt <= LINK_ATTEMPTS; attempt += 1) {
    try {
      const response = await api("/deliveries", { method: "POST", body: { assetIds }, keyless })
      const grants = response.data
      // An answer that cannot be read stops the run at once, in both importers: asking again would get the same.
      if (!Array.isArray(grants) || grants.some((grant) => !grant || typeof grant !== "object"))
        throw new Error("the download links answer could not be read")
      if (grants.length !== assetIds.length || grants.some((grant, index) => grant.assetId !== assetIds[index])) {
        throw new Error("the grants do not match the requested asset ids")
      }
      return grants
    }
    catch (error) {
      if (error instanceof Error && (error.message.startsWith("the grants") || error.message.startsWith("the download links answer")))
        throw error
      if (error instanceof ApiError && !(error.failure.status >= 500 && error.failure.status !== 503))
        throw error
      lastError = error
      if (attempt < LINK_ATTEMPTS) {
        const waitMs = attempt * 1000 + Math.random() * 1000
        say(`The download links request failed (${error instanceof Error ? error.message : String(error)}); trying again in ${Math.ceil(waitMs / 1000)} s.`)
        await sleep(waitMs)
      }
    }
  }
  throw lastError
}

// Download links for these files. A file whose links for today are used up (429 link_limit_exceeded, named in
// error.assetId) is held back and the others are asked for again; the grants come back in the order of those still wanted.
async function grantsFor(assetIds, keyless, held) {
  let wanted = [...assetIds]
  while (wanted.length) {
    try {
      return await requestGrants(wanted, keyless)
    }
    catch (error) {
      const limited = error instanceof ApiError && error.failure.code === "link_limit_exceeded" ? error.failure.assetId : ""
      if (!limited || !wanted.includes(limited))
        throw error
      held.add(limited, error.failure.status, "link_limit_exceeded", error.failure.nextAction, keyless)
      wanted = wanted.filter((id) => id !== limited)
    }
  }
  return []
}

// Files the server holds back for now, or that failed. Each is said once, in one line, then left out: the rest of the
// import carries on, catalog.json, status.json and README.md are written for what arrived, and the run ends non-zero,
// unless every missing file is a sample file of a run with a key (the sample is extra there).
function heldFiles() {
  const files = new Map()
  return {
    files,
    add(assetId, status, code, nextAction, keyless, quiet = false) {
      if (files.has(assetId))
        return
      const daily = DAILY_REFUSALS.has(code) || (keyless && code === "delivery_limit_exceeded")
      const next = daily ? "Run the importer again after 00:00 UTC to get it." : nextAction || "Run the importer again later to get it."
      files.set(assetId, { assetId, code, next, sample: keyless })
      if (!quiet)
        say(`Skipped ${assetId}: ${[status, code].filter((part) => part !== "" && part !== undefined).join(" ")}. ${next}`)
    },
  }
}

// An exercise's asset descriptors, as objects; anything else the server sends there is ignored.
function assetsOf(exercise) {
  return Array.isArray(exercise?.assets) ? exercise.assets.filter((asset) => asset && typeof asset === "object") : []
}

// The file entries of a catalogue row, as objects.
function filesOf(record) {
  return record && typeof record.files === "object" && record.files ? Object.values(record.files).filter((file) => file && typeof file === "object") : []
}

// A file entry of the last catalogue the importer can treat as its own: a path inside the current folder or the import
// folder, with the importer's own file name, a whole number of bytes and a SHA-256. Returns the absolute path, or null.
function ownEntry(file) {
  if (!file || typeof file.path !== "string" || !Number.isSafeInteger(file.bytes) || typeof file.sha256 !== "string")
    return null
  const source = path.resolve(IMPORT_DIR, file.path)
  return IMPORTER_FILE.test(path.basename(source)) && insideKnown(source) ? source : null
}

// Inside the folder the importer runs from, the import folder, or the clips folder in use (which MOVEKIT_ASSETS_DIR may
// put outside both): the only places a recorded path is ever read from.
function insideKnown(target) {
  const relative = path.relative(path.resolve(ASSETS_DIR), target)
  return insideProject(target) || relative === "" || (!relative.startsWith("..") && !path.isAbsolute(relative))
}

// The clips folders the importer knows, absolute: this run's, the last run's, the one a stopped run was filling, the
// default one, those the last catalogue's paths name and those the last status.json listed, as far as they lie inside
// the project, the import folder or the clips folder in use. Unused files are found in them on every run, from what is
// on disk, until the user removes them.
function knownFolders(previous) {
  const folders = [path.resolve(ASSETS_DIR), PREVIOUS_ASSETS, path.resolve(IMPORT_DIR, "assets")]
  for (const record of previous.records.values()) {
    for (const entry of filesOf(record)) {
      if (recordedFolder(entry.path))
        folders.push(path.dirname(path.resolve(IMPORT_DIR, entry.path)))
    }
  }
  for (const folder of [LAST_STATUS?.assetsDir, LAST_STATUS?.lastRunFailed?.assetsDir, ...(Array.isArray(LAST_STATUS?.folders) ? LAST_STATUS.folders : [])]) {
    if (recordedFolder(folder))
      folders.push(path.resolve(IMPORT_DIR, folder))
  }
  return [...new Set(folders)].filter((folder) => insideKnown(folder))
}

// The last run's catalogue, if any, by exercise id; how many of its rows came from an account (not the sample); and,
// by file name, where a verified copy of a file may already be: the paths the catalogue gives, the last run's clips
// folder and the default one. Nothing outside the current folder or the import folder is ever read.
function previousCatalog() {
  const records = new Map()
  for (const record of Array.isArray(LAST_CATALOG?.exercises) ? LAST_CATALOG.exercises : []) {
    if (record && typeof record.id === "string")
      records.set(record.id, record)
  }
  // The folders the last catalogue's paths name are among the known folders, so a file's name is enough to find it.
  const folders = knownFolders({ records })
  // Round sixteen (L1): read only, the records too (a view of the map, whose records are frozen already).
  return Object.freeze({
    records: Object.freeze({ get: (id) => records.get(id), values: () => records.values() }),
    accountRows: [...records.values()].filter((record) => record.sample !== true).length,
    sourcesFor: (name) => folders.map((folder) => path.join(folder, name)),
  })
}

// Round sixteen (L1): an object and everything in it made read only, in place.
function deepFreeze(value) {
  if (value && typeof value === "object" && !Object.isFrozen(value)) {
    Object.freeze(value)
    for (const child of Object.values(value))
      deepFreeze(child)
  }
  return value
}

// A verified copy of this file where the last run left it (another clips folder): copied to this run's target, never
// downloaded again. The source is only read. Returns the source, or null.
async function copyFromPrevious(asset, target, previous) {
  for (const source of previous.sourcesFor(path.basename(target))) {
    // The target was checked a moment ago and does not verify, so a source that does is another file, however spelled.
    if (source === target || !(await alreadyImported(source, asset)))
      continue
    await copyInto(source, target)
    return source
  }
  return null
}

// Files the new catalogue does not use, found on disk on every run in the clips folders the importer knows: the ones
// with the importer's own file names, and the temporary files of a stopped run. In this run's folder the files the
// server lists now are in use (or will be, once their pair arrives). The same file under another spelling (a link, a
// capital letter) is still in use. Never touched: reported until the user removes them.
async function unusedFiles(folders, kept, expected) {
  const keptIds = new Set()
  for (const file of kept) {
    try {
      const info = await stat(file, { bigint: true })
      if (info.ino !== 0n)
        keptIds.add(`${info.dev}:${info.ino}`)
    }
    catch {
      // Not on disk: nothing to compare.
    }
  }
  const unused = new Map()
  for (const folder of folders) {
    let names
    try {
      names = readdirSync(folder)
    }
    catch {
      continue
    }
    const current = folder === path.resolve(ASSETS_DIR)
    for (const name of names.sort()) {
      if (!IMPORTER_FILE.test(name) && !IMPORTER_PART.test(name))
        continue
      const file = path.join(folder, name)
      if (kept.has(file) || (current && expected.has(name)))
        continue
      let info
      try {
        info = await lstat(file, { bigint: true })
      }
      catch {
        continue
      }
      const id = `${info.dev}:${info.ino}`
      if (!info.isFile() || (info.ino !== 0n && (keptIds.has(id) || unused.has(id))))
        continue
      unused.set(info.ino === 0n ? file : id, file)
    }
  }
  return [...unused.values()].sort()
}

// One line per folder for the files no longer used, and what to do with them: the importer never deletes a file.
function unusedLines(unused) {
  const byFolder = new Map()
  for (const file of unused)
    byFolder.set(path.dirname(file), [...(byFolder.get(path.dirname(file)) ?? []), path.basename(file)])
  const lines = []
  for (const [folder, names] of byFolder) {
    let others = []
    try {
      others = readdirSync(folder).filter((name) => !names.includes(name))
    }
    catch {
      others = []
    }
    const label = `${portablePath(folder) ?? "a folder outside this one"}/`
    const what = `${names.length} file${names.length === 1 ? "" : "s"} in ${label} ${names.length === 1 ? "is" : "are"} no longer used by ${DIR_LABEL}/catalog.json`
    lines.push(folder !== path.resolve(ASSETS_DIR) && others.length === 0
      ? `${what}; delete that folder yourself when your app no longer reads it.`
      : `${what} (status.json lists ${names.length === 1 ? "it" : "them"} under "unused"); delete ${names.length === 1 ? "it" : "them"} yourself when your app no longer reads ${names.length === 1 ? "it" : "them"}.`)
  }
  return lines
}

class ImportRefused extends Error {
  constructor(lines) {
    super(lines.join(" "))
    this.lines = lines
  }
}

// A run must never swap an account's catalogue for the sample's or another account's: with no key, or a key the API
// refuses, or another account's key, it changes nothing. The lines: why, the way forward (where keys are made, the
// server's own next step when it sent one), and, when the person may choose to replace it, how: the person decides,
// never an agent, and the override is for one run, never in CI or a build script.
function refuseOverAccount(previous, why, forward, override = "") {
  const count = previous.accountRows
  throw new ImportRefused([
    `MoveKit import stopped: ${why}, and the last import here (${DIR_LABEL}/catalog.json) has ${count} exercise${count === 1 ? "" : "s"} from a MoveKit account, which this run would replace. Nothing was changed.`,
    forward,
    ...(override ? [override] : []),
  ])
}

// The one way past those stops, in words an agent cannot read as leave to use it: the person chooses, for one run.
function overrideLine(what, step = "") {
  return `Replacing it with ${what} is the person's choice, never an agent's: an agent stops here and asks them. If they choose it, ${step}run once with MOVEKIT_REPLACE_IMPORT=1, for that run only, and never put it in CI or a build script.`
}

// Where to import instead when catalog.json or status.json here is not the importer's: a folder next to this one, never
// inside it (the project's own files are there), whose two files are absent or the importer's own. For the folder the
// importer runs from (or one outside it), a folder in it.
function otherImportFolder() {
  const here = path.resolve(IMPORT_DIR)
  const nextTo = here !== process.cwd() && insideProject(path.dirname(here))
  const candidates = nextTo
    ? [path.join(path.dirname(here), "movekit"), `${here}-${path.basename(here) === "movekit" ? "import" : "movekit"}`]
    : [path.resolve("movekit"), path.resolve("movekit-import")]
  const free = (folder) => folder !== here && !ownFile(path.join(folder, "catalog.json"), ownCatalog).foreign && !ownFile(path.join(folder, "status.json"), ownStatus).foreign
  return portablePath(candidates.find(free) ?? candidates[candidates.length - 1]) ?? "movekit-import"
}

// The empty MOVEKIT_API_KEY= line that decided there is no key, named.
function emptyKeyLine() {
  return `the last MOVEKIT_API_KEY line in ${KEY.emptyIn} has nothing after "=", which means no key${KEY.emptyIn === ".env.local" ? " (and .env is not read)" : ""}`
}

// Where keys are made: the address the last run recorded (the API's own), else the purchases page.
function keysUrl() {
  const recorded = LAST_STATUS?.keysUrl
  return typeof recorded === "string" && /^https:\/\/[^\s]+$/.test(recorded) ? recorded : KEYS_URL
}

// The opaque id a keyed listing gives its account (meta.account), or null.
function accountId(value) {
  return typeof value === "string" && /^acct_[0-9a-f]{16}$/.test(value) ? value : null
}

// The step of a run a stop interrupts: before catalog.json, after it, or after status.json too.
let writtenSoFar = "nothing"
// Whether this run left a file in the clips folder (a partial one counts), and whether it placed a clip there.
let clipsTouched = false
let clipsPlaced = false

// A catalog.json or status.json that is not the importer's own is never read, written or marked, and the folder that
// holds one is not the importer's to install into either.
function refuseForeignFolder(what) {
  for (const found of [LAST_CATALOG_FILE, LAST_STATUS_FILE]) {
    if (found.foreign) {
      throw new ImportRefused([`MoveKit ${what} stopped: ${portablePath(found.file) ?? path.basename(found.file)} is not a file this importer wrote, so nothing was changed. Choose another import folder for MoveKit with MOVEKIT_IMPORT_DIR, for example MOVEKIT_IMPORT_DIR=${quoted(otherImportFolder())}.`])
    }
  }
}

// The version line of an importer's source ("movekit-import version 2026.11.21"), as numbers; null when it has none.
function versionOf(text) {
  const match = /^\W*movekit-import version ([0-9]+(?:\.[0-9]+)*)\s*$/m.exec(text.split("\n").slice(0, 12).join("\n"))
  return match ? match[1].split(".").map(Number) : null
}

function compareVersions(left, right) {
  for (let index = 0; index < Math.max(left.length, right.length); index += 1) {
    if ((left[index] ?? 0) !== (right[index] ?? 0))
      return (left[index] ?? 0) - (right[index] ?? 0)
  }
  return 0
}

// --install: a copy of this importer at <import dir>/import.mjs, for a project to run (the skill's first step). Written
// only when there is none, or the one there is this importer (the same first lines) of an older version; never through
// a link, never over a file of the project's own, and never into a folder whose catalog.json or status.json is not the
// importer's. Through a temporary file of this run and a rename, as every file the importer writes.
// The first two lines of every MoveKit importer released so far: a copy that starts with one of them is the importer's,
// whether or not it has a version line (copies made before 21 Nov 2026 have none, and count as older).
const RELEASED_HEADS = [
  "/**\n * Download MoveKit videos and posters to assets/ and write catalog.json, status.json",
  "/**\n * Download MoveKit videos and posters to assets/ and write catalog.json and status.json.",
  "/**\n * Download owned videos and posters to assets/ and write catalog.json.",
]
// A digest of every released import.mjs (its text with LF line endings, the first 16 hexadecimal characters of its
// SHA-256): an older copy with one of these is as released and is simply replaced; any other (an edited copy) is kept
// beside the new one first. Raising the version line means adding the old file's digest here.
const RELEASED_DIGESTS = new Set([
  "05e0b814e1d3d9a4",
  "0c07c56f06176ad2",
  "206e94d264590b40",
  "39c8e1006d131e01",
  "4b5fb83db4cfb2b2",
  "5095ec06262bef72",
  "5d6c992e2a3730c1",
  "6fae8e7dffe74a13",
  "71be5f647d3bcfd8",
  "7245775fb65c72e4",
  "78e56a0c6fd47fa2",
  "84f8204c027f616d",
  "870f2a61fb42d55c",
  "b11583974600f92b",
  "bd62d565f2a96cae",
  "c10892f9b18670c7",
  "d88c50172eef1c75",
  "de63db2af6e99955",
  "ff3b78e873ad398e",
  "e223c0f9570d440d",
  "74254230c6020e63",
  "4e7c101a1a0803bf",
  "a7bcd78e4912bb9a",
  "9c811858cdddae3f",
  "c9ade1b777d624b3",
  "e7158f7789a2a9e1",
  "093f76154c6d5e5a",
  "24c07b86c60567c6",
])

// --install: a copy of this importer at <import dir>/import.mjs, for a project to run (the skill's and the prompt's
// first step). Written only when there is none, or the one there is this importer (one of its released first lines) of
// an older version or of none; never through a link (at the file, the import folder or a folder above it), never over
// a file of the project's own, and never into a folder whose catalog.json or status.json is not the importer's. An
// older copy that differs from every released one is kept beside the new one as import.mjs.before-<version>. Through a
// temporary file of this run and a rename, as every file the importer writes.
async function install() {
  refuseForeignFolder("install")
  const self = fileURLToPath(import.meta.url)
  const target = path.join(IMPORT_DIR, path.basename(self))
  const label = portablePath(target) ?? path.basename(target)
  // An importer's text as it is compared: LF line endings, no byte order mark, and no first line the try-out bench adds.
  const plain = (text) => text.replace(/^\uFEFF/, "").replace(/\r\n/g, "\n").replace(/^(?:\/\/|#) MoveKit try-out bench copy:[^\n]*\n/, "")
  const own = plain(readFileSync(self, "utf8"))
  const version = versionOf(own)
  if (!version)
    throw new Error("this importer has no version line, so it cannot install itself")
  const head = (text) => text.split("\n").slice(0, 2).join("\n")
  const run = [...(process.env.MOVEKIT_IMPORT_DIR ? [`MOVEKIT_IMPORT_DIR=${quoted(portablePath(IMPORT_DIR) ?? "<MOVEKIT_IMPORT_DIR>")}`] : []), ...(process.env.MOVEKIT_ASSETS_DIR ? [`MOVEKIT_ASSETS_DIR=${quoted(portablePath(ASSETS_DIR) ?? "<MOVEKIT_ASSETS_DIR>")}`] : []), `node ${quoted(label)}`].join(" ")
  const lstatOrNull = async (file) => {
    try {
      return await lstat(file)
    }
    catch {
      return null
    }
  }
  // No link (or file) at the import folder, nor at any folder between it and the folder the importer runs from.
  const here = path.resolve(IMPORT_DIR)
  const steps = path.relative(process.cwd(), here)
  const folders = steps && !steps.startsWith("..") && !path.isAbsolute(steps) ? steps.split(path.sep).map((_, index, parts) => path.join(process.cwd(), ...parts.slice(0, index + 1))) : [here]
  for (const folder of folders) {
    const found = await lstatOrNull(folder)
    if (found && !found.isDirectory())
      throw new ImportRefused([`MoveKit install stopped: ${portablePath(folder) ?? path.basename(folder)}/ is not a folder (a link or a file), so nothing was written.`])
  }
  const info = await lstatOrNull(target)
  if (info && !info.isFile())
    throw new ImportRefused([`MoveKit install stopped: ${label} is not a regular file (a link or a folder), so it was left as it is and nothing was written.`])
  let backup = null
  if (info) {
    const current = plain(readFileSync(target, "utf8"))
    const found = versionOf(current)
    if (!RELEASED_HEADS.includes(head(current)) && head(current) !== head(own))
      throw new ImportRefused([`MoveKit install stopped: ${label} is not the MoveKit importer, so it was left as it is and nothing was written. Choose another import folder for MoveKit with MOVEKIT_IMPORT_DIR, for example MOVEKIT_IMPORT_DIR=${quoted(otherImportFolder())}.`])
    // A copy of this version or a newer one is kept as it is: an older importer (a skill's cached copy) never replaces
    // a later release.
    if (found && compareVersions(found, version) >= 0) {
      say(`${label} is the MoveKit importer, version ${found.join(".")}, as new as this one or newer: it was kept. Run it from the project root: ${run}`)
      return
    }
    if (!RELEASED_DIGESTS.has(createHash("sha256").update(current).digest("hex").slice(0, 16))) {
      backup = `${target}.before-${version.join(".")}`
      if (await lstatOrNull(backup))
        throw new ImportRefused([`MoveKit install stopped: ${label} has changes of its own, and ${portablePath(backup) ?? path.basename(backup)}, where they would be kept, is already there, so nothing was written. Move one of them away, then install again.`])
    }
  }
  await mkdir(IMPORT_DIR, { recursive: true })
  if (backup) {
    await copyFile(target, backup, fsConstants.COPYFILE_EXCL)
    say(`${label} had changes of its own: they are kept in ${portablePath(backup) ?? path.basename(backup)}.`)
  }
  await copyInto(self, target)
  say(`${info ? "Updated" : "Installed"} ${label}, the MoveKit importer, version ${version.join(".")}. Run it from the project root: ${run}`)
  // Installed from a folder mktemp -d made (the prompt's command: tmp.<letters and digits> in TMPDIR, else /tmp) that
  // holds nothing but this file: that copy is not needed any more.
  const from = path.dirname(self)
  let madeForIt = false
  try {
    madeForIt = /^tmp\.[A-Za-z0-9]{6,}$/.test(path.basename(from)) && realpathSync(path.dirname(from)) === realpathSync(process.env.TMPDIR || "/tmp") && readdirSync(from).join("/") === path.basename(self)
  }
  catch {
    // A folder it cannot read or resolve is not named.
  }
  if (madeForIt)
    say(`The copy it was installed from, in ${from}, is not needed any more: it is safe to delete.`)
}

async function main() {
  refuseForeignFolder("import")
  if (IMPORT_LIMIT === null)
    throw new Error("MOVEKIT_IMPORT_LIMIT must be a whole number: how many files to import, or 0 for all of them.")
  const previous = previousCatalog()
  const replace = process.env.MOVEKIT_REPLACE_IMPORT === "1"
  const keyWhere = "The key is read from MOVEKIT_API_KEY in the environment, then .env.local, then .env, in the folder you run the importer from"
  // A key that is there but wrong stops the run: it never falls back to the sample, and it is never printed.
  const keyProblem = /[\u0000-\u0020\u007f-\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]/.test(API_KEY)
    ? "holds a space, a line break or another control character"
    : API_KEY && !API_KEY.startsWith("mk_live_") ? "is not a MoveKit key (it does not start with mk_live_)" : null
  if (keyProblem) {
    if (previous.accountRows)
      refuseOverAccount(previous, `${KEY.from} ${keyProblem}`, `Copy the key again from ${keysUrl()}.`)
    throw new Error(`${KEY.from} ${keyProblem}, so it was not sent. Copy the key again from ${keysUrl()}.`)
  }
  if (!API_KEY && previous.accountRows && !replace)
    refuseOverAccount(previous, KEY.emptyIn ? emptyKeyLine() : "no MoveKit key was found", `${keyWhere}; keys are made at ${keysUrl()}.`, overrideLine("the sample"))
  // A clips folder the last run put outside this folder is never switched away from in silence.
  if (LAST_FOLDER_OUTSIDE && !process.env.MOVEKIT_ASSETS_DIR) {
    const where = portablePath(path.resolve(IMPORT_DIR, LAST_FOLDER))
    throw new ImportRefused([`MoveKit import stopped: the last run put the clips in ${where ? `${where}/` : "a folder on another drive"}, outside the folder you run the importer from, and this run would put them in ${portablePath(path.join(IMPORT_DIR, "assets")) ?? "assets"}/ instead. To keep them where they are, run it with MOVEKIT_ASSETS_DIR=${where ? quoted(where) : "<that folder>"}; nothing was changed.`])
  }
  assertSafeOrigin(new URL(API_BASE), "MOVEKIT_API_BASE_URL")
  // Before anything is asked of the server: the catalogue must be able to point at the assets folder.
  if (path.isAbsolute(ASSETS_FROM_CATALOG))
    throw new Error("MOVEKIT_ASSETS_DIR must be on the same drive as the import folder, so catalog.json can point at its files.")
  const mode = API_KEY ? "account" : "sample"
  // Account rows first, then sample rows the account lacks, each tagged with where its files come from.
  let account = { owned: [], sample: null, hosted: null, account: null }
  if (mode === "account") {
    try {
      account = await listOwnedExercises(false)
    }
    catch (error) {
      if (error instanceof ListingUnreadable)
        throw new ImportRefused([`MoveKit import stopped: ${error.message}, so nothing was changed.`, LISTING_FORWARD])
      // A key the API refuses never replaces an account's import, the override included: without the key, the person
      // can choose the sample.
      if (previous.accountRows && error instanceof ApiError && (error.failure.status === 401 || error.failure.status === 403)) {
        const said = error.failure.nextAction ? `The server says: ${String(error.failure.nextAction).replace(/\s+/g, " ").trim()} ` : ""
        refuseOverAccount(previous, `the API refused the key (${error.failure.status} ${error.failure.code})`, `${said}Keys are made at ${keysUrl()}.`, overrideLine("the sample", "remove the key and "))
      }
      throw error
    }
    // The key works, but its listing would empty or swap an account's import: the same stop, unless the person chose it.
    const lastAccount = LAST_ACCOUNT
    const why = account.owned.length === 0
      ? "the API listed no exercises for this key"
      : lastAccount && account.account && lastAccount !== account.account ? "this key belongs to another MoveKit account than the last import here" : null
    if (why && previous.accountRows && !replace)
      refuseOverAccount(previous, why, `If this key is not the one meant for this app, the right key is at ${keysUrl()}.`, overrideLine("this key's exercises"))
  }
  let sample = { owned: [], sample: null, hosted: null, account: null }
  // Whether this run saw the sample's listing: if not, the last run's sample exercises are kept as they were.
  let listingComplete = true
  try {
    sample = await listOwnedExercises(true)
  }
  catch (error) {
    if (mode === "sample" && error instanceof ListingUnreadable)
      throw new ImportRefused([`MoveKit import stopped: ${error.message}, so nothing was changed.`, LISTING_FORWARD])
    if (mode === "sample")
      throw error
    listingComplete = false
    say(`Could not list the sample exercises (${error instanceof Error ? error.message : String(error)}); importing your account only.`)
  }
  const ownedIds = new Set(account.owned.map((exercise) => exercise.id))
  const owned = [
    ...account.owned.map((exercise) => ({ exercise, keyless: false })),
    ...sample.owned.filter((exercise) => !ownedIds.has(exercise.id)).map((exercise) => ({ exercise, keyless: true })),
  ]
  await mkdir(IMPORT_DIR, { recursive: true })
  await mkdir(ASSETS_DIR, { recursive: true })
  const assets = owned.flatMap(({ exercise, keyless }) => assetsOf(exercise).map((asset) => ({ ...asset, keyless, exerciseId: exercise.id })))
  // Exercises with a sample file this importer cannot take: that file is listed as unsupported, not as unlisted.
  const unsupported = new Set()
  const selected = IMPORT_LIMIT > 0 ? assets.slice(0, IMPORT_LIMIT) : assets
  const pending = []
  let skipped = 0
  // Files copied from where the last run left them, by source: never downloaded again, and reported if unused.
  const copiedFrom = new Map()
  const held = heldFiles()
  for (const asset of selected) {
    let file
    try {
      file = localFile(assetPath(asset))
    }
    catch (error) {
      // A sample file this importer cannot take (a new media type, id or version shape) is listed, never fatal.
      // A file of the account's own is a reason to stop, as before: its id or version may be unsafe.
      if (!asset.keyless)
        throw error
      const label = typeof asset.id === "string" ? asset.id : JSON.stringify(asset.id ?? null)
      unsupported.add(asset.exerciseId)
      held.add(label, "", "unsupported_file", "A newer importer may take it: download import.mjs again, then run it.", true, true)
      say(`Skipped ${label.replace(/[^A-Za-z0-9_.-]/g, "?").slice(0, 120)}: a sample file this importer cannot save safely (its id, version or media type is new to it). A newer importer may take it: download import.mjs again, then run it.`)
      continue
    }
    // A link, a folder or a device at the file's name is never written through or replaced: the file is held back.
    if (await notAFile(file)) {
      held.add(asset.id, "", "file_in_the_way", `${portablePath(file) ?? path.basename(file)} is not a regular file, so it was left as it is: move it away, then run the importer again.`, asset.keyless)
      continue
    }
    if (await alreadyImported(file, asset)) {
      skipped += 1
      continue
    }
    const source = await copyFromPrevious(asset, file, previous)
    if (source) {
      copiedFrom.set(source, asset)
      skipped += 1
      continue
    }
    pending.push(asset)
  }
  if (copiedFrom.size) {
    const from = [...new Set([...copiedFrom.keys()].map((source) => portablePath(path.dirname(source)) ?? "another folder"))].join(", ")
    say(`Copied ${copiedFrom.size} file${copiedFrom.size === 1 ? "" : "s"} from ${from} to ${ASSETS_LABEL}: nothing was downloaded again for ${copiedFrom.size === 1 ? "it" : "them"}.`)
  }
  let imported = 0
  let importedBytes = 0
  const pendingBytes = pending.reduce((sum, asset) => sum + asset.bytes, 0)
  if (pending.length)
    say(`Downloading ${pending.length} files (${formatBytes(pendingBytes)}) to ${ASSETS_LABEL}${skipped ? `; ${skipped} already there` : ""}.`)
  const listed = new Map(pending.map((asset) => [asset.id, asset]))
  // Account files are granted with the key, sample files without it, so each batch has one source.
  const batches = []
  for (const keyless of [false, true]) {
    const group = pending.filter((asset) => asset.keyless === keyless)
    for (let start = 0; start < group.length; start += BATCH_SIZE)
      batches.push({ batch: group.slice(start, start + BATCH_SIZE), keyless })
  }
  // A refusal that holds back every later file of its kind today (the sample's or the account's): no more requests for them.
  const closed = new Map()
  // Each file's tries after passing faults, kept across fresh links.
  const tries = new Map()
  const triesOf = (assetId) => {
    if (!tries.has(assetId))
      tries.set(assetId, { failures: 0, first: null, restarted: false, seeded: false })
    return tries.get(assetId)
  }
  const closeKind = (keyless, files, status, code, nextAction) => {
    closed.set(keyless, { status, code, nextAction })
    const waiting = files.filter((assetId) => !held.files.has(assetId))
    if (waiting.length)
      say(`${keyless ? "The sample" : "Your account"} is held back for today (${status} ${code}): skipping ${waiting.length} file${waiting.length === 1 ? "" : "s"}. Run the importer again after 00:00 UTC to get ${waiting.length === 1 ? "it" : "them"}.`)
    for (const assetId of waiting)
      held.add(assetId, status, code, nextAction, keyless, true)
  }
  const renewalsOf = new Map()
  let clock = null
  for (const { batch, keyless } of batches) {
    const ids = batch.map((asset) => asset.id)
    const done = new Set()
    if (clock) {
      for (const assetId of ids)
        held.add(assetId, "", "clock_ahead", clock, keyless, true)
      continue
    }
    const shut = closed.get(keyless)
    if (shut) {
      closeKind(keyless, ids, shut.status, shut.code, shut.nextAction)
      continue
    }
    // Round fifteen (L4): once the run's tries are over, no more links are asked for (each one spends one of the day's).
    if (noMoreTries()) {
      const reason = downloadHeld(new NotTried(noMoreTries()))
      for (const assetId of ids)
        held.add(assetId, reason.status, reason.code, reason.next, keyless)
      continue
    }
    try {
      // Download each batch before requesting the next.
      let grants = await grantsFor(ids, keyless, held)
      let renewals = 0
      let sinceRenewal = bytesReceived
      let fresh = true
      for (let index = 0; index < grants.length;) {
        // Links that look expired as they arrive: this computer's clock, not the links. Held, said once, no more asked.
        if (fresh)
          clock = clockSays(grants.slice(index))
        fresh = false
        if (clock) {
          say(clock)
          for (const rest of grants.slice(index))
            held.add(rest.assetId, "", "clock_ahead", clock, keyless, true)
          break
        }
        const grant = grants[index]
        const asset = listed.get(grant.assetId)
        // A link for another version than the listing's (a correction published during this run): held back, so the
        // catalogue keeps the last verified version and the next run gets the new one.
        if (!asset || grant.version !== asset.version || grant.sha256 !== asset.sha256 || grant.bytes !== asset.bytes) {
          held.add(grant.assetId, "", "version_changed", "MoveKit published a new version of this file during the run: run the importer again to get it.", keyless)
          index += 1
          continue
        }
        const file = localFile(assetPath(asset))
        let outcome
        try {
          // The file's count of tries goes on across fresh links (triesOf), so a fresh link never resets its 90 s.
          outcome = await download(grant, file, triesOf(grant.assetId))
        }
        catch (error) {
          // A file that failed for good is held back like any other, and the run goes on with the rest.
          const reason = downloadHeld(error)
          if (!reason)
            throw error
          held.add(grant.assetId, reason.status, reason.code, reason.next, keyless)
          if (error instanceof DeliveryRefused && WHOLE_DAY_REFUSALS.has(error.code)) {
            closeKind(keyless, grants.slice(index + 1).map((rest) => rest.assetId), error.status, error.code, error.nextAction)
            break
          }
          index += 1
          continue
        }
        if (outcome === "done") {
          done.add(grant.assetId)
          imported += 1
          importedBytes += grant.bytes
          // One line every few files, not one per file: enough to show progress, short enough to read.
          if (imported % PROGRESS_EVERY === 0 || imported === pending.length)
            say(`Downloaded ${imported} of ${pending.length} files (${formatBytes(importedBytes)} of ${formatBytes(pendingBytes)}).`)
          index += 1
          continue
        }
        const renewalCode = typeof outcome === "string" ? outcome : outcome.code
        const renewalNext = typeof outcome === "string" ? "" : outcome.nextAction
        if ((renewalsOf.get(grant.assetId) ?? 0) >= RENEWALS_PER_FILE || (renewals > 0 && bytesReceived === sinceRenewal)) {
          // Fresh links did not help (the sample's per-address daily limit, the link's own, a host that refuses them):
          // this file is held, and the rest go on with the links they have, asking for no more.
          held.add(grant.assetId, renewalCode === "delivery_expired" ? 410 : 429, renewalCode, renewalNext, keyless)
          index += 1
          continue
        }
        if (noMoreTries()) {
          const reason = downloadHeld(new NotTried(noMoreTries()))
          for (const rest of grants.slice(index))
            held.add(rest.assetId, reason.status, reason.code, reason.next, keyless)
          break
        }
        renewalsOf.set(grant.assetId, (renewalsOf.get(grant.assetId) ?? 0) + 1)
        if (renewalCode === "delivery_limit_exceeded") {
          // Only this file's link hit its request cap; keep batch-wide renewal tracking untouched so
          // remaining grants in the batch can still renew once if they later expire.
          say(`Grant for ${grant.assetId} expired or used up; requesting a fresh grant for it.`)
          const replacement = await grantsFor([grant.assetId], keyless, held)
          grants = [...grants.slice(0, index), ...replacement, ...grants.slice(index + 1)]
        }
        else {
          renewals += 1
          sinceRenewal = bytesReceived
          fresh = true
          // The rest of the batch was issued together and expires together: renew it in one request.
          say(`Grant for ${grant.assetId} expired or used up; requesting fresh grants for the remaining ${grants.length - index} files.`)
          grants = [...grants.slice(0, index), ...(await grantsFor(grants.slice(index).map((rest) => rest.assetId), keyless, held))]
        }
      }
    }
    catch (error) {
      if (error instanceof ApiError && WHOLE_DAY_REFUSALS.has(error.failure.code)) {
        closeKind(keyless, ids.filter((assetId) => !done.has(assetId)), error.failure.status, error.failure.code, error.failure.nextAction)
        continue
      }
      // With a key, the sample is extra: a failure there never fails the account import. Its files are still listed.
      if (!keyless || mode === "sample")
        throw error
      say(`Could not download a sample file (${error instanceof Error ? error.message : String(error)}); carrying on without it.`)
      const failure = error instanceof ApiError ? error.failure : error instanceof DeliveryRefused ? { status: error.status, code: error.code } : { status: "", code: "download_failed" }
      for (const assetId of ids.filter((id) => !done.has(id)))
        held.add(assetId, failure.status, failure.code, "", keyless, true)
    }
  }
  // The last verified version of an exercise's file, from wherever the last run put it, copied into this run's clips
  // folder when that changed; null when there is none on disk that still verifies.
  const previousFile = async (exerciseId, kind) => {
    const before = previous.records.get(exerciseId)?.files?.[kind]
    const source = ownEntry(before)
    if (!source || !(await alreadyImported(source, before)))
      return null
    const name = path.basename(source)
    const kept = ASSETS_FROM_CATALOG ? `${ASSETS_FROM_CATALOG}/${name}` : name
    const target = localFile(kept)
    if (await notAFile(target))
      return null
    if (source !== target && !(await alreadyImported(target, before))) {
      await copyInto(source, target)
      copiedFrom.set(source, before)
    }
    return { name, file: { path: kept, bytes: before.bytes, sha256: before.sha256, mediaType: before.mediaType }, previous: true }
  }
  // The catalog your app bundles: metadata plus the local path of each file present.
  const records = []
  for (const { exercise, keyless } of owned) {
    const local = async (kind) => {
      const asset = assetsOf(exercise).find((candidate) => typeof candidate.id === "string" && candidate.id.endsWith(`-${kind}`))
      let current = null
      if (asset) {
        let relative = null
        try {
          relative = assetPath(asset)
        }
        catch (error) {
          if (!keyless)
            throw error
        }
        current = relative && path.basename(relative)
        if (relative && (await alreadyImported(localFile(relative), asset)))
          return { file: { path: relative, bytes: asset.bytes, sha256: asset.sha256, mediaType: asset.mediaType }, previous: false, assetId: asset.id }
      }
      // Not imported this run (held back, changed during the run, not taken) or not listed right now: an exercise the
      // server still lists keeps its last verified file. It is never dropped while a verified file of it is on disk.
      const last = await previousFile(exercise.id, kind)
      const assetId = asset && typeof asset.id === "string" ? asset.id : (/^(ex\d+-(?:video|poster))-/.exec(last?.name ?? "")?.[1] ?? `ex${exercise.id}-${kind}`)
      // A file the server does not list right now is named under missing, whether or not an earlier one stands in.
      if (!asset && !unsupported.has(exercise.id) && !held.files.has(assetId))
        held.add(assetId, "", "not_listed", "MoveKit lists no file for it right now: run the importer again later.", keyless, true)
      if (!last)
        return null
      if (held.files.has(assetId))
        held.files.get(assetId).previousInUse = true
      // The last run's file is of another version only when its name differs from the one the server lists now.
      return { ...last, previous: last.name !== current, assetId }
    }
    const files = { video: await local("video"), poster: await local("poster") }
    // A held-back file holds its pair back too: the row keeps a video and a poster of one version, and its version
    // says which. (When the last version of the other file is not on disk any more, the row keeps what it has.)
    if (files.video && files.poster && files.video.previous !== files.poster.previous) {
      const kind = files.video.previous ? "poster" : "video"
      const last = await previousFile(exercise.id, kind)
      // Only when the last version of that file differs from the one the row has now.
      if (last && last.name !== path.basename(files[kind].file.path)) {
        held.add(files[kind].assetId, "", "kept_with_its_pair", `Its ${kind === "video" ? "poster" : "video"} was not imported this run, so the row keeps both files of the last version: run the importer again later.`, keyless, true)
        held.files.get(files[kind].assetId).previousInUse = true
        files[kind] = { ...last, assetId: files[kind].assetId }
      }
    }
    const lastVersion = previous.records.get(exercise.id)?.version
    const version = (files.video?.previous || files.poster?.previous) && typeof lastVersion === "string" ? lastVersion : exercise.version
    records.push({ ...Object.fromEntries(["id", "slug", "name", "aliases", "primaryMuscles", "secondaryMuscles", "equipment", "implementsNeeded", "movementPattern", "difficulty", "durationSeconds", "description", "instructions", "commonMistakes", "version", "updatedAt"].map((field) => [field, (field === "version" ? version : exercise[field]) ?? null])), files: { video: files.video?.file ?? null, poster: files.poster?.file ?? null }, ...(keyless ? { sample: true } : {}) })
  }
  // The sample's listing failed with a key: the last run's sample exercises stay as they were, files and all, since
  // this run cannot tell whether the sample still has them.
  if (!listingComplete) {
    const listedIds = new Set(owned.map(({ exercise }) => exercise.id))
    for (const record of previous.records.values()) {
      if (record.sample !== true || listedIds.has(record.id))
        continue
      const video = await previousFile(record.id, "video")
      const poster = await previousFile(record.id, "poster")
      if (video && poster)
        records.push({ ...record, files: { video: video.file, poster: poster.file }, sample: true })
    }
  }
  // Only exercises with both files reach the catalog, so an app never gets a blank player.
  const exercises = records.filter((record) => record.files.video && record.files.poster)
  const kept = new Set(exercises.flatMap((record) => [record.files.video.path, record.files.poster.path].map((relative) => path.resolve(IMPORT_DIR, relative))))
  // The file names the server lists now: in this run's folder they are in use, or will be on the next run.
  const expected = new Set(assets.flatMap((asset) => {
    try {
      return [path.basename(assetPath(asset))]
    }
    catch {
      return []
    }
  }))
  const unused = await unusedFiles(knownFolders(previous), kept, expected)
  const fromSample = exercises.filter((record) => record.sample).length
  const facts = sample.sample ?? {}
  const catalogueTotal = Number.isInteger(facts.catalogueTotal) ? facts.catalogueTotal : null
  const packsUrl = typeof facts.packsUrl === "string" && facts.packsUrl ? facts.packsUrl : PACKS_URL
  const bytes = exercises.reduce((sum, record) => sum + record.files.video.bytes + record.files.poster.bytes, 0)
  const hosted = mode === "account" ? account.hosted : sample.hosted
  const slugOf = new Map(owned.flatMap(({ exercise }) => assetsOf(exercise).map((asset) => [asset.id, exercise.slug])))
  for (const { exercise } of owned) {
    for (const kind of ["video", "poster"]) {
      const name = path.basename(String(previous.records.get(exercise.id)?.files?.[kind]?.path ?? ""))
      const assetId = /^(ex\d+-(?:video|poster))-/.exec(name)?.[1]
      if (assetId && !slugOf.has(assetId))
        slugOf.set(assetId, exercise.slug)
      if (!slugOf.has(`ex${exercise.id}-${kind}`))
        slugOf.set(`ex${exercise.id}-${kind}`, exercise.slug)
    }
  }
  const missing = [...held.files.values()].map((file) => ({
    assetId: file.assetId,
    slug: slugOf.get(file.assetId) ?? null,
    code: file.code,
    next: file.previousInUse ? `${file.next} The previous version stays in use until then.` : file.next,
    ...(file.sample ? { sample: true } : {}),
    ...(file.previousInUse ? { previousInUse: true } : {}),
  }))
  // With a key, missing sample files are listed but never fail the run: only a file the account owns does.
  const failing = missing.filter((file) => mode === "sample" || !file.sample)
  const unavailable = owned.filter(({ exercise, keyless }) => (!keyless || mode === "sample") && !assetsOf(exercise).length).map(({ exercise }) => exercise)
  // The run fails when a file the account owns (or, with no key, any file) is missing, or an exercise has no files yet.
  const fails = failing.length > 0 || unavailable.length > 0
  const fromImport = (target) => path.relative(path.resolve(IMPORT_DIR), target).split(path.sep).join("/") || "."
  // The folders a later run looks in for unused files: this run's, and every one that still holds some.
  const folders = [...new Set([fromImport(path.resolve(ASSETS_DIR)), ...unused.map((file) => fromImport(path.dirname(file)))])]
  // A listing without meta.account (an older server) keeps the account the last import recorded, unless the person
  // chose to replace that import.
  const accountOfRun = mode === "sample" ? "sample" : account.account ?? (replace ? null : LAST_ACCOUNT)
  const status = { generatedBy: MARKER, mode, ...(accountOfRun ? { account: accountOfRun } : {}), exercises: exercises.length, fromAccount: exercises.length - fromSample, fromSample, catalogueTotal, packsUrl, keysUrl: KEYS_URL, files: exercises.length * 2, bytes, assetsDir: ASSETS_FROM_CATALOG || ".", folders, readme: "README.md", rerun: RERUN, missing, unused: unused.map(fromImport), ...(hosted ? { hosted } : {}) }
  // catalog.json, then status.json at once, each by a temporary file and a rename: they never disagree for longer.
  // The account goes into catalog.json too, so a project that keeps only the catalogue still says whose it is.
  const catalog = { generatedBy: MARKER, ...(accountOfRun ? { account: accountOfRun } : {}), exercises }
  await writeOwnFile(path.join(IMPORT_DIR, "catalog.json"), `${JSON.stringify(catalog, null, 2)}\n`)
  writtenSoFar = "catalog"
  await writeOwnFile(path.join(IMPORT_DIR, "status.json"), `${JSON.stringify(status, null, 2)}\n`)
  writtenSoFar = "status"
  const readmeWritten = await writeReadme(status)
  say(JSON.stringify({ mode, imported, skipped, files: selected.length, exercises: exercises.length }), true)
  if (unavailable.length)
    say(`${unavailable.length} exercises have no files available yet: ${unavailable.slice(0, 5).map((exercise) => exercise.slug).join(", ")}. Run the importer again later.`)
  if (fails)
    process.exitCode = 1
  // The summary: what is where, then what to do next. status.json holds the same facts as fields.
  const where = ASSETS_FROM_CATALOG === "assets" ? `in ${DIR_LABEL}/ (catalog.json, status.json, README.md and assets/)` : `catalog.json, status.json and README.md in ${DIR_LABEL}/, the files in ${ASSETS_LABEL}/`
  const summary = [`MoveKit import ${fails ? "finished with missing files" : "done"}: ${exercises.length} exercises, ${status.files} files, ${formatBytes(bytes)}, ${where}. Paths in catalog.json are relative to ${DIR_LABEL}/.`]
  if (missing.length) {
    summary.push(`Not imported this run: ${missing.length} file${missing.length === 1 ? "" : "s"}, also listed under "missing" in status.json.${failing.length ? "" : ` All of them are sample files, which a run with a key treats as extra${fails ? "" : ", so the run still succeeds"}.`}`)
    for (const entry of missing.slice(0, 20))
      summary.push(`- ${entry.assetId}${entry.slug ? ` (${entry.slug})` : ""}${entry.sample && mode === "account" ? ", a sample file" : ""}: ${entry.code}. ${entry.next}`)
    if (missing.length > 20)
      summary.push(`- and ${missing.length - 20} more.`)
    // Round sixteen (M2): a slow line, said plainly, with what the next run does.
    const slow = missing.filter((entry) => entry.code === "slow_line").length
    if (slow)
      summary.push(`${slow} file${slow === 1 ? " was" : "s were"} held because the line was slower than ${TRY_MIN_RATE / 1000} KB/s: run the importer again and it continues from the bytes already here.`)
  }
  if (mode === "sample") {
    if (KEY.emptyIn)
      summary.push(`${emptyKeyLine().replace(/^t/, "T")}: this run imported the sample.`)
    const sampleSize = Number.isInteger(facts.exercises) ? facts.exercises : sample.owned.length
    const more = catalogueTotal === null ? "MoveKit has more exercises" : `MoveKit has ${Math.max(catalogueTotal - sampleSize, 0)} more`
    summary.push(`Imported ${fromSample} sample exercises with no key. ${more}. A key from any purchase imports the exercises you own with this same command. Packs: ${packsUrl}`)
    summary.push(`With a purchase, create a key at ${KEYS_URL}, save it as MOVEKIT_API_KEY in .env.local (keep that file out of git) and run the same command again.`)
  }
  else {
    // An account whose own files were all held back is not a wrong key: say how many exercises it owns.
    const ownedHeld = account.owned.filter((exercise) => assetsOf(exercise).some((asset) => held.files.has(asset.id)))
    if (status.fromAccount === 0 && ownedHeld.length)
      summary.push(`Your account owns ${account.owned.length} exercise${account.owned.length === 1 ? "" : "s"}, and ${ownedHeld.length === 1 ? "its" : "their"} files were held back this run (listed above), so none came from your account and ${fromSample} came from the sample. The key works.`)
    else
      summary.push(`Imported ${status.fromAccount} exercises from your account and ${fromSample} from the sample.`)
  }
  if (ASSETS_OUTSIDE)
    summary.push(`The clips are in ${ASSETS_LABEL}/, outside the folder you ran the importer from, as MOVEKIT_ASSETS_DIR says.`)
  if (ASSETS_KEPT)
    summary.push(`The clips stay in ${ASSETS_LABEL}/, where the last run put them (the paths in catalog.json). To use another folder, set MOVEKIT_ASSETS_DIR to it.`)
  summary.push(...unusedLines(unused))
  summary.push(`Run it again with: ${RERUN} (only new or changed files download).`)
  // Every file came from the server this time: say that keeping the folders is what makes the next run cheap.
  if (imported > 0 && imported === selected.length && skipped === 0)
    summary.push(`Every file was downloaded this run. A later run downloads only what changed if ${KEEP_LABEL} ${KEEP_ONE ? "is" : "are"} kept between runs, so commit ${KEEP_ONE ? "it" : "them"} to a private repository or keep ${KEEP_ONE ? "it" : "them"} in a build cache: a build that starts with ${KEEP_ONE ? "it" : "them"} empty downloads every file again and uses up each file's downloads for the month.`)
  summary.push(readmeWritten
    ? `How a web or mobile app serves these files, whether to commit them, and how they play: ${DIR_LABEL}/README.md`
    : `${DIR_LABEL}/README.md is not the importer's, so it was left as it is. How apps serve these files: https://movekit.com/docs/guides/import`)
  if (hosted)
    summary.push(hosted.summary)
  say(summary.join("\n"))
}

// The listing's meta.hosted, kept only when it is one plain line with two safe links; anything else is ignored.
function hostedOffer(offer) {
  // No control characters, C0 or C1: the line is printed to a terminal and written to files.
  const line = (value) => typeof value === "string" && value.length > 0 && value.length <= 600 && !/[\u0000-\u001f\u007f-\u009f]/.test(value)
  const safeLink = (value) => {
    try {
      assertSafeOrigin(new URL(value), "a Hosted link")
      return line(value)
    }
    catch {
      return false
    }
  }
  return offer && line(offer.summary) && safeLink(offer.url) && safeLink(offer.promptUrl) ? { summary: offer.summary, url: offer.url, promptUrl: offer.promptUrl } : null
}

// Writes README.md only when there is none or the one there starts as the importer's own: a project's README is never touched.
async function writeReadme(status) {
  const file = path.join(IMPORT_DIR, "README.md")
  // A link or a folder at the name is the project's own, like any README that does not start as the importer's.
  if (await notAFile(file))
    return false
  let current = null
  try {
    current = await readFile(file, "utf8")
  }
  catch (error) {
    if (error?.code !== "ENOENT")
      throw error
  }
  // Recognised with Windows line endings too, as an editor or git may have saved it.
  if (current !== null && !README_OURS.some((start) => current.replace(/\r\n/g, "\n").startsWith(start)))
    return false
  await writeOwnFile(file, readme(status))
  return true
}

// The folder's README: what is here, how to run it again, how an app serves the files and how they play.
function readme(status) {
  const holds = status.mode === "sample"
    ? `${status.exercises} exercises from the MoveKit sample`
    : `${status.exercises} exercises: ${status.fromAccount} from your MoveKit account and ${status.fromSample} from the MoveKit sample`
  const assets = status.assetsDir === "." ? "" : `${status.assetsDir}/`
  // Which folders a later run needs: this one, and the clips folder when MOVEKIT_ASSETS_DIR put it elsewhere.
  const keep = status.assetsDir === "assets" || status.assetsDir === "."
    ? "It downloads only new or changed files, as long as this folder still holds the last run's files. Keep it between builds: commit it, or use a build cache that keeps it. Commit this folder only to a private repository: a public one publishes every file in it."
    : `It downloads only new or changed files, as long as this folder and \`${status.assetsDir}/\` (MOVEKIT_ASSETS_DIR) still hold the last run's files. Keep both between builds: commit them, or use a build cache that keeps both. Commit this folder and \`${status.assetsDir}/\` only to a private repository: a public one publishes every file in them.`
  const lines = [
    README_MARKER,
    "# MoveKit clips",
    "",
    `It holds ${holds}: ${status.files} files, ${formatBytes(status.bytes)}.`,
    "",
    "## What is here",
    "",
    `- \`catalog.json\`: every exercise with its metadata and its two files, \`files.video\` and \`files.poster\`. Each file's \`path\` is relative to this folder, for example \`${assets}ex106-video-<version>.mp4\`.`,
    "- `status.json`: what the last run imported, what it could not get (`missing`), the files it no longer uses (`unused`), and where to get more.",
    "- Both files carry `\"generatedBy\": \"movekit-import\"`: the importer never reads or writes a `catalog.json` or `status.json` without it, so a folder that has such files of its own needs another import folder (MOVEKIT_IMPORT_DIR).",
    `- \`${assets || "./"}\`: the videos and posters${status.assetsDir === "assets" ? "" : " (MOVEKIT_ASSETS_DIR)"}. A file's name changes when MoveKit corrects its clip, so look files up through \`catalog.json\`, never by a fixed name.`,
    "",
    "## Run it again",
    "",
    "```sh",
    status.rerun,
    "```",
    "",
    `Run it from the project root. A later run keeps the clips folder as long as this folder's \`catalog.json\` or \`status.json\` is there. ${keep} A build that starts with empty folders, as on Vercel and most serverless hosts, downloads every file again, and each version of a file can be downloaded only a limited number of times a month (the count starts again at 00:00 UTC on the 1st), so such builds use up each file's downloads for the month. If the files are too heavy to commit and your host keeps no build cache, serve the clips from storage of your own${status.hosted ? " or from MoveKit Hosted (the last section)" : ""}.`,
    "",
    "The importer never deletes a file. When MoveKit replaces a clip, or the clips move to another folder, the files no longer used stay where they are: the run's summary names them and `status.json` lists them under `unused`, so you can delete them yourself when your app no longer reads them.",
    "",
    "The key is read from `MOVEKIT_API_KEY` in the environment, then from `.env.local`, then from `.env`; with no key you get the sample. Once this folder holds exercises from your account, a run without the key stops and changes nothing.",
    "",
    "## Serve the files from your app",
    "",
    "The app ships or serves the clips itself, and never calls MoveKit while it runs. `catalog.json`, `status.json` and this README list every file you licensed: keep them out of anything you publish (a static folder, client code, an app download), and read the catalog at build time or on your server. Section 3 of the MoveKit licence lets you display and stream the clips to the users of your products, and MoveKit reads that as covering a web app that serves the clips it plays from its own site or storage, as long as the app offers no way to download them. The licence does not let you offer the clips as files: no download or export button, no download link, and no published list, directory listing or public repository of the files. The licence: https://movekit.com/license.",
    "",
    `- A web app with a static folder (\`public/\` in Vite, Next.js and Create React App, \`static/\` in SvelteKit): put only the clips in it, with \`MOVEKIT_ASSETS_DIR=public/movekit ${COMMAND}\`. This folder keeps \`catalog.json\`, where each file's \`path\` then starts with \`../public/movekit/\`. The file's URL is \`/movekit/\` followed by its file name, the part of \`path\` after the last \`/\`, and a browser downloads only the clips it plays.`,
    "- A web app that bundles the clips from this folder: reference only the clips the app shows in its code. A glob over every file (in Vite, `import.meta.glob`) copies them all into the build and puts every file's URL in the app's code.",
    "- React Native or Expo: keep this folder. Metro bundles a file only through a literal `require(\"./movekit/assets/...\")`, so after each import generate a small module from `catalog.json` with one `require` for each clip the app shows, and play it with `expo-video`.",
    "- iOS: add the clips the app shows to the app target as resources. Android: put them in `src/main/assets/` or `res/raw/`. Flutter: list them under `assets:` in `pubspec.yaml`.",
    "- An app with its own server: serve the clips the app shows from that server, and read `catalog.json` from disk.",
    "",
    `Every file a build or an app includes adds to its size: these ${status.files} files are ${formatBytes(status.bytes)}. For a long list, include only the clips the app shows, or serve the clips from URLs${status.hosted ? " (the last section)" : " on storage of your own"}.`,
    "",
    "## How the clips play",
    "",
    "- Videos are H.264 (High profile) in MP4, 8-bit 4:2:0 (yuv420p), with no sound track. They are landscape and close to 16:9, and the exact size varies a little from clip to clip, so size the player at 16:9 and use `object-fit: contain` to show the whole frame.",
    "- Posters are WebP images of each clip's first frame, at the video's size.",
    "- Show the poster first, then play muted, looping and inline (`muted loop playsinline` on the web). With reduced motion on, or if a video fails, keep the poster.",
    "- H.264 MP4 plays in every current browser and on iOS and Android. Some test browsers are built without H.264, older Playwright Chromium builds among them: there the video fails with `MEDIA_ERR_SRC_NOT_SUPPORTED` (`DEMUXER_ERROR_NO_SUPPORTED_STREAMS`) and the app keeps its poster. That is the test browser, not the file. For a browser test that plays the clips, use an installed Chrome (`channel: \"chrome\"` in Playwright) or Safari.",
  ]
  if (status.missing.length)
    lines.push("", "## Not imported yet", "", ...status.missing.map((file) => `- \`${file.assetId}\`${file.slug ? ` (${file.slug})` : ""}: ${file.code}. ${file.next}`))
  if (status.hosted)
    lines.push("", "## Clips from URLs instead of files", "", status.hosted.summary, "", "You can also serve the files you own from storage of your own.")
  return `${lines.join("\n")}\n`
}
// The last run's status.json would read as this run's success: mark it, so whoever reports from it sees the failure.
// Synchronous, so it also runs on Ctrl-C and SIGTERM; written by a temporary file and a rename, as every file of a run.
function markFailed(reason) {
  const file = path.join(IMPORT_DIR, "status.json")
  // Only the importer's own status.json is ever marked. With none (a first run), one is written only when this run left
  // a file in a clips folder, so the next run finds it.
  const found = ownFile(file, ownStatus)
  if (found.foreign || (!found.own && !clipsTouched))
    return
  const status = found.own ? found.data : { generatedBy: MARKER }
  const note = !LAST_CATALOG && writtenSoFar === "nothing"
    ? "This run stopped before writing catalog.json, and no run has finished here yet."
    : {
        nothing: "This run stopped before writing; catalog.json and the rest of this file are from the last run that finished.",
        catalog: "This run stopped after writing catalog.json; the rest of this file is from the last run that finished.",
        status: "This run stopped after writing catalog.json and this file.",
      }[writtenSoFar]
  const folder = ASSETS_FROM_CATALOG || "."
  // assetsDir: the folder this run placed clips in, so the next plain run carries on there instead of moving back. A run
  // that placed none keeps the folder an earlier stopped run named, and redirects nothing.
  const assetsDir = clipsPlaced ? folder : recordedFolder(status.lastRunFailed?.assetsDir)
  status.lastRunFailed = { at: new Date().toISOString(), reason: redact(withoutPaths(reason)).replace(/\s+/g, " ").trim().slice(0, 300), note, ...(assetsDir ? { assetsDir } : {}) }
  // folders: where later runs look for unused files. A folder this run left a file in (a partial one too) is one of them.
  if (clipsTouched)
    status.folders = [...new Set([...(Array.isArray(status.folders) ? status.folders.filter((value) => recordedFolder(value)) : []), folder])]
  // A name of its own: the write of status.json that just failed may have left its temporary file.
  const temp = `${file}.${RUN_ID}.mark.part`
  try {
    writeFileSync(temp, redact(`${JSON.stringify(status, null, 2)}\n`), { flag: "wx" })
    renameSync(temp, file)
  }
  catch {
    // The mark is a courtesy: a run that cannot write it has already said why it stopped.
  }
}

const INSTALL = process.argv.slice(2).includes("--install")
if (!INSTALL) {
  for (const [signal, code, name] of [["SIGINT", 130, "Ctrl-C"], ["SIGTERM", 143, "SIGTERM"]]) {
    process.on(signal, () => {
      say(`MoveKit import stopped: ${name}.`)
      markFailed(`stopped by ${name}`)
      process.exit(code)
    })
  }
}

;(INSTALL ? install() : main()).catch((error) => {
  process.exitCode = 1
  // Refused before anything was read from the server or written: two lines, and nothing changed, status.json included.
  if (error instanceof ImportRefused) {
    say(error.lines.join("\n"))
    return
  }
  const reason = withoutPaths(error instanceof Error ? error.message : String(error))
  say(`MoveKit ${INSTALL ? "install" : "import"} stopped: ${reason}`)
  if (!INSTALL)
    markFailed(reason)
})
