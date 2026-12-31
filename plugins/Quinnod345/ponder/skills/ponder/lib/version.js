// The engine's version. It lives here, not only in package.json, because the skill folder
// is the unit people install: a copy of skills/ponder dropped into ~/.claude/skills or
// uploaded to claude.ai has no package.json beside it. The conformance suite checks that
// this matches package.json, so the two cannot drift.
export const VERSION = '1.2.0';
