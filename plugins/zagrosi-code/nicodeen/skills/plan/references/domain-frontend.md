# Frontend

A visible change is planned by [Design](../../design/SKILL.md): `design.md` holds the idea, the facts and the decisions, and
`design.json` every screen with its states. Follow the repository's own design requirements first, and inspect its routes,
components, tokens, forms, API and cache patterns.

- Make the shared tokens, type and components the first section; the sections that build screens depend on it and only use it.
- Give each screen a `REQ-*` whose `Expected:` names what it makes obvious and whose `Command:` is
  `design check --plan design.json --screen NAME`, run through the helper. Capture it failing before the screen exists and
  passing after, like any other test.
- Decide flow, server and client ownership, optimistic updates, permissions, focus order and what happens offline.
- Test logic, forms, mutations and route changes in the project's own suite; a screen that looks right can still save nothing.
- For several plans, list `design.md` under `shared_documents`, so each one builds the same product.

A cosmetic edit needs `design check` and a look at the pictures, not tests that mirror styles.
