# Finding the story in the results

The method manuscript-write follows from the inventory to the claim plan, and the formats `stories.py` checks. The
design and its sources: [docs/rm5-manuscript-write.md](../../../docs/rm5-manuscript-write.md).

## Why the story comes first

Results are usually dug until an idea appears; the paper is then argued around that idea, and the analyses it still
needs are run for it. A writer that skips the choice strings every result together in the order it was produced and
writes a paper that is correct and uninteresting. One central contribution, carried by the title, decides what goes
in, in what order, and what is left out (Mensh & Kording 2017, rule 1); the outline comes before the prose, and its
Results part lists the data still to collect (Whitesides 2004).

## Findings (`findings.yaml`)

One result per finding, in one sentence a reader could repeat, with its numbers traced:

```yaml
findings:
  - id: F1
    statement: Essential promoters drift less with age than matched CpGs in blood.
    numbers:
      - {value: "0.41", file: data/output/blood/gaps.csv, key: "gap_sd, essential"}
      - {value: "412", file: data/output/blood/sizes.csv, key: n}
    strength: effect 0.41 SD, n = 412, interval excludes zero
    about: blood, essential promoters
```

- Write findings from the inventory's files, never from memory or from a draft's sentences alone: `stories.py check`
  fails a number its file does not hold (as written, or rounded at the precision written; a percentage also matches
  its fraction).
- A null or a failed result is a finding too. Unfavourable numbers stay in the tables of whichever story is chosen.
- `strength` says how much the finding can carry: the effect, n, the interval, whether it replicated. It decides the
  weakest link.

## Stories (`stories.yaml`)

Two to four, each a different paper, not a different wording of one:

```yaml
stories:
  - id: S1
    title: Essential promoters are shielded from age-related methylation drift
    abt: Methylation drifts with age across the genome, but essential promoters drift less, so drift is constrained
      by function, not random.
    findings: [F1, F3, F4]
    left_out:
      - {finding: F2, where: supplement}
      - {finding: F5, where: another paper}
    matrix:
      - {claim: The shield holds in blood and cortex, evidence: [F1, F3], status: supported, section: Results 1}
      - {claim: The shield follows expression, evidence: [F4], status: partly, section: Results 2}
      - {claim: The shield is not a matching artefact, evidence: [], status: needs analysis, section: Results 3}
    todo:
      - analysis: Matched-null comparison with 1,000 permutations of the CpG sets
        for_claim: 3
        why: control
        if_negative: the shield is an artefact of matching; the story falls back to S2
        cost: one day on the cluster
    readers: epigenetic-clock researchers; ageing biologists
    venues: Aging Cell, Genome Biology
    weakest_link: Claim 2 rests on one tissue with expression measured in the same samples.
    selected_on: ""      # a held-out or test result this story was picked for, if any
```

- **Every finding is accounted for** in each story: used, or in `left_out` with where it goes (supplement, another
  paper, dropped). This is the test of "every experiment must carry an argumentative duty or leave the main line".
- **The matrix** is one row per claim the paper would make: the findings behind it and its status. `needs analysis`
  rows are the story's to-do; `partly` rows say what is missing in the claim's own words.
- **The to-do** is the analyses this story needs and the others may not: the comparison that makes its claim, the
  control or baseline a referee will ask for (manuscript-peer-review's seats name them), a replication, a mechanism.
  Each says what a negative result does to the story; a story whose central claim falls with one analysis says so in
  its weakest link.
- **Not chosen for its best number.** A story built around a held-out or test result picked after seeing it is post-hoc
  selection; `selected_on` names it and the claim plan says so.
- Make the candidates differ in what they argue (a mechanism paper, a resource paper, a method paper; one tissue in
  depth, or many in breadth), in their readers, or in which surprising result leads. Keep the authors' own framing
  as one candidate when their notes or a draft have one.

## The choice

Run `stories.py show` and put the table and the stories to the authors.

**Interview (the default).** Ask, one at a time, only what the authors know and the files do not:

1. Which result surprised you, or changed what you believed?
2. Who must read this paper, and what should they do differently after it?
3. What will you not claim, even if a reviewer would accept it?
4. Which of the listed analyses can you still run, and by when?
5. Is one of these the paper you meant to write, or a merge of two?

They choose, merge (write the merged story into `stories.yaml` and check it again) or reject all (write new candidates
from their answers). Their words go into `--why`.

**Automatic.** Score each candidate and choose the highest; record the scores and the reason in `--why`:

| Criterion | What counts |
|---|---|
| Support | supported claims over all claims; a central claim that is `needs analysis` costs most |
| Cost to finish | the to-do's size and cost; an analysis whose negative result sinks the story weighs double |
| Interest | a result that contradicts an expectation stated in the literature the inventory's notes cite, or a new resource |
| Coherence | each finding needed by the next; nothing left in that the ABT sentence does not need |
| Fit | the readers and venues the project's settings or notes name |

The choice is never final: `stories.yaml` keeps every candidate, so a later change of story starts from them.

## The claim plan (`CLAIMS.md`)

`stories.py choose ... --out CLAIMS.md` writes it: the chosen story, its claims with their findings, the analyses
still needed as a checklist, what is left out and where it goes, and the other stories with what each would need.
When an analysis is run, its result becomes a finding, the row's status moves, and the plan is written again.

## Sources

- Mensh, B., & Kording, K. (2017). Ten simple rules for structuring papers. *PLoS Computational Biology*, 13(9),
  e1005619. https://doi.org/10.1371/journal.pcbi.1005619
- Whitesides, G. M. (2004). Whitesides' group: writing a paper. *Advanced Materials*, 16(15), 1375–1377.
  https://doi.org/10.1002/adma.200400767
- Olson, R. (2015). *Houston, We Have a Narrative*. University of Chicago Press.
- The claims-evidence matrix: ARIS's paper-plan skill (github.com/wanshuiyin/Auto-claude-code-research-in-sleep); the
  locked outline and the three answers to an unsupported claim: DeepScientist's write skill (github.com/ResearAI/
  DeepScientist); number tracing: data-to-paper (Ifargan et al., arXiv:2404.17605); framings side by side:
  PaperBridge (arXiv:2507.14527).
