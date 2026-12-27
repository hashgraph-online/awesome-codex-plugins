# Report a LogBrew bug

Use this workflow only when a LogBrew SDK, the `logbrew` CLI, the hosted MCP
server, or a skill has a defect that blocks your task. Do not post security
issues or account problems in a public repository.

1. **Reproduce and confirm.** Run a minimal reproduction to confirm that the
   failure is a defect in a LogBrew SDK, CLI, MCP server, or skill. Rule out
   app code and configuration first.
2. **Search open issues first.** Pick the owning public repository:
   `LogBrewCo/sdk`, `LogBrewCo/cli`, `LogBrewCo/mcp`, or
   `LogBrewCo/observability`. Before drafting a report, search its open
   issues with
   `gh issue list --repo "$REPO" --state open --search "<keywords>"`. Always
   state in your reply that if an open issue already covers the defect, share
   its link instead of opening a duplicate.
3. **Redact secrets and customer data.** Before you show any draft, remove
   API keys, DSNs, OAuth tokens, cookies, email addresses, customer payloads,
   internal hostnames, and local file paths. Replace every removed value,
   including local file paths, with `<redacted>`. Do not use any other
   placeholder.
4. **Fill in the triage fields.** Include the owning repository, package or
   binary version, and runtime and OS. Add minimal reproduction steps,
   expected and actual output with status code, and the sanitized error and
   stack trace.
5. **Ask first.** Show the redacted draft and the target repository to the
   person. Wait for their explicit yes. Never run `gh issue create` or submit
   an issue without approval. After the person approves, run:

```bash
gh issue create --repo "$REPO" --title "$TITLE" --body-file "$BODY_FILE"
```
