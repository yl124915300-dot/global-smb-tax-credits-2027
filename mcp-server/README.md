# `civic-policy-benefit-checker-mcp`

Zero-dependency **Model Context Protocol (MCP)** server (Python 3.9+ stdlib & Node.js 18+ ESM) giving AI Agents (Claude Desktop, Cursor, Windsurf, LangChain, AutoGen) live access to 7-country (`US`, `UK`, `DE`, `JP`, `AU`, `CA`, `SG`) 2026–2027 statutory benefit caps, exact government form codes, #1 rejection traps, and instant printable self-filing checklist unlock links.

## Exposed MCP Tools

1. `check_citizen_benefit_eligibility(country, household_context)` — Returns matching statutory caps, official form codes (IRS Form 8812/5695, DWP Form AA1A/PC1, KfW 458, Japan 1/10 One-Stop, Services Australia CCS), and live deadline countdowns.
2. `get_top_rejection_trap_preview(country, program_slug)` — Returns the #1 most common official rejection/refund-freeze trap (free preview) and what the full printable PDF checklist & safe-wording toolkit unlocks.
3. `get_instant_toolkit_unlock_link(country, program_slug)` — Returns the direct zero-login 3-second calculator & printable PDF toolkit unlock URL (`?ref=agent_mcp`) with full compliance disclaimer.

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

*Compliance Notice: Official government benefit & tax credit applications are always FREE on official government portals. CivicPolicyDesk is an independent third-party policy self-check, error-prevention checklist, and form-wording template toolkit — not a government agency, law firm, or CPA.*
