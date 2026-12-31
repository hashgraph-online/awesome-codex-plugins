# UXPolish for Codex: UX review and checkout design

A free Codex plugin and set of agent skills for UX and UI review, checkout and cart UX, product pages, forms, accessibility and RTL layouts. Review and polish existing storefronts and app interfaces, from product page to checkout.

## When to use it

| You want to | Use |
| --- | --- |
| Get a UX review or usability audit of a page, component or flow | `ux-review` (read-only) |
| Improve a cart or checkout: guest checkout, delivery, totals, payment errors | `checkout-ux` |
| Improve a product page, form or screen without losing your brand | `ux-polish` |
| Have Codex follow UX rules while it builds any screen | `ux-guidelines` (loads by itself for UI work) |

UXPolish follows a shopper's choices, keeps working navigation, and checks that the total shown before payment matches the amount submitted. It never invents prices, stock, reviews, shipping or returns promises. It carries 259 UX rules, most checked against published research, across product variants, cart and totals, delivery, payment recovery, forms and validation, keyboard access, contrast, RTL and mobile layouts.

## Install

```
codex plugin marketplace add aseel1/uxpolish-codex
codex plugin add uxpolish@uxpolish
```

Start a new Codex session afterwards.

To add only the skills, for Codex or another agent that supports agent skills:

```
npx skills add aseel1/uxpolish-codex
```

## Use it

- Ask in plain words, for example "Make the product page easier to use on mobile and keep our design system." The guidance loads when the task is UI work.
- Type `$`, pick UXPolish's **ux-review** skill and name a target, for example `src/checkout`. It gives a read-only report with file and line evidence. It changes nothing.
- Pick the **ux-polish** skill the same way, for example with `balanced Improve product selection, cart, checkout and error recovery.` It makes scoped edits. Use `light` for small touch-ups or `redesign` for bigger layout changes.
- Pick the **checkout-ux** skill for the cart and checkout only. It reviews unless you ask it to improve.

Inspect the diff before merging. Use a branch or a copy, never production data.

## Privacy

UXPolish is instructions only: four skills, all plain text. It bundles no programs, sends nothing anywhere and collects no data. The review skill only reads and searches your files. The polish skill, and the checkout skill when you ask it to improve, edit files only within the task you give them.

## Also for Claude Code

UXPolish is in the Claude plugin directory. Source and issues: https://github.com/aseel1/uxpolish

## License

MIT
