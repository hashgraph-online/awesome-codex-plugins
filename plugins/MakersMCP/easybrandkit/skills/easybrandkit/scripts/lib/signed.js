"use strict";

// An address with a user name and a password in it, as a site not open to
// everybody is given: https://ann:pw@staging.acme.com. The page is read with
// both, as the browser needs them, and what the kit writes and prints is told
// without them: a kit is handed on, and a line lands in a log. The browser
// also puts both into every address of the page's own site it resolves, its
// links', its icons' and its manifest's among them, and into the one a script
// reads as the page's, which a page can make its title or hand on in another
// address, percent coded: /icon.png?of=https%3A%2F%2Fann%3Apw%40staging.acme.com.
//
// This file is one file, byte for byte, in easybrandkit, easyfontkit and
// easyscreenshotkit, so a fault in it is mended once for the three. How each
// kit reads an address is its own, in its readurl.js.

const { cut } = require("./params");
const { readUrl } = require("./readurl");

// The start of an address of any kind in a text, as a page can try to open an
// ftp: one that a note then names: as it is or percent coded up to four times
// over, as one put into another that is put into a third is, all of it or its
// colon alone, as some programs leave the slashes.
const START = /(?::\/\/|%(?<over>(?:25){0,3})3a(?:\/\/|%\k<over>2f%\k<over>2f))/gi;
const HAS_AT = /@|%(?:25)*40/;
// The kinds of address whose name before the @ is whom they write to or call.
const PERSONS = "mailto|sips?|xmpp|skype|callto|facetime(?:-audio)?|im|sms(?:to)?";
const PERSONS_START = new RegExp(`^\\s*(?:${PERSONS}):`, "i");
const PERSONS_BEFORE = new RegExp(`(?:^|[^a-z0-9+.-]|%(?:25)*[0-9a-f]{2})(?:${PERSONS})$`, "i");

// The user's part of an address in a text ends at the last @ before its host.
//
// In an address that stands by itself that is the last @ before a slash, a
// question mark, a hash or white space.
const BY_ITSELF = /([^\s/?#]*)@/y;
// One that stands in the path or the query of another, as a share link holds
// it, is followed by that one's own words, in which an @ is somebody's name:
// ?text=https%3A%2F%2Facme.com%20by%20%40acme, ?u=https://acme.com&via=@acme.
// So its user's part ends at a space, an ampersand, a comma, a semicolon and a
// plus sign too, where the letters of the user's part itself, coded once
// more than the address, end nothing. An address as it is, whose spaces the
// one around it has coded, has them so too: there a coded one ends a name, and
// a colon with a port, but no password. A user name or a password of another
// site's address with such a letter in it may then stand. Those of the
// address given are found with any letter (see ofGiven()).
//
// ENDS: what ends it, as its percent codes. letter: one of the user's part;
// once: what an ampersand of the user's part itself has between its % and
// its code.
const ENDS = "2[036cf]|3[bf]|0[9ad]";
function insideAnother({ letter, colon, at, once }) {
  const coded = `%${once}(?:${ENDS})`;
  return new RegExp(`((?:(?!${coded}|${colon})${letter})*(?:${colon}(?!\\d{0,5}${coded})${letter}*)?)${at}`, "iy");
}
const AS_IT_IS = insideAnother({ letter: "[^\\s/?#&,;+]", colon: ":", at: "@", once: "" });
// By how often the address is percent coded, less one.
const CODED = ["", "25", "2525", "252525"].map((over) =>
  insideAnother({
    letter: `(?:(?!%(?:25){0,${over.length / 2}}(?:${ENDS}|2b))[\\w.!~*'():@%-])`,
    colon: `(?::|%${over}3a)`,
    at: `(?:@|%${over}40)`,
    once: `${over}25`,
  }),
);

// Whether an address that starts after `between` stands in another one: what
// is before it, back to white space or a quote, has a slash, a question mark
// or a hash in it. before: whether the text ahead of `between` did.
function inAnother(between, before) {
  let from = between.length;
  while (from && !/[\s"<>]/.test(between[from - 1])) from--;
  return (!from && before) || /[/?#]/.test(between.slice(from));
}

// A text without the user's part of each address in it, but for one a
// refusal has cut already (see unsigned()), which stays marked as cut.
function withoutUsers(text) {
  if (!HAS_AT.test(text)) return text;
  let out = "";
  let done = 0;
  let seen = 0;
  let inside = false;
  START.lastIndex = 0;
  for (let start; (start = START.exec(text)); ) {
    const at = START.lastIndex;
    const { over } = start.groups;
    inside = inAnother(text.slice(seen, start.index), inside);
    seen = at;
    if (PERSONS_BEFORE.test(text.slice(Math.max(0, start.index - 20), start.index))) continue;
    const user = over !== undefined ? CODED[over.length / 2] : inside ? AS_IT_IS : BY_ITSELF;
    user.lastIndex = at;
    const own = user.exec(text);
    if (!own || own[1] === "...") continue;
    out += text.slice(done, at);
    done = seen = START.lastIndex = user.lastIndex;
  }
  return out + text.slice(done);
}

// A text as it is and percent decoded as often as it can be coded.
function decodings(text) {
  const all = [text];
  for (let k = 0; k <= CODED.length + 1; k++) {
    try {
      const next = decodeURIComponent(all[k]);
      if (next === all[k]) break;
      all.push(next);
    } catch {
      break;
    }
  }
  return all;
}

const literal = (text) => text.replace(/[\\^$.*+?()[\]{}|/-]/g, "\\$&");

// What finds a text however each letter of it is written: as it is or percent
// coded, once and more, and a space as the plus sign a form writes too. That
// goes for a plain letter, a hyphen and a dot as well: few programs code one,
// but an address given with one coded, as %2D, keeps it so in the browser. Past
// the first LETTERS_MOST, more than any password has, the letters are counted
// alone, as a pattern that names thousands is none to V8.
const LETTERS_MOST = 1_000;
function anyWay(text) {
  const letters = Array.from(text);
  const coded = (letter) => Array.from(Buffer.from(letter), (byte) => `%(?:25)*${byte.toString(16).padStart(2, "0")}`).join("");
  const named = letters.slice(0, LETTERS_MOST).map((letter) => (letter === " " ? "(?: |\\+|%(?:25)*2[0b])" : `(?:${literal(letter)}|${coded(letter)})`));
  const rest = letters.slice(LETTERS_MOST);
  return `${named.join("")}${rest.length ? `(?:%(?:25)*[0-9a-f]{2}|[^]){${rest.length},${Buffer.byteLength(rest.join(""))}}?` : ""}`;
}

// The user name and the password of the addresses given, as a text can hold
// them. written: what finds them with the @ that ends them, whatever letters
// they have, also with no https: before them, as in //ann:pw@acme.com, or null
// where no address given has any. A name with no password counts only behind
// two slashes, as else it can be somebody's mail address. starts: what a text
// that was cut can end in (see notCutIn()). What stands before the two is
// looked at from every place of a text, so for a few characters alone: an
// address is coded five times at most, and a site can write "25" a million
// times over.
function ofGiven(given) {
  const written = new Set();
  const starts = new Set();
  for (const raw of given) {
    const url = readUrl(raw);
    if (!url || !(url.username || url.password)) continue;
    const before = url.username && url.password ? "(?:(?<![\\w.%-])|(?<=%(?:25){0,4}[0-9a-f]{2}))" : "(?<=\\/\\/|%(?:25){0,4}2f%(?:25){0,4}2f)";
    const ways = decodings(`${url.username}${url.password && `:${url.password}`}`);
    // The first finds no more than the second, which is that one decoded.
    for (const way of ways.length > 1 ? ways.slice(1) : ways) written.add(`${before}${anyWay(way)}(?:@|%(?:25)*40)`);
    for (const way of ways) for (let [text, times] = [way, 0]; times <= CODED.length; text = encodeURIComponent(text), times++) starts.add(text);
  }
  return { written: written.size ? new RegExp([...written].join("|"), "gi") : null, starts: [...starts] };
}

const withoutGiven = (text, { written }) => (written && HAS_AT.test(text) ? text.replace(written, "") : text);

// An address as a run is given it, as the kit reads it: https:// where it names
// no scheme, and "" for a path of the site, whom one writes to or none.
const asRead = (raw) => {
  const text = String(raw === undefined || raw === null ? "" : raw).trim();
  if (!text || /^[/\\?#.]/.test(text) || PERSONS_START.test(text)) return "";
  return /^[a-z][a-z0-9+.-]*:[/\\]/i.test(text) ? text : `https://${text}`;
};

// Those of the addresses the runs under way in this process were given.
const underWay = new Set();

// Runs a run with the addresses it was given known, as each was given, with
// a scheme or without one: line() and withoutUser() find the two of each
// whatever letters they have until it is over, and what it throws is told
// without them. run gets a function that adds addresses it reads later.
async function runWith(given, run) {
  const own = [];
  const know = (...addresses) => {
    const one = ofGiven(addresses.map(asRead));
    if (one.written) underWay.add(one);
    own.push(one);
  };
  know(...given);
  try {
    return await run(know);
  } catch (err) {
    throw unsignedError(err);
  } finally {
    for (const one of own) underWay.delete(one);
  }
}

// A line of the kit's own, as a note or an error, with each address in it
// told so.
function line(text) {
  let told = String(text);
  for (const given of underWay) told = withoutGiven(told, given);
  return withoutUsers(told);
}

// An address without its user name and password, and without those of an
// address in it, its own there with any letter. One that has none stays as it
// is written, and so does one a refusal has cut (see unsigned()) and what is no
// address.
function withoutUser(raw) {
  const text = String(raw === undefined || raw === null ? "" : raw);
  const url = text.includes("@") ? readUrl(text) : null;
  if (!url || !(url.username || url.password) || url.username === "...") return line(text);
  const own = ofGiven([text]);
  url.username = "";
  url.password = "";
  return line(withoutGiven(url.href, own));
}

// A value refused as it was written, for the refusal to quote: it was not read
// as an address, so all of it up to its last @ can be the two, but for the
// kinds of address where that is whom it writes to or calls.
const unsigned = (text) => (PERSONS_START.test(text) ? String(text) : line(String(text).replace(/^(\s*[a-z][a-z0-9+.-]*:[/\\]+)?.*@/is, "$1...@")));
// The same for a value that is no address at all, as an option the kit does
// not have, and can hold one.
const unsignedIn = (value) => {
  const text = String(value);
  const start = /:[/\\]+/.exec(text);
  const [from, to] = [start ? start.index + start[0].length : 0, text.lastIndexOf("@")];
  return line(start && to >= from ? `${text.slice(0, from)}...${text.slice(to)}` : text);
};

// A web address typed with one slash, with backslashes or with no colon:
// http:/acme.com, https:\\acme.com, https//acme.com. With https:// put before
// it, as before an address with no scheme, it is read as a page of a host
// named http or https, with the user name and the password in its path.
const mistyped = (text) => /^\s*https?(?!:\/\/):?[/\\]/i.test(text);

// A text that was cut inside an address, before an @ that could end a user
// name and a password, without what stands of that address.
const cutBare = (text) => text.replace(/(:[/\\]+)(?![/\\])[^\s"@]+\.\.\./g, "$1...");

// A user name and a password with no scheme before them and their host behind
// them, which the kits read as an address too: ann:pw@acme.com. Not a host with
// its port, as in localhost:3000/@me, a drive's letter or a text such as
// "Mail: me@acme.com". Each part is held to a length, as a value can have 60 MB
// and V8 ends a longer match with an error.
const NAME_FIRST = /^[^\s:/\\?#@"'()[\]{}<>]{1,1000}:(?![\s/\\]|\d{1,5}(?:[/?#]|$))/;
const AT_HOST = /@(?:[\p{L}\p{N}._-]{1,255}|\[[\da-f:.]{2,45}\])(?::\d{1,5})?(?:[/?#]|\s{0,100}$)/iu;
const hasNoScheme = (text) => NAME_FIRST.test(text) && AT_HOST.test(text);

// The longest address a kit takes, in bytes.
const ADDRESS_MOST = 8_192;

// A value of a call as its refusal quotes it: an address that can be read
// without the two, as it was typed but where they have a space in them, at
// which line() ends them, and any other cut ahead of its last @.
function quotedIn(text) {
  if (mistyped(text) || hasNoScheme(text)) return unsigned(text);
  // A longer one is refused, and cut there.
  if (text.length > ADDRESS_MOST || !/^https?:\/\//i.test(text) || !readUrl(text)) return unsignedIn(text);
  return /\s/.test(text) ? withoutUser(text) : line(text);
}

// The words that refuse a call, without the user name and the password of an
// address where a file's name, a selector or nothing was due: whole, as it was
// typed, or cut at some length, which can fall before the @ that ends them.
// given: the texts of the call. Only where one of them holds such an address
// is what was cut inside one left out.
function refusalTold(message, given) {
  const values = given.filter((text) => typeof text === "string").flatMap((text) => (/^--[\w-]+=/.test(text) ? [text.slice(text.indexOf("=") + 1), text] : [text]));
  const holding = values.filter((text) => quotedIn(text) !== text || unsignedIn(text) !== text);
  let said = String(message);
  for (const text of holding) {
    said = said.split(text).join(quotedIn(text));
    // As lib/params.js cuts what it names, a space of a password in it too.
    if (cut(text) !== text) said = said.split(cut(text)).join(`${/^\s*[a-z][a-z0-9+.-]*:[/\\]+|/i.exec(text)[0]}...`);
  }
  return holding.length ? cutBare(line(said)) : line(said);
}

// Words a page's reader cut to a length, with no part of a user name and a
// password at their end: cut ahead of its @, an address shows the start of the
// two (starts, in each way they can be written) right behind its slashes.
function notCutIn(text, starts) {
  if (!starts.length) return text;
  // The slashes of an address coded four times over are 27 characters.
  const from = Math.max(0, text.length - Math.max(...starts.map((start) => start.length)) - 27);
  for (const slashes of text.slice(from).matchAll(START)) {
    const at = from + slashes.index + slashes[0].length;
    if (at < text.length && starts.some((start) => start.startsWith(text.slice(at)))) return text.slice(0, at);
  }
  return text;
}

// What the kit read of a site, with each address in it told so, and in the
// page's own words the user name and the password of the addresses given
// alone, the one the kit was asked for and the one that led to: words that
// show how an address with one is written are the page's to say.
function told(value, ...given) {
  const own = ofGiven(given);
  const clean = (text) => {
    const words = withoutGiven(text, own);
    return notCutIn(HAS_AT.test(words) && /^(https?|wss?):\/\/\S+$/i.test(words) ? withoutUser(words) : words, own.starts);
  };
  // Its copy, made with no call inside a call: a page's tree can be deeper
  // than those go.
  const whole = { value };
  const left = [[whole, "value"]];
  while (left.length) {
    const [holder, name] = left.pop();
    const one = holder[name];
    if (typeof one === "string") holder[name] = clean(one);
    else if (one && typeof one === "object") {
      const copy = Array.isArray(one) ? [...one] : { ...one };
      holder[name] = copy;
      for (const key of Object.keys(copy)) left.push([copy, key]);
    }
  }
  return whole.value;
}

// A kit's error, its message and its stack told so.
function unsignedError(err) {
  if (err instanceof Error) for (const part of ["message", "stack", "reason"]) if (typeof err[part] === "string") err[part] = line(err[part]);
  return err;
}

module.exports = { withoutUser, line, unsigned, unsignedIn, mistyped, cutBare, refusalTold, told, runWith, unsignedError };
