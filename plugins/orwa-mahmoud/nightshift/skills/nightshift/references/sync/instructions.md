# What sync-to-repo copies, and how

The agent follows this page each time you run `/nightshift:sync-to-repo`. The project's own copy is
`.nightshift/sync-to-repo.md`, and it is yours: change a line, take one out, or write the whole page anew in your
own words. What you say when you run the command wins for that time.

Some things do not depend on this page: only what somebody approved is copied, nothing private is, no owner's name is
guessed, nothing is written before your yes, and a teammate's edit is never overwritten without asking you.

## What to copy

- **Decisions:** yes, each with its owner.
- **Plans:** no.
- **Receipts:** no.

Write yes beside plans or receipts to copy them too, or say which: "yes, the finished ones".

## What is worth copying

- **A decision**, when a teammate who does not know it could undo it or decide it again: what the product does or will
  not do, what it promises its users, how data is stored and kept safe, a protocol or an interface, a dependency, a
  rule everyone's work follows. Leave out the small ones: a wording, a default of one screen, how one bug was fixed,
  and how a shift was planned (its depth, agents, checks, commits).
- **A plan or a receipt**, when its work changes what the product does or how it is built. Leave out upkeep, such as an
  update of a dependency or a small fix.

## Where it goes

One page for each kind, newest first:

- decisions: `docs/decisions.md`
- plans: `docs/plans.md`
- receipts: `docs/delivered.md`

## What a page looks like

Decisions. `Rejected:` is there only where it helps the reader, such as an option they are likely to propose again:

~~~markdown
Copied from Nightshift, the tool that keeps our decisions. To change one, ask its owner, the person named under its title.

# Decisions

## <what was decided, as a short title>

<the owner's name> · <YYYY-MM-DD>

<what was chosen, in one or two sentences>

Why: <the reason, in one line>

Rejected: <the option, and why not>
~~~

Plans:

~~~markdown
Copied from Nightshift, the tool that keeps our plans. To change one, ask its owner, the person named under its title.

# Plans

## <what the plan is for, as a short title>

<the name of the person who approved or started it> · <YYYY-MM-DD> · <waiting, in work or finished>

Why: <the reason, in one or two sentences>

- <what will be different when it is done, one line for each part>
~~~

Receipts:

~~~markdown
Copied from Nightshift, the tool that keeps our receipts of finished work. To ask about one, ask the person named under its title.

# Delivered

## <what was delivered, as a short title>

<the name of the person who started the work> · <YYYY-MM-DD> · <the commits or the pull request>

<what changed for the people who use it, in one or two sentences>

Checked: <what was checked, with the result, and what was not>
~~~
