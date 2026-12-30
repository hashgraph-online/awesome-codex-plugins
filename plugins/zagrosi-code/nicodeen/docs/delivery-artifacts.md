# Verify a release artifact

Record an artifact when a build produces it. The receipt binds its bytes to a tracked PR's current head or
landing commit, a stage and an environment.

```sh
python3 scripts/zagrosi_skills.py delivery artifact record \
  --pr 42 --sha "$HEAD_SHA" --stage build --environment review \
  --name runtime --file dist/runtime.zip --source builds/42 --actor builder > runtime-receipt.json
```

The receipt holds the file's name, size and SHA-256. Each build gets its own, and recording the same inputs
again keeps the first receipt. `--observed-at`, with a timezone, dates an earlier build.

Send the artifact and the receipt over a channel you trust. The receiver can check them from any folder, without
your repository:

```sh
python3 /path/to/nicodeen/scripts/zagrosi_skills.py delivery artifact verify \
  --receipt runtime-receipt.json --file downloads/candidate.zip
```

A match exits 0 with `matched: true` and `verification: file_bytes`, and a mismatch exits 1 with the size and
digest it saw. The cited source, not the receipt, says who built it.

## Container images

Use the registry's digest, `sha256:` and 64 lowercase hexadecimal digits, with the repository name when it
matters. A receipt with a name matches both, and a bare digest only the digest.

```sh
python3 scripts/zagrosi_skills.py delivery artifact record \
  --pr 42 --sha "$LANDING_SHA" --stage deploy --environment production \
  --name payments --image "registry.example/payments@$PUBLISHED_DIGEST" \
  --actor release-job --source promotions/42 > image-receipt.json
python3 scripts/zagrosi_skills.py delivery artifact verify \
  --receipt image-receipt.json --image "registry.example/payments@$DEPLOYED_DIGEST"
```

A match reports `verification: reported_reference`: it compares two references you supplied, offline. A
deployment still needs its own [observation](delivery.md#record-what-happened).

## Find a receipt

`delivery status --pr 42 --environment production` lists that environment's receipts, and without the
environment all of them. A receipt from an earlier revision reads as stale. Two builds of one commit can both be
current, so pick by digest and source.
