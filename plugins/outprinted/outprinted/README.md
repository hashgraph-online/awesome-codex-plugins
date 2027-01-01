# outprinted for coding agents

Describe a part to your agent, and print it. This plugin gives Claude Code, Codex, Antigravity and Gemini CLI the tools of outprinted. Your agent writes the part as a parametric [build123d](https://github.com/build123d/build123d) model. The app shows it to you as it takes shape, with a slider for every size, checks that it will print, slices it with OrcaSlicer, and sends it to a Bambu Lab printer.

```bash
# Claude Code
claude plugin install outprinted --marketplace outprinted/outprinted

# Codex
codex plugin marketplace add outprinted/outprinted
codex plugin add outprinted@outprinted

# Antigravity
agy plugin install https://github.com/outprinted/outprinted/tree/main/plugin

# Gemini CLI
gemini extensions install https://github.com/outprinted/outprinted
```

Then ask for a part in your own words: "Design a wall hook for my headphones, 40 mm deep, and check that it prints."

- **It needs** Node.js 22.18+ on Windows (x64), Linux (x64, glibc 2.38+) or Apple silicon Mac.
- **The first call downloads the app**, 250 to 450 MB, once. With the desktop app installed, the plugin uses that one.
- **It runs on your computer**, with no account and no key. What you make is kept in `~/.outprinted`.

`npx outprinted open` opens the app, `npx outprinted stop` stops it, and `npx outprinted help` lists the rest. The [install guide](https://github.com/outprinted/outprinted/blob/main/docs/install.md) has updating, removing and every other agent.
