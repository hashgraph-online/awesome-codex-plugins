"use strict";

// What the paths a run takes may be: the folder it saves in, the temp folder
// and CHROME_PATH. By their form alone, on every system alike but for what
// Windows takes in no name (oddIn()), each is judged before any work and with
// no look at the disk, and held so that the longest path the kit then makes
// inside it stays within PATH_MOST: the room for that is counted where those
// paths are named (run.js OUT_ROOM, chrome.js TEMP_ROOM). What else the system
// or a disk does not take it is asked for itself, as the run starts
// (pastDisk()). A path past its bound had failed once the work was under way,
// in Node's own words, or had made files no program could open.

const fs = require("fs");
const path = require("path");

// The longest path Linux takes, in bytes: its PATH_MAX, 4096, counts the NUL
// that ends a path. macOS takes none of 1024 bytes, and Windows takes longer
// ones.
const PATH_MOST = 4095;
// The most characters of UTF-16 a name in a path may have, as NTFS counts
// them, on Linux too. ext4 takes 255 bytes, so a name within this can still
// be too long for the disk it would go on.
const NAME_MOST = 255;
// The most digits a process's id has on any system.
const PID_MOST = 10;

const bytes = (text) => Buffer.byteLength(String(text));

// The first name in a path, as it is given, of more than NAME_MOST
// characters, or undefined. The folder the run was started in, whose names a
// disk took, is not looked at.
const longName = (given) => String(given).split(process.platform === "win32" ? /[\\/]/ : "/").find((name) => name.length > NAME_MOST);

// The first character in the names of a path, as it is given, that Windows
// takes in no name, or undefined, as on every other system, which takes them.
// A look at such a name finds nothing there, and only the making of it fails.
// What the path starts with there, as C:\ and \\?\C:\ do, is no name.
function oddIn(given) {
  if (process.platform !== "win32") return undefined;
  const names = String(given).slice(path.win32.parse(String(given)).root.length);
  return /[<>:"|?*\u0000-\u001f]/.exec(names)?.[0];
}

// The refusal of a run whose own start folder the system does not name, or
// null: it was removed since, as by another shell, its path is longer than
// the system takes, or the system does not give it, as macOS where the
// terminal has no permission for the folder. No run makes a kit from there,
// one whose paths are all whole neither, as the thread that reads a site's
// logos (logos.js findLogos()) does not start: it is refused as the run takes
// its parameters. Until 0.5.0 a run ended in Node's words for it, "ENOENT: no
// such file or directory, uv_cwd", or, its paths whole, once the site was
// opened, in words that said the site could not be read.
function startRefused() {
  let said;
  try {
    process.cwd();
    return null;
  } catch (err) {
    if (err.code === "ENOENT") said = "The folder easybrandkit was started in is not there any more: run it from one that is there";
    else if (["ENOBUFS", "ERANGE", "ENAMETOOLONG"].includes(err.code)) said = "The folder easybrandkit was started in has a path longer than the system takes: run it from a folder nearer the root";
    else said = `The system does not give the path of the folder easybrandkit was started in (${err.code || err.message}): run it from another folder`;
  }
  return Object.assign(new Error(said), { exitCode: 1 });
}

// A path made whole from the folder the run was started in, where the system
// names that one.
function wholeOf(given) {
  const refused = startRefused();
  if (refused) throw refused;
  return path.resolve(given);
}

// What the system, or the disk it would go on, does not take of target, a
// whole path, with `room` bytes more for what a run makes in it: null where
// they take it, { long: true } where the path is too long, and else
// { name, at }, the first name in it too long for the disk that holds at,
// the last folder up that path that is there. Asked by a look, which makes
// nothing and is answered ENAMETOOLONG where making it would be.
//
// The whole path first, as the system answers the same for a path longer
// than it takes, 1023 bytes on macOS, as for a name longer than its disk
// takes: one as long, but of names of one letter below at, so that a long
// path is never blamed on a name in it. A link in at can lead deeper than the
// path's text says, and counts there.
//
// Then each name still to be made, right in at: how long a name may be is
// the disk's own to say, 255 bytes on ext4 and 255 characters of UTF-16 on
// NTFS, on Linux too. A look at the whole path stops at the first folder that
// is not there, and says nothing of the names after it.
function pastDisk(target, room = 0) {
  const answer = (look, at) => {
    try {
      look(at);
      return "";
    } catch (err) {
      return err.code;
    }
  };
  const tooLong = (at) => answer(fs.lstatSync, at) === "ENAMETOOLONG";
  const coming = [];
  let at = target;
  for (; answer(fs.statSync, at) && path.dirname(at) !== at; at = path.dirname(at)) coming.unshift(path.basename(at));
  const rest = bytes(target) + room - bytes(at);
  if (tooLong(`${at}${`${path.sep}a`.repeat(rest >> 1)}${"a".repeat(rest % 2)}`)) return { long: true };
  const name = coming.find((each) => tooLong(path.join(at, each)));
  return name === undefined ? null : { name, at };
}

module.exports = { PATH_MOST, NAME_MOST, PID_MOST, bytes, longName, oddIn, wholeOf, pastDisk };
