---
name: get-started
description: Get started with Postrippl. Checks the connection and which social accounts are connected, explains where to connect more, and helps the user write and schedule a first post. Use when the user has just installed the Postrippl plugin, or asks how to start with Postrippl or what it can do.
---

# Getting started with Postrippl

Keep this short and friendly. The user's own instructions always come first.

1. Call `list_social_accounts`. If the Postrippl tools are missing or say the user is not signed in, ask the user to connect Postrippl and sign in with their Postrippl account, and stop.
2. **No accounts yet:** say that social accounts are connected on the Accounts page in Postrippl, not from the chat. Ask the user to come back once one is connected, and stop.
3. **Accounts connected:** list them, one short line each with the platform and the account name.
4. In two or three sentences, say what the user can ask for, with one or two examples that use their own platforms, such as "Schedule this on LinkedIn tomorrow at 9am" or "Plan five posts for next week on Bluesky and Threads". Mention that images and videos from their computer can be attached.
5. Offer to write a first post together. If they say yes, follow the `schedule` skill: draft it, show it, and schedule or publish it only after they say yes.
