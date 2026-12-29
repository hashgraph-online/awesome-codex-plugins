# norepeat

A plugin for Claude Code and Codex that saves tokens. It works by itself in every chat, builds Blender scenes from short text instead of Python scripts, and shows where your tokens really go. Written in Rust, with a small JavaScript module for the start of a chat. It runs on your computer and sends nothing anywhere.

Measured at API prices, against the same program without it ([how](#how-much-it-saves)):

| | tokens written | cost |
|---|---|---|
| Claude Code, seven small programming jobs | 25% fewer | **55% less** |
| Claude Code, six photo-realistic Blender scenes | 44% fewer | **37% less** |
| Codex, seven small programming jobs | 14% fewer | **14% less** |
| Codex, six photo-realistic Blender scenes | 44% fewer | **24% less** |

**Install in Claude Code.** Type these in a chat, then start a new one:

```text
/plugin marketplace add zhoskicoder/norepeat
/plugin install norepeat@norepeat
```

**Install in Codex.** Type these in a terminal, start a new chat, and [approve the hooks](#codex) once:

```sh
codex plugin marketplace add zhoskicoder/norepeat
codex plugin add norepeat@norepeat
```

It is ready to use on Windows, macOS and Linux ([more](#install)). Only curious where your tokens went? [See your report](#see-your-report-first) without installing anything.

![Twelve renders of six scenes: a glass of whisky, a living room, a game of chess, an old camera, a cabin at dusk and a donut, each built by Claude once with a Python script and once with blendpeek](blendpeek/docs/comparison.jpg)

In each pair Claude wrote a Python script on the left, and a few lines of text for blendpeek, the Blender part of norepeat, on the right.

## What it does

In Claude Code it does six things, and you don't have to do anything for the first four:

1. **Makes every chat start smaller.** A chat starts with descriptions of all your tools, skills and connectors, and every turn sends them again. norepeat looks at your latest chats and puts away what you never use. Nothing is removed: tools wait behind Claude Code's own tool search, skills are listed by name, and a connector's instructions come when Claude first uses it.
2. **Gives Claude short rules against waste.** Read everything at once, edit at once, check once, write little. They are 130 words, and they are also a skill, `/norepeat:lean`.
3. **Makes large command output smaller.** Claude gets the start, the end, the lines that look like errors or warnings, and a few examples of lines that look alike. The whole output is kept in a file that Claude can read from.
4. **Stops repeats.** When a tool returns something Claude already has in the chat, Claude gets one line that points to it. If a file changed, Claude gets only the changed part. After compacting, old skills come back as their beginning and not whole.
5. **Finds waste.** `/norepeat:waste` reads your past chats and shows what they cost in dollars at API prices, what took the most, how often a whole chat was sent again because its cache was gone, and whether compacting at another size would have cost you much less.
6. **Builds Blender scenes from short text.** When you mention Blender, Claude gets one page on [blendpeek](blendpeek/README.md), the second program in this plugin. It then writes one line per part instead of a Python script, changes scenes the same way, and reads `.blend` files as short text. See [Blender](#blender).

In Codex it does 2, 5 and 6. Codex's current models run commands in a way that a plugin can't shorten, so there is little left of 3 and 4. See [Codex](#codex).

## What it looks like

Claude reads a file, changes line 30, and runs `cat a.js`. Without the plugin, the whole file comes back. With it:

```text
[norepeat: 29 lines skipped, identical to lines 1-29 of Read of src/a.js]
export const value30 = compute(30, "changed");
[norepeat: 30 lines skipped, identical to lines 31-60 of Read of src/a.js]
```

Claude runs a build that prints 347 lines. With the plugin it gets 13 of them:

```text
Building app
   Compiling crate-0 v1.0.0
   Compiling crate-1 v1.0.1
[norepeat: 297 more lines like these]
   Compiling crate-299 v1.0.299
warning: unused variable: `x`
 --> src/main.rs:3:9
  |
3 |     let x = 1;
  |         ^
test group0::case_0 ... ok
test group1::case_1 ... ok
[norepeat: 37 more lines like these]
test group4::case_39 ... ok
test result: ok. 40 passed; 0 failed
[norepeat: 13 of 347 lines are shown. Only lines that look like their neighbours were left out. The
whole output is in <the plugin's data folder>/full/3f9a....txt. To see more, use Read with offset and
limit, or Grep, on that file.]
```

## Blender

Ask for what you want, for example "make a glass of whisky in Blender". Claude writes the scene as text, and blendpeek has Blender build it in the background. These lines are the whisky and the ice cube in the picture above:

```text
Whisky: fill .035 whisky
Ice: ice .045 at 0 0 .043 rot 14 -9 28
```

The whole whisky scene is [36 lines](blendpeek/examples/whisky.txt), the living room is [42](blendpeek/examples/living-room.txt), and the chess is [51](blendpeek/examples/chess.txt). Claude changes a scene with a few more lines. What the text has no words for, such as a rig or a simulation, goes through `blendpeek run`, which takes Python and answers just as briefly. Mistakes come back with their line numbers before anything is written, and the answer to a small build lists the finished sizes, so a part can be checked without a picture.

blendpeek also works without the plugin and without Claude. [Its own page](blendpeek/README.md) has all commands, the text format, and how to see `.blend` files in `git diff`.

## How much it saves

It depends on what you have installed and what you do, so run the report on your own chats. Measured here:

**The start of a chat.** One person's normal setup, with connectors and 166 skills. How much a chat holds after two small commands, before any real work (Claude Haiku 5.5, and nearly the same each time):

| | tokens in the chat |
|---|---|
| nothing installed | 69,700 |
| norepeat | 21,500 |

**Whole jobs.** Seven small programming jobs: fix bugs, add a feature, build a program, build a web page, explain code, refactor, and run a noisy test. Claude Opus 5.5 did each one twice without norepeat and four times with it (two of them with an earlier build of this version), with no other plugins, skills or connectors. Every result passed an automatic check.

| | cost | generated tokens | tokens at the start |
|---|---|---|---|
| nothing installed | 100% | 100% | 39,900 |
| norepeat | **45%** (43 to 47) | 75% | 12,600 |

The cost is at API prices, as if each chat were the first in an hour, so that its start is not in the cache yet. Here the starts were partly cached by the chats before. In the first two rounds, which ran side by side, the bill would really have been $2.41 and not $3.40, which is 29% less. Most of the saving is the smaller start. In a separate run of six of the jobs, the rules took 17% off what was left.

**The same jobs in Codex.** GPT-6.3-Astra at medium effort in Codex 0.180, four runs of each job on each side, also checked automatically:

| | tokens written | turns | cost |
|---|---|---|---|
| nothing installed | 17,689 | 43 | $1.36 |
| norepeat | 15,206 (**14% fewer**) | 39 | $1.17 (**14% less**) |

These are sums over the seven jobs, each one the average of its four runs. All of it comes from the rules, because in Codex a plugin can't make the start of a chat smaller. Most of it came from the web page, the small program and the new feature, and hardly any from fixing a bug, refactoring or explaining code. The same rules without the rest of the plugin did better before, 25% on both, so runs differ more than one would like. Version 0.8.0 saved nothing here.

**Past chats.** The report replays the plugin over old logs. For one heavy user (five weeks, 127 chats and their 273 helper agents, about 27,800 turns, 8.5 billion input tokens, $5,128 at API prices), what norepeat does by itself would have saved about **6.8% of the cost**: 5.4% from the smaller start, 0.8% from old skills after compacting, 0.4% from large command output and 0.1% from repeats. This is an estimate, and the rules are not in it. It is less than in the jobs above because these chats were long: the longer a chat, the smaller the share of its start. Version 0.4 only had the last two.

What else that report showed, which only you can change:

- **Long chats.** 87% of all input came from turns with more than 200K tokens in the chat. A new chat for a new task removes that. Compacting earlier doesn't always help: for these chats no other size would have cost even 5% less.
- **Reading, not writing.** Only 25% of the cost was what Claude wrote. 39% was reading the chat again on every turn, and 37% was putting text into the cache: what is new, and all of it when the cache was lost.
- **Lost caches.** 6.7% of the cost was sending a whole chat again because its cache was gone, most of it after a break of more than an hour or a change of model in a running chat.
- **Codex.** The same person's chats in the Codex desktop app (about 12,100 turns) are another matter. They were compacted at 245K tokens on average, and reading the chat again was 64% of the cost. At 110K the same work would have cost about 27% less, by the report's estimate. Repeated output was 0.9% of the input.

**Blender.** Six scenes, as photo-realistic as possible: a glass of whisky, a living room, a game of chess, an old camera, a cabin at dusk and a donut. Claude Opus 5.6 built each of them once with a Python script and once with blendpeek, from the same description. Each time a fresh helper agent did it, at the same effort (the highest):

| | tokens written | tokens read | cost |
|---|---|---|---|
| Python scripts | 743,258 | 13,269,034 | $26.20 |
| blendpeek | 419,938 (**44% fewer**) | 12,601,772 (5% fewer) | $16.63 (**37% less**) |

Are the pictures as good? Close, but not quite. Three AI judges saw the pairs without knowing which was which, and preferred Python's picture in 16 of 18 comparisons, though they called 13 of the 18 close or nearly equal. Only the whisky went to blendpeek, 2 to 1. blendpeek was improved on these scenes first, so expect less on yours. [All runs and what to know about them](blendpeek/README.md#how-much-it-saves)

**Blender in Codex.** The same six descriptions, given to GPT-6.3-Astra at medium effort in Codex 0.180, one run on each side:

| | tokens written | tokens read | cost | tool calls |
|---|---|---|---|---|
| Python | 43,962 | 1,790,290 | $3.15 | 90 |
| blendpeek | 24,567 (**44% fewer**) | 1,272,341 (29% fewer) | $2.39 (**24% less**) | 57 |

It took 32 minutes instead of 29, because of the cabin. Three AI judges, who didn't know which picture was whose, chose each side in 9 of 18 comparisons. [The scenes one by one](blendpeek/README.md#in-codex)

## Compared with token-optimizer-mcp

[token-optimizer-mcp](https://github.com/ooples/token-optimizer-mcp) does more kinds of things: a knowledge graph, a dashboard, a proxy, 16 clients. This compares only what both do by themselves in Claude Code. Version 7.12.0 did the same seven jobs, with a home folder of its own: twice in a new folder, and four times at its best, side by side with norepeat.

| | norepeat | token-optimizer-mcp, in a new folder | token-optimizer-mcp, at its best |
|---|---|---|---|
| cost of the seven jobs (nothing installed: 100%) | 45% (43 to 47) | 95% (93 to 98) | 48% (46 to 50) |
| generated tokens | 75% | 82% | 87% |
| tokens before any real work, normal setup (nothing installed: 69,700) | 21,500 | 70,400 | 24,700 |

It also puts away unused skills and tools, but it learns the tools for each folder separately: it needs a few chats there and then an hour without any. "At its best" is what it could reach after that. For this test, every tool it may remove was removed, including all 529 connector tools, and every unused skill was set to name only.

So in a new folder norepeat costs less than half as much. At its best, token-optimizer-mcp is close: norepeat cost 6% less (2 to 10%), and was cheaper in four of the seven jobs. Other jobs can turn out the other way. What norepeat does differently:

- It works from the first chat in every folder, because it learns from all your chats, as soon as there are ten.
- It removes nothing. A tool that token-optimizer-mcp has put away is gone until it notices that you wanted it. Here it waits behind tool search.
- It doesn't write to your settings.
- Skills that came with plugins are put away too.

Its authors measured 29% lower cost on larger tasks from SWE-bench. Those were not run here, with either tool.

## See your report first

One file, one command, nothing installed. It reads the logs that Claude Code keeps on your computer, and sends nothing anywhere.

Windows, in PowerShell:

```powershell
irm https://github.com/zhoskicoder/norepeat/releases/latest/download/norepeat-windows-x64.exe -OutFile norepeat.exe; .\norepeat.exe scan
```

A Mac with Apple silicon (for others, put `macos-x64`, `linux-x64` or `linux-arm64` in the address):

```sh
curl -sL https://github.com/zhoskicoder/norepeat/releases/latest/download/norepeat-macos-arm64.tar.gz | tar xz && ./norepeat scan
```

Add `--codex` for your Codex chats. Add `--short` for a few lines without names of files, commands or connectors, to paste somewhere:

```text
127 Claude Code chats and 273 helper agents, 27801 turns, 8.5B tokens read, 53.9M written
$5128 at the API's list prices:
   39%  reading the chat again on every turn
   37%  putting text into the cache
   25%  what Claude wrote
6.7% went to sending whole chats again because their cache was gone
87% of what was read came from turns with more than 200K tokens in the chat
the newest chat started with 101K tokens
counted with norepeat: github.com/zhoskicoder/norepeat
```

## Install

In Claude Code (for Codex, see [Codex](#codex)):

```text
/plugin marketplace add zhoskicoder/norepeat
/plugin install norepeat@norepeat
```

Start a new chat afterwards. To try it without installing: `claude --plugin-dir path/to/norepeat`.

The programs for **Windows** (x64), **macOS** (Apple silicon and Intel) and **Linux** (x64 and ARM) are in `bin/`. GitHub builds them there from this source, [in the open](.github/workflows/programs.yml). For anything else, build them once with [Rust](https://rustup.rs) 1.89 or newer, in the repository folder:

```sh
cargo build --release
cp target/release/norepeat target/release/blendpeek bin/
```

Building scenes also needs [Blender](https://www.blender.org) itself. Reading `.blend` files doesn't.

## Use

Everything that saves by itself needs nothing from you. For the rest:

| | |
|---|---|
| `/norepeat:waste` | Claude runs the report and tells you what to change |
| `/norepeat:lean` | gives Claude the short rules again, for example in a chat that is drifting |
| `norepeat scan` | the report itself. `--top 20` lists more single results, `--top 0` none |
| `norepeat scan --codex` | the same report for Codex chats |
| `norepeat scan --short` | only the main numbers, without any names, to paste somewhere |
| `norepeat start --show` | what your chats no longer start with, and why |
| `norepeat saved` | what was left out of tool results since you installed the plugin |
| `blendpeek FILE.blend` | what is in a Blender file. [All commands](blendpeek/README.md#commands) |
| `NOREPEAT_OFF=1` | environment variable that switches everything off |
| `NOREPEAT_START=off` | leaves the start of a chat as it is |
| `NOREPEAT_KEEP=name,name` | tools, connectors (with all their tools) or skills that always stay in front, for example `NOREPEAT_KEEP=WebSearch,pdf,Blender` |
| `NOREPEAT_RULES=off` | doesn't give the short rules |
| `NOREPEAT_SHRINK=off` | leaves large command output whole. It can also change the limits, for example `lines=200,chars=15000,head=60,tail=60,trouble=40`. `norepeat scan` uses the same limits, so you can try them on your past chats first |
| `NOREPEAT_QUIET=1` | no note about long chats |

Large output means more than 80 lines or 6,000 characters, and half of that for programs that build, test or install. Runs of 8 or more lines that look alike become 3 of them; outside of such programs, only lines that differ in nothing but numbers. Of what is left, 25 lines stay from each end, and up to 30 from the middle around lines with words such as `error`, `warning` or `failed`, with the indented lines that follow them.

Uninstall with `/plugin uninstall norepeat@norepeat`.

## Codex

Add the plugin from a terminal, then start a new chat:

```sh
codex plugin marketplace add zhoskicoder/norepeat
codex plugin add norepeat@norepeat
```

Codex doesn't run a plugin's hooks until you have looked at them. Approve the five norepeat hooks once: type `/hooks` in the terminal version, or open **Settings > Hooks** in the desktop app. Codex asks again after each update of the plugin.

What it does there:

- **Rules.** Every chat starts with [short rules](codex/skills/lean/SKILL.md) that are written for Codex: let one script do many steps, print only what the task needs, write little text and little code. Helper agents get them with the chat they come from. `$lean` gives them again.
- **Blender.** Codex gets the same page on blendpeek when you mention Blender, with the full path of the program, because Codex doesn't put a plugin's programs on the path. The skill is `$blender`.
- **The report.** `$waste` has Codex run `norepeat scan --codex` and explain it. It reads the chats in `~/.codex/sessions`, those of helper agents too, and shows what they cost at OpenAI's API prices, what took the most, and at which size compacting would have cost much less. That size is one line in Codex's settings, which the report names. A plugin can't set it for you.
- **Long chats.** When a chat has grown by another 100K tokens, you get a note. Codex doesn't see it, so it costs nothing.

What is different from Claude Code:

- **The start of a chat stays as it is.** A plugin can't change it without editing your Codex settings.
- **Output stays as it is where a script runs the commands,** and Codex's current models work only like that. A hook's answer reaches the model there, but the script still gets the original result, so there is nothing a plugin could shorten. That is why the rules ask Codex to print less in the first place. Where Codex runs a command by itself, as with older models, repeats become a pointer and large output is made smaller, as described above.
- **How such a result is shortened.** Codex doesn't let a hook change a result, only put its own message in the result's place. Codex's list of hooks shows that as having stopped the result, but the work goes on as usual. The message doesn't show the command's exit code or timing.

To run `norepeat saved` yourself, use the copy in the plugin's `bin` folder under `~/.codex/plugins/cache/norepeat`. Remove the plugin with `codex plugin remove norepeat@norepeat`.

This was tested with Codex 0.180 on Windows, in more than 30 live chats run from the terminal, with these hooks. The two install commands were tried with Codex 0.180, too. It has not been tried inside the desktop app's own window.

## How it stays safe

- **Only exact matches.** A run of lines is left out only if every line of it is the same, in the same order, as in something Claude was shown in full. A changed line is always shown.
- **It forgets when Claude does.** After compacting or `/clear`, everything is shown in full again. Helper agents have their own chat, so they have their own memory here too.
- **Asking again works.** If Claude repeats the same call, it gets the full output. For output that was made smaller, the third time.
- **What is put away can be found.** Names of tools and skills stay in the chat, so Claude knows they are there. Only connectors with more than 24 tools that you never used are described by what their tools do. What you use in one chat of ten comes back to the front, and nothing is put away before there are 10 chats to judge by, or when tool search is switched off. The file, search, shell, plan and question tools always stay.
- **Your settings stay yours.** norepeat writes to none of Claude Code's files. Switch it off and the next chat is as before.
- **Nothing is cut without a copy.** Before large output is made smaller, all of it is written to a file, and the last line Claude gets names that file. If the file can't be written, nothing is cut. Every place where lines were left out is marked with their number.
- **A different result is never called alike.** A failed or skipped test is not counted among the "more lines like these" of hundreds that passed, and neither is a web request with another status.
- **What you asked to see stays whole.** Commands that print a file, a diff, a listing or search results (`cat`, `Get-Content`, `git diff`, `git log`, `ls`, `find`, `grep`, `rg` and others) are never made smaller, and neither is output Claude already cut to size itself, as in `cargo test | tail -50`. Only repeats are removed from those. Results of Read, Grep and connectors are never made smaller either.
- **Small savings are skipped.** Nothing is replaced unless it saves at least 1,000 characters, because one extra call by a confused Claude would cost more.
- **Errors do nothing.** If anything goes wrong, the original output goes through unchanged. Nothing is ever blocked.
- **What is stored.** The names of tools and skills your latest chats used, in `start.json`. For each chat, the plugin keeps hashes of lines and short labels such as `Read of src/a.js` or the first 80 characters of a command, in its own data folder. The whole text of command output that was made smaller is kept there too, in the `full` folder. Files untouched for three days are deleted when a chat starts. Connector instructions that were cut are kept in the chat's own log, so that a resumed chat still has them. Nothing leaves your computer.

## How it works

The start of a chat is changed by a small module, [`hooks/register.js`](hooks/register.js), which Claude Code loads with the plugin. Once per session it runs `norepeat start`, which reads what is new in the logs of the latest 60 chats (3 seconds the first time with 2 GB of logs here, 0.03 seconds after that) and answers with names only. The answer is kept for a day, so that chats start alike and Claude Code's cache keeps working. The module needs a Claude Code that supports such modules. It was tested with 2.1.332 and 2.1.352, also after `/clear`, after compacting, and in resumed chats. If the module can't load, the rest of the plugin still works. Older versions were not tested.

The rules come from [`skills/lean/SKILL.md`](skills/lean/SKILL.md) through the `SessionStart` and `SubagentStart` hooks, so you can read them in one place.

Claude Code also runs `norepeat hook` after each tool call (a `PostToolUse` hook) and passes the result as JSON. If the plugin finds a repeat, it returns the shorter text as `updatedToolOutput`. Older versions of Claude Code ignore that for some tools; this too was tested with 2.1.332 and 2.1.352 on Windows. Covered are Read, Bash, PowerShell, Grep, WebFetch and connector (MCP) tools, and what Claude wrote with Write and Edit counts as seen. Output of Bash and PowerShell is made smaller first, and only what Claude was then shown counts as seen. Claude Code already cuts shell output above 30,000 characters by itself, and the plugin leaves that alone.

The note about a long chat comes from the `UserPromptSubmit` hook. It reads the size of the last turn from the end of the chat's log and returns a `systemMessage`, which Claude Code shows to you and not to Claude, so it costs no tokens.

Codex runs `norepeat hook --codex` the same way, and its rules come from [`codex/skills/lean/SKILL.md`](codex/skills/lean/SKILL.md) when a chat starts. Codex has no field for a changed result, so the shorter text is returned as the hook's message with `continue: false`, which Codex shows the model in place of the result. Calls made from Codex's script tool have ids that start with `exec-`, and for those the program does nothing.

## Limitations

- It can't shrink what is already in the chat, and long chats with large files in them are mostly that. A smaller start helps most in short and medium chats.
- A tool that was put away costs one extra step, a tool search, when it is needed after all.
- For a skill listed by name only, Claude has to judge by the name whether it fits. Name it, start it with `/`, or use `NOREPEAT_KEEP`.
- A line of large output that matters but has none of the trouble words can be left out, and Claude has to read it from the file. How often that happens has not been measured.
- The jobs and scenes above are few, and were run in one setup. They show a direction, not what you will save.
- On macOS and Linux, GitHub's machines run the tests and start both programs. Nobody has used it in a real chat there yet, as far as we know. [Tell us](https://github.com/zhoskicoder/norepeat/issues) how it goes.
- It was tested in live chats run from the terminal, with the version of Claude Code that the desktop app uses too, but not inside the app itself. The report counts chats of both.
- The plugin's own cost is the rules, about 170 tokens in each chat (240 in Codex), the page on blendpeek, about 2,000 tokens in a chat where Blender comes up, and 10 to 20 milliseconds per tool call.
- The report reads Claude Code's and Codex's log files, whose formats aren't documented and may change. Its prices are those of December 2026.

## Similar tools

- [token-optimizer-mcp](https://github.com/ooples/token-optimizer-mcp): see [above](#compared-with-token-optimizer-mcp).
- [rtk](https://github.com/rtk-ai/rtk), [snip](https://github.com/edouard-claude/snip), [tokenjuice](https://github.com/vincentkoc/tokenjuice) and [squeez](https://docs.rs/crate/squeez) shorten command output with filters made for single programs. They shorten some output much more. norepeat has no such filters and keeps a whole copy instead.
- [caveman](https://github.com/JuliusBrussee/caveman) makes Claude answer in very few words. In the chats measured here, the text people read was about 0.3% of the cost, and thinking and tool calls were most of what Claude wrote, so norepeat's rules leave answers readable.
- [context-mode](https://github.com/mksglu/context-mode), [lean-ctx](https://github.com/yvgude/lean-ctx) and [headroom](https://github.com/chopratejas/headroom) give Claude other tools or a proxy to read through.
- [claude-usage-analyzer](https://github.com/SingggggYee/claude-usage-analyzer) reports on usage.

Only token-optimizer-mcp was run side by side with norepeat. The others were only read.

## Development

Both programs are in one workspace: norepeat in `src` and blendpeek in `blendpeek`. The plugin's files for Claude Code are in `hooks`, `skills` and `types`, and those for Codex in `codex`.

```sh
cargo test                        # both programs; tests that build scenes are skipped without Blender
node --test tests/start.test.mjs  # the module for the start of a chat
```

What changed in each version is in the [changelog](CHANGELOG.md).

## License

MIT
