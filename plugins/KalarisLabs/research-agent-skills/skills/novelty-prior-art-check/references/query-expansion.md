# Query expansion worksheet

Read this before step 2. A novelty check fails most often because the search used the
author's own vocabulary. Prior work in another field rarely uses the same words.

## Fill in this table first (write it into the report)

| Slot | What to write | Example (idea: "predict protein thermostability with graph neural networks") |
|---|---|---|
| Core problem, 2-3 phrasings | The question, in plain words and in field jargon | protein thermostability; melting temperature prediction; protein stability change |
| Method, 2-3 phrasings | The technique and its common aliases | graph neural network; GNN; message passing network; geometric deep learning |
| Data / setting | Dataset, organism, population, material | ProTherm; FireProtDB; mesophilic vs thermophilic proteins |
| Claimed outcome | The result you would claim | improves Tm prediction; outperforms sequence models |
| Adjacent field 1 | Same problem studied elsewhere | enzyme engineering; directed evolution |
| Adjacent field 2 | Same method used on a sibling problem | GNN for protein-ligand binding; GNN for solubility |
| Older terms | Names used before the current fashion | "structure-based stability prediction"; "free energy change ddG" |
| Acronyms / spelling | US/UK spelling, acronyms, hyphenation | thermo-stability; ΔΔG; ddG |

## Build the query set (minimum 6 queries)

1. Problem phrasing A + method phrasing A
2. Problem phrasing B + method phrasing B
3. Problem phrasing A + data/setting
4. Method + claimed outcome
5. Adjacent field 1 + method
6. Older term + problem
7. (grants/trials) the problem in lay words, the way a funder abstract would put it
8. (patents) the device/composition/process, in claim language: "method of", "system for"

Keep each query 2-6 content words. Long natural-language sentences reduce recall in
keyword engines (NSF, CORDIS, arXiv) and do not help the relevance-ranked ones much.

## Snowballing (do after the first run)

For the 3 most-overlapping hits, look one hop out:
- references and citing papers via the paper-lookup skill (Semantic Scholar or OpenAlex citation endpoints);
- the "related works" of the OpenAlex record.
Add any new term you see to the table and run one more round. Stop when a round adds no
candidate with overlap score >= 2.
