# Privacy and responsible use

## Data path

- The public package contains instructions and connection metadata; it does not contain the proprietary rewriting engine or service credentials.
- An explicit rewrite or scan sends the supplied text to the hosted Humanizer PRO service at `https://texthumanizer.pro/mcp`.
- Rewriting is powered by Rephrasy's AI rewriting model (rephrasy.ai), called through Humanizer PRO's API. Text requested for rewriting is sent to Humanizer PRO and processed by Rephrasy.
- Authentication uses the user's Humanizer PRO account through OAuth.
- Rewrite requests may save original and rewritten text to the authenticated user's account history.
- The hosted service may use subprocessors to perform rewriting or naturalness analysis. Refer users to `https://texthumanizer.pro/privacy` for the current policy and `hello@khadinakbar.com` for data requests.

Do not state that submitted text is never stored unless the live policy and observed service behavior support that claim.

## Responsible use

Use Humanizer PRO for text the user owns or has permission to edit. Preserve citations and factual meaning. Remind users that they remain responsible for academic, workplace, client, publisher, and platform rules.

Naturalness and detector scores are probabilistic signals. Never guarantee a detector result, authorship judgment, grade, publication outcome, or policy compliance.
