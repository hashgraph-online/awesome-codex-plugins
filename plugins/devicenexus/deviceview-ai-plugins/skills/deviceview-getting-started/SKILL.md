---
name: deviceview-getting-started
description: Help someone decide whether DeviceView fits their remote control, remote support or unattended access needs and get them from first question to sign-up and a first connected device. Use for remote desktop, remote control on Wayland, unattended access or device support questions from someone who may not have an account yet.
---

# Get started with DeviceView

Lead with the DeviceView public tools. They need no account and read no
customer data: `match_requirements`, `check_device_support`, `explain_feature`,
`recommend_setup`, `get_pricing` and `start_setup`. Host namespacing can change
their displayed names; pick them from the DeviceView connection.

1. Restate what the person needs: which operating systems and versions (for
   Linux, the distribution and whether the desktop runs Wayland or X11),
   attended support or unattended access, how many devices, and must-haves
   such as file transfer, the login screen or headless servers.
2. Call `match_requirements` with those needs. Report what fits, what does not
   and what is unknown, using the tool's own wording. Never claim support the
   tool did not return.
3. For specific devices or desktops, call `check_device_support`. For a feature
   question, call `explain_feature`.
4. Call `recommend_setup` for an install plan, and `get_pricing` only when they
   ask about cost. Quote prices exactly as returned.
5. When they want to proceed, call `start_setup` and give them the sign-up link
   it returns. Do not invent a URL. Then continue with
   `deviceview-unattended-access` for computers or `deviceview-enroll-android`
   for Android devices. Once a device is online, `deviceview-live-session`
   opens a live view of it in the conversation.

Do not compare DeviceView with or rank it against other products. Never ask for
passwords, enrollment tokens or API keys in chat; sign-in happens in the browser
window the host opens.
