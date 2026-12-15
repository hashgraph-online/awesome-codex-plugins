// Your script. One sentence per beat, *word* marks the emphasised word. Change this file first, then draw the scenes in story.js.
// seconds: how long the beat lasts. Leave it out to use `beat`. With a voice track, add words: [{ word, key, start, end }] with times from the start of the video.
globalThis.STORY = {
  id: 'why-ships-float', title: 'Why ships float', size: [720, 1280], fps: 30, beat: 4,
  beats: [
    { id: 'question', line: 'A steel ship floats. A steel ball *sinks.*' },
    { id: 'push', line: 'Water pushes *up* on whatever sits in it.', seconds: 4.5 },
    { id: 'answer', line: 'A wide hull moves *more* water. Bigger push.', seconds: 5 },
  ],
  // Archimedes: the upward force equals the weight of the water that is pushed aside.
  facts: [{ claim: 'The buoyant force equals the weight of the displaced fluid.', source: 'Archimedes principle, any physics textbook' }],
};
