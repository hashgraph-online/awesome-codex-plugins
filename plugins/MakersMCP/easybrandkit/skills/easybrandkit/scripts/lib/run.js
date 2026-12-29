"use strict";

// Where a run makes its files, and how they take the place of an earlier
// kit. A run writes into a part folder of its own, named
// .easybrandkit-part-<pid>-<8 hex>: inside the kit's folder when that is
// there already, and next to it when the run makes it. So the files are made
// on the same disk and get the mode, the group and the default ACL they would
// get in place, while the part folder itself is open to this user alone. They
// are all in one folder in it (WORK), and the run goes to them by no other
// way than through that one's name.
// Only a run that ends well puts them there: a folder made in the part folder
// becomes the kit's folder with them in it, or the part folder, which is in
// the kit's folder by then, takes the earlier kit's files aside, the new ones
// are moved in, and it is removed with the earlier kit in it. Runs that put
// their kits into the same folder take turns, with a lock file in it. A run
// that fails, is refused or is stopped leaves the folder as it was and adds
// nothing.

const crypto = require("crypto");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { sleep, timeLeft } = require("./time");
const { PATH_MOST, NAME_MOST, PID_MOST } = require("./paths");
const { holdWay } = require("./links");
const { mine, readSmall } = require("./out");
const { cut, cutFront } = require("./params");

const PART = /^\.easybrandkit-part-(\d+)-[0-9a-f]{8}$/;
// In a part folder, the one folder that holds all a run makes. No other folder
// holds one of that name, and no one else knows it where the disk keeps modes,
// as only this user may look into the part folder. So whatever the run writes,
// lists, moves or removes through it is the run's own or is not found, also
// when the part folder's name has come to stand for something else meanwhile,
// as it can in a folder others may write in. It tells the run its part folder
// under another name too (whereIs), and a later run a part folder from any
// other folder of such a name (sweep). Where the disk keeps no modes, as on
// Windows, others may read it, so there it is also looked at (ownFolder).
const WORK = /^\.work-[0-9a-f]{16}$/;
// In that folder, as its files start to move: the names the new kit brings
// into the kit's folder that the folder did not hold then, "pages/" for a
// pages folder that moves in whole.
const COMING = ".coming";
// In that folder, from its start: the folder that becomes the kit's where none
// is there. Made as any folder is, it has the mode, the group and the default
// ACL the kit's folder is to have, which the part folder has not.
const NEW = ".new";
// The folder that keeps an earlier kit's files that a move that failed could
// not put back, which no run removes.
const KEPT = /^easybrandkit-kept-\d+-[0-9a-f]{8}$/;
// The lock, and the marker a waiting run makes to take over a lock that a
// run killed outright left.
const LOCK = ".easybrandkit-swap";
const TAKEOVER = `${LOCK}-takeover`;
// The names a run makes in a kit's folder and removes again.
const isRunName = (name) => PART.test(name) || name === LOCK || name === TAKEOVER;
// The room a run needs in the kit's folder, in bytes past the folder's own
// path, by the longest path a run of 0.5.0 made there: its part folder,
// .easybrandkit-part-<pid>-<8 hex digits>, its process's id counted at the
// most digits one has, and in it .replaced/ with a file of an earlier kit
// that was there, moved aside (swap), whose name is counted at 255 bytes,
// the most ext4 takes: 305 in all. 0.5.0 moved a file of any name an earlier
// brand.json listed. Now only the kit's own names move, of 23 bytes at most,
// googleplay-shot-01.webp, so there is room for the folder between as well
// (WORK), and the room stays as it was, as the programs that hand easybrandkit
// a folder count it so.
const OUT_ROOM = "/.easybrandkit-part-".length + PID_MOST + "-01234567".length + "/.replaced/".length + NAME_MOST;
// The longest whole path of a folder a run saves in, in bytes, on every
// system: 3790. A program that hands easybrandkit a folder of its own, as
// launch-film does the brand/ of a plan, keeps it within this one constant.
const OUT_MOST = PATH_MOST - OUT_ROOM;
// The room a run needs there now, for the longest name of the kit's own in the
// folder WORK: 96. The system itself, as macOS takes no path of 1024 bytes, is
// asked for that (folder.js hasRoom()), so a folder is refused for no more
// than this run makes in it.
const OWN_ROOM = OUT_ROOM - NAME_MOST + "/.work-0123456789abcdef".length + "googleplay-shot-01.webp".length;
// A run killed outright (kill -9, a power cut) cannot remove its part
// folder. A later run that ends well next to it removes it once its process
// is gone and nothing in it has changed for this long.
const STALE = 15 * 60 * 1000;
// A run puts its files in place in a moment, so another one waits for its
// lock this long at most. A lock older than LOCK_STALE was left by a run
// killed outright, whatever process now has its pid.
const LOCK_WAIT = 10_000;
const LOCK_STALE = 2 * 60 * 1000;
const BUSY = ["EPERM", "EACCES", "EBUSY"];
// How long a removal that left something is tried again.
const REMOVE_WAIT = 1_500;

// An error of saveRun, whose message says what the kit's folder holds.
class SaveError extends Error {}

// A path that is not there gives undefined, also when a part of it is a file.
function lstat(at, bigint = false) {
  try {
    return fs.lstatSync(at, { bigint, throwIfNoEntry: false });
  } catch (err) {
    if (err.code === "ENOTDIR") return undefined;
    throw err;
  }
}

// Whether nothing is at a path any more, looked at after a removal, as Node.js
// 24's rmSync with recursive and force gives up without an error, and leaves
// the folder, once something in it is gone before it comes to it, as while
// another program clears the folder too.
function gone(at) {
  try {
    return !lstat(at);
  } catch {
    // Not to be told.
    return false;
  }
}

const pause = (ms) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);

// Windows can refuse a rename for a moment while a virus scanner or the
// search indexer reads a file just written, so there it is tried again for
// up to two seconds, unless something is in the way.
function rename(from, to) {
  for (let waited = 0; ; waited += 50) {
    try {
      return fs.renameSync(from, to);
    } catch (err) {
      if (process.platform !== "win32" || !BUSY.includes(err.code) || waited >= 2_000 || lstat(to)) throw err;
      pause(50);
    }
  }
}

// Whether a removal that ended in err may work a moment later: what is in use
// is let go of, and Windows says of a file that a virus scanner reads that
// this user may not remove it.
const passing = (err) => err.code === "EBUSY" || (process.platform === "win32" && BUSY.includes(err.code));

// Removes a folder of the run's with what is in it. Whether it is gone is
// looked at, and it is tried again for a moment, a little later each time.
// What is left then, as a file held open on Windows, a later run's sweep
// removes.
function remove(at) {
  const started = Date.now();
  for (let wait = 10; ; wait *= 2) {
    try {
      fs.rmSync(at, { recursive: true, force: true, maxRetries: 3, retryDelay: 50 });
    } catch (err) {
      if (BUSY.includes(err.code)) {
        if (!passing(err)) return;
      } else {
        // Node.js 24's rmSync gives an error with no code for a folder in use,
        // and for no file left to open, as for a run that ended for that: it
        // opens each folder it goes down into, an empty one too.
        try {
          removeTree(at);
        } catch (e) {
          // Tried again also where something came or went meanwhile.
          if (!passing(e) && !["ENOENT", "ENOTEMPTY", "EEXIST"].includes(e.code)) return;
        }
      }
    }
    if (gone(at)) return;
    if (Date.now() - started + wait > REMOVE_WAIT) return;
    pause(wait);
  }
}

// Removes at and what is in it, opening one folder at a time to list it,
// and none for a folder that is empty, so that a run with no file left to
// open, as one that ended for that, still takes its part folder away.
function removeTree(at) {
  try {
    return fs.rmdirSync(at);
  } catch (err) {
    if (err.code === "ENOENT") return;
    if (err.code === "ENOTDIR") return fs.unlinkSync(at);
    if (err.code !== "ENOTEMPTY" && err.code !== "EEXIST") throw err;
  }
  for (const name of fs.readdirSync(at)) removeTree(path.join(at, name));
  fs.rmdirSync(at);
}

// Removes the folder at when nothing is in it, and says whether it went.
function removeEmpty(at) {
  for (let waited = 0; ; waited += 50) {
    try {
      fs.rmdirSync(at);
      return true;
    } catch (err) {
      if (!passing(err) || waited >= REMOVE_WAIT) return false;
      pause(50);
    }
  }
}

// A new part folder in home: its path (at), the name of the folder it is to
// hold (inner), and, on Linux, the part folder held open (fd), as the system
// says there where such a folder is once its name was changed (whereIs).
function newPart(home, inner) {
  for (;;) {
    const at = path.join(home, `.easybrandkit-part-${process.pid}-${crypto.randomBytes(4).toString("hex")}`);
    try {
      // Its files have names anyone can tell, so in a folder others may
      // write in too, no one else is let into it.
      fs.mkdirSync(at, { mode: 0o700 });
    } catch (err) {
      if (err.code === "EEXIST") continue;
      throw err;
    }
    let fd = null;
    try {
      const { O_RDONLY, O_DIRECTORY, O_NOFOLLOW } = fs.constants;
      if (process.platform === "linux") fd = fs.openSync(at, O_RDONLY | O_DIRECTORY | O_NOFOLLOW);
    } catch {
      // As with no file left to open: looked for by names.
    }
    return { at, inner, fd, disk: null };
  }
}

const TAKEN = "something else took the place of the folder made there";

// Looks at a part folder once inner is in it, and gives what its disk says of
// a folder this run makes with mode 0700, for sweep(). What has come in its
// place, a link, a folder of another user's or one that holds anything else,
// is not used. Its owner and its mode are held to those of inner, as a disk
// can give every file one owner of its own, and one such as NTFS keeps no
// modes. macOS can put a file of its own, named ._ and a folder's name, beside
// a folder that is made on some disks.
function diskOf(part) {
  const { at, inner } = part;
  const s = fs.lstatSync(at);
  const own = lstat(path.join(at, inner));
  const others = fs.readdirSync(at).filter((name) => name !== inner && !name.startsWith("._"));
  if (!s.isDirectory() || !own || !own.isDirectory() || own.uid !== s.uid || (own.mode & 0o777) !== (s.mode & 0o777) || others.length) {
    throw new Error(TAKEN);
  }
  // Held open only as that folder, and where the system tells of it.
  if (part.fd !== null && !fs.existsSync(`/proc/self/fd/${part.fd}/${inner}`)) letGoPart(part);
  return { dev: s.dev, uid: s.uid, mode: s.mode & 0o777 };
}

// Whether at is a folder, and no link to one, that holds inner.
function holds(at, inner) {
  try {
    return fs.lstatSync(at).isDirectory() && fs.lstatSync(path.join(at, inner)).isDirectory();
  } catch {
    // Not there, or not for this user to look into.
    return false;
  }
}

// The folder a run's files are made in, looked at right before it is listed or
// files are moved or removed by its name: where others may read that name, a
// link can have come in its place, and none is gone through. The error is told
// as the system's own for a folder that is not there (removedFrom, why).
function ownFolder({ part, work }) {
  if (!holds(part.at, part.inner)) throw Object.assign(new Error(TAKEN), { code: "ENOENT", syscall: "lstat" });
  return work;
}

// Removes from the run's folder all but the names in had, which it held before.
function dropNew(run, had) {
  for (const name of fs.readdirSync(ownFolder(run))) {
    if (!had.includes(name)) fs.rmSync(path.join(ownFolder(run), name), { recursive: true, force: true });
  }
}

// Where a part folder is: under the name it was made with, or, when that was
// changed, where the system says it is, or else under a name beside its own.
// null when it is not found.
function whereIs({ at, inner, fd }) {
  if (holds(at, inner)) return at;
  try {
    const now = fd === null ? "" : fs.readlinkSync(`/proc/self/fd/${fd}`);
    if (now) return holds(now, inner) ? now : null;
  } catch {
    // No /proc there.
  }
  const beside = path.dirname(at);
  try {
    return fs.readdirSync(beside).map((name) => path.join(beside, name)).find((one) => holds(one, inner)) || null;
  } catch {
    return null;
  }
}

// Removes a part folder: what the run made in it, and then the folder itself,
// under its own name or, when that one is not it, wherever it is by now.
function removePart(part) {
  for (let at = part.at, last = ""; at && at !== last; at = whereIs(part)) {
    remove(path.join(at, part.inner));
    if (removeOuter(part, at)) break;
    last = at;
  }
  letGoPart(part);
}

// Removes the part folder once inner is gone from it, by the name the system
// says it has, or else as at, and says whether a folder went. Others may know
// that name, so nothing but an empty folder of this user's is removed by it.
function removeOuter({ fd, disk }, at) {
  try {
    if (fd !== null) at = fs.readlinkSync(`/proc/self/fd/${fd}`);
  } catch {
    // No /proc there.
  }
  try {
    const s = fs.lstatSync(at);
    // On Windows, rmdir removes a link to a folder.
    return s.isDirectory() && (mine(s) || Boolean(disk && s.uid === disk.uid)) && removeEmpty(at);
  } catch {
    // Gone already.
    return false;
  }
}

function letGoPart(part) {
  try {
    if (part.fd !== null) fs.closeSync(part.fd);
  } catch {
    // Closed already.
  }
  part.fd = null;
}

// The way to the kit's folder dir, held from the moment a run first looks at
// it (links.js holdWay()): the folder the run was started in and the nearest
// one there is on the way, each as the disk numbers it. A name alone tells of
// neither. With the folder a run was started in moved away between its look at
// --out and the first folder it made, and a link put at that name, 0.5.1 went
// on behind the link and took the place of the kit that was there.
const wayTo = (dir) => holdWay(dir, { kit: "easybrandkit", shown: cutFront });

// Throws where that way does not lead to the same folder any more, or leads
// there through a link by now: asked right before each step that makes, moves
// or removes something in the kit's folder or around it. onTheWay() gives the
// words for an error of the save, mayWrite() the whole refusal. made is false
// until the run has made something there: a folder on the way that is gone by
// then, as another run made it and took it away again, is made anew.
function onTheWay({ way }) {
  const wrong = way.wrong();
  if (wrong) throw new Error(wrong);
}
function mayWrite(dir, way, made = true) {
  const wrong = way.wrong({ made });
  if (wrong) throw new Error(`Cannot write to ${cut(dir)}: ${wrong}.`);
}

// How a path in or above the kit's folder is shown: as the user gave the
// folder, relative when they gave it so.
function shownFrom(dir, at) {
  if (at === path.resolve(dir)) return dir;
  return path.isAbsolute(dir) ? at : path.relative(process.cwd(), at) || ".";
}

// The first folder up from at that is there.
function firstThere(at) {
  while (!lstat(at) && path.dirname(at) !== at) at = path.dirname(at);
  return at;
}

// Makes the folder at, a whole path, and those above it that are not there,
// and gives the first one it made, or undefined. That one is made by itself:
// where nothing can be made, as in /proc, the system refuses it at once,
// while Node.js's mkdirSync with recursive goes on trying it and the folder
// below it without end. One that came there meanwhile, or that is a link to nothing,
// is left to the call for the rest, whose own word for the first it made is not
// taken: on Windows it has \\?\ in front, so madeFrom() would never come to it.
function makeFolder(at) {
  const missing = () => {
    const above = firstThere(at);
    return above === at ? undefined : path.join(above, path.relative(above, at).split(path.sep)[0]);
  };
  let first = missing();
  if (first) {
    try {
      fs.mkdirSync(first);
    } catch (err) {
      if (err.code !== "EEXIST") throw err;
      first = missing();
    }
  }
  fs.mkdirSync(at, { recursive: true });
  return first;
}

// Why a folder for the new kit could not be made, told with the folder it
// could not be made in, never with the part folder's name.
function notMade(dir, err) {
  const at = firstThere(path.dirname(path.resolve(err.path || dir)));
  const where = cut(shownFrom(dir, at));
  const so = at === path.resolve(dir) ? "" : `, so ${cut(dir)} cannot be made there`;
  const said = {
    EACCES: `This user may not write in ${where} (EACCES)${so}.`,
    EPERM: `${where} may not be written in (EPERM)${so}.`,
    EROFS: `${where} is on a disk that cannot be written (EROFS)${so}.`,
    ENOSPC: `The disk that holds ${where} is full (ENOSPC)${so}.`,
    EDQUOT: `This user has no room left on the disk that holds ${where} (EDQUOT)${so}.`,
  }[err.code];
  return Object.assign(new Error(`${said || `No folder could be made in ${where} (${err.code || err.message})${so}.`} Pick a folder you can write in with --out.`), { code: err.code });
}

// Whether at is folder or a path inside it.
function within(at, folder) {
  const rel = path.relative(folder, at);
  return rel === "" || (rel !== ".." && !rel.startsWith(`..${path.sep}`) && !path.isAbsolute(rel));
}

// An error of a run that did not end well, as the user is told it: never
// with the part folder's name, which is gone by then, and a full disk told
// plainly, as the kit's disk or as the temp folder's, where the browser
// keeps its profile. An error that names no path comes from a write, and a
// run writes only into its part folder, each file as a new one: a name that
// is there already was put there by something else, and nothing is written
// over it or through it.
function toldPlainly(err, run) {
  if (err.code === "ENOSPC" || err.code === "EDQUOT") {
    const at = typeof err.path === "string" ? path.resolve(err.path) : "";
    if (!at || within(at, run.work) || within(at, run.target)) {
      return Object.assign(new Error(`The disk has no room left for the new kit (${err.code}).`), { code: err.code });
    }
    const temp = path.resolve(os.tmpdir());
    if (within(at, temp)) {
      const full = err.code === "ENOSPC" ? `The disk that holds the temp folder, ${temp}, is full (ENOSPC).` : `This user has no room left on the disk that holds the temp folder, ${temp} (EDQUOT).`;
      return Object.assign(new Error(`${full} Free some space on it, or set ${process.platform === "win32" ? "TEMP" : "TMPDIR"} to a folder on another disk.`), { code: err.code });
    }
  }
  if (err.code === "EEXIST" && typeof err.path === "string" && within(path.resolve(err.path), run.work)) {
    return Object.assign(new Error(`Another program put ${path.relative(run.work, path.resolve(err.path))} in the hidden folder the new kit was made in, so no kit was saved. Try again.`), { code: err.code });
  }
  if (String(err.message).includes(run.work)) err.message = String(err.message).split(run.work).join(run.target);
  return err;
}

// Whether something else stands where a part folder was: anything but an empty
// folder, which is what is left of one whose content was removed.
function taken({ at, inner }) {
  if (holds(at, inner)) return false;
  try {
    const s = lstat(at);
    return Boolean(s) && (!s.isDirectory() || fs.readdirSync(at).length > 0);
  } catch {
    // Not for this user to look into.
    return true;
  }
}

// What a run says whose way to the kit's folder leads elsewhere by now.
const notPut = (dir, wrong) => `The new kit was not put in ${dir}: ${wrong}. Nothing there was changed.`;

// A run whose part folder is not there any more, removed while the run went
// on, as by someone cleaning up, or with something else in its place: a write
// into it then fails with an error that names a file of the part folder and
// says nothing of the site. What became of it, in words for the run's error
// (said), and whether the kit's folder still holds an earlier kit (earlier);
// null when the part folder is there. Where a folder on the way was moved or
// another came in its place, the part folder went with it: that one is told of,
// in the words of saveRun(), and nothing of what has its name now.
function removedFrom(run) {
  const { part } = run;
  if (holds(part.at, part.inner)) return null;
  const wrong = run.way.wrong();
  if (wrong) return { said: notPut(run.dir, wrong), earlier: false };
  const home = path.dirname(part.at);
  const shown = shownFrom(run.dir, home);
  let said = `${shown} was removed while the kit was made, so no kit was saved.`;
  if (taken(part)) said = "Something else took the place of the hidden folder the new kit was made in, so no kit was saved.";
  else if (lstat(home)) said = `The hidden folder the new kit was made in was removed from ${shown} while the kit was made, so no kit was saved.`;
  return { said, earlier: run.earlier && Boolean(lstat(path.join(run.target, "brand.json"))) };
}

// The runs of this process that have not ended, and the folders of those
// that were saved.
const runs = new Set();
const saved = [];

// dir is the kit's folder as given, a folder or nothing (checkDir in
// folder.js has refused anything else); earlier says whether it holds an
// earlier kit, for what a stopped run says; way is the way to it, held since
// checkDir looked at it.
function startRun(dir, earlier, way = wayTo(dir)) {
  const target = path.resolve(dir);
  const there = fs.statSync(target, { throwIfNoEntry: false });
  const home = there ? target : path.dirname(target);
  // The folders made for the part folder, removed again when the run does
  // not end well.
  let made;
  const above = firstThere(home);
  mayWrite(dir, way, false);
  try {
    made = there ? undefined : makeFolder(home);
  } catch (err) {
    // Made one level at a time: those that came before the one that failed
    // stay unless they are removed, deepest first.
    for (let at = home; at !== above; at = path.dirname(at)) {
      try {
        fs.rmdirSync(at);
      } catch (e) {
        if (e.code !== "ENOENT") break;
      }
    }
    throw notMade(dir, err);
  }
  const run = {
    dir,
    target,
    way,
    home,
    made: made ? madeFrom(path.resolve(made), home, way) : [],
    part: null,
    earlier: Boolean(earlier && earlier.length),
    // The folder its files are made in.
    get work() {
      return path.join(this.part.at, this.part.inner);
    },
  };
  try {
    mayWrite(dir, way);
  } catch (err) {
    removeMade(run);
    throw err;
  }
  try {
    run.part = newPart(home, `.work-${crypto.randomBytes(8).toString("hex")}`);
    fs.mkdirSync(run.work, { mode: 0o700 });
    run.part.disk = diskOf(run.part);
    fs.mkdirSync(path.join(run.work, NEW));
  } catch (err) {
    // Told by the part folder, whose name notMade() leaves out.
    const told = run.part ? Object.assign(taken(run.part) ? new Error(TAKEN) : err, { path: run.part.at }) : err;
    if (run.part) removePart(run.part);
    removeMade(run);
    throw notMade(dir, told);
  }
  runs.add(run);
  return run;
}

// The folders a run has just made, from first down to home, the deepest first,
// each with what the disk says of it. None where the way leads elsewhere by
// then: what is under those names can be the user's.
function madeFrom(first, home, way) {
  const made = [];
  for (let at = home; ; at = path.dirname(at)) {
    made.push([at, lstat(at, true)]);
    if (at === first) return way.wrong() ? [] : made;
  }
}

// Removes them again while nothing is in them, and only as those folders, on
// the way as it was: an empty one of the user's can have come to one of the
// names.
function removeMade(run) {
  for (const [at, was] of run.made) {
    if (!was || run.way.wrong() || !isSame(at, was)) return;
    try {
      fs.rmdirSync(at);
    } catch {
      return;
    }
  }
}

// A run that did not end well: its part folder goes, and so do the folders
// it made while nothing else came into them. It never throws, so the run's
// own error is the one that is told.
function discardRun(run) {
  if (!runs.delete(run)) return;
  removePart(run.part);
  removeMade(run);
}

// Every run of this process that has not ended, discarded, for a process
// that is being stopped: each one's folder, and whether it holds an earlier
// kit, which is as it was.
function discardRuns() {
  const stopped = [...runs].map((run) => ({ dir: run.dir, earlier: run.earlier }));
  for (const run of [...runs]) discardRun(run);
  return stopped;
}

// The folders this process has put a kit in, for what a run stopped after
// that says.
const savedRuns = () => [...saved];

function ended(run) {
  runs.delete(run);
  saved.push({ dir: run.dir });
}

// A folder that holds a file, two levels down at most.
function holdsFiles(at, depth = 2) {
  let entries = [];
  try {
    entries = fs.readdirSync(at, { withFileTypes: true });
  } catch {
    return false;
  }
  return entries.some((entry) => !entry.isDirectory() || (depth > 0 && holdsFiles(path.join(at, entry.name), depth - 1)));
}

// Whether a process has ended and only its number is left, as nobody took it
// up: the first process of many a container never does, so a run killed there
// answered for good, and held its lock and its part folder.
function onlyNumber(pid) {
  try {
    const stat = fs.readFileSync(`/proc/${pid}/stat`, "latin1");
    return "ZX".includes(stat[stat.lastIndexOf(")") + 2]);
  } catch {
    return false;
  }
}

function running(pid) {
  try {
    process.kill(pid, 0);
    return !onlyNumber(pid);
  } catch (err) {
    return err.code === "EPERM";
  }
}

// The locks this process holds, by their token.
const held = new Set();

// The lock in a kit's folder, a file whose text names the run that holds
// it: null when there is none. It is live while that run may be putting its
// kit in: a run of this process holds it, or its process runs on this
// machine, or, from another machine, it is not old. A lock with no text yet
// is being made, unless it is a few seconds old.
function readLock(file) {
  const stat = lstat(file);
  if (!stat) return null;
  // One not readable, or no file, is told by its age alone.
  const text = readSmall(file) || "";
  let holder = {};
  try {
    holder = JSON.parse(text) || {};
  } catch {
    // Being written.
  }
  const age = Date.now() - stat.mtimeMs;
  let live;
  if (held.has(holder.token)) live = true;
  else if (!holder.token) live = age < 5_000;
  else if (holder.host !== os.hostname()) live = age < LOCK_STALE;
  // A lock with this process's pid that this process does not hold was left
  // by an earlier process that had the same pid.
  else live = Number.isInteger(holder.pid) && holder.pid > 0 && holder.pid !== process.pid && running(holder.pid) && age < LOCK_STALE;
  return { text, mtimeMs: stat.mtimeMs, live };
}

// Whether a run is putting its kit in the folder right now.
function swapping(folder) {
  const lock = readLock(path.join(folder, LOCK));
  return Boolean(lock && lock.live);
}

// The lock, made only when there is none: null when another run holds it.
function takeLock(file) {
  const token = crypto.randomBytes(4).toString("hex");
  let fd;
  try {
    fd = fs.openSync(file, "wx");
  } catch (err) {
    if (err.code === "EEXIST") return null;
    throw err;
  }
  try {
    fs.writeSync(fd, JSON.stringify({ pid: process.pid, host: os.hostname(), token }));
  } catch (err) {
    fs.closeSync(fd);
    fs.rmSync(file, { force: true });
    throw err;
  }
  fs.closeSync(fd);
  held.add(token);
  return { file, token };
}

// Whether file is a lock with that token.
function locked(file, token) {
  try {
    return JSON.parse(readSmall(file)).token === token;
  } catch {
    // None there.
    return false;
  }
}

// Removes the lock while it is still this run's.
function letGo(lock) {
  held.delete(lock.token);
  try {
    if (locked(lock.file, lock.token)) fs.unlinkSync(lock.file);
  } catch {
    // Gone already.
  }
}

// A lock left by a run killed outright is removed by one waiting run at a
// time: the one that makes the marker removes the lock, and only while it
// is still the one it found. The others find the marker there and wait, so
// two of them never both remove a lock and go on. What stopped the lock or
// an old marker from being removed comes back, as an error whose left names
// the file; null when nothing did.
function takeOver(file, seen) {
  const marker = path.join(path.dirname(file), TAKEOVER);
  const stuck = (err, at) => (err.code === "ENOENT" ? null : Object.assign(err, { left: at }));
  let fd;
  try {
    fd = fs.openSync(marker, "wx");
  } catch (err) {
    // No marker can be made: the lock stays.
    if (err.code !== "EEXIST") return stuck(err, file);
    // Another run is taking it over, or one killed while doing so left the
    // marker, which goes once it is old.
    try {
      if (Date.now() - fs.lstatSync(marker).mtimeMs > LOCK_WAIT) fs.unlinkSync(marker);
    } catch (err) {
      return stuck(err, marker);
    }
    return null;
  }
  try {
    const now = readLock(file);
    if (now && !now.live && now.text === seen.text && now.mtimeMs === seen.mtimeMs) fs.unlinkSync(file);
    return null;
  } catch (err) {
    return stuck(err, file);
  } finally {
    fs.closeSync(fd);
    try {
      fs.unlinkSync(marker);
    } catch {
      // Gone already.
    }
  }
}

// What stopped a file from moving, in words, without the part folder's
// name. Only Windows refuses to move a file that another program holds
// open. A full disk stops the lock, or the folder the earlier kit's files go
// aside into, from being made, or a name from being added to a folder.
function why(err, run) {
  if (!err.syscall) return err.message;
  if (taken(run.part)) return "something else took the place of the hidden folder it was made in";
  if (BUSY.includes(err.code)) {
    return process.platform === "win32" ? `a file there is open in another program, or may not be moved (${err.code})` : `a file there may not be moved, or the folder may not be changed (${err.code})`;
  }
  if (err.code === "ENOENT") return "the folder is not there any more";
  if (err.code === "ENOSPC") return "the disk is full (ENOSPC)";
  if (err.code === "EDQUOT") return "this user has no room left on the disk (EDQUOT)";
  return `${err.moving || "a file"} could not be moved (${err.code})`;
}

// Puts the run's files in place, once no other run is putting its kit in
// the same folder. The moves themselves run at once, so a stop signal is
// handled before them or after them, never in the middle; a run that is
// stopped while it waits for the lock is not saved. earlierOf gives the
// earlier kit's file names as the folder holds them at that moment, or
// throws when the folder now holds something else. A rename that fails puts
// back what had moved, and the error says what the folder holds. The wait
// for the lock ends after LOCK_WAIT whatever holds it, and at once for a
// lock left by a run killed outright that cannot be removed, or for a live
// one once the run's time is up.
async function saveRun(run, earlierOf) {
  const { dir, target } = run;
  const file = path.join(target, LOCK);
  const asWas = () => (run.earlier ? "The kit already there is as it was." : "Nothing there was changed.");
  for (let waited = 0; ; waited += 50) {
    if (!runs.has(run)) throw new SaveError(`The new kit was not put in ${dir}: the run was stopped.`);
    // Asked again, as a link or another folder can have come there while the
    // site was read.
    const wrong = run.way.wrong();
    if (wrong) throw new SaveError(notPut(dir, wrong));
    if (!lstat(target)) {
      let made = false;
      try {
        moveWhole(run);
        made = true;
      } catch (err) {
        // Made meanwhile, by another run or by hand: the files go in one by one.
        if (err.parted || !lstat(target)) throw new SaveError(`The new kit could not be put in ${dir}: ${why(Object.assign(err, { moving: "its folder" }), run)}. Nothing there was changed.`);
      }
      // Only the move itself can fail the save: what comes after it is
      // never taken for a folder made meanwhile.
      if (made) {
        ended(run);
        removePart(run.part);
        if (!run.way.wrong()) sweep(path.dirname(target), run.part.disk);
        return;
      }
    }
    let lock = null;
    try {
      lock = takeLock(file);
    } catch (err) {
      // Removed meanwhile: put in whole, as above.
      if (err.code === "ENOENT" && !lstat(target) && waited < LOCK_WAIT) continue;
      throw new SaveError(`The new kit could not be put in ${dir}: ${why(err, run)}. ${asWas()}`);
    }
    if (lock) {
      try {
        bringIn(run);
        let earlierNow;
        try {
          earlierNow = earlierOf();
        } catch (err) {
          throw new SaveError(err.message);
        }
        swap(run, earlierNow, lock);
      } finally {
        letGo(lock);
      }
      return;
    }
    const holder = readLock(file);
    const stuck = holder && !holder.live ? takeOver(file, holder) : null;
    // Only Windows lets go of a file a moment later, once a virus scanner
    // has read it.
    const lasting = stuck && !(process.platform === "win32" && BUSY.includes(stuck.code));
    if (lasting || waited >= LOCK_WAIT || (holder && holder.live && timeLeft() <= 0)) {
      if (stuck) throw new SaveError(`The new kit was not put in ${dir}: ${shownFrom(dir, stuck.left)} is a lock left by a run that has ended, and it could not be removed (${stuck.code}). Remove it and run again. ${asWas()}`);
      throw new SaveError(`The new kit was not put in ${dir}: another run is putting its kit there and has not finished. ${asWas()} Try again in a moment.`);
    }
    await sleep(50);
  }
}

// The new kit put in place whole, where no folder is: its files go into the
// folder NEW, which becomes the kit's folder in one move, so a run killed at
// any moment leaves no part of a kit there. When that move fails, they come
// back, to go in one by one.
function moveWhole(run) {
  const work = ownFolder(run);
  const inner = path.join(work, NEW);
  const names = fs.readdirSync(work).filter((name) => name !== NEW);
  const moved = [];
  try {
    for (const name of names) {
      rename(path.join(work, name), path.join(inner, name));
      moved.push(name);
    }
    onTheWay(run);
    rename(inner, run.target);
  } catch (err) {
    try {
      for (const name of moved) rename(path.join(inner, name), path.join(work, name));
    } catch {
      // Some of the kit would go in without the rest.
      err.parted = true;
    }
    throw err;
  }
}

// A run whose part folder was made next to the kit's folder, which came there
// while the site was read, goes on in one in the kit's folder, before that one
// is looked at: a run killed in the middle of the moves then leaves the
// earlier kit's files in the kit's folder, where the next run looks for them.
// And each move there has one end in the run's own folder, through the kit's
// folder's name too, so none is made in another folder that comes to stand
// under that name. The folders the run made stay as they were.
function bringIn(run) {
  const { dir, target, part: from } = run;
  if (path.dirname(from.at) === target) return;
  try {
    onTheWay(run);
    const part = newPart(target, from.inner);
    try {
      rename(run.work, path.join(part.at, part.inner));
    } catch (err) {
      removeOuter(part, part.at);
      letGoPart(part);
      throw err;
    }
    run.part = part;
    removeOuter(from, from.at);
    letGoPart(from);
    part.disk = diskOf(part);
  } catch (err) {
    throw new SaveError(`The new kit could not be put in ${dir}: ${why(Object.assign(err, { moving: "its files" }), run)}. Nothing there was changed.`);
  }
}

// Whether a file of that name in a kit's folder is in the folder itself: its
// pages/ can have become a link since it was looked at, as another program made
// it one.
function inside(folder, name) {
  if (!name.startsWith("pages/")) return true;
  const pages = lstat(path.join(folder, "pages"));
  return Boolean(pages && pages.isDirectory());
}

// Whether what is at a path is the file or folder the disk said this of, in
// whole numbers. A disk can give a file another one as it moves, as FAT does on
// Windows, but its size and its time of change stay. A folder is told by its
// number alone: two have one size, and one time where both were made within a
// tick of the clock, and an empty one of the user's was removed as the run's.
function isSame(at, was) {
  const s = lstat(at, true);
  if (!s) return false;
  return (s.ino === was.ino && s.dev === was.dev) || (s.isFile() && was.isFile() && s.size === was.size && s.mtimeNs === was.mtimeNs);
}

// The moves, under the lock.
function swap(run, earlierNow, lock) {
  const { dir, target } = run;
  const asWas = earlierNow.length ? "The kit already there is as it was." : "Nothing there was changed.";
  const work = ownFolder(run);
  const newNames = fs.readdirSync(work).filter((name) => name !== ".earlier" && name !== COMING && name !== NEW);
  // pages/ is moved in and out only as a folder of the kit's folder: a link
  // there, say to a folder of the user's elsewhere, is never read or written
  // through, and the earlier kit's page texts are not looked for in it.
  const pagesThere = lstat(path.join(target, "pages"));
  const pagesFolder = Boolean(pagesThere && pagesThere.isDirectory());
  if (newNames.includes("pages") && pagesThere && !pagesFolder) {
    throw new SaveError(`The new kit could not be put in ${dir}: pages there is ${pagesThere.isSymbolicLink() ? "a link" : "a file"}, where the new kit has a folder of page texts. ${asWas}`);
  }
  // What the new kit brings in under names the folder does not hold now,
  // written down in the part folder before the first move. A run killed
  // while its files move leaves the earlier kit's files aside, and the next
  // run names these, and only these, as files to remove (see folder.js):
  // none of them holds a file of the earlier kit or of the user's.
  const bringing = [];
  for (const name of newNames) {
    if (name !== "pages") {
      if (!lstat(path.join(target, name))) bringing.push(name);
    } else if (!pagesThere) bringing.push("pages/");
    else for (const page of fs.readdirSync(path.join(work, "pages"))) if (!lstat(path.join(target, "pages", page))) bringing.push(`pages/${page}`);
  }
  const aside = path.join(work, ".earlier");
  // .earlier holds a pages folder only once a page text goes aside, so that
  // when none does, the earlier kit's files can be moved back in one go.
  const asidePages = path.join(aside, "pages");
  // Each move as [name, for a new file moved in what its disk says of it].
  const moved = [];
  const move = (from, to, name, coming) => {
    const linked = () => new Error("pages there is not a folder any more");
    onTheWay(run);
    ownFolder(run);
    if (!inside(target, name)) throw linked();
    // rename(2) would replace a file without a word: a file is replaced only
    // by moveIn, which moves it aside first.
    if (lstat(to)) throw new Error(`${name} came there while the new kit was put in`);
    if (path.dirname(to) === asidePages && !lstat(asidePages)) fs.mkdirSync(asidePages);
    const file = coming && lstat(from, true);
    try {
      rename(from, to);
    } catch (err) {
      throw Object.assign(err, { moving: name });
    }
    moved.push([name, file]);
    // Looked at again: what went through a link that came there right before
    // the move goes back through it.
    if (inside(target, name)) return;
    if (!lstat(from)) {
      rename(to, from);
      moved.pop();
    }
    throw linked();
  };
  // brand.json goes aside first and comes in last, so the folder never
  // holds a brand.json that does not match the files next to it.
  const last = (names) => [...names.filter((name) => name !== "brand.json"), ...names.filter((name) => name === "brand.json")];
  try {
    fs.writeFileSync(path.join(work, COMING), JSON.stringify(bringing.sort()), { flag: "wx" });
    // Not with recursive: a part folder that is gone is not made again.
    fs.mkdirSync(aside);
    for (const name of last(earlierNow).reverse()) {
      if (name.startsWith("pages/") && !pagesFolder) continue;
      const at = lstat(path.join(target, name));
      // A folder under a kit file's name is not the kit's.
      if (at && !at.isDirectory()) move(path.join(target, name), path.join(aside, name), name, false);
    }
    const moveIn = (name) => {
      const at = lstat(path.join(target, name));
      if (at && at.isDirectory()) throw new Error(`${name} is a folder there, where the new kit has a file`);
      // A file of the user's under a name the new kit writes is replaced, as
      // writing the new one in place would.
      if (at) move(path.join(target, name), path.join(aside, name), name, false);
      move(path.join(work, name), path.join(target, name), name, true);
    };
    for (const name of last(newNames)) {
      if (name !== "pages") moveIn(name);
      else if (!pagesThere) move(path.join(work, "pages"), path.join(target, "pages"), "pages", true);
      // A pages/ that is there keeps the files of the user's in it.
      else for (const page of fs.readdirSync(path.join(work, "pages"))) moveIn(`pages/${page}`);
    }
  } catch (err) {
    const words = why(err, run);
    const leftEarlier = [];
    const leftNew = [];
    // The kit's folder, and in the part folder the run's own, as they stand
    // now, "" for one that is not found: either can have been given another
    // name. The kit's is the one the part folder is in, or the one that holds
    // this run's lock.
    const places = () => {
      const at = whereIs(run.part);
      const beside = at ? path.dirname(at) : "";
      const kit = beside === target ? target : [target, beside].find((one) => one && locked(path.join(one, LOCK), lock.token)) || "";
      return [kit, at ? path.join(at, run.part.inner) : ""];
    };
    // A step between the two, tried again when one of them was given another
    // name right before it.
    const between = (step) => {
      let failed = new Error("a folder is not found");
      for (let last = "", tries = 0; tries < 3; tries += 1) {
        const now = places();
        if (!now[0] || !now[1] || now.join("\0") === last) break;
        try {
          return step(...now);
        } catch (e) {
          failed = e;
          last = now.join("\0");
        }
      }
      throw failed;
    };
    for (const [name, file] of moved.reverse()) {
      try {
        between((kit, own) => {
          const [from, to] = file ? [path.join(kit, name), path.join(own, name)] : [path.join(own, ".earlier", name), path.join(kit, name)];
          // Nothing is put back over a file that has taken the old place since.
          if (lstat(to) || !inside(kit, name)) throw new Error(`${name} is taken`);
          rename(from, to);
          // Looked at again as well: only the new file itself is taken out.
          if (file ? isSame(to, file) : inside(kit, name)) return;
          rename(to, from);
          throw new Error(`${name} is another file`);
        });
      } catch {
        if (file) {
          // A new file that will not go back is removed where it is, when that
          // is what is there.
          const [kit] = places();
          const at = kit && inside(kit, name) ? path.join(kit, name) : "";
          if (at && isSame(at, file)) remove(at);
          if (!at || isSame(at, file)) leftNew.push(name);
        } else {
          leftEarlier.push(name);
        }
      }
    }
    const said = [`The new kit could not be put in ${dir}: ${words}.`];
    if (!leftEarlier.length && !leftNew.length) said.push(places()[0] === target ? asWas : "Nothing there was changed.");
    if (leftEarlier.length) {
      // What could not be put back stays, in a folder of the kit's folder
      // that no run removes, or else in this part folder, which the sweep
      // then keeps.
      let keptAt = "";
      try {
        between((kit, own) => {
          const kept = path.join(kit, path.basename(run.part.at).replace(/^\.easybrandkit-part-/, "easybrandkit-kept-"));
          rename(path.join(own, ".earlier"), kept);
          keptAt = kept;
        });
      } catch {
        const [, own] = places();
        if (own) keptAt = path.join(own, ".earlier");
        runs.delete(run);
        letGoPart(run.part);
      }
      said.push(keptAt ? `Some files of the earlier kit could not be put back; they are in ${shownFrom(dir, keptAt)}.` : "Some files of the earlier kit could not be put back: the hidden folder they are in is not there any more.");
    }
    if (leftNew.length) said.push(`${leftNew.join(", ")} of the new kit could not be taken out of it again.`);
    throw new SaveError(said.join(" "));
  }
  ended(run);
  // pages/ with nothing left in it, from an earlier run with --facts. Only a
  // real folder: on Windows, rmdir removes a link to a folder.
  if (pagesFolder && !run.way.wrong() && inside(target, "pages/")) {
    try {
      fs.rmdirSync(path.join(target, "pages"));
    } catch {
      // Holding files.
    }
  }
  // The earlier kit is to go now: under another name first, since the sweep
  // keeps a part folder whose .earlier holds files, and this one can be left
  // when a file in it is held open.
  try {
    fs.renameSync(aside, path.join(ownFolder(run), ".replaced"));
  } catch {
    // Removed below all the same.
  }
  removePart(run.part);
  for (const folder of [target, path.dirname(target)]) if (!run.way.wrong()) sweep(folder, run.part.disk);
}

// The newest change in a folder, two levels down. A folder this user may
// list but not look into counts as changed just now, so it is kept: its
// files could not be removed anyway.
function touched(folder) {
  let newest = 0;
  const look = (at, depth) => {
    let s;
    try {
      s = lstat(at);
    } catch {
      newest = Date.now();
      return;
    }
    if (!s) return;
    newest = Math.max(newest, s.mtimeMs);
    if (depth > 0 && s.isDirectory()) {
      let names = [];
      try {
        names = fs.readdirSync(at);
      } catch {
        return;
      }
      for (const name of names) look(path.join(at, name), depth - 1);
    }
  };
  look(folder, 2);
  return newest;
}

// Where the files of a part folder are: in the one folder in it, or, in one of
// 0.5.0 or older, in itself. A link of such a name is none.
function workOf(part) {
  try {
    const work = fs.readdirSync(part, { withFileTypes: true }).find((entry) => entry.isDirectory() && WORK.test(entry.name));
    return work ? path.join(part, work.name) : part;
  } catch {
    // Not there, or not for this user to look into.
    return part;
  }
}

// The part folders of runs killed outright, in folder. One whose .earlier
// holds files is kept: those are an earlier kit that was not put back. And
// only a folder as a run makes it, a real one of this user's with mode 0700,
// is taken for one, as anyone can give a folder such a name. A disk can keep
// no modes, or give every file one owner of its own: disk, what this run's
// own part folder was there (diskOf()), shows it, for the folders on the same
// disk. All that goes is the folder a run made in it, and then, with nothing
// else in it, the part folder itself: a folder of the user's that was given
// such a name keeps what it holds, and so does a part folder of 0.5.0 or
// older, which holds no such folder.
// It runs once a kit is in place, so it never throws: a folder it cannot look
// at stays.
function sweep(folder, disk) {
  let names = [];
  try {
    names = fs.readdirSync(folder);
  } catch {
    return;
  }
  for (const name of names) {
    const part = PART.exec(name);
    if (!part) continue;
    const at = path.join(folder, name);
    try {
      if ([...runs].some((run) => run.part.at === at)) continue;
      const s = lstat(at);
      if (!s || !s.isDirectory()) continue;
      const same = s.dev === disk.dev;
      if (!mine(s) && !(same && s.uid === disk.uid)) continue;
      if ((s.mode & 0o777) !== 0o700 && !(same && disk.mode !== 0o700)) continue;
      const work = workOf(at);
      if (running(Number(part[1])) || Date.now() - touched(work) < STALE || holdsFiles(path.join(work, ".earlier"))) continue;
      if (work !== at) remove(work);
      removeEmpty(at);
    } catch {
      // Kept.
    }
  }
}

module.exports = { OUT_ROOM, OWN_ROOM, OUT_MOST, PART, KEPT, LOCK, COMING, STALE, LOCK_STALE, SaveError, isRunName, workOf, swapping, wayTo, mayWrite, shownFrom, toldPlainly, removedFrom, makeFolder, gone, dropNew, startRun, discardRun, discardRuns, savedRuns, saveRun, sweep };
