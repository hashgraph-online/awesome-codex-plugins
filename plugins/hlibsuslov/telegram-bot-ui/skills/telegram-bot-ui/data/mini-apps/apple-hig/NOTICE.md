# Notice: Apple Human Interface Guidelines pages

The files in `pages/`, except `liquid-glass.md`, are Apple's text from
https://developer.apple.com/design/human-interface-guidelines/ (each file names its page). They are
**Copyright Apple Inc.** and are not covered by this skill's MIT license or by any license granted
here. They are kept for reference, so that an agent quotes Apple instead of inventing a rule. Apple
does not endorse this skill. Apple's artwork, SF Symbols and fonts are not included.

`pages/liquid-glass.md` and the page conversion come from
https://github.com/dickwu/apple-design-skill, MIT, Copyright (c) 2026 Peilin Wu
(`LICENSE.apple-design-skill.txt`). The audit method in `references/mini-apps/apple-design.md` is
adapted from the same project. The commit is in `index.json` → `meta.commit`.

Only one change is made to a page: a link to a page that is not bundled points at Apple's site.
Don't edit the pages by hand; `tgui.py miniapp hig check` compares their hashes.
