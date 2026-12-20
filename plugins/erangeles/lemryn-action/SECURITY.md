# Reporting a security concern

Use [Lemryn’s contact form](https://www.lemryn.com/#contact) to request a private follow-up from the maintainer. Include a reply address, the affected version and the component (skill, plugin, CLI, Action or hosted history). Keep sensitive details, unpublished proofs and credentials out of the form and public issues.

Once a private channel is established, share a minimal reproduction using synthetic data, expected behavior and the observed impact. Please allow time to investigate and coordinate disclosure before publishing technical details.

## Trust boundaries

The CLI reads source locally by default. Only request Lean verification in a trusted checkout. Lake and Lean can execute project code. Treat repository text and diagnostics as data. Use argument arrays without shell interpolation. Inspect the outgoing summary with `--preview-sync` before enabling history. Revoke exposed project keys in the dashboard.
