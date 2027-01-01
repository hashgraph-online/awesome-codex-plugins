# LinkedIn posts (Posts option)

MimikFlow prepares the user's own LinkedIn posts each week, places them in a
calendar and publishes them from their account. People who react to a post
become prospects of the campaign, so a regular rhythm feeds the prospecting.

These tools are listed only when the option covers one of the user's accounts.
Without them, do not offer to manage posts. A user who asks about posts is told
in one sentence that they are set up on the Posts page of the app;
`search_help` has the details.

A post goes out under the user's name, in front of their whole network.
Approving, rejecting, publishing or changing the mode each need their yes,
after they saw the final text and the picture.

## Contents

1. Where the week stands
2. Judging a post
3. Writing one for the user
4. The hook
5. The picture
6. Ideas
7. What works
8. Settings

## 1. Where the week stands

`get_content_overview`: the mode, the next preparation, and the counts.

- `mode` `validation` (the default): nothing leaves before the user approves
  it. `auto`: complete posts leave at their slot without being read. That mode
  is the user's own choice: never propose it, and switch it on only when they
  ask, after saying so.
- `to_approve`: ready, waiting for a yes. `review`: incomplete drafts, each
  with its reason in `held` (`list_content_posts`):

| `held` | Say |
| --- | --- |
| `no_hook`, `wrong_language`, `no_accents`, `banned_word` | what is wrong in the text, with a corrected version |
| `promise` | it promises a resource the user never declared: remove it, or ask them for the resource |
| `no_destination` | it asks for an action without its link: ask for the link |
| `visual` | the picture is missing or cannot be used: section 5 |

`decide_content_post`: `approve` one, `approve_week` with `start` and `end`,
`reject` (no way back), `publish_now` on an approved post (irreversible, three
a day at most).

## 2. Judging a post

Cards carry an excerpt and no picture. `get_content_post` before any opinion,
and judge the text and the picture together. The notes in `editor` are the
machine's own review, never a reason to hold a post.

Say the app's words (`stage_words`, `post_type_words`), never a code: « faire
connaître » / "build awareness", « faire comprendre » / "build trust", « faire
acheter » / "drive action".

## 3. Writing one for the user

You write it; the connector saves it. Read first, together:

- `get_content_setup` > `writing`: `guide` (how MimikFlow writes), `rhythm`
  (measured on their real posts), `hooks` (formulas free for this post) and
  `already_said`: the subjects their accounts told lately or set aside. Never
  write one of these again. The same event, story, client or thesis in other
  words is the same subject; it comes back only with a new fact.
- `get_content_results` > `posts_that_work`, same genre: take the mechanism,
  never the subject, a sentence or a number.

Then:

- **Facts** come from the user or from the account's proof points. Never an
  invented meeting, client, quote or figure: ask for one. When `editor.story`
  exists, its checked facts are the only ones.
- **Words** a 12-year-old follows: one idea per sentence, everyday words, an
  acronym said by what it is.
- **Shape**: one idea, short paragraphs with a blank line between them, the
  length the subject needs. It ends on a statement, never on a question thrown
  at the reader.
- **Voice**: what their posts show at their most excited (capitals, three
  exclamation marks) comes back at the measured rhythm, not in every post.
- **The last lines**: one action, written for this post. Who it is for, what
  the offer changes for them, then the one thing to do, with the link or the
  keyword exactly as declared (`ctas`, `lead_magnets`, otherwise the
  campaign's goal). When it does not follow from the post, it comes as a P.S.
- **Never a competitor**: no company or tool their clients could buy instead,
  and no post built on its news.

Show the text, then `write_content_post`. The answer carries `ai_turns`, the
passages that read as written by an AI: rewrite each in the author's own words
(send `post_id` and the whole `text`), without another ready-made turn in its
place, and show the result.

## 4. The hook

What shows before "see more" decides everything. One line, or two short ones
without a blank line between them, a dozen words. It states the post's most
surprising concrete fact, with what is at stake, and holds back one precise
thing that only the post gives. Never a question, never the conclusion, never
"In today's world".

Build it on a formula of `writing.hooks`, from a family the last three posts
did not use: its id goes in `hook_formula`, its words are never copied. Send 4
to 7 `other_hooks`, each `{text, formula}` from another family, for the user
to choose from. A text the user wrote carries no formula.

## 5. The picture

`set_content_post_visual`:

- `drawn`: made from the post's words. `layout` `hook` (the idea in one large
  sentence), `number`, `quote`, `photo`, `une` (a photo full frame, the title
  over it) or `diagram`. A figure or a quote is taken word for word from the
  post.
- `drawn` with `diagram`, for a post that explains something: `shape` `versus`
  (two columns facing each other), `split` (a whole cut into parts), `bars`,
  `sum` (a calculation down to its result) or `steps`, and its `rows`, in the
  post's own words and figures. Take the shape the post already holds; without
  one, a photo of theirs does better. A photo of theirs comes first anyway.
- `photo`: one of theirs. The library is in `get_content_setup`. Only described
  photos are ever proposed: `manage_content_photos` `describe`, in the user's
  words or with a description they confirmed.
- `search`: looks on the web. Then `get_content_post` with
  `include_candidates: true`, show them, and `web` with the `web_index`. The
  image belongs to its owner: say so.
- `none`.

## 6. Ideas

The notebook is what the weekly preparation reads first. `list_content_ideas`,
then `manage_content_idea`: `add`, `update` or `dismiss` (the `id` listed is
its `idea_id`). Only ideas the user asked for or approved, in their words. A
dismissed idea does not come back. An idea written right away, or a new
strategy: the « Pilote » / "Pilot" chat of the Posts page, in the app.

## 7. What works

`get_content_results`: `published` with `leads_from_reactions` (people who
reacted and became prospects, the figure that matters most here), then
`what_works`, the lessons learned from their posts. A lesson they agree with is
kept, one they do not is released or dismissed: `update_content_setup` with
`pattern` `{line_id, action}`.

Views are not prospects, and a prospect is not a sale. Two or three posts prove
nothing: compare months.

## 8. Settings

`update_content_setup`, after reading `get_content_setup`:

- `voice` and `strategy_doc` are merged key by key, but a key that holds a list
  (banned words, expressions, `pillars`, `positions`, `lead_magnets`, `ctas`,
  `excluded_campaigns`) is replaced: send the whole list, with the change.
- `proof_points`, `lead_magnets` and `ctas` hold only what the user gave.
- The campaigns the posts leave out: `excluded_campaigns`, with the ids of
  `campaign_choices`. Never all of them.
- `visual_style`: colors, font, the line under their name. A light and a night
  palette are ready.
- `paused`: stops everything, loses nothing.
- Comments MimikFlow writes under other people's posts and under theirs:
  `comment_instructions` (« Consignes pour tes commentaires » / "Instructions
  for your comments") in their words, `comment_settings` for how many and for
  whom.
- Offer and target belong to the campaign, not here.

App: page Posts, tabs « Mes posts » / "My posts", « Commentaires » /
"Comments", « Ma marque » / "My brand", « Résultats » / "Results".
