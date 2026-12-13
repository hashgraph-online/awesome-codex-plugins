# Faction Template

## Create and link

With CLI choose a type from the template below and run `story add faction '{Faction Name}' --type '{type}'`. Otherwise create `worldbuilding/factions/{name-kebab}.md` with frontmatter fields `name`, `type`, `status`, `members`, `locations`, and `tags`. Record purpose, ideology, resources, territory, conflicts and pressures. Verify members and locations.

After project edits run `story reindex .`, `story wordcount . --write` and `story check .`.

Use this template when creating a faction file at `worldbuilding/factions/{faction-name-kebab}.md`.

```yaml
---
name: "{Faction Name}"
type: {family|guild|government|military|religion|company|community|criminal|other}
status: {active|hidden|declining|defeated|disbanded|unknown}
members:
  - {character-kebab}
locations:
  - {location-kebab}
tags:
  - {tag-1}
---
```

## Purpose

What this faction wants and why it exists.

## Power Base

Resources, influence, territory, legitimacy, secrets, rituals, or leverage.

## Members

Important members and their roles.

## Conflicts

Internal divisions and external opposition.
