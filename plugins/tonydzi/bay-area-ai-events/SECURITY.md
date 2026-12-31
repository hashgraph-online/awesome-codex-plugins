# Security policy

## Reporting a vulnerability

Please report security issues privately through a GitHub security advisory:
open https://github.com/tonydzi/bay-area-ai-events/security/advisories/new
(repository tab **Security** → **Report a vulnerability**). Do not open a public issue for a vulnerability.
You should get a first answer within 7 days.

## What this tool touches

- **Network:** only HTTP GET requests to public feeds listed in `sources.json` (a public Google Sheet CSV export,
  public Luma calendar ICS feeds, public JSON event feeds). No logins, no cookies, no bot-protection bypass.
- **Credentials:** none. The tool reads no API keys, tokens or passwords and needs no account.
- **Files:** it writes only the local files you name (`--out` ICS, optional `--json`) and reads the `--exclude`
  ICS files and the `sources.json` you point it to.
- **Calendar accounts:** never touched. Importing the ICS into a calendar is a manual step.

Relevant reports include, for example: a crafted feed or ICS input that makes the tool write outside the named
output file, execute code, or produce an ICS that injects unintended properties into a calendar.

## Supported versions

Only the latest commit on `main` is supported.
