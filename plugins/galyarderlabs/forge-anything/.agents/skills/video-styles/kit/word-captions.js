// word-captions.js: turn word timestamps into caption state for any renderer.
// Browser: <script src="word-captions.js"></script>  ->  window.FBCaptions
// Node (ESM): import './kit/word-captions.js'; then use globalThis.FBCaptions
//
// words: [{ word: 'Hello', start: 0.12, end: 0.40 }, ...]   (seconds)
(function () {
  /** Group words into caption chunks (a chunk is what is on screen at one time). */
  function chunk(words, { maxWords = 5, maxChars = 28, maxGap = 0.6 } = {}) {
    const out = [];
    let cur = [];
    const flush = () => { if (cur.length) { out.push({ words: cur, start: cur[0].start, end: cur[cur.length - 1].end }); cur = []; } };
    for (const w of words) {
      const prev = cur[cur.length - 1];
      const chars = cur.reduce((n, x) => n + x.word.length + 1, 0) + w.word.length;
      const endsSentence = prev && /[.!?]$/.test(prev.word);
      if (cur.length && (cur.length >= maxWords || chars > maxChars || w.start - prev.end > maxGap || endsSentence)) flush();
      cur.push(w);
    }
    flush();
    return out;
  }

  /**
   * What to draw at time t (seconds).
   * Returns null before the first chunk. Between chunks it holds the last one
   * for `hold` seconds, then returns null.
   * active = index of the word being spoken, or -1 if the chunk is between words.
   */
  function stateAt(chunks, t, { hold = 0.25 } = {}) {
    let ci = -1;
    for (let i = 0; i < chunks.length; i++) if (chunks[i].start <= t) ci = i; else break;
    if (ci < 0) return null;
    const c = chunks[ci];
    if (t > c.end + hold && chunks[ci + 1] && chunks[ci + 1].start > t) return null;
    if (t > c.end + hold && !chunks[ci + 1]) return null;
    let active = -1;
    for (let i = 0; i < c.words.length; i++) if (c.words[i].start <= t) active = i;
    const w = c.words[active];
    const progress = w ? Math.min(1, Math.max(0, (t - w.start) / Math.max(0.001, w.end - w.start))) : 0;
    return { chunk: ci, words: c.words.map((x) => x.word), active, progress };
  }

  /** Default colours: spoken and current word bright, upcoming words grey. */
  function styleFor(index, active, { on = '#ffffff', past = '#ffffff', future = '#8a8a8a' } = {}) {
    return index === active ? on : index < active ? past : future;
  }

  const api = { chunk, stateAt, styleFor };
  if (typeof globalThis !== 'undefined') globalThis.FBCaptions = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();
