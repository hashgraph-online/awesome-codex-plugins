---
name: dropbridge-mcp
description: Securely verify and upload allowlisted local images, videos, covers, banners, screenshots, and release packages into live Chrome tabs over official Chrome DevTools Protocol (CDP) using DropBridge MCP by Neant TV. Use whenever an AI agent needs to upload local files into web portals, CMS editors, video studios, or app store dashboards without breaking workspace sandboxes or popping native OS file pickers.
---

# DropBridge MCP by Neant TV

Use **DropBridge MCP** (`dropbridge-mcp`, built by [Neant TV](https://neant.tv)) to verify local media specs and drop allowlisted files cleanly into live Chrome tabs over official CDP (`DOM.setFileInputFiles`, `Page.setInterceptFileChooserDialog`, and HTML5 `DataTransfer` drag-and-drop).

## Setup

1. Enable Chrome's official remote debugging checkbox at `chrome://inspect/#remote-debugging` (Chrome 144+, keeps signed-in sessions with zero restart) or launch Chromium with `--remote-debugging-port=9222`.
2. Add DropBridge to your MCP client config:
   ```json
   {
     "mcpServers": {
       "dropbridge": {
         "command": "npx",
         "args": ["-y", "github:GeoffreyKnobloch/dropbridge-mcp"],
         "env": {
           "DROPBRIDGE_ALLOWED_ROOTS": "/absolute/path/to/your/assets",
           "DROPBRIDGE_AUDIT_LOG": "/absolute/path/to/dropbridge-audit.jsonl"
         }
       }
     }
   }
   ```

## Recommended Workflow

1. **Check connectivity & open tabs:** Call `dropbridge_status`.
2. **Verify local asset dimensions & MIME:** Call `dropbridge_list_assets` or `dropbridge_verify_asset` with a `spec` guard (`exactWidth`, `exactHeight`, `aspectRatio`, `maxBytes`).
3. **Inspect upload targets (including open Shadow DOM):** Call `dropbridge_inspect_page` with `tabUrlMatch` or `targetId`.
4. **Drop cleanly:**
   - Standard/hidden `<input type="file">`: call `dropbridge_upload_input`.
   - Custom button opening a native OS file picker: call `dropbridge_click_and_upload` (intercepts `Page.fileChooserOpened` cleanly and resets interception in `finally`).
   - Pure JS dropzone (`ondrop`): call `dropbridge_drag_drop`.
5. **Save & visually verify:** Call `dropbridge_page_action` with `action: "click"` (Save/Publish) followed by `action: "screenshot"` or `action: "verify_images"`.

## Links

- **Repository:** https://github.com/GeoffreyKnobloch/dropbridge-mcp
- **Built by Neant TV:** https://neant.tv
