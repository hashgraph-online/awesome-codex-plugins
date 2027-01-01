# Ownership and receipts

## Select the owner before the write

- Reuse the owner already chosen for this BrewPage origin, workspace and target. OAuth tokens, browser sessions and code exchange stay in the MCP client. REST fits only when it supports the selected owner proof or the requested unsigned operation.
- Explicit account intent needs a compatible MCP connection and `requireAccount: true`. Present the host's Connect instructions or first-party consent when offered. An unavailable, unapproved or cancelled connection leaves the operation pending. Never replay or claim a finished anonymous publication during connection.
- An explicit new anonymous owner needs a route with neither bearer nor a saved or selected owner token. Setting `requireAccount` to false does not select that route.
- Otherwise reuse the workspace's one selected protected anonymous owner when the route supports it. If legacy history has several owners, ask once using nonsecret labels and use the chosen record. Keep legacy rows and previous publications.
- Use proof only at the matching first-party API origin. An owner token can create more publications and manage those it owns, a private management link reaches its own item, and an ordinary reader link only reads.
- Keep verified legacy owner proof even when its reader is a first-party subdomain and its update endpoint is unavailable. Resolve unproven or ambiguous history before writing. A custom reader address alone does not establish a first-party owner API endpoint.
- For a targeted edit, use the exact `kind`, `namespace` and `id` from a private receipt or authorized inventory, or the recorded owner API endpoint. Pass a full management URL privately, only to a tool that accepts it for this target. Never open it through a web reader, reconstruct it from a public link, or try alternate owners after a denied request. If proof is unavailable, request the original private receipt or equivalent owner authorization.

## Prepare for a new anonymous owner

A new key may be issued only once, so arrange its storage before the create, in the runner's protected store or a private delivery channel. This does not replace the owner-only tool-result check of the skill entry.

Use an existing authorized storage preference. Otherwise offer to save the key, in an owner-only interaction, naming the origin, this workspace, the actual vault or resolved private file, who can read it, and what the token can do: “Save the new brewpage.app owner key for this workspace in `<resolved protected destination>`? Only `<authorized reader>` can read it. It lets you manage this owner's publications and publish more under the same owner.”

The Claude plugin and generic POSIX stores use the workspace's `.claude/brewpage-history.md` and the fallback receipt `.claude/brewpage-recovery.json`. OpenClaw uses the working directory's `brewpage-history.md` and sibling `brewpage-recovery.json`. These are owner-only regular files with mode `0600`, ignored by Git before the write. Whether a key is saved, `bash {runner} saved` tells: the runner creates these files before its first request, so an existing file proves nothing. Never open or print them. Use the host's actual destination and access rules.

If workspace history is declined, ask for a folder for the protected receipt file before the create. The REST runner takes `--no-save --receipt-dir '{receipt_directory}'` and writes `brewpage-recovery.json` with mode `0600`. The directory must already exist, be owner-only with mode `0700`, and lie outside the workspace and any Git repository. The runner checks all this before it sends anything: pass the folder on as it was given and do not inspect or create it yourself. Offer only these two places, never a publication without a saved key: the runner refuses it.

Keep credential paths, raw token values, password values, and management URLs out of shared tool transcripts, content and logs. Pass supplied proof only through a host-supported protected field or private file.

For an MCP receipt, use the authorized host vault or import the new owner key into the runner's workspace store. Import only when the host can put the actual key in an owner-only `0600` file without exposing it to shared output or shell arguments. Use the installed `{runner}` and single-quoted slots from the [REST runner](rest-runner.md), with the exact reader link and the official owner endpoint from the verified receipt.

```bash
bash {runner} owner-store --target '{owner_api_url}' --reader '{reader_url}' --owner-token-file '{owner_token_file}'
```

It stores and reads back the local key without contacting BrewPage. A linked account or foreign deduplication winner supplies no new anonymous proof to import.

`--owner-token-file` also accepts an owner-only runner recovery JSON. Keep its exact proof, origin, target and reader identity together; `owner-store` verifies target and reader. Only the exact validated protected local fallback can implicitly reconcile its operation. An external proof import leaves a pending operation unchanged: close that with `owner-reconcile` ([reconcile](reconcile.md)) and an independently verified finding.

After a confirmed write whose history save failed, read the owner API target and reader link from the fixed protected workspace receipt, through a verified owner-only channel.

```bash
bash {runner} owner-recovery --private-output
```

An unresolved fallback blocks another saved write. Restore protected history storage, then run `owner-store` with that target, that reader link and the actual fallback path as `--owner-token-file`. The runner consumes the workspace fallback after verified history readback. A receipt outside the workspace stays there: supply it as `--owner-token-file` on a later create or update. The runner never copies that key into the workspace; `owner-store` does, only when the owner asks for it.

## Reconcile an uncertain create

A create whose answer was lost stays pending and blocks the next one. Never send it again: follow [reconcile](reconcile.md). With `--no-save` or `--owner-token-file` nothing is recorded and nothing blocks: still do not send it again, tell the owner that a page without a known link may exist.

## Render the actual result

1. On a confirmed create or update, say what was done and give the exact reader `link`, the effective access, any applied Page data or domain result, and relevant notices, whatever happened to the credential storage. Read the actual listing and access information, including the runner's `VISIBILITY:` line, before calling it listed or password-protected. Say that anyone with the link can open an unlisted page without a password. An unrelated success does not resolve an unknown outcome.
2. In a private receipt, provide the actual `manageUrl` if authorized to display it, labelled private, and explain that it manages this publication. For signed ownership, say it is in the verified account's publications and give the returned private account management link when present; it requires no anonymous key save.
3. When newly issued anonymous proof was saved, name the protected destination in the private receipt. For verified reuse, say the existing owner key was used, keep its value private and skip a new save prompt. A missing `ownerToken` on an update or a deduplicated response does not erase existing proof.
4. If a create succeeded while history was declined or could not be saved, say both facts and keep the publication link. Confirm protected recovery when the runner reports `OWNER RECOVERY SAVED`: that JSON file retains the owner proof, private management link and exact publication identity, and serves recovery. The runner keeps them out of stdout even with `--private-output`. When a foreign deduplication winner lacks owner reach, provide the reader link and say management access was unavailable.

## Change who can find or open it

Listing an eligible hidden public publication, making a private publication public, and removing a password are separate owner decisions, each only on an explicit request. The bundled runner has no command for them, and a hand-made request would put the key into the transcript: without another route change nothing, say so and leave the step to the owner.

To make a private publication public, use MCP `publication_settings` with `action: "make_public"` (Claude and Meta clients need a connected account), or REST `POST /api/{html|sites|files|json|kv}/{ns}/{id}/public` with owner proof if the host has its own protected way to send it. The same publication moves to a new public address, so return its new `link` and, privately, `manageUrl`. The old private link redirects there for 30 days. Visitor entries move with it, as does a custom domain while its profile still holds the publication.
