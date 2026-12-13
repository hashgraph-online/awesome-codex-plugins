# Security policy

ClawGuard is a security tool, so it gets scanned too.

## Reporting a vulnerability

Open a GitHub issue with the smallest config file that reproduces the
behavior. For anything you'd rather not paste publicly, prefer an issue
titled "SEC:" and it will be moved to a private advisory.

The scanner reads untrusted configuration files and never executes what it
scans - that is the design, and it is also the attack surface worth probing:

- **Malformed config files.** A hostile `settings.json`, `mcp.json`, or
  `SKILL.md` should never crash the scan, hang it, or make it print more than
  it reads. Regex catastrophic backtracking is the known risk class; the
  scanners cap input length (300 KB per skill file) for exactly this reason.
- **Parsing.** All parsing is stdlib `JSON.parse` plus regexes; no eval, no
  dynamic require of scanned content.
- **Path handling.** Scanned paths are displayed, not executed; findings
  report paths relative to the scan root.
- **Report output.** Markdown/JSON writers escape nothing by design (reports
  are for humans and CI); do not paste untrusted `--md` output into a shell.
- **The MCP server mode.** `bin/clawguard-mcp.js` speaks JSON-RPC over stdio.
  Malformed frames should produce an error response, not a dead server.

## Threat model notes

- ClawGuard reads files the agent harnesses read. It does not run them. A
  malicious `SKILL.md` is data, not code, to ClawGuard.
- The scanner reports on *configuration* risk (credentials, pins, permissions,
  injection-prone patterns). It does not judge model behavior at runtime.
- False positives are documented per rule (e.g. CG008 can match long hex
  strings); each rule ships a `fix` string explaining the intent. A rule that
  silently misses a pattern you expected is a bug: open an issue with the
  rule id and the config that should have tripped it.

## What is in scope

- The CLI (`bin/clawguard.js`), the rules (`src/rules.js`, `src/scan.js`),
  the probe (`src/probe.js`), the MCP server, and the GitHub Action wrapper.

## What is out of scope

- Findings about what the scanned *agent* does at runtime. ClawGuard judges
  configuration on disk, not model behavior.
- Vulnerabilities in scanned third-party packages (that is what it tells you
  about; it does not fix them).

## Response expectations

Rules live in one file and findings are deterministic, so reproducing a report
takes minutes. Expect a triage comment, not a same-day patch: this is a
side-project scanner maintained between other work.

## Supported versions

| Version | Supported |
| ------- | --------- |
| 0.5.x   | yes       |
| < 0.5   | no        |
