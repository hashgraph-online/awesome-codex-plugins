# Writing tests

A `docs/<path>.mdx` pointer names an e2e docs page: read
`node_modules/e2e/docs/<path>.mdx` once e2e is installed, else
https://e2e.com/docs/<path>.

## Contents

- A complete file
- Structure: one describe, arrange-act-assert, one behavior
- Cases: what each requirement needs
- Review: before the suite is done
- Registration
- Fixtures
- Locators
- expect
- Sign-in sessions
- Start near the screen under test
- Popups, windows, and a second user
- Browser members of `context` (browser only)
- Habits

Always read "A complete file", "Structure", "Cases", and "Review" first. Load
later API sections (`Registration`, `Fixtures`, `Locators`, `expect`,
`Sign-in sessions`, `Popups, windows, and a second user`,
`Browser members of context`) only as needed: each keeps the
rules that trip agents up and names the docs page with the full API.

## A complete file

```ts
// tests/todos.e2e.ts
import { test } from '@e2e-dev/web';
import { expect } from 'e2e';

test.describe('todos', { tags: ['todos'] }, () => {
  test.beforeEach(async ({ screen }) => {
    await screen.navigate('/todos');
  });

  const labels = { list: 'Todos', remaining: 'Remaining' };
  const title = 'Write the release notes';
  const other = 'Book the venue';
  const addTodo = 'Add a todo named {title}';

  test('adds a todo to the list', async ({ agent, screen }) => {
    await agent.act(addTodo, { params: { title } });

    await expect(screen.getByRole('checkbox', title)).not.toBeChecked();
    await expect(screen.getByRole('list', labels.list).getByRole('listitem')).toHaveCount(1);
    await expect(screen.getByRole('status', labels.remaining)).toHaveText('1 remaining');
  });

  test('marks a todo as done', async ({ agent, screen }) => {
    const todo = screen.getByRole('checkbox', title);
    await agent.act(addTodo, { params: { title: other } });
    await agent.act(addTodo, { params: { title } });
    await todo.waitFor();

    // the second todo shown: this list adds new todos at the end
    await agent.act('Mark {title} as done', { params: { title } });

    await expect(todo).toBeChecked();
    await expect(screen.getByRole('checkbox', other)).not.toBeChecked();
    await expect(screen.getByRole('status', labels.remaining)).toHaveText('1 remaining');
  });

  test('ignores an empty submission', async ({ screen }) => {
    // An exact interaction: the empty submit is the point of the test.
    await screen.getByRole('button', 'Add').tap();

    await expect(screen.getByRole('list', labels.list).getByRole('listitem')).toHaveCount(0);
  });
});
```

The agent drives the flow. A passing `agent.assert` or locator matcher
checks the outcome and confirms the preceding actions for replay. `screen`
actions are for low-level mechanics under test (like `ignores an empty
submission` above), `test.setup` sign-in, or configs with no model; a goal
takes its values in `params`. Files match the config
`tests` glob, default `tests/**/*.e2e.ts`. Nothing opens the app on its
own: every test calls `await app.open()` first, or on web
`await screen.navigate(path)`; a screen call before it fails with
`APP_NOT_OPEN`. On a device `screen.navigate()` opens a deep link or a path
under `app.linkBase`, launching the app first. `app.close()` closes it again
and `app.open({ restart: true })` starts it fresh with its data kept.
On Electron and desktop, `app.open()` leaves a running app's focus unchanged.
Electron and mobile launch overrides apply to one launch only.

When migrating to `e2e` 0.27.0, update the fixtures in each test's
parameters too. The `app` fixture and `context.app` are the same object.

| Removed from `App` | Use instead |
| --- | --- |
| `app.open(path)` | `screen.navigate(path)` on web, BiDi, or mobile |
| `app.restart()` | `app.open({ restart: true })` |
| `app.clearState()` | `await context.storage.clear()`, then `await app.open()` |
| `app.back()` | `screen.back()` on web, BiDi, or mobile |
| `app.screenshot()` | `screen.screenshot()` |
| `app.startRecording()`, `app.stopRecording()` | `screen.startRecording()`, `screen.stopRecording()` |
| `app.baseUrl` | `app.baseUrl` on `WebApp` or `BidiApp` only |

## Structure: one describe, arrange-act-assert, one behavior

Write every test so a failing title names what broke.

- **One top-level `describe` per feature.** Put every test for the feature and
  its shared hooks inside one `describe('todos')` per file. Nest `describe`
  only to share a hook or option (`session`, `agentContext`, `tags`). Exception:
  `test.setup` must be top-level, outside any `describe`.
- **Arrange, act, assert in order.** Inside `describe`, put `beforeAll`, then
  `beforeEach`, then shared constants, then tests. Inside a test, keep act and
  assert separated by a blank line:
  - **Arrange:** reach the starting state via `session`, fixtures, hooks, or
    one-off setup. End UI setup with a wait (`locator.waitFor()`,
    `agent.waitFor()`) so setup fails there and confirms setup `agent.act` steps
    for the replay cache.
  - **Act:** pursue the test's one goal. Start with one `agent.act` call
    spelling out required fields, choices, buttons, and order; split when a
    later step needs a known screen state, risks `maxSteps`/`maxModelCalls`
    budgets, or needs a middle step boundary (explain why and wait for the
    intermediate screen state). Before leaving a screen or calling
    `agent.assert`, wait for the required state.
  - **Assert:**
    - Put every `expect`, `expect.poll`, and `agent.assert` here, with nothing
      after them (exception: `session.save()` in a setup test).
    - Never assert mid-way: wait on a narrowed locator instead, such as
      `balance.filter({ hasText: /^\$10\.00$/ }).waitFor()` (use anchored
      `hasText` on leaf status/value nodes since it checks subtree text on web
      and individual nodes on core/mobile; use
      `filter({ has: screen.getByText(name) })` for exact row matching),
      `screen.getByRole('switch', 'Lock card', { checked: true }).waitFor()`,
      or `heading.waitFor({ state: 'hidden' })` after an earlier positive wait
      (`hidden` passes immediately on zero matches, including typos, and still
      confirms prior `agent.act` steps).
    - Never move a pre-reload or pre-navigation assertion past a reload or
      navigation (split the earlier phase into its own test instead). Never
      stash one-shot reads (`isVisible()`, `isEnabled()`, `count()`,
      `inputValue()`, `textContent()`, `getAttribute()`, `screen.evaluate()`)
      mid-flow into local variables just to assert them at the end: leave a
      precondition as `.waitFor()` alone with no extra `expect`, split earlier
      phases so retrying matchers run on the live screen, or use
      `expect.poll(...)` for computed CSS/DOM checks. When a computed arrange
      precondition is missing, `throw` directly instead of inventing a
      fallback value.
    - On zero-match timeout, waits report `LOCATOR_NOT_FOUND` and checks
      `ASSERTION_FAILED`; two matches throw `LOCATOR_AMBIGUOUS` on either.
- **One behavior and one goal per test.** Title names one outcome
  (`'marks a todo as done'`, not `'adds and completes a todo'`). Multiple
  assertions checking that one outcome are fine; a second behavior is a second
  test that arranges its own starting state. Never undo an action before
  asserting its effect (returning to the starting value hides a no-op), and
  never leave a screen before checking what the test promised on it.
- **Prove the change on the changed record.** Ask what wrong behavior would
  still pass (no-op, deleted row, wrong row, unsaved reload). Pick an end value
  the start cannot show, write expected values as literals, and scope checks to
  the record's row/card/dialog (never `.first()`). When persistence is part of
  the promise, wait for confirmation, reopen afresh, and compare against inputs
  (plus a fresh API/storage read by id when available). Check only promised
  behavior; the title claims only what assert checks.
- **Act on the second item shown, never the first.** When a test removes,
  edits, renames, completes, or toggles one item of a list (a row, a line,
  a card), its arrange block adds two items, and its act picks the second
  item the list shows. In a list that shows the newest item first, that is
  the item added first. Its assert block then checks that the first item is
  still there, unchanged. An app that always changes the first row passes a
  test that acts on the first row.

  ```ts
  // Bad: deletes the first todo, so an app that always deletes row 1 passes.
  await agent.act(addTodo, { params: { title: other } });
  await agent.act(addTodo, { params: { title } });
  await agent.act('Delete {title}', { params: { title: other } });

  // Good: deletes the second todo (this list adds new todos at the end),
  // then checks the first one is still there and unchanged.
  const todo = screen.getByRole('checkbox', title);
  const otherTodo = screen.getByRole('checkbox', other);
  await agent.act(addTodo, { params: { title: other } });
  await agent.act(addTodo, { params: { title } });
  await todo.waitFor();

  await agent.act('Delete {title}', { params: { title } });

  await expect(todo).toHaveCount(0);
  await expect(otherTodo).toBeVisible();
  await expect(otherTodo).not.toBeChecked();
  ```

  Before running the file, check every list-mutation test acts on the second
  item shown. Read-only lists can target an existing non-first item; tests
  explicitly about position 1 can act on the first item.
- **Refusals and multi-user delivery.** When a refusal promises no persisted
  write, wait for the refusal message (or assert it in its own test), reopen
  after an independent readiness wait, and assert records stayed unchanged;
  put a follow-up retry in its own test.
  For recipient delivery, keep a separate recipient session open and scope
  checks to the run-unique message (and history after reopen if promised).
- **Each test owns its starting state and passes alone.**
  - **Client vs. server state:** browsers isolate contexts per test (restoring
    `session` state without leaking earlier tests' client changes); on Android
    and iOS simulators, reset with `context.storage.clear()`, then
    `app.open()` (plus `context.clearKeychain()` on iOS simulator when sign-in
    uses keychain; on a physical iPhone, `context.storage.clear()` is
    simulator-only, so reinstall with `app.install(path, { reinstall: true })`). If the device provider
    supplies a remote agent-device daemon, a path absolute on the runner can
    name a build on that daemon.
  - **Fixture-owned server data:** create shared server records with a
    run-unique `randomUUID()` name in a `test.extend` fixture, capture the
    returned id from a 2xx response before asserting the exact status, and
    delete it in `finally` (`try`/`finally` around creation and `use()` cleans
    up partial setup once the fixture obtains a usable id, as well as failed
    tests). Even when a test deletes its record, keep fixture teardown and
    accept `404` so an earlier failure never leaks. Without a test API, seed
    and delete through the UI in the fixture; never clean up at the end of a
    test body.
  - **No coupling or unwaited branching:** never chain tests across shared
    state, never use `serial: true` to hide coupling, and never branch or skip
    on `isVisible()`/`count()` (they do not wait). Every test must pass when
    run alone by `file:line`, twice in a row.
- **Name and reuse what the tests repeat.** Check existing `tests/`, fixtures,
  helpers, and [page objects](https://e2e.com/docs/page-object-model) first
  and reuse or extend them (including existing screen helpers or page objects
  the project already uses) instead of duplicating setup. Define repeated
  selector inputs, values, or prompts once inside `describe` (or a
  feature-local module as specs grow) and keep single-use ones inline; bind
  repeated locators to local `const`s. Pass variables to prompts in `params`
  (`unique()` for run-unique values so the replay cache hits).
- **Prefer `agent.act` when a model is configured.** When `e2e.config.ts`
  configures a model or custom executor on `agents.default` (or on a named
  `agents.<name>`, selected with `{ agent: '<name>' }` on the test or
  `--agent <name>` on the CLI), default to `agent.act` for user flows (forms,
  buttons, list/CRUD mutations, navigation, auth, with values in `params`),
  and do not avoid `agent.act` on new user flows merely because a `test.setup`
  or login file uses `screen.*`. Pair `agent.act` with verifying checks at the
  end so eligible confirmed `act` steps record and replay without new `act`
  model calls (model-backed judgments such as `agent.assert` still call the
  model on reruns). Reserve `screen.*` actions for low-level mechanics that
  are themselves under test (such as `ignores an empty submission` above, a
  keyboard shortcut, or a drag offset), a `test.setup` sign-in form, or a
  project with no model configured. Use `expect` for exact values, counts, or
  field states; use `agent.assert` alone when the screen shows the full
  semantic or visual outcome, pairing a deterministic `expect` when exact
  phrasing or state must also hold (topic `debugging`, "Flaky tests"). A
  passing locator/engine matcher, `locator.waitFor`, `agent.assert`, or
  `agent.waitFor` confirms preceding `agent.act` steps for the replay cache
  (`expect.poll` and plain-value `expect` confirm nothing).

## Cases: what each requirement needs

List the cases before writing tests: one happy path per requirement misses
most regressions. For each sentence of the requirement, add every case below
that applies, each as its own test with its own arrange steps.

- **A limit it states:** the largest and the smallest allowed value, the
  first value outside each end, and empty, whitespace-only, zero, and
  negative input where a value is required.
- **A rule that compares records** ("already exists", "at most N"): break it
  with a record the test created, not only with seeded data.
- **A row action:** keep the two-item minimum from "Act on the second item
  shown" (unless the requirement is about position 1), adding a third row
  where the list allows when both neighbors need checking. Repeat each row
  action available in that view with each view control on that list
  (filter, sort, search) switched on alone, acting on the second row shown
  after the control hides or moves an earlier row.
- **A reversible action** (tick, favorite, lock): one test does it, another
  starts from the done state and undoes it.
- **A sum, count, or progress line:** at least three counted items with
  different values, plus one in an excluded state when the figure excludes
  any.
- **A view control** (filter, sort, search): for a filter or search, a list
  where every item matches, one where none does, and a mixed one; for a
  sort, create the records out of that order.
- **A rejection** (a refused form, a failed sign-in): the message, and
  that the state the refusal protects held, such as no record created or
  changed, or protected content still gated. For each, add a test where a
  valid try follows the rejected one.
- **A state it says is kept or ended** (saved, signed out, removed): in its
  own test, wait for confirmation, reload or reopen afresh, and check it
  there; for a signed-out or removed state, also open the screen that
  needed it.
- **A fixed set** (the seeded items, the options of a select): compare the
  whole rendered list (`toHaveText([...])` when order is promised, or
  sorted copies when only membership is promised), and run one test per
  member with `test.each` when each member has behavior to exercise (row
  shape: see `Fixtures`), never only the first two.

## Review: before the suite is done

Reread every file as its reviewer and fix what you find.

- **Setup written twice:** extract to a fixture or helper with typed
  parameters, never `any` (per Structure).
- **A CSS selector, test id, or `screen.evaluate` read** where a role,
  label, or text locator and matcher can observe the state (keeping
  `expect.poll` for computed CSS or DOM values no matcher reads): use the
  accessible locator and matcher.
- **An assertion another row could satisfy:** scope it to the named row or
  card (`toHaveText`, `toBeChecked`, `toHaveCount(0)`, per Structure).
- **A rejection checked by its message or a count alone:** verify the
  protected state per Structure (list-form `toHaveText` when order is
  promised, sorted copies when order can vary).
- **A persisted change checked only on the screen that made it:** add a
  reload or reopen test (per Structure).
- **An opaque value the app assigns** (order number, generated id,
  timestamp): read it from the screen rather than guessing a formula; when
  the requirement specifies a calculation, assert the expected literal from
  the inputs.
- **A test that needs another to run first, or changes records another
  test reads:** give it its own records (per Structure).

## Registration

```ts
test('title', async ({ context, screen }) => {});
test('title', { tags: ['smoke'], retries: 2, timeout: 60_000 }, async ({ screen }) => {});
describe('group', { tags: ['billing'] }, () => { /* tests and hooks */ });
beforeEach(async ({ screen }) => {});  // per attempt, with test fixtures
afterEach(async ({ screen }) => {});   // runs after failures too
beforeAll(async ({ platform }) => {}); // worker fixtures only
test.each([{ user: 'Ada' }, { user: 'Grace' }])('signs in as $user', async ({ user }, { screen }) => {});
test.setup('sign in', { sessions: ['admin'] }, async ({ screen, session }) => {}); // see Sign-in sessions
```

- Import `test`, `describe`, and the hooks from the project's
  `tests/e2e-fixtures.ts` (`createTest(config)`) when one exists, otherwise from
  `e2e` or from `@e2e-dev/web`, `@e2e-dev/mobile`, `@e2e-dev/electron`, or
  `@e2e-dev/desktop` to type their fixture. A `test.extend()` chain registers
  hooks that see its fixtures through `test.beforeEach`.
- Everything registers at import, so a `describe` body is synchronous
  (`async` is a `COLLECTION_ERROR`).
- `test.only` and `describe.only` are for local runs: CI fails with
  `ONLY_IN_CI`.
- `beforeAll` and `afterAll` get worker fixtures only. `context`, `screen`,
  and `agent` are test fixtures on every engine, so UI setup goes in
  `beforeEach`. Naming a test fixture in a suite hook is a
  `COLLECTION_ERROR`.
- `test.skip`, `test.fixme`, `test.fail`, `test.slow`, `test.setTimeout`, `test.step`,
  `test.for`, `serial` and `parallel` groups, and every test option:
  Full reference: docs/reference/test.mdx.

## Fixtures

Find the module that exports the project's fixture-aware `test`. Choose
the spec's final path before writing the import, then resolve the import
from the spec's directory. Run that spec after adding or moving it and
confirm the runner collects and executes the intended test.

- **Destructure the first parameter.** A test body, a hook, and a fixture
  function name what they use as `async ({ context, screen }) => {}`. For
  `test.each`, array rows spread into leading arguments only when every row
  is an array (otherwise each row arrives whole); `test.for` always passes
  each row whole, and fixtures always come after the row arguments.
  `async (fixtures) => {}`, `async (_, use)`, and a rest property are
  `COLLECTION_ERROR`. A fixture that needs nothing takes `({}, use)`.
- **Fixtures run on demand.** A test sets up the fixtures it, its hooks,
  and those fixtures name. One that exists for its side effect takes
  `[fn, { auto: true }]`. Naming a fixture no target provides fails at
  collection.
- **Guard teardown.** `test.extend` fixtures set up before `beforeEach` and
  still run their teardown when `beforeEach` calls `test.skip(...)`. Guard
  teardown with a `created` or `mutated` flag (or clean up only what this
  attempt wrote) so skipped or failed-before-mutation attempts never touch
  shared state.
- **Route by `targets`, not by sniffing.** To split tests across
  same-platform targets (desktop and mobile viewports, two builds of one
  app), name the targets on the test or `describe`
  (`{ targets: ['desktop'] }`) rather than reading `window.innerWidth` or
  `timeZone` in `beforeEach`, which boots every test on every target and
  turns a misconfigured target into a green skip.
- **Extend a built-in.** A fixture named like an existing one extends it
  (`screen: async ({ screen }, use) => { await screen.navigate('/x'); await use(screen); }`).
- **Worker fixtures** (`[fn, { scope: 'worker' }]`, second type argument of
  `extend`) are set up once per worker and target. Put shared worker
  fixtures in a module your test files import, especially on Bun, where
  reloading a test file creates another instance of its fixtures. On Node.js,
  keep fixture registration synchronous. A top-level `await` in the fixture
  module or one of its dependencies can cause another setup on reload.
  Await setup inside the fixture function. A Node.js reload keeps the
  fixture's value, not the module's variables, so pass shared state to tests
  through the value. ES module imports with different URL queries or
  fragments get separate instances.
- **Typing across targets:** `as const satisfies E2EConfig` on the config,
  then `base.extend<{}, {}, typeof config>()`. Passing `typeof config` also
  types the `services` fixture.

Built-in fixtures: `screen` always; `context`, which holds it
and the test's other tabs or windows ("Popups, windows, and a second
user"); `agent` with a configured
model (else `MODEL_UNAVAILABLE`, topic `agent`); `request` for HTTP calls;
`platform` (`web`, `ios`, `android`, or an engine's label); `services`, the
values the config's services yield (topic `setup`); `session` only in `test.setup`. `app`
opens and closes the app (`open()`, `close()`); `screen` opens a URL or deep
link (`navigate(url)`), goes `back()`, and takes screenshots. Electron supports
`back()` but rejects `navigate()` with `UNSUPPORTED_CAPABILITY`. Desktop
rejects both.
`screen.startRecording()` and `screen.stopRecording()` record the active
screen across tab or window changes. Set `video: 'off'` for manual recording.
Full reference: docs/fixtures.mdx, docs/reference/app.mdx,
docs/reference/screen.mdx, docs/reference/request.mdx.

## Locators

`screen.getBy*` builds a lazy query, resolved only by an action, read, or
assertion. Every query also exists on a locator, scoped to its subtree.

For a collection check, start at the owning list or table and query only
its items or rows. When the requirement names the whole collection, check
every row in that container, including duplicates. If order can change,
sort copies before comparing the complete observed and expected lists.

- **Queries, in order of preference:** `getByRole(role, name?, { checked?,
  disabled?, expanded?, level?, ... })` first, then `getByLabel`,
  `getByPlaceholder`, `getByText`, `getByDisplayValue`, and `getByTestId`
  last. The second argument to `getByRole` is the accessible name. For
  visible text in an unlabelled list item or status, use
  `getByRole('listitem').filter({ hasText: message })`.
- **Text matches exactly** after whitespace normalization (whole string,
  case-sensitive) for a role name, label, placeholder, and `getByText`:
  `'Save'` misses `Save changes`, unlike Playwright. `exact: false` is a
  case-insensitive substring; a `RegExp` matches as written. A missed query
  makes a negated assertion pass, so check it positively.
- **Exactly one match** per action, read, or assertion. Two fail at once
  with `LOCATOR_AMBIGUOUS`; at zero, actions and reads end in
  `LOCATOR_NOT_FOUND` and assertions in `ASSERTION_FAILED`. Any number is
  fine for `toHaveCount`, list-form `toHaveText` and `toContainText`,
  `count()`, `all()`, and `allTextContents()`. At zero, `toBeHidden()` and
  negated `toBeVisible`, `toBeAttached`, and `toBeInViewport` pass,
  `isVisible()` reads `false`, and `isHidden()` reads `true`.
- **Narrow** with `filter({ hasText })` (a case-insensitive substring),
  `filter({ has: locator })`, `filter({ hasNot })`, `filter({ hasNotText })`,
  `{ visible: true }` on the query itself
  (`getByText('Save', { visible: true })`), scoping under another locator,
  or `nth(i)` with a comment. `a.or(b)` is still strict.
- **Actions** wait for one actionable node (`actionTimeout`, 30 s): `tap()`,
  `fill()`, `press()`, `check()`, `selectOption()`, `hover()`, `dragTo()`,
  `setInputFiles()`, and more. `fill` sends no key events; when the app
  reacts to keystrokes (autocomplete, masked input) use
  `pressSequentially`. Coordinates (`screen.tapAt`) are a last resort.
- **Reads** (`textContent()`, `inputValue()`, `isChecked()`) wait for one
  match, then read once with no retry; `isVisible()` and `count()` answer
  at once. For a value that has to settle use `expect`, not a read.
  `screen.tree()` and `screen.debug()` show the screen as the agent reads
  it.

Every query, role, option, action, and read: Full reference:
docs/reference/screen.mdx.

## expect

`expect(locator)` polls up to `expect.timeout` (5 s; `assertionTimeout` before
e2e 0.27.0) or `{ timeout }`;
`.not` passes on the first read that satisfies the negation. `expect(value)`
is synchronous. `toHaveText` compares the whole normalized text,
`toContainText` a substring or RegExp. List forms:
`toHaveText(['Alpha', 'Beta'])` needs exactly those matches in order;
`toContainText(['Alpha', 'Beta'])` needs each entry in a distinct match, in
order, extra matches allowed.

In `toMatchObject`, use `expect.stringMatching(/^paid$/)` to test a string.
A bare `/^paid$/` expects a RegExp with the same source and flags.

```ts
await expect(screen.getByRole('dialog')).not.toBeVisible({ timeout: 10_000 });
await expect(screen).toHaveURL('/dashboard');    // relative to the base URL, or a RegExp
expect(order).toMatchObject({ id: expect.any(Number), lines: [{ sku: 'a' }] });
expect(response).toBeOK();                                  // status 200-299
const users = expect(await response.json()).toMatchSchema(z.array(User)); // any Standard Schema; typed output
expect(() => parsePrice('abc')).toThrow(/not a price/);     // a string, RegExp, class, or error; none = any throw
await expect(loadOrder(-1)).rejects.toThrow(NotFoundError); // resolves/rejects: every value matcher, awaited
```

- `expect.poll(read)` re-reads a computed value until a value matcher
  passes. `expect(fn).toPass()` retries a block of assertions that must
  pass together. `expect.soft(x)` keeps a failure and lets the body run on.
- You can reuse `expect.stringMatching` across fields and poll reads.
  Even with `g` or `y`, each comparison starts at index 0.
- Screenshots: `await expect(screen).toHaveScreenshot('home.png')`. The
  first run writes the file and fails: look at it, commit it, rerun.
  Files are per target and OS, so write CI's from a CI job with `-u`
  (docs/visual-testing.mdx). On a machine with no files of its own,
  `ignoreSnapshots: true` or `--ignore-snapshots` passes every call
  without comparing. `{ clip: { x, y, width, height } }` compares
  one rectangle, and on the web and Electron `{ fullPage: true }` the whole page;
  `screen.screenshot(label, options)` takes the same two.

Every matcher and option: Full reference: docs/reference/expect.mdx.

## Sign-in sessions

Save sign-in state under a name in a setup test, and declare it with
`session`. Selecting a dependent test alone still runs its setup.

For a test of two users interacting, use distinct accounts in separate
sessions. Restore the primary user's named session through `session`.
For the second user, call `context.create({ name, session })` and list that
session in the test's `sessions` option ("Popups, windows, and a second
user"). Check the outcome on the screen of the user who should see it.

```ts
// tests/auth.setup.e2e.ts
import { test } from '@e2e-dev/web';
import { expect, credentials } from 'e2e';

test.setup('authenticate as admin', { sessions: ['admin'] }, async ({ screen, session, context }) => {
  const admin = credentials.user('admin');
  await screen.navigate('/login');
  await screen.getByLabel('Email').fill(admin.username);
  await screen.getByLabel('Password').fill(admin.password);
  await screen.getByRole('button', 'Sign in').tap();
  await expect(screen).toHaveURL('/dashboard'); // prove the sign-in worked before saving
  await session.save('admin');
});
```

```ts
// tests/dashboard.e2e.ts
import { describe, test, expect } from 'e2e';

describe('dashboard', { session: 'admin' }, () => {
  test('opens directly when signed in', async ({ screen }) => {
    await screen.navigate('/dashboard');

    await expect(screen.getByRole('heading', 'Dashboard')).toBeVisible();
  });
});
```

- Setup tests are top-level, outside any `describe`; exactly one setup
  saves a given name, and its body saves every name it declares
  (`SESSION_CONTRACT` otherwise).
- A session holds cookies, local storage, and IndexedDB for one run; server
  state is not part of it.
- Credentials live in the config, values in the environment:

```ts
credentials: {
  admin: { username: 'admin@example.test', password: process.env.ADMIN_PASSWORD ?? '' },
},
```

- A static password or secret needs 6 or more characters (code points), else
  `INVALID_CONFIG` at config load. `E2E_USER_<NAME>_PASSWORD` and
  `E2E_SECRET_<NAME>` override a value per run.
- `credentials.user('admin').password` and `secrets.get('stripe-key')` are
  handles with no plaintext: pass them only to `fill()` or `agent.act`
  `params`. A registered value passed as a plain string is redacted to
  `<secret:name>` everywhere, so the agent cannot type it: pass the handle.
- Screenshots, the model's included, mask secure fields only. A secret in a
  plain input, or a value the app shows elsewhere, is in the image: use
  test credentials.

Full reference: docs/authentication.mdx.

## Start near the screen under test

Begin each test as close to its screen as the app allows:

- Declare `session` for auth on web (devices have no named sessions; sign in per test), open routes directly (`screen.navigate('/projects/42/settings')`; on devices a path under the target's `app.linkBase`, or a deep link, through `screen.navigate(...)`), and seed data via the app's API in a `test.extend` fixture (`context.cookies(url)` returns only the cookies the browser sends to that URL; check create and delete statuses).

```ts
import { randomUUID } from 'node:crypto';
import { describe, test } from '@e2e-dev/web';
import { expect } from 'e2e';
import { z } from 'zod';

const projectTest = test.extend<{ project: { id: string } }>({
  project: async ({ app, context, request }, use) => {
    const cookies = await context.cookies(`${app.baseUrl}/api/projects`);
    if (cookies.length === 0) throw new Error('not signed in: the app has no cookies');
    const headers = { cookie: cookies.map((c) => `${c.name}=${c.value}`).join('; ') };
    let projectId: string | undefined;
    try {
      const created = await request.post(`${app.baseUrl}/api/projects`, { json: { name: `Project ${randomUUID()}` }, headers });
      const parsed = z.object({ id: z.string() }).safeParse(await created.json().catch(() => undefined));
      if (parsed.success && created.status >= 200 && created.status < 300) projectId = parsed.data.id;
      expect(created.status).toBe(201);
      if (!parsed.success) throw parsed.error;
      await use(parsed.data);
    } finally {
      if (projectId !== undefined) {
        const deleted = await request.delete(`${app.baseUrl}/api/projects/${projectId}`, { headers });
        expect([200, 204, 404]).toContain(deleted.status);
      }
    }
  },
});

describe('project settings', { session: 'admin' }, () => {
  projectTest('renames a project', async ({ agent, screen, project }) => {
    await screen.navigate(`/projects/${project.id}/settings`); // straight to the screen under test

    await agent.act('Rename the project to {name} and save', { params: { name: 'Atlas' } });
    await screen.getByRole('status').filter({ hasText: /^Saved$/ }).waitFor();
    await screen.navigate(`/projects/${project.id}/settings`); // reopened: the promise is that it is saved

    await expect(screen.getByLabel('Name')).toHaveValue('Atlas');
  });
});
```

Grow multi-screen tests one screen at a time locally with `--retries 0` (outside `CI` so the cache records), keeping titles and passing goal wording stable so confirmed `agent.act` steps replay while you finish the rest. Pass run-unique values to goal `params` via `unique(value)` (topic `agent`).

## Popups, windows, and a second user

`screen` stays on the first screen for the whole test: the first
tab on the web, the first window on Electron and the desktop. They never
follow a popup or a new window, so a `screen` query for something in one
fails with `LOCATOR_NOT_FOUND` and a hint that points at `context`. Take
the new screen from `context`:

```ts
test('pays in the popup', async ({ screen, context }) => {
  await screen.navigate('/cart');
  const checkout = await context.waitForScreen(() => screen.getByRole('button', 'Pay').tap());
  await checkout.getByRole('button', 'Confirm').tap(); // every screen query and action
  await expect(screen.getByRole('status')).toHaveText('Paid'); // still the first tab
});
```

- `context.waitForScreen(() => trigger)` returns the tab or window the
  trigger opens; `context.screens({ title? })` lists the open ones, the
  first being `screen`. Web and bidi only: `context.newScreen(url?)` opens a
  background tab after the app opens. Before that it fails with `APP_NOT_OPEN`.
- After an Electron app quits, `context.screens()` returns `[]` and
  `screen.title()` fails with `APP_NOT_OPEN`. If only the window closed,
  `title()` fails with `ACTION_FAILED`.
- A screen is driven in the background, with no switching; only desktop
  keyboard input, or `physicalInput`, brings its window to the front. It adds
  `title()`, `isClosed()`, `isActive()`, `activate()`, `close()`; on web
  also `url()`, `reload()`, `forward()`, `mouse`, `locator(css)`,
  `evaluate()`; on Electron `url()`, `locator(css)`, `evaluate()`,
  `reload()`.
- `screen.keyboard.type(text)` and `screen.keyboard.press(key)` send keys
  to whatever has focus on that screen, on every engine. Web takes
  Playwright's key names (`Digit5`, `ControlOrMeta+KeyA`); web, bidi, and
  Electron add `down(key)` and `up(key)`, and web and Electron
  `insertText(text)`.
- Call `popup.activate()` before an `agent.act` in that window. To drive it
  directly, use the screen returned by `context.waitForScreen()` or
  `context.screens()`. On Electron, `expect(popup).toHaveTitle('Settings')`
  checks that window even if another is active.
- A mobile target has one screen and none of these members. Its
  `screen.keyboard.dismiss()` hides the on-screen keyboard.

A second user in the same test is `context.create()`: a second browser
context in the test's own browser (a second app process on Electron,
another free device of the pool on mobile), with its own cookies,
`screen`, `agent`, and engine members.

```ts
test('a reviewer sees the comment', { session: 'author', sessions: ['reviewer'] }, async ({ screen, context }) => {
  await using reviewer = await context.create({ name: 'reviewer', session: 'reviewer' });
  await screen.navigate('/documents/42');
  await reviewer.screen.navigate('/documents/42');
  await screen.getByLabel('Comment').fill('Ready for review');
  await screen.getByRole('button', 'Post').tap();
  await expect(reviewer.screen.getByText('Ready for review')).toBeVisible();
});
```

- `session` names a saved session, and the test must list it in `sessions`
  (or `session`), else `INVALID_CONFIG`. Without it, browser and Electron
  contexts start signed out; mobile takes another free device from the
  pool with its existing app data (mobile and Electron save no sessions).
- `storage` restores a Blob from a launched context on the same app and engine.
  Choose either `storage` or `session`. Omit both for a fresh context.
- `signal` cancels opening and operations on the new context.
- `name` labels the context's steps and video in the report: 1 to 64
  letters, numbers, `_`, `-`, or `.`, unique in the test whatever the case,
  never `default` or `video`. Omit it for `context-1`,
  `context-2`, and so on, skipping names already used in the test.
- It is closed with the test, or earlier with `reviewer.close()`. Its app
  is not open: call `reviewer.app.open()` or `reviewer.screen.navigate()`.
- `UNSUPPORTED_CAPABILITY` on desktop, on mobile with no other free device
  or a leased pool, and on a web target on `connect.reconnectEndpoint`. An
  attempt-scoped provider leases a fresh browser for each context.
- `launch()` runs independently even inside a test. Close each context from
  `launch()` and its `create()` calls with `await using` or `await context.close()`.
  For parallel `create()` calls, use `Promise.allSettled` and close every context
  that opened, even if one failed or the launch signal aborted.
  Other contexts can still call `create()`. The last close releases the worker
  and removes temporary artifacts. Use the test's `context.create()` to include
  steps and video in the report.
- Import `Context` from `e2e` for the test fixture and from `@e2e-dev/core`
  for `launch()`. Both expose `storage`. After `set()` or `clear()`,
  call `app.open()` or `screen.navigate()` to reopen the app.
  An unsupported reset leaves the running app open.
  On `web()`, if `context.storage.set(blob)` fails with `SESSION_INVALID`,
  the open tabs and their storage stay intact.

Full reference: docs/reference/context.mdx.

## Browser members of `context` (browser only)

Prefer `screen`. On a web target, `context` also has what only a
browser has, flat on it (`context.route()`, `context.cookies()`), each
screen has the page's own (`screen.url()`, `screen.evaluate()`,
`expect(screen).toHaveURL()`), and `app.baseUrl` is the app's URL. A
portable suite declares
`platforms: ['web']` or checks `context.platform === 'web'`. The deprecated
`browser` fixture has the same members: write `context` and `screen`. For a
tab the app opens (`target="_blank"`), see "Popups, windows, and a second
user".

- **Navigation:** `screen.url()`, `screen.title()`,
  `screen.waitForURL(glob | RegExp)`; `screen.navigate(path)`,
  `screen.reload()`, `screen.back()`, and `screen.forward()` move the tab.
  On web and BiDi, `screen.navigate` takes only `timeout`. It and the first
  `app.open()` wait for `DOMContentLoaded`. Use locators for readiness. Calling
  `app.open()` again activates the first tab without navigating. Use
  `screen.navigate('/')` to go home. Assert on the tab that owns a locator.
  `toHaveURL` compares a string exactly. `app.close()` closes every tab and
  keeps cookies and storage; `screen.navigate()` reopens.
- **Network:** `route(pattern, handler)` mocks or alters requests (the
  handler calls exactly one of `fulfill`, `continue`, `fallback`, `abort`).
  `waitForResponse` and `waitForRequest` take a pattern or a predicate:
  start them before the triggering action, usually in `Promise.all`.
  `setNetwork('offline')` cuts the network until `setNetwork('online')`
  restores it or the test ends.
- **Page:** `screen.evaluate(fn, arg?)` runs in the page (JSON in and out,
  no closures); `context.addInitScript` and `context.clock.install()` go
  before `screen.navigate`.
- **State:** `cookies(url?)`, `setCookies`, `clearCookies`, `setViewport`,
  `emulateMedia({ colorScheme, reducedMotion })`.
- **Dialogs and downloads:** register `onDialog('accept' | 'dismiss' |
  handler)` before the tap that opens the dialog (an unanswered dialog
  fails the next step with `INVALID_STATE`, and an assertion or
  `waitForURL` already waiting fails at once); `waitForDownload(() =>
  trigger)` returns `{ path, suggestedFilename }`: `path` is the saved
  file's absolute path.
- **Identity:** `context.metadata.browser` (`'chromium'`, `'firefox'`, or
  `'webkit'`; always `'chromium'` over CDP) and `context.metadata.version`.
  Skip on a browser in the body:
  `test.skip(context.metadata.browser === 'firefox', 'reason')`.
- `screen.frameLocator(css)` scopes a `Screen` to an iframe.
- `screen.locator(css, { within? })` and `screen.keyboard`/`screen.mouse` are last
  resorts: prefer a role or label locator. `within: row` runs the selector
  inside another locator, like Playwright's `row.locator(css)`.

Patterns use Playwright's glob grammar (`*` within one path segment, `**`
across `/`); a relative one resolves against the base URL. In strings that
use glob syntax, e2e matches raw `"`, `<`, `>`, `` ` ``, `^`, `'`, and escaped `\{` and `\}`
as the browser encodes them in paths, queries, and fragments. For example,
a query apostrophe in an HTTP URL matches `%27`. Full reference:
docs/reference/web.mdx.

## Habits

- Prefer user-visible names (roles, labels, text) over `screen.locator` or `getByTestId` (last resort).
- APIs live in the same suite: `request.get('/api/users')` (relative to `app.baseUrl`; `request` sends no browser cookies, so serialize `context.cookies(url)` into `headers.cookie` as `name=value` pairs joined by `; `, as in the fixture above) plus value matchers on `response.status` and `await response.json()`.
- No sleeps or polling loops: wait for state via locators, `expect` `{ timeout }`, or `agent.waitFor(...)`.
- `await` every step, `expect.poll`, and `toPass`, else `STEP_NOT_AWAITED`.
- Assert required literal fragments with `toContain`, and semantic outcomes (where negation or phrasing can flip meaning) with `agent.assert`.
