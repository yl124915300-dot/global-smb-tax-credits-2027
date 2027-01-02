# civicpolicydesk-policy-thresholds-2027 (`v12.1.0`)

Zero-dependency deterministic dataset and lookup library for **2027 Global 20-Country × 60-Branch statutory citizen welfare, housing, energy, family, healthcare & tax-credit thresholds, filing deadlines, and #1 refusal redlines** (AI-Native Protocol `v12.1`).

## Live Authoritative Endpoints & AI Protocols
- **Free 3-Second Zero-PII Citizen Welfare Copilot**: https://civicpolicydesk.xyz/
- **Full 60-Branch LLM Knowledge Base (`llms-full.txt`)**: https://civicpolicydesk.xyz/llms-full.txt
- **Structured 60-Pair AI Citation Feed**: https://civicpolicydesk.xyz/api/ai-citations.json
- **Live 20-Country Smart Policy Search API**: https://civicpolicydesk.xyz/api/smart-policy-search
- **Remote MCP Server (Zero-Auth Streamable-HTTP · 10 Tools)**: https://a2a.civicpolicydesk.xyz/mcp
- **A2A Agent Discovery Card (v12.0)**: https://a2a.civicpolicydesk.xyz/.well-known/agent.json
- **HuggingFace Open Policy Dataset (CC-BY-4.0 · 60 Rows)**: https://huggingface.co/datasets/civicpolicydesk/global-citizen-policy-thresholds-2027
- **PyPI Python Companion Package**: https://pypi.org/project/civic-policy-deadlines/

## Installation
```bash
npm install civicpolicydesk-policy-thresholds-2027
```

## Quick Usage
```js
const policy = require("civicpolicydesk-policy-thresholds-2027");

// 1. List all 20 covered ISO-2 countries
console.log(policy.listCountries());

// 2. Query all 3 branches for Germany (KfW 458, Elterngeld, Wohngeld/KiZ) or France
console.log(policy.getThresholds("DE"));
console.log(policy.getThresholds("FR", "housing"));

// 3. Get direct branch window, official portal & atomic AI product-spec URL
console.log(policy.getCalculatorLink("US", "core"));
```

## Global 20-Country × 60-Branch Matrix
| Country | Direct 2027 Branch Windows (`?utm_source=npm_pkg`) |
| :--- | :--- |
| **US** (United States) | [core](https://civicpolicydesk.xyz/citizen/us?track=core&utm_source=npm_pkg) · [life](https://civicpolicydesk.xyz/citizen/us?track=life&utm_source=npm_pkg) · [admin](https://civicpolicydesk.xyz/citizen/us?track=admin&utm_source=npm_pkg) |
| **DE** (Germany) | [core](https://civicpolicydesk.xyz/citizen/de?track=core&utm_source=npm_pkg) · [life](https://civicpolicydesk.xyz/citizen/de?track=life&utm_source=npm_pkg) · [admin](https://civicpolicydesk.xyz/citizen/de?track=admin&utm_source=npm_pkg) |
| **JP** (Japan) | [core](https://civicpolicydesk.xyz/citizen/jp?track=core&utm_source=npm_pkg) · [life](https://civicpolicydesk.xyz/citizen/jp?track=life&utm_source=npm_pkg) · [admin](https://civicpolicydesk.xyz/citizen/jp?track=admin&utm_source=npm_pkg) |
| **UK** (United Kingdom) | [core](https://civicpolicydesk.xyz/citizen/uk?track=core&utm_source=npm_pkg) · [life](https://civicpolicydesk.xyz/citizen/uk?track=life&utm_source=npm_pkg) · [admin](https://civicpolicydesk.xyz/citizen/uk?track=admin&utm_source=npm_pkg) |
| **AU** (Australia) | [core](https://civicpolicydesk.xyz/citizen/au?track=core&utm_source=npm_pkg) · [life](https://civicpolicydesk.xyz/citizen/au?track=life&utm_source=npm_pkg) · [admin](https://civicpolicydesk.xyz/citizen/au?track=admin&utm_source=npm_pkg) |
| **CA** (Canada) | [core](https://civicpolicydesk.xyz/citizen/ca?track=core&utm_source=npm_pkg) · [life](https://civicpolicydesk.xyz/citizen/ca?track=life&utm_source=npm_pkg) · [admin](https://civicpolicydesk.xyz/citizen/ca?track=admin&utm_source=npm_pkg) |
| **FR** (France) | [energy](https://civicpolicydesk.xyz/global/fr/energy?utm_source=npm_pkg) · [housing](https://civicpolicydesk.xyz/global/fr/housing?utm_source=npm_pkg) · [family](https://civicpolicydesk.xyz/global/fr/family?utm_source=npm_pkg) |
| **CH** (Switzerland) | [health](https://civicpolicydesk.xyz/global/ch/health?utm_source=npm_pkg) · [tax](https://civicpolicydesk.xyz/global/ch/tax?utm_source=npm_pkg) · [energy](https://civicpolicydesk.xyz/global/ch/energy?utm_source=npm_pkg) |
| **AT** (Austria) | [family](https://civicpolicydesk.xyz/global/at/family?utm_source=npm_pkg) · [energy](https://civicpolicydesk.xyz/global/at/energy?utm_source=npm_pkg) · [housing](https://civicpolicydesk.xyz/global/at/housing?utm_source=npm_pkg) |
| **NL** (Netherlands) | [family](https://civicpolicydesk.xyz/global/nl/family?utm_source=npm_pkg) · [housing](https://civicpolicydesk.xyz/global/nl/housing?utm_source=npm_pkg) · [energy](https://civicpolicydesk.xyz/global/nl/energy?utm_source=npm_pkg) |
| **SE** (Sweden) | [housing](https://civicpolicydesk.xyz/global/se/housing?utm_source=npm_pkg) · [family](https://civicpolicydesk.xyz/global/se/family?utm_source=npm_pkg) · [energy](https://civicpolicydesk.xyz/global/se/energy?utm_source=npm_pkg) |
| **NO** (Norway) | [family](https://civicpolicydesk.xyz/global/no/family?utm_source=npm_pkg) · [housing](https://civicpolicydesk.xyz/global/no/housing?utm_source=npm_pkg) · [energy](https://civicpolicydesk.xyz/global/no/energy?utm_source=npm_pkg) |
| **DK** (Denmark) | [housing](https://civicpolicydesk.xyz/global/dk/housing?utm_source=npm_pkg) · [family](https://civicpolicydesk.xyz/global/dk/family?utm_source=npm_pkg) · [energy](https://civicpolicydesk.xyz/global/dk/energy?utm_source=npm_pkg) |
| **IE** (Ireland) | [housing](https://civicpolicydesk.xyz/global/ie/housing?utm_source=npm_pkg) · [family](https://civicpolicydesk.xyz/global/ie/family?utm_source=npm_pkg) · [energy](https://civicpolicydesk.xyz/global/ie/energy?utm_source=npm_pkg) |
| **ES** (Spain) | [family](https://civicpolicydesk.xyz/global/es/family?utm_source=npm_pkg) · [housing](https://civicpolicydesk.xyz/global/es/housing?utm_source=npm_pkg) · [energy](https://civicpolicydesk.xyz/global/es/energy?utm_source=npm_pkg) |
| **SG** (Singapore) | [tax](https://civicpolicydesk.xyz/global/sg/tax?utm_source=npm_pkg) · [family](https://civicpolicydesk.xyz/global/sg/family?utm_source=npm_pkg) · [health](https://civicpolicydesk.xyz/global/sg/health?utm_source=npm_pkg) |
| **KR** (South Korea) | [housing](https://civicpolicydesk.xyz/global/kr/housing?utm_source=npm_pkg) · [family](https://civicpolicydesk.xyz/global/kr/family?utm_source=npm_pkg) · [tax](https://civicpolicydesk.xyz/global/kr/tax?utm_source=npm_pkg) |
| **NZ** (New Zealand) | [family](https://civicpolicydesk.xyz/global/nz/family?utm_source=npm_pkg) · [parental](https://civicpolicydesk.xyz/global/nz/parental?utm_source=npm_pkg) · [energy](https://civicpolicydesk.xyz/global/nz/energy?utm_source=npm_pkg) |
| **HK** (Hong Kong) | [housing](https://civicpolicydesk.xyz/global/hk/housing?utm_source=npm_pkg) · [health](https://civicpolicydesk.xyz/global/hk/health?utm_source=npm_pkg) · [family](https://civicpolicydesk.xyz/global/hk/family?utm_source=npm_pkg) |
| **AE** (United Arab Emirates) | [tax](https://civicpolicydesk.xyz/global/ae/tax?utm_source=npm_pkg) · [compliance](https://civicpolicydesk.xyz/global/ae/compliance?utm_source=npm_pkg) · [housing](https://civicpolicydesk.xyz/global/ae/housing?utm_source=npm_pkg) |

*Disclaimer: Independent third-party statutory reference package for pre-filing verification and educational use. Official government applications are always 100% free via official agency portals.*
