---
name: adopt
description: Take over an existing codebase that nicodeen never planned. List what the product does today, one area at a time and the riskiest first, tie each behavior to its code and to a test that fails without it, and hold later work to that list. Use when asked to take over, adopt or onboard onto an existing, inherited or legacy codebase, to write down what it does today before changing it, or to go on with a take-over. Not for explaining code to a person (explain-code), splitting a brief (project) or resuming a plan (nicodeen).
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

# Take over a codebase

Write down what this code already does, one area at a time, and tie each line to its code and to a test that fails
without it. The result is an ordinary nicodeen project, which Plan, Cleanup and the ledger work on like any other.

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

## 1. See what there is

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" adopt check --target-dir "{target_dir}" --pretty
python3 "{plugin_root}/scripts/zagrosi_skills.py" adopt survey --target-dir "{target_dir}" --pretty
```

If `check` finds an adopted area, [settle what it lists](references/keep-it-true.md), then take over the next. `survey`
only reads code. It lists pages, routes, commands, jobs, queues, webhooks, tables and a library's public functions in
suggested areas, riskiest first: money, lost data, sign-in, changed often, named by no test.

Read the README and turn the suggestions into 5 to 12 areas named as the product's people would, such as “checkout”, never
“middleware”. Show them with their risks and ask what is wrong or missing. Note them all, then begin only the first, or
the one the user picks:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" adopt area 'cart=/api/cart,src/cart/**,table Cart*' 'sign-in=/login' --later --target-dir "{target_dir}" --pretty
python3 "{plugin_root}/scripts/zagrosi_skills.py" adopt area cart --target-dir "{target_dir}" --pretty
```

An address covers all below it, a command its subcommands. `docs/product/requirements.md` holds the sentences,
`01-cart/spec.md` where each one lives; an existing nicodeen project folder takes both.

## 2. Write down what it does

Follow each way in from its middleware to its end: who may use it, what it refuses, stores, sends and returns. Write a
requirement for each thing that people would miss, about 5 to 15 an area, in [this format](references/area-format.md):

> - REQ-CART-01: A guest can hold ten of one product; asking for more answers `400` and leaves the cart as it was.

- **Write what you read or saw happen.** If the code leaves a doubt, try it in a local copy with made-up data, or ask.
- **What looks wrong is no requirement,** even if a test expects it. List it under Odd behavior. Don't fix it yet.
- **Cite the lines that decide it,** and the one that calls them, not the whole file.
- **Name the test that would fail,** if you find one. Otherwise write `Proof: none` and why.
- What isn't worth a sentence goes under Left out, with the reason.

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" adopt record --area 01-cart --target-dir "{target_dir}" --pretty
```

This ties each sentence to its code and writes a rule: later plans and reviews keep the behavior or ask the user. Put right
what it lists. Then show the user the sentences and oddities in one message. Ask what is wrong, and which oddity to keep,
fix or drop; write their words into its row.

## 3. Prove it

Find out what the tests reach before you run them: never a live database, account or paid service. Then run this in the
background, and [read what it says](references/prove.md):

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" adopt prove --area 01-cart --budget 1800 --target-dir "{target_dir}" --pretty -- npm test -- "{tests}"
```

In a copy, it breaks the cited code line by line and records which breaks the cited tests notice. Each break costs a
run, so give the fastest command. Leave `{tests}` as it is: it stands for the test files that a requirement cites.

Write the missing tests, the costliest behavior first, in the project's own suite and as [Write tests](../write-tests/SKILL.md)
says, but expecting what the code does today. A new test that fails has found an oddity: list it before you change the
test. Name the tests in the spec and prove again. If a behavior can't be tested without changing the product, ask first.

## 4. Keep its structure

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" adopt structure --target-dir "{target_dir}" --pretty
```

It lists what the code keeps to, such as one folder alone using the database, and the places that don't. Show the user the
few that a newcomer has to know. `--confirm ID` makes a rule of each one they mean.

## 5. Report

Lead with what can no longer break unnoticed, in the user's words. Then say how many behaviors are listed and proven, what
you left out, which oddities wait and which area is next. Never call the list complete, or an unproven behavior safe.
`docs/product` and `.nicodeen/rules` belong in Git.

To change what an adopted area does, or once its code has moved on, follow [Keep it true](references/keep-it-true.md).
