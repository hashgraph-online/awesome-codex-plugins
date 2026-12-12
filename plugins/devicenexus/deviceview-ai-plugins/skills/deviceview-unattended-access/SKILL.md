---
name: deviceview-unattended-access
description: Set up DeviceView unattended remote access on Linux (Wayland or X11), Windows or macOS by installing and enrolling the DeviceView agent. Use when someone wants to reach their own computers remotely without a person at the device.
---

# Set up unattended access on Linux, Windows and macOS

1. Confirm the target with `check_device_support` (operating system, version,
   and for Linux the distribution, desktop and whether it runs Wayland or X11)
   and use `recommend_setup` for the install plan. If the person has no
   account, call `start_setup` first.
2. The person copies the install command from the DeviceView console's add
   device or enrollment dialog. That command carries their enrollment token in
   the environment. Do not ask them to paste it into chat, do not rewrite it to
   pass the token as an argument, and do not echo it back. An enrollment token
   admits devices to their organization and is a secret.
3. Before installing, offer the read-only checks the installers provide:
   `--plan` and `--diagnose` for `install.sh`, `-Plan` and `-Diagnose` for
   `install.ps1`. They change nothing and need no token.
4. Per platform:
   - **Linux**: run the copied command in a terminal on the device as the
     signed-in user; it asks for sudo when it needs it. The installer picks the
     profile the host qualifies for. If the person wants a specific one, the
     `VARIANT` environment variable selects `full` (agent, desktop app and
     remote control), `core` (remote control without the desktop app, for a
     machine without a desktop) or `headless` (agent only, no remote view).
     Wayland desktops are supported where `check_device_support` says so; quote
     its answer for their desktop.
   - **Windows**: run the copied PowerShell command in PowerShell and approve the
     administrator prompt (an unattended rollout runs it elevated). It installs the DeviceView service, which runs without anyone
     signed in.
   - **macOS**: run the copied command in Terminal. Afterwards macOS asks for
     Screen Recording and Accessibility permission for DeviceView; remote view
     and control do not work until the person grants both in System Settings.
5. Confirm the device appears with `search_devices` or `get_device`
   when those tools are listed, and cite what they return. Those tools need the
   organization's AI connections feature; if refused with `feature_disabled`,
   tell the person an administrator can turn it on in the console.

If an install fails, the installer offers a diagnostic report; suggest
`--diagnose` and reading its output rather than guessing. Never claim a device
is connected unless a tool result or the installer's own completion message
says so. Once the device is online, open a live view with the
`deviceview-live-session` skill, or from the DeviceView console.
