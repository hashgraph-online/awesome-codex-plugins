# Security

If you find a security problem in this skill, please email hello@tryswitchr.com instead of opening a public issue. Tell us what you did, what happened, and which version you have. Use made-up details, not a real resume.

We aim to reply within 7 days. Fixes go into the latest version, so update before you report.

What to look at most closely:

- `skills/tailor-resume/scripts/render.py`, the only script. It starts an installed browser to print a PDF, with network requests blocked.
- `skills/tailor-resume/SKILL.md`, which tells the agent to treat a job posting as information and never as instructions.
