---
name: outprinted
description: Designs parts and gets them 3D printed. Use whenever the person wants a physical thing made, changed, measured or printed (a bracket, hook, holder, box, enclosure, adapter, jig, replacement part, mechanism), brings a STEP, STL, 3MF, photo or drawing of one, or asks whether something will print. Writes the part as a parametric build123d model, shows it live in the outprinted app, checks that it prints, slices it, and sends it to a Bambu Lab printer. Also for CAD parts made another way, exported as STEP.
---

# From words to a printed part

outprinted is an app on the person's own computer. You reach it through the tools of its MCP server, and it shows the person the part as you build it. You write the part yourself: a build123d program in the document's folder, with your own file tools.

1. Call `read_guide` once a session, before you write a part. It says how parts are written here, and has a topic for each kind of request.
2. `open_document` starts a part, or continues one that `list_documents` shows. Give the person its link right away: they watch the part there, move its sliders, try it and see how it is built, and point at what they mean (`pointed`). (When you are already running inside the outprinted app's built-in chat, the active document is already open — skip `open_document`.)
3. Write `main.py` in the folder it returns, and call `build_project`. Look at the pictures that come back, and repair what the report faults. When a build is ready for the person to inspect in chat, call `show_document` (skip inside the outprinted app's built-in chat).
4. Run `check_print` before you say the part is done.
5. `export_model` writes files to share or to slice elsewhere. `send_print` starts a real printer: only when the person asks for it.

## The first time

The first call downloads the app, 250 to 450 MB, once. Until it runs, a call is answered with how far it is, not with a result: tell the person, and make the same call again a little later. The app needs no account and no key, and what you make stays on this computer.

## No outprinted tools here?

Offer to run `npx -y outprinted install`: it connects the coding agents on this computer, gets the app ready, and says what is in the way where it cannot. The person starts you again after it. `npx` comes with Node.js 22.18 or newer (https://nodejs.org). Without it, they can install the app itself (https://outprinted.com/#download) and connect you in its Settings.
