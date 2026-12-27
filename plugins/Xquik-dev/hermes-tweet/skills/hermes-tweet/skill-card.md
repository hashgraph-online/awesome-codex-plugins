# Skill card

This is a public self-assessment, not NVIDIA verification.

Never claim NVIDIA verification without a clean SkillSpector scan report. The
release also needs Tier-3 eval data, `BENCHMARK.md`, `skill.oms.sig`, and
signature verification steps.

## Owner

- Published by Xquik.
- **Repository.** https://github.com/Xquik-dev/hermes-tweet
- Licensed under MIT.
- **Version.** 0.1.18
- **Primary Skill.** `SKILL.md`

## Use case

Hermes Tweet lets Hermes Agent users discover X (Twitter) endpoints and run
authenticated reads. It also runs explicitly approved workflow actions through
bundled Hermes Tweet tools.

Use it for these tasks.

- Searching tweets, reading tweet details, replies, and user profiles.
- Previewing posts, replies, follows, DMs, monitors, and webhooks. It also
  previews extraction jobs, media workflows, and giveaway draws.
- Keeping X/Twitter automation inside catalog-listed Xquik API routes.

Never use it for account connection, re-authentication, billing, or credit
top-ups. It also excludes support tickets and direct HTTP fallbacks.

## Inputs and configuration

- **Required configuration.** Set `XQUIK_API_KEY` in the runtime
  environment. Never request, echo, log, or store the value.
- **Action gate.** Set `HERMES_TWEET_ENABLE_ACTIONS=true` before
  write-capable tool calls.
- **Project plugin gate.** Set `HERMES_ENABLE_PROJECT_PLUGINS=true` for
  trusted local Hermes project plugin loading.
- **User input.** Accept natural language, endpoint choices, and explicit action
  payload approval.

## Capabilities

- **Tools.** `tweet_explore`, `tweet_read`, and `tweet_action`.
- **Network.** Required only through catalog-listed Xquik API routes reached by
  those tools.
- **Shell.** Not required for normal operation. Use Hermes CLI commands only for
  installation and registry diagnostics.
- **Files.** Not required for normal operation. Never write reports,
  credentials, logs, screenshots, or cached payloads. Only write files for an
  explicit export workflow.
- **MCP.** Not required.

## Outputs

- Endpoint recommendations from `tweet_explore`.
- Concise summaries of authenticated read results from `tweet_read`.
- Action previews, JSON-like payloads, and post-call summaries for
  user-approved `tweet_action` calls.
- Troubleshooting guidance for missing configuration or disabled action gates.

## Side effects

- `tweet_explore` has no external side effects.
- `tweet_read` performs authenticated reads.
- `tweet_action` changes account or workflow state only with explicit user
  approval. The action gate must also be enabled.

## Known risks and mitigations

- **Broad requests.** Start with `tweet_explore`, prefer `tweet_read`, and require a
  user-approved endpoint plus payload before `tweet_action`.
- **Exposed secrets.** Ask only whether environment variables exist, never key
  values. Never put credentials in tool arguments.
- **Guessed endpoints.** Accept only catalog-listed `/api/v1/...` paths. Reject direct
  HTTP fallbacks.
- **Account changes.** Keep `HERMES_TWEET_ENABLE_ACTIONS=false` by default. Summarize
  side effects before any account-changing call.

## Release trust gate

Complete these steps before a broad enterprise release or any NVIDIA-verified
claim.

1. Run SkillSpector against the complete skill directory.
2. Resolve critical or high findings.
3. Add Tier-3 eval data and `BENCHMARK.md` for the reviewed release.
4. Sign the exact reviewed skill directory and publish `skill.oms.sig`.
5. Verify the published directory with the expected certificate chain.

## References

- `SKILL.md`
- `README.md`
- `after-install.md`
- `SECURITY.md`
