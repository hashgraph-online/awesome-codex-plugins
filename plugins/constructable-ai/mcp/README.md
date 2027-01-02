# Constructable MCP server

[Constructable](https://constructable.ai) is construction management software for commercial general contractors. Its MCP server lets an assistant read and update a contractor's project records, such as RFIs, submittals, drawings, specs, and daily logs, as the signed-in user.

The server is hosted and remote. There is nothing to install or run locally. It is served over streamable HTTP at:

```
https://api.constructable.ai/mcp
```

It is listed in the official MCP Registry as `ai.constructable/constructable`. Using it requires a Constructable account.

## Authentication

The server uses OAuth 2.1 with PKCE and dynamic client registration. The only scope is `mcp`. Your MCP client opens a Constructable sign-in page; sign in, then select **Confirm** on **Connect MCP client**.

The connection runs as the signed-in user, with that user's permissions. It cannot widen access beyond the user's organization, project, and record permissions.

## Tools

- `list_organizations` lists the organizations the user can use with MCP, and whether the connection is read-only or write-capable. Call it first.
- `search_constructable_schema` searches the Constructable GraphQL schema, so the assistant doesn't guess field names.
- `query_graphql` runs a read-only GraphQL query as the user.
- `get_project_photos` returns a project's photos as images, filtered by photo, album, daily log, or capture date.
- `mutate_graphql` runs a GraphQL mutation as the user. It only appears when the user's role allows MCP writes.
- `execute_constructable_script` runs a JavaScript function for multi-step reads, and writes when allowed.

Write tools change real project records. Keep them behind your client's approval prompt.

## Use in VS Code / GitHub Copilot

Add this to `.vscode/mcp.json` in your workspace, or to your user configuration (run **MCP: Open User Configuration**):

```json
{
  "servers": {
    "constructable": {
      "type": "http",
      "url": "https://api.constructable.ai/mcp"
    }
  }
}
```

You can also run **MCP: Add Server**, choose HTTP, and enter `https://api.constructable.ai/mcp`.

## Use in Claude

1. Open **Customize** → **Connectors**.
2. Select **+** → **Add Custom Connector**.
3. Name it `Constructable` and enter `https://api.constructable.ai/mcp`.
4. Select **Add**, then sign in and select **Confirm**.

In Claude Code:

```bash
claude mcp add --transport http constructable https://api.constructable.ai/mcp
```

## Use in ChatGPT

Install Constructable from the ChatGPT app directory, select **Connect**, then sign in and select **Confirm**.

## Other clients

In Cursor and other clients that support remote HTTP servers, add a server named `constructable` with the URL `https://api.constructable.ai/mcp`. This repository's `.mcp.json` has the same entry.

## Example prompts

- "Which RFIs are overdue?"
- "Summarize last week's daily logs."
- "Which submittals are waiting on the architect?"
- "Find the spec section for curtain wall."

## Links

- Docs: https://constructable.ai/api-docs/mcp
- Support: support@constructable.ai
- Security: see [SECURITY.md](SECURITY.md)

## License

The files in this repository are under the [MIT License](LICENSE). Constructable itself, including the hosted MCP server, is a commercial service covered by its [terms of service](https://constructable.ai/terms-of-service).
