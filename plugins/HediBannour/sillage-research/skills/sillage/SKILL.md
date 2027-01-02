---
name: sillage
description: Build or improve a web interface from free MIT pieces instead of writing each one from nothing. Use when someone wants a landing page, a SaaS site, a hero, a pricing block, a React or Tailwind component, a chart, a WebGL effect, a CSS transition or the screens of an AI agent, or says that a page looks generic or made by an AI. Do not use outside the web, or when the project already has a component that does the job.
license: MIT
---

# Sillage Research

A free catalog of pieces to copy: whole SaaS sites, pages, sections, calls to action, effects, charts, agent screens, interactions, CSS transitions, starter apps, and working methods for agents. Everything is MIT. The `sillage` tools are read only: they receive the words you search for and the names you ask for, never the code of the person.

## In this order

1. **Look at the project.** React? Tailwind CSS v4? Which colors, type and components are already there? If one of its components does the job, improve that one instead.
2. **Search by need.** `search_catalog` with a few words: “approval gate”, “mobile drawer”, “pricing”. `family` keeps to one family: `saas` for whole sites, `sets` for the pieces that make one screen, `effects`, `charts`, `agent-ui`, `transitions`. `catalog_overview` lists them all.
3. **Read before you take.** `get_item` with `part: "sheet"` for two or three candidates. The sheet says when to use a piece, and when not to.
4. **Take the code.** `get_item` with `part: "code"`, or, in a project that uses shadcn, `npx shadcn@latest add HediBannour/sillage-research/en/<name>`. A long file comes in several answers: each one gives the line where to resume.
5. **Adapt it.** Put in the colors, the words and the sizes of the project. The names, prices, customers and figures of a site are made up: replace every one of them with a real one, or remove it.
6. **Check it in a browser.** Keyboard only, 320 px wide, empty, loading and error states, contrast, and `prefers-reduced-motion`.

For a whole site, call `get_saas_site` with `part: "breakdown"` first. It says what makes the page work, from top to bottom. Then take `prompt`, and `code` last.

For a method (reviewing a diff, a pricing page, an incident, a contract), search with `family: "skills"`.

`lang: "fr"` gives the same pieces with French texts and comments. Without the tools, start from `https://sillageresearch.com/en/llms.txt`.

## What makes a page look generated

Refuse these, in what you take and in what you write:

- a purple or blue gradient that has nothing to do with the subject, or a glow around something that emits no light;
- three identical cards in a row, with an icon, a title and two lines;
- a small line in capitals above every heading, or one word of a heading in another color;
- content that rises into view on scroll, cards that lift when they are not clickable, a loop that never stops;
- hollow words (revolutionize, unleash, seamless), and figures or testimonials that nobody can check.

One strong effect per screen is enough. Then try the swap: put the name of a competitor in place of the product. If nothing rings false, the page says nothing yet.
