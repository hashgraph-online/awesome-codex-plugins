"use strict";

// The fonts behind the first ones of a picture the kit draws, for words that come from outside:
// a site's name can hold any letter. "sans-serif" alone leaves two things to the computer. Where
// its first font is one made for Japanese, as on Ubuntu 22.04 with Noto's fonts for Japanese and
// without DejaVu, that font has no ż or İ of its own and sets the accent beside the letter. And
// Chrome gives letters its fonts lack a font of its own choice in the regular face, also in a
// bold line and where the bold face is there: only a family that is named comes in bold.

// Families with every accent of Latin, Greek and Cyrillic in its place, and those of them whose
// letters are all as wide, for an address. Where no letter needs them they are not named, and the
// words come in the computer's own font.
const LATIN = ['"Noto Sans"', '"DejaVu Sans"', '"Liberation Sans"'];
const LATIN_MONO = ['"DejaVu Sans Mono"', '"Noto Sans Mono"', '"Liberation Mono"', '"Consolas"', '"Courier New"'];
const ACCENTED = /(?![A-Za-z])[\p{Script=Latin}\p{Script=Greek}\p{Script=Cyrillic}\u0300-\u036f]/u;

// Emoji that DejaVu Sans and Noto's fonts for Chinese, Japanese and Korean have too, without their
// colors. With one of them in the words those fonts are not named, so that the emoji comes out of
// the computer's font for emoji. It costs the rest of the words what the name of the font gives:
// where a font made for Japanese comes first and the only other one is DejaVu Sans, accents stand
// beside their letters, and signs of Chinese, Japanese and Korean come in the regular face.
const EMOJI_IN_DEJAVU = /[\u25fd\u25fe\u2614\u2615\u2648-\u2653\u267f\u2693\u26a1\u26aa\u26ab\u{1f0cf}\u{1f311}-\u{1f318}\u{1f42d}\u{1f42e}\u{1f431}\u{1f435}\u{1f600}-\u{1f640}\u{1f643}]/u;
const EMOJI_IN_CJK = /[\u26bd\u26be\u{1f18e}\u{1f191}-\u{1f19a}\u{1f201}\u{1f21a}\u{1f22f}\u{1f232}-\u{1f236}\u{1f238}-\u{1f23a}\u{1f250}\u{1f251}]/u;

// By script, each with those of Linux, macOS and Windows.
const FAMILIES = {
  Arabic: ['"Noto Sans Arabic"', '"Noto Naskh Arabic"', '"Geeza Pro"', '"Segoe UI"'],
  Hebrew: ['"Noto Sans Hebrew"', '"Arial Hebrew"', '"Segoe UI"'],
  Devanagari: ['"Noto Sans Devanagari"', '"Kohinoor Devanagari"', '"Devanagari Sangam MN"', '"Nirmala UI"'],
  Bengali: ['"Noto Sans Bengali"', '"Kohinoor Bangla"', '"Bangla Sangam MN"', '"Nirmala UI"'],
  Gurmukhi: ['"Noto Sans Gurmukhi"', '"Gurmukhi Sangam MN"', '"Nirmala UI"'],
  Gujarati: ['"Noto Sans Gujarati"', '"Kohinoor Gujarati"', '"Gujarati Sangam MN"', '"Nirmala UI"'],
  Oriya: ['"Noto Sans Oriya"', '"Oriya Sangam MN"', '"Nirmala UI"'],
  Tamil: ['"Noto Sans Tamil"', '"Tamil Sangam MN"', '"Nirmala UI"'],
  Telugu: ['"Noto Sans Telugu"', '"Kohinoor Telugu"', '"Telugu Sangam MN"', '"Nirmala UI"'],
  Kannada: ['"Noto Sans Kannada"', '"Kannada Sangam MN"', '"Nirmala UI"'],
  Malayalam: ['"Noto Sans Malayalam"', '"Malayalam Sangam MN"', '"Nirmala UI"'],
  Sinhala: ['"Noto Sans Sinhala"', '"Sinhala Sangam MN"', '"Nirmala UI"'],
  Thai: ['"Noto Sans Thai"', '"Thonburi"', '"Leelawadee UI"'],
  Lao: ['"Noto Sans Lao"', '"Lao Sangam MN"', '"Leelawadee UI"'],
  Khmer: ['"Noto Sans Khmer"', '"Khmer Sangam MN"', '"Leelawadee UI"'],
  Myanmar: ['"Noto Sans Myanmar"', '"Myanmar Sangam MN"', '"Myanmar Text"'],
  Armenian: ['"Noto Sans Armenian"', '"Mshtakan"', '"Segoe UI"'],
  Georgian: ['"Noto Sans Georgian"', '"Helvetica Neue"', '"Segoe UI"'],
  Ethiopic: ['"Noto Sans Ethiopic"', '"Kefa"', '"Ebrima"'],
};
const JAPANESE = ['"Noto Sans CJK JP"', '"Noto Sans JP"', '"Hiragino Sans"', '"Hiragino Kaku Gothic ProN"', '"Yu Gothic"', '"Meiryo"'];
const KOREAN = ['"Noto Sans CJK KR"', '"Noto Sans KR"', '"Apple SD Gothic Neo"', '"Malgun Gothic"'];
const SIMPLIFIED = ['"Noto Sans CJK SC"', '"Noto Sans SC"', '"PingFang SC"', '"Microsoft YaHei"'];
const TRADITIONAL = ['"Noto Sans CJK TC"', '"Noto Sans TC"', '"PingFang TC"', '"Microsoft JhengHei"'];

const has = (text, script) => new RegExp(`\\p{Script=${script}}`, "u").test(text);

// The signs of an old encoding of two bytes: the first byte runs from `row` to 0xf9, the second one
// from `column` to 0xfe. A Node.js without the tables of such encodings gives none.
function signsOf(encoding, row, column) {
  const bytes = [];
  for (let first = row; first <= 0xf9; first += 1) for (let second = column; second <= 0xfe; second += 1) bytes.push(first, second);
  try {
    return new Set(new TextDecoder(encoding).decode(Uint8Array.from(bytes)));
  } catch {
    return new Set();
  }
}

// Whether Chinese words are in Traditional signs: more of them are only in Big5, the encoding of
// Taiwan, than only in GB 2312, the mainland's first one, which has the simplified signs.
let signs = null;
function traditional(text) {
  signs ||= { big5: signsOf("big5", 0xa4, 0x40), gb2312: signsOf("gb18030", 0xb0, 0xa1) };
  const only = (one, other) => text.match(/\p{Script=Han}/gu).filter((sign) => one.has(sign) && !other.has(sign)).length;
  return only(signs.big5, signs.gb2312) > only(signs.gb2312, signs.big5);
}

// Japanese, Korean and Chinese draw one sign in different ways: kana tells Japanese and Hangul
// Korean, and signs with neither are those of the page's language, by its `lang`, or are taken for
// Chinese where that is none of the three.
function eastAsian(text, lang) {
  if (EMOJI_IN_CJK.test(text)) return [];
  const told = [...(has(text, "Hiragana") || has(text, "Katakana") ? JAPANESE : []), ...(has(text, "Hangul") ? KOREAN : [])];
  if (told.length || !has(text, "Han")) return told;
  if (/^ja(?![a-z])/i.test(lang)) return JAPANESE;
  if (/^ko(?![a-z])/i.test(lang)) return KOREAN;
  return /^zh[-_](?:hant|tw|hk|mo)(?![a-z])/i.test(lang) || traditional(text) ? [...TRADITIONAL, ...SIMPLIFIED] : [...SIMPLIFIED, ...TRADITIONAL];
}

// Behind the first fonts of a list, for these words: the families of Latin where a letter asks for
// them, those of the words' scripts, then the generic name. Those of Japanese, Korean and Chinese
// come last, as they have Latin letters of their own and are to draw none. Those of Arabic come
// before DejaVu Sans, which lacks some letters of Urdu, so a word would come out in two fonts.
function behind(text, lang, generic) {
  const { Arabic, ...others } = FAMILIES;
  const arabic = has(text, "Arabic") ? Arabic : [];
  const scripts = [...Object.keys(others).filter((script) => has(text, script)).flatMap((script) => others[script]), ...eastAsian(text, lang)];
  if (!ACCENTED.test(text) && !arabic.length && !scripts.length) return [generic];
  const [notoSans, ...latin] = LATIN.filter((family) => family !== '"DejaVu Sans"' || !EMOJI_IN_DEJAVU.test(text));
  return [notoSans, ...arabic, ...latin, ...scripts, generic];
}

const listOf = (families) => [...new Set(families)].join(",");

// The end of a font-family for these words of a page, whose html says `lang` where that is known,
// to go behind the fonts it wants first.
const standFor = (text, lang = "") => listOf(behind(text, lang, "sans-serif"));

// Letters of Vietnamese and others with two accents: DejaVu Sans Mono lacks a third of them and
// sets the second accent beside the letter, where DejaVu Sans has it in its place.
const TWO_ACCENTS = /[\u1e00-\u1eff]/;

// The same for an address in a font whose letters are all as wide. The other families stand
// behind those for a computer whose only such font is one made for Japanese. An emoji counts for
// nothing here: `font-variant-emoji:unicode`, which stands beside the list, gives it its color
// also where a family of the list has it without, as DejaVu Sans Mono does.
function monoFor(text, lang = "") {
  const families = behind(text.replace(/\p{Emoji_Presentation}/gu, ""), lang, "monospace");
  if (families.length === 1) return listOf(families);
  const twice = TWO_ACCENTS.test(text.normalize("NFC"));
  return listOf([...LATIN_MONO.filter((family) => family !== '"DejaVu Sans Mono"' || !twice), ...families]);
}

module.exports = { standFor, monoFor };
