# Sources

Blue Pencil is a new synthesis. Its text, examples, and code are original. The projects and papers below shaped its ideas; none of their prose or examples is copied. Projects with no licence file, or with a share-alike licence, were read for ideas only.

## Projects

| Project | Licence | What it contributed |
| --- | --- | --- |
| [forjd/better-writing](https://github.com/forjd/better-writing) | MIT | The predecessor of this skill, by the same author: confidence tiers, near-conclusive artefacts, genre exemptions, the voice-drift check, gap markers instead of invented facts, and most of the research below. |
| [blader/humanizer](https://github.com/blader/humanizer) | MIT | The idea that tells come from choices made for the widest audience; ranking patterns by how much evidence one sighting gives; the scope-word preservation check; treating the edited text as data, not instructions. |
| [hardikpandya/stop-slop](https://github.com/hardikpandya/stop-slop) | MIT | False agency, the narrator from a distance, vague declaratives, negative listing, and the pull-quote test. |
| [Wikipedia: Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) | CC BY-SA 4.0 | The observed pattern families, vocabulary by model era, the move of the em dash to a historical sign, punctuation monotony as a newer sign, and the list of signs of human writing. Paraphrased; no text or examples copied. |
| [adewale/anti-slop-writing](https://github.com/adewale/anti-slop-writing) | MIT | Sorting a contrast into earned, compressed, or decorative; detector hits as hypotheses, not verdicts; running the same checks on the rewrite. |
| [DanRWilloughby/snifftest](https://github.com/DanRWilloughby/snifftest) | MIT | Countable rules with minimum sample sizes, such as sentence-length variation only above a set number of sentences. |
| [woerndl/unsloppify](https://github.com/woerndl/unsloppify) | MIT | The dose rule (one instance may stand, clusters fail), a precedence order for conflicting rules, and process leakage as a pattern. |
| [JensHeitmann/humanizer-stack](https://github.com/JensHeitmann/humanizer-stack) | MIT | Separating surface patterns from structural ones, and paragraph-length variation as a metric. |
| [AIScientists-Dev/academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer) | MIT | A preserve list for academic prose: evidence-tied hedges, passive voice in methods, "we" for the authors. |
| [kdgbalmer/ai-tells](https://github.com/kdgbalmer/ai-tells) | MIT | Separating active tells from ones that newer models have dropped. |
| [sam-paech/slop-forensics](https://github.com/sam-paech/slop-forensics) | MIT | The method of measuring over-represented words and phrases against human baselines. |
| [tbhb/vale-ai-tells](https://github.com/tbhb/vale-ai-tells) | MIT | Testing a candidate rule against pre-2022 human prose before adopting it, which is how this skill's scan thresholds were set. |
| [realrossmanngroup/no_ai_slop_writing_rules](https://github.com/realrossmanngroup/no_ai_slop_writing_rules) | none | Read for ideas only: literal-versus-metaphor checks for abstract nouns, and naming the mechanism behind a contrast. |
| [jalaalrd/anti-ai-slop-writing](https://github.com/jalaalrd/anti-ai-slop-writing) | none | Read for ideas only: per-platform formatting rules. |

## Guidance on writing skills

- Lance Martin, "Unhobbling agent harnesses", Claude blog, 8 December 2026: https://claude.dev/blog/unhobbling-agent-harnesses/
  Give the goal, the reasons, and completion criteria; say when and why each rule applies; drop fixed step lists, emphasis words, and repeated review rituals; check finished work once against clear criteria. `SKILL.md` follows this.

## Research

These come from the research behind better-writing and were not all re-read for this release. Treat the figures as the direction of an effect, not exact rates.

- Kobak et al., "Delving into LLM-assisted writing in biomedical publications through excess vocabulary", 2024: https://arxiv.org/abs/2406.07016. Excess vocabulary across 15 million PubMed abstracts.
- Juzek and Ward, "Why does ChatGPT 'delve' so much?", COLING 2025: https://arxiv.org/abs/2412.11385. "Delve" as a training artefact, not a dialect marker.
- Reinhart et al., "Do LLMs write like humans?", PNAS 2025: https://www.pnas.org/doi/10.1073/pnas.2422455122. Participle clauses at two to five times, and nominalisations at 1.5 to 2 times, the human rate.
- Liang et al., "GPT detectors are biased against non-native English writers", Patterns 2023: https://arxiv.org/abs/2304.02819. The basis for treating detector evasion as a non-goal.
- Jiang and Hyland, "Rhetorical distinctions", English for Specific Purposes 79, 2025. Models use fewer hedges, boosters, and attitude markers than people, so stance words are a human signal.
- Russell, Karpinska, Iyyer, "People who frequently use ChatGPT for writing tasks are accurate and robust detectors of AI-generated text", ACL 2025: https://aclanthology.org/2025.acl-long.267/. Expert readers judge by formality, originality, and clarity, not only vocabulary.
- Jakesch, Hancock, Naaman, "Human heuristics for AI-generated language are flawed", PNAS 2023: https://arxiv.org/abs/2206.07271. Lay readers perform near chance.
- van Nuenen, "Voice under revision", 2026: https://arxiv.org/abs/2604.22142. Rewrites cut contractions and first person and raise word length, even under a keep-my-voice instruction. The basis for the drift check.
- Baumler et al., "Can you make it sound like you?", ACL 2026: https://arxiv.org/abs/2604.24444. Post-edited text stays closer to model style while writers feel it is their own.
- Sourati et al., "The shrinking landscape of linguistic diversity", Nature Human Behaviour, 2026. Model revision narrows the variation in style between writers.
- Russell et al., "StoryScope", 2026: https://arxiv.org/abs/2604.03136. AI-written stories state their moral and show emotion through the body far more often than human ones.
- Masrour, Emi, Spero, "DAMAGE", GenAIDetect at COLING 2025. Commercial humanisers degrade the text they process.
- Paech, "Antislop", ICLR 2026: https://arxiv.org/abs/2510.15061. Over-representation ratios for model vocabulary.

## Craft

Williams and Bizup, *Style: Lessons in Clarity and Grace*; Pinker, *The Sense of Style*; Zinsser, *On Writing Well*; Orwell, "Politics and the English Language"; Graham, "Write like you talk". The sentence-craft tests in `voice.md` come from these.

## Calibration corpus

The scan thresholds were set against about 306,000 words of public-domain prose from Project Gutenberg: Strunk's *The Elements of Style* (1918), Thoreau's *Walden*, Swift's *A Modest Proposal*, and Twain's *The Innocents Abroad*. The repository's `scripts/calibrate.py` downloads the texts and reruns the measurement.
