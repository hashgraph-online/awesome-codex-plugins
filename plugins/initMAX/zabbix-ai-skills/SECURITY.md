# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in Zabbix AI Skills, please report it responsibly.

**Do not open a public GitHub issue for security vulnerabilities.**

Instead, contact us directly:

- **Email:** [info@initmax.com](mailto:info@initmax.com)
- **Subject:** `[SECURITY] Zabbix AI Skills - <brief description>`

We will acknowledge your report within 48 hours and work with you on a fix.

## Security Considerations

### Skills Execute API Calls

Skills are instruction sets that tell an AI assistant which Zabbix API calls to make. The actual security boundary is the [Zabbix MCP Server](https://github.com/initMAX/zabbix-mcp-server) and the Zabbix API permissions of the configured token.

- Skills themselves don't store credentials or make direct API calls
- All operations go through the MCP server, which enforces `read_only` mode and rate limiting
- Use the principle of least privilege when configuring Zabbix API tokens

### Write Operations

Several skills perform write operations (creating hosts, maintenance windows, importing templates). Ensure:

- Your Zabbix API token has only the permissions you actually need
- Use `read_only = true` on the MCP server for environments where writes are not needed
- Review skill actions before confirming write operations

### Custom Skills

When creating or accepting custom skills from third parties:

- Review the skill's steps to understand which API methods it calls
- Be cautious with skills that use `zabbix_raw_api_call` - this bypasses typed parameter validation
- Don't use skills from untrusted sources without reviewing them first

## Supported Versions

| Version | Supported |
|---|---|
| latest (main) | Yes |
