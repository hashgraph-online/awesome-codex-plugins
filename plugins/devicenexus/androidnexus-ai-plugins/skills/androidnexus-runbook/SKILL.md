---
name: androidnexus-runbook
description: Write an operational runbook or checklist for an AndroidNexus fleet task such as onboarding a batch of devices, rolling out a policy change, replacing a lost device or retiring devices. Use when someone asks for a runbook, procedure, checklist or script for managing Android devices.
---

# Write an AndroidNexus runbook

1. Pin down the task, the devices in scope, who performs each step and the
   rollback. Ask instead of assuming.
2. Ground every product step in tool results: `explain_feature` and
   `recommend_setup` for how a feature works, and, for a signed-in person,
   `search_devices`, `get_device` and `get_fleet_overview` for the
   current fleet. Cite counts and timestamps exactly as returned.
3. Write the runbook as numbered steps with: preconditions, the console page or
   tool for each step, a verification check, and a rollback step. Mark any
   step that erases data (factory reset, wipe) clearly.
4. When `create_runbook` is listed, you may save it there. Executing any step
   on devices needs the person's explicit confirmation through `confirm_plan`
   (see `androidnexus-device-actions`), and progress is reported only from `get_plan_status`.

A script in the runbook must read credentials from the environment, never from
a command argument or the script body, and must not print them. Do not invent
API endpoints; use only what the tools or the console document.
