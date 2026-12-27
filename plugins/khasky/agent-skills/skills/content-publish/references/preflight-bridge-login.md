# Preflight: the bridge and the logins

Phases 1 and 3 of the run. Read it before Phase 1, before the first browser call.

## The bridge (Phase 1)

The Playwright MCP `--extension` bridge to the user's own browser is required — that is where the logged-in sessions live. Extension mode attaches to Chrome or Edge; nothing else. List tabs first and read what you get:

- A lone `about:blank` is inconclusive. Check `page.context().browser()?.version()` in the selected bridge. The value `Extension-Bridge` confirms extension transport even with a blank tab. Verify the engine and a visible signed-in identity before proceeding. If attachment cannot be verified, stop and reconnect. Extension missing entirely → point the user at the [official extension](https://chromewebstore.google.com/detail/playwright-extension/mmlmfjhmonkocbjadbfplnigmagldckm), then repeat preflight.
- A lone `connect.html` (the bridge's own relay page) → the bridge is attached and the user simply has no other tab open. This is normal. Never touch that tab; open one working tab beside it.
- The browser tools are listed but the session says the MCP server needs authentication → the bridge is configured and not connected. That is the token case, not a missing bridge and not a reason to look for another way to reach the platforms.

Run the target gate before anything else, and get a yes. A user may keep one browser for daily work and another holding the accounts this run posts to, each paired to its own Playwright MCP server with its own extension token — and the two are indistinguishable from a tab list. The full procedure is in `references/browser-interaction.md`: ask which bridge when the session exposes more than one, probe the engine and the signed-in identity, then state the browser and the profile and wait for confirmation. Naming it later in the run plan is not enough; by then the preflights have already run in whatever browser answered. Wrong browser, or no bridge at all → ask for that browser's `PLAYWRIGHT_MCP_EXTENSION_TOKEN`, shown on the extension's status page opened in it, put it in the MCP server entry for that browser, restart, and re-run the gate — the procedure and the status-page URL are in `references/browser-interaction.md`. Continuing in whatever browser happens to be attached is the one thing that is not allowed.

## The artifact folder

Make the run's artifact folder before the first browser call and keep its absolute path for the whole run: every screenshot, every generated helper script and every `filename` a browser tool writes to goes there. Where it lives is decided by the bridge, not by preference — these tools read and write only inside their allowed roots, and a `filename` under the session scratchpad in `%TEMP%` is refused outright with `File access denied ... outside allowed roots`, which blocks generated scripts from loading at all. So try the runtime's own scratch or temp area first (a session scratchpad, a path under the agent's home such as `~/.claude/`, or `TMPDIR`) with one cheap write, and where that is refused, use a gitignored folder inside the working directory instead — `.playwright-mcp/`, which the server creates there anyway, is the obvious one. State the path once, write every path absolute (a relative one resolves against the invocation directory), and remove what the run made there in Phase 9 (`references/browser-interaction.md`). The `publish-state/` folder beside the posts is the deliberate exception: it is the run's record and it belongs with the campaign.

## Login per platform (Phase 3)

Any platform not logged in, or not yet rendered (a SPA that has not hydrated: re-check it in a fresh tab before classifying), → present the list and offer the two honest options: wait (the user logs in manually in their browser — never in this skill's tool calls — then re-check) or skip those platforms and continue with the rest. Record the choice; skipped platforms appear in the final report as skipped, not silently absent.

Bio-link check — for platforms whose posts rely on a bio CTA ("link in bio" — typically `instagram`, `tiktok`; authoritative source: the manifest's Profile prerequisites section, falling back to the posts' frontmatter `links` when there is no manifest): open the user's own profile read-only and verify the bio actually contains the required URL. Missing → offer, in this order: the user sets it themselves (wait, then re-check) · this skill sets it — the ONE profile field it may ever edit, only after an explicit per-URL confirmation, done once before the first affected post and recorded in the ledger · continue anyway (the CTA will point at nothing — say so plainly) · skip the platform. A bio that points at a link aggregator (linktree-style) is never modified — that goes to the user.

## Anti-patterns

- Starting on whichever bridge answered first, or carrying on in the wrong browser instead of asking for the intended profile's extension token and restarting.
- Writing a screenshot, a helper script or an evaluate dump into the folder the run was invoked from, on the theory that a cleanup pass at the end will collect them.
