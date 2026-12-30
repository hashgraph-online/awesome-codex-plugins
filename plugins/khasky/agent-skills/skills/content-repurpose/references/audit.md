# Audit - the checks before delivery, and the anti-patterns

Phase 9 detail. Read it when the three files are written, and again after every edit to a delivered file.

## 1. The checks

Read the creativity number first and apply its level's thresholds. Count first, read second. A finding names the file, the rule and the span, with a verdict of `FIX` or `REWRITE` (`references/fidelity.md`), and an anchor defect is fixed in `anchors.md` first.

Counted:

- **Claims and sources** - `claims.md` covers every assertive sentence of the three files, each with an evidence ID and the URL opened this run. No row reads `unsupported` or `over-stated`, and every URL in every file was opened and still says what the post says.
- **Files and frontmatter** - exactly three files named `1-short.md`, `2-regular.md`, `3-long.md` (a form with an empty group is not shipped), the keys in order, no forbidden key, `platforms` equal to the resolved groups, `creativity` identical on all three.
- **Ceilings** - each body measured the way its ceiling is defined: the short the way `x` counts with the link reserve when its `links` is not empty, the regular in characters with the footer included, the long in characters and per paragraph. A body over its ceiling is rewritten shorter, never cut at the tail.
- **Coverage** - the long form carries every module on the map, the regular carries the portable takeaways and the medium details that make the argument, the short carries the core proof point and the finding. A guide reduced to one path in the long form fails however accurate it is.
- **Anchors** - every anchor present in each form whose length can hold it, every number, unit, condition and named case identical to `anchors.md`, every block and command byte for byte.
- **Commands and blocks** - every fenced JSON, YAML or TOML block parses (checked with a parser the agent already has, nothing executed), every risky command named in `references/fidelity.md` section 7 carries its sentence in the long form, and no block, caption or sentence carries a credential-shaped value or other private material (internal hosts and IPs, account IDs, env values, user- or machine-revealing paths, client, colleague or internal-project names; `references/fidelity.md` section 7).
- **Rhythm and tells** - per file, on prose only, against the level's floor and tell count in `references/creativity.md`.
- **Repetition** - no sentence twice in a file, no closing shared between forms, no short or regular sentence that is a long-form sentence with a word or two moved.
- **Style** - ASCII punctuation, zero semicolons, no H1, no tag line, no footer in the short, the footer byte-identical in the other two with its hard breaks, the `***` line above it, every URL in a command inside a fence, no bare dotted token (`CLAUDE.md`, `api.example.com`) left outside a code span, emoji count per form against the draw, no run of more than five prose paragraphs in the long form without a heading, a block or a list between them.

Read:

- **Project promotion** - read the opening paragraph alone. Can a new reader name the project, the task and the benefit? Read the rest without the link. Can the reader explain how the project helps? Rewrite if either check fails or if the pitch recites features, sample figures or README observations. Check that every promised outcome follows from a documented behavior.
- **Fidelity** - every claim traces to an evidence line with its condition, quotations verbatim, peers locked, numbers and negations unchanged after any wording fix.
- **Each form alone** - read every form as the brief's `Audience`, without the others: no term it does not know goes undefined, no name differs from the glossary. Read the short: it carries the finding and the reason to care, and ends on a verdict. Read the regular alone: it makes the argument and names its proof. Read the long: it would satisfy someone who came for the source.
- **Why and when** - the long and regular forms say why, for which tasks, when to use the alternative, and the caveat.

## 2. Anti-patterns

Each one is a defect the checks above exist to catch, in the form it usually takes.

- Drafting before the six interview answers exist, or recovering any of them from an earlier run.
- Asking a question the user's own words already answered, or dropping an instruction they gave because no interview question covers it.
- Three ideas where the source carries one, or a supporting reason, a single advantage or a fact found outside the source offered as the lead.
- Rewriting from scratch a post the author already wrote at a form's length, instead of revising it.
- Writing the short or regular form first and padding it into the long, or cutting the long at the tail to make the regular. The long is written first and complete, and the others are written again from it.
- A regular or short sentence that is a long-form sentence with a word or two moved. Retell, do not trim.
- A form that fits one platform in its group and breaks another, because the body was measured against a friendlier limit than the group's lowest.
- A short post that relies on its link or its tags to make sense, or that ends mid-thought because it was cut to fit.
- A short body that fills the whole 280, so the publisher drops its link on exactly the platforms where the link was the point.
- A section, a short-form line or a title built on where the subject came from or whom it competes with, when the source is about the subject itself.
- A long form about a project that retells its announcement instead of describing what the repository contains.
- An H1, a tag line or publishing keys in a body. The title and the tags live in frontmatter, and the publisher places them.
- A footer in the short form, or a regular or long form without the footer the user chose.
- A fenced block or a table in the regular form, or a command carrying a URL where `linkedin` will rewrite it.
- A heading in the regular form that only makes sense with its `##`, such as a single symbol or a trailing colon.
- A long form padded toward its ceiling, or a regular post padded toward 2000 when the point was made at 1200.
- A generic docs page put in the short file's `links` when it is not what the post is about.
- Paraphrasing a number, a condition, a peer or a named case between forms, or re-voicing a command.
- A coined tagline the source never used stamped into all three forms, or the author's best line used as the closing of two.
- The run's own verification narrated as the author's act.
- Opening a form on a quotation, a paper or a vendor document when the source opened on the author's situation.
- Four facts joined into one sentence by commas.
- Long-short-long alternation written to pass a rhythm floor.
- A creativity level used as permission to invent an experience, a stake, a number or a contrarian line.
- A posts folder created beside the source file or in the invocation directory when the user named no path, or a run folder named from the source alone.
- Ending the run without the media question, or asking it before the three files exist.
- Editing a delivered file on request ("shorter", "change the tone") and handing it back unaudited, so the voice drifts toward the model's default after a few rounds.
