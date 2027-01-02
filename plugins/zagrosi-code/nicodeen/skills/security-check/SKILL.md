---
name: security-check
description: Check an app for security holes before launch, such as leaked keys, open databases, missing access checks and unlimited paid calls, by trying every route as a stranger and as another customer in a local copy, then fix what is open with a test. Use when asked for a security check or audit, whether an app is safe to launch or ready for real users, or to find leaked secrets or exposed data. Not for reviewing one change (review) or a running site you don't own.
license: MIT
allowed-tools:
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" team status *)
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" status *)
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" next-section *)
  - Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" team status *)
  - Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" status *)
  - Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" next-section *)
  - Bash(py -3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" team status *)
  - Bash(py -3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" status *)
  - Bash(py -3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" next-section *)
---

# Security check before launch

Most holes in quickly built apps are not clever: nobody asked for a check, so there is none. Find every way in, try each
one as someone who should be refused, and fix what lets them through.

For a Git target, run nicodeen’s `team status --target-dir "{target_dir}"` before changing files and, unless it
reports `unconfigured`, follow [team coordination](../nicodeen/references/collaboration.md).

Resolve `plugin_root` to an absolute path: the plugin folder two levels above this skill's, holding
`scripts/zagrosi_skills.py`, never the target repo. Claude Code fills it in here: `${CLAUDE_PLUGIN_ROOT}`. If that
is still literal text, derive the path; no such shell variable exists. Without `scripts/zagrosi_skills.py` there,
use `~/nicodeen`; without that too, stop and ask the user to install nicodeen
(https://github.com/zagrosi-code/nicodeen#install) or to let you
`git clone https://github.com/zagrosi-code/nicodeen ~/nicodeen`. Run the helper, returned argv included, as
`python3 "{plugin_root}/scripts/zagrosi_skills.py"` (Python 3.11+, `python` or `py -3` on Windows), the form host
pre-approvals match. Under `run_workflow.py`, use its supplied Python.

## 1. List every way in

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" security-scan --target-dir "{target_dir}" --sheet --pretty
```

It only reads code, and writes one row per route, reachable table and lead to `.nicodeen/security/check.md`, which Git ignores.
Each row is a question, not a verdict. List routes it has “Not looked at” with the framework's own command and add rows.
Open each check, first those that “may let everyone through”: does it really ask? Read the project's notes on who may do
what, then tell the user what you found, worst first. `leftovers --all` adds stand-ins and test data that would go live.

**Stop before running anything** if it says that starting the project touches a live service: wait until the user names a
throwaway copy. Never try a key, a payment or a request against production or a site the user doesn't own.

**A secret in Git or in the browser is already out.** Say which kind and where, never its value. The user replaces it at
its issuer now; deleting the line fixes nothing.

## 2. Try each one

Start a local copy with accounts A and B, one of each lower role, and nobody signed in. Put a marker only A should see
in each of A's records. Write every try as a test in the project's own suite, so the next change can't reopen it:

- **As a stranger,** call each route that isn't meant for everyone.
- **As B,** ask with A's id wherever a route takes one: read, change and delete.
- **With a lower role,** call what only an admin should.
- **Judge by the data, not the status.** A read fails if A's marker comes back; a write counts only when A's record
  has changed.
- **Tables a browser reaches directly:** ask with the public key, signed out and as B, around the app.
- **Webhooks:** send one unsigned, then the same one twice. The price comes from the server, never the request.
- **Sign-in, sign-up, email and paid calls:** repeat them against a stub until something refuses.
- **Settings:** start the production build without its secrets. It should refuse, not fall back to a default.

Then give a fresh `reviewer` the rows with no owner in sight, without your conclusions, and ask for each: “Which line stops
signed-in B from reading or changing A's record?” No line means no check.

## 3. Fix what is open

Take other people's data first, then money, then the rest. Keep the failing test, make the smallest fix at the
place every route shares, such as middleware, a query that names the owner or a row rule, and run the test and the suite.
Never loosen a check to make a test pass. Fixing is part of the job unless the user asked only for a report; a schema
change on a database that holds people's data needs their yes.

Fill in each row's verdict and what shows it, then run the scan again until nothing is unanswered. It checks that the
tests you name exist, and asks again about code that changed since.

## 4. Ask what code can't show

Ask the user all of these at once:

- When was a backup last restored, and where to?
- Does every paid service have a hard spending cap?
- Who hears about an error in production?
- Which keys on this computer, within an agent's reach, can delete production or its backups?
- Who can take a release back, and how long does it take?

For the fourth, offer the [guard](../guardrails/SKILL.md), which refuses commands that wipe remote data.

## 5. Report

Lead with the verdict for this commit: what is still open, what was fixed with its test, what could not be tried and why,
and what the user said, with the date. Never write “secure” or a score: this covers the ways in that were found, not
code nobody read, other people's services or the live site. Name what a specialist should still look at when the app
holds health data, money or children's data.

Run it again before the next launch: it asks only about new ways in and changed code.
