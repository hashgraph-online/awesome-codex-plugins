# Awesome lists: one line, one pull request, from the user's own GitHub

Version 2026-12-21. For HypeDesk's awesome-lists collection, with its own tools (`search_awesome_lists`,
`get_awesome_list`) and its own daily counts: curated lists on GitHub ("awesome-…" and similar) that add
products, tools and libraries when someone opens a pull request (a few take an issue form instead). A
merged entry stays in a README that developers, search engines and AI assistants read for years. Every
record was checked by HypeDesk: the list still merges outside contributors' PRs, and the record holds
everything needed to write the entry and open the PR without reading the repo again.

## Choose the lists that take the product

- **What the product is decides most:** `search_awesome_lists` with `accepts`. `open_source` lists want a
  public repo; closed-source SaaS fits only lists that accept `freemium` or `paid`. Add the product's
  `niches` and `stacks` (python, react, mcp, self-hosted…).
- **Activity and queue:** `outside_merges_90d`, `acceptance_rate` and `backlog_months` in the summary say
  how likely and how soon a PR merges. A list with a long queue or a low acceptance rate can still be
  worth it; tell the user it may take months.
- **Open the record** (`get_awesome_list`) only for lists you'll submit to. Read `product_gates` first:
  a public repo, a star or age floor, or something asked outside the list (`outside_requirements`, such
  as a listing on another site linked from the product's README). If the product doesn't clear a gate,
  skip the list and say why.

## Write the entry

Everything is in `how_to_submit`:

- `pr_repo` (or `target_repo`, when PRs go to a separate data repo) and `target_file` (a pattern such as
  `data/sections/{section}/{category}.yaml` means one file per section).
- Pick **one** section from `sections` (each has its full `path` and `anchor`); the best fit for what the
  product does, never several.
- Write the line exactly in `entry_format`, like `entry_example`: the same link style, separator,
  punctuation and capitalisation; markers from `markers` only when they're true for the product.
- `description_rules`: length, case, the ending, words to avoid. Plain and factual: what it does, for
  whom. No "best", "revolutionary", emoji the list doesn't use, or claims the user can't back.
- `ordering`: `alphabetical` means the line goes where its name sorts in that section;
  `end_of_section` means after the last entry; `any` means where it fits best.

## Open the pull request (route `pull_request`)

From the user's own GitHub account, with the GitHub access they already have (if you aren't signed in to it,
ask them to sign in once):

1. Show the user the exact line, the section, the PR title and the PR body, and wait for their yes.
2. Fork the list's repo (`pr_repo`) to the user's account and work on a copy of that fork, in a new branch
   named after the product (`add-<product>`).
3. Edit `target_file`: insert the one line in the right section and position. Change nothing else; keep
   the file's line endings and the list's formatting. Use the list's own checks if its contributing
   guide names them (`ci_checks` lists what checks each PR, such as a format or link checker).
4. Commit with a plain message (`Add <Product>`); when `signoff_required` is true, add a
   "Signed-off-by" line with the name and email the user commits with.
5. Open the pull request from that branch to the list's repo, with the title in `pr_title_format` (or
   `Add <Product>`) and a short body: what the product does, why it fits the section, and every item of
   `pr_checklist` ticked only when it's true. Disclose that the user made the product when they did; many lists ask for it.
6. Track it: `add_tracking` with `place_kind: "list"`, `place_ref` the list's repo, status `submitted`,
   and `details.pr_url` set to the PR.

Route `issue`: open the list's issue template (`issue_template_url`) with the same facts, from the
user's account. Route `form`: fill the form at `submit_url` like any platform's form.

## After the PR

- Reviewers ask for changes: make exactly those changes on the same branch, reply briefly, and update
  `details.review_state`. Never argue, never open a second PR for the same product.
- Merged: status `live`, `details.merged_on`. Closed without merging: status `rejected`, with the
  maintainer's reason in the notes. Share the outcome with `give_feedback` when the user agrees.
- No answer after the list's usual wait (`median_merge_days`, and longer with a long queue): one short,
  polite comment after about a month, then leave it.

## Rules

- **One PR per list per product.** Never several products in one PR, never a second PR while one is open.
- **True claims only:** the description, the markers and every ticked checklist item must be true.
- **Never a test PR,** and never a PR the user hasn't approved. PRs are public and permanent, and they
  come from the user's account.
- **Lists that need a human submitter stay with the user.** Some ask the submitter to attest that a person,
  not an AI, made the submission (awesome-selfhosted's template does), and some forbid self-promotion.
  `how_to_submit.submitter` says so: prepare the line and the PR text, and let the user open it themselves.
- Respect the list's rules over this guide when they differ, and never touch other entries.
