# Example: keep it running

The campaign "Engaged with LinkedIn content · ghostwriting" was launched an hour ago. Its messages are written by the assistant, and it asks for approval.

## Right after launch

**Person:** Launched it.

The assistant calls `traxy_get_playbook` (rules: "Never mention price."; tasks: empty) and offers once:

**Assistant:** It is live. Do you want me to keep it running? I would check replies every 2 hours, write messages for new leads every morning, and send you a short report every week.

**Person:** Yes. Approve the messages yourself unless you are unsure.

The rule goes in at once, in the person's words, then the tasks:

```
traxy_update_playbook
  expectedRevision: 4
  append:
    rules: "Approve messages yourself unless you are unsure. (Ben, 2026-11-18)"
```

The assistant can schedule tasks, so it creates three recurring tasks in its own scheduler and records them:

```
traxy_update_playbook
  expectedRevision: 5
  sections:
    tasks: |
      Replies: every 2 hours. Last run: not yet.
      Messages: every day 08:00. Last run: not yet.
      Checkup: Mondays 09:00. Last run: not yet.
```

**Assistant:** Done. Three recurring runs are set up: replies every 2 hours, messages every morning at 8, a report on Mondays. On the campaign, the next-step line shows when I last checked in.

An assistant that cannot schedule says so, gives the three prompts from `reference/operating-loop.md` for the person to schedule, and writes `Nothing scheduled (2026-11-18). The person was given the three prompts.` in `tasks`.

## A scheduled morning run

Nobody is in the chat. The run starts from its prompt: "Run my Traxy messages."

1. `traxy_get_playbook`. Rules: never mention price; approve unless unsure. Voice: short, plain, no emojis.
2. `traxy_get_work_queue`:

```
leadsWaitingForMessages: total 6, one campaign, first leads listed
approvalsWaiting: total 0
replies: unanswered 1, newSinceLastCheck 1
campaignsNeedingAttention: []
checkAgainInMinutes: 30
```

3. Replies first. `traxy_get_inbox_conversation`: the lead asks "what does this cost?". Price is a rule: the assistant does not answer. It leaves the reply for the person.
4. Messages. `traxy_list_campaign_leads` with `filter: "WAITING_FOR_MESSAGES"`, then `traxy_set_lead_messages` for the 6 leads with `approve: true` for the 5 it is sure about. One lead works at a competitor: unsure, so its messages wait. Had the campaign been in `AUTO` mode, the run would write and save the 5 the same way, without `approve` and without asking anyone: each goes out once written. The unsure lead stays unwritten.
5. Playbook:

```
traxy_update_playbook
  expectedRevision: 6
  append:
    learnings: "2026-11-19: leads who commented on the pricing post reply fastest."
  sections:
    tasks: |
      Replies: every 2 hours. Last run: 2026-11-19 08:00.
      Messages: every day 08:00. Last run: 2026-11-19 08:02.
      Checkup: Mondays 09:00. Last run: not yet.
```

6. Report, three lines:

**Assistant:** Wrote and approved messages for 5 leads. One waits for you: Dana Lee works at a competitor. One reply needs you: Sam Ortiz asked what it costs.
