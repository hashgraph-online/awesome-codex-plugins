# The page and its checks

## Two views of one model

**Explore** is for trying things.

- Subject, controls and results fit the first screen together, on a phone as well.
- One to four controls. Each is a real cause in the subject, has a name and a unit, and starts at a sensible value.
- Presets are named by what they show ("overloaded"), not by their settings.
- A reset returns to the starting state.
- A comparison shows both sides from the same model at the same moment. When chance is involved, the expected value stands beside this run's value, so one lucky run is not read as the rule.

**Guided** is for being shown.

- The first step states the problem, with a concrete number or situation, before anything moves.
- Three to seven steps. Each has a title of a few words, one change, and one or two sentences that give the reason.
- The last step returns to the opening question and answers it.
- Steps advance by buttons and arrow keys. Autoplay is optional, can be paused, and never starts by itself.
- A step sets only the values it needs. It does not undo a preset that the reader picked unless the step depends on it, and then it says so.

Switching views keeps the step, the preset, the settings and the angle of view. The address fragment records them, so a link can open a given step.

## Prediction and challenge

- **Prediction.** One question just before the decisive step, with two to four choices. Its heading does not give the answer away. The next step shows the result and says why, including to the reader who chose wrong. It can be skipped.
- **Challenge.** One or two goals the reader reaches with the controls: "get the flow above this with the valve half shut". The model judges the current state. Success is withdrawn when the state no longer satisfies it, and the message claims only what the test checked.
- Wrong choices come from the misconception named in Phase 1, so a wrong answer is informative.
- Generated questions are computed by the model from a seed, with the figure showing that same case.

## Words

- Short sentences, everyday words, each term explained at its first use.
- The reason is in the sentence: "the pin drops because the spring pushes it", not "the pin is engaged".
- Parts and states have one name each across labels, narration, controls and messages.
- No praise of the subject and no telling the reader what they are about to learn.

Narration written to be spoken uses words for numbers and avoids single letters and unexplained abbreviations, which speech engines garble. After any change to the text, the recording is made again and listened to.

## The HTML contract

- One file, with styles, script, data, fonts and any audio inside it. It behaves the same offline.
- Text taken from a source is escaped before it goes on the page, and never inserted as markup.
- Real buttons, sliders and headings, each with a name a screen reader can speak. Focus is visible. A changed result is announced once, not on every frame.
- The figure has a text description of the current step.
- Without script, the page still shows the question, the explanation and the sources.
- Touch targets are at least 44 pixels on a phone. The page does not scroll sideways.
- A flat page stays under about 500 kilobytes. One with a 3D library or audio may be larger, and the report gives its size.

## Checks in the browser

The agent writes its own checks, for its own platform, and runs them on the final file. Each has a stated pass.

| Check | Passes when |
| --- | --- |
| Agreement | At each control's ends and middle, in every preset, the displayed values equal the model's |
| Reference cases | Each case, entered through the page's own controls, gives the expected result |
| Challenge | Accepted, rejected and withdrawn at the right states |
| Arithmetic | Printed parts add up to the printed total, after rounding |
| Repeatability | A step reached directly and a step reached by playing look the same |
| View switch | Step, preset and settings survive the switch both ways |
| Layout | At 1440x900, 1280x800, 390x844 and 844x390, nothing is cut off, covered or overlapping, with every panel open and closed |
| Themes | Contrast holds in light and in dark |
| Input | Everything can be reached and used by keyboard, and by touch |
| Reduced motion | No movement between states, with every result still shown |
| Offline | No requests leave the page, and no errors reach the console |

Screenshots are taken after the last build. One older than the file is thrown away, because a review of old pictures approves a page nobody has.

A check is trusted once it has been seen to fail: hide a label, reverse a part or change a printed number in a scratch copy, and confirm that it notices.

## The two reviews

Each reviewer starts with no knowledge of how the page was made, and is told to look for faults.

**Is it true?** receives the page, the model, the claims with their sources, and the cases without the author's comments on them. For each claim it returns supported, qualified or wrong, with the reason in its own words. It works out at least two cases independently, and answers: what does the picture suggest that the text does not say, and is that so?

**Can it be read?** receives only the screenshots, in both themes and both sizes. It writes what the page taught it before seeing the question. Then it lists what blocks understanding, and separately what is merely unpolished.

A summary saying that everything looks good is not a review. Ask again for a verdict on each claim and each step.

- Blocking: a wrong mechanism or direction, an unsupported number, a success message for a wrong state, a step whose change cannot be seen, text that cannot be read.
- Not blocking: spacing, taste, a better word. Fix these when cheap, and do not spend a review round on them.

## Opening and publishing

Open the file with the platform's default opener, found at run time. When the user asked for a link and the host can publish a page privately, publish the same file there; otherwise mention that it can be done. In a remote session the path or link is the deliverable, and the report says the page was not opened.
