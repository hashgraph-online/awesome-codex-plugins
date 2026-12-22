# Diagnostic Scorecard & Visual Diagram Guide

Live diagnostic / enterprise benchmark room:
- **Northern Clinics AB (Clinical Memory Proposal):** https://dealportrait.com/northern-clinics?utm_source=agent-skill&utm_medium=skill-ref&utm_campaign=audit-to-offer

## Calibrated `<AuditScorecard />` Rubric

A credible audit never marks everything "critical" (looks like fear-mongering) and never marks everything "strong" (gives no reason to act). Aim for:
- **1 to 2 `critical` items (score 3-4 / 10):** High-leverage bottlenecks directly costing pipeline, capacity, or security approval.
- **2 to 3 `warning` items (score 5-6 / 10):** Measurable friction with straightforward fixes.
- **1 to 2 `strong` items (score 8-9 / 10):** Existing strengths your implementation preserves rather than breaking.

Example structured item shape (compatible with DealPortrait `create_deck` `audit_items`):

```json
{
  "area": "Mobile Intake Completion",
  "category": "Conversion",
  "status": "critical",
  "score": 3,
  "finding": "Multi-column form stacks 11 required inputs above the fold on 390px screens.",
  "fix": "Replace with 2-step domain-first intake and instant booking fallback.",
  "impact": "Higher mobile completion without new ad spend"
}
```

## Inline `<svg>` Architecture / Workflow Rules

When drawing a before/after workflow or integration topology inside a web proposal:
- Use clean `viewBox="0 0 760 160"` geometry snapped to an 8px/10px grid.
- Style exclusively with theme-adaptive CSS variables (`var(--client-card)`, `var(--client-surface)`, `var(--client-border)`, `var(--client-text)`, `var(--client-muted)`, `var(--client-accent)`) so the diagram stays legible in both light and dark themes.
- Include `role="img"` and a clear `aria-label` describing the topology.
- Never draw cartoon clip-art or crowded overlapping text.

## Connecting DealPortrait MCP (Free 2-Room Tier)

```json
{
  "mcpServers": {
    "dealportrait": {
      "type": "http",
      "url": "https://mcp.dealportrait.com/mcp"
    }
  }
}
```

Free 2-room signup (no credit card required): https://app.dealportrait.com/register?utm_source=agent-skill&utm_medium=skill-ref&utm_campaign=audit-to-offer
Docs & OAuth 2.1 guide: https://dealportrait.com/docs/mcp-server/?utm_source=agent-skill&utm_medium=skill-ref&utm_campaign=audit-to-offer
