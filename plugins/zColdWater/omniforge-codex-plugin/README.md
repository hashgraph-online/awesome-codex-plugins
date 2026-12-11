# OmniForge Launch Audit — Codex & AI Assistant Plugin

**Read-only pre-launch security, email deliverability, domain/USPTO trademark, and `/llms.txt` audit plugin** bundling 4 `SKILL.md` workflows and a zero-auth Streamable-HTTP MCP connector (`https://api.shipbastion.com/mcp`).

## Capabilities

- **Web & Supabase RLS Security (`vibeshield-security-audit`)**: Unpack Next.js/Vite client bundles for exposed credentials, verify Supabase Row-Level Security & Firebase rules, and audit CSP/HSTS headers ([Free 6-Phase Cloud Scanner](https://shipbastion.com/?ref=gh-codex-plugin) · [$2 Single-App Fix Unlock](https://shipbastion.com/#pricing)).
- **Email Deliverability & DMARC (`spf-dmarc-deliverability-audit`)**: Count recursive RFC 7208 10-lookup SPF chains, verify DKIM public keys, and enforce DMARC `p=reject` ([Free 6-Phase DNS Trace](https://inbox.shipbastion.com/?ref=gh-codex-plugin) · [$2 Flattened SPF/DMARC Unlock](https://inbox.shipbastion.com/#pricing)).
- **78-TLD Domain & USPTO Check (`brand-domain-trademark-audit`)**: Live RDAP, aftermarket NS detection, public dev handles, and USPTO wordmarks ([100% Free Forever](https://brand.shipbastion.com/?ref=gh-codex-plugin)).
- **AI Search & `/llms.txt` (`llms-txt-citation-readiness`)**: Validate `/llms.txt`, 10 AI search crawlers in `robots.txt`, and Schema.org JSON-LD ([Free Side-by-Side PK](https://cite.shipbastion.com/?ref=gh-codex-plugin) · [$2 Fix Kit](https://cite.shipbastion.com/#pricing)).

## Security & Privacy

Strictly read-only public DNS, RDAP, and HTTP header/bundle checks. Zero API keys required. See [SECURITY.md](./SECURITY.md).

## License

MIT © OmniForge Studio
