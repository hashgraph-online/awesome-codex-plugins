---
name: agent-deck-run
description: Direct delegation requests to the session launcher.
---

Use the launcher's fleet workflow for delegation and follow-up. The user names the deck. If the launcher is unavailable, report that and stop. Deck provides scoped access, playbooks, and feedback.

## Corrections from a delegated run

The orchestrator proposes a playbook patch on its bound deck for review gaps it observed. A worker files only for a direct human correction. Quote the correction in `user_feedback_excerpt` and include the launcher run ID, session ID, and tool profile when available. Omit secrets.
