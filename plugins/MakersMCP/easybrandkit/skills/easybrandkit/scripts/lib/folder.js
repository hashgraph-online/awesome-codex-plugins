"use strict";

// The kit's folder: its name where none is given, what its path may be, and
// what it holds, so whether a run may put a kit there, read before a run
// starts and again as its files go in, without changing anything. A folder
// that holds someone else's files is refused, and so is one that a run
// killed outright left without the earlier kit's brand.json, with what to do
// about it.

const fs = require("fs");
const path = require("path");
const { FACT_FILES } = require("./facts");
const { listingOf } = require("./stores");
const { readSmall } = require("./out");
const { OUT_ROOM, OUT_MOST, OWN_ROOM, PART, KEPT, COMING, isRunName, workOf, swapping, wayTo, mayWrite, shownFrom } = require("./run");
const { PATH_MOST, NAME_MOST, bytes, longName, oddIn, pastDisk } = require("./paths");
const { cut } = require("./params");

// The names a kit gives the files its brand.json lists: logo-01.png and its
// .svg, screen-01.png, card.png, and the icon, the screenshots and the
// profile picture of each source kit.js SOURCE_ORDER names, as stores.js
// imageInfo() tells their kind. The same in every release since 0.1.0.
const LISTED = /^(?:logo-\d{2}\.(?:png|svg)|screen-\d{2}\.png|card\.png|(?:appstore|googleplay|x|youtube|linkedin|threads|pinterest)-(?:icon|profile|shot-\d{2})\.(?:png|jpg|webp))$/;

// The files an earlier kit lists, by name only: a brand.json someone edited,
// or that came with someone else's files, cannot point a new kit's move
// outside the folder or at a file the kit does not write. One of any other
// name is the user's own, and stays.
function kitFiles(kit) {
  const files = [
    ...[].concat(kit.logos || []).flatMap((logo) => [logo && logo.file, logo && logo.svg]),
    ...[].concat(kit.screenshots || []).map((shot) => shot && shot.file),
    kit.card && kit.card.file,
    ...[].concat(kit.stores || []).flatMap((source) => [].concat((source && source.assets) || []).map((asset) => asset && asset.file)),
  ];
  return files.filter((file) => typeof file === "string" && file).map((file) => path.basename(file)).filter((file) => LISTED.test(file));
}

// The names every kit writes, whatever its brand.json lists.
const KIT_NAMES = ["brand.json", "BRAND.md", "_brand.yml", ...FACT_FILES];

function readKit(dir) {
  try {
    const kit = JSON.parse(readSmall(path.join(dir, "brand.json")));
    return kit && kit.version === 1 ? kit : null;
  } catch {
    return null;
  }
}

// Whether that is a folder itself, not a link to one.
function isFolder(at) {
  try {
    return fs.lstatSync(at).isDirectory();
  } catch {
    return false;
  }
}

// Where the brand.json of an earlier kit waits when a run did not finish
// putting its own kit in the folder: in the .earlier of that run's part
// folder, when the run was killed while its files moved, or in the folder
// its error named, when the moves could not be undone. Only those in the
// kit's folder are looked at: one next to it could be another folder's. And
// only folders: what is behind a link belongs elsewhere.
function earlierAside(target) {
  let names = [];
  try {
    names = fs.readdirSync(target).sort();
  } catch {
    return "";
  }
  for (const name of names) {
    const at = PART.test(name) ? path.join(workOf(path.join(target, name)), ".earlier") : KEPT.test(name) ? path.join(target, name) : "";
    if (at && isFolder(path.join(target, name)) && isFolder(at) && readKit(at)) return at;
  }
  return "";
}

// The part folder there that another user's run left, or "": it is open to
// that user alone, so whether the earlier kit waits in it cannot be seen.
function shutAside(target) {
  for (const name of fs.readdirSync(target).sort()) {
    if (!PART.test(name)) continue;
    try {
      fs.lstatSync(path.join(target, name, ".earlier"), { throwIfNoEntry: false });
    } catch (err) {
      if (err.code === "EACCES" || err.code === "EPERM") return path.join(target, name);
    }
  }
  return "";
}

// What a run killed while its files moved in had brought into the folder
// under names the folder did not hold before: moving the earlier kit's
// files back leaves these, and a later run would take them for the user's
// own. The run wrote those names down in its part folder before its first
// move, so a file of the earlier kit's or of the user's is never among
// them, also once some were moved back by hand: those named are the ones
// that are in the folder and no longer in the part folder, "pages/" for a
// pages folder that moved in whole.
function broughtIn(target, aside) {
  if (path.basename(aside) !== ".earlier") return [];
  const part = path.dirname(aside);
  let names;
  try {
    names = JSON.parse(readSmall(path.join(part, COMING)));
  } catch {
    return [];
  }
  const there = (at) => {
    try {
      return Boolean(fs.lstatSync(at, { throwIfNoEntry: false }));
    } catch {
      return false;
    }
  };
  // Only names a run writes, none that leads out of the folder and none of a
  // file of the user's, which the refusal would have them remove.
  const plain = (name) => typeof name === "string" && (name === "pages/" || KIT_NAMES.includes(name) || LISTED.test(name));
  return [].concat(names).filter((name, i, all) => plain(name) && all.indexOf(name) === i && there(path.join(target, name)) && !there(path.join(part, name)));
}

// What a run killed while its files moved in left behind in a folder that
// held no kit, so that it moved nothing aside: the names its part folder
// wrote down, as in broughtIn.
function leftByKilled(target) {
  let names = [];
  try {
    names = fs.readdirSync(target).filter((name) => PART.test(name)).sort();
  } catch {
    return [];
  }
  for (const name of names) {
    const theirs = broughtIn(target, path.join(workOf(path.join(target, name)), ".earlier"));
    if (theirs.length) return theirs;
  }
  return [];
}

// Whether a folder holds a file.
function holdsFile(at) {
  try {
    return fs.readdirSync(at, { withFileTypes: true }).some((entry) => !entry.isDirectory());
  } catch {
    return false;
  }
}

// "a", "a and b", "a, b and c".
const listed = (names) => (names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`);

const mayNotOpen = (dir, at, code) => new Error(`This user may not open ${shownFrom(dir, at)} (${code}). Pick a folder you can write in with --out.`);

// The folder a run saves in where none is given, from an address kit.js
// normalizeUrl() gave: named from the listing's store and id, or from the
// host without its www., with a hyphen for each character but a to z, 0 to
// 9, a dot and a hyphen, as makersmcp and launch-film name theirs: the
// summary prints it, and a host can hold what a shell would act on, as
// x$(id).localhost does, which is this machine's. In the folder the run was
// started in, and ASCII alone, so a letter of it is a byte. By the address's
// text alone, so that build() in easybrandkit.js judges the name before any
// work: a host of 243 characters or more, as a name of the network can
// have, or a listing's long id gives one of more than 255.
function defaultFolder(address) {
  const listing = listingOf(address);
  if (listing) return `easybrandkit-${listing.type}-${listing.id}`;
  return `easybrandkit-${new URL(address).hostname.toLowerCase().replace(/^www\./, "").replace(/[^a-z0-9.-]/g, "-")}`;
}

// The start of a folder written as a share's address with a user name and a
// password in it, //ann:pw@files.acme.com/kits, with smb: before it or none:
// not where a port or a slash follows the colon, as in //C:/kits/@acme.
const SIGNED = /^(?:[a-z][a-z0-9+.-]*:)?[/\\]{2}[^/\\:]*:(?!\d{0,5}[/\\])[^@]*@/i;

// The refusal of a folder to save in by its path's form alone, or null: one
// with a user name and a password in it, which no folder has and no line shows,
// a path past OUT_MOST bytes, which leaves no room for the longest one a run
// makes in it (run.js), or a name in it of more than NAME_MOST characters or,
// on Windows, with one that Windows takes in none (paths.js). dir: the folder
// as given, or, byDefault, the one defaultFolder() names; whole: its whole
// path, which build() does not give, as it looks at no folder, that the run was
// started in among them. Until 0.5.0 a folder of 4077 bytes or more that was
// there, or any of 4096, ended the run in Node's words, "ENAMETOOLONG: name too
// long, lstat '...'", and into a new one of 4071 to 4095 the run saved files
// that no program could open.
function folderRefused(dir, { byDefault = false, whole = null } = {}) {
  const long = bytes(whole === null ? dir : whole);
  const which = byDefault ? "The folder by default," : "--out";
  const comma = byDefault ? "," : "";
  let said = "";
  if (SIGNED.test(String(dir).slice(0, PATH_MOST))) {
    said = "--out holds a user name and a password, as a share's address can, and easybrandkit signs in to no share. Connect this computer to the share first, then give its folder with --out, without the two.";
  } else if (long > OUT_MOST) {
    said = `${which} ${cut(dir)}${comma} is ${long} bytes${whole === null ? "" : " as a whole path"}, and easybrandkit takes a folder of at most ${OUT_MOST}, as it makes paths up to ${OUT_ROOM} bytes longer in it and Linux takes none past ${PATH_MOST}. Pick a folder with a shorter path${byDefault ? " with --out" : ""}.`;
  } else {
    const name = longName(dir);
    const odd = oddIn(dir);
    if (name !== undefined) said = `${byDefault ? `${which} ${cut(dir)}, would have a name of ${name.length} characters` : `--out holds a name of ${name.length} characters, ${cut(name)}`}, longer than the ${NAME_MOST} a disk takes in one name. Pick ${byDefault ? "a" : "another"} folder with --out.`;
    else if (odd !== undefined) said = `--out holds a name with ${odd < " " ? "a control character" : `a ${odd}`} in it, which Windows takes in no name. Pick another folder with --out.`;
    else return null;
  }
  // A folder given is an argument, whose refusal exits with 2 as any other's
  // does; the one by default comes of the address, refused with 1 as an
  // address is.
  return Object.assign(new Error(said), byDefault ? { exitCode: 1 } : {});
}

// lstat, with a folder this user may not look into told plainly: the first
// one up the path whose own entry this user can see.
function look(at, dir) {
  try {
    return fs.lstatSync(at, { throwIfNoEntry: false });
  } catch (err) {
    // Below a file, or below a link that leads nowhere: checkDir finds which
    // one on its way up the path. A path or a name too long: checkDir asks
    // which, once it is at a folder that is there (hasRoom()).
    if (["ENOTDIR", "ELOOP", "ENAMETOOLONG"].includes(err.code)) return undefined;
    // What Windows answers on a share it does not reach, by no name of its own.
    if (err.code === "UNKNOWN") throw new Error(`Cannot write to ${cut(dir)}: the drive or share is not there. Pick another folder with --out.`);
    if (err.code !== "EACCES" && err.code !== "EPERM") throw err;
    let shut = path.dirname(at);
    for (;;) {
      try {
        fs.lstatSync(shut);
        break;
      } catch {
        if (path.dirname(shut) === shut) break;
        shut = path.dirname(shut);
      }
    }
    throw mayNotOpen(dir, shut, err.code);
  }
}

// Throws where the system or the disk would not take the folder target, a
// whole path, with OWN_ROOM bytes more for what a run makes in it (paths.js
// pastDisk()); by its length alone below a link that leads nowhere (lost), as
// no disk is there to ask for a name. A path past PATH_MOST by its text was
// refused before (folderRefused()). Until 0.5.0 such a folder ended the run in
// Node's words, some only once the site was read.
function hasRoom(target, dir, { lost = false } = {}) {
  const past = pastDisk(target, OWN_ROOM);
  if (!past) return;
  const size = bytes(target);
  if (past.long) throw new Error(`${cut(dir)} is ${size} bytes as a whole path, ${size + OWN_ROOM} with what easybrandkit makes in it, longer than the system takes. Pick a folder with a shorter path with --out.`);
  if (lost) return;
  throw new Error(`The name ${cut(past.name)}, of ${bytes(past.name)} bytes, is longer than the disk that holds ${cut(shownFrom(dir, past.at))} takes in one name. Pick another folder with --out.`);
}

// What the kit's folder holds, read before a run and again as its files go
// in: nothing (null), when it is not there or empty, or an earlier
// easybrandkit kit, whose file names come back: the files its brand.json
// lists, by name only, and the fixed names a kit writes. A folder that holds
// anything else is refused, so a run never mixes into or overwrites
// someone's own files, and so is a path that is not a folder or below a
// file, and one the system or its disk does not take (hasRoom()); the refusal
// of a folder whose earlier kit a run left in pieces says where its
// brand.json and its page texts are, and which files that run brought in. A
// folder that is a link is refused, one below a link that leads out of the
// folder the run was started in or that another user made, and one whose way
// leads to another folder than it did as the run first looked at it (way, see
// run.js wayTo()); one below any other link counts as the folder it leads to,
// and one below a link to nothing is refused, a link to a name its disk does
// not take among them, as nothing can be there. The part folders and the lock
// of runs do not count, and nothing is changed. With facts, a pages there that
// is not a folder is refused, since the kit does not write through it. A
// folder whose brand.json is away while another run puts its kit in counts as
// a kit (saving is false before a run, when the folder is read again under the
// run's own lock).
function checkDir(dir, { facts = false, saving = false, way = wayTo(dir) } = {}) {
  const target = path.resolve(dir);
  mayWrite(dir, way, saving);
  for (let at = target; ; at = path.dirname(at)) {
    const stat = look(at, dir);
    if (stat) {
      let real = stat;
      if (stat.isSymbolicLink()) {
        try {
          real = fs.statSync(at);
        } catch (err) {
          // A path longer than the system takes is told as that first, whatever
          // the link on its way.
          hasRoom(target, dir, { lost: true });
          if (["ENOENT", "ENOTDIR", "ENAMETOOLONG"].includes(err.code)) throw new Error(`${shownFrom(dir, at)} is a link to ${fs.readlinkSync(at)}, which is not there. Pick a folder with --out.`);
          if (err.code === "ELOOP") throw new Error(`${shownFrom(dir, at)} is a link that does not lead to a folder. Pick a folder with --out.`);
          throw err;
        }
      }
      if (!real.isDirectory()) throw new Error(`${shownFrom(dir, at)} is a file, not a folder. Pick a folder with --out.`);
      hasRoom(target, dir);
      // A folder up the path: the run makes the rest, on its disk.
      if (at !== target) return null;
      break;
    }
    if (path.dirname(at) === at) return null;
  }
  // A folder this user may list but not open: nothing in it can be read or
  // moved. Windows has no such folder.
  try {
    fs.accessSync(target, fs.constants.X_OK);
  } catch (err) {
    if (err.code === "EACCES" || err.code === "EPERM") throw mayNotOpen(dir, target, err.code);
    throw err;
  }
  let names;
  try {
    names = fs.readdirSync(target).filter((name) => !isRunName(name));
  } catch (err) {
    if (err.code === "EACCES" || err.code === "EPERM") throw new Error(`This user may not read ${dir} (${err.code}). Pick a folder you can write in with --out.`);
    throw err;
  }
  let old = names.length ? readKit(target) : null;
  if (!old && !saving) {
    // Another run may be putting its kit in place right now, with brand.json
    // or every file of the earlier kit aside: this run reads the folder
    // again when it saves. Or it was done between two looks, and the next
    // run has just begun, so the folder counts as left in pieces only when
    // two reads find no brand.json and no lock is seen around them.
    for (let reads = 0; !old && reads < 2; reads++) {
      if (swapping(target)) return [...KIT_NAMES];
      old = readKit(target);
    }
    if (!old && swapping(target)) return [...KIT_NAMES];
  }
  if (!old) {
    // A run killed while its files moved can leave the earlier kit aside,
    // with some of its own files in the folder or none: another folder
    // would leave that kit in pieces for good.
    const aside = earlierAside(target);
    if (aside) {
      const shown = shownFrom(dir, aside);
      const theirs = broughtIn(target, aside);
      const remove = theirs.length ? `remove ${listed(theirs)}, which that run brought in too, ` : "";
      // The earlier kit's page texts wait in a pages folder of their own: a
      // folder cannot be moved over the kit's pages folder, which holds that
      // run's page texts or the user's files.
      const back = holdsFile(path.join(aside, "pages"))
        ? `Move the files in ${path.join(shown, "pages")} back into ${path.join(dir, "pages")}, and the other files in ${shown} back into ${dir}`
        : `Move them back into ${dir}`;
      throw new Error(`${dir} holds no brand.json: a run that did not finish putting its kit in place left the earlier kit's brand.json in ${shown}, with the files it had moved aside. ${back}, replacing any files of the same name there, which are that run's, ${remove}and run again.`);
    }
    if (names.length === 0) return null;
    const theirs = leftByKilled(target);
    if (theirs.length) throw new Error(`${dir} holds no earlier brand kit, only what a run that did not finish putting its kit in place left there: ${listed(theirs)}. Remove ${theirs.length === 1 ? "it" : "them"} and run again, or pick another folder with --out.`);
    const shut = shutAside(target);
    if (shut) throw new Error(`${dir} is not empty and holds no brand.json, but the hidden folder ${shownFrom(dir, shut)} is another user's and can hold the earlier kit of a run that did not finish. Have that user run easybrandkit there again, or pick another folder with --out.`);
    throw new Error(`${dir} is not empty and holds no earlier brand kit. Pick another folder with --out.`);
  }
  const pages = facts && fs.lstatSync(path.join(target, "pages"), { throwIfNoEntry: false });
  if (pages && !pages.isDirectory()) {
    throw Object.assign(new Error(`${path.join(dir, "pages")} is ${pages.isSymbolicLink() ? "a link" : "a file"}, and --facts saves the text of each page it reads in a folder by that name. Move it away, or pick another folder with --out.`), { earlierKit: dir });
  }
  return [...new Set([...kitFiles(old), ...KIT_NAMES])];
}

module.exports = { checkDir, defaultFolder, folderRefused };
