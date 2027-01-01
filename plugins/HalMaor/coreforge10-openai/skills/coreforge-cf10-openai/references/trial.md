# CoreForge 10 desktop trial

CF10-TERMS-EULA-1.3 Rev 3 · [Terms](https://coreforge10.com/terms/) · bundled EULA.md SHA-256
4083c475376b1ea75894bb079a976debe7eabc68cfd74f032cbc7765d4415342

Confirm the user authorized installation or use on this computer. The installer or first eligible tool call can start one machine-bound 14-day trial for both desktop engines. No card, charge or auto-renewal. Billing and paid changes require the human owner. Set CF10_NO_AUTO_TRIAL=1 before install and in the client environment to opt out, or CF10_SETUP_EXISTING=1 for existing access.

The engine processes files locally. Registration uses the Licensing Hub, device hash, client, agreement and technical activation details. Email is optional via CF10_TRIAL_EMAIL or local --email. Never request keys or verification secrets in chat. Client IDs identify software, never a human signature.

On 3.2 run cf10 trial even over SSH. For manual approval use cf10 trial --handoff --wait when /approve/ is available. For MCP use status trial.action=handoff then resume. A browser failure is not permission to switch paths. Revoke with cf10 trial --revoke or cf10-db trial --revoke. Check both local and Hub revocation. Use account recovery for expired, suspended or invalid access.

The 3.2 engine requests a signed lease directly. For 3.1.4–3.1.6 only, the bridge can retry a confirmed missing-license refusal once after local verification and trial activation. Legacy activation passes the temporary key as a process argument, observable to local process monitors. Use the opt-out and upgrade on shared machines. Upgrade to 3.2 for CLI revocation. Do not repeat an unconfirmed write.
