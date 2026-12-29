# Connecting a CMS site to JustRank

Sites on a supported CMS connect directly. No custom code is needed; do not build a receiver.

Open the guide for the platform, read it, and walk the user through its current steps. The guides
are public and are the source of truth for plugin names, permissions and panel fields, so do not
repeat those from memory.

| Platform | Guide |
|---|---|
| WordPress | https://justrank.it/docs/wordpress |
| Joomla | https://justrank.it/docs/joomla |
| Drupal | https://justrank.it/docs/drupal |
| PrestaShop | https://justrank.it/docs/prestashop |
| Shoper | https://justrank.it/docs/shoper |
| Shopify | https://justrank.it/docs/shopify |
| Webflow | https://justrank.it/docs/webflow |
| Wix | https://justrank.it/docs/wix |
| Framer | https://justrank.it/docs/framer |

## Before "Test and connect"

- The site is on `https` and reachable from the public internet (no maintenance mode, no basic auth).
- The account that creates the key or password may publish posts.
- A security plugin, firewall or CDN rule does not block the platform's API. If it does, the owner
  has to allow it in their panel.
- A blog (posts, not pages) exists and its posts are public.

## Who does what

The user creates keys and passwords in their CMS and types them into the JustRank panel
themselves. Never ask them to paste a password or token into the chat or into a file in the repo.

After a green **Test and connect** (PL: **Sprawdź i połącz**), press **Send a test article**
(PL: **Wyślij artykuł testowy**), check the result on the site, and record it in the report.

Platform not in the table and the site is not the user's own code: the custom endpoint
([rest-receiver-v1.md](rest-receiver-v1.md)) fits if something can receive an HTTPS request.
Otherwise say the platform is not supported.
