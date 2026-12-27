# Reading an author's posts on a platform

Read before opening any profile URL. The access levels, the target gate and the login rules are in `SKILL.md`, Phase 1, and hold here unchanged.

## Where the posts are

The archive is usually not the profile page. A profile URL shows a bio and a sample; the authored posts live behind a separate path or tab — LinkedIn keeps them at `/in/<handle>/recent-activity/all/`, X and Mastodon separate posts from replies, most platforms mix reshares into the default view. Navigate to whatever that platform calls the user's own posts, take the URL from the user when they know it, and prefer the filter that excludes reshares over sorting them out afterwards.

## Bridge preflight

Bridge preflight: list tabs — a lone `about:blank` means the bridge is not attached, so offer to fix it or continue without this source, never degrade silently; no extension installed at all → the install is <https://chromewebstore.google.com/detail/playwright-extension/mmlmfjhmonkocbjadbfplnigmagldckm> (Chrome or Edge), and public profiles can be read meanwhile without it; a lone `connect.html` is the bridge's own relay page and means it *is* attached. Never touch that tab; open ONE working tab and reuse it; warn the user the browser is busy.
