"use strict";

// How the kit reads an address, in one place for each file that does: the
// one given and each one a run opens (address.js), and each one it tells of
// (signed.js). It opens nothing and looks no name up.

const { domainToASCII, domainToUnicode } = require("url");

// Whether a host has a label of broken punycode: one that starts with xn--
// and does not decode to a name that is written back as that label, as
// xn--a, xn--, xn--zz, or xn--a-, which decodes to a. The URL parser of
// Node.js 22.22 refuses such a host, that of Node.js 22.23 reads xn--a- as
// a host, and that of Node.js 24 keeps each as it is written, and the
// browser reads them all the same: the kit reads each as no address, so its
// rule is the same whatever Node.js it runs on. A label that decodes, as
// xn--bcher-kva, is the name it stands for.
const brokenPunycode = (host) =>
  String(host)
    .split(".")
    .some((label) => {
      if (!/^xn--/i.test(label)) return false;
      const name = domainToUnicode(label);
      return !name || /^xn--/i.test(name) || domainToASCII(name) !== label.toLowerCase();
    });

// A web address as the URL parser here reads it, or null for one it cannot
// read: one whose host has a label of broken punycode is not read either.
function readUrl(raw) {
  let url;
  try {
    url = new URL(String(raw));
  } catch {
    return null;
  }
  return brokenPunycode(url.hostname) ? null : url;
}

// Whether a label of a host stays coded, as a browser leaves it, because its name can be read as
// another site's: it has a sign that is no letter, digit or hyphen, such as one like a slash (the
// dot of Japanese names and the one in the Catalan l·l belong to words), or a letter of phonetic
// writing that no alphabet has; its letters are of scripts that do not stand together (TOGETHER);
// or it is wholly of Cyrillic letters that look like Latin ones, and the host does not end as one
// in Cyrillic can. Browsers know a few more such names.
const WORD = /^(?:[\p{L}\p{M}\p{N}\u30fb-]|(?<=l)\u00b7(?=l))+$/u;
const PHONETIC = /(?![ɓɔɖɗəɛɣɩɲʋʒ])[\u0250-\u02ff\u1d00-\u1dbf]/;
// The letters one name may hold, as Chrome has it: those of one script of the ones in everyday use,
// or Chinese signs with kana or with Hangul, with the letters a to z or without. The digits, marks
// and signs that several scripts share stand with each of them.
const lettersOf = (scripts) => scripts.split(" ").map((script) => `\\p{Script_Extensions=${script}}`).join("");
const TOGETHER = [
  ..."Arabic Armenian Bengali Cyrillic Devanagari Ethiopic Georgian Greek Gujarati Gurmukhi Hebrew Kannada Khmer Lao Latin Malayalam Myanmar Oriya Sinhala Tamil Telugu Thaana Thai Tibetan".split(" ").map(lettersOf),
  `a-z${lettersOf("Han Hiragana Katakana")}`,
  `a-z${lettersOf("Han Hangul")}`,
].map((letters) => new RegExp(`^[${letters}${lettersOf("Common Inherited")}]+$`, "u"));
const LIKE_LATIN = /^[\u0430\u044b\u0441\u0501\u0435\u050d\u04bb\u0456\u044e\u0458\u04cf\u043e\u0440\u0517\u051b\u0455\u051d\u0445\u0443\u044a\u044c\u04bd\u043f\u0433\u0475\u0461\d-]+$/;
const CYRILLIC_ENDING = /\.(?:bg|by|kz|ru|su|ua|uz|[^.]*\p{Script=Cyrillic}[^.]*)$/u;
function staysCoded(name, host) {
  if (!WORD.test(name) || PHONETIC.test(name)) return true;
  if (!TOGETHER.some((scripts) => scripts.test(name))) return true;
  return LIKE_LATIN.test(name) && !CYRILLIC_ENDING.test(host);
}

// A host as a browser shows it in its address bar, its port kept: şekerleme.com for
// xn--ekerleme-mwb.com. For pictures and names: what is compared, opened or written into a file
// keeps the address as it is.
function hostShown(host) {
  const whole = domainToUnicode(host.replace(/:\d+$/, ""));
  return host.replace(/(?<![^.])xn--[^.:]+/gi, (label) => {
    const name = domainToUnicode(label);
    return !name || staysCoded(name, whole) ? label : name;
  });
}

module.exports = { brokenPunycode, readUrl, hostShown };
