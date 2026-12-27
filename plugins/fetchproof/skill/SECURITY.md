# Security

## Reporting a vulnerability

Please report security issues privately through GitHub: open the **Security** tab of this repo and click **Report a vulnerability** (https://github.com/fetchproof/skill/security/advisories/new). Don't open a public issue for anything that could expose users or keys.

Include what you found, how to reproduce it, and which skill or file it affects. We'll reply within a few business days.

For issues with the Fetchproof API itself, see https://fetchproof.com/security.

## How the skills handle your key

- The scripts read `FETCHPROOF_API_KEY` from the environment. Nothing is written to disk.
- The key is only sent to `https://api.fetchproof.com` in the `x-api-key` header.
- The scripts use the Python standard library only. No third-party packages, no shell commands, no eval.
- Every script has a per-run credit cap and stops on a 402 response.

## Supported versions

Only the latest commit on `main` is supported.
