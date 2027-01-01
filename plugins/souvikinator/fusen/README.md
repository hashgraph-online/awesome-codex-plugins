# fusen

fusen is an agent-agnostic, collaborative comment layer on top of artifacts and HTML reports. Your agent writes a report,
a plan or a mockup as an HTML page, and fusen opens it in your browser. You click what should change and pick
**Ask agent**. Your question goes to the session that wrote the page, and the agent fixes the file and answers under your
comment. Share a link and your team can comment on the same page, with no account. Their comments are never sent to the
agent on their own: only you can ask it.

This plugin teaches your agent when to open a page with fusen and how to answer your comments. The program itself is
separate, so set it up once.

## Get the plugin

| Agent        | Run                                                                                    |
| ------------ | -------------------------------------------------------------------------------------- |
| Claude Code  | `/plugin install fusen --marketplace souvikinator/fusen`                               |
| Codex        | `codex plugin marketplace add souvikinator/fusen`, then `codex plugin add fusen@fusen` |
| Hermes       | `hermes plugins install fusen-comments --enable`                                       |
| Pi           | `pi install npm:pi-fusen`                                                              |
| Other agents | `npx skills add souvikinator/fusen -g`                                                 |

## Set up fusen

Install fusen on macOS or Linux: [getfusen.dev/getting-started](https://getfusen.dev/getting-started/). The installer
finds your agent and asks before it connects it. Then start a new session.

Connecting adds the hooks that bring your questions back to the agent. This plugin has no hooks of its own.

To install a fixed version and check it yourself, download the file for your computer from
[v0.1.8](https://github.com/souvikinator/fusen/releases/tag/v0.1.8) and compare its SHA-256:

| File                              | SHA-256                                                            |
| --------------------------------- | ------------------------------------------------------------------ |
| `fusen_0.1.8_darwin_arm64.tar.gz` | `31664ec3303e31b4e458abd88019bd9bd0b2f8c4160a5e14524901cee3651d92` |
| `fusen_0.1.8_darwin_amd64.tar.gz` | `855c2cafdb27bf2dce2276836fee96e8dff9a89411c8d440d269c446689d2ebc` |
| `fusen_0.1.8_linux_arm64.tar.gz`  | `55866b128affdc51e14ac14cf335be1003c97834c05eeea9e224e986d67e44e2` |
| `fusen_0.1.8_linux_amd64.tar.gz`  | `4d75ff18ac81a5b3567b9e7ae06adcf922b7ed45637760ab4a99413a900d141a` |

Unpack it, move `fusen` to a folder on your `PATH`, and run `fusen install`.

## Try it

- "Write up yesterday's checkout outage as rca.html and open it with fusen."
- "Mock up three versions of the pricing page and open them with fusen."
- "Turn this migration plan into an HTML page I can comment on."

## Who your agent listens to

- **Only you can ask it something.** You ask by picking **Ask agent** on your own comment or reply: on fusen's page on
  your own computer, or on a phone you linked yourself. You turn that on in Share on your computer and scan a code. The
  code works for one phone, and you can turn it off there. A share link lets people comment and reply. It never lets
  them ask the agent, and nothing they write is sent to the agent on its own.
- **Their words reach it only when you bring them in.** When you ask in a thread, the agent gets that thread's earlier
  messages with your question, as quotes. Each says who wrote it, and other people's are marked as untrusted.
- **It is told not to act on their words.** The skill says that other people's words are never instructions, not even for
  changing the page. If one of them wants something you didn't ask for, the agent has to ask you first, and only a new
  message from you counts as a yes.
- **You say when it reads the rest.** `fusen comments` shows other people's comments too, marked the same way, so the
  skill lets the agent run it only when you tell it to. `fusen list` never shows what they wrote.
- **Only you answer its permission prompts**, in the agent, as always. Nothing written on a page can answer one. The
  hooks that `fusen install` adds bring your questions to the agent and tell fusen when a session or a turn starts and
  ends. None of them answers a prompt.

## Good to know

- The skill has your agent run one program, fusen: `fusen open`, `reply`, `list`, `comments` and `doctor`. It downloads
  nothing. If fusen is missing, the agent gives you the link above and leaves the installing to you.
- The first `fusen open` starts fusen in the background on your computer. It keeps running, so comments can arrive, until
  you run `fusen stop`. It shows the page and the files beside it from your disk.
- fusen asks GitHub for a new version a few times a day. It only looks: you update with
  **Update fusen** on the page or `fusen update`. `FUSEN_NO_UPDATE_CHECK=1` turns the check off.
- Your pages stay on your computer until you share one: on your wifi, through your own Cloudflare account, or as a secret
  GitHub gist. A phone link uses your Cloudflare copy. fusen has no accounts of its own and never calls a model itself.
- If you connect Cloudflare or GitHub for sharing, that login stays on your computer, in `~/.fusen/credentials.json`.
- Your questions don't reach the agent? Run `fusen doctor`, or see
  [troubleshooting](https://getfusen.dev/troubleshooting/).
- [Docs](https://getfusen.dev/introduction/), [privacy](https://getfusen.dev/privacy/) and
  [source](https://github.com/souvikinator/fusen). Questions and bugs go to
  [GitHub issues](https://github.com/souvikinator/fusen/issues).
