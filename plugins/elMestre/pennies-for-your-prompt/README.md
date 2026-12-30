# pennies-for-your-prompt

[![Tests](https://github.com/elMestre/pennies-for-your-prompt/actions/workflows/test.yml/badge.svg)](https://github.com/elMestre/pennies-for-your-prompt/actions/workflows/test.yml)

What each Codex, Claude Code and Antigravity response cost, shown right under it.

<img src="demo.svg" alt="A Claude Code answer, and under it the line pennies adds: $0.227 this response, $0.227 session, 147.4K tokens in, 84% of them cached, 564 out.">

## Install

**Claude Code** 2.1.287 or later. At the prompt of a session:

```
/plugin install pennies --marketplace elMestre/pennies-for-your-prompt
```

Answer `y` to add the marketplace and pick the user scope.

**Codex**, tested with 0.177.4, with Node.js 20 or later. In a terminal:

```sh
codex plugin marketplace add elMestre/pennies-for-your-prompt && codex plugin add pennies@pennies-for-your-prompt
```

The next time Codex starts, it asks you to review the new hook: choose **Review hooks**, check that it runs `node "$PLUGIN_ROOT/pennies.mjs"`, and press `t`.

**Antigravity**, the `agy` CLI, tested with 1.5.30, with Node.js 20 or later. In a terminal:

```sh
agy plugin install https://github.com/elMestre/pennies-for-your-prompt
```

Rather not use plugins? There are [plain hooks](#without-plugins) for all three.

## What you get

After every answer, a line like these:

```
pennies: $0.227 this response · $0.227 session · 147.4K in (84% cached) · 564 out      (Claude Code)
↳ Hook · $0.342 this response · $0.476 session · 400K in (85% cached) · 3.1K out       (Codex)
$0.060 this response · $0.060 session · 22K in (45% cached) · 1.5K out                (Antigravity)
```

- **this response**: what the answer cost, tool calls and all.
- **session**: the total so far.
- **in / out**: tokens read and written, and the share of the input that came from the prompt cache, which is much cheaper.

And `/pennies`, in Claude Code, for the bigger picture: what Codex, Claude Code and Antigravity cost per model today, this week, last week, this month and last month.

```
At API list prices, in local time. Weeks start on Monday.

                   Today  This week  Last week  This month  Last month
Claude Code        $1.20      $3.20      $0.70       $3.40       $5.50
  claude-opus-5-5  $1.20      $3.20      $0.70       $3.40       $5.50
Codex              $0.08      $0.08          -       $0.08       $3.00
  gpt-5.5          $0.08      $0.08          -       $0.08       $3.00
Total              $1.28      $3.28      $0.70       $3.48       $8.50
```

## What it counts

The figures are API list prices: OpenAI's for Codex, Anthropic's for Claude Code, and for Antigravity those of the model it used. On a ChatGPT, Claude or Google subscription you don't pay per token, so read them as "what this would have cost on the API".

**Claude Code.** The mod reads Claude Code's own cost counter, the one `/cost` totals, and shows how much it went up since the previous answer. So everything counts: subagents, background ones too, and the calls that never reach the transcript, like the one WebFetch makes to read a page. The lines add up to `/cost`, and the mod needs no price list.

**Codex.** The plugin prices the token usage Codex writes to its session file, with this repo's [price list](#prices): long prompts, cache writes, and fast mode (OpenAI's priority tier) and flex at their own rates. A subagent runs in a session of its own, so the line leaves it out; the report counts it.

**Antigravity.** The plugin runs as a `PostInvocation` hook, prices the token usage Antigravity writes to `transcript.jsonl` with this repo's [price list](#prices) (Gemini, Claude and OpenAI models, long prompts included), and renders the line inline under the final answer of each turn without sending it to the model. Subagents run in their own sessions, so the line leaves them out; the report counts them.

**The report** reads every Antigravity, Claude Code and Codex transcript since the start of last month, subagents' included, and counts each response once, though resumed and forked sessions repeat some. Claude Code transcripts miss a few calls; when a session ends, Claude Code saves its own total at the end of it, and the report scales that session to match, so ended sessions agree with `/cost`. Claude Code deletes transcripts after 30 days, so the report says when last month is incomplete; to keep them longer, raise `cleanupPeriodDays` in `~/.claude/settings.json`.

Not counted: subscriptions themselves, OpenAI's batch tier, and its 12-hour cache-write rate (the 30-minute one is used).

## Privacy and network

- Nothing from your sessions leaves your machine. pennies reads the files Codex, Claude Code and Antigravity already keep, and shows a line.
- The only network request is for the price list: `prices.json`, from this repo, which the Codex and Antigravity plugins and the hooks download at most every two hours, and `/pennies` when you run it. Data, never code. The mod's line makes none, and there's no telemetry.
- The only file it writes is its copy of the price list: in `~/.codex/plugins/data/pennies-pennies-for-your-prompt/` for the Codex plugin, `~/.gemini/antigravity-cli/plugin_data/pennies/` for the Antigravity plugin, next to the script for the hooks. The report writes nothing.
- The code is short: [`pennies.mjs`](pennies.mjs) and [`hooks/pennies.ts`](hooks/pennies.ts). Read it before you install it.

## Report from a terminal

`/pennies` runs `node pennies.mjs --report` with the script that comes with the mod. Without the mod:

```sh
node ~/.codex/plugins/cache/pennies-for-your-prompt/pennies/*/pennies.mjs --report   # the Codex plugin
node ~/.codex/pennies.mjs --report    # the Codex hook
node ~/.claude/pennies.mjs --report   # the Claude Code hook
node ~/.gemini/config/plugins/pennies/pennies.mjs --report   # the Antigravity plugin
node ~/.gemini/config/pennies.mjs --report   # the Antigravity hook
```

On Windows (PowerShell), the Codex plugin's is:

```powershell
node (Resolve-Path "$HOME\.codex\plugins\cache\pennies-for-your-prompt\pennies\*\pennies.mjs") --report
```

It needs Node.js 20 or later, and takes a second or two for hundreds of megabytes of transcripts.

## Updating

**Claude Code**: `claude plugin update pennies@pennies-for-your-prompt`, then start a new session. To have it update by itself, run `/plugin`, open **Marketplaces**, pick `pennies-for-your-prompt` and choose **Enable auto-update**.

**Codex** updates the plugin by itself when it starts, and then asks you to review the hook again.

**Antigravity**: run the install command again; it replaces the installed copy. `agy plugin list` shows the version.

**The hooks** never update their own code, only their prices. When the line says `pennies <version> is out`, run the install commands again. `node pennies.mjs --version` says which version you have, and [CHANGELOG.md](CHANGELOG.md) what changed.

## Uninstall

Claude Code:

```sh
claude plugin uninstall pennies@pennies-for-your-prompt && claude plugin marketplace remove pennies-for-your-prompt
```

Codex, then delete `~/.codex/plugins/data/pennies-pennies-for-your-prompt/`:

```sh
codex plugin remove pennies@pennies-for-your-prompt && codex plugin marketplace remove pennies-for-your-prompt
```

Antigravity:

```sh
agy plugin uninstall pennies
```

The hooks: remove the hook you added and delete `pennies.mjs` and `pennies-prices.json`.

## FAQ

**Why API prices, if I pay a subscription?** To see what your work is worth: compare plans, budget an API key, or notice which sessions run up the bill.

**Does it slow anything down?** The mod reads a number Claude Code already has. The Codex plugin rereads the session file after each answer, which takes well under a second.

**Why does Codex label the line "Hook"?** Codex marks everything a hook adds that way.

**Why does Codex ask me to review the hook again?** Codex asks before running a hook whose plugin changed, so it asks after each update.

**How current are the prices?** `prices.json` is rebuilt from [LiteLLM](https://github.com/BerriAI/litellm)'s price list every two hours, and installs fetch it every two hours. See [Prices](#prices).

**Windows?** The script is plain Node.js, and the Codex plugin has a Windows command, but it hasn't been tried with Codex on Windows yet. If you do, please say how it went in an issue.

## Troubleshooting

**No line in Claude Code.** Check that `claude --version` is 2.1.287 or later and that `pennies` is enabled in `/plugin`; if you installed it from a shell, start a new session. Mods don't load with `"disableAllHooks": true`, with `--safe-mode` or `--bare`, or where an organization allows only its own mods.

**Two lines in Claude Code.** You still have the hook. Remove it, as in [Coming from the hook](#coming-from-the-hook).

**No line in Codex.** Run `/hooks`: the pennies hook must be trusted. And `node --version` must work, and be 20 or later, in the shell Codex starts.

**`no price yet for <model>`.** See [Missing prices](#missing-prices).

**`couldn't download prices from …`.** There's no copy of the price list yet and the download failed. Behind a proxy, Node.js ignores `HTTPS_PROXY` unless `NODE_USE_ENV_PROXY=1` is set, which recent versions of Node.js support; set it where Codex starts, or install the hook, which saves the price list with `curl`.

**`/pennies needs Node.js 20 or later`.** The report is the script that comes with the mod; install [Node.js](https://nodejs.org).

## Without plugins

### Claude Code

The hook prices the transcript with this repo's price list instead of reading Claude Code's counter, so it leaves out subagents and calls that never reach the transcript: over 12 real sessions it came out 0 to 13% below `/cost`, 4% in all. It needs Node.js 20 or later.

1. Save `pennies.mjs` and the price list in your Claude folder.

   macOS / Linux:

   ```sh
   curl -fsSLo ~/.claude/pennies.mjs https://raw.githubusercontent.com/elMestre/pennies-for-your-prompt/main/pennies.mjs
   curl -fsSLo ~/.claude/pennies-prices.json https://raw.githubusercontent.com/elMestre/pennies-for-your-prompt/main/prices.json
   ```

   Windows (PowerShell):

   ```powershell
   iwr https://raw.githubusercontent.com/elMestre/pennies-for-your-prompt/main/pennies.mjs -OutFile "$HOME\.claude\pennies.mjs"
   iwr https://raw.githubusercontent.com/elMestre/pennies-for-your-prompt/main/prices.json -OutFile "$HOME\.claude\pennies-prices.json"
   ```

2. Add the hook to `~/.claude/settings.json` (merge it into the `hooks` you already have):

   ```json
   {
     "hooks": {
       "Stop": [
         {
           "hooks": [
             {
               "type": "command",
               "command": "node \"$HOME/.claude/pennies.mjs\"",
               "timeout": 10
             }
           ]
         }
       ]
     }
   }
   ```

   The same command works on Windows, where Claude Code runs hooks with Git Bash or PowerShell.

3. Start a new Claude Code session.

Claude Code runs the hook a moment before it writes the last message to the transcript, so the script waits for it: usually under a tenth of a second, a second at most. If you set `CLAUDE_CONFIG_DIR`, use that folder instead of `~/.claude`.

#### Coming from the hook

To move to the mod, remove the hook from `~/.claude/settings.json` (the `Stop` hook whose command is `node "$HOME/.claude/pennies.mjs"`), or you'll get two lines. Then delete `~/.claude/pennies.mjs` and `~/.claude/pennies-prices.json`.

### Codex

You need a Codex release from September 2026 or later, and Node.js 20 or later.

1. Save `pennies.mjs` and the price list in your Codex folder.

   macOS / Linux:

   ```sh
   curl -fsSLo ~/.codex/pennies.mjs https://raw.githubusercontent.com/elMestre/pennies-for-your-prompt/main/pennies.mjs
   curl -fsSLo ~/.codex/pennies-prices.json https://raw.githubusercontent.com/elMestre/pennies-for-your-prompt/main/prices.json
   ```

   Windows (PowerShell):

   ```powershell
   iwr https://raw.githubusercontent.com/elMestre/pennies-for-your-prompt/main/pennies.mjs -OutFile "$HOME\.codex\pennies.mjs"
   iwr https://raw.githubusercontent.com/elMestre/pennies-for-your-prompt/main/prices.json -OutFile "$HOME\.codex\pennies-prices.json"
   ```

2. Add the hook to `~/.codex/hooks.json` (create the file if it doesn't exist, or merge into the one you have):

   ```json
   {
     "hooks": {
       "Stop": [
         {
           "hooks": [
             {
               "type": "command",
               "command": "node \"$HOME/.codex/pennies.mjs\"",
               "commandWindows": "node \"%USERPROFILE%\\.codex\\pennies.mjs\"",
               "timeout": 10
             }
           ]
         }
       ]
     }
   }
   ```

3. Start Codex, run `/hooks` and trust the new hook. Codex skips hooks you haven't trusted, and asks again if the hook changes.

If you set `CODEX_HOME`, use that folder instead of `~/.codex`.

### Antigravity

You need Node.js 20 or later.

1. Save `pennies.mjs` and the price list in your Antigravity config folder:

   ```sh
   curl -fsSLo ~/.gemini/config/pennies.mjs https://raw.githubusercontent.com/elMestre/pennies-for-your-prompt/main/pennies.mjs
   curl -fsSLo ~/.gemini/config/pennies-prices.json https://raw.githubusercontent.com/elMestre/pennies-for-your-prompt/main/prices.json
   ```

2. Add the hook to `~/.gemini/config/hooks.json` (create the file if it doesn't exist, or merge into the one you have):

   ```json
   {
     "pennies": {
       "PostInvocation": [
         {
           "type": "command",
           "command": "node ./pennies.mjs",
           "timeout": 10
         }
       ]
     }
   }
   ```

3. Start a new Antigravity session.

## Prices

Prices are in [`prices.json`](prices.json), in USD per million tokens: `codex` for Codex, `claude` for Claude Code, `gemini` for Gemini models in Antigravity. Each model has `input`, `cached` (cache reads) and `output`. Codex models may add `cacheWrite`; without it, cache writes cost the input price. `long` holds the rates for prompts over `above` input tokens, cache included. `priority` and `flex` hold OpenAI's rates for those tiers, each with its own `long` where there is one.

Codex records each turn's tier in the session (fast mode, flex, or the tier a model uses by default), so those responses get their tier's rates; `codex exec` records none, so its responses get the standard rates. Claude Code responses pay 1.25x the input price for 5-minute cache writes and 2x for 1-hour ones, 2x for fast mode, 1.1x for US-only inference, and $10 per 1K web searches.

### Staying up to date

The script keeps a copy of the price list, `pennies-prices.json`. When the copy is two hours old, it downloads `prices.json` from this repo again, so models released after you installed get a price too. It's a plain download from GitHub, like the install, and sends nothing from your sessions. New rates replace cached rates for the same model. If a download omits a model, the script keeps its last known rates. If a download fails, the script keeps the copy it has and tries again two hours later; with no copy yet, a plugin uses the price list it came with.

### Missing prices

A model with no price shows `no price yet for <model>`, and the report leaves it out. Prices come from LiteLLM: a new model gets one here within two hours of LiteLLM adding it, and every install within two more, with nothing to do on your side. If it's been longer than a day, [open an issue](https://github.com/elMestre/pennies-for-your-prompt/issues) with the model's name.

### Updating prices.json

`update-prices.mjs` rebuilds `prices.json` from [LiteLLM's price list](https://github.com/BerriAI/litellm/blob/main/model_prices_and_context_window.json): every OpenAI, Anthropic and Gemini text model. A [workflow](.github/workflows/prices.yml) runs it every two hours, runs the tests, and pushes `prices.json` to `main` when a price changes. To try it by hand:

```sh
node update-prices.mjs
node test.mjs
git diff prices.json
```

A model LiteLLM doesn't have can go into `prices.json` by hand; the script keeps it until LiteLLM has it. Whatever reaches `main` is on every install within two hours, so a rate that moves more than 5x at once, likelier a mistake in LiteLLM than a new price, stops the script and the workflow fails instead; `node update-prices.mjs --accept` writes it anyway. LiteLLM's numbers matched every price this repo had taken from [OpenAI's](https://developers.openai.com/api/docs/pricing) and [Anthropic's](https://platform.claude.com/docs/en/about-claude/pricing) pricing pages in October 2026.

## Limitations

- The transcript formats are internal to Codex, Claude Code and Antigravity, and the mod API is early access: any of them may change between releases.
- Codex's line leaves out subagents, and the Claude Code hook's line the calls that never reach the transcript. The mod and the report count them.

## Test

```sh
node test.mjs
claude plugin test .
```

The first tests the script, the second the Claude Code mod. GitHub runs `node test.mjs` on Linux, macOS and Windows, with Node 20 and 24, on every push.

## License

[MIT No Attribution](LICENSE): no credit needed. Claude Code wrote most of it, and it didn't ask for any either.

<img src="i-made-this.jpg" width="220" alt="Three-panel comic. One character holds out an object and says 'I made this'. The other asks 'You made this?', takes it, and says 'I made this'.">

<sub>Comic: [The Internet](https://nedroidcomics.tumblr.com/post/41879001445/the-internet) by Nedroid (Anthony Clark), 2013. Not covered by the license.</sub>

---

Not affiliated with or endorsed by OpenAI, Anthropic or Google. Codex is a trademark of OpenAI; Claude is a trademark of Anthropic; Antigravity and Gemini are trademarks of Google.
