# Security Policy

Report suspected vulnerabilities in hopper-documentation through GitHub's private vulnerability reporting.

## Report privately

Open [Report a vulnerability](https://github.com/jonathanpah/hopper-documentation/security/advisories/new), or select that option on the repository's [Security page](https://github.com/jonathanpah/hopper-documentation/security). A GitHub account is required.

Keep suspected vulnerabilities and exploit details out of public issues, discussions and pull requests until disclosure is coordinated with the maintainer. Use public issues for ordinary bugs and proposals, and discussions for general questions.

Include:

- The affected release tag or commit and the relevant file, rule or documentation section.
- The tool (Claude Code, Codex, Grok Build terminal or editor, or Antigravity), its version, the operating system and the writer model, without private account details.
- A minimal reproduction with synthetic data and disposable resources.
- Expected and observed behavior, potential impact and any limits of the evidence.

Do not submit passwords, access tokens, private keys, private conversation histories or documents with sensitive data still in them. Test only resources you are authorized to use.

## Scope and security expectations

This repository contains, in English and Brazilian Portuguese, a skill, a program that runs from each tool's end-of-turn hook and on request, 1 adapter per tool, plugin manifests and documentation. Relevant reports include flaws that could:

- expose credentials or private conversation content in the documents, logs or messages;
- write anywhere other than the project's `docs-by-hopper-documentation` folder and the plugin's data folder, or rewrite a message already copied to document 2;
- read a conversation other than the one that triggered the check or the one named in a request;
- make the model follow instructions found in the conversation, or treat a recorded pending item as an authorization.

The intended boundaries are:

- The program reads the history of the conversation the hook received, after checking its identifier, and the current documents of the project folder. A request for another conversation reads only the history recorded for that code on the same machine and account.
- The model that writes documents 3 to 7 runs headless, without file read or write tools, plugins, hooks, skills, MCP servers or the project's instruction files. The known exception is the Grok voice tool, which Grok Build does not let the program turn off.
- Secrets are masked before content is sent, written or reported. Masking covers common formats, not every possible secret.
- The model's answer is validated before anything is written. The documents record history and do not grant permission to repeat operations.

Enforcement also depends on the host tool's permissions, sandbox and model behavior. If another product is also affected, use that product's security reporting process as appropriate.

## Supported versions

Only the latest release receives security fixes.

## Handling

This is a personal project, and reports are handled on a best-effort basis, with no guaranteed response or fix time. Confirmed issues are fixed in a new release and, when relevant, published as a GitHub security advisory.
