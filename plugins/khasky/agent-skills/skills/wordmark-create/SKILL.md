---
name: wordmark-create
description: "Creates text logo variants: one name drawn as lettering in many styles, each a clean SVG, shown in a numbered gallery and narrowed over rounds. Use when asked for a wordmark, logo lettering, a title treatment or new font ideas for a name. Not for checking similar marks (image-ip-search)."
license: MIT
compatibility: "Needs a way to draw letters (an image generation tool, or font files licensed for logo use), a way to render SVG to pixels, and a browser the agent can drive for the gallery checks."
metadata:
  author: Khasky
  tags: "logo, wordmark, lettering, typography, branding, svg, title design, gallery"
  documentation: "https://github.com/khasky/agent-skills/tree/main/skills/wordmark-create"
---

# Wordmark Create

One name, drawn many different ways, on a page where the user picks by number. A round is finished when the user can answer "these three, redo the rest", and the next round is better because of that answer.

People rarely describe the lettering they want. They recognize it. So the work is to show a set that is truly varied, read the picks correctly, and never show the same thought twice.

Bundled files (load on demand):

- `references/letters-and-ideas.md` - the kinds of lettering, the families of ideas, how each one fails, and which letters turn into other letters. Read it before planning a round.
- `references/drawing-and-vectors.md` - ways to get the letters, what a drawing brief contains, exact effects, turning a picture into a clean SVG and proving nothing was lost. Read it before drawing.
- `references/gallery.md` - the page, numbers and names, browser checks, publishing and saving the picks. Read it before building the page.

## Boundaries

- Whether a mark resembles somebody else's is `image-ip-search`'s work. This skill makes no claim about it.
- A picture for a post is `content-image-create`'s work; a finished picture in other sizes is `content-image-adapt`'s.
- Outside this skill: a symbol or mascot without the name, an installable font with a full alphabet, choosing interface fonts for a site, and tracing one existing logo as it is. Say so and offer the part that fits.

## Before the first round

Settle six things. Take them from the request and from the project the name belongs to. State the assumptions in one line and start; ask only when the spelling itself is unclear.

1. **The name, character for character.** Which capitals are fixed, whether lowercase is allowed, whether it may break into rows and where.
2. **What it names, and for whom.** Read the project's own description when there is one.
3. **The tone, in three words, and its opposite.** The opposite is as useful: a tense story for adults must not look cheerful, a children's club must not look grim.
4. **The quality bar.** Look at logos the same owner already has, and at any the user points to. They set the finish. They are not to be copied or repeated.
5. **Color and use.** Without a request, one pure color on one pure ground, white on black or black on white: a wordmark is judged by its shape first. Note the smallest size it has to survive.
6. **How many.** The user's number is the number. Without one, show 24.

Letters only is the default: no figures, things, symbols, frames or textures on, behind or beside the word. A picture inside the lettering is drawn only when the user asks for one.

## What makes a set worth looking at

- **The kind of letter changes before the effect does.** One bold sans serif with thirty effects is one variant shown thirty times. Spread the set over at least eight kinds of lettering, with none in more than a fifth of the set.
- **One idea per variant, and it lives in the letters.** Weight, width, contrast, joints, serifs, counters, overlap, slant or proportion. It can be said in one short sentence. If the sentence needs "and", drop half of it.
- **The word stays whole.** It is read at first glance, on a level line, without knowing the name in advance.
- **An idea laid over the word is weaker than one built into it.** Cuts through the whole line, stripes across everything, bent blocks, glitches, shadows, glow and echo copies come out only when asked for.
- **Each variant belongs to the subject.** Ask what else it could be the title of. A band poster, a saloon, a toy, a sports team or a horror film, when the name is none of these, means it goes.
- **No variant is a neighbor with a small change.** Compare the idea sentences and the outlines. Of two that match, the weaker goes.

## A round

1. **Plan on paper.** One line per variant: the kind of lettering, the idea and exactly which letters it touches, the rows. Plan about a third more than the user will see, because some will fail when drawn. Check the plan against everything already shown, picked and refused.
2. **Draw** by `references/drawing-and-vectors.md`: one drawing per variant, at full size. A sheet of many small ones comes out alike and cannot be turned into clean shapes.
3. **Make each one a flat SVG** and compare it with its drawing.
4. **Look at every one, large.** Read it letter by letter, as if the name were unknown. Remove the misspelled, the misread, the broken, the off-tone and the repeated. If too few remain, draw more; a weak one is not kept to reach the number.
5. **Look at all of them small,** about 180 and 90 pixels wide. A thin one may stay, and the report names it as weak at small size.
6. **Number, name, order.** Numbers continue from the last round and are never reused. The strongest and most different come first, with neighbors of different kinds.
7. **Build the page, check it in a browser, deliver it** at the same address as before.

## Reading the answer

- **Picks are frozen.** Same file, same number, same name, in a "saved" section above the new ones. Nothing about them is improved unless asked.
- **Say what the picks share and what the refused ones share,** one sentence each, in terms of letters: whole or cut, inside or across, calm or loud, one row or a block, which kinds. Put both sentences in the report, so the user can correct a wrong reading before it shapes a round.
- **"Redo the rest" means new ideas.** Not the refused ones drawn better, and not the picks with small changes. The names and ideas shown so far are a list the next plan is checked against.
- **When a whole round is refused, what all of it shared is at fault:** the kind of letter, the tone or the finish. Change that, and leave the effects alone. After two such rounds in a row, show six to eight directions as far apart as possible, or ask for two or three marks the user likes, before drawing another large set.
- **A complaint is a rule from now on.** A tone that was called wrong once stays out of every later round, not only out of the variant it was said about.
- **The user's rule outranks this file.** Someone who likes stripes gets stripes.

## Limits

- **The name may be a secret.** Drawing through an outside service sends it there. When it is unreleased or marked private, name the service and wait for a yes.
- **Drawing may cost money.** When it is billed or metered, give the number of drawings before the first round. On a usage limit or a lost login, stop, keep what is finished and report. Do not change the account or the service.
- **Fonts have licenses.** Use one only when its license allows logos and changed outlines, and name the font and the license in the report.
- **No imitation.** Do not ask for the look of a named company's logo or of a named designer's work.
- **Nothing is overwritten.** A saved file whose name is taken is reported first. The project the name belongs to is only read, unless the user asks for the logo to be put there.

## Done when

- The number of variants equals the number asked for, and each has its own number, name and idea.
- Every one was read letter by letter at large size, in its final SVG.
- Every SVG holds flat shapes in one color, with no picture, live text, filter or stray color inside, and matches its drawing by the stated thresholds.
- In the gallery, saved variants are byte for byte the files the user picked. The copies handed over look the same as them.
- The page passed the checks in `references/gallery.md`, in a browser, after the last change.

A check that could not be run is named as not run.

## The report

Short, in the user's language:

1. The link or path, and which numbers are new.
2. Files saved for the user, by absolute path.
3. The two sentences on what the picks and the refused ones share, and what changed because of them.
4. Five to ten numbers worth opening first, grouped by idea.
5. The ones that weaken at small size, and any check that was not run. Say that similarity to existing marks was not checked, and that it should be before the final choice.
6. One question: which numbers to keep.

## Anti-patterns

- Effects varied and letters left alone.
- A joke, a mascot or a friendly wobble for a serious name.
- A second round that polishes what was refused.
- New numbers for old variants, so that one number means two things.
- A lettering praised from its brief, with the drawing unopened.
- A set filled up to the number with near-copies.
