---
name: manuscript-argument-map
description: >-
  Map a paper's own argument as a graph: the claims of its title and Abstract at the root, the findings that carry
  them, and the evidence, citations, assumptions and the paper's own caveats under each, every node quoted from the
  paper. A script then reads the graph's structure only and flags root claims with no evidence beneath, support that
  is only cited, causal claims resting on observation, comparisons that measured one side, general claims from one
  system, one quantity given two values, evidence reported but never shown, unanswered caveats, circular support,
  and a graph too shallow or uneven for the paper's claims. The flags become the stage's findings (AM), and the
  dashboard draws the map. An optional stage: its flags go to the referee panel's adjudication, never to a seat. Use
  manuscript-peer-review for the referee panel and manuscript-integrity-check for claims and numbers.
---

# Argument map

Whether a paper's argument, drawn as a graph and read for its structure alone, shows what referees raise: a claim
whose only support is cited, a caveat the paper states and never answers, a comparison that measured one side, a
number given two values. It changes no manuscript. A flag is a question for the authors, never a verdict: the paper
may answer it in words the map did not catch.

It runs on request or as an optional stage of manuscript-peer-review (before adjudication) and of
manuscript-improve. Inside the referee panel the map and its flags stay out of every seat's workspace: the
coordinator reads them beside the referees' findings at adjudication, so the referees stay independent.

1. **Build the map.** Read [references/method.md](references/method.md) whole, then the paper, and write
   `argument.yaml` in the run's `manuscript-argument-map/` folder. Map what the paper offers, not what it should
   offer. When a fresh agent maps it (a seat through manuscript-other-models' `models.py run`), build its folder
   and brief with `uv run --script scripts/argmap.py workspace mapper --paper PAPER.md --into
   RUN/manuscript-argument-map/mapper` and run it with the `--expect argument.yaml` it prints: the brief asks for
   no check, so check what comes back yourself (step 2), and copy it into the run's folder. Its `paper:
   paper.md` may stay; `--paper` names the run's input.
2. **Check it** from this skill's folder:

   ```bash
   uv run --script scripts/argmap.py check RUN/manuscript-argument-map/argument.yaml --paper PAPER.md --md RUN/manuscript-argument-map/flags.md
   ```

   Exit 2 lists what makes the map not the paper's (a quote it lacks, an unknown node or link, a field outside its
   values, an id that is a code such as C12 rather than words): fix the map and run it again. Exit 0 lists the flags with the map's shape (each root claim's depth and
   evidence).
3. **Read the flags again, from the paper.** Most flags are noise; a second reading keeps the ones an author should
   see. Write the worksheet, then give it to a fresh agent (never the mapper) with the paper alone, no map:

   ```bash
   uv run --script scripts/argmap.py reading RUN/manuscript-argument-map/argument.yaml --paper PAPER.md --out RUN/manuscript-argument-map/reading.yaml
   ```

   `uv run --script scripts/argmap.py workspace reader --map RUN/manuscript-argument-map/argument.yaml --paper
   PAPER.md --into RUN/manuscript-argument-map/reader` builds the reader's folder instead (the paper, the worksheet
   and a brief, never the map) and prints the `models.py run` line; the filled `reading.yaml` comes back into that
   folder, and step 4 reads it from there.
   For each item the reader copies from the paper the precise claim at stake (`claim`), the passage that undermines
   it (`undermined_by`), any passage elsewhere that answers it (`answered`), and writes the change in one sentence
   (`change`; empty when the answer settles the point, so an answer beside a change is a partial one); all four stay empty when the flag names no real problem, and of two items on one problem at one place
   only one is filled.
4. **Write the findings** for the run:

   ```bash
   uv run --script scripts/argmap.py findings RUN/manuscript-argument-map/argument.yaml --paper PAPER.md --run RUN --reading RUN/manuscript-argument-map/reading.yaml
   ```

   An item becomes a finding only when its reading quotes the claim and what undermines it and names the change,
   which becomes its action. An item with an answer and no change is settled by the paper and is none; one with an
   answer and a change is answered in part, and its finding quotes that answer; every other flag stays on the graph (`graph_only`, with why), linked
   to no finding. A reading that misses an item or quotes words the paper lacks is refused.
   Each flag the reading keeps is one finding (`AM-1`, ...), quoting the paper's node, category Claims and evidence, stage
   writing, never a decision: major for a root claim with no evidence, a causal root claim resting on observation,
   a quantity given two values, parts that do not add up to their total and a headline item the Results never
   report; optional for a node tied to nothing; minor otherwise. Three or more flags of one kind under one root
   claim are one finding that lists every claim. It writes the stage report
   and `findings.json` through manuscript-dashboard's `stage_findings.py`, which refuses a quote the paper lacks
   before writing, and `argument-map.json` beside them, which the dashboard's Argument map tab draws.
5. **Draw it**, when wanted outside the dashboard: `uv run --script scripts/argmap.py graph
   RUN/manuscript-argument-map/argument.yaml --md graph.md` (a Mermaid diagram).
6. Report the flags in plain words, each with the paper's quotes.

At adjudication (manuscript-peer-review's, or manuscript-improve's) an AM finding is one more reader's point, never
a second copy of one: `collect.py` folds an AM finding that quotes the passage another stage's finding quotes into
that finding (its point added to the detail, the skill and source kept). One that makes another stage's point on
another passage goes into that finding with a `merge` in `merges.json`; one another stage dismissed with a reason
that holds is dismissed with that reason.
