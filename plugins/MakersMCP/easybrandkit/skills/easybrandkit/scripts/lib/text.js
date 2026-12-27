"use strict";

// Text a site wrote, as the kit keeps it and prints it. A control character
// can clear a terminal, set its title or hide lines, so none is kept. And a
// long run of one character can hold a pattern for minutes on the one thread
// that answers Ctrl-C, so such text is cut to a sensible length where it is
// read, before any pattern meets it. Which characters no screen shows, and
// where a language or an emoji needs one, is unseen.js's to say.

const { UNSHOWN, unneeded, withoutHidden } = require("./unseen");

// C0 and C1 controls, but for the line break.
const CONTROLS = /[\u0000-\u0009\u000b-\u001f\u007f-\u009f]+/g;

// Text with its control characters out and its line breaks kept: what the
// kit prints, the user's own paths and names among it, as they were given.
const noControls = (text) => String(text === undefined || text === null ? "" : text).replace(CONTROLS, " ");

// The line and paragraph separators, which start a line of their own on a
// terminal, and each character no screen shows, those that turn the text
// around among them, that is not where a language or an emoji needs it.
const HIDES = String.raw`\u2028\u2029${UNSHOWN}`;
const HIDDEN = unneeded(HIDES);

// XML's text, as an SVG file the kit writes holds it, with nothing in it that
// acts on a terminal or does not show where a person reads the file: the C0
// controls, which XML 1.0 takes but for tab, line feed and carriage return,
// left out, and DEL, the C1 controls, the line and paragraph separators and
// every character no screen shows, the marks, embeddings, overrides and
// isolates of bidi text and the joiners among them, as character references,
// which an SVG reader takes as the characters themselves, so the picture is
// drawn as the page drew it.
const RAW_IN_XML = new RegExp(String.raw`[\u007f-\u009f${HIDES}]`, "gu");
const xmlText = (text) =>
  String(text)
    .replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, "")
    .replace(RAW_IN_XML, (c) => `&#x${c.codePointAt(0).toString(16)};`);

// A message as one line on the terminal, as the kit's last line is: its
// control characters, a line break among them, as a space, as noControls
// gives them, and the characters that turn text around or that no screen
// shows as ?, so no value in it, the user's own or a site's, adds a line,
// turns the line around or says what a person does not see.
const oneLine = (text) => String(text === undefined || text === null ? "" : text).replace(/[\u0000-\u001f\u007f-\u009f]+/g, " ").replace(HIDDEN, "?");

// A value as JSON, on one line or with indent as JSON.stringify takes it,
// with DEL, the C1 controls and each of those characters, which
// JSON.stringify writes as they are, escaped as \u and its code, as JSON
// reads them back.
const RAW_IN_JSON = unneeded(String.raw`\u007f-\u009f${HIDES}`);
const toJson = (value, indent) => JSON.stringify(value, null, indent).replace(RAW_IN_JSON, (c) => Array.from({ length: c.length }, (_, i) => `\\u${c.charCodeAt(i).toString(16).padStart(4, "0")}`).join(""));

// Text a site wrote, with its control characters and the characters that do
// not show out and its line breaks kept: those can hide words from a person
// who reads the kit while an agent reads them, or turn the words around.
const siteText = (text) => withoutHidden(noControls(text));

// At most max UTF-16 units of the text, cut between two characters, never
// between the two halves that write an emoji. Where the cut falls inside a
// flag's tag sequence, a sequence the zero width joiner ties together, a
// keycap's or two points of Hebrew that the grapheme joiner parts, or between
// Mongolian's vowel separator and the letter after it, the tags, the joiner,
// the selector or the separator it leaves at its end go too, so the character
// before them stays whole.
function cutText(text, max) {
  const all = String(text === undefined || text === null ? "" : text);
  if (all.length <= max) return all;
  let end = max;
  const code = (at) => all.charCodeAt(at);
  if (code(end - 1) >= 0xd800 && code(end - 1) <= 0xdbff) end--;
  for (;;) {
    if (end >= 2 && code(end - 2) === 0xdb40 && code(end - 1) >= 0xdc00 && code(end - 1) <= 0xdc7e) end -= 2;
    else if (end >= 1 && [0x34f, 0x180e, 0x200c, 0x200d].includes(code(end - 1))) end--;
    else if (end >= 2 && [0xfe0e, 0xfe0f].includes(code(end - 1)) && /[#*0-9]/.test(all[end - 2])) end--;
    else break;
  }
  return all.slice(0, end);
}

// One line of text a site wrote, at most max characters, with single spaces
// between its words.
const plainText = (text, max = 300) => cutText(siteText(text).replace(/\s+/g, " ").trim(), max).trim();

// Text a site wrote, set into Markdown as plain text: no emphasis, HTML,
// heading or table cell of its own can come out of it, nor the character a
// named reference in it, as &shy;, would be shown as. A < and the & of such a
// reference become references themselves, never one after a backslash: GitHub
// makes a link of an address in words, www. ones too, and takes a backslash
// right after it for a part of the address. Up to 0.5.1 the \< of a page's
// words such as "http://a.example/<img src=...>" so started HTML where BRAND.md
// and FACTS.md are viewed on GitHub, a picture from any address (easyfontkit has
// the same rule).
const MARKDOWN = /[\\`*_[\]<>|#~]|&(?=[a-z][a-z0-9]*;)/gi;
const REFERENCES = { "<": "&lt;", "&": "&amp;" };
const escapeMarkdown = (text) => text.replace(MARKDOWN, (char) => REFERENCES[char] || `\\${char}`);

// A web address in angle brackets, which GitHub shows and links as it is but
// for a reference in it, as the &copy; of ?a=1&copy;=2, which it takes for the
// character there too. No backslash counts in them.
const inBrackets = (address) => `<${address.replace(/&(?=(?:[a-z][a-z0-9]*|#x?[0-9a-f]+);)/gi, "&amp;")}>`;

// A line set into Markdown so, but for each web address in it, which goes in
// angle brackets as it is: it can still be copied as the address, and what
// comes after it is no part of it. An address ends at a space, < or >, and the
// end of a sentence or a closing bracket that it opened none for is not part
// of it, as in GitHub's Markdown.
function addressLength(address) {
  let end = address.length;
  let open = 0;
  let close = 0;
  for (const char of address) {
    if (char === "(") open++;
    else if (char === ")") close++;
  }
  while (end > 0) {
    const last = address[end - 1];
    if (".,;:!?'\"".includes(last)) end--;
    else if (last === ")" && close > open) {
      end--;
      close--;
    } else break;
  }
  return end;
}
function setLine(text, addresses) {
  const line = siteText(text).replace(/\s+/g, " ").trim();
  let out = "";
  let at = 0;
  for (const found of line.matchAll(addresses)) {
    const end = found.index + addressLength(found[0]);
    if (end <= found.index + "https://".length) continue;
    out += `${escapeMarkdown(line.slice(at, found.index))}${inBrackets(line.slice(found.index, end))}`;
    at = end;
  }
  return out + escapeMarkdown(line.slice(at));
}

// Text a site wrote, set into Markdown on one line. An address in it ends at a
// | too, as the text goes into a table, whose cells a | parts in angle
// brackets as well.
const md = (text) => setLine(text, /(?<![a-z])https?:\/\/[^\s<>|]+/gi);

// A line of the kit's own words that names what a site wrote, as a note does.
const mdLine = (text) => setLine(text, /(?<![a-z])https?:\/\/[^\s<>]+/gi);

// An address set into Markdown: in angle brackets as the browser writes it,
// or as text, as md sets it, when it is no web address or would end the
// brackets.
function mdAddress(raw) {
  try {
    const url = new URL(String(raw));
    if (/^https?:$/.test(url.protocol) && !/[\s<>]/.test(url.href)) return inBrackets(url.href);
  } catch {
    // Not an address.
  }
  return md(raw);
}

// The fence for a block of text a site wrote: one backtick longer than the
// longest run of backticks in it, and three at least, so no line of the text
// can close it.
function fenceFor(text) {
  let longest = 2;
  for (const [ticks] of String(text).matchAll(/`+/g)) longest = Math.max(longest, ticks.length);
  return "`".repeat(longest + 1);
}

// A path without the slashes at its end. A pattern for it starts over at each
// slash of a run, so a link with a long run in it costs the square of the run.
function noEndSlashes(text) {
  let end = text.length;
  while (end > 0 && text.charCodeAt(end - 1) === 47) end--;
  return text.slice(0, end);
}

module.exports = { noControls, oneLine, toJson, xmlText, withoutHidden, siteText, cutText, plainText, md, inBrackets, mdAddress, mdLine, fenceFor, noEndSlashes };
