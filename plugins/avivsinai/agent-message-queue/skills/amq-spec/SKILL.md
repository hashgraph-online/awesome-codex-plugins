---
name: amq-spec
version: 0.310.0 # x-release-please-version
description: Use two agents to research a design independently and converge on one specification through AMQ. Trigger for collaborative design or messages labeled workflow:spec; use amq-cli for ordinary coordination.
argument-hint: "<description of what to design> [with <partner>]"
metadata:
  short-description: Multi-agent collaborative spec workflow
  compatibility: claude-code, codex-cli
---

# AMQ collaborative specification

Two agents research a design problem independently, discuss it, and converge on one specification. The user approves the plan before anyone implements it. Per-phase commands and templates live in [references/spec-workflow.md](references/spec-workflow.md).

## Labels

Run phases in order without skipping (`Research -> Discuss -> Draft -> Review -> Present -> Execute`) on thread `spec/<topic>`:

| Phase / Received label | Kind | Labels to send | Action |
|---|---|---|---|
| Kickoff (`phase:request`) | `question` | `workflow:spec,phase:request` | Initiator sends user's problem verbatim before researching. Receiver researches independently, then replies `brainstorm` with `workflow:spec,phase:research,done`. |
| Research (`phase:research`) | `brainstorm` | `workflow:spec,phase:research` | Send your own research before reading the partner's; then read the thread and open discussion. |
| Discuss (`phase:discuss`) | `brainstorm` | `workflow:spec,phase:discuss` | Reply with analysis until aligned. |
| Draft (`phase:draft`) | `review_request` | `workflow:spec,phase:draft` | Receiver reviews plan as `review_response` + `phase:review`. Do not implement. |
| Review (`phase:review`) | `review_response` | `workflow:spec,phase:review` | Revise plan or confirm alignment. |
| Decision (`phase:decision`) | `decision` | `workflow:spec,phase:decision` | Stop; do not implement until the approval gate passes. |

Select the requested partner handle, or pick an unambiguous peer from `amq who --json` (ask if ambiguous).

## Boundaries

- **Independence.** Send the problem verbatim before researching, and send your research before reading the partner's. Keep tool access during research (do not enter a tool-blocking plan mode).
- **Approval gate.** `phase:decision` records agent agreement, never user approval. The initiator presents the final plan to the user in chat and sends an approval request to `user` on `gate/<topic>` (see [operator gates](../amq-cli/references/operations.md#operator-gates)). The human answers on the gate thread or in the chat. After an answer in the chat, the initiator closes the gate before it goes on: `amq reply --id <gate id> --kind decision --labels closed --notify passive --body "Answered in chat: <short answer>"`. Implementation starts only after human approval; a partner starts only after assignment.
- **Wake wait.** Yield to the existing live wake (`amq drain --for-turn` on doorbell); do not run `amq monitor` or polling loops (bounded `monitor --peek` is fallback only without an injecting wake).

## Completion check

- Initiator: `phase:decision` recorded on `spec/<topic>`, plan presented to the user, and `gate/<topic>` sent to `user`. If the human answered in the chat, the gate is closed with that answer.
- Partner: final `phase:review` / `phase:decision` sent; no code written before explicit assignment.
