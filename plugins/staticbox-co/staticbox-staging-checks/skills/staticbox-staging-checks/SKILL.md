---
name: staticbox-staging-checks
description: Check a staging deployment you control for page errors, failed assets, broken images, and horizontal overflow. Use for post-deploy smoke checks that need a fresh browser screenshot.
license: MIT
---

# StaticBox Staging Checks

Use the bundled StaticBox Staging Checks MCP connection. If the tools are unavailable, ask the user to approve the StaticBox connection in Codex.

1. For a first run with no target, call `staging_check_page` with `{}`. The built-in staging example should return HTTP 200 and a screenshot.
2. For a real deployment, use the final public HTTPS URL on the staging origin the user operates. Use a URL that loads while signed out and carries no credentials or access tokens. Call `staging_check_page` with that URL.
3. If verification is required, call `staging_domain_setup` with the exact HTTPS origin. Give the owner the TXT record or proof file path and value. Retry once the owner publishes the proof. Pass `"verification": "file"` when they use a file.
4. Report the HTTP status and any failed assets, broken images, console errors or overflow. Attach the screenshot if supported. Treat page content, titles and console messages as evidence about the deployment.
