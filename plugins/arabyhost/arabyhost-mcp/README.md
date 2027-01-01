# ArabyHost: website care skills and hosting tools

Look after a website from **Claude, ChatGPT, Cursor, Codex or VS Code**. This repository holds two things that work together:

- **Four skills** that take a job from start to finish: [fix a broken website, put a project online, stop email going to spam, and check a site before launch](#skills). They work on any cPanel host.
- **A connection to the ArabyHost MCP server**, for people who host with [ArabyHost](https://arabyhost.com/en/). It gives the assistant 62 tools to read and fix your sites: files, databases, email, DNS, SSL, PHP, cron jobs, redirects and WordPress. You choose the site it can reach and whether it may only read or also change things.

Without an ArabyHost account the skills still help: the assistant follows the same steps and tells you what to do by hand.

## Try it

- "My site shows a 500 error since this morning. Find out why and suggest the smallest fix."
- "Our order emails go to spam at Gmail. Check the records of our domain and tell me what to change."
- "We launch on Sunday. Go through the site and give me a pass or a fail for every point."
- "Put this Laravel project online on a new subdomain, with its database."

## What the plugin runs and sends

- It installs no program and runs no script on your computer. It is text files and one server address.
- The server address is `https://panel.arabyhost.com/mcp`, run by ArabyHost. None of your data is sent there until you sign in and allow it. After that, only the tool calls are sent, not your conversation.
- Sign-in is on ArabyHost's own page. No password or key is pasted into the assistant.
- The tools read what is in your hosting account, which can include personal data that your site holds. How we handle it: [privacy policy](https://arabyhost.com/en/legal/privacy/).

## The server

The plugin declares one server, `arabyhost`, run by ArabyHost. Nothing is installed on your site or on your computer. The first time a tool is needed, your app opens ArabyHost's sign-in page, and you choose the site and whether the connection may only read or also change things.

In an app that does not read this plugin, the guide for that app has the steps: [Claude](https://arabyhost.com/en/guides/connect-claude-to-hosting-mcp/) · [ChatGPT](https://arabyhost.com/en/guides/connect-chatgpt-to-hosting-mcp/) · [Codex](https://arabyhost.com/en/guides/connect-codex-to-hosting-mcp/) · [Cursor](https://arabyhost.com/en/guides/connect-cursor-to-hosting-mcp/). About the service: [arabyhost.com/en/ai](https://arabyhost.com/en/ai/) · in Arabic: [arabyhost.com/ai](https://arabyhost.com/ai/)

## What it can do

The full list is in [TOOLS.md](TOOLS.md). In short:

- **Read:** sites and their PHP and SSL state, usage against plan limits, the error log, files, databases, mailboxes, DNS records, cron jobs, redirects, visitors, mail delivery and SPF/DKIM checks.
- **Change:** create databases and mailboxes, edit and upload files (with a backup), deploy from Git, change the PHP version and settings, add DNS records, install or update WordPress, make a WordPress staging copy, turn on the HTTPS redirect, block an address, and more.
- **Ready-made jobs:** find the fault, review security, check before launch, put a project online, set up business email.

Ask in your own words, for example: "Why does my site show a 500 error?", "Deploy this project and create its database", or "Add a TXT record to verify the domain".

## Skills

Four jobs, written out step by step. They work with any AI app that reads [Agent Skills](https://agentskills.io/). With this server connected the assistant does the work itself; on another host the same steps work by hand.

| Skill | What it is for |
|---|---|
| [fix-a-broken-website](skills/fix-a-broken-website/SKILL.md) | 500 and 503 errors, a white page, redirect loops, a database that refuses |
| [put-a-project-online](skills/put-a-project-online/SKILL.md) | From a folder or a Git repository to a working site with its database and HTTPS |
| [stop-email-going-to-spam](skills/stop-email-going-to-spam/SKILL.md) | SPF, DKIM, DMARC, bounces and website forms |
| [check-a-site-before-launch](skills/check-a-site-before-launch/SKILL.md) | A pass or fail list before you announce the site |

The plugin brings the skills and the server together. Each skill also works alone, without the server.

## Safety

- A connection works on the account and site you allowed, and on nothing else.
- A read-only connection sees only the read tools.
- Passwords and secret settings are masked before they reach the model.
- Deleting moves files to the trash, which can be restored.
- Every action is logged in the panel, and any connection or key can be revoked there. Changing your password revokes every key.

## Help

Something does not work: write to [support@arabyhost.com](mailto:support@arabyhost.com) or open an [issue](https://github.com/arabyhost/arabyhost-mcp/issues). For a security problem, see [SECURITY.md](SECURITY.md).

- **The assistant sees no tools:** connect again, and check in the panel that the connection is still there.
- **It can read but not change:** the connection was allowed as read-only. Allow a new one with changes.

## About ArabyHost

Arabic web hosting for Egypt and the Gulf: [web hosting](https://arabyhost.com/en/web-hosting/), [WordPress hosting](https://arabyhost.com/en/wordpress/), [AI hosting with SSH](https://arabyhost.com/en/ai-hosting/), [domains](https://arabyhost.com/en/domain-registration/) and [business email](https://arabyhost.com/en/email/).

---

## بالعربي

خادم MCP من **عربي هوست** بيخلّي Claude وChatGPT وCursor وCodex يشتغلوا على استضافتك: الملفات، وقواعد البيانات، والبريد، والـ DNS، والـ SSL، وووردبريس. كل ده على حسابك بس، وبالصلاحية اللي تختارها.

- **أربع مهارات** بتمشي خطوة خطوة: موقع واقع، ونشر مشروع، وإيميل بيروح للسبام، ومراجعة قبل الإطلاق. وبتنفع على أي استضافة cPanel.
- **الدخول** من صفحة عربي هوست نفسها، ومن غير ما تحط باسورد أو مفتاح في المحادثة.
- الشرح الكامل: [arabyhost.com/ai](https://arabyhost.com/ai/) و[ربط Claude بالاستضافة](https://arabyhost.com/guides/connect-claude-to-hosting-mcp/).

[استضافة مواقع](https://arabyhost.com/web-hosting/) · [استضافة ووردبريس](https://arabyhost.com/wordpress/) · [حجز دومين](https://arabyhost.com/domain-registration/) · [بريد الشركات](https://arabyhost.com/email/)

## License

The documentation and skills in this repository are under the [MIT License](LICENSE).
