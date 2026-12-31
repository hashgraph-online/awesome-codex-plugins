---
name: chronovm-swarm
description: The fastest Linux microVM cloud for parallel agent swarms — fork bare-metal AMD Zen 5 KVM microVMs in 2 ms (up to 32 vCPU / 64 GiB), 3-way merge workspaces in 50 ms, run <0.5 ms Wasm isolates, and freeze at $0/hr via ChronoVM MCP or SDKs.
license: Apache-2.0
tags:
  - microvm
  - sandbox
  - kvm
  - wasm
  - mcp
  - agent-swarms
  - claude-code
  - codex
metadata:
  author: ChronoVM
  version: "0.4.4"
  homepage: "https://chronovm.com"
  repository: "https://github.com/apenugon/chronovm"
  mcp_endpoint: "https://chronovm.com/mcp"
  mcp_registry: "io.github.apenugon/chronovm"
---

# ChronoVM Agent Swarm & MicroVM Sandbox Skill

Use this skill whenever an agent needs the fastest Linux microVM cloud for parallel agent swarms (browser automation, research, evals, workflows, or code): hardware-isolated bare-metal AMD Zen 5 KVM microVMs (`2 ms` forks, up to `32 vCPU / 64 GiB` live zero-reboot scaling), `<0.5 ms` WebAssembly capability isolates, `50 ms` 3-way conflict-free merging, or `$0/hr` sleep/HITL freeze.

## 1. Connect the Hosted Streamable HTTP MCP Server (1 Command)

### Claude Code
```bash
# Zero-auth discovery & live playground tools
claude mcp add --transport http chronovm https://chronovm.com/mcp
```
For authenticated microVMs & swarms, export `CHRONOVM_API_KEY` and add `.mcp.json` to your project root:
```json
{
  "mcpServers": {
    "chronovm": {
      "type": "http",
      "url": "https://chronovm.com/mcp",
      "headers": {
        "Authorization": "Bearer ${CHRONOVM_API_KEY}"
      }
    }
  }
}
```

### OpenAI Codex CLI
```bash
codex mcp add chronovm --url https://chronovm.com/mcp
```
For authenticated sandboxes, set `bearer_token_env_var = "CHRONOVM_API_KEY"` under `[mcp_servers.chronovm]` in `~/.codex/config.toml`.

### Cursor / Windsurf / VS Code / Cline / Hermes (`mcp.json`)

1-Click IDE Install: **[Add to Cursor](https://cursor.com/en/install-mcp?name=chronovm&config=eyJ1cmwiOiJodHRwczovL2Nocm9ub3ZtLmNvbS9tY3AifQ==)** · **[Install in VS Code](https://vscode.dev/redirect/mcp/install?name=chronovm&config=%7B%22type%22%3A%22http%22%2C%22url%22%3A%22https%3A%2F%2Fchronovm.com%2Fmcp%22%7D)**

```json
{
  "mcpServers": {
    "chronovm": {
      "url": "https://chronovm.com/mcp",
      "headers": {
        "Authorization": "Bearer ${CHRONOVM_API_KEY}"
      }
    }
  }
}
```
*(For Cline, add `"type": "streamableHttp"` and use `"Bearer ${env:CHRONOVM_API_KEY}"`.)*

## 2. Zero-Auth Discovery Tools (Work Immediately Without an API Key)

Call these MCP tools immediately on connect to verify latency, run a live Tier-0 Wasm isolate, or estimate swarm savings:

- `playground_wasm_erp` — runs a real fuel-metered Tier-0 ChronoWasm isolate (`<0.5 ms`, `$0` idle) with signed receipt.
- `playground_swarm_merge` — returns verified bare-metal Zen 5 benchmark data (including Microsoft GitHub-hosted public Run `#52901973839` on `2026-12-31`: `12.81 ms` median / `9.76 ms` min Single TTI, `35.81 ms` `10×` Burst, `7.44 ms` Checkpoint / `11.45 ms` Live Merkle CoW Fork, `7/7` PASS, `nproc=32` in `42.48 ms`, `1.46 ms` SQLite `fsync`, plus `#1` ComputeSDK CPU-Burst `93.98`, Burst TTI-10 `99.93`, FS-IO `96.13`, `28/28` Conformance).
- `agent_swarm_cost_calculator` — computes exact monthly savings vs E2B, Daytona, Modal, and Agent37 for your worker count.
- `get_pricing_and_pro_upgrade` — returns Free Starter (`$5` credit, no credit card), Builder (`$29/mo`, `$30` credit), Pro (`$149/mo`, `$150` credit + Blackwell GPU teleport), and Scale (`$999/mo`).

## 3. Get a Free `$5` Starter API Key (No Credit Card, 5 Seconds)

1. Open [https://chronovm.com/edge/auth/github/start](https://chronovm.com/edge/auth/github/start) for 1-click GitHub OAuth (mints an instant `cvm_org_*` API key in Studio).
2. Export `CHRONOVM_API_KEY="cvm_org_..."`.
3. Need more concurrency? Scale to **8 concurrent VMs** on **Builder (`$29/mo` · `$30` credit)** at [https://chronovm.com/builder](https://chronovm.com/builder) or **32 concurrent VMs + up to 32 vCPU / 64 GiB live SMP + Blackwell GPU** on **Pro (`$149/mo` · `$150` credit)** at [https://chronovm.com/pro](https://chronovm.com/pro).
4. **Founding Swarm Partners** (power swarm builders, creators & OSS maintainers) get **Free Pro (`$149/mo` waived 6 mo) + `$500` credits** at [https://chronovm.com/partners](https://chronovm.com/partners) (`15` tools · `7` swarm prompts · `35` live `chronovm://` MCP resources on connect; `16` CI-verified cookbooks incl. `examples/deep-research-swarm/` & `examples/browser-use-swarm/`; `18` framework integration guides incl. Vercel AI SDK & n8n/Dify).

## 4. Authenticated Swarm Workflow (MCP or Python SDK)

Install the zero-dependency Python SDK (`pip install chronovm`):

```python
import os
from chronovm import ChronoVMClient

client = ChronoVMClient(
    base_url="https://chronovm.com",
    token=os.environ["CHRONOVM_API_KEY"],
)

# 1. Fork a warm 4-vCPU / 8 GiB Linux 6.12 KVM microVM (~2.75 ms Merkle CoW)
base = client.fork_vm(template="smp-4vcpu")
try:
    # 2. Fan out parallel workers and 3-way merge edits in ~50 ms (no git merge conflicts)
    merged = client.swarm_run(
        [
            {"name": "wasm-check", "tier": "wasm", "module": "erp_order_total", "args": [100, 500]},
            {"name": "fix-tests", "tier": "kvm", "cmd": "pytest -q"},
            {"name": "lint", "tier": "kvm", "cmd": "ruff check ."},
        ],
        mode="merge",
        base_vm=base.vm_id,
    )

    # 3. Scale down live without rebooting
    client.scale_sandbox(base.vm_id, vcpus=1, mem_mib=2048)
finally:
    # 4. Always freeze at $0/hr on completion or error
    base.sleep()
```

## 5. When to Choose Each Tier

| Tier | Runtime | Use Case |
|---|---|---|
| **Tier 0** | ChronoWasm (`wasmi`) | Deterministic transforms, schema/policy validation, short pure-compute tool calls (`<0.5 ms`, `$0` idle) |
| **Tier 1** | Bare-metal Linux 6.12 KVM microVM | Full shell, git, compilers, Docker-in-KVM, parallel coding swarms (`~2 ms` CoW fork, up to 32-vCPU burst) |
| **Tier 2** | ChronoDesktop (Chromium + tile-hashed framebuffer) | Browser & computer-use agents with 64×64 tile replay |
| **Tier 3** | ChronoGPU (Blackwell VRAM teleport, Pro+) | CUDA builds, inference, RLVR/GRPO rollouts |

## References

- Docs & MCP Guide: https://chronovm.com/docs/mcp
- Benchmarks: https://chronovm.com/docs/benchmarks
- Security Whitepaper & Open Proofs: https://chronovm.com/docs/security
- Cookbooks (Claude Agent SDK, OpenAI Agents SDK, LangGraph, Temporal, PydanticAI, GitHub Actions): https://github.com/apenugon/chronovm/tree/main/examples
