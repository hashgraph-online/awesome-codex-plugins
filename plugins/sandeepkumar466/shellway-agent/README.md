# getshellway plugin for AI agents

Let Claude, Codex, Cursor, Grok Build, GitHub Copilot, Gemini CLI or Cline work on **your own computers
and servers** through [getshellway](https://getshellway.com): run commands, read and edit files, search,
and follow long jobs. You do not open any ports.

The plugin adds the getshellway MCP server (`https://mcp.getshellway.com/mcp`, OAuth sign-in) and skills that teach the agent to
use it safely.

Some screens and commands still use the short name `shellway`. It is the same service.

## Install

**Claude Code**
```
/plugin marketplace add sandeepkumar466/shellway-agent
/plugin install shellway@shellway
```

**Gemini CLI**
```
gemini extensions install https://github.com/sandeepkumar466/shellway-agent
```

**Cursor**: add this to `~/.cursor/mcp.json`:
```json
{ "mcpServers": { "getshellway": { "url": "https://mcp.getshellway.com/mcp" } } }
```

**Cline**: see [llms-install.md](llms-install.md).

**Any other MCP client**: add a remote (streamable HTTP) MCP server with the URL `https://mcp.getshellway.com/mcp`.

Then sign in at https://mcp.getshellway.com/dashboard and follow the steps shown there on the computer
you want to use (Windows, macOS or Linux).

## Try

- "Find the biggest files in my Downloads folder"
- "Check why the nginx service on my server is failing"
- "Is there enough free space on all my computers?"

## What it can do on your computer

Your assistant acts on the computers you connect, as your own user account. Depending on your plan
and the settings on each computer, it can:

- **Read:** list folders, read files, search by name or by text, and list running programs.
- **Change files:** create, edit, overwrite, move and rename files. Through commands it can also
  delete them.
- **Run commands:** any shell command your account can run, including installing software,
  restarting services, sending data over the network, and stopping programs. Long jobs can keep running in the background.
- **Download and open:** save a file from a web address, and open files or links on the computer.
- **Control the desktop and a browser:** take screenshots, click and type, only on a computer where
  you turned this on. If you add the browser extension, this can include the sites you are signed in to.
- **Run jobs later:** schedule steps, and work with Tally on computers that have it, where these
  tools are available on your account.

You can set read-only mode, allowed folders and blocked commands on each computer, and remove a
computer from your dashboard at any time.

## Where your data goes

The plugin has no scripts, hooks or bundled programs. It contains text instructions and the address
of one server, `https://mcp.getshellway.com/mcp`. Requests and results pass through that server over an
encrypted connection. It is not end-to-end encrypted: the server handles each request in memory to
deliver it. The [privacy policy](https://getshellway.com/privacy/) explains what is kept and for how long.

## Links

- Website: https://getshellway.com
- Privacy: https://getshellway.com/privacy/
- Terms: https://getshellway.com/terms/
- Support: support@getshellway.com

getshellway is operated by Sandeep Kumar Saini and Vijendra Saini. The files in this plugin use the MIT license.
