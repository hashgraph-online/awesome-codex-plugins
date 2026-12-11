# Security policy

## Reporting a vulnerability

Report a vulnerability privately through GitHub: open the repository's **Security** tab and choose **Report a vulnerability** ([direct link](https://github.com/khasky/silverback/security/advisories/new)). Do not open a public issue for it.

Useful reports name the agent and its version, the operating system and shell, the hook or rule involved, and a command or prompt that reproduces the problem.

## Scope

- The hooks in `hooks/` and the manifests that wire them: a command one of the guards should block or ask about but lets through, a hook that runs code or reads files it should not, or a manifest that loads the plugin from an unexpected path.
- The switch file `~/.silverback/guard` and the state files under `~/.silverback/`, when an agent can change them without the user.
- Rules in `AGENTS.md` or `rules/` that would lead an agent to leak a secret or weaken a security control.

The guards are a safety net for an agent's own mistakes, not a sandbox: a command written to evade pattern matching is a known limit, and a report of one is still welcome when it shows a pattern worth adding.

## Supported versions

Fixes land on `main` and ship in the next release; older releases get no backports.
