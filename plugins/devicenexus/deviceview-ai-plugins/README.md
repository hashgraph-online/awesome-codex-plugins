# DeviceView for AI assistants

DeviceView is remote support and unattended access from DeviceNexus. Without an account, ask whether DeviceView supports a device, OS version or Linux desktop (GNOME or KDE on Wayland, or X11), and how unattended access and consent prompts work. After you sign in with your DeviceNexus account, see a fleet overview, search your devices, read a device's status and recent sessions, open a live view of a device's screen in the conversation where the assistant can point things out with on-screen marks, and prepare changes such as running a script that you review and confirm before anything runs. Changes made through the connector appear in the console audit log, marked as AI connection activity. The connector sees only the organization you choose and only what your role and the connection's permissions allow, and fields reported by devices are treated as data. You can create an account on the sign-in page.

This repository is the DeviceView plugin from DeviceNexus, Inc.: skills plus the remote
MCP server at `https://api.deviceview.ai/mcp`. Sign-in is OAuth through your DeviceNexus account; nothing here
holds a credential.

## Install

- **Claude Code:** `claude plugin marketplace add devicenexus/deviceview-ai-plugins` then `claude plugin install deviceview@deviceview-plugins`
- **Codex:** `codex plugin marketplace add devicenexus/deviceview-ai-plugins` then `codex plugin add deviceview@deviceview-plugins`
- **Gemini CLI:** `gemini extensions install https://github.com/devicenexus/deviceview-ai-plugins`
- **Cursor:** install DeviceView from the Cursor Marketplace, or add this repository as a local plugin.
- **Any MCP client:** add the remote server `https://api.deviceview.ai/mcp` (streamable HTTP, OAuth).

## Links

- Website: https://deviceview.ai
- Support: https://deviceview.ai/contact (support@deviceview.ai)
- Privacy policy: https://devicenexus.ai/privacy-policy
- Terms of service: https://deviceview.ai/terms-of-service

This repository is generated from the DeviceView source; changes made here directly are overwritten.
