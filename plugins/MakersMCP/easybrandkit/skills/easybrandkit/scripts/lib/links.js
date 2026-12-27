"use strict";

// Whether the folder a run is to write in is reached through a link that can
// lead the run elsewhere, and whether it is still the folder it was, as the
// run goes on. The file is the same in every kit, and so is its test,
// test/links.test.js: a change to one is a change to all.

const fs = require("fs");
const path = require("path");

// The most links the system follows on one path: 32 on macOS, 40 on Linux.
const MOST_LINKS = process.platform === "darwin" ? 32 : 40;

// The folder the run was started in, or null where it is gone since.
function startFolder() {
  try {
    return process.cwd();
  } catch {
    return null;
  }
}

// Why a name cannot be read from the folder the run was started in, `start`, in
// the words that follow it, or null where it can: a name that is not UTF-8 is
// read as another one, which can be there too, and the system gives no path of a
// folder that is gone, nor of one with a path longer than it takes.
function nameless(start) {
  if (start !== null) return start.includes("\ufffd") && !same(start, ".") ? "has a name that is not UTF-8" : null;
  try {
    process.cwd();
  } catch (err) {
    if (err.code !== "ENOENT") return "has a path the system does not give";
  }
  return "is gone";
}

// A path as the system names it, every link in it followed, or as it is where
// the system gives no other: that of a folder below one this user may not
// look in, or one longer than the system takes.
function real(at) {
  try {
    return fs.realpathSync.native(at);
  } catch {
    return at;
  }
}

// What the system tells of a path, null where nothing is there, or undefined
// where it gives no look: what is below such a folder can be open all the
// same, on Windows and in a sandbox.
function told(look, at) {
  try {
    return fs[look](at, { bigint: true, throwIfNoEntry: false }) || null;
  } catch (err) {
    return err.code === "EACCES" || err.code === "EPERM" ? undefined : null;
  }
}

// With every link in it followed, or not one that is its last name.
const reached = (at) => told("statSync", at);
const there = (at) => told("lstatSync", at);

// Whether two looks are at one folder, by its disk and its number there.
const alike = (x, y) => x && y && x.ino && x.dev === y.dev && x.ino === y.ino;

// Whether two paths lead to one folder: by its numbers, or by its real path,
// where a disk gives no numbers or not the same ones each time. On Linux
// numbers that stay the same have the last word: a link in /proc can lead to
// a folder that has the real path of one here in another process's view of
// the disks.
function same(a, b) {
  const x = reached(a);
  const y = reached(b);
  if (!x || !y) return false;
  return alike(x, y) || ((process.platform !== "linux" || !alike(x, reached(a))) && real(a) === real(b));
}

// Whether this run knows only some of the machine's users by their numbers and
// all others by one, as in a sandbox that has this user alone.
function fewUsers() {
  try {
    return !/^\s*0\s+0\s+4294967295\s*$/.test(fs.readFileSync("/proc/self/uid_map", "utf8"));
  } catch {
    return process.platform === "linux";
  }
}

// Whether a link was put in its folder by one whose place that is, by the
// looks at both: this user, the system's own (root), or the user the folder
// belongs to, as a service that lays out a folder for the next run. Another
// user who may write in the folder, as in a shared one, is none of these.
// Windows names no user of a file.
function rightful(link, folder) {
  const user = Number(link.uid);
  if (typeof process.getuid !== "function" || user === process.getuid() || user === 0) return true;
  if (!folder || user !== Number(folder.uid)) return false;
  // That one number does not tell whose a link is where others may write.
  return !(user === 65534 && Number(folder.mode) & 0o22 && fewUsers());
}

// Whether a link is part of how the machine is laid out, for a run that is not
// root's own: one of root's in a folder that only root may write in. One that
// a container run as root left in a project is the project's, as is what this
// user clones or unpacks.
function laidOut(link, folder) {
  if (typeof process.getuid !== "function" || process.getuid() === 0 || Number(link.uid) !== 0) return false;
  return Boolean(folder) && Number(folder.uid) === 0 && !(Number(folder.mode) & 0o22);
}

// The text of a link, or null where it is not to be read or is not UTF-8: read
// as text that would name another place than the one its bytes lead to.
function textOf(link) {
  try {
    const bytes = fs.readlinkSync(link, { encoding: "buffer" });
    const text = bytes.toString("utf8");
    return Buffer.from(text, "utf8").equals(bytes) ? text : null;
  } catch {
    return null;
  }
}

// Every link the system goes through on its way down the whole path `target`,
// in its order, those another link's text leads through among them, as
// { met, seen, stuck }. Of each, `at` is the link, `look` the look at it,
// `home` the folder it is in, `to` where it leads in the end, null where the
// walk stopped on that way, `by` the part of `target` it was met at, and
// `below` says that the text of another link led to it. A place, as `home` and
// `to`, is its path, `at`, and the looks at the folders from the root down to
// it, `down`. `seen` is the last part of `target` the walk found, `by`, and
// the path it is at, `at`, or null. `stuck` is the part of `target` at a link
// that the system follows further than the walk can, else null.
// The walk goes name by name, as the system does. realpath() alone does not
// do: it names no link on the way, and it gives an error for a link that
// leads by a folder whose whole path is longer than the system takes, where
// the system goes all the same, by the few letters of each link's own text.
function linksTo(target) {
  const names = (text) => text.split(path.sep === "\\" ? /[\\/]/ : "/").filter(Boolean);
  const { root } = path.parse(target);
  const met = [];
  let seen = null;
  let at = root;
  let down = [there(root)];
  const place = () => ({ at, down: [...down] });
  let end = root.length;
  // What is still to walk, the next one last: a name, or the link whose text
  // ends there.
  const left = names(target.slice(root.length)).map((name) => {
    end = target.indexOf(name, end) + name.length;
    return { name, by: target.slice(0, end), below: false };
  }).reverse();
  while (left.length) {
    const { name, by, below, ends } = left.pop();
    if (ends) {
      ends.to = place();
      if (!below) seen = { by, at };
      continue;
    }
    if (name === ".") continue;
    if (name === "..") {
      at = path.dirname(at);
      if (down.length > 1) down.pop();
      continue;
    }
    const next = path.join(at, name);
    const look = there(next);
    // One that is not to be looked at is gone past, for the links below it:
    // where a link leads that way in the end is held against the system too.
    if (look ? !look.isSymbolicLink() : look === undefined && (!below || reached(by))) {
      at = next;
      down.push(look);
      if (look && !below) seen = { by, at };
      continue;
    }
    const text = look && met.length < MOST_LINKS ? textOf(next) : null;
    if (text === null) {
      // Nothing is there, or nothing the walk can go through. Where the system
      // finds nothing either, there is nothing to be led to: what is not there
      // is still to be made, or the end of a link that leads nowhere, which
      // the kit names in its own words.
      if (reached(by) === null) return { met, seen, stuck: null };
      return { met, seen, stuck: look || !met.length ? by : met[met.length - 1].by };
    }
    const link = { at: next, look, home: place(), to: null, by, below };
    met.push(link);
    left.push({ ends: link, by, below });
    const start = path.parse(text).root;
    for (const each of names(text.slice(start.length)).reverse()) left.push({ name: each, by, below: true });
    if (path.isAbsolute(text)) {
      at = path.resolve(at, start);
      down = [there(at)];
    }
  }
  return { met, seen, stuck: null };
}

// What a refusal has the user give in place of the folder it is about, by the
// name linkOnWay() has for it.
const INSTEAD = { itself: "the folder it leads to", real: "the folder by its real path", other: "a folder that is not below it", whole: "a whole path" };

// Why `kit` writes nothing to `dir` over a link, in the words that follow the
// folder's name in a refusal, or null.
function throughLink(dir, given) {
  const link = linkOnWay(dir, given);
  return link && `${link.why}: give ${INSTEAD[link.give]} as --out`;
}

// The same as { why, give }: the words, and the name INSTEAD has for what helps,
// for a kit that says it of something else than --out, as params.js does of the
// file that --params-once removes. A project or an archive can bring a
// link, which git, tar and unzip make as this user, and through it a run
// would write, and remove an earlier run's files, wherever it leads. So no
// folder is written to through a link at its own name, nor through one on its
// way that is in a folder the run knows and leads out of it, unless root laid
// the machine out so, nor through one another user put there, nor by a link
// that leads through one of these, nor by one whose end cannot be told. The
// folders the run knows are the one it was started in, those the files it is
// given are in and those it is given: a run started elsewhere, as an MCP
// server starts one, gets whole paths. Any other link on the way is the
// system's, this user's own or the folder owner's, as /tmp is on a Mac. One
// that leads nowhere is the kit's to name.
// What is judged is the whole path that path.resolve() makes of `dir`, so the
// run writes by that path alone. `start` is the folder the run was started
// in, null where it is gone, `files` are the paths of the user's files and
// folders the run reads, as they were given, and `shown` gives a path of the
// user's as the kit's messages show one.
function linkOnWay(dir, { kit, start = startFolder(), files = [], shown = (at) => at }) {
  const unread = path.isAbsolute(dir) ? null : nameless(start);
  if (unread) return { why: `it is named from the folder ${kit} runs in, which ${unread}`, give: "whole" };
  const whole = (at) => path.resolve(start || "", at);
  const target = whole(dir);
  const own = there(target);
  if (own && own.isSymbolicLink()) return { why: `it is a link, and ${kit} writes to no folder that is one`, give: "itself" };
  const named = (at) => shown(path.isAbsolute(dir) ? at : path.relative(start, at) || at);
  const refused = ({ by, below }, why) => ({ why: `${named(by)}, on its way, ${below ? "leads through" : "is"} a link ${why}`, give: "real" });
  const lost = (by) => ({ why: `${named(by)}, on its way, is a link ${kit} cannot follow to its end`, give: "other" });

  const known = [];
  const knows = (folder, as) => {
    if (known.some((one) => one.folder === folder)) return;
    const look = reached(folder);
    known.push({ folder, as, whole: real(folder), look: alike(look, reached(folder)) ? look : null });
  };
  if (start !== null) knows(start, `the folder ${kit} runs in`);
  for (const file of files) {
    if (start === null && !path.isAbsolute(file)) continue;
    const look = reached(whole(file));
    if (look && look.isDirectory()) knows(whole(file), `the folder ${shown(file)}`);
    knows(path.dirname(whole(file)), `the folder ${shown(file)} is in`);
  }
  // Those of them a place is in, or is: by its path, or by the folders above
  // it, as one folder can have two whole paths, on a disk that is in two
  // places or takes a name in capitals and small letters alike. A disk with no
  // numbers to tell a folder by has the real paths compared.
  const within = (at, { whole }) => at === whole || at.startsWith(whole.endsWith(path.sep) ? whole : whole + path.sep);
  const around = ({ at, down }) => known.filter((folder) => within(at, folder) || (folder.look ? down.some((look) => alike(look, folder.look)) : within(real(at), folder)));

  const { met, seen, stuck } = linksTo(target);
  // Told first, as Linux follows no other user's link in a folder like /tmp.
  const theirs = met.find(({ look, home }) => !rightful(look, home.down[home.down.length - 1]));
  if (theirs) return refused(theirs, "another user made");
  for (const link of met) {
    // One the walk stopped on the way of, which `stuck` speaks for.
    if (link.to === null) continue;
    // The end the walk came to is held against the one the system comes to.
    if (!same(link.at, link.to.at)) return lost(link.by);
    if (laidOut(link.look, link.home.down[link.home.down.length - 1])) continue;
    const into = around(link.to);
    const left = around(link.home).find((folder) => !into.includes(folder));
    if (left) return refused(link, `that leads out of ${left.as}`);
  }
  if (stuck !== null) return lost(stuck);
  // So is the last folder there is on the way, by the names after a link.
  return !met.length || !seen || same(seen.by, seen.at) ? null : lost(met[met.length - 1].by);
}

// Whether `at` leads to the folder that `was`, a look at one with the real path
// `place`, is of. A folder that gives no look now is not told from it, as one
// below a folder this user may no longer search. A disk that numbers a folder
// anew at every look, as some reached over a network do, or not at all, has the
// real paths compared.
function stays(at, was, place) {
  const now = reached(at);
  if (!now) return now === undefined;
  return alike(now, was) || (!alike(now, reached(at)) && real(at) === place);
}

// The folders a way is known by, each held open to the end of the process. FAT
// and exFAT, as a memory card has, and some disks reached over a network keep no
// number of a folder: Linux gives it one as it comes upon it and another once it
// has let the folder go from its memory, as it does while a film of gigabytes is
// read, and a run told such a folder as another. It lets go of none that is open.
// Windows has a number of its own for each, and no folder can be renamed there
// with one open in it. One this user may not list is not held so.
const open = new Map();
function keepOpen(at, look) {
  if (!look || !look.isDirectory() || process.platform === "win32" || open.has(`${look.dev}:${look.ino}`)) return;
  const { O_RDONLY, O_DIRECTORY = 0, O_NONBLOCK = 0 } = fs.constants;
  try {
    open.set(`${look.dev}:${look.ino}`, fs.openSync(at, O_RDONLY | O_DIRECTORY | O_NONBLOCK));
  } catch {
    // Its number has to do as it is.
  }
}

// The way to the folder a run is to write in, kept from the moment the run
// first looks at it: throughLink() judges a name and holds nothing, and a name
// can lead to another folder a moment later. With the folder a run was started
// in moved away and a link put at its name, a run that had looked at its --out
// wrote behind that link, and took what an earlier run had left there for its
// own (kit lessons 3.35). `wrong()` says why nothing is to be written there now,
// as throughLink() does, or null: ask it as the run looks at its --out first,
// and again before each step that makes, moves or removes something there.
// What is kept, each by its disk and its number there: the folder the run was
// started in, as the system holds it for the process, those the files it is
// given are in, and the given folders, where `dir` is named by one of them;
// and the folder `dir` itself, or the nearest one above it that is there.
// `homeOf(file)` gives the look at a file's folder from when the kit opened the
// file, as given.js keeps it, where that was before. Asked with `made` false,
// before the run has made anything there, that nearest folder may be gone: the
// run makes it as it makes those below it, and the way is kept from the one
// above it. It can be another run's, which made it for a folder of its own
// beside this one, failed and took it away again.
function holdWay(dir, { kit, start = startFolder(), files = [], shown = (at) => at, homeOf = () => null }) {
  // A name with no folder to read it from leads nowhere, and throughLink() says so.
  if (start === null && !path.isAbsolute(dir)) return { wrong: () => throughLink(dir, { kit, start, files, shown }) };
  const whole = (at) => path.resolve(start || "", at);
  const target = whole(dir);
  const known = [];
  const knows = (at, look, as) => {
    if (!look || (target !== at && !target.startsWith(at.endsWith(path.sep) ? at : at + path.sep))) return;
    known.push({ at, look, place: real(at), as });
    keepOpen(at, look);
  };
  if (start !== null) knows(start, reached("."), `the folder ${kit} runs in`);
  for (const file of files) {
    if (start === null && !path.isAbsolute(file)) continue;
    const look = reached(whole(file));
    if (look && look.isDirectory()) knows(whole(file), look, `the folder ${shown(file)}`);
    const home = path.dirname(whole(file));
    knows(home, homeOf(file) || reached(home), `the folder ${shown(file)} is in`);
  }
  const nearest = () => {
    let at = target;
    while (reached(at) === null && path.dirname(at) !== at) at = path.dirname(at);
    const look = reached(at);
    keepOpen(at, look);
    return { at, look, place: real(at), name: at === target ? "it" : shown(path.isAbsolute(dir) ? at : path.relative(start, at) || at) };
  };
  let near = nearest();
  return {
    wrong({ made = true } = {}) {
      const link = throughLink(dir, { kit, start, files, shown });
      if (link) return link;
      const gone = known.find((one) => !stays(one.at, one.look, one.place));
      if (gone) return `${gone.as} was moved or removed, or another came in its place, while the run worked`;
      if (!near.look || stays(near.at, near.look, near.place)) return null;
      const { name } = near;
      if (reached(near.at) !== null) return `another folder came in ${name === "it" ? "its place" : `the place of ${name}`} while the run worked`;
      if (made || near.at === target) return `${name} was moved or removed while the run worked`;
      near = nearest();
      return null;
    },
  };
}

module.exports = { throughLink, linkOnWay, holdWay };
