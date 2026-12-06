# design

Design skills — UX psychology, visual design, logo design, link previews, accessibility, Apple featuring readiness, and App Store regional pricing for web, SaaS, and mobile apps.

<!-- illustration: an architect's desk with a set square, a drawing compass and a sketch of a screen laid out in simple rectangles and circles — designing screens that work and look right. The set square is the single cobalt accent. -->

One of the five [Tartiner Labs skill collections](../../README.md). Once the plugin is installed, invoke a skill through your agent's skill or command interface, for example `/design:ux-psychology` in Claude Code.

## Skills

| Skill | Description |
|-------|-------------|
| [ux-psychology](skills/ux-psychology) | Apply research-backed UX psychology (Hick, Fitts, cognitive load, Gestalt, defaults, reciprocity) while building screens and flows, or audit them on request — detects web/SaaS, Apple platforms, Android, and React Native/Expo |
| [visual-design](skills/visual-design) | Pick a visual direction and apply it as tokens — colour, typography, spacing, surfaces, buttons, icons, and imagery — while building screens, or audit code, screenshots, and mockups on request — for web, Apple platforms, Android, and React Native/Expo |
| [logo-design](skills/logo-design) | Write the brief, draw logo concepts as SVG, review existing marks, and export the favicon, app icon, and social image set — for web, Apple platforms, Android, and React Native/Expo |
| [link-previews](skills/link-previews) | Set up and review link previews: Open Graph and X card tags, the preview image, titles and descriptions, animated previews with `og:video`, and stale previews — for any website, with Next.js specifics |
| [accessibility](skills/accessibility) | Build and audit accessible UI mapped to WCAG 2.2 AA — screen readers, keyboard and focus, contrast, text scaling, reduced motion, targets, forms, and media — for web, Apple platforms, Android, and React Native/Expo |
| [apple-featuring](skills/apple-featuring) | Review an Apple platform app's readiness for App Store featuring and the Apple Design Awards, and plan the featuring nomination in App Store Connect |
| [regional-pricing](skills/regional-pricing) | Set App Store prices country by country from what similar apps charge, with purchasing power as a fallback, and measure whether the change raised revenue |

## Agents

Claude Code only.

| Agent | Description |
|-------|-------------|
| [a11y-audit](agents/a11y-audit.md) | Read-only accessibility audit of a whole app or several screens against WCAG 2.2 AA. Use for full-app, multi-screen, or pre-release accessibility reviews — returns an impact-ranked report without editing files. Detects web, Apple platforms, Android, and React Native/Expo. |
| [ux-audit](agents/ux-audit.md) | Read-only UX psychology audit of a whole app or several screens. Use for full-app or multi-screen UX reviews — returns a severity-ranked report without editing files. Detects web/SaaS, Apple platforms, Android, and React Native/Expo. |
| [visual-audit](agents/visual-audit.md) | Read-only visual design audit of a whole app or several screens — colour, typography, spacing, surfaces, buttons, icons, and imagery. Use for full-app or multi-screen UI audits, design reviews, or polish passes — returns an impact-ranked report without editing files. Detects web/SaaS, Apple platforms, Android, and React Native/Expo, and reviews screenshots and mockups. |

## Installation

**Claude Code**

```bash
claude plugin marketplace add tartinerlabs/skills
claude plugin install design@tartinerlabs
```

**Codex and Cursor:** open this repository in the app and install `design` from the repo marketplace.

**OpenCode** (v2):

```bash
opencode plugin add 'github:tartinerlabs/skills#main::path:plugins/design'
```

**skills.sh**, one skill at a time:

```bash
pnpm dlx skills add tartinerlabs/skills/ux-psychology
```

The [root README](../../README.md#installation) has the details for every channel.

## License

MIT
