---
name: atat-extension
description: Write an AtAt extension in this repository — pick its extension points, scaffold it, implement it, build, smoke-test, install and open a pull request. Use when asked to write or create an AtAt extension, to add an action, hook, view or panel to an existing one, or to debug an extension that fails or gets paused inside AtAt.
---

# Writing an AtAt extension

AtAt collects context on a Mac — a text selection, a clipboard entry, a screen capture — turns
each piece into a **pill**, assembles the pills into a prompt, and sends it to whichever coding
agent the user already pays for. An extension taps that pipeline at one of its stations: it can
transform what is collected, put a button on a **surface**, contribute context to a request, or
read the answer afterwards.

The runtime is JavaScriptCore with zero capability by default. An extension is one manifest plus one
bundled JavaScript file that imports exactly one module, `@atat/api`. Everything it can do
beyond computing arrives in the `HostContext` it is handed, and the powerful parts of that
context are gated by **entitlements** the user confirms once, at install.

Before writing files or running repository commands, establish the extension workspace:

1. Verify this skill's current directory is inside a Git checkout using `git rev-parse --show-toplevel`; confirm the root contains `skills/atat-extension/SKILL.md`, `extensions/`, `scripts/`, and `pnpm-lock.yaml`. The installed skill directory or plugin cache is not a source checkout. Never develop in a plugin cache or installed skill directory.
2. If this is not the `atat-extensions` repository, do not run its `pnpm` commands in the current project or this Skill's install/cache directory. Check `~/work/atat-extensions` for an existing checkout and verify its repository root and required files.
3. If the checkout is missing, ask the user whether to clone `https://github.com/xinyao27/atat-extensions.git` into `~/work/atat-extensions`. Do not clone or install dependencies without consent. If the user chooses a different directory, get the user's approval for that location and verify that checkout's repository root before proceeding.
4. Run all setup, scaffold, build, validation, and smoke commands from the verified `atat-extensions` root. Keep the user's application project separate unless they explicitly request source changes there.

If AtAt is missing, this Skill can still guide authoring source. Install AtAt only when local installation or testing is needed and after asking the user; the `atat` Skill documents the separate app/CLI setup.

Read the request for what the *user* does and when, then name the smallest set of declarations
that serves it. Two questions decide almost everything: **when does this run** (an event the
host already has, or a button the user presses?) and **what does the user get back**.

| The request says | Declare |
|---|---|
| "when I copy X, clean it up / expand it / retitle it" | `clipboardIngest` hook |
| "when I take a screenshot, do X to it first" | `capture` hook |
| "every time I ask AtAt something, bring in X" | `contextAssembled` hook |
| "stop this from being sent, and tell me why" | `contextAssembled` hook returning `block.reason` |
| "after AtAt answers, record / send / count X" | `response` hook (fire and forget) |
| "while I type, let the inline suggestion know X" | `suggestionContext` hook |
| a button on selected text | action, `surfaces: ["selectionBar"]` |
| a button on a clipboard history entry | action, `surfaces: ["clipboardHistory"]` |
| a button on the finished capture | action, `surfaces: ["captureQuickAccess"]` |
| "…and put the result back where I was typing" | `after: "paste"` |
| "…and copy it" / "…just show it" | `after: "copy"` / `after: "show"` |
| "…and let me keep talking to the agent about it" | `after: "composer"` |
| "open <site> with whatever I selected" | action with a `url` template — no code at all |
| "click the button and give me an interface to work in" | action with `view: "<id>"` + a `views` entry — the host opens the component in a floating window |
| "let me browse or clean up what it saved" | a `views` entry + a `panel` object (one Settings tab per extension) |
| the user picks where files go | `folder` option, plus `defaultPath` so it works on install |
| "read what <other app> left on disk" | a `reads` declaration per app, and `files.roots` to find out whether it is installed |
| the user supplies an API key or token | `secret` option |
| "use AI to …" | `ctx.agent.ask` and the `agent` entitlement |
| "call <service>" | `ctx.fetch`, the `network` entitlement, and exact `networkHosts` |
| "open a URL" / "run my Shortcut" / "run this AppleScript" | the `automation` entitlement — `ctx.openUrl`, `ctx.runShortcut`, `ctx.runAppleScript` |
| "…and let me open what I just created" (an issue, a page) | `<Action.OpenInBrowser url>` in a view — http(s) only, no entitlement |
| "what does this word mean" | `define(text)` — the Mac's own dictionaries, offline, no entitlement |
| "translate it on this Mac" | `ctx.translate` and the `translation` entitlement — Apple's on-device translation |
| "look through what I copied / saved / captured" | `ctx.sources.query` and `get`, with `clipboardRead`, `favoritesRead` or `capturesRead` for each source it reads |
| "save it to my Favorites" | `ctx.favorites.add` — no entitlement |
| "use AI with my <skill>" | `ctx.agent.ask(prompt, { skill })` and the `agent` entitlement |
| "it drives <app>" (Bob, Things, …) | the action's `requiresApp` — the button greys out with the reason while the app is missing |
| remember a few kilobytes between runs | `ctx.storage` — no entitlement |
| keep the user's own documents | a `folder` option and `ctx.files` — no entitlement |

Zero entitlements is the default and the strong position: the local text tools (`counts`,
`format-json`, `text-case`…) declare none. Reach for one only when
the request cannot be served without it, and expect to justify it in review.

One constraint reshapes designs at this step rather than later: `networkHosts` is a list of
exact hostnames fixed in the manifest, with no wildcards, so an extension can call hosts that are
the same for everyone (an API's own domain, `127.0.0.1` for a service the user runs) and cannot
call a host each user configures for themselves — their own Jira site, their own server. When a
request implies one of those, say so and pick the design that works without it.

**Done when** you can list every declaration the manifest will carry — each hook, each action
with its surfaces and `after` route, each option with its default, each view — and point at the
words in the request that force each one.

## Step 2 — Scaffold

```sh
pnpm new <identifier>
```

The identifier is the directory name *and* the extension's id *and* the manifest's `identifier`
field: lowercase letters, digits and hyphens. Name it after what the user gets — `clean-links`,
`save-capture` — rather than after the mechanism.

**Done when** `pnpm validate <identifier>` passes on the untouched scaffold.

## Step 3 — Write the manifest

`extension.json` is what the user agrees to at install and what a reviewer reads first.
`scripts/validate.mjs` enforces every field rule and runs in CI — it is the authority on the
schema. What it cannot tell you:

- **`name` and `description` carry `en` and `zh-hans`.** Write each language natively instead of
  translating one into the other. The description is one plain sentence about what the user
  gets, in their words; a reviewer checks it against the code.
- **Every string a user sees reads like a person wrote it** — this covers the manifest, toasts,
  panel text and the README. Lead with what the user gets or should do and cut the mechanism
  (`Saved in your Keychain.`, not `Goes to your Keychain, never to a settings file.`). One
  short sentence; no clause chains ending in `so …`; no sentence opening with `It`. No
  implementation words in front of a user: hook, entitlement, manifest, runtime, host API.
  English in sentence case with contractions welcome, the register of macOS Settings.
  简体中文像系统设置的中文：短句、直说，引用用「」，避免「该/此/进行/相关」的公文腔，
  不为对齐英文硬塞从句。Read each string aloud as if it sat on an Apple settings screen;
  if it would not be there, rewrite it.
- **The extension works the moment it is installed.** Every option either has a `defaultValue` or
  leaves the extension gracefully doing nothing when it is empty. `folder` and `secret` take no
  `defaultValue`: a folder declares `defaultPath: "icloud"` (or `"documents"`, or `"shortcuts"`) and the host
  creates and grants that directory as part of the install confirmation, and a `secret` is the
  one thing a user must supply by hand.
- **Anything key-shaped is `type: "secret"`.** Secrets live in the Keychain, never appear in
  `ctx.options`, and are read by name through `ctx.secrets.get`.
- **Tell the user where the key comes from.** A bare "paste your token" is where people give up.
  Give every `secret` a `help: { url, title?, steps? }`: an `https` link straight to the page
  that creates the key, and two or three one-line steps (which permission to tick, what to copy).
- **Prefer a one-click sign-in when the host has one.** `oauth: { provider, scopes }` on a
  `secret` adds a Connect button; the host runs the whole sign-in and stores the token in the
  same Keychain account, so your code still reads `ctx.secrets.get`. The host owns the
  providers (today: `github`) and the scopes each allows — you choose among them, you cannot
  bring an endpoint. Keep `help` as well: it is the way for anyone who would rather paste a key.
  A service the host does not list stays `help` only.
- **`requirements` runs before any JavaScript.** `contentTypes`, `regex`, `sourceApps`,
  `excludedApps` and `optionEquals` are evaluated natively, so a filtered-out event costs
  nothing and a button appears only where it makes sense. Push every cheap precondition here.
  The regex lives in JSON, so its backslashes are doubled, and its capture groups reach the code
  as `regexMatches` — derive the same values from the text as well, so the code still holds when
  it is handed something the filter let through.
- **`entitlements` and `networkHosts` are a pair.** Exact lowercase hostnames, each one the code
  actually calls. Anything aspirational is a review finding.
- **Every selection-bar action names an `icon`.** The bar is icon-only; the tooltip shows the
  action's title and the extension's name, but the glyph is what the user reads first. Pick the
  Hugeicons Free glyph that names the action's effect — `caseUpper`, `braces`, `textNumber`,
  `noteAdd`, `languageCircle`, `translate`, `search`, `copy`… — from the names AtAt ships in
  `SelectionAction.Icon`, or name a Hugeicons asset the app bundles directly: a service's own
  mark (`github`, `notion01`, `apple-reminder`) or the glyph that says what the button does
  (`sticky-note01`, `note-edit`, `source-code`, `file-braces`). Meaning comes first: a tick
  says "done", not "add a reminder". A named case wins; anything the app does not ship falls
  back to the generic extension glyph. `pnpm validate` refuses a `selectionBar` action
  without one.
- **`requiresApp` names the app an action drives.** `{ name, bundleIdentifiers, website? }` on the
  action. With the app missing, AtAt greys the button and says "<name> isn't installed", the
  click says the same, and the extension's page links to the website. Without it the click would
  fail inside the script. `extensions/bob-translate/extension.json` is the example.
- **`reads` names another app's folders, and only ever reads them.** One declaration per app —
  `{ identifier, paths, title }` — where `paths` are `~/`-relative directories, `title` is the
  subject of the line the user reads at install ("What Claude Code remembers"), and a whole
  segment may be `*` so a declaration can name the memory folder inside every project without
  naming the conversations beside it. Narrow or it is refused: not `~`, not `~/Library`, and
  nothing in `~/.ssh`, `~/.gnupg`, `~/.aws` or `~/Library/Keychains`. What it buys is
  `files.read` and `files.list` inside those directories and nothing else — no write, no
  delete, no search — and `files.roots(identifier)` to learn which of them exist here. A
  folder option is the user handing over ground; this is the author pointing at somebody
  else's. No extension here declares one today, so read the `reads` contract in the AtAt
  repository's `content/docs/internal/features/extension-system.md` before you are the first.
- **`minimumAppVersion` is the oldest AtAt the extension runs on.** Bump it when you use a host API
  that arrived in a newer build — `runAppleScript`, `favorites.add` and `agent.ask`'s `skill`
  arrived in 0.10.0; `contextAssembled`'s `block` arrived in 1.3.0; the `suggestionContext`
  hook, `ctx.sources`, `ctx.translate` and their entitlements arrived in 2.0.0; `ctx.app.see` /
  `ctx.app.do`, `app.read` / `app.control`, `appScope`, `smartBar`, `automation`, and `triggers`
  arrived in 2.7.0 — so an older AtAt lists the extension with "needs @@ x.y or newer" instead of
  failing at the first call.
- **A hook's failure never holds a message.** The pipeline always moves on — there is no
  `onTimeout` field, and the host refuses a manifest that writes one. The only way a check
  stops a send is returning `block: { reason }` from `contextAssembled` itself, and the user
  is always offered a way past it.
- **Options are few or the design is wrong.** Each one answers a question a real user has ("I
  want it somewhere else", "I don't want to be recorded"). There is no grouping heading, because
  a list long enough to need grouping is the problem. `extensions/reminders` and
  `extensions/apple-notes` ship one each.
- **A choice option's values can carry the words the user reads.** A `values` entry is either
  a string — the value, shown as itself — or `{ value, title }` with a localizable title. Use
  the pair whenever the stored value is not what a person should read: `zh-Hans` stores a stable
  value while the menu says 简体中文, and the display follows the app's language.
- **An option that only matters for one choice waits for it.** `visibleWhen: { option, equals }`
  keeps the row off the page until that option holds the value — a service's key shown only
  while that service is picked. The value stays stored while its row is
  hidden, and the condition may name an option declared below it.
- **A row can open the System Settings pane it depends on.** `systemSettingsLink: { title, pane }`
  puts a button on the option's row — in a grouped service, in that service's detail — that
  opens the pane named by its bundle identifier, such as
  `com.apple.Localization-Settings.extension`. The host composes the URL, so the button can
  reach System Settings and nowhere else; reach for it when the missing switch is one only
  macOS can flip, such as the languages macOS translation needs.

**Done when** `pnpm validate <identifier>` passes and every declaration traces back to your
step 1 list.

## Step 4 — Implement `src/`

Implement the extension entrypoint under `src/` using the AtAt extension runtime APIs (`defineExtension`, context providers, actions, settings, and network/shell constraints).

Read `references/implement-src.md` in this skill directory for the full specification and examples before running this flow.

## Step 5 — Build and verify

```sh
pnpm build <identifier>
pnpm verify
```

`pnpm verify` is validation, type checking, a double build that must be byte-identical, and a
check that the bundle really exports what the manifest declares — the same gate CI runs.
`main.js` is generated from `src/`: it is gitignored, `pnpm verify` deletes it when it finishes,
and it is never edited by hand.

**Done when** `pnpm verify` prints `Verified <identifier>` and exits 0.

## Step 6 — Smoke-test the request's own scenario

```sh
pnpm smoke <identifier>
```

This runs every `extensions/<identifier>/smoke/*.json` against a fake host: an in-memory
`storage`, a temporary directory as the granted folder, canned `files.search` hits, canned
`fetch` and `agent.ask` replies, and the real entitlement gates, grant boundaries, item shape and
section limits. A scenario is one hook or action call plus the world it happens in:

```json
{
  "description": "a copied Jira link is labelled with its issue key",
  "call": {
    "hook": "clipboardIngest",
    "input": { "text": "https://example.atlassian.net/browse/ENG-4211" }
  },
  "expect": { "result": { "action": "keep" }, "contains": ["ENG-4211"] }
}
```

`"result": null` is how a scenario says the call returned nothing — a hook's `void` crosses the
bridge as JSON null. `node scripts/smoke.mjs` prints the whole schema: seeded files, a granted
folder as `{folder}`, canned search hits, canned HTTP and agent replies, and every `expect` key.

Two more shapes exist for code a user reaches through a panel rather than through a hook. A
`"reads"` block seeds another app's folders — one entry per `reads` identifier, each a
directory of files, a file optionally carrying its own `modifiedAt` — and they answer
`files.roots`, `files.list` and `files.read` exactly as the host does, refusing every write.
A `{ "routine": "name", "args": [ … ] }` call runs a function the bundle exports under
`routines` on its definition, handed the same context a hook gets: it is how a panel's own
work gets tested without a panel. `extensions/reminders/smoke/` holds worked scenarios for a view
action's own routines.

Write one scenario per declared hook and action, and make the first one the exact situation the
user described, with their input and their expected output.

**Done when** `pnpm smoke <identifier>` passes and the request's own scenario is among the ones
it ran.

## Step 7 — Install it locally and watch it run

```sh
pnpm build <identifier>
mkdir -p ~/Library/Application\ Support/AtAt/Extensions/<identifier>
cp extensions/<identifier>/extension.json \
   extensions/<identifier>/main.js \
   extensions/<identifier>/README.md \
   ~/Library/Application\ Support/AtAt/Extensions/<identifier>/
```

AtAt watches that directory and picks the extension up without a restart: copy the files again after
a rebuild and the change is live. That is the whole development loop.

Or skip the copy: **Settings → Extensions → Install…** takes the extension directory itself, and so
does dropping it onto that page.

What the user sees next, in AtAt: **Settings → Extensions** lists the extension under **Installed** —
name, the one-line description, an Enabled switch, Open — and the extension gets a page of its own
under Extensions in the sidebar, holding the manifest's options, any app it needs, Uninstall, and
its panel as the first segment when it declares one. The moment AtAt sees an extension that carries
code or an entitlement it raises the confirmation dialog, listing in plain language the hooks it
will run, the surfaces it appears on, the entitlements it wants, and any folder it will create.
Accepting the dialog is the grant — and an extension that later asks for more is asked again. If a
folder option has no `defaultPath`, the user chooses the directory on the extension's page before
anything can be written.

Watch what it does — and write `/usr/bin/log`, because plain `log` is a zsh builtin that exits
silently with no output:

```sh
/usr/bin/log stream --predicate 'subsystem == "com.atat.app" AND category BEGINSWITH "extension"' --info
```

Then trigger the scenario by hand: copy the link, select the text, take the capture.

When an extension misbehaves, the shape of the symptom names the cause:

- **The row says it was paused** — three consecutive hook failures. The log stream names the hook
  and the error; encode that input as a smoke scenario and it will throw there too.
- **The button never appears** — `requirements` did not match the content, or the action declares
  a different surface than the one being looked at.
- **An item never became a pill** — it carried both `text` and `filePaths`, or neither, or a path
  outside every grant.
- **Nothing is logged at all** — the extension is disabled, the manifest never declared that hook,
  or `log` resolved to the zsh builtin.

**Done when** the extension's own log line for the request's scenario appears in the stream, and
what the user sees in AtAt is what the request asked for.

## Step 8 — Listing metadata, README, and the review checklist

`listing.json` carries the directory listing: one `category` from the set
`scripts/validate.mjs` allows, 1–12 lowercase keywords, and `releaseNotes` in both languages
describing *this* version.
`README.md` says what the extension does and what it touches — an extension is a manifest, a bundle and
its documentation, and a package never asks a user to run a script.

Before opening the pull request, check `REVIEW_POLICY.md` against the change:

- [ ] `identifier`, `version` and `apiVersion` are right, and the version is one nobody published
- [ ] `entitlements`, `networkHosts`, hooks, action surfaces, option requirements and view
      declarations are exactly what the code uses
- [ ] the English and the Simplified Chinese descriptions are both accurate about the behaviour
- [ ] outbound data, destructive operations and any new dependency are visible in the diff and
      explained in the pull request
- [ ] `pnpm verify` and `pnpm smoke <identifier>` pass
- [ ] the commit carries source only — no `main.js`, no archive; a maintainer dispatches
      `.github/workflows/release.yml`, which packages every extension on `main` and publishes the extensions release

**Done when** every box is checked and `pnpm verify` is clean on the branch.

## Reference: which extension demonstrates what

Reference index mapping example extensions to patterns they demonstrate, plus common authoring gotchas.

Read `references/examples-and-gotchas.md` in this skill directory for the full specification and examples before running this flow.
