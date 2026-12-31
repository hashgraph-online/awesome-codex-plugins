# StaticBox Staging Checks skill

Look at a preview deployment in a live Chrome, then have your agent check it for failed assets, broken images, console errors and horizontal overflow, with a screenshot.

## Open your preview, nothing to install

1. Go to the [StaticBox staging page](https://staticbox.co/staging?ref=awesome_skills_preview) and enter your preview's public HTTPS address.
2. Press **Check my preview**. Your browser starts and asks for proof that the site is yours.
3. Press **Open it in this browser now**. Your preview opens, and you can click through it.

This takes no ownership proof, email or card. The browser runs for five minutes. Add your email in it to keep it free for seven days. After that, it's $5 per month.

## Install the skill

### Claude Code

```sh
git clone https://github.com/staticbox-co/staticbox-staging-checks
mkdir -p ~/.claude/skills
cp -r staticbox-staging-checks/skills/staticbox-staging-checks ~/.claude/skills/
claude mcp add --transport http --scope user staticbox-staging https://staticbox.co/staging/mcp
claude mcp login staticbox-staging
```

### Codex

```sh
codex plugin marketplace add staticbox-co/staticbox-staging-checks
codex plugin add staticbox-staging-checks@staticbox-staging
codex mcp login staticbox-staging
```

The last command opens your browser. Press **Start a trial and connect**, or sign in if you already have a StaticBox account. Then start a new Codex session.

### GitHub Copilot CLI

```sh
copilot plugin marketplace add staticbox-co/staticbox-staging-checks
copilot plugin install staticbox-staging-checks@staticbox-staging
```

## Run a check

Start a new session and ask:

> Run the StaticBox staging example and tell me the HTTP status and any browser errors.

The example returns HTTP 200 and no browser errors. To keep the screenshot, ask your agent to save it as a JPEG file.

## Check your own preview

Give your agent the preview's public HTTPS address, for example:

> Check my preview at https://YOUR-PREVIEW-ADDRESS and tell me what is broken.

The first check asks for proof that you control the site. Your agent gives you the exact text to publish.

1. Pick an address that stays the same between deploys, such as your branch address. The proof belongs to one address, so an address that changes on every deploy needs new proof each time.
2. On a `vercel.app`, `netlify.app` or `pages.dev` address, use the text file. On your own domain, you can use the file or a DNS TXT record. In many frameworks, a file saved as `public/static/staticbox-staging-verification.txt` is served at the right path.
3. Deploy, then open the file's address in your browser. When it shows the proof text, tell your agent "The file is live. Retry."

The page has to load while signed out. New Vercel projects ask visitors to log in to see previews, and other hosts can too. Turn that off for this preview, or use a public staging address.
