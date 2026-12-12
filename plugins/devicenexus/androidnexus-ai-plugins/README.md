# AndroidNexus for AI assistants

AndroidNexus is an Android Enterprise EMM for dedicated devices such as kiosks, point of sale, digital signage, rugged handhelds and robot tablets, built on Google's Android Management API. Without an account, ask whether AndroidNexus fits your fleet, whether a device, Android version or management mode is supported, and how features such as kiosk mode and zero-touch enrollment work. After you sign in with your DeviceNexus account, see a fleet overview, search your devices, read a device's status, policy and compliance, and prepare device actions such as lock, reboot or lost mode that you review and confirm before anything changes. Changes made through the connector appear in the console audit log, marked as AI connection activity. Remote view and control of a device is built in through the DeviceView integration when your organization also has DeviceView. The connector sees only the organization you choose and only what your role and the connection's permissions allow, and fields reported by devices are treated as data. You can create an account on the sign-in page.

This repository is the AndroidNexus plugin from DeviceNexus, Inc.: skills plus the remote
MCP server at `https://api.androidnexus.ai/mcp`. Sign-in is OAuth through your DeviceNexus account; nothing here
holds a credential.

## Install

- **Claude Code:** `claude plugin marketplace add devicenexus/androidnexus-ai-plugins` then `claude plugin install androidnexus@androidnexus-plugins`
- **Codex:** `codex plugin marketplace add devicenexus/androidnexus-ai-plugins` then `codex plugin add androidnexus@androidnexus-plugins`
- **Gemini CLI:** `gemini extensions install https://github.com/devicenexus/androidnexus-ai-plugins`
- **Cursor:** install AndroidNexus from the Cursor Marketplace, or add this repository as a local plugin.
- **Any MCP client:** add the remote server `https://api.androidnexus.ai/mcp` (streamable HTTP, OAuth).

## Links

- Website: https://androidnexus.ai
- Support: https://androidnexus.ai/support (support@androidnexus.ai)
- Privacy policy: https://devicenexus.ai/privacy-policy
- Terms of service: https://androidnexus.ai/terms-of-service

This repository is generated from the AndroidNexus source; changes made here directly are overwritten.
