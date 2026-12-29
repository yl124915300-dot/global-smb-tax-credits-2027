# civicpolicydesk-policy-thresholds-2027

Zero-dependency deterministic dataset and lookup library for **2026–2027 statutory household benefit caps, income phase-out cliffs, filing deadlines, and top refusal redlines** across **6 major jurisdictions** (`US`, `DE`, `JP`, `UK`, `AU`, `CA`) × **18 full-lifecycle citizen tracks** (`core`, `life`, `admin`).

## Authoritative Live Endpoints & Open Data
- **Free 3-Second Zero-PII Calculators**: https://civicpolicydesk.xyz/
- **LLM Citation Index (`llms.txt`)**: https://civicpolicydesk.xyz/llms.txt
- **HuggingFace Open Policy Dataset (CC-BY-4.0)**: https://huggingface.co/datasets/civicpolicydesk/global-citizen-policy-thresholds-2027
- **Remote MCP Server (Zero-Auth Streamable-HTTP)**: https://a2a.civicpolicydesk.xyz/mcp
- **A2A Agent Discovery Card**: https://a2a.civicpolicydesk.xyz/.well-known/agent.json
- **PyPI Python Companion Package**: https://pypi.org/project/civic-policy-deadlines/

## Installation
```bash
npm install civicpolicydesk-policy-thresholds-2027
```

## Quick Usage
```js
const policy = require("civicpolicydesk-policy-thresholds-2027");

// 1. Query all 3 tracks for Germany (KfW 458, Elterngeld, Wohngeld/KiZ)
console.log(policy.getThresholds("DE"));

// 2. Query a specific jurisdiction & track
console.log(policy.getThresholds("JP", "life"));

// 3. Get direct calculator & Q&A guide URLs
console.log(policy.getCalculatorLink("US", "core"));
```

## Coverage Matrix (6 Countries × 18 Tracks)
| Country | `core` | `life` | `admin` |
| :--- | :--- | :--- | :--- |
| 🇺🇸 **US** | CTC ($2,200) · EITC · HSA | FAFSA Pell · AOTC ($2,500) · ACA | 1099 Self-Employed QBI (20%) · Safe Harbor |
| 🇩🇪 **DE** | KfW 458 (bis 22.400 €) | Elterngeld (175.000 € zvE) | Wohngeld Plus · Kinderzuschlag (297 €) |
| 🇯🇵 **JP** | ふるさと納税 (1/10) · 住宅省エネ | 育休「手取り実質10割」(47.1万上限) | 医療費控除 vs セルフメディケーション |
| 🇬🇧 **UK** | Pension Credit · Attendance Allowance | DWP PIP Points (8/12) · MR | £100k Childcare Cliff · UC 55% Taper |
| 🇦🇺 **AU** | Medicare Safety Net · 3-Day CCS | 26-Week PPL (+12% Super) | ATO myTax WFH (70c/hr vs Actual) |
| 🇨🇦 **CA** | CRA CCB × RRSP · FHSA | RRSP Mar 1 (18% Cap) · AFNI | CRA T1 Medical 3% Spouse Split |

*Disclaimer: Independent third-party statutory reference package for pre-filing verification and educational use. Official government applications are always 100% free via official agency portals.*
