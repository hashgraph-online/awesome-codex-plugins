# Security Policy — ChronoVM (Open Proof, Closed Source)

ChronoVM follows an **Open Proof, Closed Source** security model:

- **What is public in this repository:** Typed Python & TypeScript SDKs, thin Remote MCP stdio bridge, 8 runnable Agent Swarm cookbooks, OpenAPI 3.1 schema, and **Open-Proof verification artifacts** (`proofs/VERDICT.txt`, `proofs/SECURITY_PROOFS.md`, `proofs/security_fuzz_results.json`, `docs/SECURITY_WHITEPAPER.md`).
- **What remains proprietary:** The bare-metal KVM VMM (`agentvmm-rt`), zero-ext4 Merkle filesystem (`ChronoFS`), and multi-tenant edge gateway (`chronovm-edge`).

---

## Architecture & Security Boundaries (Split-TCB)

1. **Standard-Rust Edge Plane (`rustc 1.95.0`):** All authentication (`Argon2id`), per-tenant secret encryption (NIST `AES-256-GCM`), Stripe billing, RBAC, per-IP rate limiting, anti-abuse guards (`434` blocked disposable/agent-burner domains + DNS MX + canonical email dedup), and **PostgreSQL 16 `FORCE RLS` across 26 tenant-scoped tables** run in audited Standard Rust. **Zero raw tenant secrets ever reach the VMM.**
2. **Hardware-Isolated Per-Tenant KVM Plane:** Each organization's microVMs execute inside a dedicated OS-jailed hypervisor (`user_ns` + `mount_ns` masking host sockets/secrets + `pid_ns` + `PR_SET_NO_NEW_PRIVS` + `Seccomp:2` + KVM EPT).
3. **Machine-Checked Syscall Contracts (AnTT):** Host volume resolution enforces strict `O_NOFOLLOW` confinement (preventing SyncJack-class symlink escapes), bounded `mmap`/`madvise`/`memcpy` invariants, and FUSE-layer protected path guardrails.
4. **Continuous Adversarial Regression (`159/159` PASS):** Includes `125` Tier-0 Wasm fuzz payloads (`0` 5xx crashes), SSRF blocking to `127.0.0.1`/metadata/PostgreSQL sockets, cross-tenant RLS isolation, and worker proxy spend-cap enforcement (`HTTP 402`).

Full technical whitepaper & verification ledger:
- [Security Whitepaper](https://chronovm.com/docs/security)
- [Open-Proof Formal Verification Ledger](https://chronovm.com/docs/proofs)

---

## Reporting a Vulnerability

Please report suspected security vulnerabilities responsibly by emailing **`security@chronovm.com`** with:

1. Affected endpoint, SDK version, or proof artifact.
2. Minimal reproduction steps or proof-of-concept payload.
3. Expected vs. observed security boundary behavior.

Do **not** open public GitHub issues for undisclosed vulnerabilities. We acknowledge reports promptly and coordinate disclosure after remediation and regression-test coverage are deployed.

---

## Scope & Anti-Abuse

- Automated scanning or multi-account free-tier farming against `https://chronovm.com` is prohibited and automatically blocked by IP/subnet and disposable-email guards.
- For dedicated single-tenant worker nodes, BYOC deployments, or custom security review packages, contact **`enterprise@chronovm.com`**.
