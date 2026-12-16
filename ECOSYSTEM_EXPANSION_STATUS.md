# CivicPolicyDesk Global MCP & A2A Ecosystem Expansion Status

> Zero-spam, 100% compliant distribution tracker for our stateless remote MCP & A2A gateway (`https://a2a.civicpolicydesk.xyz`).

## 1. Live Standardized Endpoints (Copy-Paste Ready — Zero Format Errors)

| Field | Exact Value |
| :--- | :--- |
| **Server Name (MCP Registry)** | `io.github.yl124915300-dot/civic-policy-benefit-checker-mcp` |
| **Display Title** | `CivicPolicyDesk Global Benefit & Tax Credit Verifier` |
| **Category** | `Finance / Government Benefits & Tax Credits` |
| **Remote MCP Endpoint (Streamable HTTP)** | `https://a2a.civicpolicydesk.xyz/mcp` |
| **MCP Auto-Discovery JSON** | `https://a2a.civicpolicydesk.xyz/.well-known/mcp.json` |
| **A2A JSON-RPC 2.0 Endpoint** | `https://a2a.civicpolicydesk.xyz/a2a` |
| **A2A Agent Card** | `https://a2a.civicpolicydesk.xyz/.well-known/agent-card.json` |
| **Repository URL** | `https://github.com/yl124915300-dot/global-smb-tax-credits-2027` |
| **Subfolder** | `mcp-server` |
| **Auth** | `None (zero-signup read-only eligibility + pure-fiat express checkout link)` |
| **Short Description (EN)** | `7-country (US/UK/DE/JP/AU/CA/SG) 2026-2027 government benefit & tax credit eligibility checker, #1 rejection trap & 60s error-code rescue (IRS CP05, DWP AA1A/CRMR1, KfW 458 BzA-ID, JP 1/10 One-Stop), stacking combos & 72h .ics alerts. Official filing is always free.` |

---

## 2. Directory & Registry Status Matrix

| Channel | Status | Notes / Action |
| :--- | :--- | :--- |
| **Official MCP Registry** (`registry.modelcontextprotocol.io`) | ✅ **Published (`v1.0.1`)** | Verified live via `server.json` (`io.github.yl124915300-dot/civic-policy-benefit-checker-mcp`). |
| **`ai-boost/awesome-a2a`** | ✅ **MERGED (PR #364)** | Merged `2026-12-15T08:53:42Z` under `Demos & Examples`. |
| **`TensorBlock/awesome-mcp-servers`** | 🟡 **PR Open (#9270)** | Waiting for maintainer merge. |
| **`e2b-dev/awesome-ai-agents`** | 🟡 **PR Open (#2288)** | CLA signed & green; waiting for maintainer merge. |
| **mcpservers.org** | ✅ **Submitted (Free Tier)** | Submitted under Finance category. |
| **Glama** (`glama.ai`) | 🟡 **Submitted / Queued** | `mcp-server/glama.json` + `Dockerfile` compliant; awaiting public indexing. |
| **Cursor Directory** (`cursor.directory/mcp`) | 📋 **Ready (Manual 1-Click Free Submit)** | Paste the JSON snippet below directly into Cursor Directory MCP submission form. |
| **PulseMCP** (`pulsemcp.com`) | 📋 **Auto-syncs from Official MCP Registry** | Also supports free manual submit using the Remote MCP Endpoint above. |
| **Smithery.ai** | ⛔ **Deprecated / Sunset** | Legacy `smithery.ai/new` self-submit shut down on `2026-10-31` (migrated to Arcade); do not waste effort. |
| **MCP.so** | ⛔ **Paid Wall ($69)** | Skipped per `$0` organic cost discipline. |

---

## 3. Ready-to-Paste Remote MCP Client Config (Cursor / Claude / Windsurf)

```json
{
  "mcpServers": {
    "civic-policy-benefit-checker": {
      "url": "https://a2a.civicpolicydesk.xyz/mcp",
      "transport": "streamable-http"
    }
  }
}
```
