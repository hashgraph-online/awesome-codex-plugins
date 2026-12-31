"use strict";

// The files a run reads by their names: how one is opened, so that whatever
// has the name holds the run up for nothing, and how each file the run was
// given is known again, so that a run reads one file and no two. The file is
// the same in every kit that has it, and so is its test, test/given.test.js: a
// change to one is a change to all.

const { createHash } = require("crypto");
const fs = require("fs");
const path = require("path");

// What `read` makes of the regular file at a name, given its descriptor and
// the look at it, or null where something else has the name. A look at a name
// and a read by it are two steps, and a named pipe can come to the name in
// between: an open of one waits in the system for a writer, where neither
// Ctrl-C nor a kill reaches the run. So the file is opened without waiting,
// asked what it is by its descriptor and read from there (kit lessons 3.2). An
// open that fails throws the system's own error, as one of a name that is not
// there. With `follow` false a link at the name is not followed.
function ofFile(file, read, { follow = true } = {}) {
  const { O_RDONLY, O_NONBLOCK = 0, O_NOFOLLOW = 0 } = fs.constants;
  const fd = fs.openSync(file, O_RDONLY | O_NONBLOCK | (follow ? 0 : O_NOFOLLOW));
  try {
    const stat = fs.fstatSync(fd);
    return stat.isFile() ? read(fd, stat) : null;
  } finally {
    fs.closeSync(fd);
  }
}

// A look at what a name leads to, its numbers whole, or null where there is
// none: NTFS gives a file a number past what a double holds.
function look(at) {
  try {
    return fs.statSync(at, { bigint: true });
  } catch {
    return null;
  }
}
const alike = (x, y) => Boolean(x && y && x.ino) && x.dev === y.dev && x.ino === y.ino;

// Whether a file's time is too near to a look at it, begun at `asked`, to tell of
// a write that comes next: two writes within one tick of the system's clock have
// one time, and a memory card's clock ticks every two seconds. One still to come,
// as of a disk whose clock runs ahead, is too near as well.
const near = (was, asked) => was.mtimeNs > (BigInt(asked) - 2000n) * 1000000n;

const OTHER = "another file came in its place while the run worked";
const WRITTEN = "it changed while the run worked. Run it again once nothing writes to it";

// The longest file that is known by what it holds too: a document, a picture, a
// voice or a track, read whole in a tenth of a second. A longer one, as most
// films are, is known by its size and the time it was written alone.
const HELD_MOST = 64 * 1024 * 1024;

// What the file at a path holds, told by its digest, or null for a longer one
// and for one that is not to be read. No more is read than its size says, as
// one that something writes to can grow without end. It is read by place: on
// macOS the open of /dev/stdin is the process's own, and a read that moves its
// place would leave nothing for the one that reads the file for the run.
function holds(at) {
  try {
    return ofFile(at, (fd, { size }) => {
      if (size > HELD_MOST) return null;
      const sum = createHash("sha256");
      const bytes = Buffer.allocUnsafe(1024 * 1024);
      for (let left = size, n; left > 0 && (n = fs.readSync(fd, bytes, 0, Math.min(left, bytes.length), size - left)); left -= n) sum.update(bytes.subarray(0, n));
      return sum.digest("hex");
    });
  } catch {
    return null;
  }
}

// Each file the run was given as it was when the run first asked about it:
// `file`, the name it was given by, `at`, the path the system opened, `was`,
// the look at it, `near`, whether its time was too near to that look, `sum`,
// what it held, `once`, see keepGiven(), and `home`, the look at the folder it
// was in, for links.js holdWay(). By every path the run has asked by, and by
// the one path.resolve() makes of the first of them.
const kept = new Map();
const known = new Map();

// The whole path the system opens by a name. A `..` in it goes up from where
// the name before it leads, where path.resolve() takes that name back: behind a
// link the two are two files. Windows takes the name back too.
const opened = (file) => (path.sep === "\\" ? path.resolve(file) : path.isAbsolute(file) ? file : `${process.cwd()}/${file}`);

// Why the file at a path is no longer the one that was kept, or null. Its size
// and the time it was written tell that something wrote into it, as `cp new.wav
// take.wav` does or a program that renders to the same name; its number on the
// disk, that another file took the name. Another name for the file, other
// rights or a read change none of these. One saved again as it was is told of
// too: it was cut short and half there meanwhile, and what a program read of it
// then is not what it holds. A disk can number a file anew: at every look, as
// some reached over a network do, or once the system has let the file go from
// its memory, as FAT and exFAT do, so on a memory card a run that read a film
// of gigabytes was told that another file had come in its place. So one of the
// same size and time under another number is the same file where it holds what
// it held, and so is one whose time is too near to the last look to tell; a
// longer one is as it is. One that is gone, or gives no look, is left to the
// read that follows, which has the words for that.
function changed(at, one) {
  const asked = Date.now();
  const now = look(at);
  if (!now) return null;
  const own = alike(now, one.was) || !alike(now, look(at));
  if (now.size !== one.was.size || now.mtimeNs !== one.was.mtimeNs) return own ? WRITTEN : OTHER;
  if ((!own || one.near) && one.sum) {
    const sum = holds(at);
    if (!sum && own) return null;
    if (sum !== one.sum) return own ? WRITTEN : OTHER;
  }
  one.was = now;
  one.near = near(now, asked);
  return null;
}

// Asked before each time the kit, or a program of its, opens a file the run was
// given: why it is no longer the file the run knows, in the words that follow
// "Cannot read <file>: ", or null. The first time it is asked it keeps the file
// as it is then. A run reads such a file more than once, as to tell what it is,
// to measure it and to draw it, and one written over in between gave a result
// that was neither file's, with exit code 0 (kit lessons 2.10). A document that
// the kit reads whole in one go, `once`, is asked about as it is opened alone,
// and not by changedGiven(): what is saved there later is the next run's.
function keepGiven(file, { once = false } = {}) {
  const at = opened(file);
  if (!kept.has(at)) {
    const asked = Date.now();
    const was = look(at);
    const resolved = path.resolve(file);
    // The same file by another name of its path is known from its first look on.
    const other = known.get(resolved);
    if (other && alike(was, look(other.at))) kept.set(at, other);
    else {
      if (was && was.isFile()) {
        const one = { file, at, was, near: near(was, asked), sum: holds(at), once, home: look(path.dirname(resolved)) };
        kept.set(at, one);
        if (!other) known.set(resolved, one);
      }
      return null;
    }
  }
  const one = kept.get(at);
  one.once = one.once && once;
  return changed(at, one);
}

// Asked once the last of them is read, before the run's own files go to their
// place: the first file it was given that is no longer the one it read, as
// { file, why }, or null.
function changedGiven() {
  for (const [at, one] of kept) {
    const why = one.once ? null : changed(at, one);
    if (why) return { file: one.file, why };
  }
  return null;
}

// The look at the folder a given file was in as it was kept, or null.
const homeOf = (file) => (known.get(path.resolve(file)) || { home: null }).home;

// Nothing kept any more, as where one process does another run after this one.
const forgetGiven = () => {
  kept.clear();
  known.clear();
};

module.exports = { ofFile, keepGiven, changedGiven, homeOf, forgetGiven };
