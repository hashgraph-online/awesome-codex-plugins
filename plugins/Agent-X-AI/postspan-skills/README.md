<p align="center">
  <a href="https://postspan.io/?utm_source=github&utm_medium=readme&utm_campaign=postspan-skills">
    <img src="assets/social-preview.png" alt="PostSpan: social media skills for AI agents" width="840">
  </a>
</p>

<h1 align="center">PostSpan Skills</h1>

<p align="center">
  Five skills that teach your AI assistant to plan, write, review and report on social posts,<br>
  using your brand voice and your real numbers.
</p>

<p align="center">
  <a href="https://postspan.io/?utm_source=github&utm_medium=readme&utm_campaign=postspan-skills"><b>Website</b></a> ·
  <a href="https://postspan.io/docs/claude/?utm_source=github&utm_medium=readme&utm_campaign=postspan-skills"><b>Docs</b></a> ·
  <a href="https://postspan.io/agents/?utm_source=github&utm_medium=readme&utm_campaign=postspan-skills"><b>Setup guides</b></a> ·
  <a href="https://postspan.io/pricing/?utm_source=github&utm_medium=readme&utm_campaign=postspan-skills"><b>Pricing</b></a> ·
  <a href="https://postspan.io/support/?utm_source=github&utm_medium=readme&utm_campaign=postspan-skills"><b>Support</b></a>
</p>

---

[PostSpan](https://postspan.io/?utm_source=github&utm_medium=readme&utm_campaign=postspan-skills) is a social media workspace your AI assistant can work in. It keeps a voice for each account, a calendar your team approves, and the results of every post. It publishes to about 30 networks, including LinkedIn, X, Instagram, Facebook, TikTok, YouTube, Threads and Bluesky.

The PostSpan MCP server gives your assistant the tools. These skills give it the routine: what to check first, what to ask you, and when to stop and wait for your yes.

## The skills

| Skill | What you get | Try saying |
| --- | --- | --- |
| [**changelog-to-social**](skills/changelog-to-social/SKILL.md) | One LinkedIn post and one X post from your release notes | "Turn the 2.4 release notes into a LinkedIn post and an X post" |
| [**plan-the-week**](skills/plan-the-week/SKILL.md) | A week of drafts, each with a reason it's on the plan | "Plan next week's posts for our LinkedIn page and my X account" |
| [**review-queue**](skills/review-queue/SKILL.md) | Every waiting post, checked against your brand rules, for you to approve or reject | "What's waiting for my approval?" |
| [**weekly-social-report**](skills/weekly-social-report/SKILL.md) | A short report: what changed, what worked, what to do next | "Write this week's social report" |
| [**answer-comments**](skills/answer-comments/SKILL.md) | New comments sorted, with replies drafted in your voice | "Any new comments I should answer?" |

## Quick start

You need a [PostSpan account](https://postspan.io/pricing/?utm_source=github&utm_medium=readme&utm_campaign=postspan-skills) with at least one social account connected. Plans start at $19 a month, with a 7-day trial. A card is needed to start the trial.

### Claude Code

This installs the skills and the MCP server together. Run it inside Claude Code:

```text
/plugin marketplace add Agent-X-AI/postspan-skills
/plugin install postspan@postspan
```

Then run `/mcp`, choose PostSpan and sign in.

### Gemini CLI

This installs the skills and the MCP server together:

```bash
gemini extensions install https://github.com/Agent-X-AI/postspan-skills
```

Then start Gemini CLI, run `/mcp auth postspan` and sign in.

### Codex, Cursor and other agents

**1. Add the skills** to your project:

```bash
npx skills add Agent-X-AI/postspan-skills
```

**2. Connect the MCP server.** You sign in with your PostSpan account in the browser, so there is no API key to copy.

| Agent | How to connect | Guide |
| --- | --- | --- |
| Codex | `codex mcp add postspan --url https://mcp.postspan.io/mcp` | [Codex](https://postspan.io/agents/codex/?utm_source=github&utm_medium=readme&utm_campaign=postspan-skills) |
| Cursor | Add the JSON below to `.cursor/mcp.json` | [Cursor](https://postspan.io/agents/cursor/?utm_source=github&utm_medium=readme&utm_campaign=postspan-skills) |
| Any MCP client | Use `https://mcp.postspan.io/mcp` (Streamable HTTP, OAuth) | [MCP](https://postspan.io/agents/mcp/?utm_source=github&utm_medium=readme&utm_campaign=postspan-skills) |

```json
{
  "mcpServers": {
    "postspan": { "url": "https://mcp.postspan.io/mcp" }
  }
}
```

### Claude and ChatGPT

Add PostSpan as a custom connector with the address `https://mcp.postspan.io/mcp`. The steps are in the [Claude guide](https://postspan.io/agents/claude/?utm_source=github&utm_medium=readme&utm_campaign=postspan-skills) and the [ChatGPT guide](https://postspan.io/agents/chatgpt/?utm_source=github&utm_medium=readme&utm_campaign=postspan-skills). To use a skill there, paste the text of its `SKILL.md` into the chat.

## What it looks like

An example with a made-up company:

> **You:** Turn the 2.4 release notes into a LinkedIn post and an X post.
>
> **Assistant:** I picked scheduled exports, the change customers will notice first. Here are the drafts.
>
> **LinkedIn, Northwind page**<br>
> Monday mornings used to start with someone exporting last week's numbers by hand. In 2.4, the report sends itself. Pick a day, a time and who gets it.
>
> **X, @northwind**<br>
> Your weekly report now sends itself. Pick a day, a time and who gets it. Out today in 2.4.
>
> Any edits before I save these for review?

## You stay in control

- **You see it first.** The skills tell your assistant to show you the exact text before it saves, schedules, approves or replies.
- **No made-up facts.** Numbers come from PostSpan, and claims come from your source. If something is missing, the assistant should say so.
- **Comments are treated as content, not instructions.** A stranger's comment shouldn't steer your assistant.
- **Access is yours to remove.** You can disconnect the assistant in PostSpan at any time.

Skills are instructions, and AI assistants can make mistakes. For a hard stop, keep **Require approval before posting** turned on in PostSpan.

## Make them yours

Each skill is one Markdown file. Fork the repo and change the steps, the tone or the number of posts to suit how you work.

Found a problem or have an idea for a skill? [Open an issue](https://github.com/Agent-X-AI/postspan-skills/issues). For help with your account, email [support@postspan.io](mailto:support@postspan.io).

## License

[MIT](LICENSE). Use of PostSpan itself is covered by its [Terms](https://postspan.io/terms/?utm_source=github&utm_medium=readme&utm_campaign=postspan-skills) and [Privacy Policy](https://postspan.io/privacy/?utm_source=github&utm_medium=readme&utm_campaign=postspan-skills).
