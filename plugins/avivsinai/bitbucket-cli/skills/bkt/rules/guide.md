# Bitbucket CLI (bkt)

`bkt` is a unified CLI for **Bitbucket Data Center** and **Bitbucket Cloud**. It mirrors `gh` ergonomics and provides structured JSON/YAML output for automation.

## Before You Start

**1. Verify installation** — always check before running any `bkt` command:

```bash
bkt --version
```

If not installed:

| Platform | Command |
|----------|---------|
| macOS/Linux | `brew install bitbucket-cli` (Homebrew core) or `brew install avivsinai/tap/bitbucket-cli` (signed release binary); install only one |
| Windows | `winget install AvivSinai.Bitbucket-CLI`, or `scoop bucket add avivsinai https://github.com/avivsinai/scoop-bucket && scoop install bitbucket-cli` |
| Go | `go install github.com/avivsinai/bitbucket-cli/cmd/bkt@latest` |
| Binary | Download from [GitHub Releases](https://github.com/avivsinai/bitbucket-cli/releases) |

**2. Check authentication** — most commands require an active session:

```bash
bkt auth status
```

**Bitbucket Cloud Token Requirements:**
- Create an "API token with scopes" (not a general API token)
- Select **Bitbucket** as the application
- Required scope: **Account: Read** (`read:user:bitbucket`)
- Additional scopes as needed: Repositories (Admin for `bkt repo create`), Pull requests, Pipelines, Webhooks

For config-free use in containers and CI pipelines, see [headless authentication](headless.md).

Never ask for a token in chat, print it, or include it in command arguments. Choose the login method for the environment.

**Interactive login.** The user runs one of these commands in their own terminal and enters the PAT or API token at the hidden prompt when requested.

```bash
# Data Center — enter the PAT at the prompt
bkt auth login https://bitbucket.example.com --username alice

# Bitbucket Cloud — OAuth (opens the browser; no setup needed)
bkt auth login https://bitbucket.org --kind cloud --web

# Bitbucket Cloud — API token (--web-token opens Atlassian's token creation page)
bkt auth login https://bitbucket.org --kind cloud --web-token
```

**Automated token login.** To save a Data Center login without a terminal, use `--with-token` to read the PAT from standard input. This Bash example assumes a secret mounted by the runner and an available OS keychain. Pass the file directly to the trusted host's login command without displaying its contents.

```bash
bkt auth login https://bitbucket.example.com --username alice --with-token < /run/secrets/bitbucket_pat
```

**CI without a saved login.** If the runner injects `BKT_TOKEN`, set `BKT_HOST` for the matching server and run the requested command directly. Skip `bkt auth login` as described in [headless authentication](headless.md).

**3. Set up a context** — contexts bind a host to a project/workspace and optional default repo, so you don't repeat flags on every command:

```bash
# Data Center
bkt context create dc-prod --host bitbucket.example.com --project ABC --set-active

# Cloud
bkt context create cloud-team --host api.bitbucket.org --workspace myteam --set-active
```

## Platform Awareness

Some commands are **Data Center only** or **Cloud only** — check the command reference for `*(DC)*` and `*(Cloud)*` badges. Key splits:

| Feature | Data Center | Cloud |
|---------|:-----------:|:-----:|
| Pull requests | yes | yes |
| Repositories | yes | yes |
| Branches (list) | yes | yes |
| Branches (create/delete/protect) | yes | — |
| Issues | — | — (removed by Atlassian; use Jira) |
| Pipelines | — | yes |
| Permissions | yes | — |
| Webhooks | yes | yes |
| Pull request tasks and inline task anchors | yes | yes |
| Auto-merge, reactions | yes | — |
| Variables | — | yes |
| Skill search | — | yes |

When a user's context is DC, do not suggest Cloud-only commands (and vice versa). If the platform is unknown, ask or check with `bkt auth status`.

## Common Workflows

### Create a PR from the current branch

```bash
bkt pr create --title "feat: add caching" --target main
```

Source branch, title, and target default to sensible values from git state. Add `--draft` for work-in-progress, `--reviewer alice` to request review.

### Review cycle

```bash
bkt pr checks 42 --wait          # Wait for CI to pass
bkt pr approve 42                # Approve
bkt pr merge 42                  # Merge (closes source branch by default)
```

### Checkout a colleague's PR locally

```bash
bkt pr checkout 42               # Creates pr/42 branch
```

### Structured output for scripting

Use `--jq` to filter structured output. It implies JSON when no output format
flag is set. With an explicit output format flag, select `--json` or `--format json`.

```bash
bkt pr list --mine --jq '.pull_requests[].title'
```

### Raw API escape hatch

For endpoints without a dedicated command:

```bash
bkt api /rest/api/1.0/projects --param limit=100 --json
```

### Search for Agent Skills in Bitbucket Cloud

```bash
bkt skill search "code review"
bkt skill search "review repo:agent-skills" --workspace myteam --json
```

Search is workspace-scoped and returns only `SKILL.md` files. It is not
available for Bitbucket Data Center because Data Center has no public workspace
code-search API. Atlassian has announced that the [Cloud code-search REST
endpoint](https://developer.atlassian.com/cloud/bitbucket/rest/api-group-other-operations/#api-workspaces-workspace-search-code-get)
will be deprecated on November 1, 2026.

## Global Flags

Every command accepts these inherited flags:

| Flag | Short | Purpose |
|------|-------|---------|
| `--context` | `-c` | Use a specific named context |
| `--json` | | JSON output |
| `--yaml` | | YAML output |
| `--jq` | | Apply a jq expression (implies JSON when no output format flag is set) |
| `--template` | | Render with Go template |

## References

- [headless / env vars](headless.md) — Config-free CI/container auth (BKT_TOKEN, BKT_HOST) and full env var reference

<!-- auto-generated by cmd/docgen — do not edit below this line -->

- [admin](admin.md) — Administrative operations for Bitbucket *(DC)*
- [auth](auth.md) — Manage Bitbucket authentication credentials
- [branch](branch.md) — Inspect and manage branches
- [commit](commit.md) — Work with commits
- [context](context.md) — Manage Bitbucket CLI contexts
- [extension](extension.md) — Manage bkt CLI extensions
- [mcp](mcp.md) — Model Context Protocol server for agents
- [perms](perms.md) — Manage Bitbucket permissions *(DC)*
- [pipeline](pipeline.md) — Run and inspect Bitbucket Cloud pipelines *(Cloud)*
- [pr](pr.md) — Manage pull requests
- [project](project.md) — Work with Bitbucket projects *(DC)*
- [repo](repo.md) — Work with Bitbucket repositories
- [skill](skill.md) — Install and manage agent skills
- [status](status.md) — Inspect commit and pull request statuses
- [variable](variable.md) — Manage pipeline variables *(Cloud)*
- [webhook](webhook.md) — Manage Bitbucket webhooks
- [other](other.md) — api

<!-- end auto-generated -->
