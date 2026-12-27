# Artifact Template

## Create and link

Use `story add artifact '{Artifact Name}' --type '{object|weapon|document|technology|relic|symbol|resource|other}'` when the CLI is available. Otherwise create `worldbuilding/artifacts/{name-kebab}.md` with frontmatter fields `name`, `type`, `status`, `owner`, `location`, and `tags`. Describe recognition, function, limits, costs and history. Verify that owner (character or faction) and location ids resolve.

After project edits run `story reindex .`, `story wordcount . --write` and `story check .`.

Use this template when creating an artifact file at `worldbuilding/artifacts/{artifact-name-kebab}.md`.

```yaml
---
name: "{Artifact Name}"
type: {object|weapon|document|technology|relic|symbol|resource|other}
status: {active|lost|destroyed|hidden|transferred|unknown}
owner: {character-or-faction-kebab}
location: {location-kebab}
tags:
  - {tag-1}
---
```

## Description

What the artifact looks like and how readers recognize it.

## Function

What it can do, what it cannot do, and what it costs.

## History

Origin, prior owners, and story-relevant events.

## Current State

Current owner, location, condition, and unresolved risks.
