---
name: deviceview-live-session
description: Open a DeviceView live view of a computer or phone in the conversation, point things out on its screen, and, only with the person's consent, act on it. Use when someone wants to see, support or walk a user through a Linux (including Wayland), Windows, macOS, Android or iOS device remotely.
---

# Run a DeviceView live session

A live session has three modes. The person always drives the first; the other
two run only when the connection lists their tools and the person's role and
the connection's permissions allow them.

1. Find the device with `search_devices` and confirm the exact device with the
   person before going further; a friendly name is not unique. Read its state
   with `get_device`. An offline device cannot start a session.
2. **Person drives.** Call `start_remote_session` for the confirmed device. It
   opens a live view in the conversation that the person controls. The person
   at the device may be asked to allow the session; on some platforms that
   consent cannot be skipped, and you say so rather than working around it.
3. **Watch and point.** When `annotate_screen` is listed, use it to highlight,
   circle, box, point an arrow at or label something on the shared screen while
   the person drives. Marks appear on the device and in the viewer, need no
   confirmation and change nothing on the device. Annotations render on
   Windows, Android and iOS (Picture in Picture only); on other platforms
   describe the location in words instead.
4. **AI drives.** Input on the device happens only after the person grants it
   in the viewer, and the person can take over at any moment. Before each
   action, say what you are about to do. If the tools report that control was
   not granted or was taken back, stop and describe the next step for the
   person to do themselves.
5. Do not claim you saw the screen or performed an action unless a tool result
   says so. Describe only what tool results return.

If a session tool is refused because the organization's AI connections
feature or the session permission is off, say which, as returned, and that an
administrator changes it in the DeviceView console. Session recording follows
the organization's policy; the connector offers no recordings. Never ask for
passwords or one-time codes in chat; if the device needs one, the person types
it in the live view themselves.
