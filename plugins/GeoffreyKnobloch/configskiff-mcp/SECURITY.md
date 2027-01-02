# Security and privacy

Use the latest release on a trusted local directory. Do not select a shared directory that another user or process can change during conversion. The tool reads entire JSON files to parse them and keeps no database. File and symlink checks are safeguards for ordinary registries, not a sandbox against concurrent changes.

The CLI and stdio server never contact discovered endpoints or run their commands. They do not authenticate to a provider. You must check the domain, tool names, permissions and destination configuration. Matching the input URL only confirms that the entry exists. DNS, ownership and endpoint behavior remain unverified.

Inventory labels may identify your organization. Tool calls, previews and terminal history may be recorded by your client. Use the CLI directly if labels or URLs should stay off a model service. Never include a key, cookie or token in any argument. The web demo uses a fictional example exclusively.

## Report a security issue

Email contact@neant.tv with the subject **ConfigSkiff security** and a minimal synthetic example. Include your version and expected behavior. Keep reports private and omit real configurations, home paths, credentials and logs containing private data.
