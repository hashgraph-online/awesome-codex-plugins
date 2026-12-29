# Security

## Reporting a problem

Please do not open a public issue for a security problem. Email support@neougc.com, or use
GitHub's private vulnerability reporting if the Security tab of this repository offers it. Include
what you found, the steps to reproduce it, and which version you used.

We aim to acknowledge a report within three working days.

## If an API key was exposed

Revoke it right away in neougc.com: Settings, Security & Data, API keys. Revoking takes effect at
once. Then create a new key and put it in `.env`.

## What belongs where

- The key goes in `.env` only. Never paste it into an issue, a pull request or a chat.
- Skill files must not contain keys, tokens, machine paths or personal data.
