# Jenkins operation safety

English | [简体中文](safety.zh-CN.md)

Read before any external write or build trigger.

| Risk | Examples | Required behavior |
|---|---|---|
| R0 Read | status, config read, logs, metadata | May run automatically within scope |
| R1 Additive | known test build, non-sensitive artifact upload | Confirm job policy and record correlation data |
| R2 Mutating | job/node/env update, cordon | Produce plan and verify current revision |
| R3 Destructive | delete, overwrite, cancel, restart, production deploy trigger | Obtain explicit confirmation for exact target and expected revision |
| R4 Admin code | Script Console, arbitrary node/controller execution | Disabled by default. Require explicit authorization for one operation and a full audit |

Risk depends on effects. `POST /job/deploy-production/build` can release software or destroy infrastructure. Read job metadata, parameters and project policy first. Use a higher risk level when effects are unknown.

## Secret rules

- Accept secrets only through environment variables, stdin or protected files.
- See [Jenkins authentication](authentication.md) for Windows defaults.
- Never assign literal passwords or tokens in model-visible commands. Even environment assignments can enter command history.
- Reuse approved protected credentials where suitable. Creating, rotating or revoking API tokens requires explicit approval. Avoid issuing one per agent or task.
- Report credential metadata such as ID, type, scope and description. Never retrieve or return secret values.
- Keep tokens, cookies, crumbs, passwords, private keys and secret file contents out of plans, diffs, logs, fixtures and errors.
- Redact JCasC exports before sharing with a model. Withhold the export if redaction is uncertain.
- `job export --sensitive-output` and recovery snapshots contain raw XML and may include sensitive configuration. Use only a user-designated private directory. Check the parent ACL on Windows. Never send these files to the model or Git. Generic redaction cannot identify every application secret.

## Script Console

`/script` and `/scriptText` can read controller files, decrypt credentials, modify security settings and run arbitrary node code. Consider curated scripts with a manifest, fixed parameters and JSON output only when official APIs, declarative configuration, the official CLI and controlled diagnostic pipelines are insufficient. Treat arbitrary Groovy as R4.

See [Jenkins Script Console documentation](https://www.jenkins.io/doc/book/managing/script-console/).
