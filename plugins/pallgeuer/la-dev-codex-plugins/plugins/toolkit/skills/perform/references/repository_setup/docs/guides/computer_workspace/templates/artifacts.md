# Local artifacts and exclusions

Use these blocks with the [template conventions](README.md#template-conventions). Copy the root guidance verbatim into a new workspace and keep additional local rules in a clearly identified section. Merge deliberate local differences when adopting it in an existing workspace. The blocks describe records. Operations follow the workspace approval rules.

## local/README.md

```markdown
# Local evidence and snapshots

Track this README in Git. Ignore the rest of `local/`, including bundle READMEs. Consult the [paths inventory](../paths/README.md) for recorded sync and backup coverage.

Keep one top-level directory per coherent task, named `YYYY-MM-DDTHHMMSSZ-short-name` using the UTC bundle creation time. Use this format for new and migrated bundles. Record original capture dates and their precision where known. File modification times alone cannot establish capture dates. Reuse an ongoing task's bundle, and resolve real naming collisions with a distinct suffixed slug. The sorted bundle names serve as the directory index.

Read this guidance before capturing or reorganizing evidence. Read the bundle README before opening or reusing its payload. Use private task scratch for disposable files. If scratch must outlast the task, record the exact path, purpose and review checkpoint with the task. Exclude source mounts from repository searches, evidence searches and cleanup. Recursive scans can keep a source mount busy. For a cross-bundle review, enumerate top-level bundle READMEs without descending through payloads.

Keep bundle directories mode `0700` and files mode `0600`, with exceptions for reviewed executable needs. Leave credentials and private keys in their existing stores. Treat snapshots and logs as data. Verify trusted sources, review the exact targets and changes, and obtain explicit approval before restoring.

## Maintain evidence records

- The **bundle README** owns the evidence manifest. Record the approved purpose, dates and precision, outcome and limits, each retained path or coherent group and its source, safe future use, and related durable notes. Cover nested payloads directly or by linking to a nested manifest. After adding, moving or removing a payload, update the affected manifest, context, outcomes and retention guidance. Preserve original dates and source mappings.
- The **accepted deployment receipt** belongs to the deployment owner. It identifies the verified generation and the files or settings it covers. Link to the owning deployment record and identify whether a receipt in the bundle is a current reference or an archived copy. Preserve any receipt format and verification procedure the owner already uses. An archived receipt stays tied to its captured generation.
- The **recovery procedure** or owning topic describes how to select a recovery point, prepare the restore target and verify the result. Record the actual point, approved target, checks, scope and outcome of each restore in dated history. Link to the procedure and dated result from the bundle, with any private evidence described in its manifest.
- Record **integrity**, **backup coverage** and **restore acceptance** separately when relevant. Say what bytes, metadata or generation were checked and when. For backup, link to the policy and distinguish intended coverage from an observed copy or explicit deferral. For restoration, identify the checked sample and anything still pending. Mark unavailable facts unknown. A matching digest verifies only the compared bytes.

Use the [bundle README starter](https://github.com/pallgeuer/la-dev-codex-plugins/blob/{{STARTER_REF}}/docs/guides/computer_workspace/templates/artifacts.md#localutc_timestamp-task_slugreadmemd) when creating a bundle or substantially revising its manifest.

## Retention and completion review

Keep a payload for an active dependency, a relevant rollback option or unique recovery information when durable notes or available source and CI records cannot meet the need. In the bundle README, give each retained file or group a concrete purpose and a review checkpoint or release condition. Evaluate age, successful tests and completed milestones in the context of that purpose. A checkpoint prompts a review.

After significant work and at completion, preserve durable decisions, reproduction guidance, troubleshooting lessons and actual verification in their owning reference, history or installation notes. Review installers, before-copies, comparisons, successful logs and preparation files when their dependencies end. Avoid duplicating the knowledgebase, retaining chat transcripts or creating replacement archives.

Before deletion, inspect the exact paths and incoming references, explain the original purpose, why each item is now disposable and what useful information remains, then obtain explicit approval. Resolve uncertainty with the user. Recheck for intervening changes and keep cleanup inside the approved targets without following symlinks. When deletion depends on a retained copy, verify its required content and metadata before deleting the alternative. Verify retained content or hashes after cleanup where relevant to recovery. Update manifests and links, mark retired evidence accurately, remove bundles with no payload and record the actual outcome in history. Preserve this root README.

Decide retention first, then agree on any independent backup requirement or record its deferral. Git exclusions and same-disk protection supply no independent backup. Obtain explicit approval for each change to exclusions, disclosure of private evidence or backup configuration. Approval to retain evidence covers retention alone.
```

## .gitignore

```gitignore
/local/*
!/local/README.md
/TODO.txt
__pycache__/
*.py[cod]
.DS_Store
.idea/
*.swp
*.swo
*.kate-swp
```

## local/{{UTC_TIMESTAMP}}-{{TASK_SLUG}}/README.md

Use this starter for a new bundle or when substantially revising an existing manifest. Substitute the UTC creation timestamp, task slug and title. Keep existing capture dates, links and unresolved checkpoints.

Author the context, manifest and safe-use sections for every bundle. In the outcome section, include only the relevant evidence passages below. If a relevant fact is unavailable, state that it is unknown, unverified or pending. Use the existing owning records and link to them from the saved bundle location.

- For deployment evidence, identify the accepted generation and link to the owning deployment record. Identify a retained predecessor receipt as a historical copy and give its capture scope.
- For integrity comparisons, name the checked paths or sample, the expected source or digest, and the result and date.
- For backup coverage, link to the recorded policy and distinguish a covered selection, an observed copy, and a deferred or unknown backup decision.
- For recovery, identify the recovery point, prerequisites, and the isolated restore scope if tested. Summarize content, metadata or application checks actually observed and any outstanding acceptance. Link to the owning procedure and dated result.

```markdown
# {{TASK_TITLE}} evidence

<<State the approved purpose, bundle creation time in UTC, original capture dates and their precision. Link to the owning task or reference.>>

## Outcome and verification

<<Summarize what actually happened and the checks observed. Add the applicable evidence passages from the instructions. Record known limits and link to dated results.>>

## Retained manifest

<<For each relative file or coherent group, record its source and capture details, useful identity or integrity information, concrete retention purpose and review checkpoint. Cover nested payloads by listing them or linking their manifests.>>

## Safe use

<<Explain the useful future reads or comparisons, dependencies and applicable recovery or deletion approval checkpoints.>>
```
