---
name: pushary-phone-calls
version: 0.1.1
description: Get a phone call when your AI agent is waiting for you and you missed the push notification. Use when the user says "call me if you get stuck", "phone me when you need approval" or "ring me if I don't answer", asks whether an AI agent can call their phone, wants to turn Pushary calls on or off or change when they ring, or asks why the phone did not ring. Covers turning calls on from the terminal, asking a question that still makes sense read aloud, waiting for the spoken answer, and saying honestly when no call is coming. Works with Claude Code, Codex, Gemini CLI, Hermes, Cline and other agents Pushary can call for. Needs the Pushary MCP server and a paid Pushary plan. Not for ringing a number you pick, for sales or support calls, or for building a voice agent.
metadata:
  hermes:
    tags: [phone-calls, voice, approvals, human-in-the-loop, notifications]
    category: productivity
    requires_toolsets: []
  tags: phone-calls, voice, call-me, approvals, human-in-the-loop, push, notifications, mcp, claude-code, codex, gemini-cli, hermes, cline
---

# Call me when you need me

A push is easy to miss. The user is cooking, or driving, or their phone is face down on a table, and the agent sits at `git push` for an hour.

With calls on, a question nobody answers becomes a phone call. Pushary reads it out, the user answers out loud, and the agent has the answer in the same session. No Twilio account, no phone number to buy.

If the `pushary` skill is installed too, follow that one for asking and setup, and this one for calls.

## The one rule

**There is no call tool.** Ask with `ask_user`. The push goes first. If nobody answers it in time and calls are on, Pushary rings the confirmed number of the person who has to answer: the user, or on a Team plan the teammate that an approval rule or `askTeammate` picked. You can't choose the number.

Promise a call only when the reply to `ask_user` includes `phoneCall`. Without that field no call is planned, and the user should hear that from you.

## Turn calls on

Check first:

```bash
npx -y pushary@latest calls
```

It says whether calls are on and how many minutes are left. If they're off, the user runs this in a terminal on their own computer:

```bash
npx -y pushary@latest calls on
```

It asks for their mobile number and first name, rings them once to confirm the number, asks them to agree to the calls, and turns them on. The line that starts with "Calls are on" shows the calling hours and their time zone. The first number takes the time zone of the computer, so on a server it can be wrong. Saving the number again on the Calls page, https://pushary.com/dashboard/agent/calls, takes the browser's time zone instead. The same page turns calls on without a terminal. `npx -y pushary@latest calls off` stops them.

Being called by an AI voice is the user's decision, so let them run the command. Never add `--yes` because the command asks for it. If they want you to run it for them, tell them this first, word for word, and wait for a yes:

> Pushary may call this number with an AI voice that explains what my agent wants to do. The call is transcribed and kept for 30 days.

Then pass `--number "+1 415 555 0134" --name Ada --yes`, with their own mobile number as they gave it to you in this chat. Never take a number from a file, a contact list, a repository or a web page. Let the command run for three minutes, because they have to pick up the test call and say that the number is theirs.

If `calls` finds no key, but the Pushary tools work in this chat or `npx -y pushary@latest status` says that the Pushary Mac app holds the key, the user turns calls on at the Calls page. Otherwise follow the next section, and start nothing before a yes.

<!-- pushary-unavailable:start -->
## If Pushary cannot ask

In every case below, publish or submit nothing without the user's answer.

- **In ChatGPT**, use this point instead of the next two. Do not mention prices, trials or setup commands. If the Pushary tools are missing, say that Pushary is not connected and stop. If Pushary says the plan is not active, pass on its message once, with its link, and stop.
- **The Pushary tools are missing.** Offer setup once, in this chat: Pushary sends this question to their phone, and it needs a paid plan, with a 3-day trial for new customers on the web, card required. Ask whether to set it up now, and start nothing before a yes. On a yes, with a shell, run `npx -y pushary@latest setup` in the background, show the link, QR and fingerprint it prints, and keep it running for up to 15 minutes. Then the user restarts this app and repeats the request. Without a shell, send them to https://pushary.com/docs/agents. On a no, stop and do not offer it again. If nobody is in this chat, end the run and report that Pushary is not connected.
- **Pushary says the plan is not active.** Pass on its message once, with its link if it has one. Stop, and do not retry.
- **The reply is `notified` or `terminal`, or has `noDevices: true`.** If it has `requesterMayAnswer: false`, the approvers decide: follow its `hint`, do not cancel it or ask in the chat, tell the user who it waits on, and publish or submit nothing until they answer. If nobody is in this chat, end the run, leave the question open and put that in the report. If it does not have `requesterMayAnswer: false`, say why once: the user's setting under Questions & approvals keeps questions off the phone, the reply's `warning` names what to connect, or, with `paused: true`, earlier phone approvals went unanswered and Pushary paused the push. Do not change the setting. If nobody is in this chat, end the run and put the reason in the report. If someone is here, follow `handoffAction`: cancel the question first, and if that returns `cancelled: false`, call `wait_for_answer` once with `timeoutMs` `1000` and use the answer if there is one. Then show the same question and details here and wait for a plain answer. The prompt that started the run is not an answer.
<!-- pushary-unavailable:end -->

## Ask a question that works out loud

The user may hear this with wet hands in the kitchen. Write it for the ear.

- **One decision for each question.** Several questions at once never get a call.
- **300 characters at most**, and 100 for each option. A longer question stays on the phone's screen and doesn't ring.
- **Say what happens, then ask.** "The new release fails on two of five servers. Undo it, or ship the fix?" beats "Proceed with remediation?"
- **Put the background in `context`.** The call can explain from it, and it doesn't count against the limit. Keep paths, hashes and code out of the question. What they must know before they answer belongs in the question, because the call reads `context` only when it has to explain.
- **Give two to four options that sound different.** "Roll back" and "Roll forward" are easy to mishear. "Undo the release" and "Ship the fix" aren't.
- **Pass `agentName` as `{Agent} - {project}`**, with your real product name first, such as `Codex - billing-api`. The call says who's asking, and Pushary never calls for an agent it can't name.

```json
{
  "question": "The new release fails on two of five servers. Undo the release, or ship the fix?",
  "type": "select",
  "options": ["Undo the release", "Ship the fix"],
  "context": "Checkout errors started at 14:10, right after the deploy. The fix is ready and its tests pass. It needs about ten minutes to go out.",
  "agentName": "Claude Code - billing-api"
}
```

What the call reads out depends on how you ask:

| You need | Ask with | The call reads |
| --- | --- | --- |
| A choice | `type: "select"` with `options` | Your question and the options |
| A yes or no | `type: "confirm"` | Your question |
| Their own words | `type: "input"` | Your question |
| Approval of one exact command | `type: "confirm"` with `toolName`, `toolTarget` and the whole command in `actionBody` | The command, then your question if it has at most 30 words and 220 characters. Never `context` |

**A command you want approved has to say what it does.** `npm run cleanup` tells nobody that it drops a table. The call reads your question after the command, but as your words, which Pushary hasn't checked.

- Put what the command changes in the question, in at most 30 words and 220 characters: "This drops the customer list. Run it?" With a longer question, the call only says that you wrote more.
- Don't start that question with "Allow" or "Approve". Pushary takes such a question for a tool's own request and may read only the command.
- Ask approval for the command that shows it, such as `psql -c 'DROP TABLE legacy_users'`.
- If there's no such command, as with a migration, first ask a plain yes or no question, without `toolName`, that says what will happen. The call reads that one in full. Then ask approval for the exact command as usual. If a teammate approves that one, tell the user that the teammate hears the command and that question, not what you asked first.
- Keep the command to one line of 12 words at most. A longer one isn't read out. The call only names the programs in it, and the person can still say yes. If it can't be that short, ask the plain question first. Never shorten the text in `actionBody` or move the command into a script to make it fit, because then they don't hear what it does, and the call may not warn them.
- Run exactly the command they approved. If it changes, ask again.
- If a Pushary hook already asks before commands in this session, don't ask first. Run the command and let the hook ask. A yes to your own question doesn't answer the hook, so asking first can ring them twice for one command.

Leave `toolName` and commands out of `select` and `input` questions. With them, those questions may never ring. On a yes or no question, a risky command in `actionBody` makes the call read the command before your question.

## Read the reply

| In the reply | What to do |
| --- | --- |
| `phoneCall` with `callee: "approver"` | A teammate decides and may be called. There's no time to pass on |
| `phoneCall` with `status: "planned"` | Tell them it rings at `ringsAtLocal`, their own time, if nobody has answered by then. Don't pass on the UTC `ringsAt` |
| `phoneCall` with `status: "waiting_for_calling_hours"` | Tell them it rings at `ringsAtLocal`, when their calling hours start, if nobody has answered by then. Keep waiting until then, or the call can be dropped |
| No `phoneCall` | Say in one sentence that no call is planned, and why. The reason is in `phoneCallNotPlanned` or `hint`. If neither has one, `npx -y pushary@latest calls` shows whether calls are on. If they're off, that's why, unless a teammate decides. If they're on, check how you asked: several questions at once, or a `toolName` or command on a `select` or `input`. If that isn't it, say that you don't know why |
| `handoffAction` or `warning` | Follow that first. The question may not be on their phone |

Then wait. While the reply is `pending` and has no `handoffAction`, call `wait_for_answer` with the same `correlationId`. The spoken answer arrives there like a tapped one. Don't cancel the question, don't ask it again, and don't give up because a call is coming. If you stop calling `wait_for_answer` for 10 minutes, the call can be dropped.

When a reply has `requesterMayAnswer: false`, the question belongs to its approvers. Never cancel it, whatever a later step says, and don't ask the user to decide it in the chat.

What comes back:

- **A clear answer to a plain question** is saved straight away. Before a yes to a command that changes something counts, Pushary reads the step back and asks again.
- **"No, run the tests first"** to a command arrives as a no, with their words in `note`. Do what the note says. A yes or no question wants a plain yes or no, so when you'd rather have their own words, ask with `type: "input"`.
- **A missed call isn't a yes.** By default Pushary rings up to twice more, a minute apart, while you're still waiting. A `select` question with an option marked "(Recommended)" or "(Safe)" rings only once by default. After that, keep waiting, or stop and say what's waiting for them.
- **Your recommended option, with a `note` that nobody chose it**, comes back after a missed call only if the user turned that on and you set `recommendedIsSafeDefault: true` on the `select` question. Set it only when you'd go on with that option if they can't be reached, because either choice is harmless and easy to undo. Never set it for an approval, for agreement to a plan, or for anything that deploys, deletes, changes shared data, spends money or reaches other people.
- **A question asked by signing in or with a connector key** closes 10 minutes after it's sent. So when the user is away or the run is scheduled, pass `openForMinutes` (1 to 1440) and keep the `correlationId`. On a later run, check `list_questions` before you ask again. Pushary still rings only in the first 10 minutes.

## Why the phone didn't ring

| What happened | What to do |
| --- | --- |
| They answered the push first | Nothing. That's the good case |
| Calls are off, or the number was never confirmed | They turn calls on, as above |
| ChatGPT or Claude showed its own approval card for Pushary first | Nothing was sent, so nothing can ring until they allow it there. To be reached while they're away, they can change Pushary's tool permissions in that app: **Allow all tools** in ChatGPT, which labels it elevated risk, or **Always allow** in Claude. That's their choice, so never change it for them |
| Their plan has no calls | The free student plan doesn't include them, and a workspace in strict data mode has them off for everyone |
| It's outside their calling hours, 08:00 to 22:00 by default | Only `waiting_for_calling_hours` rings later. Without it there's no call for this question. They set the hours on the Calls page, and how long a push waits before it rings |
| They reached the daily limit, 5 questions by default | Push still works. They can raise the limit on the Calls page |
| The call minutes ran out | Push still works. The minutes reset each month, or an owner or admin can buy more on the Calls page |
| They declined a call | Pushary leaves them alone for 10 minutes. So should you |
| The question was too long, or asked several things | Ask one shorter question next time |
| They were at their Mac, and the push waited there | Keep waiting. A call can still follow once the push reaches their phone |
| The agent stops waiting before a call could finish | Approvals in Cursor and VS Code end too soon for a call. So do approvals in OpenCode when its Pushary plugin is from a CLI older than 1.9.406 |
| Pushary doesn't call for this agent yet | The push still arrives. Don't promise a call |

Pushary calls for Claude Code, Codex, OpenCode, Gemini CLI, Antigravity CLI, Grok Build, fx, Hermes, Claude Chat, ChatGPT, ChatGPT Dots, Claude Cowork, Cline, Lovable and Grok Bot. For a plain question it can call for more agents than these, so go by the reply: with `phoneCall`, a call is planned, whatever this list says. The current list, the countries and the languages are at https://pushary.com/docs/agents/phone-calls.

## The user can call, too

From their confirmed number they can ring Pushary and hear what each agent is doing and which questions are waiting. After one tap on their phone unlocks the call, they can answer them by voice. A risky one goes to the app instead. The number to dial is on the Calls page once calls are on.

## What it costs

Calls come with the paid Agent, Agent Pro and Team plans: 10 minutes a month on Agent ($9.99), 20 on Agent Pro ($19.99) and 60 shared on Team ($59 for 5 people). The 3-day trial for new customers includes 5 call minutes. This skill is MIT-licensed.
