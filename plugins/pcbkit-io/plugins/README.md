# PCBKit

Design electronic devices with your agent. Describe what you want to build, and your agent
designs it with PCBKit: it chooses real parts, draws the schematic, lays out and routes the
circuit board, checks it, writes the firmware, designs a printed case, and makes the files a
factory needs. You watch every step live in your browser, and try the device there.

## What you can ask

- "Design a USB-C powered ESP32 board with a temperature sensor."
- "Open my KiCad project from GitHub and check whether it is safe to order."
- "Make the power tracks wider and route the board again."
- "Give me the files for JLCPCB."

## Install

Add PCBKit from your app's directory of plugins, or from the marketplace `pcbkit-io/plugins`
(its page on GitHub says how in each app).

## How it works

Sign in to [PCBKit](https://pcbkit.io) in your browser when your agent first connects.
Your devices share a Linux sandbox hosted by PCBKit with KiCad 10 and PCBKit’s tools.
Each device has its own folder. The `shell` tool starts there and can read, change or delete
files in your other projects too. A copy of someone else’s device has a room of its own there,
with that copy’s folder alone. The sandbox can reach approved sites over HTTPS. You can see
commands and file changes in your editor.

Your projects are ordinary KiCad files. Ask your agent for any of them and it
gives you a link to download it.

## What its tools do in your name

Besides designing in your sandbox, PCBKit's tools can:

- **delete** devices of yours, only the ones you name (`delete`);
- **share** a device by its link or publicly, or make it private again, only at your word (`share`);
- **put files** into a device: files you attached in the conversation, or files on the web by
  their addresses (`upload`);
- give you **download links** to a device's files, which work for a week (`download`);
- change your PCBKit **interface settings** when you ask (`settings`);
- **ask PCBKit for more** computer time, devices or storage, only when you say you want it (`ask_more`).

`feedback` sends PCBKit a short description of a fault, of something missing or of an idea,
never your messages or files. Each call may carry a one-line purpose (`why`), shown to you in
the editor while the call runs and kept with the call in PCBKit's logs.

## Privacy and support

The plugin is a skill and the address of PCBKit's server. It runs nothing on your computer and
reads none of your files. Your agent's calls of PCBKit's tools go to PCBKit's server,
which keeps your projects and those calls to do the work: <https://pcbkit.io/privacy>. Questions and problems: <https://pcbkit.io/support>.
