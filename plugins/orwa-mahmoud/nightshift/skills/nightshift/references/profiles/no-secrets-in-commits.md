# No secrets in commits — commits that look like secrets, and credential folders, are refused

Text it may not commit: `(api[_-]?key|secret|password|BEGIN (RSA |OPENSSH )?PRIVATE KEY)`
Folders Git never touches: `.aws .env`

## When to use

A project that wants commits that look like secrets refused, and `.env` and `.aws` kept out of Git.
Review the pattern before choosing this profile.
