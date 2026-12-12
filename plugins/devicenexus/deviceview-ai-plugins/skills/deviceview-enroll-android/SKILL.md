---
name: deviceview-enroll-android
description: Enroll Android devices in DeviceView for remote view and control, either directly with the DeviceView app or through an Android device management console. Use when someone wants remote support or remote control for Android phones, tablets or kiosks.
---

# Enroll Android devices in DeviceView

1. Use `check_device_support` for the device makes and Android versions and
   `explain_feature` for what remote view and control can do on them. Some
   devices need the person on the device to allow screen sharing for each
   session; say so when the tool reports it.
2. Pick the path with `recommend_setup`:
   - **Direct**: install the DeviceView app on the device and enroll it as the
     DeviceView console's add device dialog shows.
   - **Managed fleet**: if the devices are managed by AndroidNexus, remote
     control is built in there; turn it on in the AndroidNexus policy rather
     than enrolling separately. Other device management consoles deliver the
     DeviceView app with its server address and enrollment token as managed
     configuration.
3. Enrollment needs an account; if the person has none, call `start_setup`.
   The enrollment token stays in the console and the device. Never ask for it
   in chat or put it in a command argument.
4. Confirm the device appears with `search_devices` when listed, and cite what
   it returns.
