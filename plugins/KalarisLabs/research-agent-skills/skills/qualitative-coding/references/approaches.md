# Approaches and the LLM first pass

Pick one approach before coding; it decides whether intercoder statistics make sense.

| Approach | Codebook | Agreement statistic? |
|---|---|---|
| Codebook / content-analysis style | Fixed, defined before coding, refined on a pilot | Yes: Krippendorff alpha or kappa, with a stated threshold |
| Reflexive thematic analysis | Evolves; researcher interpretation is the instrument | Usually no; use reflexive notes and a second reader for challenge, not a coefficient (the McDonald et al. paper discusses when IRR is appropriate; read it) |
| Grounded theory, narrative, discourse | Emergent | No; use memos and audit trail |

LLM-assisted first pass (only on transcripts that are de-identified and allowed to be processed by the tool the ethics approval names):

1. Give the model the codebook (code, definition, include, exclude, one example) and ONE transcript at a time.
2. Require output rows `code,file,quote` where `quote` is copied from the text. Never accept paraphrase.
3. Run `verify_quotes.py` on every output. Anything not verbatim is dropped or fixed by the analyst, never by the model.
4. The LLM counts as a coder only if you say so: for agreement, a human second coder codes a sample blind; the LLM is a third rater and
   reported as such.
5. Human decides every code assignment that goes into findings. Report that an LLM was used, the model name and version, the prompt, and the date.
6. Unit of analysis: decide it first (speaker turn, sentence, paragraph). Agreement is only meaningful on the same units.
