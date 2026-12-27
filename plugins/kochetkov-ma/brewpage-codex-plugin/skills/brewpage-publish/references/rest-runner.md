# REST runner

## Use direct REST through the bundled runner

Substitute `{runner}` with the installed runner path from the host entry, in double quotes. Execute each shown line as one command, without prefix, command chaining or generated shell source. Fill each single-quoted slot literally and replace every internal `'` with `'\''`; an empty slot is `''`. Keep the command under 8,000 characters and use a staged or local file for larger input.

```bash
bash {runner} probe '{path}'
```

`probe` reports the local type, absolute `PATH:`, and size or entry hints. For a large site near its limits, read the current limits.

```bash
bash {runner} limits
```

Choose `{type}` with its source from this list:

- `html-file --path`: `.html` or `.htm`, an HTML page
- `html --path`: `.md` or `.markdown`, a rendered Markdown page
- `file --path`: any other file
- `site-dir --path`: a built folder with an HTML entry
- `site-zip --path`: a prebuilt site archive
- `json --text` or `json --run`: inline JSON
- `html --text` or `html --run`: inline HTML or other text; a whole HTML document becomes an HTML page, anything else Markdown, which drops forms and scripts: Page data needs the whole document

The runner keeps source bytes: it uploads non-UTF-8 HTML or Markdown as a file and sends UTF-8 HTML with the API's `verbatim` option. `{ns}`: `public` lists the publication, any other name is link-only; none requested → random words such as `sip-desk-89`, nothing from the title, content or file name, since it can show in the address (1–32 lowercase letters, digits and hyphens). An explicit `''` password-file slot selects no password. A chosen password file must be an absolute path to an existing non-symlink regular file. Use the path only: the runner transfers the password through a private header file.

```bash
bash {runner} publish {type} --ns '{ns}' --ttl '{days}' --entry '{entry}' --delivery-mode '{delivery_mode}' --password-file '{password_file}' --path '{path}'
```

```bash
bash {runner} publish {type} --ns '{ns}' --ttl '{days}' --entry '' --delivery-mode '{delivery_mode}' --password-file '{password_file}' --text '{content}'
```

For long text or JSON, prefer an available file source where supported. Otherwise stage chunks split at existing line breaks, because they are joined with one newline. Start with an empty run ID, then reuse the returned `RUN:` value. If a chunk cannot preserve the source within the command limit, use a local file or return the artifact.

```bash
bash {runner} stage --run '{run_id}' --text '{chunk}'
```

```bash
bash {runner} publish {type} --ns '{ns}' --ttl '{days}' --entry '' --delivery-mode '{delivery_mode}' --password-file '{password_file}' --run '{run_id}'
```

```bash
bash {runner} cleanup --run '{run_id}'
```

For eligible HTML and sites, append `--state '{state}'`, one JSON object, when Page data was requested; `{}` enables private visitor entries by default. For a requested owned hostname, follow [custom domains](custom-domain.md). Use the returned reader link exactly, including a trailing slash if it has one, and relay notices about ineligible options or hosting changes. Handle receipts and credentials through [ownership](ownership.md).

### Check inputs for MCP

```bash
bash {runner} preflight {local_type} --path '{path}'
```

Use `file`, `site-dir` or `site-zip` for `{local_type}`. Append `--entry '{entry}'` for a requested site entry, and any actual `--password-file '{password_file}'` or `--owner-token-file '{owner_token_file}'` path so the check can exclude it. For preflight, publish and update, repeat `--exclude-file '{protected_file}'` with the absolute path of each other known protected file. `CHECKED_PATH:` names the private checked snapshot. For a directory, `MCP_FILES_PATH:` names the checked JSON file list when all its files can be represented as text. Use only the checked snapshot or this list with MCP. If the list is absent, select another authorized path before sending a write. After consumption or cancellation, run `cleanup --run '{run_id}'`.

### Choose proof or update a target

```bash
bash {runner} saved
```

`saved` prints date, kind and reader link of each publication in the workspace history, never a key: `html` is updated with `html` or `html-file`, `files` with `file`, `sites` with `site-dir` or `site-zip`. `SAVED: none` = no owner key saved. For a recovery JSON kept elsewhere append `--owner-token-file '{owner_token_file}'`: it names that publication.

An ordinary create reuses the selected saved owner when exactly one can be resolved. With several owners, append `--owner-target '{saved_publication_url}'` after the owner chooses an exact saved reader or API link. Append `--owner-token-file '{owner_token_file}'` for owner-supplied proof from an absolute owner-only file. The runner never copies that key into the workspace and prints `OWNER API:` instead: put this URL into the report, it is no secret and the target for later updates of a page the key file does not name. Use `--anonymous` for an explicitly fresh unsigned create. If the owner declines workspace history for a new key, use `--no-save --receipt-dir '{receipt_directory}'` after agreeing on the [protected file destination](ownership.md#prepare-for-a-new-anonymous-owner). Keep the token itself out of the command.

```bash
bash {runner} update {update_type} --target '{target}' --password-file '' --path '{path}'
```

Use the matching content type and the exact saved reader or official owner API URL. Append `--owner-token-file '{owner_token_file}'` for separate proof of the target; a recovery JSON also resolves its own reader link, so never open it. Use `--text` or `--run` in place of `--path` for supported inline or staged input. The empty password-file slot preserves the existing password. Omit `state` for a content-only edit. For sites, omit `--entry` to retain the existing entry from the authorized metadata; an unresolved or missing prior entry stops the replacement. The runner sends one owner-authorized PUT and keeps the selected identity. A missing or rejected update does not create a replacement.
