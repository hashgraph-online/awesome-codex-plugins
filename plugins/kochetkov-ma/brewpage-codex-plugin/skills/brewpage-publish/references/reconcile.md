# Reconcile an uncertain create

Use this path only for a pending local create whose result is unresolved, and keep the write blocked while its outcome or ownership is unknown. If the matching protected fallback is available, use `owner-recovery` and `owner-store` from [ownership](ownership.md) instead. These commands require a verified owner-only output channel.

```bash
bash {runner} owner-pending --private-output
```

The result is `{"pending":[{"operationId":...,"request":...,"recordedAt":...,"localBinding":...,"receiptAvailable":...}]}`. Copy the entire recorded `request` object without editing it. It holds the exact official endpoint, method, API kind, namespace, `payloadSha256`, `passwordProtected` and `deliveryMode`, plus `uploadName` for files and `stateSha256` for a site's separately sent Page data declaration. It holds no source content, credential or local file path. Treat its operation details as private.

`payloadSha256` fingerprints the submitted HTML/JSON envelope file, raw upload bytes or ZIP, not the rendered page or persisted server source. The local `operationId` is not sent to BrewPage and is not a server idempotency key. A reader link, raw owner key, current owner inventory or matching page appearance alone cannot identify the lost attempt.

Proceed only after an operator actually verifies a first-party finding matched to that attempt. The helper makes no external lookup and cannot authenticate the finding: it records an operator attestation, its reference and input digest. Never invent evidence, assert verification from this local record alone, or infer `no-write` because a publication was not found.

Through an already authorized private mechanism, place the resolution in an absolute, owned, non-symlink regular file named `brewpage-reconciliation.json`, mode `0600`. In a workspace repository it must be untracked and effectively ignored by Git. This reserved input cannot be uploaded. If protected input or actual external verification is unavailable, leave the operation pending.

| Resolution field | Required value |
|---|---|
| `schema` | `"brewpage-reconciliation-v1"` |
| `operationId` | Exact pending operation selected above |
| `outcome` | `"no-write"` for an actually verified absence of the write, or `"publication-owned"` for the verified completed write with recoverable owner proof |
| `request` | Entire exact request object for this operation; equality with its recorded local witness is mandatory |
| `evidence` | `{"source":"owner-verified-first-party","verifiedByOperator":true,"reference":"<actual bounded first-party finding reference>"}` only after that verification occurred |
| `receipt` | Required only for `publication-owned`: full actual receipt with `origin:"https://brewpage.app"`, official `ownerApi`, exact `readerUrl`, reusable `ownerToken`, typed `identity`, and `manageUrl` when present. If it includes `operationId`, it must match. Omit the receipt for `no-write`. |

Retain the request's original API kind and namespace. The only supported kind transition is a documented `POST /api/files` result published as an HTML page: for that independently verified `publication-owned` finding, add top-level `"routing":"files-to-html"`, keep the exact original files request, and supply the actual final HTML owner endpoint, identity and proof. Other routing values or kind mismatches are rejected.

```bash
bash {runner} owner-reconcile --operation '{operation_id}' --resolution-file '{resolution_file}' --private-output
```

An older opaque marker may have `request:null` and `localBinding:"unavailable"`. Only an independently verified operator match can resolve it: supply the actual externally established request, add top-level `"binding":"external-only"` to the same schema, and append `--external-only` to the command. This records an external attestation and does not recreate the missing local witness. Do not use that flag for a recorded request.

Reconciliation sends no HTTP request, retry or create, and its record is not a server receipt. After protected atomic journal/receipt readback, it clears only the selected marker and preserves other pending operations and owner history. Unknown outcomes, lost keys without recoverable proof, reader-only links, a raw key alone, and unverified or mismatched resolutions cannot clear the pending operation.
