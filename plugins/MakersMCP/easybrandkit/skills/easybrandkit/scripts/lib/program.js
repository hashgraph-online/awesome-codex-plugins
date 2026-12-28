"use strict";
// ─── a program a kit starts by its name ────────────────────────────────────
// A program a kit starts by a bare name, as ffmpeg, ffprobe, npx or a
// browser, is found here, once a run, and started by the whole path found:
// never by the bare name, which the system then looks up itself, where the
// program starts. On Windows libuv looks in the folder the program starts
// in before PATH, and a kit's programs start in the folder the user runs it
// from by default, which can hold files downloaded from anywhere; on Linux
// and macOS an empty entry of PATH, ".", or any other relative entry stands
// for that folder too. So a program of that name put there would run in its
// place.
//
// The rule:
// 1. A bare name is looked for only in PATH's absolute folders, in their
//    order: an empty entry, "." and every other relative one are passed over.
// 2. It is looked for once a run, and the program is started by the whole
//    path found (findProgram keeps what it found for each name and PATH; a
//    name found nowhere is looked for again).
// 3. On Windows each folder is looked in for the name as it is, where it has
//    an extension, and then for the name with .com and with .exe after it,
//    as libuv looks: from absolute folders only, never from the folder the
//    program starts in. Those are the files Node.js starts without a shell,
//    as a kit starts every program. A .bat or a .cmd, which PATHEXT names
//    too, takes a shell, so an ffmpeg.cmd is passed over for the ffmpeg.exe
//    after it; a kit that is to read one, as npx.cmd for the script it
//    starts, asks for it by its whole name.
// 4. A setting that names the program, as an override of the kit's, is taken
//    as a whole path, read as path.resolve leaves it; one with no folder in
//    it, a bare name, is looked up as above; and a path with a folder in it
//    that is not whole is refused, as it would be read from whatever folder
//    the program starts in (programPath).
// 5. What is said of a program not found, or of a setting refused, is the
//    kit's own: this file says only what it found.
// 6. The PATH a kit hands a program it starts holds PATH's absolute folders
//    alone (wholePath), so a program that starts another by its bare name,
//    as a wrapper script does, finds none in the folder it starts in.
//
// It holds nothing of any kit's but what it is given, so every kit takes it
// as it is.

const fs = require("fs");
const path = require("path");

// The path functions of `platform`'s system.
const pathOf = (platform) => (platform === "win32" ? path.win32 : path.posix);

// The folders the system looks in where PATH is not set at all, off Windows.
const OWN_FOLDERS = ["/usr/bin", "/bin"];

// PATH as the system holds it: on Windows its name takes any case. Where it
// is not set at all, off Windows, it is the system's own folders, where a
// program started by its bare name was found before it was looked up here;
// one set to nothing gives no folder.
function pathText(env, platform) {
  if (platform !== "win32") return String(env.PATH ?? OWN_FOLDERS.join(":"));
  const key = Object.keys(env).find((name) => name.toUpperCase() === "PATH");
  return String((key && env[key]) ?? "");
}

// On Windows a folder or a path from the root of a drive left unnamed, as
// \tools, is read by the system from the drive of the folder the program
// starts in, which can be another than the one the kit looked on: it is
// made whole here, on the drive of the folder the kit runs in (`cwd`, by
// default the process's, asked only here, as a folder removed under a
// process on Linux makes the asking fail), as path.win32.resolve makes it
// there, so the program started is the one the kit found. Where that
// folder has no drive, as on a system that only stands in for Windows, it
// is left as it is.
function onDrive(dir, platform, cwd) {
  if (platform !== "win32" || !/^[\\/](?![\\/])/.test(dir)) return dir;
  const { root } = path.win32.parse(path.win32.resolve(cwd ?? process.cwd()));
  return root.length > 1 ? path.win32.resolve(root, dir) : dir;
}

// The delimiter of PATH's entries: that of the system this runs on, or,
// judged for another platform, that platform's.
const delimiterOf = (platform) => (platform === process.platform ? path.delimiter : pathOf(platform).delimiter);

// PATH's entries as Windows reads them, as libuv walks them: an entry that
// starts with a double or a single quote runs to the next such quote, a ;
// inside among it, and then to the next ;, and loses a quote at its start
// and one at its end. Nothing else is taken off: a space is a letter of the
// entry, as " C:\bin", which libuv reads from the folder a program starts
// in, is no absolute folder.
function windowsEntries(text) {
  const entries = [];
  for (let end = 0, first = true; end < text.length; first = false) {
    if (!first || text[0] === ";") end += 1;
    const start = end;
    const quote = /["']/.test(text[start] || "") ? text.indexOf(text[start], start + 1) : start;
    const semi = quote < 0 ? -1 : text.indexOf(";", quote);
    end = semi < 0 ? text.length : semi;
    let from = start;
    let to = end;
    if (to === from) continue;
    if (/["']/.test(text[from])) from += 1;
    if (to > from && /["']/.test(text[to - 1])) to -= 1;
    entries.push(text.slice(from, to));
  }
  return entries;
}

// The folders a bare name is looked for in: PATH's absolute folders, in
// their order. On Windows a folder may stand in quotes (windowsEntries),
// and one from the root of a drive left unnamed is made whole on the drive
// of the folder the kit runs in (onDrive).
function folders({ env = process.env, platform = process.platform, cwd = null } = {}) {
  const p = pathOf(platform);
  const text = pathText(env, platform);
  const delimiter = delimiterOf(platform);
  return (delimiter === ";" ? windowsEntries(text) : text.split(delimiter))
    .filter((dir) => dir && p.isAbsolute(dir))
    .map((dir) => onDrive(dir, platform, cwd));
}

// The environment `env` for a program a kit starts, with PATH holding only
// its absolute folders (folders), after `first`, folders the kit puts ahead
// of them: a program that starts another by a bare name, as a browser's
// wrapper script starts readlink and a script that begins
// `#!/usr/bin/env node` starts node, then finds none in the folder it
// starts in, which an empty entry, "." or another relative one of PATH
// stands for. Where PATH holds no absolute folder it is /usr/bin and /bin
// off Windows, as a shell given an empty PATH looks in the folder it starts
// in, and one given none in its own list, which can end with "."; on
// Windows, which looks in that folder first all the same, it is left
// empty. On Windows PATH keeps the name `env` gives it, and a folder with a
// ; in it stands in double quotes.
function wholePath(env = process.env, { first = [], platform = process.platform, cwd = null } = {}) {
  const kept = folders({ env, platform, cwd });
  const all = [...first, ...(kept.length || platform === "win32" ? kept : OWN_FOLDERS)];
  const delimiter = delimiterOf(platform);
  const text = all.map((dir) => (delimiter === ";" && dir.includes(";") ? `"${dir}"` : dir)).join(delimiter);
  if (platform !== "win32") return { ...env, PATH: text };
  const key = Object.keys(env).find((name) => name.toUpperCase() === "PATH") || "Path";
  const out = {};
  for (const [name, value] of Object.entries(env)) if (name.toUpperCase() !== "PATH") out[name] = value;
  return { ...out, [key]: text };
}

// The names a program's name stands for: on Windows the name as it is,
// where it has an extension, and then the name with .com and with .exe
// after it, as libuv looks for what it starts, whatever PATHEXT holds;
// elsewhere the name alone.
function namesOf(name, { platform = process.platform } = {}) {
  if (platform !== "win32") return [name];
  return [...(path.win32.extname(name) ? [name] : []), `${name}.com`, `${name}.exe`];
}

// A name in a folder, joined by the folder's own separator: \ on Windows,
// but where the folder is written with / alone, and / elsewhere, where a \
// is a letter of the folder's name, its last one too.
function inFolder(dir, name, platform) {
  const windows = platform === "win32";
  const sep = windows && (dir.includes("\\") || !dir.includes("/")) ? "\\" : "/";
  return (windows ? /[\\/]$/ : /\/$/).test(dir) ? `${dir}${name}` : `${dir}${sep}${name}`;
}

// Each place a bare name is looked for, in order: every name of it
// (namesOf) in every folder (folders).
function placesOf(name, { env = process.env, platform = process.platform, cwd = null } = {}) {
  return folders({ env, platform, cwd }).flatMap((dir) => namesOf(name, { platform }).map((each) => inFolder(dir, each, platform)));
}

// Whether the system would start `file`: a file that is there, not a
// folder, that this user may run; on Windows, which has no such bit, a file
// that is there.
function runnable(file, platform = process.platform) {
  try {
    if (!fs.statSync(file).isFile()) return false;
    if (platform !== "win32") fs.accessSync(file, fs.constants.X_OK);
    return true;
  } catch {
    return false;
  }
}

// Whether `text` names a program by a bare name, with no folder in it.
function isBare(text, platform = process.platform) {
  return platform === "win32" ? !/[\\/]/.test(text) && !/^[A-Za-z]:/.test(text) : !text.includes("/");
}

// What findProgram has found, for each test of a place (accept), name and
// PATH: a program found is kept for the run, so the one a kit checked as it
// began is the one it starts. A name found nowhere is looked for again the
// next time, as one installed meanwhile is the one to start.
let found = new WeakMap();
const DEFAULT = (platform) => (file) => runnable(file, platform);

// The whole path of the program `name`, a bare name, or null: the first of
// its places (placesOf) that `accept` takes, by default the first the system
// would start (runnable). A kit that judges a program more closely, as one
// whose interpreter is not there, gives its own `accept`.
function findProgram(name, { env = process.env, platform = process.platform, accept = null, cwd = null } = {}) {
  const test = accept || DEFAULT(platform);
  const key = accept || DEFAULT;
  if (!found.has(key)) found.set(key, new Map());
  const kept = found.get(key);
  const at = [name, platform, ...folders({ env, platform, cwd })].join("\0");
  if (kept.has(at)) return kept.get(at);
  const file = placesOf(name, { env, platform, cwd }).find(test) || null;
  if (file) kept.set(at, file);
  return file;
}

// Forgets what findProgram found, as a test that puts programs in place
// between two looks needs.
function forgetPrograms() {
  found = new WeakMap();
}

// The program a setting names, or the program's own bare name where none is
// set (`value`): { file }, its whole path, the setting's own when it is a
// whole path, else the one its bare name finds; { relative: true } for a
// path with a folder in it that is not whole, which is refused, as it would
// be read from whatever folder the program starts in; { missing: true } for
// a bare name found in no folder of PATH. The setting's own path is given as
// path.resolve leaves it, as the kits gave it before they looked programs up
// here: /usr/bin/ffmpeg/, /usr//bin/ffmpeg and /opt/none/../../usr/bin/ffmpeg
// each name the file /usr/bin/ffmpeg, where the system finds none for the
// first and the last, and one of its folder's other programs is found beside
// it. On Windows it keeps the separators it is written with, a whole path
// from the root of a drive left unnamed is made whole on the drive of the
// folder the kit runs in (onDrive), and it is then the first of its names
// that is there (namesOf), as the system starts it, else the path as it is.
function programPath(value, { env = process.env, platform = process.platform, accept = null, cwd = null } = {}) {
  const text = String(value);
  if (isBare(text, platform)) {
    const file = findProgram(text, { env, platform, accept, cwd });
    return file ? { file } : { missing: true };
  }
  const p = pathOf(platform);
  if (!p.isAbsolute(text)) return { relative: true };
  const given = onDrive(text, platform, cwd);
  const plain = p.resolve(given);
  if (platform !== "win32") return { file: plain };
  const whole = given.includes("\\") ? plain : plain.replaceAll("\\", "/");
  return { file: namesOf(whole, { platform }).find((each) => fs.existsSync(each)) || whole };
}

module.exports = { findProgram, programPath, placesOf, folders, wholePath, namesOf, runnable, isBare, forgetPrograms };
