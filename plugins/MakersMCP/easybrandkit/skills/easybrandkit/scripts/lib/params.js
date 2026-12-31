"use strict";

// The options as one JSON object, so that a program or an assistant starts
// the kit with no value from outside on its command line, where every user
// of the machine can read it in /proc and an assistant's shell would expand
// it (the owner's rule of 2026-11-23). Three spellings, each alone on the
// command line:
//
//   --params -             reads the object from stdin, to its end
//   --params-once <file>   reads it from a file, and removes the file once
//                          the kit has taken its parameters, before any work
//   --params <file>        reads it from a file, and keeps the file
//
// The object's members are the kit's options, each by its flag's name
// without the two dashes, and what its command line gives without a flag.
// The kit's main reads them into the record its command line's words fill,
// and one check builds the options from that record, so a value here never
// goes back through a reader of words: it hands takeParams() that check.
//
// This file is the same in every kit of MakersMCP but for KIT and HOW
// below. What a kit gives it, and does around it:
//
// (a) ./errors, exporting ArgumentError(message), the error of a wrong
//     argument, and notFile(stat), what a file is that is no regular file
//     or folder in words, for a stat of bigints (its methods, as
//     isFIFO(), work on one; arithmetic on stat.mode throws); this file
//     never reads an error's exit code, so a kit keeps its own. And
//     ./links, the same file in every kit.
// (b) paramsForm(argv, valued) with the kit's options that take the next
//     word as their value, a Set, an empty one where it has none; and
//     spellingAt(argv, valued), which tells a run of the parameters even
//     where paramsForm() threw, so its refusal comes without the usage of
//     the flags.
// (c) to takeParams(), a take() that is synchronous, checks the values'
//     forms only (a check that opens nothing, an address's form among
//     them), throws Error objects that carry no `told` or `missing`, and
//     sets the kit's own json switch from the object it is given.
// (d) once takeParams() resolves, and a --params-once file is gone: the
//     checks of the world (a file's presence or kind, a folder, a lock, a
//     program, the network), every message from then on through
//     removedWords(), and the kit's own listeners for SIGINT, SIGTERM and
//     SIGHUP, as takeParams() holds those signals across the removal and
//     sends the first that came again once it is over, which a listener
//     there before would hear twice.
// (e) every message printed with its control characters escaped: this file
//     cuts a file's name and the other words of a command line but leaves
//     their characters as they are, and JSON.stringify leaves C1, DEL and
//     the bidi controls raw.
// (f) first thing in main, before any write: listeners for 'error' on
//     process.stdout and process.stderr that throw nothing, so a reader
//     gone (EPIPE), a terminal gone (EIO) or a full disk (ENOSPC) ends
//     the run with its own exit code and no trace of Node's; touching
//     both streams makes a pipe's descriptor non-blocking, as writeAll()
//     needs to give up. writeAll() cannot give up on a descriptor that
//     stays blocking: a terminal (one stopped by Ctrl-S holds it), a file
//     and a pipe on Windows.
// (g) none of the old API: readParams, fileFate, refusalWords, err.form
//     and err.once are gone.
// (h) main ends by process.exitCode and return, never by process.exit()
//     after writing, which cuts what a pipe has not taken yet (64 KiB);
//     endInTime() once main is over ends the process 10 s after a reader
//     that takes none of it last took any; and a signal handler that must
//     end at once writes through writeAll().

const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const { ArgumentError, notFile } = require("./errors");
const { linkOnWay } = require("./links");

// The kit, as the messages name it, and an example of its parameters.
const KIT = "easybrandkit";
const HOW = 'give the parameters as one JSON object, like {"url": "https://acme.com", "out": "brand/acme"}';

// The bounds of a read: 64 MiB, and for stdin 120 s to its end, as the kit
// never waits for input without end (kit lessons 7.27). A test sets them
// lower through a preload.
const LIMITS = { bytes: 64 * 1048576, wait: 120000 };
const LONGEST_TIMER = 2 ** 31 - 1;
const SPELLINGS = new Set(["--params", "--params-once"]);
// The deepest lists and objects nest in the parameters, the most members
// their object holds and the most values in all, each string, number,
// true, false, null, list and object one: no kit's go past two levels (an
// object that holds a list), past 64 members or near 65,536 values.
// JSON.parse of 60 MB of brackets took 15 s and 3.2 GB before the
// refusal, of 64 MiB of 5.2 million members 27 s and 1.56 GB (musicfit's
// verify), and of a list of 20 million empty objects 22 s and 1.9 GB.
const DEEPEST = 8;
const MEMBERS = 64;
const VALUES = 65536;

// A value as a message shows it: on one line, cut at a code point after
// `most` characters, so a value of a megabyte prints no megabyte. Only the
// head of a long value is split into code points: twice `most` code units
// and two hold more than `most` code points, whole but for the last, so a
// value of 60 MB is never spread whole to show a hundred characters.
function cut(value, most = 100) {
  const text = String(value);
  const chars = Array.from(text.length > 2 * most + 2 ? text.slice(0, 2 * most + 2) : text);
  return chars.length > most ? `${chars.slice(0, most).join("")}...` : chars.join("");
}

// A path cut the other way round: its end tells which folder it is.
function cutFront(at, most = 100) {
  const chars = Array.from(at);
  return chars.length > most ? `...${chars.slice(-most).join("")}` : at;
}

// A value JSON.parse gave, as JSON.stringify writes it and cut as above.
// Only the head is written: each text and each name to the code units cut
// takes in, and no further member once the writing is past them, so a list
// or an object of 60 MB is never written whole to be cut.
function cutJson(value, most = 100) {
  const room = 2 * most + 2;
  const quoted = (text) => JSON.stringify(text.length > room ? text.slice(0, room) : text);
  let out = "";
  const write = (v) => {
    if (typeof v === "string") out += quoted(v);
    else if (Array.isArray(v)) {
      out += "[";
      for (let i = 0; i < v.length && out.length <= room; i++) {
        if (i) out += ",";
        write(v[i]);
      }
      out += "]";
    } else if (v !== null && typeof v === "object") {
      out += "{";
      let first = true;
      for (const name in v) {
        if (out.length > room) break;
        if (!Object.hasOwn(v, name)) continue;
        out += `${first ? "" : ","}${quoted(name)}:`;
        first = false;
        write(v[name]);
      }
      out += "}";
    } else out += JSON.stringify(v);
  };
  write(value);
  return cut(out, most);
}

// What else stood on the command line, each word quoted as JSON writes it,
// so its spaces and its control characters show.
function others(words) {
  const shown = words.slice(0, 6).map((w) => JSON.stringify(cut(w, 60)));
  const more = words.length - shown.length;
  const all = more > 0 ? [...shown, `${more} more`] : shown;
  return all.length <= 1 ? all.join("") : `${all.slice(0, -1).join(", ")} and ${all[all.length - 1]}`;
}

// Where the command line holds one of the three spellings, before any "--"
// and not as the value of an option before it (`valued` holds the options
// that take the next word as their value): its index, else -1.
function spellingAt(argv, valued) {
  for (let i = 0; i < argv.length; i++) {
    const word = argv[i];
    if (word === "--") break;
    const eq = word.indexOf("=");
    if (SPELLINGS.has(word.startsWith("--") && eq > 0 ? word.slice(0, eq) : word)) return i;
    if (valued.has(word)) i++;
  }
  return -1;
}

// The spelling the command line holds, as spellingAt finds it: { flag,
// value }, else null. With one of them nothing else may stand on the
// command line.
function paramsForm(argv, valued) {
  const at = spellingAt(argv, valued);
  if (at < 0) return null;
  const word = argv[at];
  const eq = word.indexOf("=");
  const flag = eq > 0 ? word.slice(0, eq) : word;
  const value = eq > 0 ? word.slice(eq + 1) : argv[at + 1];
  // A separate value that reads as an option is none, as for every option.
  if (value === undefined || value === "" || (eq < 0 && /^--[a-z]/.test(value))) throw new ArgumentError(`${flag} needs a value: ${flag === "--params" ? "the file that holds the parameters, or \"-\" to read them from stdin" : "a file that holds the parameters"}`);
  const rest = [...argv.slice(0, at), ...argv.slice(at + (eq > 0 ? 1 : 2))];
  if (rest.length) {
    const refusal = `${flag} takes nothing else on the command line, and ${others(rest)} ${rest.length === 1 ? "was" : "were"} given with it: put every option in the parameters`;
    // A --params-once file there is left as it was, and the refusal says so.
    throw new ArgumentError(flag === "--params-once" && there(value) ? leftWords(refusal, value) : refusal);
  }
  if (flag === "--params-once" && value === "-") throw new ArgumentError("--params-once takes a file, which it removes once it takes the parameters; --params - reads the parameters from stdin");
  return { flag, value };
}

// A refusal with what became of a --params-once file said at its end, in
// the words that follow ", and": where it ends a sentence, before its
// period; after a value cut() ends with "...", after the dots, whole; and
// where such a value ends a sentence, its own period after them, as
// "999....", between the dots and the period, which ends the words.
const andSaid = (message, words) => (message.endsWith(".") && (!message.endsWith("...") || message.endsWith("....")) ? `${message.slice(0, -1)}, and ${words}.` : `${message}, and ${words}`);
const leftWords = (message, file) => andSaid(message, `${cut(file)} was left as it was`);

// Whether a name gives a file, of any kind, that the kit could leave or
// remove.
function there(file) {
  try {
    return Boolean(fs.lstatSync(file, { throwIfNoEntry: false }));
  } catch {
    return false;
  }
}

const mib = (bytes) => `${Math.round(Number(bytes) / 1048576)} MiB`;

// Bytes as UTF-8 text, as JSON is, or null where they are not: a decoder
// that refuses what it cannot read, where toString() puts U+FFFD in its
// place, so a name in another encoding never reads as another name.
function utf8(bytes) {
  try {
    return new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(bytes);
  } catch {
    return null;
  }
}
const seconds = (ms) => `${Math.round(ms / 100) / 10} s`;

// stdin to its end, as text: refused when it is a terminal, which no
// program writes the parameters to, past `bytes`, and when it has not ended
// within `wait`.
function readInput(limits = LIMITS) {
  if (require("node:tty").isatty(0)) return Promise.reject(new ArgumentError("--params - reads the parameters from stdin, and stdin is a terminal here: pipe them in, or give them in a file with --params-once or --params"));
  return new Promise((resolve, reject) => {
    const input = process.stdin;
    const chunks = [];
    let got = 0;
    let done = false;
    const end = (err, text) => {
      if (done) return;
      done = true;
      clearTimeout(timer);
      input.removeAllListeners("data");
      input.destroy();
      if (err) reject(err);
      else resolve(text);
    };
    const timer = setTimeout(() => end(new ArgumentError(`--params - read no end of stdin in ${seconds(limits.wait)}, and ${KIT} waits for no input without end: write the parameters and close stdin`)), Math.min(limits.wait, LONGEST_TIMER));
    input.on("data", (chunk) => {
      got += chunk.length;
      if (got > limits.bytes) return end(new ArgumentError(`--params - read more than ${mib(limits.bytes)} on stdin, more than any parameters may hold`));
      chunks.push(chunk);
    });
    input.on("end", () => {
      const text = utf8(Buffer.concat(chunks));
      end(text === null ? new ArgumentError(`What --params - read on stdin is not UTF-8 text: ${HOW}`) : null, text);
    });
    input.on("error", (err) => end(new ArgumentError(`--params - could not read stdin (${why(err)})`)));
  });
}

// What the system said of a file it would not give or take away, in words,
// never a bare code. A loop of links met on the way to a name, as a look
// at the name itself (lstat) meets it, is told from a link at the name, as
// opening it without following one is refused.
const WORDS = {
  ENOENT: "no such file",
  ENOTDIR: "no such file",
  ENAMETOOLONG: "its path or a name in it is too long",
  EACCES: "permission denied",
  EPERM: "permission denied",
  EISDIR: "it is a folder",
  EROFS: "the disk is read-only",
  EBUSY: "it is in use",
  ETXTBSY: "it is in use",
  EIO: "it gave an input or output error",
  EINVAL: "it cannot be read as a file",
  EAGAIN: "it would have to be waited for",
  ENXIO: "no device or reader is there",
  EOVERFLOW: "it is too large to read",
  EMFILE: "too many files are open",
  ENFILE: "too many files are open",
  ENOSPC: "no space is left on the disk",
  EDQUOT: "the disk quota is used up",
};
const why = (err, onPath = false) => (err.code === "ELOOP" ? (onPath ? "its path goes round through links" : "it is a link") : WORDS[err.code] || (err.code ? `the system refused it (${err.code})` : String(err.message)));

// A refusal of a file the system would not give. Where no file was found
// at the name, as when the first look at it fails, it is `missing`, and the
// refusal claims nothing of what became of a file there.
const cannotRead = (err, file, { onPath = false } = {}) => Object.assign(new ArgumentError(`Cannot read ${cut(file)}: ${why(err, onPath)}`), { missing: onPath || err.code === "ENOENT" || err.code === "ENOTDIR" });

// Why --params-once takes no file at this name, or null: a link on its way
// leads out of the folder the kit runs in, or another user put it there, or
// its end cannot be told (links.js). A project can bring such a link, and
// through it the run removed a file wherever the link leads. What is judged is
// the path that path.resolve() makes of the name. Where a ".." comes after a
// link, the system goes up from the folder the link leads to and can find
// another file than that path names: `stat` is the look at the one it finds.
const FILE = { itself: "the file it leads to", real: "the file by its real path", other: "a file that is not below it", whole: "the file by a whole path" };
function ledAway(file, stat) {
  let link = linkOnWay(file, { kit: KIT, shown: cut });
  if (!link && file.split(path.sep === "\\" ? /[\\/]/ : "/").includes("..")) {
    let judged = null;
    try {
      judged = fs.lstatSync(path.resolve(file), { bigint: true });
    } catch {
      // Nothing is there, or nothing this user may look at.
    }
    if (!judged || !oneFile(judged, stat)) link = { why: 'a ".." in its path comes after a link, so it is another file than the path reads as', give: "real" };
  }
  return link && `is not read, as the flag removes the file it takes: ${link.why}, and ${cut(file)} was left as it was: give ${FILE[link.give]}, or keep it with --params`;
}

// Whether two looks at a file, both of bigints, are at one and the same: by its
// number and its disk. A look by the name gives no disk (0) where Node 22.12 to
// 22.16, 24.0 and 24.1 run on Windows 11, and one at the open file does: there
// the number tells alone.
const oneFile = (a, b) => a.ino === b.ino && (a.dev === b.dev || !a.dev || !b.dev);

// A file of parameters, read as a regular file of the user who runs the
// kit, without following a link and without waiting (kit lessons 3.2): a
// link, a folder, a named pipe, a socket, a device, a file another user owns
// and one past `bytes` are refused before any read. The rules are checked on
// the name, for their words, and again on the descriptor opened, which ties
// them to the file read: a disk gives a removed file's inode number to the
// next file made, so a file put at the name between the look and the open
// can have the same dev and ino. Every stat is a bigint, as an NTFS file id
// can pass 2 ** 53. On Windows a file has no owner the kit can tell, and
// that check is left out. Returns { text, fd, stat }, `stat` the
// descriptor's at the read: with `keep`, as for --params-once, the
// descriptor stays open for removeFile() and the caller closes it; else it
// is closed and fd is null.
function readFile(flag, file, limits = LIMITS, keep = false) {
  const named = `${flag} ${cut(file)}`;
  const uid = typeof process.getuid === "function" ? BigInt(process.getuid()) : null;
  const rules = (stat) => {
    if (stat.isDirectory()) throw new ArgumentError(`${named} is a folder, not a file`);
    const kind = notFile(stat);
    if (kind) throw new ArgumentError(`${named} is ${kind}, not a file`);
    if (uid !== null && stat.uid !== uid) throw new ArgumentError(`${named} belongs to another user: ${KIT} reads parameters only from a file of the user it runs as`);
    if (stat.size > BigInt(limits.bytes)) throw new ArgumentError(`${named} holds ${stat.size} bytes, more than the ${mib(limits.bytes)} any parameters may hold`);
  };
  let before;
  try {
    before = fs.lstatSync(file, { bigint: true });
  } catch (err) {
    throw cannotRead(err, file, { onPath: true });
  }
  if (before.isSymbolicLink()) throw new ArgumentError(`${named} is a link: give the file itself, which a link could lead away from`);
  rules(before);
  // Asked once: the file opened below is the one looked at above, and
  // removeFile() takes away no other, whatever comes on the way after this.
  const led = keep ? ledAway(file, before) : null;
  if (led) throw Object.assign(new ArgumentError(`${named} ${led}`), { told: true });
  const { O_RDONLY, O_NOFOLLOW = 0, O_NONBLOCK = 0 } = fs.constants;
  let fd;
  try {
    fd = fs.openSync(file, O_RDONLY | O_NOFOLLOW | O_NONBLOCK);
  } catch (err) {
    throw cannotRead(err, file);
  }
  let kept = false;
  try {
    // The file opened is the one looked at, or another put in its place,
    // and it keeps the rules itself.
    const stat = fs.fstatSync(fd, { bigint: true });
    if (!oneFile(stat, before)) throw new ArgumentError(`${named} changed while it was opened, so it is not read`);
    rules(stat);
    // Read to its end, one byte past the bound at most: a file that grew
    // past it since it was looked at is refused as one that was past it.
    const chunks = [];
    let got = 0;
    for (;;) {
      const buf = Buffer.alloc(Math.min(65536, limits.bytes + 1 - got));
      if (!buf.length) break;
      let n;
      try {
        n = fs.readSync(fd, buf, 0, buf.length, null);
      } catch (err) {
        throw cannotRead(err, file);
      }
      if (!n) break;
      chunks.push(buf.subarray(0, n));
      got += n;
    }
    if (got > limits.bytes) throw new ArgumentError(`${named} holds more than the ${mib(limits.bytes)} any parameters may hold`);
    const text = utf8(Buffer.concat(chunks));
    if (text === null) throw new ArgumentError(`${named} is not UTF-8 text: ${HOW}`);
    kept = keep;
    return { text, fd: keep ? fd : null, stat };
  } finally {
    if (!kept) closeQuietly(fd);
  }
}

// A descriptor closed, where a close that fails, as on a disk that has
// gone, says nothing: the run's own words, a refusal or the parameters
// taken, are what it says.
function closeQuietly(fd) {
  try {
    fs.closeSync(fd);
  } catch {
    // Nothing to say of it.
  }
}

// --params-once's file, removed once the kit has taken its parameters, by a
// way that holds on any disk however it removes an open file. The
// descriptor read from is held from the read to the end, which keeps the
// file's inode taken, so no file made meanwhile can have its number.
//
// 1. The name must still give the file held, and the file be as it was
//    read (`read`, the descriptor's stat then): its one name (a hard link
//    would keep the parameters once this one went), its size and its times
//    (a file written anew in place keeps its inode). The name is looked at
//    for itself, as a disk that hides a removed open file, as FUSE does,
//    keeps its count of names at 1.
// 2. The name is moved aside, by rename(), to a private name in the same
//    folder that nobody can guess or make first: `.<name>.params-` and 32
//    hex digits of crypto.randomBytes, drawn again while a file has it, as
//    rename() replaces a name that is there; <name> is the file's name cut
//    to 32 bytes of UTF-8 at a character, so the private name, 73 bytes at
//    most, stays within every disk's bound (255 bytes, eCryptfs's 143).
// 3. What the private name holds is looked at, and removed only where it is
//    the file held: a regular file of its dev and ino, one name, and the
//    size and the time of its contents read (its change time moves with
//    the rename). Whatever took the name in any instant before the rename
//    is what was moved aside, and nothing is removed but the file read.
// 4. Anything else is put back with link() (a symbolic link on a Mac with
//    symlink()), never rename(): both fail where the name is taken again, so
//    a file someone put there meanwhile is never replaced; then the private
//    name is removed. Where that fails (the name taken again, a folder,
//    which takes no link, or a disk without hard links, as FAT and exFAT),
//    what was moved aside stays at the private name, and the refusal says
//    so; where the private name holds nothing any more, the refusal says the
//    file was taken away.
//
// SIGINT, SIGTERM and SIGHUP are held from just before the move to just
// after the removal or the link back (`signals`), and acted on then as the
// kit's own stop, as a kill in that instant would leave the parameters
// under the private name (README and the skill say what such a file is).
// What changes at the private name between that look and the removal is
// out of reach of any look; its name is unguessable, so only a program
// that watches the folder can find it. Nothing is read after the removal:
// a disk that keeps an open file under a hidden name until it is closed,
// as FUSE does (.fuse_hidden) and NFS (.nfs), still counts its name then,
// and the caller closes the descriptor right after, which takes it away.
// Windows: Node opens a file with FILE_SHARE_DELETE, so an open file can be
// renamed and removed there, NTFS gives hard links and a file id as its
// ino (a bigint), and a file removed while open goes once it is closed; a
// step that fails there refuses the run and keeps the file, and nothing
// falls back to a removal that was not looked at.
// Each refusal is `told`, as takeParams adds nothing, and claims only what
// is so: "left as it was" where the name gives what was there.
function removeFile(flag, file, fd, read, signals = { hold() {} }) {
  const named = `${flag} ${cut(file)}`;
  const refuse = (words) => Object.assign(new ArgumentError(`${named} ${words}`), { told: true });
  const left = `${cut(file)} was left as it was`;
  const advice = ": --params-once removes its file once it takes the parameters, so give one in a folder you may write to, or keep the file with --params";
  const cannot = (err) => `could not be removed (${why(err)}), so the run is refused`;
  const gone = "was taken away while it was read, so the run is refused";
  const changed = `changed while it was read, so the run is refused`;
  const linked = "has another name too, a hard link or the short DOS name Windows gives a long name on NTFS, which would keep the parameters once this name went, so the run is refused";
  const anew = ": write the parameters to a new file, or keep this one with --params";
  const rewritten = "was changed while it was read, so the run is refused";
  const mine = (st) => oneFile(st, read);
  const asRead = (st) => st.size === read.size && st.mtimeNs === read.mtimeNs;
  // 1.
  const held = fs.fstatSync(fd, { bigint: true });
  let now;
  try {
    now = fs.lstatSync(file, { bigint: true });
  } catch (err) {
    // No file found at the name: nothing is said of what became of one.
    throw refuse(err.code === "ENOENT" || err.code === "ENOTDIR" ? gone : `could not be looked at again (${why(err, true)}), so the run is refused`);
  }
  if (!mine(now)) throw refuse(`${changed}, and ${left}`);
  if (held.nlink !== 1n) throw refuse(`${linked}, and ${left}${anew}`);
  if (!asRead(held) || held.ctimeNs !== read.ctimeNs) throw refuse(`${rewritten}, and ${left}`);
  // 2.
  const dir = path.dirname(file);
  let base = "";
  for (const c of path.basename(file)) {
    if (Buffer.byteLength(base + c) > 32) break;
    base += c;
  }
  let aside = null;
  for (let tries = 0; tries < 8 && aside === null; tries++) {
    const name = path.join(dir, `.${base}.params-${crypto.randomBytes(16).toString("hex")}`);
    if (!there(name)) aside = name;
  }
  if (aside === null) throw refuse(`could not be moved aside to be removed, so the run is refused, and ${left}`);
  signals.hold();
  try {
    fs.renameSync(file, aside);
  } catch (err) {
    throw refuse(err.code === "ENOENT" || err.code === "ENOTDIR" ? gone : `${cannot(err)}, and ${left}${advice}`);
  }
  // 3.
  const away = `the name ${path.basename(aside)} beside it`;
  let got;
  try {
    got = fs.lstatSync(aside, { bigint: true });
  } catch (err) {
    throw refuse(err.code === "ENOENT" ? gone : `could not be looked at once moved aside (${why(err)}), so the run is refused, and what was at its name was left under ${away}`);
  }
  const words = !mine(got) ? changed : got.nlink !== 1n ? linked : !asRead(got) ? rewritten : null;
  if (words === null) {
    try {
      fs.unlinkSync(aside);
      return;
    } catch (err) {
      // Not removed: put back, as anything else is, where a file gone from
      // the private name meanwhile is said as taken away.
      return putBack(cannot(err), advice);
    }
  }
  return putBack(words, words === linked ? anew : "");
  // 4.
  function putBack(said, after = "") {
    try {
      // On a Mac link() goes through a symbolic link and gives what it leads
      // to the name: there the link is made again with its text, which fails
      // where the name is taken, as link() does.
      if (process.platform === "darwin" && got.isSymbolicLink()) fs.symlinkSync(fs.readlinkSync(aside, { encoding: "buffer" }), file);
      else fs.linkSync(aside, file);
    } catch (err) {
      // Nothing at the private name: nothing is said of a file.
      if (err.code === "ENOENT") throw refuse(gone);
      // A disk without hard links, FAT or exFAT, refuses a link with EPERM
      // on Linux, ENOTSUP on macOS and, on Windows, ERROR_INVALID_FUNCTION,
      // which Node gives as EISDIR: said so where what is aside is a file,
      // never "it is a folder".
      const noLinks = !got.isDirectory() && ["EPERM", "EISDIR", "ENOTSUP", "EOPNOTSUPP"].includes(err.code);
      throw refuse(`${said}, and what was at its name was left under ${away}${err.code === "EEXIST" ? ", as the name was taken again meanwhile" : `, as it could not be linked back (${noLinks ? "the disk takes no hard links, as FAT and exFAT disks do not" : why(err)})`}${after}`);
    }
    try {
      fs.unlinkSync(aside);
    } catch {
      // Both names stay, the file back at its own.
    }
    throw refuse(`${said}, and ${left}${after}`);
  }
}

// What one pass over a text that starts as an object tells before
// JSON.parse meets it: "nested" when it nests its lists and objects more
// than `deepest` levels, "members" when the object holds more than `most`
// members, told by the colons on its first level, "values" when it holds
// more than `values` values in all, each string, number, true, false,
// null, list and object one, else null. A list or an object counts the
// values in it by its commas and by its first value, so the count is the
// values JSON.parse would make of the text. A bracket, a comma or a colon
// inside a string counts for nothing, and an escaped quote or backslash
// ends no string: a string is passed over to its next quote by indexOf,
// while no backslash stands before that quote, and from its first
// backslash on character by character, each escape two characters at a
// time. The next backslash, once found, is kept until the pass is beyond
// it, so each character is looked at once or twice, and a string of 60 MB
// takes tens of milliseconds, of escaped quotes about a hundred.
function outOfBounds(text, deepest = DEEPEST, most = MEMBERS, values = VALUES) {
  const n = text.length;
  let depth = 0;
  let members = 0;
  let count = 1;
  let fresh = false;
  let slash = -2;
  // The closing quote of the string that opens at `i`, or -1 where it has
  // none, which JSON.parse refuses.
  const close = (i) => {
    const quote = text.indexOf('"', i + 1);
    if (quote < 0) return -1;
    if (slash !== -1 && slash <= i) slash = text.indexOf("\\", i + 1);
    if (slash === -1 || slash > quote) return quote;
    for (let k = slash; k < n; k++) {
      const c = text.charCodeAt(k);
      if (c === 0x5c) k++;
      else if (c === 0x22) return k;
    }
    return -1;
  };
  for (let i = 0; i < n; i++) {
    const c = text.charCodeAt(i);
    if (c === 0x20 || c === 0x0a || c === 0x0d || c === 0x09) continue;
    if (c === 0x5d || c === 0x7d) {
      depth--;
      fresh = false;
      continue;
    }
    // The first value in a list or an object just opened.
    if (fresh) {
      fresh = false;
      if (++count > values) return "values";
    }
    if (c === 0x22) {
      i = close(i);
      if (i < 0) return null;
    } else if (c === 0x5b || c === 0x7b) {
      if (++depth > deepest) return "nested";
      fresh = true;
    } else if (c === 0x2c) {
      if (++count > values) return "values";
    } else if (c === 0x3a && depth === 1 && ++members > most) return "members";
  }
  return null;
}

// The text read, as one JSON object: anything but an object at its top is
// refused at once, a list without a parse, as no parameters are a list or
// a single value, and an object that nests deeper than any parameters go,
// or holds more members or values than any have, before JSON.parse, so
// JSON.parse never makes more than VALUES values of the parameters; a text
// that is no JSON is refused by JSON.parse, in words that quote none of it.
function parsed(text, source) {
  const body = text.replace(/^\ufeff/, "");
  const first = /\S/.exec(body);
  if (first && first[0] === "[") throw new ArgumentError(`${source} holds a list, not one JSON object: ${HOW}`);
  if (first && first[0] === "{") {
    const over = outOfBounds(body);
    if (over === "nested") throw new ArgumentError(`${source} is nested more than ${DEEPEST} levels deep, deeper than any parameters go`);
    if (over === "members") throw new ArgumentError(`${source} holds more than ${MEMBERS} members, more than any parameters have`);
    if (over === "values") throw new ArgumentError(`${source} holds more than ${VALUES.toLocaleString("en-US")} values, more than any parameters have`);
  }
  let value;
  try {
    value = JSON.parse(body);
  } catch {
    // Its own words quote the text, which is the user's: they are left out.
    throw new ArgumentError(`${source} is not JSON: ${HOW}`);
  }
  if (value === null || typeof value !== "object" || Array.isArray(value)) throw new ArgumentError(`${source} holds ${value === null ? "null" : Array.isArray(value) ? "a list" : `a ${typeof value}`}, not one JSON object: ${HOW}`);
  return value;
}

// The parameters one of the three spellings gives, read as one object and
// handed to `take`, the kit's own check of them (its readObject and build),
// whose result this returns. --params-once removes its file only once
// `take` has taken the parameters, with no work between, so a file that
// holds none the kit takes, as a video or a JSON file the kit wrote and the
// user edited, given there by mistake, is left as it was, and every
// refusal of such a run up to the removal says so: "..., and <file> was
// left as it was". stdin that held nothing, or nothing but white space, is
// said to, as a program that wrote no parameters needs to hear (a closed
// stdin reads as an empty one, as Node gives it /dev/null).
async function takeParams(form, take, limits = LIMITS) {
  const once = form.flag === "--params-once";
  let held = null;
  try {
    let text;
    let source;
    let stat = null;
    if (form.flag === "--params" && form.value === "-") {
      text = await readInput(limits);
      if (!text.trim()) throw new ArgumentError(`--params - read ${text ? "nothing but white space" : "nothing"} on stdin: ${HOW}`);
      source = "What --params - read on stdin";
    } else {
      ({ text, fd: held, stat } = readFile(form.flag, form.value, limits, once));
      source = `${form.flag} ${cut(form.value)}`;
    }
    const taken = take(parsed(text, source));
    if (once) {
      const signals = holdSignals();
      try {
        removeFile(form.flag, form.value, held, stat, signals);
      } finally {
        await signals.release();
      }
    }
    return taken;
  } catch (err) {
    if (once && !err.told && !err.missing) err.message = leftWords(err.message, form.value);
    throw err;
  } finally {
    // Closed at once: a disk that keeps a removed open file under a hidden
    // name, as FUSE and NFS do, takes it away now.
    if (held !== null) closeQuietly(held);
  }
}

// SIGINT, SIGTERM and SIGHUP held, from hold() on, by listeners that note
// the first that comes, so none ends the process in the instant of a
// removal; release(), a turn of the loop later, when Node has given any
// such signal to them, lets them go and sends the first noted to the
// process again, which the kit's own handler of it, or the default that
// ends the process, then acts on.
function holdSignals() {
  const held = [];
  let noted = null;
  return {
    hold() {
      for (const signal of ["SIGINT", "SIGTERM", "SIGHUP"]) {
        const note = () => {
          noted = noted || signal;
        };
        process.on(signal, note);
        held.push([signal, note]);
      }
    },
    async release() {
      if (!held.length) return;
      await new Promise((resolve) => setImmediate(() => setImmediate(resolve)));
      for (const [signal, note] of held) process.removeListener(signal, note);
      if (!noted) return;
      try {
        process.kill(process.pid, noted);
      } catch {
        // A system that sends no such signal: the run ends, stopped.
        process.exit(1);
      }
    },
  };
}

// A refusal or a failure after the parameters were taken, with what it
// says of a --params-once file, which is gone then: "..., and <file> was
// removed". Any other run's message is as it was.
const removedWords = (message, form) => (form && form.flag === "--params-once" ? andSaid(message, `${cut(form.value)} was removed`) : message);

// All of `text` written to `fd` where the process ends right after, as
// where a signal stops the run: a pipe that is full, as a reader that reads
// slowly leaves it, refuses a write with EAGAIN, and the rest was lost. It
// waits a little and writes on until all of it went, giving up only once
// the reader has taken nothing for `wait` ms, as one that never reads would
// hold the process without end. Gives whether all of it went. It gives up
// only on a descriptor that does not wait: Node makes a pipe's descriptor
// so only once process.stdout or process.stderr is first touched, so a
// kit touches both first thing in main (its EPIPE listeners do), or a
// write to a full pipe waits for the reader without end.
function writeAll(fd, text, wait = 10000) {
  const buf = Buffer.from(String(text));
  const pause = new Int32Array(new SharedArrayBuffer(4));
  let until = Date.now() + wait;
  for (let at = 0; at < buf.length; ) {
    try {
      at += fs.writeSync(fd, buf, at, buf.length - at);
      until = Date.now() + wait;
    } catch (err) {
      if (err.code !== "EAGAIN" || Date.now() > until) return false;
      Atomics.wait(pause, 0, 0, 5);
    }
  }
  return true;
}

// Where main ends by process.exitCode, with output still held for a reader
// that takes none of it: the process ends anyway once the reader has taken
// nothing for `wait` ms, as writeAll() gives up, where it would wait for
// the reader without end. What a stream has yet to write is told by its
// handle's write queue, which falls as a reader takes the bytes, and by
// what the stream itself holds; a timer that keeps nothing alive looks at
// them, and goes once all is written.
function endInTime(streams = [process.stdout, process.stderr], wait = 10000) {
  const state = () => streams.map((stream) => `${stream.writableLength}:${stream._handle ? stream._handle.writeQueueSize : ""}`).join(" ");
  let last = state();
  let since = Date.now();
  const timer = setInterval(() => {
    if (streams.every((stream) => !stream.writableLength)) return clearInterval(timer);
    const now = state();
    if (now !== last) {
      last = now;
      since = Date.now();
    } else if (Date.now() - since >= wait) process.exit();
  }, 200);
  timer.unref();
}

module.exports = { spellingAt, paramsForm, takeParams, removedWords, writeAll, endInTime, readInput, readFile, removeFile, oneFile, parsed, outOfBounds, why, cut, cutFront, cutJson, LIMITS, DEEPEST, MEMBERS, VALUES };
