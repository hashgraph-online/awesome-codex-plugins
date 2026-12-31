# Security

## Report a hole

Please don't open a public issue. Use a
[private security advisory](https://github.com/AltDoug/found-issues/security/advisories/new).
Tell me what can happen, how to do it (a small list or a few commands are ideal) and the
version (`found-issues --version`).

I try to answer within 3 days and to fix a serious hole within 7. I do this in my spare time,
so smaller things can take longer. You get the credit in the changes, unless you don't want it.

Fixes go into the newest version. Version 3 and older get none.

## What counts

- An entry in a list, a file name, a branch or a pull request that makes the program or a hook
  run something, or write outside of the list and its own folders.
- An entry that gets into a session as an instruction, without anybody reading the list. Hooks
  never repeat text from the list.
- A project that you only cloned or downloaded and that changes your settings, switches on
  Auto-fix or Auto-merge, or publishes something. A folder that somebody gives you with its
  `.git` inside is another matter. Git itself already runs commands that such a folder names,
  so open one only if you trust them.
- A pull request that merges itself although one of the conditions in the
  [help](README.md#settings) isn't met.
- Secrets or private folder names in a pull request, a log or the program.

## What the plugin does and doesn't do

- The program runs no model and no code of the project. The two helper agents do run the
  project's tests, with the permissions of your session. They are not a sandbox.
- `fix start`, `fix ship` and `upgrade` talk to your Git server through your own `git` and `gh`.
  A status line asks GitHub now and then what became of a pull request in the list, and no
  other server.
  Nothing else uses the network, and nothing is collected.
- GitHub builds the program from this source. Each release has a proof of that:
  `gh attestation verify found-issues-VERSION.zip --repo AltDoug/found-issues`.
