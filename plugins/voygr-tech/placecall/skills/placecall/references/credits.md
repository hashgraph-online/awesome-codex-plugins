# PlaceCall: Credits & top-ups

Part of the PlaceCall skill ([`SKILL.md`](../SKILL.md)). Read it for what calls and suggestions cost, and what to do on a `402`.

```sh
curl -s -H "X-API-Key: $PLACECALL_API_KEY" https://api.voygr.tech/v1/usage
# {"remaining":...,"quota_limit":...,"current_usage":...,"tier":...}
```
A call costs 10 credits when it obtains something (an answer, a refusal or
a booking), otherwise nothing; voicemails, unanswered lines and busy signals
obtain nothing. It holds 10 credits while it runs and releases the rest when
it ends. A cancel is free within 30 seconds of the callee answering and
charged from 30 seconds on. Concurrent holds can make `POST /calls` return `402` even when your balance
covers a single charge: keep headroom per concurrent call. Place suggestions draw on the same
balance: 5 credits per answered `POST /v1/places/suggest`, nothing for a
refusal (see [Suggest errors](suggest.md#suggest-errors)).
Current rates are at <https://api.voygr.tech/checkout>.

Free credits have two limits of their own:

- Free calls have their own count, stated in your welcome email.
- With an API key, a new account can spend up to 2,500 of its free credits, on
  anything except calls. `GET /v1/usage` shows what is left in
  `free_api_credits_left`; `null` means the account has no such limit.

Any purchase of credits lifts the API-key limit. Credits you buy pay for calls
and place suggestions alike, so they also pay for calls past the free ones.

Top-ups are self-serve: <https://api.voygr.tech/checkout?src=claude-plugin>
(Stripe-hosted payment; credit packs listed at `GET /checkout/packs`).

## When credits run out

A `402` from a billed request (`POST /calls` or `POST /v1/places/suggest`)
means the request was refused over credits. Nothing was dialed or searched,
and nothing was charged. `detail` says which of three refusals it is:

| In `detail` | Comes from | What it means | What clears it |
| --- | --- | --- | --- |
| `error: "quota_exceeded"` | both | The balance cannot cover the credits this request must hold. | Holds that come back from calls in flight, or a top-up. |
| `error_code: "FREE_CALLS_USED"` | `POST /calls` | The account has used its free calls. | Only buying credits. |
| `error_code: "FREE_API_CREDITS_USED"` | `POST /v1/places/suggest` | This request needs more free credits than an API key can still spend on this account. | Only buying credits. |

The last two can come while the balance still shows credits. The first body
looks like this:

```json
{"detail": {"error": "quota_exceeded", "needed_credits": N, "checkout_url": "/checkout/buy"}}
```

- `needed_credits`: the credits this request needed to hold.
  `FREE_API_CREDITS_USED` carries it too, beside `free_api_credits_left`.
  `FREE_CALLS_USED` does not.
- `checkout_url`: relative to `https://api.voygr.tech`. It is the API behind
  the checkout page (a `POST` that needs the key and a chosen pack), not a
  page to open. Send the user to the page below instead.
- Some responses still carry only `{"detail": {"error": "insufficient credits"}}`.
  Same meaning, same handling: branch on the `402` status, not on the text.
  That body has no `needed_credits`: for a call, use `call_credit_hold` from
  `GET /v1/usage` instead; for anything else, retry at most once (step 1).

What to do, every time:

1. **Stop. Do not retry blindly.** That covers the same request, a different
   number and the next call of a batch. One exception, for `quota_exceeded`
   only: holds on calls still in flight come back as they settle (in full on
   a free outcome), which can clear the `402` without a top-up. Wait for
   them, check `GET /v1/usage`, and retry once only if at least
   `needed_credits` is available. Otherwise every retry gets the same `402`
   until someone pays: go to step 2.
2. Tell the user, in plain words, which one it is: they are out of PlaceCall
   credits, their free calls are used, or the free credits an API key can
   spend are used. Say how many credits the request needed if the body
   carries `needed_credits`. They can buy credits at
   <https://api.voygr.tech/checkout?src=claude-plugin>: press **Use an API key
   instead**, paste the key, press **Continue**, then **Buy credits**, pick a
   pack and pay on Stripe. The credits then go to the account that key belongs
   to. A key saved by the [email-code sign-up](sign-up.md) is in
   `~/.codex/placecall.env`: tell the user the path, don't print the key.
   Buying credits is the user's decision; do not start a purchase for them.
3. Resume only after they say they topped up. Check `GET /v1/usage` (or
   `credits_available` on `GET /users/me`) first; if it still cannot cover
   the request, say so instead of retrying. After a purchase
   `free_api_credits_left` reads `null`.
