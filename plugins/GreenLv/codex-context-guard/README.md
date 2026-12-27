# Context Guard

[![CI](https://github.com/GreenLv/codex-context-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/GreenLv/codex-context-guard/actions/workflows/ci.yml)
[![HOL Plugin Scanner](https://github.com/GreenLv/codex-context-guard/actions/workflows/hol-plugin-scanner.yml/badge.svg)](https://github.com/GreenLv/codex-context-guard/actions/workflows/hol-plugin-scanner.yml)
[![HOL Guard](https://img.shields.io/endpoint?url=https%3A%2F%2Fhol.org%2Fapi%2Fregistry%2Fbadges%2Fplugin%3Fslug%3Dgerui-lv%252Fcontext-guard%26metric%3Dtrust&label=HOL%20trust)](https://hol.org/registry/plugins/gerui-lv%2Fcontext-guard)
[![Release](https://img.shields.io/badge/release-latest-blue)](https://github.com/GreenLv/codex-context-guard/releases/latest)
[![License](https://img.shields.io/github/license/GreenLv/codex-context-guard)](LICENSE)

[简体中文](README.zh-CN.md) | [Introduction](https://greenlv.github.io/blogs/protecting-context-in-long-running-agent-tasks/) | [Changelog](CHANGELOG.md)

Context Guard is a local Codex plugin that keeps track of unfinished work across `/compact` and session resumes. Before Codex reports the whole task complete, it checks each open requirement against the evidence.

![Two requirements survive compaction. The code change is checked off and the test run is still open.](https://raw.githubusercontent.com/GreenLv/codex-context-guard/251b61bb8eb5fe04485cdda7c634ccaf28462011/docs/images/task-continuity.svg)

Say you ask Codex to fix `checkout.py` and run `test_checkout.py`. If the conversation is compacted just after the edit is verified, **the test run stays on the checklist**. Codex still needs the test result before it can report both tasks complete.

**[Install](#install-with-codex)** · **[Try it](#try-it)** · [Upgrade](docs/UPGRADE_0_19_2.md) · 0.19.2 [release notes](docs/releases/v0.19.2.md)

## Install with Codex

**Upgrading from 0.19.1?** Read the [upgrade guide](docs/UPGRADE_0_19_2.md). Prepare in a separate terminal and quit normally when it shows Ready. Compatible installations can also switch between turns.

You need Python 3.10 or newer and a Codex client that can load plugins and their automatic scripts (Hooks). Run `codex plugin list --json` first. If a Context Guard entry is already installed, check its version and enabled state in the [0.19.2 upgrade guide](docs/UPGRADE_0_19_2.md). The steps here are for a fresh installation.

1. Download `context-guard-0.19.2.zip` from the [release assets](https://github.com/GreenLv/codex-context-guard/releases/tag/v0.19.2). Compare its SHA-256 with the release asset digest (`shasum -a 256 FILE` on macOS, `sha256sum FILE` on Linux, or `Get-FileHash FILE -Algorithm SHA256` in PowerShell). Replace `FILE` with the ZIP path. If it matches, extract the ZIP into a directory you control and keep it as the marketplace source. The release ZIP includes the file list used for verification.
2. From that directory, run these commands one at a time. Continue only if the preceding command succeeds.

   ```shell
   codex plugin marketplace add .
   codex plugin add context-guard@codex-context-guard --json
   codex plugin list --json
   ```

3. Check that the list has one `context-guard@codex-context-guard` entry at `0.19.2`, installed and enabled, with the extracted directory as its marketplace source. Save the `installedPath` from the add response. To compare the installed files, replace the quoted example with that full path. On Windows, use `py -3` in place of `python3`.

   ```shell
   python3 scripts/artifact_identity.py --compare-to "/path/from/installedPath"
   ```

4. Start a fresh Codex CLI task with the same configuration directory. Open `/hooks` and check that the nine Context Guard Hooks come from `<installedPath>/hooks/hooks.json` before trusting them. If a source is missing or differs, stop and check the installation. Then try the plugin in the client you actually use. Desktop may need a restart to load the new entry.

If a new task cannot find Python or still loads the old version, see [compatibility](docs/COMPATIBILITY.md) and [the upgrade guide](docs/UPGRADE_0_19_2.md). For a repeat check, inspect the installed entry and compare the files again. Repeating `plugin add` can recreate cache files.

## Try it

In the input box of a fresh Codex task, send `$context-guard` to activate it.

To inspect the protected state, send each request below in the same Codex chat. No terminal is needed.

```text
context-guard status
context-guard diagnose
```

To check recovery without changing any files, send this request in a new task with Context Guard active.

> Read the README and list the prerequisites. Wait for my confirmation before drafting a setup checklist.

Once Codex lists the prerequisites, run `/compact`. Ask “What still needs my confirmation?” The checklist should still be pending. Codex should wait for your reply before drafting it.

For a longer example, follow the [Context Guard walkthrough on HOL](https://hol.org/blog/context-guard-codex-compaction-evidence-workflow).

## What it protects

| What you ask for | What Context Guard checks |
| --- | --- |
| Keep a decision or respect a constraint | Requirements, acceptance criteria, prohibitions and later corrections keep stable IDs within the task. Open items survive compaction and resume. |
| Change a file or image, or check a URL | The evidence must match the requested result. For an image edit, that can include inspecting the changed image. |
| Answer a question | A question closes as `answered` once the answer reaches you. If delivery is uncertain, it stays open. Any work you requested alongside it still needs evidence. |
| Wait for a download or a decision | Version 0.19.1 fixes a false warning for Chinese replies that promise a retest after a download. The turn can end while the retest stays open. |

If a result is ambiguous, its status stays `unknown`. If a request has no specific automatic check, Context Guard labels it `legacy_fallback` and uses a more general completion check. Damaged or unverifiable private records prevent completion verification.

The private checklist stores hashes and limited metadata for images and other attachments. It excludes image bytes, credentials and raw conversations. Exports require an explicit request and are redacted.

<details>
<summary>Show the status of both items in the opening example</summary>

```mermaid
flowchart TB
    accTitle: One task remains after compaction
    accDescr: The change to checkout.py is verified. The checkout tests still need to run when work resumes.
    resume(["After /compact · 1 item left"])
    edit("<b>✓　Edit verified</b><br/>checkout.py")
    test("<b>○　Tests pending</b><br/>test_checkout.py")
    resume --> edit
    resume -.-> test

    classDef summary fill:#18355B,stroke:#3F6DA8,stroke-width:1.5px,color:#FFFFFF,font-weight:600
    classDef complete fill:#E3F6EF,stroke:#43967F,stroke-width:1.5px,color:#105647
    classDef pending fill:#FFF3D9,stroke:#CB8A2B,stroke-width:1.5px,color:#7B470B
    class resume summary
    class edit complete
    class test pending
    linkStyle 0 stroke:#43967F,stroke-width:2px
    linkStyle 1 stroke:#CB8A2B,stroke-width:2px
```

</details>

## Who decides what

- **You** set the goal and authorize changes. Codex applies the conversation, repository rules and host permissions when it acts. Repository instructions and selected Skills can define a workflow but cannot grant permission.
- **Codex** manages execution and Codex Plan. When you adopt a project workflow, Context Guard can restore unfinished phases and a read-only reference to the plan.
- **Context Guard** checks completion. Tool results, file and image inspections, UI observations and public-page readbacks provide evidence. They grant no authority. Tools outside Hook coverage remain outside its view.

## Protection levels

Only you can opt into stricter checks. A Skill, repository or plugin can suggest a level.

| Level | When to use it | What changes |
| --- | --- | --- |
| **Standard** (default) | Everyday work | Restores open items, checks evidence and tracks answer delivery. Ordinary edits, commits, pushes and status questions need no extra approval from Context Guard. |
| **Strict** | You want explicit proof for the current work, such as a set of images | Adds mandatory evidence checks for that work. Git and release permissions stay the same. |
| **Release** | You explicitly adopt a release contract or declare `context-guard release` | Covered tags, registry publication or withdrawal, and GitHub Releases require a verified candidate, a readiness record and a single-use ticket for the exact action. You still authorize publication separately. |
| **Observe** | You are evaluating the checks | Records what would have been blocked without interrupting work. |

`context-guard off` stops enforcement and keeps recording prompt changes. If an integrity check or release ticket prevents an action, Codex receives a short reason.

## Everyday example: write a technical design document without losing decisions

Suppose the task is:

```text
Write docs/design/checkout-v2.md.

- Keep the approved API and data-flow decisions unchanged.
- Do not change the rollout date or add infrastructure commitments.
- Follow the RFC template.
- Give every recommendation a source link or a "to verify" label.
```

After `/compact`, Codex can recover the constraints alongside the file name. A Markdown check tells you whether the document is formatted correctly. To check the rollout date, compare it with the approved date. To check a recommendation, look for its source or the “to verify” label.

Context Guard can keep these checks open. You still judge whether the proposed design makes sense.

## What you may see in a guarded task

| ID | Meaning |
| --- | --- |
| `R001` | A requirement captured for this task. |
| `A003` | An acceptance item checked independently. |
| `E####` | A successful evidence record that may close a compatible item. |

These are task-local identifiers, not GitHub issues or global task numbers. They may appear in progress text but the private ledger is not printed in the final reply.

## When Context Guard asks Codex to continue

When an open requirement still lacks matching evidence and the reply claims the whole task is complete, Context Guard may ask Codex to continue with this standard redacted message:

```text
[Context Guard continuation] The task is not yet safely complete.
```

The message is normal when requested work is still open. If you did not expect it, ask Codex what remains. Send `context-guard status` to see the counts or `context-guard diagnose` to investigate.

By default the reminder gives a count, one reason and a next step. It can ask for a correction once per turn. Unresolved items carry over. Waiting for the user, an external result, or an explicitly deferred step ends the turn quietly and preserves the pending work. When there is a unique matching success record, Context Guard associates it automatically.

An old task is not guaranteed to keep its original Hook after an in-place upgrade. Follow [session storage and upgrades](docs/SESSION_STORAGE.md) before switching versions; if an old Hook path is missing, see [Versioning](docs/VERSIONING.md) for recovery guidance.

## User controls

| Command | Purpose |
| --- | --- |
| `$context-guard` or `context-guard on` | Activate recovery and completion gating. |
| `context-guard off` | Disable gating while preserving prompt journaling. |
| `context-guard standard\|strict\|release\|observe` | Select a protection level explicitly; `release` does not authorize a publication action. |
| `context-guard adopt <project-relative-json>` | Explicitly adopt one validated project execution contract. |
| `context-guard status` | Show protected-state counts without raw prompts. |
| `context-guard diagnose` | Show bounded diagnostics without raw prompts or replies. |
| `context-guard export <path>` | Write an explicit redacted handoff in the current project. |
| `context-guard rollover <directory>` | Validate prepared successor input and write a non-overwriting handoff plus hash manifest. |

Read [Successor Pack Input](skills/context-guard/references/successor-pack.md) before using `rollover`. It never creates or authorizes another task.

## Private data and retention

Context Guard stores its task records locally in the plugin data directory. It writes a redacted handoff only on request and preserves any file already at the destination. [Privacy](docs/PRIVACY.md) lists what redaction covers. Direct CLI commands use the active `CODEX_HOME` when no plugin data directory is supplied.

Since 0.17.2, ending a session can start automatic cleanup of Context Guard’s own session records. Codex chats and session history stay untouched. Eligible sessions that ended more than 30 days ago can move to recoverable quarantine. After at least seven days there, a later maintenance pass can permanently delete them. Your disabled policy, custom period, quarantine-only setting or durable opt-out takes precedence. A damaged policy never authorizes deletion. From the extracted release directory, `python3 scripts/context_guard.py cleanup --data-dir "/path/to/plugin-data"` previews what maintenance would do. Add `--policy show` to see the active policy and last automatic attempt. Scheduled maintenance is an additional opt-in.

Active, unfinished, resumable and old-format sessions stay protected. Cleanup also keeps directories whose identity it cannot verify. [Session storage and cleanup](docs/SESSION_STORAGE.md) explains the commands, how to restore a quarantined session, and why a scan may report unfinished work.

## Update and uninstall

Do not run `git pull` in an extracted release directory. Keep the old extracted directory, do not overwrite or repair a consumed cache, and extract the new published artifact into a separate directory. Follow the guide's compatibility and pause requirements; use the official marketplace operations to switch registration to the new directory.

Removal deletes the selected plugin's cache. Finish tasks that depend on it before removing the stable entry:

```shell
codex plugin remove context-guard@codex-context-guard
codex plugin marketplace remove codex-context-guard
```

The experimental `codex-context-guard-v016` entry left by 0.16.x keeps its own cache and its own removal commands; do not remove it while any task or cache still depends on it.

Private runtime data is separate; this procedure does not migrate or delete it.

## Documentation

- [Upgrade to 0.19.2](docs/UPGRADE_0_19_2.md)
- [Session storage and cleanup](docs/SESSION_STORAGE.md)
- [Documentation map](docs/README.md)
- [Changelog](CHANGELOG.md)

## Validation

See [Contributing](CONTRIBUTING.md) for commands and [Local acceptance](docs/LOCAL_ACCEPTANCE.md) for the platforms and versions tested. CI covers Ubuntu, macOS and Windows across Python 3.10–3.14. The acceptance record reports installed Hook behavior separately.

## Explicit non-goals

- Context Guard checks only results it can verify deterministically. It cannot establish that arbitrary text or images are correct, and it does not replace tests or human review.
- It provides no security sandbox, transcript backup, cloud sync or agent scheduling. Codex continues to own Plan, Goal and execution.
- It grants no permissions. Publication still needs release-readiness checks, user and host authorization, and public readback.

Its recovery and completion contract does not depend on a model or agent host providing its own context protection. The [architecture](docs/ARCHITECTURE.md) explains the protocol and Codex adapter.

Only the user who started the root task can adopt project workflow and plan references with `context-guard adopt <project-relative-json>`. Adoption leaves Codex Plan unchanged and grants no authority. Installing a Skill or mentioning a plan does not adopt it. Release controls require explicit selection, as described above.

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md). Report sensitive issues through GitHub Private Vulnerability Reporting as described in [SECURITY.md](SECURITY.md).

Licensed under the [Apache License 2.0](LICENSE).
