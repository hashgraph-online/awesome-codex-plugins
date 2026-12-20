---
name: androidnexus-build-kiosk
description: Design an Android kiosk or dedicated-device setup in AndroidNexus, single-app or multi-app, with the policy settings it needs. Use when someone wants to lock Android devices to one or a few apps for signage, check-in, point of sale, scanning or shared use.
---

# Build an Android kiosk

1. Ask what the device is for, which apps it runs, whether people may switch
   between several apps, and what must stay reachable (Wi-Fi, brightness,
   volume, an exit for staff).
2. Call `explain_feature` for kiosk mode and `check_device_support` for their
   device models, then `recommend_setup` with the kiosk use case. Present the
   result as a policy outline: enrollment method (kiosks are company-owned
   dedicated devices), apps and install type, kiosk launcher or single-app lock,
   status bar and system navigation, power and update settings.
3. The person applies the policy in the AndroidNexus console. When a plan tool
   such as `create_runbook` is listed, you may draft the steps with it; any
   change to devices still requires their explicit confirmation through
   `confirm_plan` in the plan card (see `androidnexus-device-actions`), and you report progress only from `get_plan_status`.
4. Advise testing the policy on one device before assigning it to the fleet,
   and keeping a staff exit path so a locked device can be serviced.

Do not claim a policy was deployed unless a tool result shows it. Do not
describe kiosk features the tools did not confirm for the device's channel.
