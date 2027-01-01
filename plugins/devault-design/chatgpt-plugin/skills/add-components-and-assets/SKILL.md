---
name: add-components-and-assets
description: Put ready-made parts from Devault on a page the user is building. React components (AI chat input, streaming answer, calendar, date range picker, form fields, menus, tabs, sidebars, dialogs, data tables, charts, animated text and numbers) and visual assets (gradients, ASCII art, animated gradient loops, icons). Use when the user asks for one of these on their page, or names a Devault component or asset.
---

Use this skill for requests such as "add a date range picker to this page",
"use Devault's prompt box for our chat", "make this number count up" or "give
the hero a dark violet gradient".

## A React component

The components need React 19 and Tailwind CSS 4, and no other package. Look at
the project first. If it uses something else, say so before going on.

1. Call `search_components` with what the part is for, in two to five words:
   "date range picker", "streaming AI answer". Read `use_when` to choose. Tell
   the user which one you picked and link its `page_url`, where it runs live.
   Asked with no query, the tool lists the whole library by section.
2. Call `get_component` with its id. Give `theme` the project's own accent
   color and corner radius. Every component shares one `theme.css`, so give
   the same theme each time.
3. Tell the user what `install.command` will add, then run it in the project's
   root folder. It is the shadcn command line: it writes the files listed in
   `files` and changes no other file. The address in it works for an hour.
   Where no command can be run, as in a chat without a terminal, call
   `get_component` again with `include_code` and give the user each file with
   its path, unchanged.
4. Follow `steps` in order. The two stylesheets are imported once, not once for
   each component.
5. Use the component as `usage` does, with the page's own words and data. Then
   connect its handlers to the project's code. A handler left out does nothing,
   and the component still looks as if it had worked.
6. Run the project's type check or build, and look at the page if you can.

If the project already has files in `components/devault`, name them in
`skip_files` to keep the project's versions.

## A gradient, ASCII art, an animated gradient or an icon

1. Call `search_assets` with a color, a mood or a subject ("deep blue mesh",
   "code rain"). Set `kind` to `gradient`, `ascii`, `animated-gradient` or
   `icon` when the user named one, and `theme` to `dark` or `light` to match
   the page.
2. Download each file you use into the project's own files. Never link
   `file_url` from the page: an image's address stops working at `expires_at`
   and refuses other sites. Where nothing can be downloaded, give the user the
   link and say when it stops working.
3. For an animated gradient, download `poster_url` as well. Show the still
   while the video loads, and to people who ask for reduced motion.
4. Check that text over it can still be read.

## What to report

- Which components and assets you used, each linked to its page.
- Which handlers are not connected yet, and what each one is for.
- What the `licence` in each answer means for this project, when it matters: a
  component that comes with a Devault plan may not be published in a public
  code repository, and nothing may be sold or given away as a component or an
  asset.

## Rules

- Use what the tools returned. Never invent a component, a prop or an asset.
- If nothing fits, say so. Then build the part by hand if the user wants it.
- Change nothing in the project beyond what the user asked for.
- If a tool says a limit was reached, tell the user and carry on with what you
  already have.
- An explicit instruction from the user takes priority over these steps.
