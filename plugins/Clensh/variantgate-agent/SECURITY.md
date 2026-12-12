# Security policy

## Reporting a vulnerability

Email **support@variantgate.com** with "Security" in the subject. Include what you found, how to reproduce it and the version (the `variantgate-agent-<version>.tgz` a hook runs, or the `variantgate` PyPI version). Please do not open a public issue for a vulnerability.

We answer within three working days and tell you when a fix ships.

## Supported versions

Only the latest release is supported. The Claude Code plugin runs its hook from `integrations/claude-code/hooks/variantgate.mjs`, one file bundled from `packages/agent/src` in the same commit by `scripts/build-hook-runner.mjs` (`npm i rolldown@1.2.18 && node scripts/build-hook-runner.mjs . out.mjs` rebuilds it for comparison), so it downloads nothing when it runs. The other hooks still run a pinned version through `npx`; a version that is no longer built is served as the newest one.

## What the clients send

The clients and hooks send the approvals API (`https://api.variantgate.com` unless you set `VARIANTGATE_API_URL`) the action, a summary and the call's arguments, such as a shell command and its working folder. They authenticate with an agent key from `VARIANTGATE_KEY` or the file `variantgate login` writes, and never print or log it. An agent key can ask about its own requests only: it cannot list or decide requests or change rules.

## Failure behaviour

A no, an expired request, no answer in time, a missing key or an approvals service that cannot be reached blocks the call. A hook that cannot start at all (for example, `npx` cannot fetch the package) is handled by the agent tool itself, and some tools then run the call; install the package for a hook that needs no download to start.
