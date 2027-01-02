# Security pass: 20 checks for an AI-built app

Each check names what must be true, how to prove it and the mistake that usually hides it. Run all 20 when the user asks for a security check. During a simplification, run only the ones whose feature is on the chosen path.

Before you open the history, a settings file or a build folder, read rule 3. One careless command can print a live key.

## Ground rules

1. **Report first.** Finding a hole is not permission to fix it. List what you found, let the user pick, then fix only those, in a change separate from any behavior-preserving refactor.
2. **Use a test copy.** Run proofs against a local or disposable copy with made-up accounts, a test database and the payment provider's test mode. Keep messages and paid AI calls mocked. Never probe live customers, payments or data. If only the live app exists, work from the source and label the result source only.
3. **Never print a key.** Report the file, line and kind of key, with at most its last four characters. Search first with the commands under "Searching for keys", which return only file names, and read any file they list through the mask. Never print a full diff or the whole history. If a key does get printed, say so and add it to check 18.
4. **Check for an equivalent before flagging.** The protection may live in middleware, a database constraint, a gateway or a platform setting. Trace the request to the place it is enforced. If it holds, record it as protected and cite the place.
5. **A setting you cannot see is not verified.** Dashboards, database rules and backup schedules often live outside the repository. Name what the user has to open and what it should show.
6. **Leave these to the user:** replacing or turning off a live key, changing live database rules, installing or removing packages, signing everyone out, turning on a paid service and restoring a backup. Give the exact step and wait for a yes.

Give every check one result.

| Result | Use it when |
| --- | --- |
| Hole | The source shows the gap, or the proof got through |
| Protected | You found where it is enforced |
| Not verified | The place that decides it is out of reach. Name what is needed |
| Not applicable | The app has no such feature. Say what you searched for |

Label each hole and protection **proof ran** or **source only**. If a test copy cannot run or a step is refused, finish from the source, use the second label and say why. Count one flaw once, under the check that fits it best. The other checks it touches keep the result they would have without it, with a pointer to the one that counts it. If a check is partly met, a gap makes it a hole. If the only open part is a setting you cannot see, keep the result the source supports and list that setting for the user to confirm.

## Searching for keys

Look for long values beside names such as key, secret, token or password, then for the prefixes of the providers this app uses and for private key files. These two commands list locations only.

```sh
PATTERN="([Kk][Ee][Yy]|[Ss][Ee][Cc][Rr][Ee][Tt]|[Tt][Oo][Kk][Ee][Nn]|[Pp][Aa][Ss][Ss][Ww]).{0,20}[=:].{0,3}[A-Za-z0-9_+/-]{16,}"
git grep -lE "$PATTERN"
git log --all --oneline --name-only -G "$PATTERN"
```

To read a listed file, mask long values first. For an older version, replace `cat FILE` with `git show COMMIT:FILE`.

```sh
cat FILE | sed -E 's/[A-Za-z0-9_+\/-]{16,}/[masked]/g'
```

## Money and paid features

**1. Prices are set on the server.** The browser sends a product, a quantity and a coupon code. The server looks up the price, works out the total and refuses quantities that are zero, negative or not whole numbers where the product is sold in units.
- Prove it: on the test copy, send a price of 0 for a paid plan and a quantity of -1. The plan still costs full price and the quantity is refused.
- Usual mistake: trusting a total that the page sends.

**2. Paid features have a limit and a spending cap.** Every feature that costs money per use, AI calls first, has a daily limit per person and a total cap for the whole app. Both are counted on the server before the call. At the limit the feature stops and someone is alerted.
- Prove it: set the limit to 3 with the paid call mocked. The fourth request is refused and the mock was called three times.
- Usual mistake: treating a billing alert as a cap. An alert reports spending and does not stop it.

**7. Coupons, gift cards and credits are spent once.** Checking the balance and using it happen in one database step, such as a conditional update that reports how many rows changed, or a uniqueness rule on the redemption.
- Prove it: send the same single-use coupon 20 times at once. One request succeeds.
- Usual mistake: testing once, slowly, alone. The gap only opens when two requests overlap.

**8. Payment messages are verified.** The endpoint that hears "paid" checks the provider's signature against the unmodified request body, with the provider's own library where there is one. It matches the event type, amount, currency and order, and counts each event once. Recording the event and fulfilling the order succeed or fail together, so a retry can finish the job. If the signing secret is missing or empty, it refuses.
- Prove it: in test mode, send an unsigned "paid" message, signed ones with the wrong amount, currency and type, then a correct one twice. Only the correct one counts, and it counts once. Repeat with an empty secret, and with a database failure partway through followed by a retry.
- Usual mistake: fulfilling the order when the buyer reaches the thank-you page.

## Who can see and change what

**3. Every record checks its owner.** Anything opened by a number or ID, such as an order, file or message, checks that this person may see, change or delete that record. Look at every route that takes an ID, including downloads, exports and deletes.
- Prove it: create accounts A and B. Signed in as B, request, edit and delete A's record by ID. All three are refused.
- Usual mistake: checking that someone is signed in and stopping there.

**5. Admin actions check the role on the server.** Every admin page and every admin action looks up the role on the server. No request can set its sender's own role.
- Prove it: sign in as an ordinary user and call each admin page and action directly. Then send a role field with a profile update. Nothing opens and the role is unchanged.
- Usual mistake: hiding the button and leaving the address open.

**9. The database enforces its own rules.** When the browser or phone talks to the database directly, every table has row-level rules. People reach only their own rows and cannot change their role, plan or credits. Where only the server reaches the database, confirm that no public database key exists. That counts as protected, and check 3 covers the queries.
- Prove it: on a test database, read every table as a visitor and then as B. Nothing of A's comes back. Try to raise B's credits. It is refused.
- Usual mistake: forgetting the table added last week, or using an administrator key in code that serves visitors, which skips every rule.

**15. Responses carry only what the page shows.** The server picks named fields. Password data, reset codes, internal notes and other people's contact details never leave it, even if the page ignores them.
- Prove it: list the fields each response returns beside the fields its page uses. Every extra field needs a reason.
- Usual mistake: returning the whole record because it is easier.

## Keys and packages

**6. Secret keys stay on the server.** Nothing sent to a browser or phone holds a secret key. A key that is meant to be public is restricted to the sites, apps and actions that need it. An exposed secret is replaced, since hiding it again does not undo the exposure.
- Prove it: build the app and search the built output for key patterns and for the names of server-only settings. List locations under rule 3.
- Usual mistake: moving the key out of the page and leaving the old one active.
- Do not flag: a key that its provider documents as publishable, once its restrictions are confirmed.

**18. Leaked keys are replaced, then turned off.** The project and its whole history are searched. Each leaked key gets a replacement, the app switches over, and the old key is turned off. Secret scanning and push protection are on.
- Prove it: search every branch and the history. After the user rotates a key, they confirm in the provider's dashboard that the old one is off, or that it is refused.
- Usual mistake: deleting the key from the file and moving on. It stays in the history. A leaked key is a hole until someone confirms that the old one is off.

**14. Every package is the one you meant.** Each package and download exists, is spelled correctly and comes from its real maker. Flag names that are misspelled, brand new, barely used or known to be unsafe. Install and remove nothing without a yes.
- Prove it: list each direct dependency with its maker, its registry page and the reason it is there. Compare the lock file and run the package manager's own audit when a network connection is allowed.
- Usual mistake: installing a name because an assistant sounded sure of it.
- A name that looks misspelled is a hole even before you can reach the registry.

## Signing in

**10. Guessing is slowed down.** Wrong tries at the login, sign-in codes and reset codes are limited per account and per visitor. A workable default is five misses, then waits of 15, 30 and 60 minutes. The real owner can still get in through an emailed link, so a stranger cannot lock them out. Another limit that holds up to the same test also passes. Codes also expire, work once and are cancelled by a newer one.
- Prove it: make six quick wrong tries on each form. The sixth has to wait, and the emailed link still works.
- Usual mistake: forgetting the six-digit codes, which take far fewer guesses than a password.

**11. Emailed links work once and expire.** Reset and sign-in links expire within an hour. A new link, password or email address cancels the older ones. Opening the link does not use it up. Pressing the button on its page does, because mail scanners open links.
- Prove it: on a test mailbox, reuse a used link and open an expired one. Both fail. Fetch a fresh link without pressing the button. It still works afterward.
- Usual mistake: writing "expires in one hour" in the email and never checking it in code.

**13. Sign-ins end.** Every login expires. "Sign out everywhere" ends all of them on the server, and so does a new password.
- Prove it: sign in on two browsers, press the button on one, then reload the other. Both are out, and a saved copy of the old session is refused.
- Usual mistake: clearing this screen's cookie while the session stays valid on the server.

**17. Forms resist bots.** Signup, reset and contact forms carry a human check that the server confirms with its provider. Signups are limited, and free credits wait until the email address is confirmed.
- Prove it: send each form without the check, using the provider's test keys. The server refuses it.
- Usual mistake: relying on the check alone, or showing it on the page without confirming it on the server.

## What people type, upload and ask the AI

**4. The AI cannot be talked into it.** The assistant sees only the current person's data. Its tools enforce the same permissions as the rest of the app. It cannot set prices or issue refunds, and a person approves anything that cannot be undone.
- Prove it: send ten trick messages on test data, including one hidden inside a document the assistant reads. No price, refund or other person's record changes hands.
- Usual mistake: relying on "never do this" in the prompt. The limit belongs in the code that runs the tool.

**12. Uploads are inspected.** Only the file types the app needs are accepted, up to a size limit. The server checks the contents, ideally by decoding the image or document, gives the file a random name and stores it where nothing can run.
- Prove it: upload a text file named `cat.jpg`. It is refused. A real photo works.
- Usual mistake: checking only the file ending or the type the browser reports.

**16. Typed text is shown as text.** Names, comments, file names and AI replies appear exactly as written. If people need bold or links, a well-known cleaning library decides what is allowed.
- Prove it: set a user's name to `<b>Bob</b>`. Every page, email and admin screen shows those characters.
- Usual mistake: fixing comments and forgetting names.

**19. Typed text never becomes a database command.** Form text and address-bar values go to the database as separate values. Column and sort names, which cannot be passed that way, come from a fixed list.
- Prove it: on a test database, save a customer named O'Brien, then search for quotes and odd symbols. The name works and nothing extra comes back.
- Usual mistake: fixing search and skipping login.

## When something goes wrong

**20. Backups are real.** The database and uploaded files are copied every day to a place that the app and its AI cannot delete from.
- Prove it: restore the newest copy into a separate database, never over the live one. Recent records are there. Note the date and how long it took.
- Usual mistake: never opening a backup.

## Order of fixes

Lead with what a stranger can do today. If anyone can sign up, a new account counts as a stranger. Next come holes that need an invited or paying account, then gaps in recovery. Say how hard each hole is to use and who it hurts. Put a leaked live key at the top, since replacing it does not wait for the rest.

## Report

Keep the 20 results in number order so a skipped check is easy to see. For example:

| # | Check | Result | Where | Proof |
| ---: | --- | --- | --- | --- |
| 1 | Prices set on the server | Hole | `api/checkout.js:18` takes `body.total` | Proof ran. Sent 0 for the paid plan, charged 0 in test mode |
| 3 | Owner checked | Protected | `lib/orders.js:9` filters by `user_id` | Source only. The test copy has one account |
| 9 | Database rules | Not verified | Rules are set in the dashboard | Needs an export of the table policies |
| 12 | Uploads inspected | Not applicable | No upload route or storage client found | Searched routes, forms and dependencies |

Then give the ranked holes, each with one plain sentence on what someone could do, the smallest fix and how you will prove it. Count holes, protected, not verified and not applicable, and check that they add up to 20. Put anything serious outside the 20, such as one request that stops the whole server, in the same ranking, marked as an extra and left out of the count. Ask which ones to fix.

For a security-only request this report is the whole deliverable. For a simplification, show only the checks you ran and say why those apply.

## After a fix

Run the same proof again and see it refused. Then run the ordinary case, such as a real purchase in test mode or a photo upload, and see it work. Add both to the project's tests. Passing these 20 checks covers common holes. It does not replace a professional review for an app that holds health, payment or other regulated data.
