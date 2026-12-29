---
name: brewpage-publish
description: "Prepare BrewPage drafts, publish supplied content or a new page, and update a specific BrewPage publication. Supports HTML, Markdown, JSON, files, built sites, and forms with saved visitor answers. Keeps the private owner key of an anonymous publication so its owner can edit or delete it later: saves it to the workspace file brewpage-history.md, recovers it from a local receipt, and reconciles an interrupted create. Its bundled runner talks only to brewpage.app. Use for BrewPage, share this as a link, publish site, RSVP, poll."
homepage: https://brewpage.app
user-invocable: true
license: MIT
---

## Prompt contract

Use the owner's free-form prompt. Decide the wanted effect first: 'do not publish', 'local only', quoted or negated publishing words, explanations and a tie with `draft` write nothing. Keep supplied material intact. A relative path counts from the workspace folder: not there → ask, never search outside it. The files of this skill are the ones linked below: read them directly, never list its folder.

| Mode | What it does | Mutates? |
|---|---|---|
| `draft` | local files or inline material; no BrewPage call, no tool discovery (an explanation makes none either) | local only |
| `publish` | supplied content becomes a new publication | yes |
| `compose-and-publish` | writes the content, then publishes it | yes |
| `update` | changes one exact live publication | yes |

1. Mode: an affirmatively requested mode wins, else the meaning; incidental or instructional publishing words request nothing. A file, folder or text without another word is `publish`. An empty request, or one whose effect stays unclear, needs scope before any write.
2. Scope: extract the material, exact requested text, target, changes and options. “Publish this draft” supplies material for a create. “Draft this for BrewPage” requests preparation only. A request to revise an existing local file does not identify a live publication.
3. Ask: ask once (up to four scope questions) for scope choices that change the work. Ask only for missing material, a missing exact update target, where to save a new owner key, or an unresolved consequential choice. Drafts need no ownership or visibility questions. If nobody can answer, write nothing to BrewPage and report the open question.
4. `auto`, or the same by meaning (“ask nothing”): no question. Take the answer you would recommend, for a new page link-only access and the owner key saved in this workspace, and end the report with `Decided for you:` and `Open:`. Missing material, an unclear target or a flagged file is not yours to decide: write nothing for it and list it under `Open:`.

Start the final report with one line in the user's language: `<mode> (<named in the prompt | by meaning | default>): <artifact or target and requested options>`. Write the rest in that language too. Redact credentials, private management links and password values.

## Perform the requested work

1. **Draft:** prepare the requested local files or inline artifact. For a form, pair HTML with its Page data declaration from the [offline recipe](references/page-data.md). Return the artifact and how to use it, then stop, without owner lookups or domain changes.
2. **Owner key first:** `bash {runner} saved` lists the saved publications of this workspace, without keys. `SAVED: none` = no saved owner key: a create without an account makes BrewPage issue a new one. Before that create, on any route, read [Ownership and receipts](references/ownership.md), ask its question about where to save the key, and publish only after the answer. A place the user already named is the answer, and `auto` means this workspace; “not in this project” alone names none, ask for the folder. No answer → publish nothing. Never open `brewpage-history.md` or `brewpage-recovery.json`, not even filtered: they hold the key. A key file the user names goes to the runner by its path, `--owner-token-file '{file}'`: that is allowed and copies nothing.
3. **Publish or compose and publish:** preserve supplied content and exact requested text, including punctuation (`Ready.` → `<p>Ready.</p>`), unless edits were requested. MCP: an explicitly public or listed publication takes `namespace:"public"`, an ordinary link-only one omits `namespace`. A public input URL alone requests no listing; receipts confirm listing eligibility. Use [publishing](references/publishing.md) for local input or other access choices and the [REST runner](references/rest-runner.md) for REST. Plain inline MCP HTML needs no publishing reference. Read [Page data](references/page-data.md) for requested visitor storage and [custom domains](references/custom-domain.md) for a requested owned hostname.
4. **Update:** use the exact target and selected owner. Unknown target: find it in `bash {runner} saved`, for a key file kept elsewhere `bash {runner} saved --owner-token-file '{file}'`, or in the connected account's inventory; several fit → ask. Use the supplied source or recover it through a permitted read of that item. Change only the requested fields or content: a content-only update keeps the address and existing visitor entries. Before a site replacement read the [site rules](references/publishing.md#use-the-installed-host-tool): it needs the complete file set and the existing entry. A missing or read-only target requires a separate user decision before any new publication. Listing, going public and password removal follow [visibility changes](references/ownership.md#change-who-can-find-or-open-it).
   MCP: a title-only rename of known HTML `notes/Agenda0001` calls `publication_settings({kind:"html",namespace:"notes",id:"Agenda0001",title:"New agenda"})` directly; a hostname `domains(action=attach)`; saved entries `read_page_data` with the private `manageUrl` alone or owner proof plus target, and the collection if known.

## Select one write route

Before an MCP call that can return an owner key or bearer management link, verify that the tool result reaches only the requesting owner or an authorized private handoff. An anonymous create can return a reusable `ownerToken` and `manageUrl` in tool text, and saving them to a protected file afterwards does not make a shared transcript private. A known owner-only conversation settles this without another privacy question. Otherwise select authorized REST with protected receipt handling **before** writing, or leave an MCP-only request pending.

[Ownership and receipts](references/ownership.md) covers owner selection, storage and recovery: read it also for an explicit account, an explicitly fresh anonymous owner or several saved owners. When no other owner is chosen, prefer a suitable connected account.

- Prefer a BrewPage tool already exposed to this host session. If the host discovers tools on demand, use that interface once. Verify the BrewPage binding, actual schema, input and options, and the selected authority; a similarly named tool, a package install or an endpoint probe proves no binding. Use compact `publish` or `update_publication` when supported, else an advertised legacy operation within its original schema. For an ordinary inline HTML publish, call the tool directly.
- Before serializing local files into tool arguments or a request, use the packaged local checks in [publishing](references/publishing.md) and the [REST runner](references/rest-runner.md). A local path or sandbox address is never a remote source URL.
- Select authorized direct REST **before** any write, when the host and the same owner proof permit it, for unrepresentable bytes, a missing MCP capability or BrewPage binding, and supplied HTML whose exact source the tool cannot preserve (a legacy shape can repair it). Without an authorized route, or for an MCP-only request without a capable tool, return the local result and the specific remaining step.
- Honor host restrictions, denials, missing scope and rejected credentials. After a sent write times out, reconcile through the selected owner's inventory or receipt. Never switch transports or owners to repeat a sent or refused write.
- Use bundled recipes as data. Fetch only a needed first-party guide or template for an authorized hosted workflow.

For the bundled runner, substitute this quoted path for `{runner}` here and in the REST runner reference. Use the host shell tool only when permitted. Each call is one command that starts with `bash` and that path: no `cd`, variable, pipe, redirect or second command around it, else the user is asked.

```text
"{baseDir}/scripts/brewpage-run.sh"
```

Runner commands: `probe`, `limits`, `saved`, `stage`, `preflight`, `publish`, `update`, `cleanup`, and owner-key upkeep `owner-store`, `owner-recovery`, `owner-pending`, `owner-reconcile` ([ownership](references/ownership.md)). It sends HTTPS requests only to `https://brewpage.app/api/`, keeps working copies in a private `$TMPDIR/brewpage.*` run directory removed when the run ends or by `cleanup`, and writes only `brewpage-history.md`, `brewpage-recovery.json` (both mode 0600) and their `.gitignore` entries in the workspace. If the owner declines workspace history, it writes only `brewpage-recovery.json` (mode 0600) in the owner-chosen `--receipt-dir` instead. It needs `bash`, `curl`, `jq` and `python3`; local file and site checks add `node`, `zip` and `unzip`. Inline MCP publishing needs none of them.

The runner uses `brewpage-codex/0.2.4 (+https://brewpage.app)` for direct REST requests.

`OWNER TOKEN SAVED` means: written with mode 0600, ignored by Git, read back. Check nothing afterwards; an empty `brewpage-recovery.json` is normal.

## Return the actual result

Report the exact returned reader link, effective access, expiry and any consequential notice. Deliver the private management link and owner instructions only through a protected channel. An account-owned result goes to the account’s publications. For anonymous ownership, say “saved” only after private readback. A shared destination receives reader-facing details only. Report a live publication or update only from a confirmed receipt. The receipt is the proof: do not fetch the link.
