---
name: schedule
description: Schedule, publish or draft social media posts with Postrippl (Instagram, TikTok, X, YouTube, LinkedIn, Facebook, Threads, Pinterest, Bluesky, Discord). Use when the user wants to post, schedule, plan or draft content for social media, attach local images or videos to a post, or check, list, edit, move or delete posts they scheduled.
---

# Scheduling posts with Postrippl

Postrippl publishes to the social accounts the user connected in Postrippl. You reach it through the Postrippl tools that come with this plugin.

## If the tools are missing or ask for sign-in

The first call opens a browser sign-in. If the Postrippl tools are not available or say the user is not signed in, ask the user to connect Postrippl and sign in with their Postrippl account.

## Order of calls

1. `list_social_accounts`: the `id` of each account is what `accountIds` takes, and `groups` are the user's own names for several accounts ("my food accounts"). If the list is empty, ask the user to connect one on the Accounts page in Postrippl, and stop.
2. `get_scheduling_limits`: checks the plan and how many posts each platform can still take around the target time. Call it before posting.
3. `create_post` for one post (to one or several accounts), or `create_bulk_posts` for a series (up to 20, all scheduled, all or nothing). Pass a `batchKey` to `create_bulk_posts` so a retry never duplicates the batch. For a series, follow the `plan-week` skill.
4. `get_post` or `list_posts` to check what happened. `delete_post` removes a post; it does not delete one that is already live on the network.
5. `update_post` to move or rewrite a post that hasn't gone out yet: send only what changes. `mediaUrls` is the full new list, so include the files to keep. An account with its own caption keeps it unless `platformCaptions` changes it. `accountIds` changes where it goes, `schedule: true` sends a draft at its time, `postNow: true` right away. Don't delete a post and create it again to change it.

## Before you post

- Show the user the exact text, accounts, media and time, and get a yes. Do the same before changing a post. Posting is public and can't be taken back. If they haven't said when, ask, or offer a draft (`isDraft: true`).
- Times are ISO 8601 with an offset, in the user's timezone unless they say otherwise: `2026-05-04T09:00:00+02:00`. Use `postNow: true` only when they ask to post right away.
- Some connections are drafts only. If a result says the post was saved as a draft, tell the user they schedule it in Postrippl.

## Writing for each platform

Write a caption that fits each platform rather than one text everywhere. Put the shared caption in `caption` and per-account versions in `platformCaptions`, one entry per account id.

| Platform | Caption limit | Notes |
|---|---|---|
| X | 280 (4,000 with Premium) | Short, one idea. No hashtag stacks. |
| Bluesky | 300 | Like X. |
| Threads | 500 | Conversational. |
| Pinterest | 800 | Needs an image or video and `pinterestBoardId`; ask the user for the board. |
| Discord | 2,000 | Plain text, Markdown works. |
| Instagram | 2,200 | Needs an image or video. Hashtags at the end. `instagramStory: true` posts it as a Story: one image, or a video up to 60 seconds. |
| TikTok | 2,200 | Needs a video, or images (sent as a photo carousel), and `tiktokPrivacy`: ask the user who can see it, never pick for them. Comments, Duet and Stitch are off unless they want them (`tiktokComments`, `tiktokDuet`, `tiktokStitch`). Or `tiktokDrafts: true` to send it to their TikTok drafts. |
| LinkedIn | 3,000 | First two lines carry it; line breaks help. Takes a PDF, shown as pages to swipe. |
| YouTube | 5,000 | Needs a video. The first line becomes the title (100 characters max). Public unless `youtubeVisibility` says `unlisted` or `private`. |
| Facebook | 63,206 | |

## First comments and threads

- `firstComment` goes under the post as soon as it's live, on X, LinkedIn and Bluesky. It's a good place for a link.
- `thread` is a list of the posts after the first one, on X and Bluesky: up to 10 posts with the first, each within the platform's limit. Text only, the images or video go with the first post.

## Media

A post takes up to 35 images and videos. With both in one post, Instagram and Threads publish them all in order, YouTube gets the first video, and the others get only the images. On Instagram, a video beside other files can last 60 seconds at most. Of the images, TikTok takes all 35; the others publish the first ones they allow (20 on Instagram, Threads, X and LinkedIn, 10 on Facebook, Bluesky and Discord, 5 on Pinterest). The result says so: tell the user.

- **PDF carousel on LinkedIn:** put one PDF alone in `mediaUrls`, up to 100 MB and 300 pages, with a short `pdfTitle` (58 characters max). LinkedIn shows its pages to swipe; the other platforms get the first ones as photos, and YouTube can't take it. Use it when the user has a PDF or slides saved as one.
- **Public URL:** pass it in `mediaUrls`.
- **A file they already have in Postrippl** ("the ramen photo from last week"): find it with `list_media`, by file name or old caption, and pass its `mediaUrl`. You can't see what a photo shows, so when it isn't clear which one they mean, ask, or call `upload_media` with the same `search` so they pick it.
- **A file attached in the chat:** if you have the `attach_files` tool, call it with that file, then pass the `mediaUrl` it returns.
- **Local file** (anything on the user's disk):
  1. Get each file's size in bytes and MIME type (`image/jpeg`, `image/png`, `video/mp4`, ...).
  2. Call `request_media_upload` with a `files` list giving each file's name, type and size.
  3. Upload each file's raw bytes with an HTTP PUT to the returned `uploadUrl`. The `Content-Type` header must equal the `type` you sent. Don't use form-data or base64. Upload URLs expire after 10 minutes; request new ones if needed.
  4. Pass the returned `mediaUrl` values in `mediaUrls`.

## When something fails

- A limit error: read `get_scheduling_limits` again and suggest another time or fewer accounts.
- No plan: the tool's answer says what is missing. Pass that on, and stop.
- A post shows `failed`: `get_post` gives the reason per platform. Then `retry_post` publishes it again where it failed, never where it is live. If it says the post may already be live, ask the user to look first. Reconnecting the account on the Accounts page in Postrippl fixes most sign-in errors.
