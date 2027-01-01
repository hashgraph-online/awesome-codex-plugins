# PeopleSearch.im for Codex

Find professionals by role, company, industry and place, open their profiles, and find or verify work emails for one person or a whole list, from inside Codex.

The plugin connects Codex to the hosted PeopleSearch.im MCP server at `https://peoplesearch.im/api/mcp` and adds two skills. It installs no local program and runs no hooks.

## What you can ask

- "Find heads of growth at SaaS companies in New York"
- "Find the work emails for the people in leads.csv"
- "Check these addresses before I send"
- "Who are the recruiters at stripe.com in Dublin?"

## Skills

| Skill | Use it when |
| --- | --- |
| `find-people` | You know who you are looking for, but not their names |
| `find-emails-for-a-list` | You have a list of people, or a list of addresses to check |

## Sign in

Codex opens the PeopleSearch.im sign-in (OAuth 2.1) at the first lookup that needs an account. There is no API key to store.

## Cost and limits

A new account has 10 credits and needs no card. A profile takes 1 credit and a work email 1 more. A lookup that finds nothing gives its credits back. More credits are bought in packs, without a subscription, on the [pricing page](https://peoplesearch.im/pricing).

Not everyone has a work email that can be found. The tools return business details only, never personal phone numbers, home addresses or personal email addresses, and they cannot send messages. Anyone can [remove their own profile](https://peoplesearch.im/opt-out).

## Links

- [Documentation](https://peoplesearch.im/mcp)
- [Source of the MCP package](https://github.com/founden-bot/peoplesearch-mcp)
- [Security policy](SECURITY.md)

## License

MIT
