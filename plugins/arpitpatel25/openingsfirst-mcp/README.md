# OpeningsFirst for Claude

OpeningsFirst turns Claude into your job search agent. It reads more than 150,000 companies' own career pages in the
United States and India all day, so Claude sees jobs the day they are posted, straight from the employer and often
before job boards. It also remembers your search: your résumé, the roles and places you want, what you applied to,
who you emailed and your interviews, so every chat picks up where the last one ended.

## What's inside
- **Connector**: the OpeningsFirst server (`https://openingsfirst.com/mcp`), signed in with your OpeningsFirst account.
- **20 skills**: finding jobs and today's best matches, setting up your search, tailoring and scoring your résumé,
  applying on the employer's site, cover notes, finding who to email and writing to them, follow-ups, interview prep,
  offers and salary talks, visa-sponsor searches, a weekly review and a daily run that keeps going on its own.
- **9 commands**: /jobs, /setup, /apply, /tailor, /email, /continue, /week, /daily-hunt, /routine.

## Install
- **claude.ai, Claude Desktop, Claude Duet**: Customize → Plugins → search "OpeningsFirst" in the directory, or add this
  repository (`arpitpatel25/openingsfirst-mcp`) as a plugin marketplace and install OpeningsFirst from it.
- **Claude Code**: `/plugin install openingsfirst --marketplace arpitpatel25/openingsfirst-mcp`

## Get started
1. Install the plugin, then sign in to OpeningsFirst when Claude asks (a free account works).
2. Say "set me up" and share your résumé, or ask "what new jobs fit me today?".
3. Ask Claude to keep going every day ("check for new jobs every morning and get the best ones ready").

Free to try with one full application (pick one of your 3 best matching jobs: a tailored résumé, the form prepared for you to check and submit, and the email to someone there); after that, a 3-month membership bought on openingsfirst.com: $29 every 3 months in the US and elsewhere, renewing until you cancel; ₹599 in India, paid once (nothing renews).

## Where your data goes
- **OpeningsFirst** (the connector): what you choose to save for your search (profile and résumé details, targets,
  saved answers, applications, contacts, emails you logged, interviews), kept until you delete it. Connector call logs
  are kept 30 days.
- **Employer career sites**: when you ask Claude to apply and it can use a browser, the skills fill the employer's own
  application form with your details and résumé.
- **Your own email**: when you ask Claude to email someone and you have a mail connector (for example Gmail) connected,
  the outreach and follow-up skills use it to draft or send that email.
Nothing else is sent anywhere by these skills.

## Privacy and support
- What we keep and why: https://openingsfirst.com/privacy . Your data is yours: download or delete it any time.
- OpeningsFirst never asks for or stores passwords, one-time codes, ID numbers or card details.
- Help: hello@openingsfirst.com · https://openingsfirst.com/how-it-works
