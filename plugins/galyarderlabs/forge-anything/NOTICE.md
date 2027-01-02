# Third-party notices

Forge Anything is licensed under GPL-3.0-or-later (see `LICENSE`). The
material below comes from other projects and keeps its own license and
copyright notice.

## bloodmotion skill

`.agents/skills/bloodmotion/SKILL.md` (and its generated copy in the
Vibe plugin bundle) is adapted from the official bloodmotion skill,
`skills/bloodmotion/SKILL.md` in
https://github.com/bikinmotion/bloodmotion.

Copyright 2026 Ginanjar Noviawan. Licensed under the Apache License,
Version 2.0.

Changes made for Forge Anything: Forge operating-protocols header and
workdir layout rule added, rendering routed through the Forge
`video-render` tool, setup and limits sections reworded, and
cross-references to the sibling video skills added.

No bloodmotion code or binary is included in Forge Anything. The
`video-render` MCP tool bridges to a bloodmotion binary the operator
installs on their own machine, the same bridge shape as Remotion and
HyperFrames.
