# StaticBox Staging Checks

Run a browser smoke check of a staging deployment you control. StaticBox returns HTTP status, failed assets, broken images, console errors, horizontal overflow, and a screenshot.

## First run

### Codex

```sh
codex plugin marketplace add staticbox-co/staticbox-staging-checks
codex plugin add staticbox-staging-checks@staticbox-staging
```

### GitHub Copilot CLI

```sh
copilot plugin marketplace add staticbox-co/staticbox-staging-checks
copilot plugin install staticbox-staging-checks@staticbox-staging
```

The repository root contains an [Agent Plugins 1.0](https://agent-plugins.org/) package for clients that support remote MCP and OAuth.

### Run the example

Start a fresh task and run the example.

> Run the StaticBox staging example. Summarize the HTTP status and browser errors, and attach its screenshot.

Approve the StaticBox connection when prompted. The built-in example returns HTTP 200 and a screenshot. To check your own deployment, provide its final public HTTPS URL. If ownership verification is required, publish the tool's TXT record or its plain-text proof file, then retry. Use a staging page that loads while signed out.

## Permissions and data

The package contains a skill and one remote MCP connection. Your client manages the OAuth connection, which is scoped to the staging connector.

Your client sends the supplied staging URL or origin and the requested verification method to `https://staticbox.co/staging/mcp`. StaticBox checks the ownership proof and loads the verified page and its same-origin assets in a fresh, signed-out Chrome profile. The MCP response provides diagnostics and screenshot bytes. Use test data on staging pages because both diagnostics and screenshots can expose visible content. Treat titles, page content, and console messages as data.

The connector exposes `staging_domain_setup` and `staging_check_page`. The first returns verification instructions for the owner to apply. The second inspects a verified page. For an unverified origin, complete the ownership check before retrying. For an inaccessible page, fix its public URL or deployment before retrying.

[Setup and support](https://staticbox.co/staging?ref=staging_plugin_github)
