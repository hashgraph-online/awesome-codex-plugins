# Worklittle Jobs MCP

Worklittle is a free job search API and MCP server that lets AI agents search 7.5M+ open jobs from over 52,000 company career pages and apply to them for the user.

- Remote MCP (Streamable HTTP): `https://mcp.worklittle.com/`
- Search needs no sign-in and no API key
- Every job links to the employer's own posting, and the catalog refreshes hourly
- With the person's permission, agents apply, write resumes and cover letters, and track applications

[Listed in Awesome MCP Servers](https://github.com/Sagargupta16/awesome-mcp-servers) · [Docs](https://docs.worklittle.com/mcp) · [Privacy](https://worklittle.com/privacy)

## Tools

| Tool | What it does | Sign-in |
| --- | --- | --- |
| `search_jobs` | Search by role, place, distance, pay, remote, job type and visa sponsorship | No |
| `get_job_details` | Full description, pay and the employer's apply link for one job | No |
| `search_companies` | Find companies and their open jobs | No |
| `get_market_overview` | Job counts, remote share, top employers and pay ranges for a role or place | No |
| `create_resume`, `create_cover_letter` | Write a resume or cover letter tailored to a job | Yes |
| `get_my_profile`, `update_my_profile` | Read or update the person's job profile | Yes |
| `apply_for_job`, `check_application_status`, `stop_application` | Submit an application for the person, follow it, or stop it | Yes |
| `list_applications`, `update_application`, `add_applied_job` | Track the person's applications | Yes |
| `create_sign_in_link`, `logout_connected_account` | Connect or disconnect the person's Worklittle account | n/a |

Every tool carries MCP annotations (`readOnlyHint`, `destructiveHint`) so clients can ask before write actions.

## What is free

- Searching jobs, job details, companies and market data is free with no account.
- A Worklittle account is free and is needed for the profile, resumes, cover letters and applications.

## Connect

Any client that supports remote MCP takes the URL `https://mcp.worklittle.com/`. Search works with no headers. To act for a person, sign in with OAuth when the client asks, or send a Worklittle API key from [worklittle.com/settings](https://worklittle.com/settings) as `Authorization: Bearer sk-wl-api01-...`.

### Claude Code

```bash
claude mcp add --transport http worklittle https://mcp.worklittle.com/
```

### Codex

```bash
codex mcp add worklittle --url https://mcp.worklittle.com/
```

or install the plugin, which adds the server and the job skills:

```bash
codex plugin marketplace add worklittle/jobs-mcp
codex plugin add worklittle-jobs@worklittle
```

### Gemini CLI

```bash
gemini extensions install https://github.com/worklittle/jobs-mcp
```

or

```bash
gemini mcp add --transport http worklittle https://mcp.worklittle.com/
```

### Hermes Agent

Add this to `~/.hermes/config.yaml`, then run `hermes mcp test worklittle` and `/reload mcp` in a session.

```yaml
mcp_servers:
  worklittle:
    url: "https://mcp.worklittle.com/"
    # Optional, to apply and manage applications for the person:
    # auth: oauth
```

Use case: ask Hermes "find remote support jobs paying over $25 an hour that sponsor visas" from Telegram or Discord, then "apply to the first two" once your account is connected.

### OpenClaw

```bash
openclaw mcp set worklittle '{"url":"https://mcp.worklittle.com/","transport":"streamable-http"}'
openclaw mcp probe worklittle --json
```

Use case: an OpenClaw agent that checks for new jobs matching your profile each morning and sends you the best ones.

### Cursor, VS Code, ChatGPT, Claude

Add `https://mcp.worklittle.com/` as a custom connector or MCP server. One-click links for each client: [docs.worklittle.com/mcp](https://docs.worklittle.com/mcp).

## How applying works

- `apply_for_job` submits a real application on the employer's own form, using the person's Worklittle profile and resume.
- It needs the person's connected account. Agents should confirm the job with the person before calling it.
- The person can follow every application with `check_application_status` and stop it with `stop_application`.

## Where the data comes from

Listings come from public employer career pages and the applicant tracking systems employers use. Each job links to the employer's posting, and closed jobs leave the catalog. Pay, visa sponsorship and other details come from the posting itself. Worklittle is not the employer or a recruiter, so check the employer's posting before relying on those details.

## Security and privacy

- This repository holds client manifests, skills and setup files. It holds no keys or secrets.
- The server runs on Cloudflare at `mcp.worklittle.com`. Signed-out calls can read public job data only.
- OAuth tokens and API keys act for one Worklittle account, and the person can sign out with `logout_connected_account` or revoke keys in [Settings](https://worklittle.com/settings).
- How account data is kept and deleted: [worklittle.com/privacy](https://worklittle.com/privacy).
- Maintained by Worklittle. Security reports: security@worklittle.com ([SECURITY.md](SECURITY.md)).

## Files in this repo

- Official MCP Registry: `server.json` (`io.github.worklittle/jobs`)
- Claude plugin: `.claude-plugin/plugin.json`
- Codex plugin: `.codex-plugin/plugin.json` and `.agents/plugins/marketplace.json`
- Cursor plugin: `.cursor-plugin/` and `mcp.json`
- Gemini CLI extension: `gemini-extension.json`
- Agent skills: `skills/` (`npx skills add worklittle/jobs-mcp`)
- Glama: `glama.json`

Validate the Cursor plugin template with `node scripts/validate-template.mjs`.

## More ways to use Worklittle

- REST API: `https://api.worklittle.com` ([docs](https://docs.worklittle.com))
- SDKs: `npm install worklittle`, `pip install worklittle`
- Worklittle Business: an applicant tracking and HR system with its own API and MCP tools for posting jobs, moving candidates through stages, interviews, offers and employees ([worklittle.com/business](https://worklittle.com/business))

## License

MIT
