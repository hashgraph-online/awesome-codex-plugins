"use strict";

// The browser: a Chrome, Chromium, Edge or Brave already on this machine,
// started headless with a throwaway profile and driven over the DevTools
// protocol through a pipe of its own. It opens no port, so no other program
// on the machine, another user's run among them, can reach it. Every
// request it sends goes through the kit's own proxy (see proxy.js), which
// judges it by the run's rule, and it looks no name up itself: every name
// fails in its own lookup but 127.0.0.1. So what it asks the host of
// Chrome's own reports for, the one host it is started to ask past the
// proxy, ends inside it with nothing sent, and a Chrome policy that turns on
// the DNS over HTTPS the kit turns off has it reach that server only where
// the policy names it at 127.0.0.1 (see launch). Nothing is downloaded.

const fs = require("fs");
const os = require("os");
const path = require("path");
const dgram = require("dgram");
const crypto = require("crypto");
const { spawn } = require("child_process");
const { timeLeft, outOfTime, sleep, LONGEST_TIMER } = require("./time");
const { browserPlace, couldNotStart, endedEarly, closedEarly, systemWords, moreFiles, ownSandbox } = require("./programs");
const { wholePath } = require("./program");
const { PATH_MOST, NAME_MOST, bytes, longName, wholeOf, pastDisk } = require("./paths");
const { cut } = require("./params");
const { gone } = require("./run");
const { plainText } = require("./text");
const { startProxy, keyOf, OWN_NAME } = require("./proxy");
const { UNRESOLVED, REPORTS_HOST } = require("./address");
const { ofFile } = require("./given");
const { othersRename, makeTemp, isMade, isOurs, forgetTemp } = require("./temp");
const { signIns } = require("./signin");

// The browser this run would start, or "" when none is found or what is
// found cannot be started (browserPlace in programs.js says why).
function findChrome() {
  try {
    return browserPlace().file;
  } catch {
    return "";
  }
}

// The programs Chrome on Linux hands an address that is not a web address
// to, such as mailto:, news: and snews:, which it opens without asking, when
// it has no session bus to reach the desktop's portal over:
// xdg-settings, asked first whether the browser is itself the one for such
// addresses, and xdg-mime, which it runs, xdg-email and xdg-open, and the
// browsers xdg-open goes on to.
const HANDLERS = ["xdg-open", "xdg-email", "xdg-settings", "xdg-mime", "x-www-browser", "www-browser", "sensible-browser"];
// Where the browser gets those stand-ins, no session bus and no display: on
// Linux, and on the other systems whose Chrome hands such addresses on
// through PATH or the session bus, not macOS or Windows.
const STAND_INS = process.platform !== "win32" && process.platform !== "darwin";

// The room the kit needs in the temp folder, in bytes past that folder's own
// path, for the longest path it makes there: the browser's profile,
// easybrandkit-chrome- and mkdtemp's 6 characters, and in it a stand-in,
// stand-ins/sensible-browser (standIns()): 54 in all. The links to the
// entries of the user's config folder are left out where their names do not
// fit (downloadsIn()), and the browser's socket, whose path takes far less,
// is made where it fits (tempOf()).
const TEMP_ROOM = "/easybrandkit-chrome-".length + 6 + "/stand-ins/".length + Math.max(...HANDLERS.map((name) => name.length));
const TEMP_MOST = PATH_MOST - TEMP_ROOM;
// The same for a temp folder as it is: 17 bytes more in one where others may
// change names, as the profile is there a folder with a name of 16 letters in
// the one mkdtemp makes (temp.js makeTemp()).
const tempRoom = (temp) => TEMP_ROOM + (othersRename(temp) ? 17 : 0);
// The setting that names the temp folder.
const TEMP = process.platform === "win32" ? "TEMP" : "TMPDIR";
// Each setting a program can read it from.
const TEMP_SETTINGS = ["TMPDIR", "TMP", "TEMP"];

// A socket's path on Linux holds 108 bytes, the last of them a zero.
const SOCKET_MAX = 107;
// What the browser's socket takes past the folder it is made in, in bytes:
// a folder of its own there, whose name is .org.chromium.Chromium. and 6
// characters at the longest, 29, counted as 32, and the socket in it.
const SOCKET_ROOM = 1 + 32 + "/SingletonSocket".length;

// What the browser's environment says of the temp folder, for a browser that
// starts in its profile (see launch): temp is the run's and profile the
// browser's folder in it, both whole paths, and each other setting that names
// one from the folder the run was started in is made whole.
//
// Chrome on Linux takes its temp folder from TMPDIR, makes there the socket
// that makes it one browser per profile, and ends at once where that
// socket's path is longer than SOCKET_MAX. Its temp folder there is its
// profile, never the run's, so all it makes there goes with the profile, also
// where it is killed in the middle: by its whole path where that leaves the
// socket room, and else as ".", the folder it starts in, which leaves room
// however long the path is. Until 0.5.0 it was the run's, and a run with a
// longer one than 66 bytes, as with a TMPDIR of ./tmp in many a project's
// folder, was refused; up to 0.5.2 it still was where that had room and the
// profile did not. On macOS it is the run's, and the profile where others may
// give what is made in that one another name (temp.js).
function tempOf(profile, temp) {
  const env = {};
  for (const name of TEMP_SETTINGS) if (process.env[name] && !path.isAbsolute(process.env[name])) env[name] = path.resolve(process.env[name]);
  if (!STAND_INS) return { ...env, TMPDIR: othersRename(temp) ? profile : temp };
  return { ...env, TMPDIR: bytes(profile) + SOCKET_ROOM <= SOCKET_MAX ? profile : "." };
}

// The mode of a file or a folder, as chmod takes it.
const modeOf = (at) => fs.lstatSync(at).mode & 0o777;

// A folder of the run's own in /tmp or /var/tmp for the browser's socket, in
// place of what tempOf() names, or "" where that will do. mode is the one the
// browser's profile was seen to have, which was made with 700. A disk that
// gives every folder the same mode, as NTFS does as Linux mounts it, gives it
// another, and there Chrome ends as it starts: it makes the folder of its
// socket with 700 and stops where it does not have that. The folder goes with
// the profile. Where neither place gives a folder 700, the browser is started
// as before, and how it ends is told.
function socketFolder(mode, places = ["/tmp", "/var/tmp"]) {
  if (mode === 0o700 || process.platform === "win32") return "";
  for (const place of places) {
    try {
      const made = makeTemp(place, "easybrandkit-chrome-");
      if (modeOf(made) === 0o700) return made;
      dropTemp(made, 0);
    } catch {
      // Not there, or not this user's to write in.
    }
  }
  return "";
}

// The refusal of a temp folder by its path's form alone, or null, held as a
// run takes its parameters (easybrandkit.js held()): a whole path that
// leaves no room for the browser's profile, or a name in the setting of more
// than NAME_MOST characters. What else the system or its disk does not take
// is told as the browser is to start (launch()). Until 0.5.0 the run ended in
// Node's words, "ENAMETOOLONG: name too long, mkdtemp '...'", as it made the
// profile.
function tempRefused() {
  const temp = os.tmpdir();
  const long = bytes(wholeOf(temp));
  const name = longName(temp);
  const room = tempRoom(temp);
  const most = PATH_MOST - room;
  if (long <= most && name === undefined) return null;
  const said =
    long > most
      ? `The temp folder, ${cut(temp)}, is ${long} bytes as a whole path, and easybrandkit takes one of at most ${most}, as the browser's profile it makes there takes paths up to ${room} bytes longer and Linux takes none past ${PATH_MOST}. Set ${TEMP} to a folder with a shorter path.`
      : `The temp folder's path holds a name of ${name.length} characters, ${cut(name)}, longer than the ${NAME_MOST} a disk takes in one name. Set ${TEMP} to another folder.`;
  return Object.assign(new Error(said), { exitCode: 1 });
}

// A path as a D-Bus address writes it: each byte but a letter, a digit and
// -_/.\* as %xx.
const busPath = (file) => Array.from(Buffer.from(file, "utf8"), (byte) => (/[-0-9A-Za-z_/.\\*]/.test(String.fromCharCode(byte)) ? String.fromCharCode(byte) : `%${byte.toString(16).padStart(2, "0")}`)).join("");

// A folder in the profile of stand-ins for those programs, put first on the
// browser's PATH, so that the system finds them instead: each a link to
// itself, which the system cannot follow. The browser starts such a program
// by its name with execvp, whose search of PATH ends at the first file of
// that name it cannot run for any reason but that it is not there or may
// not be run, a link round a loop (ELOOP) among them: so it ends at the
// stand-in, and no program is started. Each was a link to the system's own
// true, which did nothing, but was started all the same with the address
// on its command line, where every user of the machine could read it in
// /proc while it ran (the injection audit's EFK-P13 and P27). A link to
// itself is that on a disk mounted noexec too, as the system follows no
// link before it looks at the mount.
function standIns(profile) {
  const dir = path.join(profile, "stand-ins");
  fs.mkdirSync(dir, { mode: 0o700 });
  for (const name of HANDLERS) {
    const at = path.join(dir, name);
    fs.symlinkSync(at, at);
  }
  return dir;
}

// Chrome writes the first bytes of a file a page starts to download before
// it refuses the download (see launch), in a hidden file in the user's
// Downloads folder, .com.google.Chrome. and six letters, and removes it a
// moment later: a run stopped in that moment left the site's bytes there,
// and now and then the browser leaves the file there empty. On Linux and
// the other systems that get stand-ins, the browser finds that folder as
// xdg-user-dirs names it, in user-dirs.dirs in the config folder
// (XDG_CONFIG_HOME, ~/.config by default), so it is given a config folder in
// its profile whose user-dirs.dirs names the profile's own Downloads folder,
// which goes with the profile. That config folder links to every other
// entry of the user's own, so the browser reads the user's font and other
// settings as before; the links go with the profile, and what they lead to
// stays. Gives that config folder, and keeps the name of each link in
// linked.
function downloadsIn(profile, linked) {
  const config = path.join(profile, "config");
  const downloads = path.join(profile, "Downloads");
  fs.mkdirSync(config, { mode: 0o700 });
  fs.mkdirSync(downloads, { mode: 0o700 });
  const given = process.env.XDG_CONFIG_HOME;
  const own = path.resolve(given && path.isAbsolute(given) ? given : path.join(process.env.HOME || os.homedir(), ".config"));
  let names = [];
  try {
    names = fs.readdirSync(own);
  } catch {
    // None, or not to be read: there is nothing to keep.
  }
  for (const name of names) {
    if (name === "user-dirs.dirs") continue;
    try {
      fs.symlinkSync(path.join(own, name), path.join(config, name));
      linked.push(name);
    } catch {
      // Left out.
    }
  }
  fs.writeFileSync(path.join(config, "user-dirs.dirs"), downloadLine(downloads));
  return config;
}

// The line of user-dirs.dirs that names the browser's download folder: its
// path in double quotes, with a backslash before a quote, a backslash, a $ or
// a backquote, as the file is read. The browser reads the file by lines, 511
// bytes at most at a time, and has no form for a line feed in a path, so a
// path that has one, or that makes the line longer, was cut there, and the
// first bytes of a download were written in the folder the part before it
// names, outside the profile. Such a folder is named from the one the browser
// runs in, which is its profile (see launch).
const LINE_MOST = 511;
function downloadLine(folder) {
  const line = `XDG_DOWNLOAD_DIR="${folder.replace(/["\\$`]/g, (c) => `\\${c}`)}"\n`;
  return folder.includes("\n") || bytes(line) > LINE_MOST ? 'XDG_DOWNLOAD_DIR="/proc/self/cwd/Downloads"\n' : line;
}

// The browsers this process has open, so that a run that is stopped can end
// them at once instead of leaving them running.
const open = new Set();

// How long a wait on the browser may last: what the run has left, at least a
// second, and no more than cap where one is given. A busy machine can keep a
// browser from answering for many seconds, so the run's own limit, and not a
// fixed one, says how long its start, its tab and the connection to it are
// waited for.
const browserWait = (cap = Infinity) => Math.max(1_000, Math.min(cap, LONGEST_TIMER, timeLeft()));

// What the browser did, as an error whose words can start a sentence or
// follow "The card could not be drawn:", marked browserSaid. A run that ends
// on one adds what to do (noKit).
const browserSaid = (words, more = {}) => Object.assign(new Error(words), { browserSaid: true, outOfTime: false, ...more });

// A wait on the browser that ran out: what did not answer, and for how long.
// Its outOfTime says the run has used up its own time.
function noAnswer(what, ms) {
  const spent = outOfTime();
  return browserSaid(`${what} ${spent ? "before the run's time ran out" : `in ${Math.round(ms / 1_000)} s`}`, { noAnswer: true, outOfTime: spent });
}

const noKit = (err) => Object.assign(new Error(`${err.message}, so no kit was made. ${err.outOfTime ? "Try again, or give it more time with --timeout." : "Try again."}`), { outOfTime: err.outOfTime });

// The folders browsers of Chrome's kind make in the temp folder, by the
// name each one gives them: the one that holds the socket that makes a
// browser one per profile, and those its component updater downloads and
// unpacks into in the browser's first seconds. A browser that ends then
// leaves those, empty or with what it was fetching.
const TEMP_NAME = /^\.?(com\.google\.Chrome|org\.chromium\.Chromium|com\.microsoft\.Edge|com\.brave\.Browser)\./;
const FETCHING = /(url_fetcher_|Unpacker_BeginUnzipping)\./;

function tempNames(temp) {
  try {
    return new Set(fs.readdirSync(temp).filter((name) => TEMP_NAME.test(name)));
  } catch {
    return new Set();
  }
}

// How long an empty folder of a browser's kind is taken for one that another
// browser has just made and is about to use, in ms.
const JUST_MADE = 1_000;

// Once a browser has ended: the folders of this user's that came in the
// temp folder while it ran. A browser that ends while its component updater
// fetches or unpacks something leaves those folders with what is in them,
// whether it was killed or quit when asked, so they go with their files.
// Any other folder goes only when it is empty, so one that another browser
// is using, like the one that holds its socket, keeps its files. Another
// browser that fetched a component at that moment loses only that
// download; its pages are not touched.
//
// A browser that starts makes the folder of its socket empty and links its
// cookie there a moment later, and one whose folder went in that moment
// ended, "Failed to create .../SingletonCookie", with no kit made: another
// run's, beside this one. So an empty folder made less than JUST_MADE ago is
// left. Gives how many ms it is until the last such one is that old, 0 where
// there is none: the caller waits that long and calls this once more, when
// one still empty was left behind, as by this run's own browser that ended
// as it started.
//
// before is null for a browser whose temp folder is its profile (tempOf()):
// none of the folders in the run's is its own.
function removeTemps({ temp, before }) {
  if (!before) return 0;
  const uid = process.getuid ? process.getuid() : null;
  let wait = 0;
  for (const name of tempNames(temp)) {
    if (before.has(name)) continue;
    const at = path.join(temp, name);
    try {
      const stat = fs.lstatSync(at);
      if (!stat.isDirectory() || (uid !== null && stat.uid !== uid)) continue;
      if (FETCHING.test(name)) {
        removed(at);
        continue;
      }
      if (fs.readdirSync(at).length) continue;
      const young = Math.min(JUST_MADE, Math.ceil(JUST_MADE - (Date.now() - stat.mtimeMs)));
      if (young > 0) wait = Math.max(wait, young);
      else fs.rmdirSync(at);
    } catch {
      // Not empty any more, or gone.
    }
  }
  return wait;
}

// When a process started, on Linux, from /proc/<pid>/stat, so that a pid
// that has come round again on another process is not taken for it: null
// once it has ended (a zombie has ended too).
function startOf(pid) {
  try {
    const stat = fs.readFileSync(`/proc/${pid}/stat`, "utf8");
    const fields = stat.slice(stat.lastIndexOf(")") + 2).split(" ");
    return fields[0] === "Z" || fields[0] === "X" ? null : fields[19];
  } catch {
    return null;
  }
}

// The process Chrome has open files for a helper in its sandbox, by its
// command line, which names its type alone and no profile.
const BROKER = /[\0 ]--type=broker[\0 ]*$/;

// The processes that run on Linux, but this one: the parent of each, and,
// given a tag, those whose command line holds it. Among these are the
// brokers of helpers that have ended, in this process's own group, which a
// browser joins: such a one serves nobody. It ends by itself then, but not
// after Ctrl-\, which reaches it too: it waits 5 s for the answer of the
// crash handler, which has been killed. One whose helper runs, as another
// browser's, is left alone.
function scan(tag = "") {
  const parentOf = new Map();
  const named = [];
  const brokers = [];
  const helpers = new Set();
  let names = [];
  let own = "";
  try {
    names = fs.readdirSync("/proc");
    if (tag) own = groupIn(fs.readFileSync("/proc/self/stat", "utf8"));
  } catch {
    return { parentOf, named };
  }
  for (const name of names) {
    const pid = Number(name);
    if (!/^\d+$/.test(name) || pid === process.pid) continue;
    try {
      const stat = fs.readFileSync(`/proc/${pid}/stat`, "utf8");
      const [state, ppid] = stat.slice(stat.lastIndexOf(")") + 2).split(" ");
      if (state === "Z" || state === "X") continue;
      parentOf.set(pid, Number(ppid));
      if (!tag) continue;
      const line = fs.readFileSync(`/proc/${pid}/cmdline`, "utf8");
      if (line.includes(tag)) named.push(pid);
      else if (BROKER.test(line) && groupIn(stat) === own) brokers.push(pid);
      if (line.includes("--type=")) helpers.add(pid);
    } catch {
      // Gone already.
    }
  }
  named.push(...brokers.filter((pid) => !helpers.has(parentOf.get(pid))));
  return { parentOf, named };
}
// The process group in what /proc/<pid>/stat says.
const groupIn = (stat) => stat.slice(stat.lastIndexOf(")") + 2).split(" ")[2];

// A browser's processes on Linux: the browser and those that descend from
// it. Other systems give none, and so does a browser that has ended, whose
// pid can be another process's by now: its helpers are found by the profile
// they name (see endAll).
function processesOf(child) {
  if (process.platform !== "linux" || !child.pid || child.exitCode !== null || child.signalCode !== null) return [];
  const { parentOf } = scan();
  const found = new Set([child.pid]);
  for (let grew = true; grew; ) {
    grew = false;
    for (const [pid, ppid] of parentOf) {
      if (!found.has(pid) && found.has(ppid)) {
        found.add(pid);
        grew = true;
      }
    }
  }
  return [...found].map((pid) => ({ pid, start: startOf(pid) })).filter(({ start }) => start !== null);
}

// The crash handler a browser's processes name, on Linux, which Chrome starts
// apart from them: it is no child of theirs, so it is found by the pid
// their --crashpad-handler-pid gives. Since its reports go into the profile,
// its --database names the profile too, and so endAll, which looks for the
// processes that name the profile, also finds it and the process that
// watches it. Ctrl-\ reaches the browser's helpers too, each of them asks
// it for a crash report, and it takes hold of each one to write it. A
// helper killed while it is held stays until the handler lets go of it,
// which it can fail to do for good. So it goes with them: the one named,
// only when it is a crash handler by the name /proc gives it (the first 15
// characters of its program's name, chrome_crashpad or msedge_crashpad)
// and it started with them or after them. Chrome rewrites the command line
// of each of its processes, its own too, with spaces between its arguments,
// so a switch is read where a space or a NUL parts it from the rest. Inside
// the texts the user's settings give, the temp folder's path and the
// browser's program (settings), nothing is read: a TMPDIR that held a space
// and such a switch had the kit SIGKILL the process it named (the injection
// audit's chrome-command-line). null when none is named.
function crashHandlerOf(processes, settings = []) {
  if (process.platform !== "linux" || !processes.length) return null;
  const oldest = Math.min(...processes.map(({ start }) => Number(start)));
  for (const { pid } of processes) {
    let line = "";
    try {
      line = fs.readFileSync(`/proc/${pid}/cmdline`, "utf8");
    } catch {
      continue;
    }
    for (const text of settings) if (text) line = line.split(text).join("\0");
    const named = /(?:^|[\0 ])--crashpad-handler-pid=(\d+)(?=[\0 ]|$)/.exec(line);
    if (!named) continue;
    // 0 where Chrome runs without one.
    const handler = Number(named[1]);
    if (handler <= 1 || handler === process.pid) return null;
    try {
      if (!/crashpad/.test(fs.readFileSync(`/proc/${handler}/comm`, "utf8"))) return null;
    } catch {
      return null;
    }
    const start = startOf(handler);
    return start === null || Number(start) < oldest ? null : { pid: handler, start };
  }
  return null;
}

// A browser's processes and its crash handler, known from its launch or
// named by them now.
function withCrashHandler(entry, processes) {
  const handler = entry.crashHandler || crashHandlerOf(processes, entry.settings);
  return handler && !processes.some(({ pid }) => pid === handler.pid) ? [...processes, handler] : processes;
}

// Each of them that still runs, killed.
function killAll(processes) {
  for (const { pid, start } of processes) {
    if (startOf(pid) !== start) continue;
    try {
      process.kill(pid, "SIGKILL");
    } catch {
      // Gone already.
    }
  }
}
const allGone = (processes) => processes.every(({ pid, start }) => startOf(pid) !== start);

const pause = (ms) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);

// A folder of the browser's removed with what is in it, and whether it is
// gone. That is looked at after each try (see run.js gone()), as an ending
// browser removes files of its own there too. Tried again a little later each
// time, for ms in all at most. still is asked before each try whether the name
// is that folder's yet: where it is not, there is nothing to remove by it.
function removed(at, ms = 2_000, still = () => true) {
  const until = Date.now() + ms;
  for (let wait = 20; ; wait = Math.min(2 * wait, 200)) {
    if (!still()) return true;
    try {
      fs.rmSync(at, { recursive: true, force: true });
    } catch {
      // Something still writes in it, or no file is left to list it with.
    }
    if (gone(at)) return true;
    if (Date.now() + wait > until) return false;
    pause(wait);
  }
}

// A folder of the run's own in the temp folder (temp.js) removed for good, as
// long as its name is its own: something else that has it stays as it is. One
// that cannot be removed whole is given to byName, and what is left then is
// left for the system's temp clean-up.
function dropTemp(dir, ms, byName = () => {}) {
  if (!removed(dir, ms, () => isMade(dir))) byName();
  forgetTemp(dir);
}

// Each of a browser's processes that still runs, killed, and then each
// process whose command line names its profile, as Chrome's helpers do:
// they are found that way also once the browser has ended and they belong
// to no one, and one of them can start another a moment before it is
// killed, which would write into the profile after it was removed. Looked
// for again until a look finds none and all have ended, a second at most.
// Chrome's network service writes into the profile as it ends, so the
// profile can be removed for good only once they are all gone. Gives back
// every process it killed.
function endAll(processes, profile) {
  const ended = [...processes];
  killAll(ended);
  if (process.platform !== "linux") return ended;
  const tag = path.basename(profile);
  for (let waited = 0; waited < 1_000; waited += 20) {
    const late = scan(tag)
      .named.map((pid) => ({ pid, start: startOf(pid) }))
      .filter(({ pid, start }) => start !== null && !ended.some((known) => known.pid === pid && known.start === start));
    if (!late.length && allGone(ended)) break;
    killAll(late);
    ended.push(...late);
    pause(20);
  }
  return ended;
}

// What fs says of a write that found no room: a full disk, or a user's quota
// used up.
const NO_ROOM = new Set(["ENOSPC", "EDQUOT"]);
// A disk with less room than this left has none for a browser's profile.
const ROOM = 64 * 1024;

// Whether the disk that holds the profile takes ROOM more bytes, asked by
// writing them: the error of a write that found no room, with the path
// written, or null. A full disk and a quota used up look the same to the
// browser, and only a write tells them apart.
function noRoomIn(profile) {
  if (!isMade(profile)) return null;
  const probe = path.join(profile, "easybrandkit-room");
  try {
    fs.writeFileSync(probe, Buffer.alloc(ROOM));
    return null;
  } catch (err) {
    return NO_ROOM.has(err.code) ? Object.assign(err, { path: err.path || probe }) : null;
  } finally {
    try {
      fs.rmSync(probe, { force: true });
    } catch {
      // Removed with the profile.
    }
  }
}

// Whether the disk that holds the profile shows next to no room.
function lowOnRoom(profile) {
  try {
    const { bavail, bsize } = fs.statfsSync(profile);
    return bavail * bsize < ROOM;
  } catch {
    return false;
  }
}

// How long a browser is given to quit when asked, its answers included,
// while the run still has time.
const QUIT_WAIT = 9_000;
// How long a browser asked to quit has to say that it heard: one that does
// not is killed then.
const HEARD_WAIT = 2_000;
// A disk that shows next to no room this long has none for a profile.
const LOW_WAIT = 3_000;

// --use-mock-keychain and --password-store=basic keep Chrome on macOS from
// asking for the login keychain, which it does for a fresh profile. The
// profile is a temp folder; the user's own home and browser are untouched.
// guard is the run's rule for the addresses the browser may open and ask
// for (see address.js guardFor, holdDocuments below and proxy.js); a
// browser started without one opens no web page.
async function launch({ width, height }, { guard = null } = {}) {
  // A browser that cannot be started is told before anything is made.
  const place = browserPlace();
  // The temp folder by its full path, which the browser is given as its
  // TMPDIR too: from a relative one, the profile, the download folder its
  // Preferences name, its stand-ins, its bus and its display would all be
  // relative, and the browser takes no relative download folder, so it
  // saved into the Downloads folder of the user it runs as.
  const temp = path.resolve(os.tmpdir());
  // The folders of PATH are parted by its delimiter, so a folder of stand-ins
  // in a temp folder whose path has one in it could not come first on the
  // browser's PATH (see below), and the browser would find the real programs.
  if (STAND_INS && temp.includes(path.delimiter)) {
    throw new Error(`${place.name} was not started: the path of the temp folder, ${temp}, has a ${path.delimiter} in it, which parts the folders of PATH, so the stand-ins that keep a site from starting a program of this machine could not come first on the browser's PATH. Set TMPDIR to a folder whose path has none.`);
  }
  // A temp folder the system or its disk does not take, with the profile in
  // it, as macOS takes no path of 1024 bytes.
  const past = pastDisk(temp, tempRoom(temp));
  if (past) {
    const size = bytes(temp);
    const why = past.long
      ? `is ${size} bytes as a whole path, ${size + tempRoom(temp)} with the browser's profile in it, longer than the system takes. Set ${TEMP} to a folder with a shorter path.`
      : `holds a name of ${bytes(past.name)} bytes, ${cut(past.name)}, longer than its disk takes. Set ${TEMP} to another folder.`;
    throw new Error(`${place.name} was not started: the temp folder, ${cut(temp)}, ${why}`);
  }
  let profile;
  try {
    profile = makeTemp(temp, "easybrandkit-chrome-");
  } catch (err) {
    // A temp folder that is not there, that is no folder or that this user
    // may not write in, as a TMPDIR can name one. No room on its disk is
    // told as that (see run.js toldPlainly).
    if (NO_ROOM.has(err.code)) throw err;
    // Where others may change names, another folder can have come in its place
    // as it was made, which has no code of the system's (temp.js).
    throw new Error(`${place.name} was not started: easybrandkit could not make the browser's profile in the temp folder, ${cut(temp)}: ${systemWords(err)}.${moreFiles(err) || ` Set ${TEMP} to a folder ${err.code ? "this user" : "this user alone"} may write in.`}`);
  }
  // Where the browser makes its socket when the profile's disk keeps no mode,
  // and on macOS, whose browser is given the run's temp folder, also when
  // others may change names in that one: the profile's path in it leaves the
  // 103 bytes of a socket's path there no room most times.
  const elsewhere = socketFolder(!STAND_INS && othersRename(temp) ? 0 : modeOf(profile));
  // The links made in its config folder (see downloadsIn).
  const linked = [];
  // What is made in the profile before the browser starts: on a disk with
  // no room for it, the browser would have none for its own files either,
  // and would wait for the run's whole time.
  const room = (err, at) => {
    dropProfile();
    return NO_ROOM.has(err.code) ? Object.assign(err, { path: err.path || at }) : null;
  };
  // The profile removed. With no file left to open, a folder cannot be
  // listed, so what was made in it is removed by name.
  const dropProfile = () => {
    if (elsewhere) dropTemp(elsewhere, 0);
    dropTemp(profile, 0, dropByName);
  };
  const dropByName = () => {
    const stands = path.join(profile, "stand-ins");
    const config = path.join(profile, "config");
    for (const file of [path.join(profile, "Default", "Preferences"), path.join(profile, "Local State"), path.join(profile, "easybrandkit-output"), ...HANDLERS.map((name) => path.join(stands, name)), ...linked.map((name) => path.join(config, name)), path.join(config, "user-dirs.dirs")]) {
      try {
        if (isMade(profile)) fs.unlinkSync(file);
      } catch {
        // Not made.
      }
    }
    for (const dir of [path.join(profile, "Default"), stands, config, path.join(profile, "Downloads"), profile]) {
      try {
        if (isMade(profile)) fs.rmdirSync(dir);
      } catch {
        // Not made, or left for the system's temp clean-up.
      }
    }
  };
  // A download that starts while the browser takes no refusal (see below)
  // goes into the throwaway profile and is removed with it, not into the
  // Downloads folder of the user the browser runs as. The browser also
  // makes no connection ahead of a request and preloads no page
  // (network_prediction_options 2, never): with its default, it connected to
  // the address of a page's frame or of a page's move before the kit had
  // judged that address, and the address refused there still got the
  // connection, with no request in it, and a page's speculation rules had it
  // fetch an address ahead of the page's move there. The kit's proxy holds
  // each of those requests to the rule now (see proxy.js), but a move served
  // from such a copy is still no document the rule for pages holds, which
  // tells where a page led: each tab the kit reads pages in asks the browser
  // whether it took that (see noPreloading). It takes no signed exchange
  // either (web_package.signed_exchange.enabled): with its default, a page,
  // a frame or a prefetch that answered with one had the browser fetch the
  // certificate the exchange names, at any https address and port the site
  // wrote there, a request of its own that is no document, which the proxy
  // holds to the rule now as well, and show what the exchange holds under
  // another address than the one it came from. A browser that asks for them
  // all the same is told by the first document it asks for (see
  // holdDocuments). Its WebRTC sends UDP to a proxy's alone
  // (webrtc.ip_handling_policy, as the switch below says too), and has no
  // handling of its own for any site (webrtc.ip_handling_url, an empty
  // list): a Chrome policy that recommends WebRTC's handling for some sites
  // alone (WebRtcIPHandlingUrl) comes before the switch for those sites, so
  // a page of such a site had the browser send UDP to any address, past the
  // proxy and past the kit's check of its WebRTC, which asks at an address
  // of its own (see udpPastProxy). A user's own setting, which this profile
  // is, comes before a recommended policy; a managed one comes before it,
  // which the README says. And what Chrome's error pages ask Google by
  // themselves is not asked (alternate_error_pages.enabled false); an error
  // page's own reload of the address that failed is not one of those, and
  // this setting left it as it was (see --disable-auto-reload below). With
  // its default, Google Chrome 155 asked the kit's proxy for
  // http://connectivitycheck.gstatic.com/generate_204, which no page had
  // named, on a page whose certificate it refused, and on an https address
  // that took the connection and never answered, once it had given up on
  // that after 30 s; and on a main frame whose name was not found it asked
  // 8.8.8.8 and the system's resolver for google.com over UDP, past the
  // proxy and past its own lookup, which fails every name (see
  // --host-resolver-rules below). With the setting it asked for none of
  // them. A name is looked up in the browser, and not found there, only
  // where it asks past the proxy, which it is started to do for one host
  // (see --proxy-bypass-list below): the run's rule has no document asked
  // for there, and with this setting a main frame that was led there all
  // the same sent no such question.
  const preferences = path.join(profile, "Default", "Preferences");
  try {
    fs.mkdirSync(path.join(profile, "Default"));
    fs.writeFileSync(preferences, JSON.stringify({ alternate_error_pages: { enabled: false }, download: { default_directory: path.join(profile, "Downloads"), prompt_for_download: false }, net: { network_prediction_options: 2 }, web_package: { signed_exchange: { enabled: false } }, webrtc: { ip_handling_policy: "disable_non_proxied_udp", ip_handling_url: [] } }));
  } catch (err) {
    // No check of the kit's tells what the browser's error pages ask Google,
    // so a browser whose Preferences could not be written is not started,
    // as for its Local State below: one that failed in another way than for
    // room, as on a failing disk, started the browser with Chrome's
    // defaults, whose error pages had it ask the kit's proxy for Google's
    // connectivity check, which the proxy sent on, as that host is on the
    // public internet.
    const full = room(err, preferences);
    if (full) throw full;
    throw new Error(`${place.name} was not started: easybrandkit could not write the browser's Preferences, which keep its downloads in its throwaway profile and turn off its preloading, its signed exchanges, its WebRTC's UDP past the proxy and what its error pages ask Google, in ${temp}: ${systemWords(err)}.${moreFiles(err)}`);
  }
  // The browser asks no DNS over HTTPS server of its own (dns_over_https.mode
  // off, in its Local State, where Chrome keeps it): with its default, where
  // the system's resolver is one Chrome takes as a provider of DNS over
  // HTTPS, as 8.8.8.8 and 1.1.1.1 are, it asked the resolver for
  // that provider's server, as dns.google, and connected to it on port 443
  // itself, as Chrome sends what it asks such a server past any proxy, the
  // kit's too. No page chooses that server. The browser's own lookup, which
  // fails every name but 127.0.0.1 (see --host-resolver-rules below), holds
  // that as well: a Chrome policy (DnsOverHttpsMode), which can turn it on
  // again and which the kit cannot tell, has the browser reach its server
  // only where the policy names it at 127.0.0.1. No check of the kit's
  // tells the setting, so a browser whose Local State could not be written
  // is not started: one that failed in another way than for room, as on a
  // failing disk, started the browser with Chrome's default.
  const localState = path.join(profile, "Local State");
  try {
    fs.writeFileSync(localState, JSON.stringify({ dns_over_https: { mode: "off" } }));
  } catch (err) {
    const full = room(err, localState);
    if (full) throw full;
    throw new Error(`${place.name} was not started: easybrandkit could not write the browser's Local State, which turns its own DNS over HTTPS off, in ${temp}: ${systemWords(err)}.${moreFiles(err)}`);
  }
  // Chrome on Linux has its crash handler write the reports of its processes
  // into the user's own browser's folder (~/.config/google-chrome/Crash
  // Reports), where nothing removes them; Ctrl-\ asks for one from each of
  // its helpers. BREAKPAD_DUMP_LOCATION puts them in the throwaway profile.
  //
  // Its PATH holds only the folders this process's gives as whole paths (see
  // program.js wholePath): google-chrome on Linux is a script that starts
  // readlink, dirname, mkdir and cat by their names, and an empty entry, "."
  // and any other folder named from the one a program starts in had it start
  // those from the folder the run was started in, so a program of such a
  // name put there ran.
  const env = wholePath({ ...process.env, ...tempOf(profile, temp), ...(elsewhere ? { TMPDIR: elsewhere } : {}), BREAKPAD_DUMP_LOCATION: path.join(profile, "Crash Reports") });
  // What is in the run's temp folder of the browser's kind before it starts,
  // where it makes its own folders there too.
  const before = env.TMPDIR === temp ? tempNames(temp) : null;
  // A site can send the browser to mailto:, news: or snews:, which Chrome
  // on Linux hands on without asking: over the session bus to the desktop's
  // portal, which starts the user's own mail program with the site's
  // address, and with no session bus, to a program of the machine it finds
  // through PATH, as the user who runs the kit. So the browser gets a
  // session bus where nothing listens, a socket in its profile that is never
  // made (left unset, libdbus can look for the desktop's own bus in
  // XDG_RUNTIME_DIR), no display, which a headless browser does not use and
  // a program it starts could open a window on, and the stand-ins first on
  // its PATH, before the whole folders above. No display is DISPLAY unset and
  // WAYLAND_DISPLAY another socket in its profile that is never made, which
  // libwayland, as the path starts with /, takes as the socket itself: left
  // unset, it looks for the desktop's own wayland-0 in XDG_RUNTIME_DIR. A
  // WAYLAND_SOCKET would name a connection it has open already. On macOS
  // and Windows the browser asks the system instead, and the guard in each
  // page (openPage) is what holds there.
  if (STAND_INS) {
    try {
      env.PATH = wholePath(process.env, { first: [standIns(profile)] }).PATH;
    } catch (err) {
      const full = room(err, path.join(profile, "stand-ins"));
      if (full) throw full;
      throw new Error(`${place.name} was not started: easybrandkit could not make the stand-ins it starts the browser with in ${temp}, which keep a site from starting a program of this machine: ${systemWords(err)}.${moreFiles(err)}`);
    }
    try {
      env.XDG_CONFIG_HOME = downloadsIn(profile, linked);
    } catch (err) {
      const full = room(err, path.join(profile, "config"));
      if (full) throw full;
      throw new Error(`${place.name} was not started: easybrandkit could not make the folder the browser's downloads go into in ${temp}, which keeps the first bytes of a download out of your Downloads folder: ${systemWords(err)}.${moreFiles(err)}`);
    }
    env.DBUS_SESSION_BUS_ADDRESS = `unix:path=${busPath(path.join(profile, "no-bus"))}`;
    env.WAYLAND_DISPLAY = path.join(profile, "no-display");
    delete env.WAYLAND_SOCKET;
    delete env.DISPLAY;
  }
  // What the browser prints, in one file in the profile, in the order it
  // printed it: its first line says why one that ends before it answers
  // did, and nothing has to read it while the browser runs.
  const output = path.join(profile, "easybrandkit-output");
  let printing;
  try {
    printing = fs.openSync(output, "a", 0o600);
  } catch (err) {
    const full = room(err, output);
    if (full) throw full;
    throw new Error(couldNotStart(place, err));
  }
  // The proxy the browser's requests go through (see proxy.js), on a port
  // of 127.0.0.1 the system picks, for as long as the browser runs.
  let proxy;
  try {
    proxy = await startProxy(guard);
  } catch (err) {
    fs.closeSync(printing);
    dropProfile();
    throw new Error(`${place.name} was not started: easybrandkit could not start the proxy the browser's requests go through, on 127.0.0.1: ${systemWords(err)}.${moreFiles(err)}`);
  }
  // --remote-debugging-pipe: the browser takes the DevTools protocol on its
  // file descriptors 3 and 4, which only this process holds, and opens no
  // port for it. It starts in its profile, a folder of the run's own, and
  // never in the folder the run was started in, which can hold files from
  // anywhere, as a folder of downloads does. Each path the kit hands it is
  // whole: its program, its profile and what is named from it, and its temp
  // folder, but where that is its profile as "." (tempOf()).
  let child;
  try {
    child = spawn(
      place.file,
      [
        "--headless=new",
        "--remote-debugging-pipe",
        `--user-data-dir=${profile}`,
        `--window-size=${width},${height}`,
        "--hide-scrollbars",
        "--mute-audio",
        // No sound output either, which on Linux has the browser play a
        // page's sound into nothing, so it reaches no sound server or sound
        // device of this machine. With --mute-audio alone, a page that made
        // an AudioContext had the browser connect to the sound server in
        // XDG_RUNTIME_DIR, the desktop's own, and where XDG_RUNTIME_DIR is
        // unset, as in a container, a cron job or a CI box, PulseAudio's
        // client made a folder for it in the temp folder, pulse- and 12
        // letters or digits, and kept its link to that folder in pulse/ of
        // the config folder, which is in the profile (see downloadsIn) and
        // goes with it: each such run left one more empty folder there.
        "--disable-audio-output",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-extensions",
        "--disable-sync",
        "--use-mock-keychain",
        "--password-store=basic",
        // Letters smoothed in shades of their own color alone: a desktop set
        // to subpixel smoothing gives them red and blue edges, which would
        // stand in every picture of letters the kit takes.
        "--disable-lcd-text",
        // No HTTP/3: with it, a site's Alt-Svc answer sends the browser's
        // next requests for an address of the site to another port, or to
        // another host, over UDP, past the address the run's rule judged
        // (see holdDocuments); over TCP each goes to the host and port its
        // address names.
        "--disable-quic",
        // No reload by Chrome's own error page: left on it, Google Chrome
        // 155 asked for the failed address again about one second after the
        // failure and once more five seconds later, with no call of the
        // kit's, so a site whose page had failed got requests the run had
        // not made while the kit was at its next step (the pause before the
        // next page of --facts for one). With the switch, a tab left there
        // for 15 s asked no more. This is the error page's own reload alone:
        // inside one navigation Chrome can still send a request again by
        // itself. A site that closed its connections got such a request
        // three times, twice from the browser and once more from the kit's
        // proxy, which sends a request again on a connection of its own when
        // one it kept open fails (see proxy.js).
        "--disable-auto-reload",
        // An http address is asked for over http, as it is written: Chrome
        // tries one over https first by itself (HTTPS-Upgrades, and on
        // Chrome 157 HTTPS-First, which then refuses a site that answers on
        // no https), at an address on port 443 that the run was not given,
        // so a site of this machine or of a private network by a name under
        // a public suffix was refused before the browser tried http. It also
        // moves one to https without asking http at all when the name's DNS
        // gives an HTTPS record (UseDnsHttpsSvcb), as every name behind
        // Cloudflare does, and then a site of this machine or of a private
        // network by such a name was refused the same way. A site that wants
        // https sends its visitors there itself, and a name the browser
        // takes only over https (HSTS), as every .dev, .app and .page name in
        // the ten weeks after it was built, is still asked for over https (see
        // address.js guardFor). Without the HTTPS record, the browser gives up
        // only Encrypted Client Hello and the record's ALPN, and HTTP/3 is off
        // already.
        //
        // No Reporting API and no Web Payments either: the browser itself
        // sent a page's reports (Reporting-Endpoints with a policy's
        // report-to, Report-To with NEL) and fetched a payment method's
        // manifest (PaymentRequest's canMakePayment) at any https address
        // and port the page named, past the rule (see holdDocuments) and
        // past Chrome's own refusal of a public page's requests to this
        // machine, so a site sent a CORS preflight or a HEAD, with a path
        // of its choosing, to another program of this machine or of its
        // network whose certificate the machine trusts. The kit's proxy
        // holds those requests now as well.
        //
        // No media router either (MediaRouter): a page that asks whether a
        // cast device is there (the Presentation API) had the browser search
        // this machine's networks for one, over SSDP and mDNS multicast,
        // which goes past any proxy. Nor WebRTC's mDNS names for this
        // machine's own addresses (WebRtcHideLocalIpsWithMdns), for which
        // the browser joined the mDNS group on each of this machine's
        // networks as a page made a connection, though its WebRTC gathers no
        // address of this machine (see --webrtc-ip-handling-policy below).
        //
        // Nor what Chrome asks Google for by itself, which no page needs.
        // The browser asked the kit's proxy for each of these, and the
        // proxy sends a request for a public address on. On runs of Google
        // Chrome 155 that opened one page, within a quarter of a second of
        // the browser's start: the time
        // (http://clients2.google.com/time/1/current,
        // NetworkTimeServiceQuerying), a question about its AI Mode
        // (https://www.google.com/async/folae, AimEnabled) and a key for
        // Safe Browsing's lookups
        // (https://www.gstatic.com/ohttp_gateway/hpke_public_keys/v1/sbc_prod,
        // SafeBrowsingHashPrefixRealTimeLookups). Ten seconds after its
        // start: the models of its optimization guide
        // (https://optimizationguide-pa.googleapis.com/v1:GetModels,
        // OptimizationHints). And as it read a page with forms, a question
        // to Google's autofill server about them, six times in 13 s
        // (https://content-autofill.googleapis.com/v1/pages/...,
        // AutofillServerCommunication).
        //
        // A time from the network is more than a request. Google Chrome 158
        // builds its certificate verifier anew whenever one reaches it
        // (CertVerificationNetworkTime), and with every new verifier it
        // closes the connections of all three of its network contexts: a
        // request whose connection is being made at that moment ends with
        // net::ERR_CONNECTION_CLOSED or net::ERR_SOCKET_NOT_CONNECTED, one
        // already sent with net::ERR_CERT_VERIFIER_CHANGED. The times came
        // with the answer to the time request and with the answer to the
        // variations seed (see --disable-background-networking below). On
        // that Chrome the net log of a run of the kit as it was held seven
        // such closings; with these off it holds one, of one context, about
        // half a second before the page's request. On Google Chrome 155 the
        // net log of one run of the kit as it was held six connections
        // closed with the reason "Cert verifier changed", 0.2 s and 0.4 s
        // after the browser's start, and that of a run with these off held
        // none. With the feature off, a time from the network makes no new
        // verifier, and a certificate is judged by the machine's clock, as
        // it was before Chrome had the feature.
        //
        // Chrome reads one value of this switch, the last, so all of them
        // go in this one.
        "--disable-features=HttpsUpgrades,HttpsFirstBalancedModeAutoEnable,UseDnsHttpsSvcb,Reporting,WebPayments,MediaRouter,WebRtcHideLocalIpsWithMdns,CertVerificationNetworkTime,NetworkTimeServiceQuerying,AutofillServerCommunication,AimEnabled,SafeBrowsingHashPrefixRealTimeLookups,OptimizationHints",
        // The browser looks no name up itself: every request it sends goes
        // through the kit's proxy, which looks each name up with the run's
        // own lookup (see address.js), so every name fails in the browser
        // but 127.0.0.1, the proxy's own address. What it asks past the
        // proxy ends at this rule, with nothing sent (see
        // --proxy-bypass-list below). With its own lookup, a page's WebRTC
        // had it look up the names the page gave as the remote addresses of
        // a connection, past the proxy: a name under .local by mDNS on each
        // of this machine's networks, in a packet of the page's choosing,
        // and any other by the system's resolver. The server of DNS over
        // HTTPS a Chrome policy names fails the same way, by its name or its
        // address, unless that is 127.0.0.1.
        // ^NOTFOUND fails a name; ~NOTFOUND only changes it, which still had
        // the browser ask the network for ~NOTFOUND.
        "--host-resolver-rules=MAP * ^NOTFOUND, EXCLUDE 127.0.0.1",
        // Every request through the kit's proxy but those for one host (see
        // below), this machine's own addresses' too, which the browser
        // otherwise sends past a proxy (<-loopback> takes them off its list
        // of addresses that go past it). WebRTC sends UDP around a proxy, so
        // it may send none that does not go through one, and this proxy
        // takes none: the switch and the profile's webrtc settings (see
        // Preferences above) hold that, as the kit checks before any page
        // is opened (see udpPastProxy), but for a site a managed Chrome
        // policy sets WebRTC's handling for, and its TURN over TCP goes
        // through the proxy.
        //
        // One host goes past the proxy, the one Chrome's own reports go to
        // (REPORTS_HOST in address.js). Google Chrome 155 asked the kit's
        // proxy for https://update.googleapis.com/service/update2/json
        // within a quarter of a second of its start in each run that was
        // measured, and again a minute later: a request of its updater that
        // names one of Chrome's components and the browser's version. No
        // switch, feature or preference of Chrome's was found that keeps it
        // from asking, and on a run of the kit as it was the request was
        // answered and a download from edgedl.me.gvt1.com followed. Past
        // the proxy the browser looks the name up itself, and its lookup
        // fails every name (see --host-resolver-rules above): the request
        // ends inside the browser with net::ERR_NAME_NOT_RESOLVED, nothing
        // is sent, and no download follows. The same holds for whatever a
        // page asks that host for, so the browser can read nothing there
        // and the run's rule takes no address on it (see address.js). That
        // holds only with the resolver rules above: Chrome reads the last
        // --host-resolver-rules it is given, and with one of a program's
        // own after the kit's the browser looked the name up with the
        // system's resolver and went to connect to its address past the
        // proxy.
        `--proxy-server=http://127.0.0.1:${proxy.port}`,
        `--proxy-bypass-list=<-loopback>;${REPORTS_HOST}`,
        "--webrtc-ip-handling-policy=disable_non_proxied_udp",
        // Chrome's own switch against what several of its parts ask the
        // network for in the background. Without it, Google Chrome 155
        // asked the kit's proxy for its variations seed
        // (https://clientservices.googleapis.com/chrome-variations/seed)
        // 0.1 s after its start.
        "--disable-background-networking",
        // And less from Chrome's component updater. Without the switch,
        // Google Chrome 155 made a request to update.googleapis.com that
        // named 21 of its components a minute after its start, and one that
        // named 20 of them over plain http as that failed. With it, a
        // browser kept for 75 s made a request at its start and one a minute
        // later, each of which names a single component. All of these are
        // for the host whose requests end inside the browser (see
        // --proxy-bypass-list above).
        "--disable-component-update",
        // Chrome asks Google which accounts are signed in
        // (https://accounts.google.com/ListAccounts): Google Chrome 155
        // asked the kit's proxy for it 0.1 s after its start and three more
        // times in the 13 s after, and --allow-browser-signin=false did not
        // keep it from asking. So Google's accounts get port 9 of this
        // machine for their address, a port Chrome takes as unsafe and
        // sends nothing to: the request is still made, and ends inside the
        // browser with net::ERR_UNSAFE_PORT.
        "--gaia-url=http://127.0.0.1:9/",
        // The browser's own push channel (GCM), which no page needs, checks
        // in and then connects to mtalk.google.com on port 5228, which the
        // proxy refuses: its addresses are the proxy's own name, which the
        // proxy answers itself (see proxy.js).
        `--gcm-checkin-url=https://${OWN_NAME}/checkin`,
        `--gcm-mcs-endpoint=https://${OWN_NAME}/`,
        `--gcm-registration-url=https://${OWN_NAME}/register`,
        // Chrome refuses to start as root without it (a container, a CI box).
        ...(process.getuid && process.getuid() === 0 ? ["--no-sandbox"] : []),
        "about:blank",
      ],
      { cwd: profile, stdio: ["ignore", printing, printing, "pipe", "pipe"], env },
    );
  } catch (err) {
    // A program the system will not start in a way Node does not hand back
    // as an event.
    fs.closeSync(printing);
    proxy.close();
    room(err, output);
    throw new Error(couldNotStart(place, err));
  }
  fs.closeSync(printing);
  // How the browser ended, and the error the system gave if it could not
  // start it at all.
  let exited = false;
  let ending = { code: null, signal: null };
  let notStarted = null;
  // Out of files to start it with, the system gives no pipe at all, and its
  // error comes a moment later.
  if (!(child.stdio && child.stdio[3])) {
    const err = await new Promise((resolve) => child.once("error", resolve));
    proxy.close();
    room(err, output);
    throw new Error(couldNotStart(place, err));
  }
  const pipe = pipeOf(child.stdio[3], child.stdio[4]);
  const ended = () => {
    exited = true;
    pipe.end();
  };
  child.on("exit", (code, signal) => {
    ending = { code, signal };
    ended();
  });
  child.on("error", (err) => {
    notStarted = err;
    ended();
  });
  // settings: what the user's settings put on the browser's command line,
  // in which no switch is read (see crashHandlerOf).
  const entry = { child, profile, elsewhere, temp, before, proxy, settings: [temp, place.file] };
  open.add(entry);
  // Whether the browser has answered on its pipe: one that never has is not
  // asked to quit.
  let answered = false;
  // Chrome is asked to quit first: killed outright, its helper processes go
  // on writing to the profile for a while. Those still there once it has
  // quit are killed, and the profile is removed once they are gone. A
  // profile that still cannot be removed is left in the temp folder; the
  // kit is not lost over it. A browser that does not say that it heard
  // within 2 s is killed then. Asking it and waiting for it to end take a
  // second in all once the run's time is up, or when the browser has just
  // not answered (hurry), so that one that does not quit is killed then and
  // does not keep the run going past its limit.
  const close = async ({ hurry = false } = {}) => {
    // The browser's processes as they are now, with its crash handler; its
    // helpers, which name the profile, are found also once it has ended, as
    // one that could not start has.
    const processes = withCrashHandler(entry, processesOf(child));
    if (answered && !exited && !pipe.ended()) {
      const until = Date.now() + (hurry || outOfTime() ? 1_000 : QUIT_WAIT);
      let heard = null;
      pipe.send("Browser.close", {}, Math.max(1, Math.min(HEARD_WAIT, until - Date.now()))).then(
        () => (heard = true),
        () => (heard = false),
      );
      while (!exited && heard !== false && Date.now() < until) await sleep(50);
    }
    if (!exited) child.kill("SIGKILL");
    for (let i = 0; i < 20 && !exited; i++) await sleep(100);
    pipe.end();
    proxy.close();
    endAll(processes, profile);
    open.delete(entry);
    removeSingleton(profile, entry.singleton);
    if (elsewhere) dropTemp(elsewhere);
    // Off Linux endAll() sees no helpers, and one that ends late makes the
    // profile anew, as Chrome's crash reporter did on macOS 0.2 s after it was
    // removed: looked for half a second more there (see killBrowsers).
    const own = isMade(profile);
    removed(profile, undefined, () => isMade(profile));
    for (let round = 0; own && process.platform !== "linux" && round < 5; round++) {
      await sleep(100);
      removed(profile, 0, () => isOurs(profile));
    }
    forgetTemp(profile);
    const wait = removeTemps(entry);
    if (!wait) return;
    await sleep(wait);
    removeTemps(entry);
  };
  // Whether the browser still runs: one that was killed or crashed has
  // ended, and its pipe with it. One that is slow to answer, on a busy
  // machine, still runs, and so does one that has not ended when it is not
  // asked (ms 0).
  const alive = async (ms = 5_000) => {
    if (exited || pipe.ended()) return false;
    if (!ms) return true;
    try {
      await pipe.send("Browser.getVersion", {}, ms);
      return !exited;
    } catch (err) {
      return !exited && Boolean(err.timedOut);
    }
  };
  // A new tab, waited for ms at most: its id. One opened in the background
  // leaves the tab in front as it was: a page there is not told that it is
  // hidden, which it can answer by moving on. One opened in a window of its
  // own (window) is the tab in front of that window, which the browser draws
  // as it draws any tab in front; with background, the window in front
  // stays so.
  const newTab = async (ms, { background = false, window = false } = {}) => {
    try {
      const { targetId } = await pipe.send("Target.createTarget", { url: "about:blank", ...(background ? { background: true } : {}), ...(window ? { newWindow: true } : {}) }, ms);
      return targetId;
    } catch (err) {
      if (err.timedOut) throw noAnswer("The browser did not open a tab", ms);
      if (err.closed) throw err;
      throw browserSaid("The browser refused to open a tab");
    }
  };
  // A tab closed, waited for ms at most; the browser goes on.
  const closeTab = (targetId, ms = 5_000) => pipe.send("Target.closeTarget", { targetId }, ms).then(
    () => {},
    () => {},
  );
  // The browser answers on its pipe once it has started, which a busy
  // machine can keep it from doing for a while: that is waited for as long
  // as the run has left, also when CHROME_PATH names a program that takes
  // long before it starts the browser. Looked at once a second, a browser
  // that never will is told before then: one with no room for its profile
  // in the temp folder.
  const wait = browserWait();
  let said = null;
  pipe.send("Browser.getVersion", {}, wait).then(
    (version) => (said = { version }),
    (err) => (said = { err }),
  );
  let lowSince = 0;
  for (let looked = Date.now(); !said && !exited; ) {
    await sleep(100);
    if (Date.now() - looked < 1_000) continue;
    looked = Date.now();
    lowSince = lowOnRoom(profile) ? lowSince || looked : 0;
    if (lowSince && looked - lowSince >= LOW_WAIT) {
      const full = noRoomIn(profile);
      if (full) {
        await close();
        throw full;
      }
      lowSince = 0;
    }
  }
  if (said && !said.err) {
    answered = true;
    // Known from the start: by the time the browser is stopped, its
    // helpers can have ended, and its link to the folder of its socket
    // can be gone.
    entry.crashHandler = crashHandlerOf(processesOf(child), entry.settings);
    entry.singleton = isMade(profile) ? singletonOf(profile, temp) : "";
    // A site can make a browser save a file, into the Downloads folder of
    // the user it runs as, where nothing removes it. This browser saves none:
    // said once to the whole browser over its pipe, the refusal holds for as
    // long as the browser runs, for every tab, and before any page is
    // opened. A browser too busy to answer it in the time the run has left
    // ends the run, as one that does not start does: let go on, it would read
    // the site with nothing refused. One that answers that it does not take
    // it goes on: a download then lands in the throwaway profile.
    const refusal = browserWait();
    try {
      await pipe.send("Browser.setDownloadBehavior", { behavior: "deny" }, refusal);
    } catch (err) {
      if (err.timedOut) {
        await close({ hurry: true });
        throw noKit(noAnswer("The browser did not answer the kit's request to refuse downloads", refusal));
      }
    }
    // Every request goes through the kit's proxy, as the browser is started
    // to, but for the one host whose requests end inside it (see
    // --proxy-bypass-list above): asked before any page is opened. A
    // browser that sends one past it or elsewhere, or does not answer, ends
    // the run.
    const probing = browserWait();
    let missed;
    try {
      missed = await throughProxy(pipe, proxy, probing);
    } catch (err) {
      await close({ hurry: Boolean(err.timedOut || err.noAnswer) });
      if (err.timedOut || err.noAnswer) throw noKit(noAnswer("The browser did not answer the kit's check that it sends its requests through the kit's proxy", probing));
      if (err.closed) throw noKit(browserSaid("The browser ended before it took the kit's check that it sends its requests through the kit's proxy"));
      // The same browser refuses it again: another one is what helps.
      throw new Error(`The browser refused the kit's check that it sends its requests through the kit's proxy (${plainWords(err.message)}), so no kit was made: point CHROME_PATH at another browser, such as Google Chrome.`);
    }
    if (missed) {
      await close();
      throw new Error(missedProxy(missed, proxy));
    }
    // Every document the browser loads is judged by the run's rule before
    // it is asked for, also for the whole browser and before any page is
    // opened. A browser that does not take that, in the time the run has
    // left or at all, ends the run: let go on, it would open any address a
    // site leads it to.
    const tabs = new Map();
    const holding = browserWait();
    try {
      await holdDocuments(pipe, tabs, guard ? guard.judge : null, holding);
    } catch (err) {
      await close({ hurry: Boolean(err.timedOut) });
      if (err.timedOut) throw noKit(noAnswer("The browser did not answer the kit's request to judge the pages it opens", holding));
      if (err.closed) throw noKit(browserSaid("The browser ended before it took the kit's request to judge the pages it opens"));
      // The same browser refuses it again: another one is what helps.
      throw new Error("The browser refused the kit's request to judge the pages it opens, so no kit was made. It cannot hold its pages to the kit's rule for the addresses they open: point CHROME_PATH at another browser, such as Google Chrome.");
    }
    // sandboxed: a browser installed as a snap or a Flatpak, in whose
    // sandbox the stand-ins and the bus may not be the ones it finds. tabs:
    // the tabs the kit reads pages in, by their ids (see openPage). proxy:
    // the one its requests go through, with what it refused (see
    // proxyNotes). openAs: the address to open in place of one with a user
    // name and a password in it (see signInsOf).
    return { openAs: signInsOf(pipe), close, alive, newTab, closeTab, attach: (targetId, ms) => pipe.attach(targetId, ms), sandboxed: ownSandbox(place.file), tabs, proxy };
  }
  // A browser's pipe closes as it ends, and can close a moment before the
  // system tells that it has ended: one whose pipe has closed is given a
  // second to end, so that it is told by how it ended. One that still runs
  // then has closed the pipe itself, as a program that starts the browser
  // without handing it the pipe does.
  const pipeClosed = Boolean(said && said.err && said.err.closed);
  for (let waited = 0; pipeClosed && !exited && waited < 1_000; waited += 50) await sleep(50);
  const running = !exited;
  // Told before close, which removes the profile: a browser that ended at
  // once can have found no room.
  const full = exited ? noRoomIn(profile) : null;
  const printed = isMade(profile) && ((exited && !notStarted) || pipeClosed) ? firstBytes(output) : "";
  await close();
  if (full) throw full;
  if (running && pipeClosed) throw new Error(closedEarly(place, { output: printed }));
  if (running) {
    const late = noKit(noAnswer(`${place.name} was started but did not answer`, wait));
    throw Object.assign(late, { message: `${late.message} If it happens again, point CHROME_PATH at another browser.` });
  }
  if (notStarted) throw new Error(couldNotStart(place, notStarted));
  throw new Error(endedEarly(place, { output: printed, ...ending }));
}

// A text of the browser's own, on one line, cut to 200 characters.
const plainWords = (text) => String(text || "").replace(/[\u0000-\u001f\u007f-\u009f]+/g, " ").slice(0, 200);

// What the browser answers for an address whose connection was closed
// before anything came, as Chrome closes its own connections: as it makes
// its certificate verifier anew, which it did whenever a network time
// reached it until the kit turned that off (CertVerificationNetworkTime,
// see launch) and still did once as it started on the hosted service's
// machine (Chrome 158), and as an address of the machine changes, as when a
// container starts beside the run. There a request whose connection was
// being made ended with the first two and one already sent with the third;
// measured apart on Chrome 155, a navigation under a change of address
// ended with the fourth. With such an answer the navigation the kit asked
// for is over, whatever Chrome tried by itself before it answered. An
// address whose own server ends the connection during its handshake gets
// the first too, on Windows the fifth, and on macOS the sixth, a word that stays
// the site's own on Linux. The start check (throughProxy) and navigate ask once
// more on these.
const CLOSED_UNDER = new Set(["net::ERR_CONNECTION_CLOSED", "net::ERR_SOCKET_NOT_CONNECTED", "net::ERR_CERT_VERIFIER_CHANGED", "net::ERR_NETWORK_CHANGED", "net::ERR_CONNECTION_ABORTED", ...(process.platform === "darwin" ? ["net::ERR_CONNECTION_RESET"] : [])]);

// The browser sends its requests through the kit's proxy, as it is started
// to (see launch): asked before any page is opened, in a tab of its own,
// with four addresses the proxy answers itself, by a word of its own in
// their paths: a name under .invalid, which no DNS answers, and this
// machine's 127.0.0.1, localhost and [::1] on the proxy's own port. Each
// has to come to the proxy as a request for the whole address, as a
// browser sends a proxy. One that comes to the proxy's port as an address
// of its own came past the proxy, and one that does not come went
// elsewhere: a Chrome policy (ProxyMode, ProxySettings, ProxyBypassList) or
// a program that starts the browser with switches of its own can make it do
// that. Then, in the same tab, the browser's WebRTC is to send no UDP (see
// udpPastProxy). null when all of it holds, else the first that did not:
// its number and what the browser said of it, { udp }, or { deaf } for a
// check of the browser's WebRTC that could not be made.
//
// An address the proxy did not see, whose ask the browser answered with one
// of CLOSED_UNDER, is asked once more in the same tab, at once: its
// connection was closed before the request reached the proxy, as Chrome
// closes its own connections, which Chrome 158 still did once as it
// started, at about the time of this check, on the hosted service's
// machine. Only a request the proxy saw passes, as before. A request that
// came past the proxy, to the proxy's own port as an address of its own or
// elsewhere, is answered otherwise (seen on Chrome 155: the proxy's empty
// 400 as net::ERR_HTTP_RESPONSE_CODE_FAILURE, the rest as
// net::ERR_NAME_NOT_RESOLVED), so it is not asked again. For the first
// address the proxy then has 15 s again from the second ask. What the
// browser said of the second ask is what is told.
async function throughProxy(pipe, proxy, ms) {
  const addresses = [`http://${OWN_NAME}/${proxy.token}/1`, `http://127.0.0.1:${proxy.port}/${proxy.token}/2`, `http://localhost:${proxy.port}/${proxy.token}/3`, `http://[::1]:${proxy.port}/${proxy.token}/4`];
  let targetId;
  try {
    ({ targetId } = await pipe.send("Target.createTarget", { url: "about:blank", background: true }, ms));
  } catch (err) {
    if (err.timedOut) throw Object.assign(err, { noAnswer: true });
    throw err;
  }
  let cdp;
  try {
    cdp = await pipe.attach(targetId, ms);
  } catch (err) {
    pipe.send("Target.closeTarget", { targetId }, 5_000).catch(() => {});
    throw err;
  }
  try {
    // A browser whose connection to the proxy gets no answer, as behind a
    // firewall that drops it, waits for as long as the system tries, two
    // minutes and more on Linux: once it has asked for the first address,
    // a proxy that has taken no connection at all in 15 s is one it cannot
    // reach.
    let asked = null;
    const askedFirst = new Promise((resolve) => (asked = resolve));
    cdp.on("Network.requestWillBeSent", ({ request }) => request && request.url === addresses[0] && asked());
    await cdp.send("Network.enable", { maxTotalBufferSize: 0, maxResourceBufferSize: 0 }, ms);
    // One ask of the address numbered n: { answer }, the browser's, or
    // { none } for a proxy that took no connection in its time.
    const ask = async (n, address) => {
      const navigating = cdp.send("Page.navigate", { url: address }, ms);
      let timer;
      const unreached = n === 1 ? askedFirst.then(() => new Promise((resolve) => (timer = setTimeout(() => resolve(!proxy.accepted), PROXY_CONNECT_WAIT)))) : new Promise(() => {});
      const told = await Promise.race([navigating.then((answer) => ({ answer })), unreached.then((none) => (none ? { none } : navigating.then((answer) => ({ answer }))))]).finally(() => clearTimeout(timer));
      if (told.none) navigating.catch(() => {});
      return told;
    };
    for (const [at, address] of addresses.entries()) {
      const n = at + 1;
      let told = await ask(n, address);
      if (!told.none && !proxy.through.has(n) && CLOSED_UNDER.has(told.answer.errorText)) told = await ask(n, address);
      if (told.none) return { n, errorText: "", unanswered: PROXY_CONNECT_WAIT };
      if (!proxy.through.has(n)) return { n, errorText: told.answer.errorText || "" };
    }
    return await udpPastProxy(cdp, ms);
  } finally {
    cdp.close();
  }
}

// How long the browser is given to make its first connection to the proxy,
// once it has asked for the first address of the kit's check.
const PROXY_CONNECT_WAIT = 15_000;

// How long a datagram the kit sends its own STUN port is waited for: one on
// this machine's loopback comes at once.
const OWN_DATAGRAM_WAIT = 2_000;

// Whether the browser's WebRTC sends UDP, which goes around a proxy: asked
// in the tab of throughProxy, with a STUN server of this machine that the
// kit listens for itself, for as long as the browser gathers its ways to
// reach a peer, 1.5 s at most, and a moment after. Started as the kit
// starts it, the browser sends none, and gathers in a fraction of a second;
// a Chrome policy (WebRtcIPHandling) or a program that starts it with
// switches of its own can turn that back, and then its first STUN packet
// comes at once, and it gathers until its STUN request runs out, as the
// kit does not answer it. The check hears only what reaches that port, so
// a datagram of the kit's own is sent there first, from a socket of its
// own: one that does not come, as behind a firewall that drops UDP to
// 127.0.0.1, would leave it deaf to the browser's packets too, where it
// told nothing and the browser was used. A Chrome policy that sets
// WebRTC's handling for some sites alone (WebRtcIPHandlingUrl) holds for a
// tab while it shows a page of such a site, not this page of the kit's own,
// so the check does not tell it: the profile comes before such a policy set
// as a recommendation (see Preferences), and a managed one is named in the
// README's Limits. { udp } for a browser that sends UDP, { deaf } for a
// check that could not be made, the error of a socket that could not listen
// or true, else null.
async function udpPastProxy(cdp, ms) {
  const udp = dgram.createSocket("udp4");
  const mark = crypto.randomBytes(16);
  let packets = 0;
  let own = false;
  let came;
  const ownCame = new Promise((resolve) => (came = resolve));
  udp.on("message", (message) => {
    if (message.equals(mark)) {
      own = true;
      came();
    } else packets++;
  });
  try {
    await new Promise((resolve, reject) => {
      udp.once("error", reject);
      udp.bind(0, "127.0.0.1", resolve);
    });
  } catch (err) {
    udp.close();
    return { deaf: err };
  }
  udp.on("error", () => {});
  try {
    if (!(await ownDatagram(udp.address().port, mark, ownCame, () => own, Math.min(OWN_DATAGRAM_WAIT, ms)))) return { deaf: true };
    const expression = `(async () => {
      if (typeof RTCPeerConnection === "undefined") return "none";
      const peer = new RTCPeerConnection({ iceServers: [{ urls: "stun:127.0.0.1:${udp.address().port}" }] });
      peer.createDataChannel("easybrandkit");
      await peer.setLocalDescription(await peer.createOffer());
      await new Promise((done) => {
        if (peer.iceGatheringState === "complete") return done();
        peer.onicegatheringstatechange = () => peer.iceGatheringState === "complete" && done();
        setTimeout(done, 1500);
      });
      peer.close();
      return "asked";
    })()`;
    await cdp.send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }, ms);
    if (!packets) await sleep(50);
    return packets > 0 ? { udp: true } : null;
  } finally {
    udp.close();
  }
}

// Whether mark, sent to port on 127.0.0.1 from a socket of its own, came
// (came resolves then, and own() says so) within ms. A datagram that has
// come by the time ms runs out is read before that is decided: on a busy
// machine the timer and the datagram can be due at once, and the timer's
// turn comes first.
function ownDatagram(port, mark, came, own, ms) {
  const sender = dgram.createSocket("udp4");
  sender.on("error", () => {});
  let timer;
  const late = new Promise((resolve) => (timer = setTimeout(resolve, ms))).then(() => new Promise((resolve) => setImmediate(resolve)));
  const sent = new Promise((resolve) => sender.send(mark, port, "127.0.0.1", (err) => (err ? resolve() : null)));
  return Promise.race([came, late, sent]).then(() => {
    clearTimeout(timer);
    sender.close();
    return own();
  });
}

// The end of a run whose browser does not send a request of the kit's
// check through the kit's proxy, or whose WebRTC the kit could not check
// (see throughProxy).
function missedProxy({ n, errorText, udp, deaf, unanswered }, proxy) {
  const helps = "Lift that policy, or point CHROME_PATH at the browser's own program or at another browser.";
  if (deaf === true) return "easybrandkit could not check that the browser's WebRTC sends no UDP past its proxy, as a datagram it sent to a port of its own on 127.0.0.1 did not come there, as a firewall of this machine that drops UDP to 127.0.0.1 makes it do, so no kit was made: a browser whose WebRTC sends UDP, as a Chrome policy (WebRtcIPHandling) or a program that starts it with switches of its own can make it do, could have a page send UDP to an address easybrandkit does not open without easybrandkit judging that address. Let this machine's programs send UDP to 127.0.0.1.";
  if (deaf) return `easybrandkit could not check that the browser's WebRTC sends no UDP past its proxy, as it could not listen for UDP on 127.0.0.1: ${systemWords(deaf)}, so no kit was made.${moreFiles(deaf) || " Try again."}`;
  if (udp) return `The browser's WebRTC sends UDP past easybrandkit's proxy, as a Chrome policy (WebRtcIPHandling) or a program that starts it with switches of its own makes it do, so no kit was made: a page could have it send UDP to an address easybrandkit does not open without easybrandkit judging that address. ${helps}`;
  // One that gave up on its connection to the proxy, as a browser can on
  // one that gets no answer, before any reached the proxy, could not
  // connect to it either.
  if (errorText === "net::ERR_PROXY_CONNECTION_FAILED" || unanswered || (!proxy.accepted && (errorText === "net::ERR_TIMED_OUT" || errorText === "net::ERR_CONNECTION_TIMED_OUT"))) {
    const why = unanswered ? `its connection to 127.0.0.1:${proxy.port} got no answer in ${Math.round(unanswered / 1_000)} s` : errorText;
    return `The browser could not connect to the proxy its requests go through (${why}), so no kit was made. easybrandkit gives it a proxy of its own at 127.0.0.1:${proxy.port}: let the browser connect to 127.0.0.1, which a firewall of this machine can keep it from, and if a Chrome policy or a program that starts it gives it another proxy, lift that policy or point CHROME_PATH at the browser's own program.`;
  }
  // An address answered so is one the browser closed the connection of
  // itself at both asks (see throughProxy), which no browser built to go
  // past the proxy was seen to do: a request sent elsewhere or past it was
  // answered otherwise at the first ask. Not used all the same, as the
  // proxy saw nothing, but not told as a policy's doing.
  if (CLOSED_UNDER.has(errorText)) return `easybrandkit could not check that the browser sends its requests through easybrandkit's proxy: the browser closed the connection of the check's request twice before the proxy saw it (${errorText}), as Chrome does when it builds its certificate verifier anew or when an address of this machine changes, so no kit was made. Try again.`;
  const risk = "so no kit was made: a page could have it reach an address easybrandkit does not open without easybrandkit judging that address.";
  if (n === 1) return `The browser does not send its requests through easybrandkit's proxy, as a Chrome policy (ProxyMode, ProxySettings or ProxyBypassList) or a program that starts it with switches of its own makes it do, ${risk} ${helps}`;
  return `The browser sends its requests for this machine's own addresses past easybrandkit's proxy, as a Chrome policy (ProxyMode, ProxySettings or ProxyBypassList) or a program that starts it with switches of its own makes it do, ${risk} ${helps}`;
}

// The first bytes of a file the browser printed into, as text: "" when it
// cannot be read, or something that is no file has its name.
function firstBytes(file, most = 8_192) {
  try {
    const read = ofFile(file, (fd) => {
      const bytes = Buffer.alloc(most);
      return bytes.subarray(0, fs.readSync(fd, bytes, 0, most, 0)).toString("utf8");
    });
    return read || "";
  } catch {
    return "";
  }
}

// Chrome keeps the socket that makes it one browser per profile in a folder
// of its own in the temp folder, linked from the profile, and removes it
// only when it quits. Killed, it leaves it: removed here, those two names
// only. As it quits, as Ctrl-C makes it do, it removes the profile's links
// first and the folder a moment later, so a browser killed in between
// leaves the folder with nothing that leads to it: the folder named as the
// browser started is used then.
function removeSingleton(profile, known = "") {
  let folder = known;
  try {
    // From the profile, where its temp folder is "." (tempOf()).
    if (isMade(profile)) folder = path.dirname(path.resolve(profile, fs.readlinkSync(path.join(profile, "SingletonSocket"))));
  } catch {
    // No link any more.
  }
  if (!folder) return;
  try {
    for (const name of ["SingletonSocket", "SingletonCookie"]) fs.rmSync(path.join(folder, name), { force: true });
    fs.rmdirSync(folder);
  } catch {
    // Gone already, as Chrome removed it as it quit.
  }
}

// The folder of a browser's socket, as the profile's link names it while
// the browser runs: "" when there is none, or when it is not a folder of
// Chrome's kind right in the temp folder.
function singletonOf(profile, temp) {
  try {
    const folder = path.dirname(fs.readlinkSync(path.join(profile, "SingletonSocket")));
    return path.isAbsolute(folder) && TEMP_NAME.test(path.basename(folder)) && fs.realpathSync.native(path.dirname(folder)) === fs.realpathSync.native(temp) ? folder : "";
  } catch {
    return "";
  }
}

// Every browser still open, killed at once with its helpers and its crash
// handler, and its profile and temp folders removed: for a process that is
// being stopped and has no time to ask them to quit. It never throws.
function killBrowsers() {
  const ending = [...open];
  open.clear();
  for (const entry of ending) {
    if (entry.proxy) entry.proxy.close();
    entry.processes = withCrashHandler(entry, processesOf(entry.child));
    try {
      entry.child.kill("SIGKILL");
    } catch {
      // Gone already.
    }
    killAll(entry.processes);
  }
  // Until they are gone, with any they started, a second at most each.
  for (const entry of ending) entry.processes = endAll(entry.processes, entry.profile);
  for (const { profile, singleton } of ending) removeSingleton(profile, singleton);
  for (const { elsewhere } of ending) if (elsewhere) dropTemp(elsewhere);
  // Once its processes are gone, nothing writes into a profile again. Where
  // they cannot be told, helpers can still write into it for a moment as
  // they end: it is removed until it stays gone, half a second more at most,
  // also where one of them made it anew, but only in the folder it was in and
  // only where nobody else could have put one there (isOurs()). Off Linux,
  // where it came back once it had gone (see close in launch), it is looked
  // for that long each time.
  const own = ending.filter(({ profile }) => isMade(profile));
  for (let round = 0; round < 5; round++) {
    for (const { profile } of own) removed(profile, round ? 0 : undefined, () => isOurs(profile));
    if (ending.every(({ processes }) => processes.length && allGone(processes))) break;
    pause(100);
    if (process.platform === "linux" && !own.some(({ profile }) => fs.existsSync(profile))) break;
  }
  for (const { profile } of ending) forgetTemp(profile);
  const wait = Math.max(0, ...ending.map((entry) => removeTemps(entry)));
  if (!wait) return;
  pause(wait);
  for (const entry of ending) removeTemps(entry);
}

// An error about a page and not about the run. Its pageFailed holds what the
// page did, in words that can follow its address or "it", for a run that goes
// on without a page it chose to read. Its outOfTime says the page got no more
// of the run's time, where more of it can help: such a run does not go on.
const pageFailed = (message, what, spent = false) => Object.assign(new Error(message), { pageFailed: what, outOfTime: spent });

// A call on a connection that has closed, marked closed: a tab that has
// closed while the browser runs, or a browser that has ended.
const connectionClosed = () => Object.assign(new Error("The browser connection closed."), { closed: true });

// The largest message taken from the browser. The snapshot of a very large
// page can be bigger, and read whole it would take more memory than a run
// has on the hosted worker: Node 22.23's WebSocket, which the kit used
// before the pipe, took none larger either.
const MESSAGE_MOST = 128 * 1024 * 1024;

// The answer to a call that was larger than the kit takes, marked tooLarge.
// The connection goes on: only that call fails.
const tooLargeAnswer = () => Object.assign(new Error("The browser's answer was too large to take."), { tooLarge: true });

// The DevTools protocol over a browser's pipe: each message is JSON ended by
// a zero byte, the kit's written to input and the browser's read from output.
// The browser's own calls go without a session. Each tab the kit uses is a
// session of its own on the pipe (attach), with send, on and closed as a
// connection of its own had. A message over most bytes is not kept: its
// first bytes name the call it answers (an answer starts {"id":<n>,), and
// that call fails as too large; anything else that large is dropped.
function pipeOf(input, output, most = MESSAGE_MOST) {
  const pending = new Map();
  const listeners = new Map();
  const sessions = new Map();
  let nextId = 0;
  let over = false;
  let markOver;
  const closed = new Promise((done) => (markOver = done));
  const settle = (id, err, result) => {
    const waiter = pending.get(id);
    if (!waiter) return;
    pending.delete(id);
    clearTimeout(waiter.timer);
    if (err) waiter.reject(err);
    else waiter.resolve(result);
  };
  // A tab's session that has ended, as when its tab closed: its calls fail as
  // on a closed connection.
  const endSession = (session) => {
    const mark = sessions.get(session);
    if (!mark) return;
    sessions.delete(session);
    for (const [id, waiter] of [...pending]) if (waiter.session === session) settle(id, connectionClosed());
    mark();
  };
  // The pipe closed, as when the browser ends: every call fails at once.
  const end = () => {
    if (over) return;
    over = true;
    for (const id of [...pending.keys()]) settle(id, connectionClosed());
    for (const session of [...sessions.keys()]) endSession(session);
    markOver();
    input.destroy();
    output.destroy();
  };
  const take = (bytes) => {
    let msg;
    try {
      msg = JSON.parse(bytes.toString("utf8"));
    } catch {
      return;
    }
    if (!msg || typeof msg !== "object") return;
    if (typeof msg.method === "string") {
      if (msg.method === "Target.detachedFromTarget" && msg.params) endSession(msg.params.sessionId);
      for (const listener of listeners.get(`${msg.sessionId || ""} ${msg.method}`) || []) listener(msg.params || {});
      return;
    }
    if (msg.error) settle(msg.id, new Error(msg.error.message || "DevTools protocol error"));
    else settle(msg.id, null, msg.result || {});
  };
  // The first bytes of a message, from its parts.
  const startOf = (list) => {
    const head = [];
    let size = 0;
    for (const part of list) {
      head.push(part);
      size += part.length;
      if (size >= 64) break;
    }
    return Buffer.concat(head).subarray(0, 64).toString("latin1");
  };
  let parts = [];
  let size = 0;
  // The start of a message too large to keep, while the rest of it goes by.
  let dropping = null;
  output.on("data", (chunk) => {
    for (let at = 0; at < chunk.length; ) {
      const zero = chunk.indexOf(0, at);
      const piece = chunk.subarray(at, zero === -1 ? chunk.length : zero);
      at = zero === -1 ? chunk.length : zero + 1;
      if (dropping === null && size + piece.length > most) {
        dropping = startOf([...parts, piece]);
        parts = [];
        size = 0;
      }
      if (dropping !== null) {
        if (zero === -1) continue;
        const id = /^\{"id":(\d+)[,}]/.exec(dropping);
        if (id) settle(Number(id[1]), tooLargeAnswer());
        dropping = null;
        continue;
      }
      parts.push(piece);
      size += piece.length;
      if (zero === -1) continue;
      const whole = parts.length === 1 ? parts[0] : Buffer.concat(parts, size);
      parts = [];
      size = 0;
      take(whole);
    }
  });
  output.on("end", end);
  output.on("close", end);
  output.on("error", end);
  input.on("error", end);
  // A call, waited for timeoutMs at most and no longer than the run has left,
  // a second at least.
  const send = (method, params = {}, timeoutMs = 30_000, session = "") => {
    if (over || (session && !sessions.has(session))) return Promise.reject(connectionClosed());
    const id = ++nextId;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        pending.delete(id);
        reject(Object.assign(new Error(`${method} timed out`), { timedOut: true }));
      }, Math.max(1_000, Math.min(timeoutMs, timeLeft())));
      pending.set(id, { resolve, reject, timer, session });
      input.write(`${JSON.stringify(session ? { id, method, params, sessionId: session } : { id, method, params })}\0`);
    });
  };
  // A session the browser gave: a tab's, or that of a frame that runs apart
  // from its page (frame), as guardFrames is told of one.
  const sessionOf = (session) => {
    let mark;
    const ended = new Promise((done) => (mark = done));
    sessions.set(session, mark);
    return {
      id: session,
      // Settles once the tab has closed, or the browser has ended.
      closed: ended,
      send: (method, params = {}, timeoutMs = 30_000) => send(method, params, timeoutMs, session),
      on(method, listener) {
        const key = `${session} ${method}`;
        listeners.set(key, [...(listeners.get(key) || []), listener]);
      },
      frame: sessionOf,
    };
  };
  // The kit's connection to a tab, waited for ms at most.
  const attach = async (targetId, ms) => {
    let session;
    try {
      ({ sessionId: session } = await send("Target.attachToTarget", { targetId, flatten: true }, ms));
    } catch (err) {
      if (err.timedOut) throw noAnswer("The browser did not answer the kit's connection to its tab", ms);
      if (err.closed) throw err;
      throw browserSaid("The browser refused the kit's connection to its tab");
    }
    if (over) throw connectionClosed();
    return {
      ...sessionOf(session),
      // The tab closed, not waited for; the browser goes on.
      close() {
        if (sessions.has(session)) send("Target.closeTarget", { targetId }, 5_000).catch(() => {});
      },
    };
  };
  // What the browser itself tells, past every tab.
  const on = (method, listener) => {
    const key = ` ${method}`;
    listeners.set(key, [...(listeners.get(key) || []), listener]);
  };
  return { send, attach, on, closed, end, ended: () => over };
}

// How long the kit waits for the browser to take its answer to a document
// the browser holds for it.
const HELD_ANSWER = 10_000;

// The longest address kept for what is told of one.
const LONG_ADDRESS = 300;

// The rule for the run's pages held for the whole browser, on its own
// connection, which sees the requests of every tab, frame and window: each
// document the browser loads, the page, each hop of its redirects, a move
// of the page, a frame in it, of another site too, and a window it opens,
// is held before the browser asks for it (Fetch at its Request stage) and
// judged by judge, the run's rule (see address.js guardFor). One the rule
// takes goes on; one it refuses is not asked for. A frame or a window is
// then given up as if the page had stopped it, and stays empty. The tab's
// own page ends on the browser's error page: given up the same way, a move
// the page made before its load event left the tab taking no more input
// (Chrome 155), so the page could not be read anyway. The refusal is kept
// with the tab it came from, in its refused list (see keepRefused): the tab
// whose page it was, by the page's id, marked main, else the tab opened
// last, whose frame or window it was, as the kit reads in one tab at a time
// and the card's tab asks for nothing (see navigate, takeMove and
// refusedNotes). With no rule, no web page is opened. A page's pictures,
// styles, scripts and data are no documents: the kit's proxy judges them,
// as every request the browser sends it (see proxy.js and proxyNotes), and
// what a page asks the host of Chrome's own reports for ends inside the
// browser (see launch).
//
// A document asked for with signed exchanges in its Accept header comes from
// a browser that takes them though its profile asks it not to (see launch),
// as a Chrome policy (SignedHTTPExchangeEnabled) makes it do: it is not
// asked for, and its tab is marked signedExchanges, so that the run ends
// there (see navigate). The first document a browser asks for is the page
// the kit opens, so nothing of the site has been asked for by then.
//
// The answer to each such request is held too, before the browser reads it
// (Fetch at its Response stage). One that redirects to an address that is
// not a web address, as a 302 of the server's to mailto:, in the page, a
// frame or a window, is not followed, on any system, and its address is kept
// with its tab as a move the guard cancelled is (see guard and triedNotes).
// Followed, it had
// the browser hand the address to a program of the machine on macOS and
// Windows. The tab's own page is given up there as if the page had stopped
// it, so a page that has moved itself on to such a redirect stays as it was,
// as it did when the browser went after the address. Every other answer goes
// on as it came, one that failed too, and one that redirects to an address of
// the browser's own, as file: or chrome:, which the browser refuses itself.
// What a service worker of the site answers with is not held here, so a
// redirect it hands on is followed.
//
// What is held of a page beside its documents, all that is asked of a site
// the kit has a user name and a password for (see signInsOf), goes on at
// once: it is held for the browser's question alone, and the proxy judges it
// as every other request.
async function holdDocuments(pipe, tabs, judge, ms) {
  pipe.on("Fetch.requestPaused", async (paused) => {
    if (paused.resourceType && paused.resourceType !== "Document") return void pipe.send("Fetch.continueRequest", { requestId: paused.requestId }, HELD_ANSWER).catch(() => {});
    const url = String((paused.request && paused.request.url) || "");
    const page = tabs.get(paused.frameId);
    const tab = page || [...tabs.values()].pop();
    if (paused.responseStatusCode !== undefined || paused.responseErrorReason !== undefined) {
      const to = redirectOf(paused);
      if (!to || webAddress(to) || BROWSERS_OWN.test(to)) return void pipe.send("Fetch.continueRequest", { requestId: paused.requestId }, HELD_ANSWER).catch(() => {});
      if (tab && tab.tried) keepTried(tab, to, "cancelled");
      if (page && page.answer) page.answer.leftTo ||= plainText(to, LONG_ADDRESS);
      return void pipe.send("Fetch.failRequest", { requestId: paused.requestId, errorReason: "Aborted" }, HELD_ANSWER).catch(() => {});
    }
    const fail = () => pipe.send("Fetch.failRequest", { requestId: paused.requestId, errorReason: page ? "BlockedByClient" : "Aborted" }, HELD_ANSWER).catch(() => {});
    let why = "";
    if (/^https?:/i.test(url)) {
      if (asksSignedExchanges(paused.request)) {
        if (tab) tab.signedExchanges = true;
        return void fail();
      }
      try {
        why = judge ? await judge(url, !page) : "is not opened by a browser the kit gave no rule for the addresses it opens";
      } catch {
        why = "could not be judged";
      }
    }
    if (!why) return void pipe.send("Fetch.continueRequest", { requestId: paused.requestId }, HELD_ANSWER).catch(() => {});
    if (tab) keepRefused(tab, { page: tab.page || "", url: url.slice(0, LONG_ADDRESS), why, main: Boolean(page) });
    fail();
  });
  await pipe.send("Fetch.enable", { patterns: HELD_DOCUMENTS }, ms);
}
const HELD_DOCUMENTS = ["Request", "Response"].map((requestStage) => ({ urlPattern: "*", resourceType: "Document", requestStage }));

// The user names and the passwords of the addresses one browser opens, which
// it gets as the answer to its own question for them and not in the address,
// where the page would have them too (see signin.js): openAs(address) gives
// the address to open. Before the first one of a site with the two in it, the
// browser is told to ask for them, for the documents it holds for the kit and
// for all that is asked of the site, as a page can be open to all while its
// style sheets and data are not; the documents are named again, as a second
// Fetch.enable takes the place of the first. One that opens no such address
// is told nothing, and a site that asks it for a sign-in is answered by the
// browser itself, as before. An answer the browser does not take, as for a
// page that has gone, is passed over.
function signInsOf(pipe) {
  const given = signIns();
  pipe.on("Fetch.authRequired", (question) => void pipe.send("Fetch.continueWithAuth", { requestId: question.requestId, authChallengeResponse: given.answer(question) }, HELD_ANSWER).catch(() => {}));
  let told = 0;
  return async (address) => {
    const at = given.openAs(address);
    const { patterns } = given;
    if (patterns.length > told) {
      await tellToAsk(pipe, patterns, browserWait());
      told = patterns.length;
    }
    return at;
  };
}

async function tellToAsk(pipe, patterns, ms) {
  const asking = "request to ask for the user name and the password of the address";
  try {
    await pipe.send("Fetch.enable", { patterns: [...HELD_DOCUMENTS, ...patterns], handleAuthRequests: true }, ms);
  } catch (err) {
    if (err.timedOut) throw noAnswer(`The browser did not answer the kit's ${asking}`, ms);
    if (err.closed) throw err;
    throw browserSaid(`The browser refused the kit's ${asking}`);
  }
}

// Where a document's answer, held before the browser reads it, redirects to:
// the address its Location names, read against the request's, without its
// fragment, as the browser names it, or "" for an answer that is no redirect.
const REDIRECTS = new Set([301, 302, 303, 307, 308]);
function redirectOf(paused) {
  if (!REDIRECTS.has(paused.responseStatusCode)) return "";
  const location = (paused.responseHeaders || []).find(({ name }) => String(name).toLowerCase() === "location");
  try {
    return location ? new URL(String(location.value), String((paused.request && paused.request.url) || "")).href.split("#")[0] : "";
  } catch {
    return "";
  }
}

// Whether a request the browser holds asks for signed exchanges, by its
// Accept header, as Chrome's documents do while it takes them.
const asksSignedExchanges = (request) => Object.entries((request && request.headers) || {}).some(([name, value]) => name.toLowerCase() === "accept" && /application\/signed-exchange/i.test(String(value)));

// The end of a run whose browser takes signed exchanges (see holdDocuments).
const SIGNED_EXCHANGES = "The browser takes signed exchanges though its profile asks it not to, as a Chrome policy (SignedHTTPExchangeEnabled) or a program that starts it with a profile of its own makes it do, so no kit was made: a page could have it show what a signed exchange holds under another address than the one it came from, past easybrandkit's rule for the pages it opens, which tells where a page led. Lift that policy, or point CHROME_PATH at the browser's own program or at another browser.";

// The browser preloads nothing, as its profile asks (see launch): asked in
// each tab the kit reads pages in, before it opens one there.
// Preload.enable has it tell the state of its preloading
// (Preload.preloadEnabledStateUpdated), whose disabledByPreference is the
// profile's setting as the browser holds it: a Chrome policy
// (NetworkPredictionOptions) holds it in the profile's place, and a program
// that starts the browser with a profile of its own gives it that one's. A
// browser that says it preloads, or cannot say, as one that refuses to be
// asked or tells no state, is not used: a page's speculation rules would
// have it prefetch or prerender an address and serve the page's move there
// from that copy, which is no document it holds for the rule (see
// holdDocuments).
async function noPreloading(cdp) {
  let state = null;
  cdp.on("Preload.preloadEnabledStateUpdated", (said) => (state = state || said));
  const wait = browserWait();
  const notUsed = (what, helps = "Point CHROME_PATH at another browser, such as Google Chrome.") => new Error(`The browser ${what}, so no kit was made: a page could have it fetch a page ahead of the page's move there, past easybrandkit's rule for the pages it opens, which tells where a page led. ${helps}`);
  try {
    await cdp.send("Preload.enable", {}, wait);
  } catch (err) {
    if (err.timedOut) throw noAnswer("The browser did not say whether it preloads pages", wait);
    if (err.closed) throw err;
    throw notUsed(`cannot say whether it preloads pages (${String(err.message || err).replace(/[\u0000-\u001f\u007f-\u009f]+/g, " ").slice(0, 200)})`);
  }
  // Told before the answer; a moment more for a browser that tells it
  // after.
  for (let waited = 0; !state && waited < 1_000; waited += 50) await sleep(50);
  await cdp.send("Preload.disable", {}, 5_000).catch(() => {});
  if (!state) throw notUsed("does not say whether it preloads pages");
  if (state.disabledByPreference !== true) {
    throw notUsed("preloads pages though its profile asks it not to, as a Chrome policy (NetworkPredictionOptions) or a program that starts it with a profile of its own makes it do", "Lift that policy, or point CHROME_PATH at the browser's own program or at another browser.");
  }
}

// A document the run's rule refused, kept in the tab's refused list (see
// holdDocuments): a move of the tab's own page always, to be told as where
// the page led, the list holding 100 at most; a frame's or a window's once
// for each address, the first 50 addresses, past which the tab's
// refusedMore says that there were more.
function keepRefused(tab, one) {
  const list = tab.refused;
  if (one.main) {
    if (list.length < 100) list.push(one);
    return;
  }
  const others = list.filter((kept) => !kept.main);
  if (others.some((kept) => kept.url === one.url)) return;
  if (others.length < 50) list.push(one);
  else if (!list.some((kept) => kept.url === one.url)) tab.refusedMore = true;
}

// The move to an address the run's rule refused that the tab's page made
// since navigate opened it, taken out of the tab's refused list to be told
// as where the page led (see holdDocuments), or null.
function takeMove(cdp) {
  const refused = cdp.refused || [];
  const at = refused.findIndex((one, i) => one.main && i >= (cdp.movedFrom || 0));
  return at === -1 ? null : refused.splice(at, 1)[0];
}

// The notes on the addresses the run's rule did not let the pages open
// (tab.refused, see holdDocuments): a frame, a window, or a page's own move
// that was not told as where the page led, each named once, the first three
// of them, and how many more there were: at least that many when the list
// did not keep them all (tab.refusedMore, see keepRefused).
function refusedNotes(refused = [], past = false) {
  const byAddress = new Map();
  for (const one of refused) if (!byAddress.has(one.url)) byAddress.set(one.url, one);
  const list = [...byAddress.values()];
  const notes = list.slice(0, 3).map(({ page, url, why }) => `${page || "The page"} tried to open ${url}, which ${why}: it was not opened.`);
  const more = Math.max(0, list.length - 3) + (past ? 1 : 0);
  if (more > 0) notes.push(`${past ? "At least " : ""}${more} more ${more === 1 ? "address the pages tried to open was" : "addresses the pages tried to open were"} not opened either.`);
  return notes;
}

// What OK gives a dialog a page opens, given in the page's own world before
// its scripts run (see openPage): alert() does nothing, confirm() gives true
// and prompt() the text it offers, "" when it offers none. Each wraps the
// browser's own function: it keeps that function's name, its length and its
// want of a prototype, and its code reads as native code, though without the
// function's name, where a function of the kit's would show its source.
const ANSWERED_DIALOGS = `(() => {
  const answer = (name, given) => {
    window[name] = new Proxy(window[name], { apply: (own, self, args) => given(args) });
  };
  answer("alert", () => undefined);
  answer("confirm", () => true);
  answer("prompt", ([, text]) => (text === undefined ? "" : String(text)));
})();`;

// A new tab, set to a desktop screen of the given size. Headless Chrome says
// "HeadlessChrome" in its user agent, and some sites answer that with a
// stripped page; the tab says "Chrome", as the same browser with a window
// would, and so does each frame of another site in it (cdp.agent, see
// guardFrames). The tab and the kit's connection to it have what the run has
// left.
async function openPage(chrome, { width, height }) {
  const targetId = await chrome.newTab(browserWait());
  const cdp = await chrome.attach(targetId, browserWait());
  // The documents the run's rule did not let this tab's pages open (see
  // holdDocuments), with the tab's page, by its id, the id of its page.
  cdp.refused = [];
  // The proxy the browser's requests go through, which is told the page
  // the tab reads (see navigate).
  cdp.proxy = chrome.proxy || null;
  // What gives the address to open (see navigate), one for the browser.
  cdp.openAs = chrome.openAs || null;
  if (chrome.tabs) chrome.tabs.set(targetId, cdp);
  await noPreloading(cdp);
  // A dialog a page opens with alert(), confirm() or prompt(), as it loads
  // or on the kit's first turn of the wheel, holds the tab until someone
  // answers it, and nothing else does. The page's own, and those of its
  // frames of the same site, are given what OK gives in the page's own
  // world (ANSWERED_DIALOGS), so they never reach the browser: there, one
  // that came as a frame of another site asked its own was answered with
  // Cancel and the other was held, the page's own holding its tab until
  // the run failed. A frame of another site runs apart, and the browser
  // tells its dialogs: each is answered with OK, a prompt() with the text
  // it offers. Two such frames that ask at once can still have one held and
  // the other given Cancel, or have one given the answer meant for the
  // other's dialog, as "" for a prompt() where the other's was an alert().
  // A frame held so holds itself alone, and the page's load is waited for
  // no longer than its time.
  cdp.on("Page.javascriptDialogOpening", ({ defaultPrompt = "" }) => cdp.send("Page.handleJavaScriptDialog", { accept: true, promptText: defaultPrompt }).catch(() => {}));
  await cdp.send("Page.enable");
  await cdp.send("Page.addScriptToEvaluateOnNewDocument", { source: ANSWERED_DIALOGS });
  await guard(cdp);
  cdp.answer = await watchAnswer(cdp);
  await cdp.send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
  const { userAgent = "" } = await cdp.send("Browser.getVersion").catch(() => ({}));
  if (userAgent.includes("HeadlessChrome")) {
    cdp.agent = userAgent.replace("HeadlessChrome", "Chrome");
    await cdp.send("Emulation.setUserAgentOverride", { userAgent: cdp.agent });
  }
  return cdp;
}

// The kinds of address a page may go to: web pages, and the browser's own
// documents, which no program of the machine opens.
const WEB_SCHEME = /^(https?|data|blob|about|javascript|chrome-error):$/i;
// Those the browser opens itself or refuses, and hands to no program.
const BROWSERS_OWN = /^(file|filesystem|chrome|chrome-extension|devtools|view-source):/i;
const webAddress = (raw) => {
  try {
    return WEB_SCHEME.test(new URL(raw).protocol);
  } catch {
    return true;
  }
};

// The world each document of a tab's pages gets before its own scripts run,
// and the guard it runs there: a page's move to an address that is not a
// web address, by its script, a refresh, a form or a link, in the page or a
// frame of the same site, is cancelled before the browser acts on it, on
// every system, and the address is kept for the kit's notes. The page's own
// scripts cannot reach this world. A frame of another site, which runs apart
// from the page, gets the guard as it is attached to (guardFrames), and a
// redirect to such an address that a server answers with is not followed (see
// holdDocuments). A frame's first address, a frame still on its first
// about:blank, one the page has written into among them, and one with no
// origin of its own, as at a data: address or a sandboxed one, where the
// browser tells no move, a frame of another origin, of the same site too,
// that the page sends there, and a redirect a service worker hands on reach
// the browser: on Linux the cut session bus and the stand-ins take those (see
// launch).
const GUARD_WORLD = "easybrandkit-guard";
const GUARD = `(() => {
  if (typeof navigation === "undefined") return;
  const tried = (globalThis.easybrandkitTried = []);
  const web = ${WEB_SCHEME};
  navigation.addEventListener("navigate", (event) => {
    let scheme = "";
    try {
      scheme = new URL(event.destination.url).protocol;
    } catch {}
    if (web.test(scheme) || !event.cancelable) return;
    event.preventDefault();
    if (tried.length < 20) tried.push(String(event.destination.url).slice(0, 300));
  });
})();`;

// An address that is not a web address, kept in the tab's list of those its
// pages tried (cdp.tried, see guard), and how it came. The browser's own are
// left out: it goes to one by itself, as to its viewer for a PDF in a frame.
const keepTried = (cdp, url, how) => {
  if (!webAddress(url) && !BROWSERS_OWN.test(url) && cdp.tried.length < 50) cdp.tried.push({ page: cdp.page || "", url: String(url).slice(0, 300), how });
};

// The guard in each new document of the tab, and what the tab says of the
// rest: an address that is not a web address that the browser began to go
// to in the page or a frame, of another site too, one a document's redirect
// led to where the browser went after it, and a window a page asked for with
// one, which the browser does not open without a click. Each is kept in
// cdp.tried with the page the kit had opened (cdp.page), the address and how
// it came.
async function guard(cdp) {
  cdp.tried = [];
  const keep = (url, how) => keepTried(cdp, url, how);
  const watch = (session) => {
    session.on("Page.frameStartedNavigating", ({ url }) => keep(url, "started"));
    session.on("Page.windowOpen", ({ url }) => keep(url, "window"));
  };
  watch(cdp);
  // A redirect's new address comes as the next request of the same document.
  cdp.on("Network.requestWillBeSent", ({ type, request }) => {
    if (type === "Document" && request) keep(request.url, "started");
  });
  await cdp.send("Page.addScriptToEvaluateOnNewDocument", { source: GUARD, worldName: GUARD_WORLD });
  cdp.frames = new Set();
  guardFrames(cdp, cdp, watch);
  // A browser that does not take the call goes on without, as before.
  await cdp.send("Target.setAutoAttach", ATTACH).catch((err) => {
    if (err.timedOut || err.closed) throw err;
  });
}

// The frames of other sites a session's page or frame has, each of which
// runs apart from it, in a process of its own that the page's guard does not
// reach. The browser holds each before it runs anything
// (waitForDebuggerOnStart) and lets it go once it has the guard, which its
// own moves then meet as the page's do; its own frames of other sites are
// held in the same way. What the tab says of its browser's name does not
// reach such a frame either: Chrome 155 named itself HeadlessChrome to what
// ran in one and to the sites it asked, so it is told there too (tab.agent).
// tab.frames keeps the session of each while it is there, and watch is told
// of it. Anything else held so, as a worker, is let go of at once. A frame
// whose calls fail is let go of too, as it would wait for good otherwise, and
// runs without the guard, as it did before.
const ATTACH = { autoAttach: true, waitForDebuggerOnStart: true, flatten: true };
function guardFrames(session, tab, watch) {
  session.on("Target.attachedToTarget", ({ sessionId, targetInfo = {}, waitingForDebugger }) => {
    if (!sessionId) return;
    const frame = session.frame(sessionId);
    const go = () => (waitingForDebugger ? frame.send("Runtime.runIfWaitingForDebugger", {}, 5_000).catch(() => {}) : Promise.resolve());
    if (targetInfo.type !== "iframe") return void go().then(() => session.send("Target.detachFromTarget", { sessionId }, 5_000).catch(() => {}));
    tab.frames.add(frame);
    watch(frame);
    guardFrames(frame, tab, watch);
    Promise.allSettled([
      ...(tab.agent ? [frame.send("Emulation.setUserAgentOverride", { userAgent: tab.agent }, 5_000)] : []),
      frame.send("Page.enable", {}, 5_000),
      frame.send("Page.addScriptToEvaluateOnNewDocument", { source: GUARD, worldName: GUARD_WORLD }, 5_000),
      frame.send("Target.setAutoAttach", ATTACH, 5_000),
    ]).then(go);
  });
  session.on("Target.detachedFromTarget", ({ sessionId }) => {
    for (const frame of tab.frames) if (frame.id === sessionId) tab.frames.delete(frame);
  });
}

// The addresses the guard cancelled in the tab's page so far, in its frames
// too, those of other sites through their own sessions (cdp.frames), taken
// out of their worlds into cdp.tried. Called before the kit leaves a page,
// and once it has read the last one. A frame that cannot be asked keeps its
// own. It takes a few seconds at most, and stops at a call a session does not
// answer: a page whose own script keeps its thread busy answers none of them.
// All are asked for their frames at once, and one of another site has a
// second to answer: one that kept its thread busy took the 3 s of all of them
// each time the kit left a page, and those after it were not asked.
async function triedSoFar(cdp) {
  if (!cdp.tried) return [];
  const until = Date.now() + Math.min(3_000, Math.max(1_000, timeLeft()));
  const waitLeft = () => Math.max(1, until - Date.now());
  let asked = 0;
  const sessions = [cdp, ...(cdp.frames || [])];
  const trees = await Promise.all(sessions.map((session) => session.send("Page.getFrameTree", {}, session === cdp ? waitLeft() : Math.min(1_000, waitLeft())).catch(() => ({}))));
  for (const [i, session] of sessions.entries()) {
    if (Date.now() >= until) break;
    const ask = (method, params) => session.send(method, params, waitLeft());
    try {
      const { frameTree } = trees[i];
      const frames = [];
      for (let next = [frameTree]; next.length && frames.length < 20; ) {
        const node = next.shift();
        frames.push(node.frame.id);
        next.push(...(node.childFrames || []));
      }
      for (const frameId of frames) {
        if (Date.now() >= until || asked++ >= 40) break;
        let cancelled = [];
        try {
          const { executionContextId } = await ask("Page.createIsolatedWorld", { frameId, worldName: GUARD_WORLD });
          const { result } = await ask("Runtime.evaluate", { expression: "(globalThis.easybrandkitTried || []).splice(0, 20)", contextId: executionContextId, returnByValue: true });
          if (Array.isArray(result && result.value)) cancelled = result.value;
        } catch (err) {
          if (err.timedOut || err.closed) break;
          // A frame between two documents, or gone.
        }
        for (const url of cancelled) if (typeof url === "string" && cdp.tried.length < 50) cdp.tried.push({ page: cdp.page || "", url: url.slice(0, 300), how: "cancelled" });
      }
    } catch {
      // A session that did not answer, or has closed.
    }
  }
  return cdp.tried;
}

// The notes on the addresses that are not web addresses the pages tried to
// open (cdp.tried), the first three of them. The page's guard cancels a
// page's own move and the browser opens no window without a click, on every
// system; where the browser gets stand-ins (standIns), its cut session bus
// and its stand-ins also take what it went on to, unless it runs in a
// sandbox of its own (sandboxed), as one installed as a snap or a Flatpak,
// where it can find others. An address tried in more than one way is told
// by one of them: where what reached the browser may have reached the
// system too, by the way that reached it.
function triedNotes(tried = [], { sandboxed = false, standIns = STAND_INS } = {}) {
  const stopped = standIns && !sandboxed;
  const told = (one) => (stopped ? one.how !== "started" : one.how === "started");
  const byAddress = new Map();
  for (const one of tried) {
    const known = byAddress.get(one.url);
    if (!known || (told(one) && !told(known))) byAddress.set(one.url, one);
  }
  const list = [...byAddress.values()];
  const notes = list.slice(0, 3).map(({ page, url, how }) => {
    const who = page || "The page";
    if (how !== "started" || stopped) return `${who} tried to open ${url}, which is not a web address: it was not opened.`;
    return `${who} tried to open ${url}, which is not a web address, in a way easybrandkit ${standIns ? "may not stop in a browser installed as a snap or a Flatpak" : "stops only on Linux"}.`;
  });
  const more = list.length - 3;
  if (more > 0) notes.push(`${more} more ${more === 1 ? "address that is not a web address was" : "addresses that are not web addresses were"} tried as well.`);
  return notes;
}

// How many style sheets, pictures, scripts and data a tab keeps of each of
// those that did not load. With the last 50 kept, a logo's picture lost
// before 60 more lost pictures, on a page whose site ended every connection
// after its page's, was dropped, and the kit came without that logo in
// silence.
const FAILED_KEPT = 2_000;

// The error an address keeps that was lost with kept and then once more
// with error (see keepFailed): the first, unless that one is not of
// CLOSED_UNDER and the later one is.
const keptError = (kept, error) => (CLOSED_UNDER.has(error) && !CLOSED_UNDER.has(kept) ? error : kept);

// Keeps entry, a style sheet, a picture, a script or data that did not load,
// in list: each address (key) once a document, so that a page that asks for
// a picture again and again does not fill the list, with the first error the
// browser told for it, unless that one is not of CLOSED_UNDER and a later
// loss of the address is: the entry, in its place, then takes the later
// error, as a loss so stops the run (see kit.js readPage). With the first
// error alone, on Chrome 155, a page with one logo picture in its header and
// again in its footer, marked lazy, whose site took the header's request and
// ended its connection (net::ERR_EMPTY_RESPONSE) and closed the footer's
// connection under the browser (net::ERR_CONNECTION_CLOSED), gave a kit
// without that logo and a note that named the first error. Past
// FAILED_KEPT, the oldest of another document than the one the tab shows
// (shown) makes room, and with none the first ones stay. Data is kept by
// its address and what it asked there (ask, see askOf), as one address can
// answer several questions. The entry of a file that came once the kit had
// begun to read the page, held to be taken back for the next read (held,
// see takeBack), keeps its error by the same rule when the page loses the
// file again: the read under way was made without the file, and is judged
// by the loss it had. On Chrome 155, a page whose loader added its style
// sheet again once the kit had read the page, got it, and then lost a third
// ask of it in another way (net::ERR_EMPTY_RESPONSE) gave a kit without the
// sheet's colors and a note that named the later error, when that error
// took the first one's place; kept, the first loss, its connection closed
// under the browser, stops the run. The next read of the page begins after
// the file came, and is told the losses that came after it, as a loss after
// a take-back is kept: held keeps their error, by the same rule, and
// markRead gives it to the entry.
function keepFailed(list, entry, key, shown, held = null) {
  const kept = list.find((one) => one.document === entry.document && one[key] === entry[key] && one.ask === entry.ask);
  if (kept) {
    if (held && held.has(kept)) held.set(kept, held.get(kept) === null ? entry.error : keptError(held.get(kept), entry.error));
    kept.error = keptError(kept.error, entry.error);
    return;
  }
  if (list.length >= FAILED_KEPT) {
    const other = list.findIndex((one) => one.document !== shown);
    if (other < 0) return;
    list.splice(other, 1);
  }
  list.push(entry);
}

// The kinds of request whose loss the tab keeps (see watchAnswer).
const WATCHED = new Set(["Stylesheet", "Image", "Script", "Fetch", "XHR"]);

// Takes back the loss answer keeps of a style sheet, a script or data (see
// keepFailed) when the page asks for it again in the same document and gets
// it before the kit reads the page: one, the later request of the same kind
// (Fetch and XHR are one), was answered with a status under 400 and
// finished. It takes back a loss at the address the page gave that request,
// or at the one a redirect led it to last, whatever the loss's error, and
// for data only one that asked the same there, with the same method and the
// same body (see askOf): an address that answers every question a page has,
// as one of GraphQL does, gives the header's logo for one question and a
// cart's count for another. The page then has what that file brings: on
// Chrome 155, a page whose loader added its script, its style sheet or its
// fetch of data again when the first one's connection was closed under the
// browser had its logo or its colors from the second, and the kit said the
// file did not load, or, for the style sheet, made no kit. One that
// finishes once the kit has begun to read the page (see markRead) brought
// nothing to that read, and takes nothing back for it: it is held
// (answer.held), and takes its loss back as the next read of the same page
// begins, unless the page loses the file again before that (see
// keepFailed). On Chrome 155, where a loader asked again only once the kit
// had found the page's logos and colors, and that took the loss back all
// the same, the kit came without the style sheet's colors and with no note,
// or, for the script or the data, said that no logo was found on the page
// itself. Only a request of the page last marked as read is held: one of
// another document, as a menu page read with --facts that the tab has
// opened since and not yet marked, takes its loss back at once, as that
// page's text is read after it came. The kit tells such files apart by
// their kind, their address and, for data, what was asked: where two parts
// of a page ask for the same and the part that asks later gets it, the
// other part's loss is taken back, though what that part makes of it may
// be missing. A picture's loss is not taken back here, as what is lost of a
// logo is told by whether the page shows its picture (see lostPictures). A
// file answered with a status of 400 or more did not come, and a body
// Chrome does not give cannot be told the same.
function takeBack(answer, one) {
  const [list, key] = one.type === "Stylesheet" ? [answer.sheetsFailed, "sheet"] : one.type === "Script" ? [answer.scriptsFailed, "file"] : one.type === "Fetch" || one.type === "XHR" ? [answer.dataFailed, "file"] : [null, ""];
  if (!list) return;
  const at = new Set([one.address, one.first].filter(Boolean));
  const late = answer.read === one.document;
  for (let i = list.length - 1; i >= 0; i--) {
    const entry = list[i];
    if (entry.document !== one.document || !at.has(entry[key]) || entry.ask !== one.ask || entry.ask === null) continue;
    if (late) answer.held.set(entry, null);
    else list.splice(i, 1);
  }
}

// Marks the page the tab shows as read from here on (see takeBack): kit.js
// marks it before each look for the logos and colors of the page read for
// the brand (findLogos), and facts.js before it takes a page's text, once it
// has settled the page (see readModel). What was held for that page since
// its last mark came before this read: an entry whose file came (null in
// answer.held) is taken back now, and one whose file was then lost again
// takes the error held for it, that of the losses after the file came (see
// keepFailed). A mark on another page drops what was held for the one
// before.
function markRead(answer) {
  if (!answer) return;
  if (!(answer.held instanceof Map)) answer.held = new Map();
  if (answer.read === answer.document) {
    for (const [entry, error] of answer.held) {
      if (error !== null) {
        entry.error = error;
        continue;
      }
      for (const list of [answer.sheetsFailed, answer.scriptsFailed, answer.dataFailed]) {
        const at = (list || []).indexOf(entry);
        if (at >= 0) list.splice(at, 1);
      }
    }
  }
  answer.held.clear();
  answer.read = answer.document;
}

// What a request for data asks at its address (see takeBack): its method,
// and its body where it has one, as a hash of what Chrome gives as
// request.postData. null where Chrome says the request has a body and gives
// none of it, which the DevTools protocol allows for a long one: a loss of
// such a request is taken back by nothing.
function askOf(request) {
  const method = String(request.method || "GET").toUpperCase().slice(0, 20);
  if (typeof request.postData === "string") return `${method} ${crypto.createHash("sha256").update(request.postData).digest("hex")}`;
  return request.hasPostData ? null : method;
}

// What the tab's own page came from, kept up to date as the page moves on:
// the status the server last answered its document with and that address,
// after any redirect, the address of a page the browser could not open and
// shows its own error page for, and whether the page has moved on to
// about:blank, as scripts that guard against DevTools make it do. And hop,
// the address a redirect led the document to, the last one, which the
// browser tells as the next request of the same document, as the
// redirect's answer gets no event of its own. Frames inside the page do not
// count. Of the bodies of the responses only its fonts are wanted, each taken
// as it has come (see fontfaces.js keepFonts), so little of them is kept.
// Where the browser got a document says nothing of the page: every
// answer comes through the kit's proxy, which connected only to an address
// the run's rule took (see proxy.js). And the style sheets and pictures of
// the tab's pages that did not load (sheetsFailed, picturesFailed), each
// with the document that asked for it (see keepFailed), and the document
// the tab took last (document), from which lostSheets and lostPictures
// tell those of the page the kit reads: that document alone is the main
// frame's, as a frame inside the page, one of about:srcdoc too, has a
// document of its own. A request the browser gave up is not one: as when
// the page moved on, and as for a sheet answered with an error status,
// which Chrome 155 tells so and which every visitor gets. A picture led on
// by a redirect keeps the address the page gave it, which is the one the
// page's <img> names, and where it was led last (last). And the scripts of
// the tab's pages, and the data their scripts asked for (Fetch and XHR),
// that the browser lost as their connections were closed under it
// (scriptsFailed, dataFailed, of CLOSED_UNDER alone), kept the same way:
// what such a script builds, as a header with its logo, colors or words, is
// missing from the page as it is read (see lostScripts). A style sheet, a
// script or data that the page then asked for again in the same document
// and got before the kit read the page is not kept either (see takeBack and
// markRead: read, the page last marked as read, and held).
async function watchAnswer(cdp) {
  const { frameTree } = await cdp.send("Page.getFrameTree");
  const main = frameTree.frame.id;
  const answer = { status: 0, url: "", unreachable: "", blank: false, leftTo: "", hop: "", setCookie: false, document: "", sheetsFailed: [], picturesFailed: [], scriptsFailed: [], dataFailed: [], read: null, held: new Map() };
  // The style sheets, pictures, scripts and data of the tab's pages under
  // way, by their requests, data with what it asks (see askOf). A redirect
  // is told as the next request of the same one, and data keeps what the
  // page asked.
  const loading = new Map();
  cdp.on("Network.requestWillBeSent", ({ requestId, loaderId, type, request: asked }) => {
    if (!(WATCHED.has(type) && asked)) return;
    const address = String(asked.url || "").slice(0, LONG_ADDRESS);
    const before = loading.get(requestId);
    if (before && before.type === "Image") loading.set(requestId, { ...before, last: address });
    else loading.set(requestId, { type, address, document: String(loaderId || ""), ...(type === "Fetch" || type === "XHR" ? { ask: before ? before.ask : askOf(asked) } : {}), ...(before ? { first: before.first || before.address } : {}) });
  });
  // The status each was answered with, which tells whether one that finished
  // brought its file (see takeBack).
  cdp.on("Network.responseReceived", ({ requestId, response }) => {
    const one = loading.get(requestId);
    if (one && response) one.status = Number(response.status) || 0;
  });
  cdp.on("Network.loadingFinished", ({ requestId }) => {
    const one = loading.get(requestId);
    loading.delete(requestId);
    if (one && one.status > 0 && one.status < 400) takeBack(answer, one);
  });
  cdp.on("Network.loadingFailed", ({ requestId, errorText, canceled }) => {
    const one = loading.get(requestId);
    loading.delete(requestId);
    if (!one || canceled) return;
    const error = String(errorText || "");
    if (one.type === "Stylesheet") keepFailed(answer.sheetsFailed, { sheet: one.address, document: one.document, error }, "sheet", answer.document, answer.held);
    else if (one.type === "Image") keepFailed(answer.picturesFailed, { picture: one.address, ...(one.last && one.last !== one.address ? { last: one.last } : {}), document: one.document, error }, "picture", answer.document);
    else if (one.type === "Script" && CLOSED_UNDER.has(error)) keepFailed(answer.scriptsFailed, { file: one.address, document: one.document, error }, "file", answer.document, answer.held);
    else if (CLOSED_UNDER.has(error)) keepFailed(answer.dataFailed, { file: one.address, document: one.document, error, ask: one.ask }, "file", answer.document, answer.held);
  });
  // The main frame's document request.
  let request = "";
  cdp.on("Network.requestWillBeSent", ({ requestId, type, frameId, request: asked, redirectResponse }) => {
    if (type !== "Document" || frameId !== main) return;
    if (requestId === request) {
      if (redirectResponse && asked) answer.hop = String(asked.url || "").slice(0, LONG_ADDRESS);
      return;
    }
    request = requestId;
  });
  cdp.on("Network.responseReceivedExtraInfo", ({ requestId, statusCode, headers }) => {
    if (requestId !== request) return;
    // An answer that sets a cookie, as a redirect on the way to the page can:
    // a page whose first try failed after it is not asked for once more
    // (see navigate).
    if (headers && Object.keys(headers).some((key) => key.toLowerCase() === "set-cookie")) answer.setCookie = true;
    // A redirect to an address that is not a web address, which the browser
    // hands to the system: the navigation ends there, with no answer of its
    // own.
    if (statusCode >= 300 && statusCode < 400 && headers) {
      const location = Object.entries(headers).find(([key]) => key.toLowerCase() === "location");
      if (location && /^[a-z][a-z0-9+.-]*:/i.test(String(location[1])) && !webAddress(String(location[1]).trim())) answer.leftTo = plainText(location[1], LONG_ADDRESS);
    }
  });
  cdp.on("Network.responseReceived", ({ type, frameId, response }) => {
    if (type !== "Document" || frameId !== main || !response) return;
    Object.assign(answer, { status: response.status, url: response.url });
  });
  cdp.on("Page.frameNavigated", ({ frame }) => {
    if (frame.parentId) return;
    answer.unreachable = /^chrome-error:/.test(frame.url) ? frame.unreachableUrl || frame.url : "";
    answer.blank = frame.url === "about:blank";
    answer.document = String(frame.loaderId || "");
  });
  await cdp.send("Network.enable", { maxTotalBufferSize: 8_000_000, maxResourceBufferSize: 2_000_000 });
  return answer;
}

// The style sheets of the page the tab shows that did not load, as the
// browser told them, { sheet, error } (see watchAnswer).
const lostSheets = (answer = {}) => (answer.sheetsFailed || []).filter((one) => one.document === answer.document).map(({ sheet, error }) => ({ sheet, error }));

// An address as the kit keeps a request's (see watchAnswer): with no
// fragment, which the browser does not send, and cut to LONG_ADDRESS.
const keptAddress = (address) => String(address || "").split("#")[0].slice(0, LONG_ADDRESS);

// The pictures of the page the tab shows that did not load, as the browser
// told them, { picture, error }, of those at the addresses of unshown: the
// pictures of the page's logos that the page does not show (see logos.js
// captureLogos), by the address the page gave them or, for one led on by a
// redirect, where it was led last, which it keeps as last.
function lostPictures(answer = {}, unshown = []) {
  const at = new Set(unshown.map(keptAddress));
  return (answer.picturesFailed || []).filter((one) => one.document === answer.document && (at.has(one.picture) || (one.last && at.has(one.last)))).map(({ picture, last, error }) => (last ? { picture, last, error } : { picture, error }));
}

// Of lost, as lostSheets or lostPictures give them, the one whose
// connection was closed under it (CLOSED_UNDER), the first by its address
// (key), or null.
function firstLostUnder(lost, key) {
  return lost.filter(({ error }) => CLOSED_UNDER.has(error)).sort((a, b) => (a[key] < b[key] ? -1 : a[key] > b[key] ? 1 : 0))[0] || null;
}

// The sheet of those that stops the run. Read without it, the page shows
// none of the fonts and colors it sets, which no visitor sees: on Chrome
// 155 a page whose only sheet was lost so gave its headings and text in
// Times New Roman, and the kit no color of its header or buttons.
const sheetLostUnder = (lost = []) => firstLostUnder(lost, "sheet");

// The picture of a logo of those that stops the run: read without it, the
// kit had no such logo and none of its color, and no word of either.
const pictureLostUnder = (lost = []) => firstLostUnder(lost, "picture");

// The end of a run whose page, at url, lost what is missing while it was
// read, as sheetLostUnder or pictureLostUnder gives it: an error whose
// pageFailed says what the page did and whose ending is the rest of the
// last line after "so no kit was made", which a page read in the place of
// another keeps (see kit.js readPage).
function lostWhileRead(url, what, missing) {
  const ending = `: ${missing} would be missing from the kit. Try again, or check the page in a normal browser.`;
  return Object.assign(pageFailed(`${url} ${what}, so no kit was made${ending}`, what), { ending });
}
const sheetLostFailure = (url, { sheet, error }) => lostWhileRead(url, `lost its style sheet ${sheet} while it was read (${error})`, "the fonts and colors it sets");
const pictureLostFailure = (url, { picture, error }) => lostWhileRead(url, `lost its logo picture ${picture} while it was read (${error})`, "that logo");

// Whether the run kept the request for address out itself, so that what it
// lost is not named as what did not load: one the browser was to send past
// the kit's proxy, which ends inside it with no address for its name (see
// --host-resolver-rules), and one the kit's proxy refused (asked, as
// proxy.refused keeps them, a tunnel by its host and port and a plain http
// request by its whole address), which proxyNotes names, or leaves out as
// it does a name that could not be looked up.
function keptOut(address, error, asked = []) {
  if (error === "net::ERR_NAME_NOT_RESOLVED") return true;
  let at;
  try {
    at = new URL(address);
  } catch {
    return false;
  }
  const what = at.protocol === "http:" ? at.href.slice(0, LONG_ADDRESS) : `${at.hostname}:${at.port || "443"}`;
  return asked.some((one) => one.what === what);
}

// The notes on what of a page did not load in another way, as lostSheets or
// lostPictures gives it, but for what the run kept out (keptOut), judged
// where the request was sent last: each address (key) once, the first three
// by address, and how many more.
function lostNotes(lost, key, asked, one, more) {
  const byAddress = new Map();
  for (const each of [...lost].sort((a, b) => (a[key] < b[key] ? -1 : a[key] > b[key] ? 1 : 0))) if (!byAddress.has(each[key]) && !keptOut(each.last || each[key], each.error, asked)) byAddress.set(each[key], each);
  const list = [...byAddress.values()];
  const notes = list.slice(0, 3).map(one);
  const rest = list.length - 3;
  if (rest > 0) notes.push(more(rest));
  return notes;
}
const lostSheetNotes = (lost = [], page = "", asked = []) => lostNotes(lost, "sheet", asked, ({ sheet, error }) => `The style sheet ${sheet} of ${page} did not load (${error}), so fonts and colors it sets may be missing from the kit.`, (more) => `${more} more style ${more === 1 ? "sheet" : "sheets"} of ${page} did not load either.`);
const lostPictureNotes = (lost = [], page = "", asked = []) => lostNotes(lost, "picture", asked, ({ picture, error }) => `The logo picture ${picture} of ${page} did not load (${error}), so that logo is not in the kit.`, (more) => `${more} more logo ${more === 1 ? "picture" : "pictures"} of ${page} did not load either.`);

// The scripts of the page the tab shows, and the data its scripts asked
// for, that the browser lost as their connections were closed under it, as
// it told them (see watchAnswer): { kind, file, error }, kind "script" or
// "data". What such a script builds is not on the page as the kit reads it:
// on Chrome 155, a page whose script puts in its header's logo, and whose
// script's connection was closed so, gave a kit with no logo and a note that
// no logo was found on the page itself, with no word of the script. Each
// address once, with its first loss, as data is kept by what it asked too.
function lostScripts(answer = {}) {
  const of = (list = [], kind) => {
    const told = new Set();
    return list.filter((one) => one.document === answer.document && !told.has(one.file) && told.add(one.file)).map(({ file, error }) => ({ kind, file, error }));
  };
  return [...of(answer.scriptsFailed, "script"), ...of(answer.dataFailed, "data")];
}

// The notes on them, each address once, the first three by address, and
// how many more. The kit is made all the same: a page can lose a script it
// does not need, as a tracker's, and the note says what the kit may lack.
const lostScriptNotes = (lost = [], page = "") =>
  lostNotes(
    lost,
    "file",
    [],
    ({ kind, file, error }) =>
      kind === "script"
        ? `The script ${file} of ${page} did not load, as its connection was closed under the browser (${error}), so the kit may lack what that script puts on the page, as a logo, colors or words. Run it again.`
        : `The data ${file} that a script of ${page} asked for did not load, as its connection was closed under the browser (${error}), so the kit may lack what the script makes of it, as a logo, colors or words. Run it again.`,
    (more) => `${more} more ${more === 1 ? "script or data" : "scripts or data"} of ${page} did not load so either.`,
  );

// What of the page the tab shows the browser lost as its connections were
// closed under it, read for the page's facts (see facts.js readFactPages):
// its style sheets, its scripts and the data they asked for, { kind, file,
// error }, kind "style sheet", "script" or "data".
const lostForFacts = (answer = {}) => [...lostSheets(answer).filter(({ error }) => CLOSED_UNDER.has(error)).map(({ sheet, error }) => ({ kind: "style sheet", file: sheet, error })), ...lostScripts(answer)];

// What Chrome says of a connection that cannot be made, by the system's
// word for it, as it says it of one of its own: the kit's proxy makes the
// browser's connections (see proxy.js), and the browser tells one the
// proxy could not make only as an empty answer or a tunnel that failed.
const NET_WORDS = {
  ECONNREFUSED: "net::ERR_CONNECTION_REFUSED",
  ECONNRESET: "net::ERR_CONNECTION_RESET",
  ECONNABORTED: "net::ERR_CONNECTION_ABORTED",
  ETIMEDOUT: "net::ERR_CONNECTION_TIMED_OUT",
  EHOSTUNREACH: "net::ERR_ADDRESS_UNREACHABLE",
  ENETUNREACH: "net::ERR_ADDRESS_UNREACHABLE",
  EHOSTDOWN: "net::ERR_ADDRESS_UNREACHABLE",
  EADDRNOTAVAIL: "net::ERR_ADDRESS_INVALID",
  ENOTFOUND: "net::ERR_NAME_NOT_RESOLVED",
};

// What the browser says of a page the kit's proxy could not reach.
const PROXY_SAID = new Set(["net::ERR_EMPTY_RESPONSE", "net::ERR_TUNNEL_CONNECTION_FAILED"]);

// Chrome's word for the connection to at that the kit's proxy could not
// make since it had failed made ones (cdp.proxy), "" when it made it. An
// answer that is not HTTP as the proxy reads one (an error of Node's
// parser, HPE_...), which the browser was told nothing of, is told as
// Chrome tells such an answer of its own: the server answered.
function proxyFailure(cdp, at, made) {
  if (!cdp.proxy) return "";
  let key;
  try {
    key = keyOf(new URL(at));
  } catch {
    return "";
  }
  const one = cdp.proxy.failed.filter((failed) => failed.n > made && failed.key === key).pop();
  if (!one) return "";
  return NET_WORDS[one.code] || (/^HPE_/.test(one.code) ? "net::ERR_INVALID_HTTP_RESPONSE" : "net::ERR_CONNECTION_FAILED");
}

// The notes on the requests the kit's proxy refused while the kit read its
// pages (proxy.refused, see proxy.js): each address once, the first three of
// them, and how many more there were, at least that many when the proxy did
// not keep them all (past). One refused because its name was not found is
// left out: a browser of its own would not have reached it either, and what
// a browser asks Google's servers for by itself asks for names a machine
// with no DNS cannot look up. So are those made before the kit had opened a
// page, which are the browser's own; the proxy keeps an address once a page
// (see proxy.js), so a page's own request for one of them is named, with
// the first page that asked for it.
function proxyNotes(refused = [], past = false) {
  const named = new Set();
  const list = refused.filter(({ what, why, page }) => page && why !== UNRESOLVED && !named.has(what) && named.add(what));
  const notes = list.slice(0, 3).map(({ page, what, why }) => `While easybrandkit read ${page}, the browser asked for ${what}, which ${why}: it was not reached.`);
  const more = Math.max(0, list.length - 3) + (past ? 1 : 0);
  if (more > 0) notes.push(`${past ? "At least " : ""}${more} more ${more === 1 ? "address the browser asked for was" : "addresses the browser asked for were"} not reached either.`);
  return notes;
}

// What the browser says of a page to which it made no connection, or whose
// server closed the connection without an answer.
const NO_CONNECTION = new Set(["net::ERR_CONNECTION_REFUSED", "net::ERR_CONNECTION_RESET", "net::ERR_CONNECTION_CLOSED", "net::ERR_CONNECTION_ABORTED", "net::ERR_CONNECTION_FAILED", "net::ERR_CONNECTION_TIMED_OUT", "net::ERR_TIMED_OUT", "net::ERR_EMPTY_RESPONSE"]);

// One Page.navigate of url in the tab (see navigate), with what a
// navigation takes at its start taken anew: the page the kit's proxy is told
// the kit reads, for what it refuses while the kit does, and how many
// connections it had failed to make (made, see proxyFailure); cdp.answer
// cleared; the place in the tab's refused list from which a refusal is this
// navigation's (see takeMove); and the time a site gets to answer, 30 s or
// what the run has left: one the kit chose to read that never answers leaves
// the run time to go on without it. What the tab and the proxy have refused
// so far stays. { errorText, made, loaderId }, errorText as the browser said
// it, "" for a page that came, and loaderId the browser's for this
// navigation, "" when it gave none. A site that did not answer in its time,
// a browser that takes signed exchanges, and an address or a hop of its
// redirects that the run's rule refused end the run here.
async function openOnce(cdp, url) {
  const made = cdp.proxy ? cdp.proxy.failedCount : 0;
  if (cdp.proxy) cdp.proxy.reading = url;
  Object.assign(cdp.answer, { status: 0, url: "", unreachable: "", blank: false, space: "", ip: "", leftTo: "", hop: "", setCookie: false });
  // The documents the run's rule refuses from here on (see holdDocuments):
  // in the tab's page, a hop of this navigation, else a move of the page it
  // opened (see takeMove).
  const refused = cdp.refused || [];
  const since = refused.length;
  cdp.movedFrom = since;
  const limit = Math.max(1_000, Math.min(30_000, timeLeft()));
  let errorText;
  let loaderId;
  try {
    ({ errorText, loaderId } = await cdp.send("Page.navigate", { url }, limit));
  } catch (err) {
    if (!err.timedOut) throw err;
    // Where a redirect led, which did not answer: the address asked for did.
    const led = cdp.answer.hop ? `led to ${cdp.answer.hop}, which ` : "";
    if (outOfTime()) throw pageFailed(`${url} ${led}did not answer before the run's time ran out, so no kit was made. Try again, or give it more time with --timeout.`, `${led}did not answer`, true);
    const said = `did not answer in ${Math.round(limit / 1_000)} s`;
    const failed = pageFailed(`${url} ${led}${said}, so no kit was made. The site may be down or slow, or this computer busy: try again later.`, `${led}did not answer`);
    throw led ? failed : Object.assign(failed, { silent: said });
  }
  // A browser that takes signed exchanges, told by the page's own document,
  // which it was not let ask for (see holdDocuments).
  if (cdp.signedExchanges) throw new Error(SIGNED_EXCHANGES);
  // The address, or a hop of its redirects, that the run's rule refused,
  // which the browser then did not ask for: told by the address and why,
  // where the browser says only that the navigation was aborted.
  const barred = errorText ? refused.slice(since).find((one) => one.main) : null;
  if (barred) {
    refused.splice(refused.indexOf(barred), 1);
    if (barred.url === url.split("#")[0].slice(0, LONG_ADDRESS)) throw pageFailed(`${url} ${barred.why}, so no kit was made.`, barred.why);
    throw pageFailed(`${url} led to ${barred.url}, which ${barred.why}, so no kit was made.`, `led to ${barred.url}, which ${barred.why}`);
  }
  return { errorText: errorText || "", made, loaderId: String(loaderId || "") };
}

// How long the second try of navigate waits for Chrome's error page of the
// first: on Chrome 155 it came into the tab 13 to 20 ms after the first
// answer.
const ERROR_PAGE_WAIT = 1_000;

// What promise gives, or null when it fails or ms pass first: a call to the
// browser waits no longer than that, though the pipe gives every call a
// second at least.
function within(promise, ms) {
  let timer;
  return Promise.race([promise.catch(() => null), new Promise((resolve) => (timer = setTimeout(resolve, Math.max(0, ms), null)))]).finally(() => clearTimeout(timer));
}

// The load event of the page a tab takes after Chrome's error page (see
// navigate): one that comes once the tab's own frame has taken a document
// that is neither the error page nor the about:blank the tab can be taken
// back to first. Frames inside the page do not count.
function pageLoaded(cdp) {
  let page = false;
  return new Promise((resolve) => {
    cdp.on("Page.frameNavigated", ({ frame }) => {
      if (frame && !frame.parentId && !/^(chrome-error:|about:blank([?#]|$))/i.test(String(frame.url || ""))) page = true;
    });
    cdp.on("Page.loadEventFired", () => page && resolve());
  });
}

// Opens the address and waits for its load event, at most 30 s: a page that
// never finishes loading (a stuck tracking script) is read as it stands.
// Returns the address the tab ended on, after any redirects; cdp.answer says
// what the server answered. An error status with no page of its own makes
// Chrome give a net:: code, which says less than the status, so that is left
// to cdp.answer too. Only a web page is opened: a link a site gives can name a
// file on this machine (file://localhost/...), which Chrome would show. A
// page that gave no answer in its time, while the run has time left, or to
// which the browser made no connection, fails with silent, what it did in
// words that can follow its address (see kit.js readPage). One that
// answered with a redirect did answer: where that led and failed is told by
// its address (cdp.answer.hop), with no silent.
//
// An address the browser answers with one of CLOSED_UNDER is asked for once
// more, with a Page.navigate of its own (see openOnce), once Chrome's error
// page for the first try is in the tab, or a second later at most. Not when
// the run's rule refused the address or a hop of its redirects, when the
// browser takes signed exchanges, when the kit's proxy kept the connection
// to the address or its last hop as one it could not make, when an answer
// of the first try set a cookie, or when the run has no time left: those
// end as they did. The second answer is then told as the first would have
// been, and nothing of the first try is told.
//
// What a page asked for once more can see of the first try. Sent before the
// error page was in the tab, the second Page.navigate left that page's
// entry in the tab's history, so the page counted one more in
// history.length and the Navigation API's entries, and its history.back()
// had Chrome load it again; sent after, Chrome put the page in the error
// page's place, which stands for the same address, and the page saw what a
// page that came at once sees (Chrome 155). A first try led by a redirect
// fails at the address it was led to, which is the error page's, so the
// page would take an entry after it. On a tab's first navigation, as for
// the page read for the brand, the entry before is the tab's about:blank,
// which loads nothing: the tab is taken back to it first, and the page
// takes the entry after it, as a page that came at once does. On a later
// one the entry before is a page, which going back would load again, so
// there the entry stays. And a cookie a redirect of the first try set
// would go with the second, which a run that was not cut does not send, and
// the site could answer it with another page. The error page's own load
// event can come after the second Page.navigate was sent, before the page
// (Chrome 155, with the page 40 ms to 3 s later), as can its commit when it
// was not waited for: the page asked for again is waited for by a load
// event that follows a page that is neither an error page nor that
// about:blank (see pageLoaded).
async function navigate(cdp, url) {
  let web = false;
  try {
    web = /^https?:$/.test(new URL(url).protocol);
  } catch {
    // Not an address at all.
  }
  if (!web) throw pageFailed(`${url} is not a web address, so no kit was made.`, "is not a web address");
  // From here on without a user name and a password in it, as the browser
  // names it too: the browser gives them to the site (see signInsOf).
  if (cdp.openAs) url = await cdp.openAs(url);
  // What the guard cancelled in the page the tab leaves now.
  if (cdp.page) await triedSoFar(cdp);
  cdp.page = url;
  // Chrome's error pages that come into the tab from here on, by the
  // browser's loader ids of the navigations they stand for.
  const errorPages = new Set();
  let shown = () => {};
  cdp.on("Page.frameNavigated", ({ frame }) => {
    if (!frame || frame.parentId || !/^chrome-error:/i.test(String(frame.url || ""))) return;
    errorPages.add(String(frame.loaderId || ""));
    shown();
  });
  let loaded = new Promise((resolve) => cdp.on("Page.loadEventFired", resolve));
  let { errorText, made, loaderId } = await openOnce(cdp, url);
  if (CLOSED_UNDER.has(errorText) && !cdp.answer.setCookie && !proxyFailure(cdp, cdp.answer.hop || url, made) && !outOfTime()) {
    const inTab = () => (loaderId ? errorPages.has(loaderId) : errorPages.size > 0);
    const until = Date.now() + Math.max(0, Math.min(ERROR_PAGE_WAIT, timeLeft()));
    if (!inTab()) {
      let timer;
      const come = new Promise((resolve) => {
        shown = () => inTab() && resolve();
        timer = setTimeout(resolve, until - Date.now());
      });
      await Promise.race([come, cdp.closed]);
      clearTimeout(timer);
    }
    // The error page's own process tells its commit, and the browser can
    // have that commit in the tab's history a moment later. Until then it
    // answered a Page.getNavigationHistory with "Not attached to an active
    // page", and a Page.navigate sent then gave the page an entry of its own
    // after the error page's (Chrome 155: 44 of 150 tabs of one browser,
    // each with its first try cut). So the tab's history is asked, every
    // 10 ms within the same second, each call waited for until that second
    // ends, until the entry the tab is on is the error page's, which stands
    // for the address that failed.
    const failed = cdp.answer.unreachable;
    let history = null;
    while (inTab() && failed && Date.now() < until) {
      const asked = await within(cdp.send("Page.getNavigationHistory", {}, until - Date.now()), until - Date.now());
      if (asked && String(((asked.entries || [])[asked.currentIndex] || {}).url || "") === failed) {
        history = asked;
        break;
      }
      await sleep(10);
    }
    // Where the error page stands for another address than url, the one a
    // redirect led the first try to, and the entry before it is the tab's
    // about:blank, the tab goes back to that entry, within the same second,
    // so that the page takes the entry after it (see above).
    const before = history ? history.entries[history.currentIndex - 1] : null;
    if (before && before.url === "about:blank" && failed !== new URL(url).href && Date.now() < until) {
      let blank;
      const back = new Promise((resolve) => (blank = resolve));
      cdp.on("Page.frameNavigated", ({ frame }) => frame && !frame.parentId && frame.url === "about:blank" && blank());
      const went = await within(cdp.send("Page.navigateToHistoryEntry", { entryId: before.id }, until - Date.now()).then(() => true), until - Date.now());
      if (went) await within(Promise.race([back, cdp.closed]), until - Date.now());
    }
    loaded = pageLoaded(cdp);
    ({ errorText, made } = await openOnce(cdp, url));
  }
  if (errorText) {
    // A connection the kit's proxy could not make, to the address or to a
    // hop of its redirects, told as Chrome tells one of its own.
    if (PROXY_SAID.has(errorText)) errorText = proxyFailure(cdp, cdp.answer.hop || url, made) || errorText;
    if (cdp.answer.status >= 400) return url;
    // A redirect to an address that is not a web address ends the
    // navigation as aborted, and what the redirect said can come a moment
    // after the browser's answer.
    for (let waited = 0; errorText === "net::ERR_ABORTED" && !cdp.answer.leftTo && waited < 1_000; waited += 50) await sleep(50);
    if (cdp.answer.leftTo) throw pageFailed(`${url} led to ${cdp.answer.leftTo}, which is not a web address, so no kit was made.`, `led to ${cdp.answer.leftTo}, which is not a web address`);
    // A redirect's address that could not be opened, told by that address:
    // the address asked for answered.
    if (cdp.answer.hop) throw pageFailed(`${url} led to ${cdp.answer.hop}, which could not be opened (${errorText}), so no kit was made.`, `led to ${cdp.answer.hop}, which could not be opened (${errorText})`);
    const failed = pageFailed(`Could not open ${url}: ${errorText}`, `could not be opened (${errorText})`);
    throw NO_CONNECTION.has(errorText) ? Object.assign(failed, { silent: failed.pageFailed }) : failed;
  }
  // The timer goes once the page has loaded, so it does not keep the
  // process up after the kit is done.
  let timer;
  const late = new Promise((resolve) => (timer = setTimeout(resolve, Math.max(1_000, Math.min(30_000, timeLeft() - 60_000)))));
  // A browser that ends while the page loads sends no load event: the calls
  // that follow find the connection closed and say so at once.
  await Promise.race([loaded, late, cdp.closed]);
  clearTimeout(timer);
  try {
    const { currentIndex, entries } = await cdp.send("Page.getNavigationHistory");
    return (entries[currentIndex] || {}).url || url;
  } catch {
    return url;
  }
}

// A JavaScript world of the kit's own in the tab's main frame. It sees the
// page's document but none of what the page's scripts have done to their own
// world, so what runs in it has the browser's own URL, String.prototype.replace
// and XMLSerializer. A navigation destroys it with its document. Each process
// of the browser numbers its worlds afresh, so the number of a world that has
// gone can come to name another one, the page's own among them: it is forgotten
// the moment the main frame has moved on.
async function ownWorld(cdp) {
  if (cdp.world) return cdp.world;
  if (!cdp.worldWatched) {
    cdp.worldWatched = true;
    cdp.on("Page.frameNavigated", ({ frame }) => {
      if (!frame.parentId) cdp.world = 0;
    });
  }
  const { frameTree } = await cdp.send("Page.getFrameTree");
  const { executionContextId } = await cdp.send("Page.createIsolatedWorld", { frameId: frameTree.frame.id, worldName: "easybrandkit" });
  cdp.world = executionContextId;
  return cdp.world;
}

// What Chrome says when the world a call names has gone with its document,
// which the call can learn before the tab's event about the move arrives.
const WORLD_GONE = /Cannot find context|does not belong to the document|navigated or closed/;

// Calls use with the number of the kit's own world, in a new world when a
// navigation has destroyed the last one. What the page's scripts can change
// is never run instead: a world that cannot be made fails the call.
async function inOwnWorld(cdp, use) {
  for (let tries = 1; ; tries++) {
    try {
      return await use(await ownWorld(cdp));
    } catch (err) {
      if (tries === 3 || !WORLD_GONE.test(err.message)) throw err;
      cdp.world = 0;
    }
  }
}

module.exports = { CLOSED_UNDER, TEMP_ROOM, TEMP_MOST, tempRefused, tempOf, socketFolder, findChrome, launch, killBrowsers, removeTemps, crashHandlerOf, pipeOf, browserWait, openPage, signInsOf, navigate, triedSoFar, triedNotes, refusedNotes, proxyNotes, lostSheets, sheetLostUnder, lostSheetNotes, sheetLostFailure, lostPictures, pictureLostUnder, lostPictureNotes, pictureLostFailure, lostScripts, lostScriptNotes, lostForFacts, markRead, keptOut, takeMove, holdDocuments, inOwnWorld, pageFailed, noKit, busPath, HANDLERS, STAND_INS };
