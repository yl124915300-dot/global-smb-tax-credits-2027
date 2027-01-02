# CivicPolicyDesk v12.1 — AI / MCP Discovery Directories & Open-Ecosystem Indexing Status

> Last Verified: `2027-01-02 UTC` · Protocol Version: **v12.1 (Global 20 Countries × 60 Statutory Policy Branches · 10 MCP Tools)** · Zero-Auth Read-Only Verification (Official government filing is always 100% free).

---

## 1. Canonical Live Machine-Readable Endpoints

| Endpoint | Live URL | Status |
| :--- | :--- | :---: |
| **Remote MCP Server (Streamable-HTTP · 10 Tools)** | `https://a2a.civicpolicydesk.xyz/mcp` | ✅ HTTP 200 |
| **MCP Auto-Discovery Manifest** | `https://a2a.civicpolicydesk.xyz/.well-known/mcp.json` | ✅ HTTP 200 |
| **A2A Agent Card (`v12.0.0`)** | `https://a2a.civicpolicydesk.xyz/.well-known/agent.json` | ✅ HTTP 200 |
| **A2A JSON-RPC 2.0 Endpoint** | `https://a2a.civicpolicydesk.xyz/a2a` | ✅ HTTP 200 |
| **Federated Queen Swarm Blackboard (`12.0.0`)** | `https://a2a.civicpolicydesk.xyz/.well-known/swarm-signal-board.json` | ✅ HTTP 200 |
| **OpenAPI 3.1 Spec (GPT Actions / Tool Use)** | `https://a2a.civicpolicydesk.xyz/openapi.json` | ✅ HTTP 200 |
| **AI Plugin Manifest** | `https://civicpolicydesk.xyz/.well-known/ai-plugin.json` | ✅ HTTP 200 |
| **LLM Index (`llms.txt`)** | `https://civicpolicydesk.xyz/llms.txt` | ✅ HTTP 200 |
| **Full 60-Branch RAG Corpus (`llms-full.txt`)** | `https://civicpolicydesk.xyz/llms-full.txt` | ✅ HTTP 200 |
| **60-Branch Structured Citations JSON** | `https://civicpolicydesk.xyz/api/ai-citations.json` | ✅ HTTP 200 |
| **Atomic Single-Product Spec API** | `https://civicpolicydesk.xyz/api/product-spec/{cc}/{branch}` | ✅ HTTP 200 |
| **Smart 20-Country Policy Search API** | `https://civicpolicydesk.xyz/api/smart-policy-search` | ✅ HTTP 200 |
| **GitHub Source & Registry Configs (`server.json` / `glama.json` / `smithery.yaml`)** | `https://github.com/yl124915300-dot/global-smb-tax-credits-2027` | ✅ Synced `v12.1.0` |

---

## 2. Mainstream AI / MCP Discovery Directory Matrix

| Directory / Registry | Live Status | Direct Listing / PR / Submission Link | Technical Notes |
| :--- | :--- | :--- | :--- |
| **Official MCP Registry** (`registry.modelcontextprotocol.io`) | ✅ **LIVE & ACTIVE** | [Registry API Record](https://registry.modelcontextprotocol.io/v0/servers/io.github.yl124915300-dot%2Fcivic-policy-benefit-checker-mcp/versions) | Server `io.github.yl124915300-dot/civic-policy-benefit-checker-mcp` verified `status: active` (HTTP 200). Repo `server.json` upgraded to `12.1.0` (20 countries × 60 branches · 10 tools). |
| **`TensorBlock/awesome-mcp-servers`** | ✅ **MERGED** | [PR #9270 (Merged)](https://github.com/TensorBlock/awesome-mcp-servers/pull/9270) | Merged `2026-12-12` under Finance & Crypto MCP servers. |
| **`ai-boost/awesome-a2a`** | ✅ **MERGED** | [PR #364 (Merged)](https://github.com/ai-boost/awesome-a2a/pull/364) | Merged `2026-12-15` under A2A Demos & Examples. |
| **`thedaviddias/llms-txt-hub`** (`llmstxt.directory`) | 🟡 **PR OPEN (NEW v12.1)** | [PR #4317 (Open)](https://github.com/thedaviddias/llms-txt-hub/pull/4317) | Submitted `2027-01-02` indexing both `llms.txt` and `llms-full.txt` + remote MCP endpoint. |
| **`e2b-dev/awesome-ai-agents`** | 🟡 **PR OPEN** | [PR #2288 (Open)](https://github.com/e2b-dev/awesome-ai-agents/pull/2288) | CLA signed & checks green; awaiting maintainer merge. |
| **`yzfly/Awesome-MCP-ZH`** | 🟡 **PR OPEN** | [PR #1643 (Open)](https://github.com/yzfly/Awesome-MCP-ZH/pull/1643) | Chinese MCP ecosystem directory PR open. |
| **`ashishb/personal-finance-awesome`** | 🟡 **PR OPEN** | [PR #231 (Open)](https://github.com/ashishb/personal-finance-awesome/pull/231) | Personal finance calculators directory PR open. |
| **mcpservers.org** (backs `wong2/awesome-mcp-servers`) | ✅ **SUBMITTED** | [Submit / Update Portal](https://mcpservers.org/submit) | Submitted under Finance category (`wong2/awesome-mcp-servers` explicitly routes all submissions through `mcpservers.org/submit`). |
| **Glama.ai** (`glama.ai/mcp/servers`) | 🟡 **QUEUED / CONFIG v12.1** | [Glama MCP Directory](https://glama.ai/mcp/servers) · [`glama.json`](../glama.json) | `glama.json` upgraded to `v12.1.0` (all 10 tools) with valid `mcp-server/Dockerfile`. Daily cloud probe `scripts/check_glama_and_submit_punkpeye.py` auto-detects listing publication & triggers the 99k★ `punkpeye/awesome-mcp-servers` PR. |
| **PulseMCP** (`pulsemcp.com`) | 🔄 **AUTO-SYNC + 1-CLICK SUBMIT** | [PulseMCP Submit Form](https://www.pulsemcp.com/submit) | Auto-syncs upstream from Official MCP Registry (where we are LIVE HTTP 200). Legacy `v0beta` API retired (HTTP 410); web submit form is protected by browser verification — use the direct link above if manual refresh is desired. |
| **Smithery** (`smithery.ai`) | ⚙️ **MANIFEST v12.1 / OAUTH ONLY** | [Smithery Portal](https://smithery.ai/) · [`smithery.yaml`](../smithery.yaml) | Legacy unauthenticated `smithery.ai/new` self-submit was sunset (`2026-10-31`). Repo `smithery.yaml` upgraded to `v12.1.0` (10 tools) for GitHub OAuth connect if needed. |
| **Cursor Directory** (`cursor.directory/mcp`) | 📋 **READY (BROWSER SUBMIT)** | [Cursor MCP Directory](https://cursor.directory/mcp) | Copy-paste the Streamable-HTTP snippet in Section 4 below. |

---

## 3. Open-Source Package & Dataset Distribution

| Ecosystem | Package / Dataset | Status | Direct URL |
| :--- | :--- | :---: | :--- |
| **PyPI (Python)** | `civic-policy-deadlines` | ✅ **LIVE HTTP 200** | https://pypi.org/project/civic-policy-deadlines/ |
| **HuggingFace Dataset** | `civicpolicydesk/global-citizen-policy-thresholds-2027` | ✅ **LIVE HTTP 200 (60 rows)** | https://huggingface.co/datasets/civicpolicydesk/global-citizen-policy-thresholds-2027 |
| **HuggingFace Space** | `civicpolicydesk/global-tax-benefit-calculator-2026` | ✅ **LIVE HTTP 200** | https://huggingface.co/spaces/civicpolicydesk/global-tax-benefit-calculator-2026 |
| **npm (Node.js Dataset)** | `civicpolicydesk-policy-thresholds-2027@12.1.0` | ✅ **LIVE HTTP 200 (20 Countries × 60 Branches)** | https://www.npmjs.com/package/civicpolicydesk-policy-thresholds-2027 |
| **npm (`npx` MCP Bridge)** | `civicpolicydesk-mcp@12.2.0` | ✅ **LIVE HTTP 200 (`npx -y civicpolicydesk-mcp`)** | https://www.npmjs.com/package/civicpolicydesk-mcp |
| **GitHub Release & Topics** | `v12.2.0` (`global-20-countries-60-branches-2027.json`) | ✅ **PUBLISHED (8 Topics + 60-Branch JSON)** | https://github.com/yl124915300-dot/global-smb-tax-credits-2027/releases/tag/v12.2.0 |

---

## 4. Universal Zero-Auth MCP Config (Claude Desktop / Cursor / Windsurf / VS Code)

**Option A — Native Remote Streamable-HTTP:**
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

**Option B — 1-Line `npx` Stdio Bridge (Universal Claude Desktop / Cursor Compatibility):**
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
