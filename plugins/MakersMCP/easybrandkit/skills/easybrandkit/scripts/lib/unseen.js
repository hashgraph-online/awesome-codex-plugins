"use strict";

// The characters no screen shows, and where a language or an emoji needs one.
// Text from outside can spell words in them that a person who reads what a kit
// writes does not see and an assistant does (kit lessons 3.18 and 3.40): a
// title whose letters each had a run of variation selectors after them held a
// sentence. What a kit does with one that is not needed, leave it out, write a
// ? or an escape, is the kit's own. The file is the same in every kit, and so
// is its test, test/unseen.test.js: a change to one is a change to all.

// All that Unicode has for such characters, as part of a pattern's class: its
// default ignorable ones (the zero width characters, the direction marks,
// embeddings, overrides and isolates, the soft hyphen, the Hangul fillers, the
// byte order mark, the variation selectors and the tags among them), the
// interlinear annotation characters and the format controls of Egyptian
// hieroglyphs.
const UNSHOWN = String.raw`\ufff9-\ufffb\u{13430}-\u{1343f}\p{Default_Ignorable_Code_Point}`;

// What a language or an emoji needs of them, each where it is needed, as the
// lookarounds of a pattern. Anywhere else one can carry bits no screen shows.
//  - The text and the emoji presentation selector after an emoji, and after the
//    digit, # or * of a keycap.
//  - After an ideograph the selectors that Unicode's registered sequences have,
//    U+FE00 to U+FE02 and U+E0100 to U+E011F (its database of 2026-08-03), as
//    Japanese names need one. With any of the 256 let through, one a letter,
//    14 ideographs spelled 14 letters.
//  - The two of the punctuation of Chinese and Japanese, which set it in its
//    square, and Myanmar's. The two of the curly quotes, which few fonts know,
//    go, as English has such a quote in every "don't".
//  - Mongolian's free variation selectors after one of its letters, and its
//    vowel separator between two.
//  - The zero width joiner and non-joiner beside a letter, a mark or a digit of
//    a script that needs them, those written from right to left, those of India
//    and South East Asia and Mongolian: Persian parts a word with one, after a
//    digit or a Latin name too. By the script a character is of (Script), not by
//    those it is used in as well (Script_Extensions), as Syriac shares the dots
//    of an "a" that has them as a character of their own. After Latin, Greek or
//    Cyrillic letters, or two at a time, they show nothing.
//  - The joiner between the parts of an emoji.
//  - The grapheme joiner between two points of Hebrew or two vowel signs of
//    Arabic, which keeps them in the order they are written in.
//  - The tags of the flags of England, Scotland and Wales. All others spell
//    ASCII that no screen shows.
// A text is judged as a whole: one that starts with a selector has none that is
// needed, as a text node of a page does whose letter ends the node before it.
const JOINING = ["Arabic", "Hebrew", "Syriac", "Thaana", "Nko", "Adlam", "Mandaic", "Mongolian", "Phags_Pa", "Devanagari", "Bengali", "Gurmukhi", "Gujarati", "Oriya", "Tamil", "Telugu", "Kannada", "Malayalam", "Sinhala", "Tibetan", "Myanmar", "Khmer", "Balinese", "Javanese", "Chakma", "Meetei_Mayek", "Newa", "Tirhuta", "Hanifi_Rohingya", "Yezidi"].map((script) => `\\p{Script=${script}}`).join("");
const NEEDS_JOINER = `(?![${UNSHOWN}])[${JOINING}]`;
const MONGOLIAN = String.raw`(?=\p{L})\p{Script=Mongolian}`;
const POINT = String.raw`[\u0591-\u05c7\u064b-\u065f\u0670]`;
const FLAG = String.raw`\u{1f3f4}\u{e0067}\u{e0062}(?:\u{e0065}\u{e006e}\u{e0067}|\u{e0073}\u{e0063}\u{e0074}|\u{e0077}\u{e006c}\u{e0073})\u{e007f}`;
const MADE_FOR = [
  String.raw`(?<=\p{Extended_Pictographic})[\ufe0e\ufe0f]`,
  String.raw`(?<=[#*0-9])[\ufe0e\ufe0f](?=\u20e3)`,
  String.raw`(?<=\p{Ideographic})[\ufe00-\ufe02\u{e0100}-\u{e011f}]`,
  String.raw`(?<=[\u3001\u3002\uff01\uff0c\uff0e\uff1a\uff1b\uff1f])[\ufe00\ufe01]`,
  String.raw`(?<=(?=\p{L})\p{Script=Myanmar})\ufe00`,
  String.raw`(?<=${MONGOLIAN})[\u180b-\u180d\u180f]`,
  String.raw`(?<=${MONGOLIAN}[\u180b-\u180d\u180f]?)\u180e(?=${MONGOLIAN})`,
  // After the vowel signs and other marks its letter carries too.
  String.raw`(?<=${NEEDS_JOINER}\p{M}{0,4})[\u200c\u200d]`,
  String.raw`(?<![\u200c\u200d])[\u200c\u200d](?=${NEEDS_JOINER})`,
  String.raw`(?<=[\p{Extended_Pictographic}\p{Emoji_Modifier}]\ufe0f?)\u200d(?=\p{Extended_Pictographic})`,
  String.raw`(?<=${POINT})\u034f(?=${POINT})`,
  String.raw`(?<=(?=${FLAG})\u{1f3f4}[\u{e0061}-\u{e007a}]{0,5})[\u{e0061}-\u{e007f}]`,
].join("|");

// Each character of `chars`, the inside of a pattern's class, that is not where
// it is needed. `more` is a lookaround of the kit's own with the characters it
// lets through besides, as MADE_FOR has them.
const unneeded = (chars, more = "") => new RegExp(`(?=[${chars}])(?!${MADE_FOR}${more && `|${more}`})[${chars}]`, "gu");
const UNSEEN = unneeded(UNSHOWN);

// Those that nothing needs anywhere, and all but the direction marks of those.
// They go before the others are judged, as one between a letter and its joiner
// would part the two.
const SOMEWHERE = String.raw`\u034f\u180b-\u180f\u200c\u200d\ufe00-\ufe0f\u{e0061}-\u{e007f}\u{e0100}-\u{e01ef}`;
const NEVER = new RegExp(`(?![${SOMEWHERE}])[${UNSHOWN}]`, "gu");

// Text without them. A byte order mark is a space, as between two words. Of two
// joiners that come together once what stood between them is out one stays, so
// the text is the same when it is read again.
function withoutHidden(text) {
  return String(text)
    .replace(/\ufeff/g, " ")
    .replace(NEVER, "")
    .replace(UNSEEN, "")
    .replace(/([\u200c\u200d])[\u200c\u200d]+/g, "$1");
}

// The same as an expression, for a kit that runs it in a page.
const IN_PAGE = `((NEVER, UNSEEN) => ${withoutHidden})(${NEVER}, ${UNSEEN})`;

module.exports = { UNSHOWN, SOMEWHERE, UNSEEN, unneeded, withoutHidden, IN_PAGE };
