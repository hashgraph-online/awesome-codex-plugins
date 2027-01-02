"use strict";

// The folder a run makes for itself in the system's temp folder. /tmp leaves
// each user their own names there, by its sticky bit, but TMPDIR can name any
// folder, a team's among them. Whoever may write in that one may give what is in
// it another name at any moment, and something else of the person's the name a
// run goes by (kit lessons 3.36): the run would then write into that, have a
// browser start from it, and take it away at its end. The file is the same in
// every kit that has it, and so is its test, test/temp.test.js: a change to one
// is a change to all.

const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");

// Whether others may give what this user has in the folder `place` another name:
// the folder is another user's, or others may write in it and it has no sticky
// bit. Root may do so in any folder. One that gives no look is told by the step
// that needs it.
function othersRename(place) {
  try {
    return toOthers(fs.statSync(place, { bigint: true }));
  } catch {
    return false;
  }
}
const toOthers = ({ uid, mode }) => typeof process.getuid === "function" && (![0n, BigInt(process.getuid())].includes(uid) || ((mode & 0o022n) !== 0n && (mode & 0o1000n) === 0n));

const look = (at) => {
  try {
    const stat = fs.lstatSync(at, { bigint: true });
    return stat.isDirectory() ? stat : null;
  } catch {
    return null;
  }
};
const alike = (a, b) => Boolean(a && b && a.ino) && a.dev === b.dev && a.ino === b.ino;

// Whether the disk of the folder at `at`, by `was`, the look at it, and one more,
// numbers a folder anew at every look, as some reached over a network do, or not
// at all. Asked once, as a run's folder is made, by a name that nobody else can
// give another folder there: a name that somebody changes all the while looks the
// same, and a folder of the person's would pass for the run's.
function numbersAnew(at, was) {
  const now = look(at);
  return Boolean(now && was) && !alike(now, was);
}

// Whether the folder at `at` is the one that `was`, a look at one, is of. A disk
// that numbers folders `anew` tells no two of one user apart, and the one at the
// name is taken for it there.
const still = (at, was, anew) => same(look(at), was, anew);
const same = (now, was, anew) => alike(now, was) || Boolean(anew && now && was && now.uid === was.uid);

// A look at the folder `dir` is in, through a link where the temp folder is one,
// if nobody else may give what is in it another name. Else null.
function roomOf(dir) {
  try {
    const stat = fs.statSync(path.dirname(dir), { bigint: true });
    return toOthers(stat) ? null : stat;
  } catch {
    return null;
  }
}

// The folders made, each with a look at it, at the one around it where it has one,
// and at the one it is in, `room`, where nobody else may change names in that.
const made = new Map();

// A new folder for this run alone in the folder `place`, named `start` and six
// characters more, as fs.mkdtemp() makes one. Where others may give that one
// another name, what the run gets is a folder in it, whose name, 16 hex digits,
// nobody else can read there: a path below it leads into the run's own folder,
// or nowhere. That is as much as a name can do: a program the run starts there,
// as a browser is told its folder on its command line, shows the name to whoever
// lists the machine's processes, so what the run removes there is asked about
// first (isMade()).
// On a disk that keeps no modes, as one with NTFS or FAT may be mounted, every
// folder is open to all who reach the disk, and whose all are is what the disk was
// mounted with. So the folder just made is held against the one made in it: that
// one is this user's, and shut to all others, wherever a folder can be.
function makeTemp(place, start) {
  const outer = fs.mkdtempSync(path.join(place, start));
  if (!othersRename(place)) {
    const own = look(outer);
    made.set(outer, { own, room: roomOf(outer), anew: numbersAnew(outer, own) });
    return outer;
  }
  const around = look(outer);
  const own = path.join(outer, crypto.randomBytes(8).toString("hex"));
  let inner = null;
  let anew = false;
  try {
    if (around) {
      fs.mkdirSync(own, { mode: 0o700 });
      inner = look(own);
      anew = numbersAnew(own, inner);
    }
  } catch (err) {
    // Another user's folder may take none of this one's.
    if (around.uid === BigInt(process.getuid())) {
      drop(outer);
      throw err;
    }
  }
  const open = ({ mode }) => (mode & 0o077n) !== 0n;
  if (!inner || inner.uid !== around.uid || (open(around) && !open(inner)) || !still(outer, around, anew)) {
    if (inner) drop(own);
    throw new Error(`another folder came in the place of ${outer} as it was made, in a temp folder where others may do that`);
  }
  made.set(own, { own: inner, room: toOthers(around) ? null : around, outer, around, anew });
  return own;
}

// Removes an empty folder. One with something in it stays.
function drop(at) {
  try {
    fs.rmdirSync(at);
  } catch {
    // Not empty, or not there.
  }
}

// Whether `dir`, a folder of makeTemp()'s, is there under its name still. Asked
// before it is removed, and before anything there is moved or removed by name.
const isMade = (dir) => made.has(dir) && still(dir, made.get(dir).own, made.get(dir).anew);

// Whether what has the name of `dir` now, a folder of makeTemp()'s, is the run's
// to remove: that folder, or one made there again after it, as a browser's helper
// does as it ends. The second only in the very folder the first was in, where
// nobody else could have put it: by a link in the place of that one, the name led
// to a folder of the person's in /tmp.
function isOurs(dir) {
  const { room, anew } = made.get(dir) || {};
  return isMade(dir) || Boolean(room && same(roomOf(dir), room, anew));
}

// Once `dir` is removed: the folder around it goes too, where it has one and that
// is empty, and it is known no more.
function forgetTemp(dir) {
  const { outer, around, anew } = made.get(dir) || {};
  made.delete(dir);
  if (outer && still(outer, around, anew)) drop(outer);
}

module.exports = { othersRename, makeTemp, isMade, isOurs, forgetTemp };
