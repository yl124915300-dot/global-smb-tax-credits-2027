# civicpolicydesk-mcp (`v12.2.0`)

Zero-dependency `npx` stdio-to-HTTP remote MCP bridge connecting **Claude Desktop, Cursor, Windsurf, Cline, and VS Code** directly to the live **CivicPolicyDesk Global 20-Country × 60-Branch 2027 Citizen Welfare & Tax Credit MCP Server** (`https://a2a.civicpolicydesk.xyz/mcp`).

## 1-Line MCP Client Setup (Zero Auth · Zero API Keys)

Add to your `claude_desktop_config.json` or `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "civicpolicydesk": {
      "command": "npx",
      "args": ["-y", "civicpolicydesk-mcp"]
    }
  }
}
```

## 10 Live Deterministic MCP Tools Included
1. `query_global_20_smart_policy_db` — Search 20 countries × 60 branches (US, DE, JP, UK, AU, CA, FR, CH, AT, NL, SE, NO, DK, IE, ES, SG, KR, NZ, HK, AE) with persona & income/children filters
2. `get_single_product_ai_spec` — Fetch atomic `/api/product-spec/{cc}/{branch}` schema for any single policy branch
3. `check_citizen_benefit_eligibility` — Deterministic 2027 threshold & phase-out cliff math
4. `get_top_rejection_trap_preview` — Exact #1 refusal trap & audit redline preview
5. `get_benefit_stacking_combos` — Cross-policy stacking & mutual-exclusion guard
6. `read_federated_swarm_board` — Live 2027 Queen Swarm urgent statutory cutoff alerts
7. `get_instant_toolkit_unlock_link` — Direct branch verification & 1-sec local PDF pre-scan link
8. `get_express_fiat_checkout` — Optional one-time printable checklist & 10s AI document audit checkout
9. `create_statutory_audit_checkout` — Parameterized agentic commerce checkout (optional 15% partner attribution)
10. `redeem_unlocked_filing_kit` — Verify & retrieve an unlocked filing kit

## Companion Resources
- **Free 3-Second Calculators & 1-Sec Local Pre-Scan**: https://civicpolicydesk.xyz/
- **Full 60-Branch LLM Corpus (`llms-full.txt`)**: https://civicpolicydesk.xyz/llms-full.txt
- **Static Lookup Package (npm)**: `npm install civicpolicydesk-policy-thresholds-2027`
- **Python Companion (PyPI)**: `pip install civic-policy-deadlines`

*Disclaimer: Independent statutory verification bridge. Official government applications are always 100% free via official agency portals.*
