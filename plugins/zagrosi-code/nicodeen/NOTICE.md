# NOTICE

## Attribution

nicodeen provides shared workflows for Codex, Claude Code and other coding
CLIs, inspired by Pierce Lamb's MIT-licensed Deep Trilogy Claude Code plugins:

| Upstream Project | Repository |
|------------------|------------|
| Deep Project | https://github.com/piercelamb/deep-project |
| Deep Plan | https://github.com/piercelamb/deep-plan |
| Deep Implement | https://github.com/piercelamb/deep-implement |

## Adapted Ideas

The following high-level ideas informed this package:

- decomposing broad project briefs into smaller planning units
- generating implementation plans before code changes
- sectionizing work into implementation-ready markdown files
- encouraging test-first implementation and code review
- preserving durable workflow artifacts on disk

The [engineering standard](skills/implement/references/engineering.md) follows
[Ponytail](https://github.com/DietrichGebert/ponytail): trace callers, reuse code, prefer direct flow.

## Data

The well-known names in `known_npm_packages.py` and `known_npm_scopes.py` come from
[npm-high-impact](https://github.com/wooorm/npm-high-impact), MIT License, copyright Titus Wormer.

## nicodeen Changes

This package adapts those ideas into shared skills and a verified Python runtime:

- Codex and Claude Code plugin metadata pointing to the same `skills/` tree
- compact plans at every depth, with review performed by the active agent
- resumable state inferred from files on disk
- deterministic Python helper commands in `scripts/zagrosi_skills.py`
- plan metadata via `NICODEEN_META`; Forge-era `FORGE_META` is still read
- quality profiles, strict gates, SARIF/JSONL export, trace exports, and
  dependency-aware section helpers
- backward-compatible parsing and helper aliases for migrated `deep-*` artifacts

## License

nicodeen is distributed under the MIT License. See [LICENSE](LICENSE).
