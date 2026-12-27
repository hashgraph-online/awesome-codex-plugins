# Security

## Supported versions

Only the latest release gets security fixes. The fix for a problem is always
a new release.

## Reporting a problem

Please don't put details of a security problem in a public issue. Open an
[issue](https://github.com/hulagerushikesh/attachment-memory/issues) that says
only that you have a security report, and the maintainer will arrange a
private way to receive it.

Never include a real password, key, token or private note in a report. A
made-up example is enough.

Reports that matter most here:

- a secret that gets into a saved note,
- a note, or anything else, leaving your computer,
- a program file that runs without matching its checksum,
- notes from one project shown in another without a search of all projects.

## How it protects you

- Notes stay in one file on your computer. [PRIVACY.md](https://github.com/hulagerushikesh/attachment-memory/blob/main/PRIVACY.md)
  lists what is stored and the only two moments the network is used.
- The plugin checks the program file against a checksum written into the
  plugin itself, not one downloaded with it, before it is used. The installer
  checks it against the release's published checksum.
- Every note is checked for secret-looking text before it is saved. This
  check can't recognise every password.

The keys and passwords in this project's tests are made up. They are there to
prove that secrets are removed.
