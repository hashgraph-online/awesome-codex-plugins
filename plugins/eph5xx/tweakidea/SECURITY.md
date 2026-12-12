# Security Policy

## Supported Versions

Security fixes are applied to the latest release on `main`.

| Version | Supported |
| ------- | --------- |
| 3.x     | Yes       |
| < 3.0   | No        |

## Reporting a Vulnerability

Please report security issues privately using [GitHub Security Advisories](https://github.com/eph5xx/tweakidea/security/advisories/new) instead of opening a public issue.

Include:
- A description of the issue and the affected file(s)
- Steps to reproduce or a minimal proof of concept
- Any suggested fix, if you have one

You can expect an initial response within 7 days.

## Scope

In scope:
- Bundled Python helpers under `skills/tweakidea/scripts/` (`compute.py`, `render_report.py`, `hnsearch.py`, `hnparse.py`)
- HTML/Markdown report rendering templates under `skills/tweakidea/assets/report/` (e.g. XSS or injection via untrusted input)
- The legacy Node installer (`bin/install.js`)
- Prompt injection or unsafe shell-command handling in `skills/tweakidea/SKILL.md` and `skills/tweakidea/references/`
