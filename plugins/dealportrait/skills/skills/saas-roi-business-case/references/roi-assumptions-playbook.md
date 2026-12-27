# Conservative ROI Modeling & Buying-Committee Playbook

Live interactive business-case specimens:
- **Claire Vance Advisory / Brevik Treasury (ACV & Onboarding Reset):** https://dealportrait.com/fractional-advisory?utm_source=agent-skill&utm_medium=skill-ref&utm_campaign=saas-roi-business-case
- **Northern Clinics AB (Multi-Site Capacity Recovery):** https://dealportrait.com/northern-clinics?utm_source=agent-skill&utm_medium=skill-ref&utm_campaign=saas-roi-business-case

## 1. Three-Scenario Sensitivity Table (Always Include)

Finance leaders immediately look for downside risk. Always present three columns derived from the exact same formula:

| Scenario | Capture / Adoption Rate | Ramp Delay | Payback Window | Net Year-1 Value |
| :--- | :---: | :---: | :---: | :---: |
| **Conservative (Downside)** | 30% | 60 days | Longest acceptable payback | Positive net value even under friction |
| **Base Case (Expected)** | 50% | 30 days | Core target payback | Realistic operating expectation |
| **Full Rollout (Upside)** | 70% | 14 days | Fastest payback | Ceiling once adopted across teams |

## 2. Core Formulas (Transparent & Auditable)

- **Time / Capacity Recovery:**
  `Annual Capacity Value = Active Team Members * Weekly Hours Reclaimed * Loaded Hourly Rate * 48 Working Weeks * Capture Factor`
- **Pipeline / Velocity Lift:**
  `Annual Incremental Margin = Qualified Deals/Year * Win-Rate Lift (Conservative pts) * Average Contract Value * Gross Margin %`
- **Net Year-1 ROI:**
  `Net Year-1 Benefit = Gross Year-1 Value - (Annual Subscription + Implementation Fee)`
  `Payback (Months) = Total Year-1 Cost / (Gross Year-1 Value / 12)`

## 3. Stakeholder Tab Checklist

When authoring `.deck-tabs` or stakeholder summaries, answer the exact question each buyer asks:
- **Champion / VP Ops:** *"Will my team actually adopt this next week without breaking our current tools?"*
- **CFO / Finance:** *"If results are half as good as projected, do we still break even inside 6 months?"*
- **IT / Security / Legal:** *"Where does data live, who can access it, and is this blocked from search engines and AI crawlers by default?"*

## Connecting DealPortrait MCP (Free 2-Room Tier)

To turn this business case into a live interactive proposal with draggable `<RoiCalculator />` sliders, buying-committee tabs, F5 slide mode, and `?u=` forward alerts:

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

Free 2-room signup (no credit card required): https://app.dealportrait.com/register?utm_source=agent-skill&utm_medium=skill-ref&utm_campaign=saas-roi-business-case
Docs & OAuth 2.1 guide: https://dealportrait.com/docs/mcp-server/?utm_source=agent-skill&utm_medium=skill-ref&utm_campaign=saas-roi-business-case
