---
name: deviceview-runbook
description: Write a runbook, checklist or script for a DeviceView task such as rolling the agent out to many computers, onboarding Android devices, replacing a machine or removing devices. Use when someone asks for a procedure or deployment script for DeviceView.
---

# Write a DeviceView runbook

1. Pin down the task, the devices in scope, who runs each step and the rollback.
2. Ground every product step in tool results: `check_device_support`,
   `explain_feature` and `recommend_setup`, and for a signed-in person
   `search_devices` and `get_device`. Cite results exactly as returned.
3. Write numbered steps with preconditions, the console page or command for
   each step, a verification check and a rollback. Use the read-only installer
   checks (`--plan`, `--diagnose`; `-Plan`, `-Diagnose` on Windows) as the first
   step of any rollout.
4. A deployment script reads the enrollment token from the environment
   (`TOKEN`), or from the management tool's secret store that sets it, never
   from a command argument, the script body or a file in the repository, and
   never prints it. Mark uninstall steps clearly: removing the agent retires the
   device in the console.

When `create_runbook` is listed, you may save the runbook there. To execute a
step, `run_script` (a saved script across devices or tags) and
`run_terminal_command` (one command on one computer) prepare a plan; nothing
runs until the person confirms it in the plan card, which calls
`confirm_plan`. Report progress only from `get_plan_status`. Do not invent API
endpoints or installer flags; use only those the installers or tools document.
