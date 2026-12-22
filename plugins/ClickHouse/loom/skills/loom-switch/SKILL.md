---
name: loom-switch
description: "Type `loom: off-record`, `loom: on-record`, `loom: no-recall <prompt>`, `loom: save`, `loom: save \"<sentence>\"`, `loom: work [new <name> | close | <name>]` or `loom: help`; the plugin's prompt hook applies it."
disable-model-invocation: true
argument-hint: off-record | on-record | no-recall <prompt> | save ["<sentence>"] | work [new <name> | close | <name>] | help
---
<!-- loom-switch skill body -->
This skill changes nothing by itself: the plugin's prompt hook applied the switch the user typed and answered it in this context with text starting "Loom". If that answer is there, start your reply with it word for word (where Loom names the line to start with, that line); then, unless Loom says this prompt was not run, if text other than a save's quoted sentence follows the switch word in the arguments, answer that text as the user's prompt, calling no Loom tool unless the answer says back on the record; else stop. A workstream brief after a `work` answer is where that work stood. If it is not there, say the switch did not take effect: the hooks may be untrusted (`/hooks`) or the plugin is too old. Never say Loom is off unless the answer says so.
