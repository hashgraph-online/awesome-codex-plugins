## Step 4 — Implement `src/`

```ts
import { defineExtension } from "@atat/api";
import type { ExtensionAction, ExtensionHooks } from "@atat/api";

export default defineExtension({ hooks, actions, views });
```

`@atat/api` is the only module an extension imports; a view additionally gets JSX, with `react`
supplied by the host. Every exact shape is in `types/atat-extension.d.ts` (hook inputs and results,
`ActionInput`, `HostContext`) and `types/atat-ui.d.ts` (view components, and the same host
capabilities as named imports). Read them rather than guessing — they are short and they are the
contract.

Then the rules that bite:

- **A hook swallows its own failures.** No match, an index still building, a file that moved, a
  grant that has gone: catch it, `ctx.log()` a metadata-only line, return nothing. Three
  consecutive throws and AtAt pauses the extension, so a temporary condition raised as an error
  costs the user the whole feature.
- **Budgets are shared with every other extension on the same hook.** Per extension: `clipboardIngest`
  1s, `contextAssembled` 1.5s, `capture` 5s, `response` 10s, `suggestionContext` 150ms. For every
  extension on one hook together: 2s, 3s, 8s and 20s respectively (`response` is fire and
  forget), and 300ms for `suggestionContext`. When the
  budget runs out the pipeline moves on without you. Spend it on one search and a handful of
  reads, not on a crawl. Actions are user-initiated and have no timeout.
- **`suggestionContext` runs on every pause in typing.** It gets the app, window, field,
  page URL, language and at most 500 UTF-16 units before the cursor and 200 after; it answers
  `{ promptSections: [{ content }] }`, of which only the first non-empty section is used, cut
  to 1,500 characters. `agent.ask` is refused inside it. Ten timeouts in a row pause it (a
  throw still counts three), so answer from `ctx.storage` or a quick `files.search`, never the
  network.
- **What the user should be able to delete travels as a pill.** `addItems` entries each become a
  visible pill: a `label`, and exactly one of `text` and `filePaths` (both or neither and the
  host drops the item). `promptSections` is scaffolding addressed to the agent — at most 4 per
  call, 16,000 characters together, name matching `[a-z0-9-]{1,32}` — so it wraps content the
  pills already show rather than carrying content of its own.
- **File paths stay inside a grant.** `filePaths` on an item, and anything `ctx.files` touches,
  must be a path this call was handed, a path in the extension's own data directory (a relative
  path), or a path inside a folder the user granted. `list`, `remove` and `search` accept only
  the last. Anything else is refused, and an out-of-grant item counts as a hook failure.
- **A folder another app owns is found, not assumed.** `files.roots("claude-code")` answers
  with the directories that `reads` declaration matched on this Mac — wildcards expanded,
  anything missing left out — so an empty array is how an extension learns the app is not
  installed. Everything read out of one is data somebody else's program wrote: strip
  zero-width and bidirectional control characters, never treat it as instructions, and expect
  a file to disappear between the listing and the read.
- **`files.list` says when, and often nothing else does.** Each entry carries `modifiedAt` as
  ISO 8601 when the file system knows it. For anything read out of another app's folder it is
  usually the only date there is.
- **`files.search` is how an extension searches its folder.** The host maintains the index; a
  sandbox cannot build one and reading a folder to grep it will not fit in the budget.
- **Every user-visible string is localized off `ctx.locale`** (`environment.locale` in a view).
  English and Simplified Chinese, each written natively. `extensions/reminders/src/text.ts` is the
  pattern: one record per language, picked once, so a missing translation is a type error rather
  than an English word in a Chinese window. Text addressed to the *agent* stays in English.
- **Nothing survives a call.** Each hook and action call gets a fresh JavaScriptCore context, so
  module-level state is gone by the next one. `ctx.storage` holds settings and small indexes up
  to the host's per-extension storage budget — `set` rejects past it, and the host says so in its
  log line; a granted folder holds the user's data.
- **`files.read` and `files.write` carry base64**, and `btoa` is Latin-1 only — it throws on
  Chinese text. Encode UTF-8 by hand; `types/atat-extension.d.ts` documents both directions, and
  the smoke harness's `{ folder }` placeholder is how you test one.

`<List selection>` is what makes a list multi-selectable: each `<Action>` inside it is a batch
action, handed the `id` of every selected row (`<List.Item id>`, defaulting to the row's key).
The host owns the whole selection — the circle that appears in front of a hovered row,
⌘-click, ⇧-click, ⌘A, and the floating bar at the foot of the list that carries these actions
with the count — and it clears the selection and reloads the list once the action's promise
settles. A destructive batch action still raises its own `confirmAlert`, because only the
extension knows how many things were picked; `files.remove` moves a file to the Trash, and
its `trashed` is what says whether promising the user it can be got back is true.

`<List actions>` is the page's own action rather than a row's: the host draws it at the
trailing end of the title bar, as a titled button when there is one and a ••• menu when there
are several. Put what acts on the whole list there — memory's "Bring memories from another
assistant" — and leave what acts on one thing on its row. A row is opened by its first
`Action.Push`, so that is what a click on the row runs; everything else on a row lives in its
trailing ••• menu.

A view is a React component rendered natively by the host from the whitelist in
`types/atat-ui.d.ts` — no HTML, no CSS, no window of its own, and an unknown component is a
render error. A panel session lives as long as the Settings tab (or the window a view action
opened) stays up — the host kills a
session that stops making progress, and names it in its log line — React state dies with it, and
anything that must persist goes through `storage` or `files`. A panel is where a user *uses*
the feature, not a second settings page: the manifest's options are already rendered natively
above it. Credential and folder input
never appear in a panel — an extension cannot draw a trustworthy password field, so those stay in
the host's own option panel.

### View actions

A view is not only a Settings page. Put `"view": "<identifier>"` on an action and clicking its
button opens the component in a floating window next to what the user clicked — the same view
component can be declared in `views` and opened by an action on any surface. `url`, a JS
handler and `view` are mutually exclusive: one action walks one mode, and a view action has no
`actions[id]` handler in the bundle (the host refuses the mount if both exist, and
`pnpm verify` fails on it).

The component receives the view contract's props — `ViewProps<ActionInput>` — and the window is
yours to write for: the host owns its size, its anchor and its lifetime.

```tsx
import { Panel, Form, Action, ActionPanel, usePromise } from "@atat/api";
import type { ActionInput, ViewProps } from "@atat/api";

function TranslationView({ input }: ViewProps<ActionInput>) {
  return (
    <Panel navigationTitle="Translate" isLoading={false}
      actions={<ActionPanel><Action.CopyToClipboard title="Copy" content="…" /></ActionPanel>}>
      <Panel.Text text={input.text ?? ""} />
      <Panel.Controls actions={<ActionPanel>
        <Action title="Translate again" icon="refresh" onAction={() => {}} />
      </ActionPanel>}>
        <Form.Dropdown id="language" title="Translate into" value="en" onChange={() => {}}>
          <Form.Dropdown.Item value="en" title="English" />
        </Form.Dropdown>
      </Panel.Controls>
      <Panel.Section title="Translation" actions={<ActionPanel>
        <Action.CopyToClipboard title="Copy" icon="copy01" content="…" />
        <Action.ReplaceSelection title="Replace selection" icon="check" content="…" />
      </ActionPanel>}>
        <Panel.Text text="…" />
      </Panel.Section>
      <Panel.Prompt placeholder="Tell me what to adjust" value="" onSubmit={() => {}} />
    </Panel>
  );
}

export default defineExtension({ views: { translation: TranslationView } });
```

- `<Panel>` is the page root: `isLoading`, `error`, `onRetry`, an `actions` ActionPanel, and
  `Panel.Section` / `Panel.Text` / `Panel.Markdown` / `Panel.Controls` / `Panel.Prompt`
  inside. A section's own `actions` draw on its title line, beside the thing they act on; a
  controls row holds a compact `Form.Dropdown` (just the value and a chevron) with the row's
  button at its end; the prompt is the one input pinned at the bottom of the window, and its
  `onSubmit` receives the typed text. List, Detail and Form stay separate pages and can be
  pushed from it.
- `input` is a frozen, read-only snapshot of the click (`ActionInput`: `surface`, `text?`,
  `filePaths?`, `sourceBundleID?`, `regexMatches?`, `modifiers`) and never changes while the
  window is open; `entry` says where it opened (`"settings"`, `"selectionBar"`,
  `"clipboardHistory"`, `"captureQuickAccess"`). A second click opens a second window.
- `<Action.ReplaceSelection>` writes back into the selection the window was opened from. It is
  drawn only where there is a selection to write into: in a Settings panel or a clipboard/capture
  window the host does not show it. The click is native — JS cannot trigger it — and the host
  revalidates the original selection first, so a changed document means a refusal, never a
  write into the wrong place.
- `extensions/reminders/` and `extensions/apple-notes/` are the worked examples: a view action
  that drafts with one `agent.ask`, lets the user edit the draft in a `Form`, and hands it to
  another app through `runAppleScript`.

**Done when** `pnpm typecheck` is clean and every hook, action and view named in `extension.json`
has a same-named member in the default export.
