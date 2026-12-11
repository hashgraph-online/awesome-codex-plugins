# Fictional originals and fusions

Create a new ID/type `custom` or `fusion` and label it fictional in its profile. Specify each selected trait, its source echo/version and claim IDs (or user invention), scope and limitations. Do not use percentages of whole personalities. Record conflict priority or context rules explicitly, e.g. one principle governs competition and another governs negotiation. A hypothetical change to a public figure's supported belief belongs here, with a distinct name and folder.

Composition is not new evidence about any source person. Never modify source files while building a fusion. Record source versions; future updates do not silently change the fusion. Its advice is fictional synthesis, not a joint endorsement. Session preferences remain separate even for fictional echoes.

Write `.internal/composition.md` in the new schema-2 echo folder, even if the manifest also contains composition fields. Use [the composition template](../templates/composition.md) to record selected traits, source versions/claims or user invention, context boundaries, and conflict rules. Keep it available on inspection; link it from a relevant primary summary only when useful. Legacy schema-1 profiles retain root composition.md until migration. Run `scripts/validate_library.py <new-person-folder>` before reporting creation complete; structural validation does not certify the evidence or synthesis.

Review and finalize the validated custom/fusion candidate through `scripts/drafts.py`, which delegates publication to library.py only after explicit completion, as for every echo type. Keep user-invented traits explicitly fictional and selected source traits pinned by version. A fusion occupies one active slot. Never modify source echoes as a side effect of creating, updating or deleting the fusion.

## Describing a custom echo

"Create an echo" followed by a description (rather than a person's name) starts a custom draft: "/echo create a retired coach from Lisbon who tells hard truths kindly". The user can keep writing across as many messages as they like. While the draft is open, treat each new message as more description, not as conversation, and acknowledge it in one short line ("Added." or a one-line restatement of what changed). Do not show the whole profile back each time. The first reply to a new description is at most two short lines: what you understood, plus the name question if needed. If the description asks for something the echo will not do (for example giving harmful advice in character), say so once, in one sentence. Do not list suggested extra traits or restate earlier promises.

Save only the traits the user actually stated. If the user describes how the character works (a coach's methods, a reviewer's standards), record them as working principles in philosophy.md so the echo can be put to work. If you think something would help (a language mix, a catchphrase, a backstory), offer it as a suggestion; never add it silently.

If the user has not given a name, ask once, briefly, in your first reply: "What should we call them?" Keep accepting description while waiting; never block on it. If they never name it, propose a short name and let them change it.

Do not save or start the echo when the user pauses. Save and start only when they say "Talk to [name]" (or "save", which saves without starting). "Talk to [name]" with an open draft of that name finishes the draft and opens with the echo's greeting.

Use the same multi-turn drafting workflow for custom/fusion creation and updates. Accumulate wants/dislikes and selected traits across messages; fictional authorship can directly define a custom trait, but cannot be presented as evidence about a real source person. Publish only after clear completion, then activate only if requested.
