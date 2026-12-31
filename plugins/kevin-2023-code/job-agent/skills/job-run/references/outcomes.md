# Where each role ends

Every role a run looks at ends as applied, ready for the candidate to send, waiting for their approval, or could-not-apply. Connected, `get_shortlist`'s `how_to_work` wins over this table.

Most open points don't stop a role: the likeliest answer worked out from the records, and a line in the summary, is enough. These are the cases that end as could-not-apply:

| What happened | Kind | Note after the kind |
| --- | --- | --- |
| An account, a password, a verification code or a QR scan is needed | `sign_in` | the site |
| A required question nobody has answered, for a candidate who chose to be asked, and they aren't there or didn't answer; or one whose true answer you know rules them out | `required_question` | the question |
| The form requires what only they can give: an ID number, or health information with no option for not answering | `required_question` | the question |
| The form requires references or a photo they haven't given | `required_question` | "needs <n> references", "needs a photo" |
| Not a reasonable fit, or below their minimum match | `not_a_fit` | the one reason that decided |
| The posting is closed, or gone from the employer's site | `closed` | how you know |
| The description can't be read anywhere | `other` | "description unavailable: paste it or send the employer's link" |
| The link opens another role | `other` | "the link opens <what it opens>" |
| The résumé can't be uploaded from this browser | `other` | "needs the résumé uploaded" |
| The site refused the submission | `other` | the page's words |
| Submit gave no confirmation | `other` | "submitted, no confirmation shown" |
| `apply_by: me`, everything prepared | `other` | "ready for you to send" |
| It went in before, through any listing or channel | `already_applied`; without that kind, `other` | "Already applied", and when |

How long each kind is left out of a search is in step 3 of the skill. `sign_in` and `other` stay out until they are put back, `other` one role at a time.

**The note** is one line in the candidate's language that they can act on without opening anything: what is missing and what it unblocks. A figure or a name they gave you isn't needed in it.

**In the summary**, group by what unblocks them, one line per site to sign in to and per missing fact, with how many roles it holds up: "Your notice period: 4 roles."
