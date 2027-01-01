---
name: plan-the-week
description: Plan and draft a week of social posts from what has worked before, then put them on the PostSpan calendar for approval. Use when the user asks for a content plan, a week of posts, or what to post next week.
---

# Plan the week

Requires the PostSpan MCP server (https://mcp.postspan.io/mcp). If its tools are missing, point the user to https://postspan.io/agents.

## Steps

1. **Look at the numbers.** Call `social_get_insights` with `days: 30`. Note the top posts and the channels doing best. A missing number means it isn't available, not that it is zero.
2. **Look at the calendar.** Call `social_list_posts` for the coming seven days, so you fill gaps and don't repeat what is already there.
3. **Read the voices.** Call `social_get_brand_memory`. Use only accounts that are connected and postable.
4. **Ask one question** if you need it: is anything happening this week, such as a launch, an event or an offer?
5. **Propose the plan as a table:** day, account, topic, why. Suggest three to five posts unless the user asked for another number. The **why** column must point to a real number, a gap in the calendar or something the user told you.
6. **After the user agrees to the plan, write the posts.** Write a separate version for each network, within its `max_chars`.
7. **Show the drafts, then save them** with `social_create_post`, `mode: "submit"`, without `scheduled_at` unless the user has given times.
8. **Ask about times once for all posts**, using the options in each result's `ask_user`. Set them with `social_update_post`.
9. **Finish** with one line per post: account, time and `preview_url`.

## Rules

- Never invent an offer, a price, a date or a customer story to fill a slot. Leave the slot empty and say what you need.
- If there isn't enough data to say what works, say that and plan from the brand notes instead.
- Confirm before a post gets a time: with approval turned off it publishes at that time.

## Example

> Plan next week's posts for our LinkedIn page and my X account.
