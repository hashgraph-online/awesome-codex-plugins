---
name: product-copy-gate
description: Review product feature UX writing, copy quality, state accuracy, consent, clarity and localization before separately authorized implementation.
---
# Product copy quality gate

Scope this to the developer's requested product feature, screen or complete flow. Review and propose only. Never publish, change unrelated UI or behavior, fabricate claims or make a financial/legal judgment. Do not perform user outreach, analytics tracking or experimentation without separate authorization.

1. Product owner/manager and feature discovery: state audience, user job, problem evidence, non-goals, outcome, alternatives and acceptance. Distinguish evidence from assumptions; define baseline/metric, stop conditions and measurement window.
2. Product copy lead and content designer: set terminology and appropriate tone, prefer specific actionable labels over generic wording. Record copy, action, consequence and recovery per state. Align with underlying behavior and product design, not decoration.
3. Interaction copy specialists: cover action, loading, empty, error, success, uncertain result, confirmation and consent/pricing where applicable. Pending/unknown is neither success nor confirmed failure. If a write may have succeeded, verify state before suggesting retry. Preserve input and explain next steps; no unsupported times or fake progress.
4. Conversion and consent/pricing: truthful value, voluntary choice, cost, scope, optionality, renewal/cancellation where applicable, explicit confirmation for material consequences. No dark patterns, manufactured pressure, misleading claims, hidden cost or guarantees.
5. Accessibility/localization: plain language, meaningful labels, programmatically associated help/errors, announcements, keyboard, target locales, placeholder parity, semantic direction and layout. Use native technical IDs unchanged where needed. Never translate actual user content without authorization.
6. Capture sanitized or fictional evidence using the example schema and run `python3 scripts/check-review.py < example.json` in this skill folder if authorized. PASS means supplied checklist complete, not quality certification, translation verification, actual UX research or implementation approval. HOLD for known blockers, UNKNOWN for missing or invalid input. No model or network requests, external messages, publication or file writes. Stop at a recommendation and specific acceptance tests.
