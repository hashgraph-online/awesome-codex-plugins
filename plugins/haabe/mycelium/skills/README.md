# Skills — Reusable Agent Operations

Skills are composable operations the agent can perform. Each skill is a structured prompt with a defined workflow, inputs, outputs, and theory citations. They are invoked with `/skill-name` (e.g., `/interview`, `/threat-model`, `/dora-check`).

Every skill lives in its own directory with a `SKILL.md` file that defines the complete workflow.

## Skills by Phase

### Getting Started
| Skill | What It Does |
|-------|-------------|
| `/start` | One command from "plugin installed" to a brief on your idea: combines `/setup` and `/interview` — the recommended entry point for first-time users |
| `/setup` | First-run setup: creates the project-state directories and minimal starter files (idempotent) |
| `/adopt` | Bring Mycelium into a project that already has code: drafts what the codebase can establish and names what it cannot |
| `/import` | Bring work done before Mycelium into the project from an intake file (`mycelium.intake/v1`) another tool wrote |
| `/intake-status` | Say what became of an item brought in by `/import`, by its external reference (read-only) |
| `/migrate-from-legacy` | Migrate a project from the legacy install (npx-degit) to the plugin install (idempotent) |
| `/ping` | Smoke-test that the plugin loaded correctly; not for normal end-user use |
| `/interview` | Structured product discovery interview for new projects |
| `/purpose-properties` | Derive the binding properties your why/how/what impose on everything below them |
| `/define-done` | Pin a measurable, outcome-based Definition of Done for a diamond |
| `/diamond-assess` | Evaluate current diamond state and recommend next action |
| `/diamond-progress` | Progress a diamond through phases with full gate validation |

### Discovery (L0-L2)
| Skill | What It Does |
|-------|-------------|
| `/jtbd-map` | Map Jobs to Be Done (Christensen) |
| `/user-interview` | Conduct a user interview with bias-aware question design |
| `/user-needs-map` | Map user needs (Allen) |
| `/ost-builder` | Build an Opportunity Solution Tree (Torres) |
| `/wardley-map` | Create or update a Wardley Map for strategic landscape |
| `/cynefin-classify` | Classify problem domain using Cynefin (Snowden) |
| `/mocked-persona-interview` | Test assumptions with a simulated persona interview |
| `/handoff` | Generate structured materials for offline human tasks |

### Solution Design (L3)
| Skill | What It Does |
|-------|-------------|
| `/gist-plan` | Create a GIST plan (Goals, Ideas, Steps, Tasks) |
| `/ice-score` | Score solutions using ICE (Impact, Confidence, Ease) |
| `/assumption-test` | Design and run lightweight assumption tests |
| `/service-check` | Evaluate against Downe's 15 Good Services principles |
| `/usability-check` | Evaluate against Nielsen's 10 usability heuristics |

### Delivery (L4)
| Skill | What It Does |
|-------|-------------|
| `/delivery-bootstrap` | Bootstrap a delivery diamond with JiT tooling |
| `/preflight` | Pre-task safety check (corrections, secrets, scope) |
| `/reflexion` | Implement → validate → self-critique → retry loop |
| `/definition-of-done` | Executable DoD checklist for delivery completion |
| `/dora-check` | Measure DORA metrics (deployment frequency, lead time, CFR, MTTR) |
| `/threat-model` | STRIDE-based threat modeling |
| `/security-review` | Security review against OWASP top 10 |
| `/privacy-check` | Privacy assessment (GDPR/Privacy by Design) |
| `/a11y-check` | Accessibility audit |

### Market (L5)
| Skill | What It Does |
|-------|-------------|
| `/launch-tier` | Classify launch tier and readiness |
| `/metrics-detect` | Auto-detect available metric sources |
| `/metrics-pull` | Pull and normalize metrics from all configured sources |

### Health and Quality (Cross-Cutting)
| Skill | What It Does |
|-------|-------------|
| `/bvssh-check` | Better/Value/Sooner/Safer/Happier assessment (Smart) |
| `/bias-check` | Pre-research and pre-decision bias review |
| `/devils-advocate` | Challenge assumptions and play devil's advocate |
| `/feedback-review` | Health check across all feedback loops |
| `/canvas-health` | Lint canvas for missing fields, stale confidence, orphaned refs |
| `/canvas-sync` | Sync canvas between repos |
| `/canvas-update` | Update a canvas file with new evidence |
| `/log-evidence` | Log evidence from human tasks back into canvas |
| `/corrections-audit` | Audit corrections.md for recurring patterns |
| `/friction-log` | Draft a short account of where USING Mycelium was confusing, for the user to edit and choose whether to send (Hoskins) |
| `/retrospective` | Structured retrospective after delivery |
| `/regulatory-review` | EU AI Act and regulatory compliance check |
| `/team-shape` | Assess team topology (Skelton & Pais) |
| `/harms-check` | Surface design-level harm to users: dark/deceptive patterns and foreseeable misuse (NUDGE, not a block) |
| `/xai-check` | Explainability (XAI) audit for products containing AI components |
| `/wiring-contract` | Derive the project's own integration conventions from the code, draft them as a wiring contract, and hold new work to it |

### Render (Read-Only)
| Skill | What It Does |
|-------|-------------|
| `/render` | Dispatcher for the render fleet: routes intent to a specialist or lists what is renderable |
| `/diamond-render` | Render `diamonds/active.yml` as the decisions each diamond has recorded |
| `/ost-render` | Render `opportunities.yml` as a diagram or structured list |
| `/cycle-render` | Render `cycle-history.yml` as a Gantt chart and outcome pie |
| `/receipt-render` | Render a completed diamond's work as a shareable one-page work receipt |

### Framework Operations
| Skill | What It Does |
|-------|-------------|
| `/framework-health` | Quarterly framework self-assessment |
| `/eval-runner` | Run evaluation scenarios against the framework |
| `/fan-out` | Parallel exploration with worktree-isolated agents |
| `/prompt-optimizer` | A/B test and optimize framework prompts |
| `/theory-fidelity` | Audit whether the theories a project claims are faithfully operationalized |
| `/scaffold-cost-check` | Measure Mycelium's own scaffold token cost and surface an estimate |
| `/count` | Print your own north-star row from your own record, and nothing else |

## Skill Anatomy

Every `SKILL.md` follows this structure:

1. **When to Use** — conditions that trigger the skill
2. **Workflow** — numbered steps the agent follows
3. **Output** — what gets written and where
4. **Theory Citations** — which frameworks inform the skill

Skills are suggested contextually by `/diamond-assess` and `/diamond-progress` at each decision, and by hooks when relevant conditions are detected.
