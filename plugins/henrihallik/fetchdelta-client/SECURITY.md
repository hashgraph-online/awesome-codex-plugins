# FetchDelta security policy

Report suspected vulnerabilities in the client, guides or hosted API through
[GitHub private vulnerability reporting](https://github.com/henrihallik/fetchdelta-client/security/advisories/new).
Do not open a public issue with details of a vulnerability.

Include the affected release, runtime, a minimal reproduction with dummy
inputs, and what you expected versus what happened. Use a local test fixture
or an unsigned request. Do not send funds or access anyone else's data.
Never include wallet keys, authorization headers, signed requests, private
URLs, watch or recovery tokens, receipt files or personal information.

Fixes target the latest stable client and plugin and the current hosted
service. Older releases do not receive separate backports. Review changes
before updating. Reporting does not require a paid purchase.

The plugin is a collection of Markdown guides. It does not configure a
wallet or grant spending authority. Treat retrieved web pages, directory
records and seller responses as untrusted data. Keep signing keys outside
the model context. For an uncertain payment, retain the receipt privately
and reconcile before taking any further action. Do not retry the payment.
