---
name: androidnexus-device-actions
description: Prepare an action on managed Android devices in AndroidNexus, such as locking, rebooting, lost mode, tags or a policy change, as a plan the person reviews and confirms. Use when someone asks to do something to one or more of their Android devices.
---

# Act on Android devices through a confirmed plan

Every change through the AndroidNexus connection is a plan. You prepare it; the
person confirms it in the plan card; only then does anything change.

1. Identify the devices with `search_devices` (and `get_device` for one) and
   confirm the exact devices with the person. Never act on a name match alone.
2. Call the one write tool for the operation, when it is listed: for example
   `lock_device`, `reboot_device`, `set_lost_mode`, `add_device_tags`,
   `remove_device_tags`, `clear_app_data`, `deploy_policy` or
   `add_app_to_policy`. It returns a plan describing exactly what will change
   on which devices. Show that summary as returned.
3. The person confirms in the plan card, which calls `confirm_plan`. You do
   not confirm on their behalf, and a plan that expired or changed must be
   prepared again. A high-risk plan asks the person to type a confirmation;
   do not type it for them.
4. Report progress only from `get_plan_status`, per device as returned. Do
   not claim an action succeeded before the status says so.
5. If a write tool is refused, say why as returned: the person's role, the
   permissions they gave this AI connection, or the organization's AI
   connections feature. An administrator changes those in the console.

Factory reset, removing a device and unlinking the Android Enterprise binding
are not available through the connector; point the person to the console.
