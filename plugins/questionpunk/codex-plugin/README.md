# QuestionPunk for Codex

Start with a change you are about to ship. Ask “Read this diff and propose three usability tasks with observable success criteria. Show me the plan before running anything.” A plan needs no sign-in and uses no QuestionPunk credits.

Before sign-in, you can also ask for a survey draft. The bundled `questionpunk-start` server at `https://mcp.questionpunk.com/start` turns it into a guest link. Anyone with the link can see the draft. Leave sensitive information out.

## Connect your account

To save drafts, run a test or read results, add the hosted account server once and sign in through the browser.

```sh
codex mcp add questionpunk --url https://app.questionpunk.com/api/v1
codex mcp login questionpunk
```

Start a new Codex chat and ask “Which QuestionPunk account am I using?” If only guest links are available, check `codex mcp list` and sign in again. The account server is configured separately because some Codex versions expose only part of a bundled server's tools.

## Try a preview

Use a public preview with test data. AI walkthroughs use credits and leave the study unpublished. A test for real participants publishes a live link on request. A participant link does not recruit anyone.

- “Have three AI personas try finding the invite form on this preview. Stop before sending. Leave the study unpublished.”
- “Repeat the same tasks on this new build. Compare the two run IDs and show which tasks improved.”
- “Summarize completed participant responses with sample sizes and supporting quotes. Keep AI findings separate.”

Find installation steps, permissions and support in the [repository README](https://github.com/questionpunk/codex-plugin#readme).

## Connection for this build

MCP endpoint: https://app.questionpunk.com/api/v1

QuestionPunk: https://app.questionpunk.com
