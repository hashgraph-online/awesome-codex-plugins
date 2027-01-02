---
name: design
description: "Design, change and check electronic devices with PCBKit: circuit boards as KiCad projects (schematic, placement, routing, design-rule checks), real parts by their makers' numbers, firmware run on a model of the device, a printed case, and the files a factory needs. Use when the person asks to make or change a PCB, a schematic, a KiCad project or an electronic device, to choose or look up electronic parts, to route or check a board, to try its firmware, or to get Gerbers, a bill of materials or an order ready."
---

# Designing a device with PCBKit

Each device has its own project folder in the person’s Linux sandbox on PCBKit.
The person sees the work live in the editor. The `shell` tool starts in the selected project
and can also access other project folders. Keep changes in the requested project unless the
person explicitly asks for work across projects.

## Before the first call

Use this plugin's `pcbkit` server. After a timeout, check `view` and `projects` before creating
a device again. Give an untitled device a name with `status` as soon as you know what it is.
If PCBKit's tools are not among yours, or a call says the person must sign in, ask them to
sign in to PCBKit (their account, in the browser) and go on from where you were once they
have. Their app offers the sign-in: in Claude Code, PCBKit's entry in its list of MCP servers;
in Codex, the plugin's page; in ChatGPT and Claude, the app asks by itself. Do not try to do the work without the tools.

## Starting

- Check `view` for the current device. Use `projects` to find an existing project and
  `new_project` once for a new device. If the person only wants to explore, use `open`
  without creating a project.
- Give the person the editor link in a terminal. In chat, use `open` once when the conversation
  needs an editor card. Reuse that card across devices and point out changes with `show`.
- The device's files live on PCBKit, not in this folder, and all the work is done there with
  `shell`, as the server's instructions say. Nothing is designed in this folder and sent up.
- A KiCad project in a public repository: make a project, then bring the repository into the
  sandbox with `shell` and lay its files at the device's root. Nothing
  is fetched onto the person's computer.
- Interactive 3D backgrounds belong to the project. The person decides whether to enable
  light or sound input for a demonstration.
- Files the person attached in the conversation, or files on the web by their addresses, go
  into the device with `upload`.
- A KiCad project that is only on the person's computer: they bring it in themselves, on
  PCBKit's devices page (a folder or an archive dropped there becomes a device). Ask them to, then
  go on from `projects`.

## Giving the person a file

A file they ask for (a PDF, a Gerber archive, a file of the KiCad project) is `download` with
its `path`: one file a call, a link they open. Several files are made one archive in the
sandbox first, and that is given. Never print a file's contents as text to copy it.
