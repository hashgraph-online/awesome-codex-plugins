# Security Policy

## Scope & Threat Model

`sophon-mcp` (`io.github.Sophon-LLC/sophon-mcp` `v1.14.5`) is a **strictly read-only MCP, zero-dependency** Node.js (`>=20`) & pure-Python 3.9+ stdlib MCP server, CLI toolkit, and MIT Agent Skill suite (`17` read-only MCP tools with `--toolset full|core|security` context-diet profiles, `12` prompts, `4` resources, `13` CLI binaries including copy-only `sophon-ooxml-sanitize`):

- **Local-first offline execution**: All PDF, OOXML (`.docx`/`.xlsx`/`.pptx`), copy-only OOXML sanitization, PII/secret scanning, indirect prompt-injection firewalling, safe LLM ingestion preparation, contract redline/comment auditing, lineage tracing, formula-graph verification, cross-document reconciliation, and invisible Unicode scanning run 100% locally offline using built-in runtime modules (`node:fs`, `node:zlib`, `node:crypto`, Python stdlib) with zero network egress.
- **Zero file mutation from MCP**: All `17` exposed MCP tools (including `sanitize_ooxml_for_sharing`, which runs as a pure in-memory byte transform) carry honest `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`, and `openWorldHint: false` annotations, and enforce `additionalProperties: false` unknown-parameter rejection. Local copy-only disk export is provided exclusively via the standalone `sophon-ooxml-sanitize --out <path>` CLI, which refuses in-place overwrite, symlinks, and existing targets without `--force`, using atomic `O_CREAT|O_EXCL|O_NOFOLLOW` + `fsync` + `rename` writes and optional `--if-match <sha256>` optimistic locking.
- **Confused-deputy `file_path` hardening (stdio mode)**:
  - `file_path` is strictly disabled over HTTP and Cloudflare Workers remote transports.
  - In stdio mode, local file reads use single-fd `O_RDONLY | O_NOFOLLOW | O_NONBLOCK` bounded reads, canonicalize symlinks via `fs.realpathSync`, enforce format-specific extensions, block sensitive credential/config/history paths (`~/.ssh`, `~/.aws`, `~/.gnupg`, `~/.kube`, `~/.docker`, `~/.config/gcloud`, `~/.claude`, `~/.cursor`, `~/.gemini`, `~/.codex`, `~/.wrangler`, `Keychains`, `Application Support`, `.env*`, `.npmrc`, `.pypirc`, `.netrc`, `.git-credentials`, `.pgpass`, `*.tfstate*`, `*.tfvars`, `.*_history`, `/etc/shadow`, `/etc/sudoers`, `id_rsa*`, `id_ed25519*`, `*.pem`, `*.key`, `*.p12`, `*.pfx`), and support strict workspace confinement via `SOPHON_MCP_ALLOWED_ROOTS`.
- **Local Streamable HTTP (`--http`) & MCP `2025-06-18` hardening**: Validates `Host` and `Origin` against loopback (`127.0.0.1`, `localhost`, `[::1]`) or explicit `SOPHON_MCP_ALLOWED_ORIGINS`, removes wildcard `*` CORS on local daemon, validates `MCP-Protocol-Version` headers (rejecting JSON-RPC batching when `2025-06-18` is requested), and destroys oversized streams immediately (`413`).
- **Remote Stateless Worker (`https://mcp.cueoffice.ai/mcp`) data handling & abuse protection**:
  - Enforces HTTPS fail-closed (cleartext `POST http://mcp.cueoffice.ai/mcp` returns HTTP `426` before reading body) with HSTS (`max-age=31536000; includeSubDomains`), `workers_dev: false`, strict browser CORS allowlisting on `POST /mcp`, `limits.cpu_ms: 500`, `MAX_HEAVY_DOC_BATCH = 1`, Cloudflare native edge rate limiting (`30 req/min` total RPC, `10 req/min` heavy document tools per IP), credential-in-URL rejection (`400`), and zero application-level document storage (`0` KV/R2/D1/Durable Object/Cache bindings).
  - Infrastructure observability in Cloudflare Workers uses sampled logs (`head_sampling_rate: 0.05`, `invocation_logs: false`) and sampled traces (`head_sampling_rate: 0.01`), recording only known RPC method/tool names and boolean `isError` (errors emit structured `console.error`) — never document bytes, base64 payloads, or extracted text. See [https://cueoffice.ai/privacy](https://cueoffice.ai/privacy) for full infrastructure disclosures. For confidential documents subject to strict residency, GDPR DPA, or SOC 2 boundaries, run `sophon-mcp` locally via `stdio`, `.mcpb`, zero-upload browser tools, or a self-hosted Worker.
- **Fail-closed archive & parser boundaries**:
  - OOXML archives with Zip-Slip path traversal, duplicate ZIP entry shadowing, CD/LFH filename mismatch, CRC-32 mismatch, unsupported compression methods, encryption flags, or >4 MB XML parts fail closed.
  - PDF streams with ISO 32000-1 `#XX` Name hex escapes (`/Filter`, `/FlateDecode`, `/Fl`, `/Encrypt`, `/Subtype`), `\r`/`\n` EOL comments, lone non-hex `<` tokens, PDF 1.5+ compressed `/ObjStm` objects, and ISO 32000-1 §9.10.3 `/ToUnicode` CMap + standard `/Encoding` (`/WinAnsiEncoding`, `/MacRomanEncoding`, `/PDFDocEncoding`, `/StandardEncoding`, `/Differences`) subsetted Type0/CIDFont/Type1/Type3/TrueType fonts are decoded linearly with strict bounds (`MAX_FLATE_STREAMS = 512`, `MAX_CMAPS_PER_PDF = 128`, `MAX_CMAP_MAPPINGS = 16384`, `MAX_BFRANGE_SPAN = 4096`); encrypted PDFs (`/Encrypt`), multi-stage/unsupported filter chains, and rasterized scans without text layers are flagged rather than silently marked clean.
  - **Honest limitations**: Deterministic rule-based PII masking, prompt-injection defanging, and redline/comment hygiene checks operate on supported static document layers only. Non-Flate/multi-stage streams, encrypted PDFs, custom glyph-only fonts lacking both `/ToUnicode` CMaps and standard `/Encoding`, and rasterized image scans without OCR text layers cannot be decoded statically. Extracted document text remains untrusted data, and technical revision hygiene audits do not constitute legal advice or sign-off approval.
- **No external runtime dependencies**: `package.json` and `python/pyproject.toml` ship zero third-party runtime dependencies. Always install via the scoped package `@sophon-llc/sophon-mcp` or pinned GitHub release tags — never install unscoped `sophon-mcp`.

## Supported Versions

| Version | Supported |
| --- | --- |
| `1.14.x` | Yes |
| `1.13.x` | Upgrade to `1.14.x` |
| `<= 1.12.x` | Upgrade to `1.14.x` |

## Reporting a Vulnerability

Please report security issues privately to **feedback@sophoninc.com** (or via [https://cueoffice.ai/support](https://cueoffice.ai/support)) with reproduction steps or a synthetic test fixture. Do not open public issues containing sensitive customer documents. We aim to acknowledge reports within 48 hours and publish fixes promptly.

- **RFC 9116 `security.txt`**: [cueoffice.ai/.well-known/security.txt](https://cueoffice.ai/.well-known/security.txt) · [mcp.cueoffice.ai/.well-known/security.txt](https://mcp.cueoffice.ai/.well-known/security.txt) · [sophon-llc.github.io/.well-known/security.txt](https://sophon-llc.github.io/.well-known/security.txt)
- **Full Security Architecture & Real-World Benchmark Evidence**: [https://cueoffice.ai/docs/security](https://cueoffice.ai/docs/security)
