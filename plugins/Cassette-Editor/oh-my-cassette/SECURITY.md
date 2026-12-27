# Security policy

## Reporting a vulnerability

Report vulnerabilities privately through [GitHub private vulnerability reporting](https://github.com/Cassette-Editor/oh-my-cassette/security/advisories/new), not a public issue. We acknowledge a report within three working days and coordinate the fix and its disclosure with you.

## Supported versions

| Version | Supported |
| --- | --- |
| Latest release (plugin and PyPI) | Yes: fixes ship in the latest release |
| 0.7.x and earlier | No: their cloud service is retired; update the plugin |

## Trust boundaries

This repository ships no program that handles your data. The host manifests run the Cassette desktop
app's `cassette-mcp` command by name, with no arguments and no shell or wrapper in between. Each start of
the app (0.4.0 or later, on a Mac or Linux) copies its launcher beside its socket and links
`~/.local/bin/cassette-mcp` to that copy, so the host finds it on its `PATH` wherever the app is installed,
and starts the launcher as its own child: the launcher's parent process is the host itself.

That matters because of how Cassette admits programs. The launcher relays the host's stdio to the app's
Unix socket (mode 600, in a folder only the user opens). The app reads the process at the other end from
the kernel (resolving the `PATH` link to the launcher's copy) and, for its launcher, stands its parent in
for it: the first time a program connects, the app asks the user whether it may use the tools, and
remembers the answer, a refusal too. A program signed on a Mac is remembered by its team and identifier,
any other by its executable's path; Cassette's Settings › Advanced lists them, and removing one there
disconnects it. A wrapper between the host and the launcher would be the program asked about, and
allowing it would let every program that runs through the same wrapper or interpreter in. Do not start
the launcher through one.

Everything past the launcher is Cassette's: the tools, their descriptions and instructions, the account
they act as, the files they import and the exports they save. A report about the app, its tools or the
service belongs to Cassette, not here. The host runs whatever `cassette-mcp` its `PATH` names first, as
it does for any command, so keep the folders on your `PATH` writable only by you.

## The retired PyPI package

`oh-my-cassette` on PyPI serves one static status tool over stdio, with no network access. It keeps,
reads and deletes no credentials: signing in and out is the Cassette app's. Earlier versions saved a
grant for the retired service, which no longer honors it, in the keyring under the services
`oh-my-cassette.oauth` and `oh-my-cassette.provider-key` (the latter holding the user's own OpenAI key,
if they saved one), and `connection.json` in `~/.config/oh-my-cassette`; the README's upgrade section
shows how to delete them.

## Agent skill

The bundled skill (`skills/cassette-video-edit`) lets an agent offer Cassette for a video-editing
request even when the user does not name it. Before the first import in a conversation where the user
did not ask for Cassette, it tells the user that the named files go into a Cassette project. It passes
only absolute paths of files the user named or that sit in the workspace, and never searches the
filesystem for media.
