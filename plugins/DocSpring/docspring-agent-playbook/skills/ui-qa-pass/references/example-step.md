# An example step

A step file for `scripts/run_step.mjs`: the settings page at desktop and phone widths, in light and dark. Save your
real steps in `$QA_DIR/steps/`, one per screen or state, and run them again for the "after" shots.

```js
// $QA_DIR/steps/settings.mjs
export default async function (page, qa) {
  await page.goto(qa.url('/settings'))

  // The runner keeps the browser profile in $QA_DIR/browser-profile, so a sign-in lasts between runs. If the app
  // sent us to its sign-in page, stop: sign in as the test user first (see "Signing in" below), then run this again.
  // Adjust the path to your app's sign-in page.
  if (new URL(page.url()).pathname === '/sign_in') {
    throw new Error('Signed out: sign in as the test user, then run this step again')
  }

  for (const width of [1440, 390]) {
    await qa.viewport(width)
    for (const theme of ['light', 'dark']) {
      await qa.theme(theme)
      await qa.clearHover()
      await qa.settle('main')
      await qa.shot(`settings-${width}-${theme}`)
    }
  }

  // Return whatever you need to check by number rather than by eye: here, the gaps between stacked cards.
  const cards = await qa.boxes('main .card')
  return { cardGaps: cards.slice(1).map((b, i) => b.top - cards[i].bottom) }
}
```

## Signing in

Sign in once per test user, in a step of your own that fills the app's sign-in form as that test user (the ones the
repo's test-user script made in "Before you start", for example `TEST_USER_EMAIL` and `TEST_USER_PASSWORD`). Never
print or return them, and keep that step inside `QA_DIR`. Use only the test users you created for this pass, never a
real person's account. The runner's profile then keeps the session for the
other steps. For a second user, open a fresh context in the step (`qa.newContext()`) and sign in there: it starts with
no cookies on every run, so that step signs in each time, and the first user's session stays where it is.
