---
name: hopper-documentation
description: Documents the current conversation in 7 documents (index, full conversation, simplified conversation, decisions, completed work, pending items and handoff) in the project's docs-by-hopper-documentation folder, and shows where earlier work stopped. The plugin already copies every conversation and writes the other documents by itself when the conversation grows or stops, so use this skill only when the user explicitly asks, in any language, to document or record this conversation or session, save progress, write a handoff or save what is needed to continue in a new session, as in "document this conversation", "documente a conversa" or "faça o handoff", or asks to continue or resume work from an earlier conversation or session, as in "where did we stop?", "vamos continuar" or "onde paramos?". Do not use when the message only mentions, discusses or tests documentation, states a decision, asks to document code, asks to go on with a task already in progress in this conversation, or asks to explain, review or edit this skill. When in doubt, do not use it.
---

# hopper-documentation

## What the skill produces

The skill records the conversation in 7 Markdown documents in the project's `docs-by-hopper-documentation` folder. Each conversation has 1 subfolder, named with the date of the first message and the conversation code. Documents 1, 4, 5 and 6 stay at the root of the folder and cover every conversation of the project, from any tool.

- The index gives the reading order and 1 row per conversation, with the tool, the last run and the subject.
- The full conversation is append-only. The program hides secrets and summarizes each tool use in 1 line.
- The simplified conversation rewrites each segment in short sentences, with the source of each paragraph.
- The decisions, completed work and pending items have an identifier, a source and a status. Completed work includes any finished delivery.
- The handoff covers the goal, current state, next step, decisions, constraints, findings, pending items, gaps and how to resume.

The program copies the full conversation without AI. Documents 3 to 7 are written by a model from the same vendor as the tool, called with no tools and following the writing rules and templates of the documents' language: [writing-rules.md](writing-rules.md) and [templates.md](templates.md) in English, [writing-rules.pt-br.md](writing-rules.pt-br.md) and [templates.pt-br.md](templates.pt-br.md) in Portuguese. The program checks the response, numbers the items and writes the documents.

The documents are in English unless `config.json` sets `"language": "pt-br"`. A folder that already has documents keeps their language.

## How the skill runs

The documentation runs by itself, without AI, after each AI response: the plugin's end-of-turn hook starts a separate check that copies a new conversation to the full conversation and measures the new volume. The writer runs when that volume passes the limit, when the user asks, or when the check of another conversation finds this one stopped for 30 minutes with at least 5 thousand pending tokens; a stopped conversation below that only gets the copy. Each writer call uses the quota of the tool's plan, and an answer with a problem the writer can fix, such as a missing source, gets 1 more call.

Only an explicit request runs a command. A message that only mentions, discusses or tests documentation, or that states a decision, is not a request: answer it normally, and the plugin documents it by itself later. When in doubt, do not run a command.

In the steps below, `<this skill's folder>` is the folder that contains this `SKILL.md`.

### Documenting

When the user explicitly asks to document or record this conversation, save progress, write a handoff or save what is needed to continue in a new session:

1. Run the command below.

   ```sh
   python3 "<this skill's folder>/scripts/hopper_documentation.py" request
   ```

   To document another conversation, add `--conversation <code>` with the code the user gives, as in "document conversation 57f1a26f". The code has 8 or 12 characters, or is the whole identifier without separators, and appears in the table of the folder's index. Use the code whole, as the index shows it. The other conversation must have run on this same machine and account. With `--conversation`, the command documents that conversation before it answers, which can take several minutes, so give it the longest timeout your command tool allows. The command writes to the plugin's data folder and to the other conversation's folder and calls the writer, so a sandboxed command tool, such as Codex's, needs permission to write outside the project and to use the network. Ask for it when the tool offers it.

2. Repeat to the user the line the command prints, without changing the text.
3. Without `--conversation`, continue the response normally, without waiting for the documentation. It runs at the end of this response, and the result appears in the folder's index. With `--conversation`, when the line gives the path of the handoff and the user wants to continue that conversation, read that handoff before going on. When the line says the documentation did not finish, or the command stops before it answers, the documentation runs again at the end of this response.

### Resuming

When the user asks to continue or resume work from an earlier conversation or session, as in "let's continue", "where did we stop?", "vamos continuar" or "onde paramos?":

1. Run the command below in the project folder. It only reads the documentation. It prints where the most recent conversation stopped, its next step, whether its handoff is up to date and the other conversations of the folder.

   ```sh
   python3 "<this skill's folder>/scripts/hopper_documentation.py" resume
   ```

2. If the user named other work, or if the most recent conversation is this same conversation, run the command again with `--conversation <code>` for the conversation in the list that matches.
3. If the output says that the handoff is behind or does not exist, run the `request` command with the same `--conversation <code>` before continuing, as described in Documenting, and read the handoff it points to.
4. Tell the user where the work stopped and what the next step is, and continue from there. Read the full handoff when you need more detail.

A request to go on with a task already in progress in this conversation is not a request to resume: just continue it.

Leave writing the documents to the program and do not edit the documents by hand. A request to explain, review or edit this skill, or to explain what a handoff is, asks only for that analysis or change, without running a command.
