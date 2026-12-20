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
  talk about, the photos, and `writing`: the guide MimikFlow's own writer
  follows, the author's measured rhythm, and `already_said`.
  `get_content_results`: what worked for this user and "the posts that work"
  on LinkedIn this week.
- `writing.already_said` lists the subjects this account's posts told in the
  last weeks, the ones the user set aside, and the ones their other accounts
  told. Never write one of them again: the same event, story, client proof or
  thesis in other words is the same subject. A subject only comes back with a
  new fact.
- The user's identity and proofs (`who_am_i`, `social_proof_stories`) are the
  raw material: true stories, real figures, real clients. Never invent an
  anecdote or a result; ask for one.

## Writing

- The hook (read before "see more") decides everything: one sentence that
  holds a true, precise fact (a date, a named person or brand, a move, a
  figure) and what unexpectedly followed, tied together. It states, and holds
  back one precise fact that only the post gives; a line in brackets may open
  the body with a detail of the same story, never an announcement of what
  the post will say. Never a question to the reader, never "In today's world".
- One idea per post, short sentences, the user's way of speaking. Small
  imperfections and a plain "Bon." are part of a human voice; keep them.
- Never name a competitor of the user (a company or a tool their clients
  could buy instead of their offer), and never build a post on a competitor's
  news: its funding round, its launch, its acquisition.
- By default each post ends with one action, written for that post: who it
  is for, what the offer changes for them, then the one thing to do (the
  user's link and keyword exactly as declared). It comes as a P.S. when it
  does not follow from the post (after a story, a news item), and the body
  then does not talk about the offer.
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
