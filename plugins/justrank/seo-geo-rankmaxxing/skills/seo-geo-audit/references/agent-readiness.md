# Agent readiness

Can an AI agent read the site and complete a task on it?

- **Accessibility tree**: `header`, `nav`, `main`, `footer` landmarks; every link and button has a
  name (`unnamed_links`, `unnamed_buttons`); every form field has a label (`unlabelled_fields`).
- **Actions**: real `a` and `button` elements, not clickable `div`s. The main task (buy, book,
  contact) has a stable URL and works without hover only menus or popups that trap the flow.
- **Forms**: labels, input types and `autocomplete` values; errors written as text.
- **Markdown version**: `fetch.py --accept text/markdown` returns `content-type: text/markdown`, or
  the page declares `markdown_alternate`. Nice to have, P3.
- **Firewall treatment**: see `ai-crawlers.md`. CAPTCHAs on read only pages stop agents.
- **Content signals**: see `ai-crawlers.md`.

The script check is static. A browser gives a better view of the accessibility tree; say which you used.
