# LinkedIn posts (Posts option)

The Posts tools (`get_content_overview`, `list_content_posts`,
`get_content_post`, `write_content_post`, `decide_content_post`,
`update_content_setup`, `list_content_ideas`, `manage_content_idea`,
`set_content_post_visual`, `manage_content_photos`, `get_content_results`,
`get_content_setup`) appear only when the option is open on the account.
Without them, never name the option nor suggest buying it from here: the
offers in `offers.md` say when.

Posts feed the prospecting: people who react to a post become warm
prospects for the campaign, which is why a regular post rhythm raises
replies.

## Before writing

- `get_content_setup`: the voice, the strategy, the campaigns the posts may
  talk about, the photos. `get_content_results`: what worked for this user and
  "the posts that work" on LinkedIn this week.
- The user's identity and proofs (`who_am_i`, `social_proof_stories`) are the
  raw material: true stories, real figures, real clients. Never invent an
  anecdote or a result; ask for one.

## Writing

- The hook (first one or two short lines, read before "see more") decides
  everything: a concrete fact, a number, a tension, a short story start.
  Never a question to the void, never "In today's world".
- One idea per post, short sentences, the user's way of speaking. Small
  imperfections and a plain "Bon." are part of a human voice; keep them.
- By default each post ends with one action: the natural next step of the
  post, or a P.S. when it does not follow from it (a resource, a call).
- `write_content_post` returns `ai_turns`: passages that read as written by
  an AI. Rewrite them, do not just delete words (the next AI phrasing comes
  back otherwise).
- Visuals: `set_content_post_visual` (a photo of the user, a drawn card with
  a real figure or quote, a web image, none).

## Publishing

Posts are never published automatically by default: the user approves each
one (`decide_content_post approve`, or `approve_week`). Propose, show, and
publish only on their go. Three posts a day at most.

## Settings

`update_content_setup`: the voice (merged key by key), the strategy text,
the campaigns posts must not talk about, the visual style, the pause, and
`comment_instructions` for the comments MimikFlow writes on other people's
posts and the replies under the user's own. Keep instructions short; describe
intent, not a list of bans.
