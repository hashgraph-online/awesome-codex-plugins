---
name: androidnexus-getting-started
description: Help someone decide whether AndroidNexus fits their Android fleet and get them from first question to sign-up and a first enrolled device. Use for Android MDM, EMM, Android Enterprise, fleet management or kiosk questions from someone who may not have an account yet.
---

# Get started with AndroidNexus

Lead with the AndroidNexus public tools. They need no account and read no
customer data: `match_requirements`, `check_device_support`, `explain_feature`,
`recommend_setup`, `get_pricing` and `start_setup`. Host namespacing can change
their displayed names; pick them from the AndroidNexus connection.

1. Restate what the person needs in their own words: device count, device
   makes and Android versions, ownership (company-owned or personal), use case
   (kiosk, frontline, field, shared device), and any must-haves.
2. Call `match_requirements` with those needs. Report what fits, what does not
   and what is unknown, using the tool's own wording. Never claim support the
   tool did not return.
3. For named device models or makes, call `check_device_support`. For a
   feature question ("can it lock to one app", "can I see the screen"), call
   `explain_feature`.
4. Call `recommend_setup` to get an enrollment method and policy outline for
   their situation, and `get_pricing` only when they ask about cost. Quote
   prices exactly as returned, with the currency and billing period.
5. When they want to proceed, call `start_setup` and give them the sign-up
   link it returns. Do not invent a URL. After sign-up, the AndroidNexus
   connection asks them to sign in; then continue with the
   `androidnexus-enroll-devices` skill.

Be plain about limits: AndroidNexus manages Android devices. Do not suggest it
for iPhones, Windows or macOS, and say so when asked. Do not compare it with or
rank it against other products.

Never ask for passwords, enrollment tokens or API keys in chat. Sign-in happens
in the browser window the host opens.
