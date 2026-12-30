---
name: screenhawk-to-figma
description: Put a Screenhawk template, or a page built from one, on the Figma canvas as editable layers with real text and auto layout. Use when the user wants a designed page, dashboard or app screen in Figma, wants to start a Figma file from a finished design, or asks to send a page built with Screenhawk to Figma. Needs the Screenhawk MCP and Figma's remote MCP server.
---

# Screenhawk to Figma

You fetch a finished page as code from Screenhawk, make a copy that Figma's converter can read, and send it to a Figma
Design file. The result is plain layers: editable text in the page's own fonts, vectors, pictures, and auto layout on
most frames. In a new file it makes no components, variables or styles; say so when you hand it over.

## 0. Check both connections

- Screenhawk: `search_templates`, `get_template`. Address: `https://screenhawk.dev/mcp`.
- Figma: `create_new_file`, and `generate_figma_design` or `html_to_figma`. Address: `https://mcp.figma.com/mcp` (the
  remote server; the desktop one lacks these tools).

If one is missing, name it, give its address and stop.

**Spend Figma calls carefully.** On the free Starter plan, and with a View or Collab seat on any plan, Figma allows up
to 20 counted MCP calls a month. `html_to_figma` and `get_screenshot` count; `whoami`, `create_new_file` and
`generate_figma_design` do not. A new file can therefore open even when the next step is refused. Do all the checking
you can in a browser before you call Figma.

## 1. Get the page

- The user already has a page built from a template: use that file.
- They want a new page: choose a template with `search_templates`, fetch it with `get_template` (HTML and CSS), write
  every file to disk exactly as it came, download its `assets`, and put the user's product into it section by section.
  If the `screenhawk` skill is installed, follow it for this step.
- They want the template as it is: write it to disk and change nothing.

Keep that page untouched. Everything below happens to a **copy** made only for Figma.

## 2. Make the copy the converter can read

The converter reads one self-contained HTML file, runs no app, loads no outside link, and lays the page out 1280 px wide
unless the page sets its own width. Pick the width first: 1440 for a website or web app, 390 for a phone screen. Then:

1. **Embed everything.** CSS inline; pictures as base64 PNG or JPEG (convert WebP); font files as base64 `@font-face`. A
   video becomes its poster picture.
2. **Show the page at rest.** Open it in a browser at the chosen width, scroll to the end so everything that reveals on
   scroll has revealed, then remove the scripts and set animations and transitions to `none`. Nothing may stay at
   `opacity: 0`.
3. **Fix the width.** Set `width` and `min-width` on `html, body` to the chosen width. Replace `clamp()`, `vw` and `vh`
   values with the pixels the browser computed at that width.
4. **Let it be as tall as it is.** An app screen that scrolls inside a fixed-height frame gets `height: auto`. Fixed and
   sticky parts go back into the flow, or to `position: absolute` where they sit at the top of the page. When a tab bar
   goes back into the flow, take away the space the page kept free for it.
5. **Delete what is closed.** Menus, dialogs, tooltips and inactive tab panels: remove the elements. The converter shows
   elements that only have the `hidden` attribute.
6. **Redraw what it drops.** Thin lines, dots and corner marks made from CSS gradients, triangles and tick marks made
   from borders, rings made with masks, and `clip-path` shapes become inline SVG of the same size in the same place.
7. **Plain values on SVG text.** Chart labels need `font-family`, `font-size`, `font-weight` and `fill` written as
   values, not `var()`, or they arrive in another font.
8. **Hold the line breaks.** `text-wrap: balance` and `pretty` are ignored: narrow the box until plain wrapping breaks
   the lines where the browser did.

Compare the copy with the untouched page in a browser at that width, with the window as tall as the copy, so an app
screen that scrolls inside its frame shows all of it. They must look the same. Fix it here: a fault found now costs no
Figma call.

## 3. Send it

`whoami` gives the user's plan, seat and the team key that `create_new_file` asks for; if they have several teams, ask
which. Then `create_new_file` for a new Design file in their drafts, named after their page. If the user gave a file,
use that one, and never change what is already in it. Where Figma's replies ask for another step first
(`create_session`, a guide), do it.

**Starter plan, a View or Collab seat, or the call limit is reached: capture the page.** `generate_figma_design` is not
counted.

1. Add Figma's capture script, which the tool's reply names, to a temporary copy, and serve that copy from a local
   address.
2. Open that address once, with the capture part the reply gives (`#figmacapture=...`), because each capture id works
   once. Use a headless browser if you have one, or else the user's browser, with the window at the copy's width and full
   height.
3. Keep the page open until the upload is done, and ask the tool with the capture's id until it says the design was
   added. Stop the server.

**Full or Dev seat on a paid plan, or a client without `generate_figma_design`: convert the file.** `html_to_figma` with
the file's key returns an upload address that works once: post the HTML file to it, as the reply says. If the call limit
stops you here, give the user the copy and the file link, and say that the file is still empty.

Then one `get_screenshot` of the new frame, compared with your copy for missing pictures, changed fonts, moved lines and
overlaps. It counts, so it may be refused on a Starter plan: ask the user to look, and say what you could not check. If
a fault is worth fixing, correct the copy, send it again and tell the user which frame to delete. Shifts of a few pixels
happen; leave them.

Several pages: send each as its own frame in the same file.

## 4. Hand it over

Give the link to the frame, its size and the template it came from. Say in a line or two: in a new file, colours are
plain values, with no variables or components (in the user's own file, look before you say so); what moved on the web
page stands still here; which pictures still show the template's own product and must be replaced; and anything that
looks different.

The user may use and publish the design as part of their own projects and their clients', in Figma as in code.
Screenhawk's terms do not allow passing its templates on as a library or template set, such as a Figma Community kit
(https://screenhawk.dev/terms).
