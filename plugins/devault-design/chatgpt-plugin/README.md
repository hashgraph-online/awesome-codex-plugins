# Devault for ChatGPT and Codex

Search and study real UI design references, analyze design patterns across shipped products, fetch ready-made design
systems, and add React components, gradients, ASCII art and icons from the [Devault](https://devault.design) library to
the page you are building, without leaving ChatGPT or Codex.

This repository is the plugin package: a manifest, the address of Devault's MCP server, four skills and an icon.
It holds no code. The tools themselves run on Devault's server, `https://devault.design/api/mcp`.

## What it does

- **Search screens** by description, and narrow them by platform, industry, screen type or company.
- **Analyze a design pattern** across the library: how common it is, where it appears and which components go with it.
- **Study a screen** at a readable size, or **find screens that look like** one you picked. Every screen comes with a
  link that opens it on devault.design.
- **Fetch a design system** (palette with contrast grades, type scale, spacing, components) as DESIGN.md, Tailwind v4,
  CSS variables, shadcn/ui, design tokens, Figma variables, SwiftUI, Android XML or an image prompt.
- **Add a React component**, found by what it is for: an AI chat input, a date range picker, a sidebar, a data table.
  One command writes its files into your project in your own colors; where no command can be run, you get the code. The
  components need React 19 and Tailwind CSS 4, and no other package.
- **Find a gradient, a piece of ASCII art, an animated gradient or an icon** for the page, as a file to download.

Try:

- "Find onboarding screens from fintech apps"
- "How do apps design paywalls? Show the numbers and a few examples"
- "Get a dark dashboard design system as Tailwind tokens"
- "Add a date range picker from Devault to this page, in our brand color"
- "Find a dark violet gradient for this hero"

## Install

The plugin is listed in OpenAI's plugin directory: in ChatGPT or Codex, open the plugins and search for **Devault**.
The first time a Devault tool runs, you are asked to sign in to Devault and allow the connection (OAuth). The plugin
carries no key and asks for none.

You need a Devault account whose plan includes MCP access. A search returns one page of results, and the number of
images is limited per day.

## What's in the package

| file | what it is |
|---|---|
| `plugin.json` | the manifest (Agent Plugins 1.0.0), with the listing under `extensions.com.openai` |
| `mcp.json` | one remote server, `https://devault.design/api/mcp`, and how it signs people in |
| `.codex-plugin/plugin.json`, `.mcp.json` | the same manifest and server in Codex's own plugin layout, for installers that read that |
| `skills/get-started` | introduces the plugin and gets a first result |
| `skills/research-ui-patterns` | researches how real products design a screen, flow or pattern, and reports with the screens behind it |
| `skills/apply-design-system` | finds a ready-made design system and delivers it in the format your project needs |
| `skills/add-components-and-assets` | puts a React component, a gradient, ASCII art or an icon from Devault on your page |
| `assets/logo.png` | the icon |

## Data and safety

Every tool only reads: none can change anything in your Devault account. What goes into your project is written by the
assistant, with the permissions you give it. The server receives what a tool is asked (a search, a screen id, a style
name, a component) and records each call against your account for its daily limits. See the
[privacy policy](https://devault.design/privacy) ("What connected AI tools receive") and the
[terms](https://devault.design/terms).

Screens are references for study and inspiration. The companies shown are not affiliated with Devault. The React
components and visual assets are for use in your own and your clients' work, as the terms describe.

## Support

[devault.design/support](https://devault.design/support), or email founder@devault.design. To report a security
issue, see [SECURITY.md](SECURITY.md).

## Licence

The files in this repository are under the [MIT licence](LICENSE). The licence covers this package only: the Devault
service, its library and the screens in it are not licensed by it, and are governed by the
[terms](https://devault.design/terms).
