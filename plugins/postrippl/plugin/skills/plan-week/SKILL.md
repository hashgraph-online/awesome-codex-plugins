---
name: plan-week
description: Plan and schedule a series of social media posts with Postrippl, such as a week of daily posts, a launch countdown or a content calendar, on one or several platforms. Use when the user wants several posts spread over days or weeks rather than a single post.
---

# Planning a series of posts

This skill turns a topic or a brief into a schedule of posts and books it in Postrippl with `create_bulk_posts`. Use the `schedule` skill for caption limits, media and errors. The user's own instructions always come first.

## Steps

1. **Get the brief.** Ask only for what is missing: the topic or goal, which accounts, how many posts, which days and times, and the user's timezone. If they gave a source (a file, notes, a page), work from it and don't invent facts, prices or dates that aren't in it.
2. **Check accounts and room.** Call `list_social_accounts`, then `get_scheduling_limits` for the planned dates. If a platform's daily limit would be passed, spread the posts out or tell the user.
3. **Show the plan as a table** before creating anything: date and time, account(s), the caption for each platform, and any media. Make each post stand on its own, and vary the openings so the series doesn't repeat itself.
4. **Revise** until the user says yes. Change only what they asked to change.
5. **Book it** with one `create_bulk_posts` call of up to 20 posts. Every post needs a future `scheduledFor`; the batch is created in full or not at all. Set a `batchKey` (up to 64 characters, for example the topic plus the first date) so a retry never creates the batch twice. For more than 20 posts, split them into batches with their own keys and say so.
6. **Confirm** from the result: how many posts were scheduled, the first and last date, and that each can be edited or cancelled in Postrippl, or with `update_post` and `delete_post`.

## Drafts instead of a schedule

`create_bulk_posts` always schedules. If the user wants to review the posts in Postrippl first, create each one with `create_post` and `isDraft: true` instead, and tell them the drafts are waiting in Postrippl.

## Defaults when the user has no preference

- One post a day, at a time the user picks. If they ask you to choose, suggest a morning slot in their timezone and say why.
- Media: ask once whether any post should carry an image or video. Instagram, TikTok, YouTube and Pinterest posts can't go out without one.
