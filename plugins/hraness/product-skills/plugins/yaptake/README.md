# VaporCut for coding agents

Edit video by changing a transcript on your Mac. Cut a false start, reorder a take and add captions offline. An optional assistant can propose edits for you to review.

This package teaches a coding agent to edit a saved VaporCut project through
the local `vaporcut` command. The CLI edits local projects. Your agent’s
own model and data settings determine what it sends to its model.

## Set up VaporCut

[Download VaporCut](https://vaporcut.com) for Apple Silicon and macOS
26.0 or newer. This package supports version 0.2.0
(build 443). In the app, choose **Help → Use with Coding Agents…** to
set up your agent and the command line.

Install this package through your agent's skill or plugin installer. The
[setup guide](https://vaporcut.com/docs/agents) explains the supported connections.

## Make an edit

Open a saved project in VaporCut, give your agent its project folder, and ask:

> Remove filler words and shorten long pauses. Validate the edit before
> applying it, then preview the changed passage so I can review the cut.

The agent reads the transcript, checks its proposed edit and applies it as
one undo step. You can review the result in VaporCut. Export when you are
ready. The app’s export allowance applies.

For commands and the editable transcript format, see the [CLI
reference](https://vaporcut.com/docs/cli) and [editing
reference](https://vaporcut.com/docs/agent-requests).

## License

The skill and integration files in this package use the MIT license.
The VaporCut application has its [own license and terms](https://vaporcut.com/terms).

## Add the skill to an agent

Set up the product as described above, then install its integration files.

For Codex CLI:

```sh
codex plugin marketplace add https://github.com/hraness/product-skills.git
codex plugin add yaptake@hraness-products
```

In Claude Code:

```text
/plugin install yaptake --marketplace hraness/product-skills
```

A Cursor team marketplace administrator can import
`https://github.com/hraness/product-skills`, then select this product. See
[Cursor's repository import instructions](https://cursor.com/docs/plugins#add-a-team-marketplace).
These repository installs are separate from public directory approval.
