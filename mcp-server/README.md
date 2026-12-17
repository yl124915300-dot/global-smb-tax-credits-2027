# `civic-policy-benefit-checker-mcp`
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-yl124915300-dot-global-smb-tax-credits-2027-c8aaeec3/badge.svg)](https://www.tensorblock.co/mcp/servers/github-yl124915300-dot-global-smb-tax-credits-2027-c8aaeec3)


Zero-dependency **Model Context Protocol (MCP)** server (Python 3.9+ stdlib & Node.js 18+ ESM) giving AI Agents (Claude Desktop, Cursor, Windsurf, LangChain, AutoGen) live access to **5 core countries (`US`, `JP`, `DE`, `UK`, `AU`) + `CA`/`SG`** 2026–2027 hard-deadline tax credits & government benefits, **exact official form codes** (`IRS Form 5695`, `Schedule 8812`, `KfW 458`, `DWP Form AA1A / PC1`, `日本 1/10 ワンストップ特例`, `Services Australia CCS`), **cross-policy conflict-free stacking combos**, and **RFC 5545 `.ics` 72h/24h native phone calendar alerts**.

## Exposed MCP Tools (4 Tools)

1. `check_citizen_benefit_eligibility(country, household_context)` — Checks 2026–2027 statutory benefit caps, exact government form codes, and live hard-deadline countdowns (e.g., Dec 31, 2026 / Jan 10, 2027).
2. `get_top_rejection_trap_preview(country, program_slug)` — Returns the #1 most fatal official rejection or refund-freeze trap (free preview, e.g., IRS CP05 QM PIN freeze, DWP AA1A diagnosis-vs-care-frequency refusal, KfW 458 pre-BzA-ID contract trap).
3. `get_benefit_stacking_combos(country)` — Returns statutory cross-policy stacking formulas & mutual-exclusion conflict traps (UK £1/wk Pension Credit → £3,800+ passported domino; JP Furusato × Housing Loan One-Stop invalidation trap; US Schedule 8812 + Form 2441 + Form 5695 credit ordering; DE KfW 458 70% triple bonus; AU CCS + Medicare Safety Net), plus 1-tap **RFC 5545 `.ics` 72h/24h phone calendar alert** URLs.
4. `get_instant_toolkit_unlock_link(country, program_slug)` — Returns the zero-login 3-second calculator & instant printable PDF checklist/safe-wording toolkit unlock link (`?ref=agent_mcp`).

## Quick Setup (Claude Desktop / Cursor)

```json
{
  "mcpServers": {
    "civic-policy-benefit-checker": {
      "command": "python3",
      "args": ["/path/to/global-smb-tax-credits-2027/mcp-server/server.py"]
    }
  }
}
```

Or with Node.js 18+:

```json
{
  "mcpServers": {
    "civic-policy-benefit-checker": {
      "command": "node",
      "args": ["/path/to/global-smb-tax-credits-2027/mcp-server/index.mjs"]
    }
  }
}
```

## Open Discovery Endpoints (Zero-Auth, CORS `*`)
- **A2A Agent Card**: `https://yl124915300-dot.github.io/global-smb-tax-credits-2027/.well-known/agent.json`
- **OpenAPI 3.1 Spec**: `https://yl124915300-dot.github.io/global-smb-tax-credits-2027/api/openapi.json`
- **Stacking Combos & `.ics` Calendars**: `https://yl124915300-dot.github.io/global-smb-tax-credits-2027/api/stacking-combos.json`

*Compliance Notice: Official government benefit & tax credit applications are always FREE on official government portals. CivicPolicyDesk is an independent third-party policy self-check, error-prevention checklist, and form-wording template toolkit — not a government agency, law firm, CPA, or licensed tax agent.*
