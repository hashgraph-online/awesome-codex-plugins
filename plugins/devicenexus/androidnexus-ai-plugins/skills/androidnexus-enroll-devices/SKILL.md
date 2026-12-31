---
name: androidnexus-enroll-devices
description: Plan and walk through enrolling Android devices in AndroidNexus with a QR code, zero-touch enrollment or Samsung Knox Mobile Enrollment, including the AOSP device-owner path for devices without Google services. Use when someone wants to add Android devices to their fleet.
---

# Enroll Android devices

1. Decide the method with the person. If they have not chosen, call
   `recommend_setup` with their device makes, count, ownership and whether the
   devices are new or already in use. Use `explain_feature` for any method they
   want explained:
   - **QR code**: factory-reset device, tap the welcome screen six times, scan
     the code from the enrollment token. Good for small batches.
   - **Zero-touch**: devices bought from a zero-touch reseller are assigned in
     the zero-touch portal and enroll on first boot with no handling.
   - **Samsung Knox Mobile Enrollment**: Samsung devices registered in the Knox
     portal enroll on first boot.
   - **Devices without Google services**: the AndroidNexus device-owner agent
     enrolls by QR or serial pre-registration. Managed Google Play, work
     profiles and eSIM management are not available on that path; say so.
2. Enrollment needs an account. If the connection reports that the person is
   not signed in, call `start_setup` and wait for sign-in.
3. The person creates the enrollment token and its QR code in the AndroidNexus
   console under enrollment. Tell them where to click; do not ask them to paste
   the token into chat. An enrollment token admits devices to their fleet and
   must be treated as a secret.
4. Factory reset is required for a company-owned device that is already set up.
   Warn before suggesting it: it erases the device.
5. After enrollment, confirm with `search_devices` (or `get_device`
   for one device) when those tools are listed, and cite what they return.
   Those tools need the organization's AI connections feature turned on; if they
   are refused with `feature_disabled`, tell the person an administrator can turn
   it on in the console.

Never put an enrollment token or any credential in a command argument, a URL
or a message. Never claim a device enrolled unless a tool result shows it.
