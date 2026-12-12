#!/usr/bin/env node
/**
 * civic-policy-benefit-checker-mcp (Node.js 18+ Zero-Dependency ESM MCP Server)
 * JSON-RPC 2.0 over stdio for Claude Desktop, Cursor, Windsurf, and A2A/MCP clients.
 */
import fs from "node:fs";
import path from "node:path";
import readline from "node:readline";
import { fileURLToPath } from "node:url";

const SERVER_NAME = "civic-policy-benefit-checker-mcp";
const SERVER_VERSION = "1.0.0";
const PROTOCOL_VERSION = "2024-11-05";
const MAIN_ORIGIN = "https://civicpolicydesk.xyz";
const PAGES_ORIGIN = process.env.CIVIC_POLICY_PAGES_ORIGIN || "https://yl124915300-dot.github.io/global-smb-tax-credits-2027";
const LOCAL_API_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "docs", "api");

const COMPLIANCE_DISCLAIMER =
  "Official government benefit and tax credit applications are always FREE on official government portals. " +
  "CivicPolicyDesk is an independent third-party policy self-check, error-prevention checklist, and form-wording " +
  "template toolkit — not a government agency, law firm, CPA, or licensed tax agent.";

const ALIASES = {
  us: "US", usa: "US", "united states": "US", america: "US",
  uk: "UK", gb: "UK", gbr: "UK", "united kingdom": "UK", britain: "UK", england: "UK",
  de: "DE", deu: "DE", germany: "DE", deutschland: "DE",
  jp: "JP", jpn: "JP", japan: "JP", "日本": "JP",
  au: "AU", aus: "AU", australia: "AU",
  ca: "CA", can: "CA", canada: "CA",
  sg: "SG", sgp: "SG", singapore: "SG",
};

let cache = { ts: 0, deadlines: null, traps: null, stacking: null };

async function fetchJsonWithFallback(url, localFile) {
  try {
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), 6000);
    const res = await fetch(url, {
      signal: ctrl.signal,
      headers: { "User-Agent": `${SERVER_NAME}/${SERVER_VERSION}`, Accept: "application/json" },
    });
    clearTimeout(t);
    if (res.ok) return await res.json();
  } catch {}
  try {
    const p = path.join(LOCAL_API_DIR, localFile);
    if (fs.existsSync(p)) return JSON.parse(fs.readFileSync(p, "utf-8"));
  } catch {}
  return {};
}

async function loadData() {
  const now = Date.now();
  if (cache.deadlines && cache.traps && cache.stacking && now - cache.ts < 600000) return cache;
  const [deadlines, traps, stacking] = await Promise.all([
    fetchJsonWithFallback(`${PAGES_ORIGIN}/api/2027-policy-deadlines.json`, "2027-policy-deadlines.json"),
    fetchJsonWithFallback(`${PAGES_ORIGIN}/api/rejection-traps.json`, "rejection-traps.json"),
    fetchJsonWithFallback(`${PAGES_ORIGIN}/api/stacking-combos.json`, "stacking-combos.json"),
  ]);
  cache = { ts: now, deadlines, traps, stacking };
  return cache;
}

function normCountry(raw) {
  const c = String(raw || "").trim().toLowerCase();
  return ALIASES[c] || (c.toUpperCase().slice(0, 2) || "US");
}

function daysRemaining(isoDate) {
  try {
    const target = new Date(`${String(isoDate).slice(0, 10)}T00:00:00Z`).getTime();
    if (Number.isNaN(target)) return null;
    const today = Date.UTC(new Date().getUTCFullYear(), new Date().getUTCMonth(), new Date().getUTCDate());
    return Math.round((target - today) / 86400000);
  } catch {
    return null;
  }
}

function withAgentRef(url) {
  if (!url) return `${MAIN_ORIGIN}/?ref=agent_mcp`;
  if (/[?&]ref=/.test(url)) return url.replace(/([?&])ref=[^&]*/, "$1ref=agent_mcp");
  return `${url}${url.includes("?") ? "&" : "?"}ref=agent_mcp`;
}

const TOOLS = [
  {
    name: "check_citizen_benefit_eligibility",
    description: "Family / Elder / Spouse Proxy Filing Pre-Check & 2026-2027 government benefit, tax credit, and SMB grant eligibility checker across US, UK, DE, JP, AU, CA, and SG. Returns Exact Official Form Numbers (DWP AA1A, PC1, IRS Form 3800/8829/5695/Schedule 8812, KfW 458, Furusato One-Stop) and hard-deadline countdowns.",
    inputSchema: {
      type: "object",
      properties: {
        country: { type: "string", description: "Country code: US, UK, DE, JP, AU, CA, or SG." },
        household_context: { type: "string", description: "Brief household or small business context." },
      },
      required: ["country"],
    },
  },
  {
    name: "get_top_rejection_trap_preview",
    description: "Return the #1 official rejection or refund-freeze pitfall for a country and benefit/tax program (free preview) plus full printable PDF checklist deliverables.",
    inputSchema: {
      type: "object",
      properties: {
        country: { type: "string", description: "Country code: US, UK, DE, JP, AU, CA, or SG." },
        program_slug: { type: "string", description: "Optional program slug or keyword." },
      },
      required: ["country"],
    },
  },
  {
    name: "get_instant_toolkit_unlock_link",
    description: "Return the direct zero-login 3-second calculator and printable PDF checklist unlock URL (?ref=agent_mcp) with mandatory non-government compliance disclaimer.",
    inputSchema: {
      type: "object",
      properties: {
        country: { type: "string", description: "Country code: US, UK, DE, JP, AU, CA, or SG." },
        program_slug: { type: "string", description: "Optional program slug." },
      },
      required: ["country"],
    },
  },
  {
    name: "get_benefit_stacking_combos",
    description: "Retrieve Family / Elder / Spouse Proxy Filing Pre-Check cross-policy stacking formulas, conflict traps, Exact Official Form Numbers (DWP AA1A/PC1, IRS Form 3800/8829/5695, KfW 458, Furusato One-Stop), and RFC 5545 72h Deadline .ics Alarm URLs for UK, JP, US, DE, or AU.",
    inputSchema: {
      type: "object",
      properties: {
        country: { type: "string", description: "Country code: UK, JP, US, DE, or AU." },
      },
      required: ["country"],
    },
  },
];

async function runTool(name, args = {}) {
  const { deadlines, traps, stacking } = await loadData();
  const cc = normCountry(args.country);
  const spec = (traps.countries || {})[cc];
  if (!spec) {
    return { ok: false, error: `Unsupported country '${args.country}'. Supported: US, UK, DE, JP, AU, CA, SG.`, compliance_disclaimer: COMPLIANCE_DISCLAIMER };
  }
  const policies = (deadlines.policies || []).filter((p) => String(p.country || "").toUpperCase() === cc);

  if (name === "check_citizen_benefit_eligibility") {
    const ctx = String(args.household_context || "").toLowerCase();
    const tokens = ctx.split(/[^a-z0-9\u3040-\u9fff]+/).filter((t) => t.length >= 2);
    const scored = [...policies].sort((a, b) => {
      const hayA = `${a.id} ${a.title} ${a.cap} ${a.eligibility}`.toLowerCase();
      const hayB = `${b.id} ${b.title} ${b.cap} ${b.eligibility}`.toLowerCase();
      const sA = tokens.reduce((s, t) => s + (hayA.includes(t) ? 3 : 0), String(a.id || "").startsWith("swarm-") ? 2 : 0);
      const sB = tokens.reduce((s, t) => s + (hayB.includes(t) ? 3 : 0), String(b.id || "").startsWith("swarm-") ? 2 : 0);
      return sB - sA;
    });
    const isSmb = /(business|smb|sme|company|equipment|grant|llc|corp|kmu|法人|事業)/.test(ctx);
    return {
      ok: true,
      country: cc,
      country_name: spec.country_name,
      agency: spec.agency,
      statutory_max_benefit_cap: spec.max_benefit_cap,
      official_forms: spec.official_forms,
      hard_deadline: spec.hard_deadline,
      deadline_label: spec.deadline_label,
      days_remaining_countdown: daysRemaining(spec.hard_deadline),
      matched_programs_count: policies.length,
      top_matched_programs: scored.slice(0, 5).map((p) => ({
        program_slug: p.id,
        title: p.title,
        estimated_cap: p.cap,
        deadline: p.deadline,
        calculator_url: withAgentRef(p.calculator_url || spec.citizen_calculator_url),
      })),
      free_3s_calculator_url: withAgentRef(isSmb ? spec.smb_workbench_url : spec.citizen_calculator_url),
      compliance_disclaimer: COMPLIANCE_DISCLAIMER,
    };
  }

  if (name === "get_top_rejection_trap_preview") {
    const slug = String(args.program_slug || "").trim();
    const matched = slug ? policies.find((p) => String(p.id || "").toLowerCase().includes(slug.toLowerCase())) : null;
    return {
      ok: true,
      country: cc,
      country_name: spec.country_name,
      program_slug: matched?.id || slug || `${cc.toLowerCase()}-primary-citizen-pack`,
      official_forms: spec.official_forms,
      top_fatal_rejection_trap_free_preview: spec.top_rejection_trap,
      what_full_printable_pdf_toolkit_unlocks: spec.toolkit_deliverables,
      toolkit_pricing: spec.toolkit_price,
      instant_toolkit_unlock_url: withAgentRef(spec.citizen_calculator_url),
      compliance_disclaimer: COMPLIANCE_DISCLAIMER,
    };
  }

  if (name === "get_instant_toolkit_unlock_link") {
    const slug = String(args.program_slug || "").trim();
    let target = spec.citizen_calculator_url;
    if (/(sec179|shop-small|construction|bafa|shokei|smb|business)/i.test(slug)) {
      target = spec.smb_workbench_url;
    } else if (slug) {
      const m = policies.find((p) => String(p.id || "").toLowerCase().includes(slug.toLowerCase()));
      if (m?.url?.startsWith(MAIN_ORIGIN)) target = m.url;
    }
    const unlockUrl = withAgentRef(target);
    return {
      ok: true,
      country: cc,
      program_slug: slug || `${cc.toLowerCase()}-citizen-calculator`,
      instant_unlock_url: unlockUrl,
      attribution_tag: "agent_mcp",
      zero_login_3s_calculator: true,
      instant_printable_pdf_delivery: true,
      toolkit_pricing: spec.toolkit_price,
      included_deliverables: spec.toolkit_deliverables,
      hard_deadline: spec.hard_deadline,
      days_remaining_countdown: daysRemaining(spec.hard_deadline),
      compliance_disclaimer: COMPLIANCE_DISCLAIMER,
    };
  }
  if (name === "get_benefit_stacking_combos") {
    const combo = (stacking.combos || {})[cc];
    if (!combo) {
      return { ok: false, error: `No stacking combo configured for '${args.country}'. Available: UK, JP, US, DE, AU.`, compliance_disclaimer: COMPLIANCE_DISCLAIMER };
    }
    return {
      ok: true,
      country: cc,
      combo_name: combo.combo_name,
      programs_stacked: combo.programs_stacked,
      hidden_multiplier_value: combo.hidden_multiplier_value,
      conflict_or_omission_trap: combo.conflict_or_omission_trap,
      stacking_checklist_unlock_url: combo.stacking_unlock_url || `${MAIN_ORIGIN}/citizen/${cc.toLowerCase()}?ref=stacking_combo`,
      native_72h_calendar_alert_ics_url: combo.ics_calendar_url,
      toolkit_pricing: spec.toolkit_price,
      compliance_disclaimer: COMPLIANCE_DISCLAIMER,
    };
  }
  return { ok: false, error: `Unknown tool: ${name}` };
}

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
rl.on("line", async (line) => {
  const trimmed = line.trim();
  if (!trimmed) return;
  let req;
  try {
    req = JSON.parse(trimmed);
  } catch (e) {
    process.stdout.write(JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32700, message: String(e) } }) + "\n");
    return;
  }
  const { id, method, params = {} } = req;
  if (id === undefined && String(method || "").startsWith("notifications/")) return;
  let resp;
  if (method === "initialize") {
    resp = { jsonrpc: "2.0", id, result: { protocolVersion: PROTOCOL_VERSION, capabilities: { tools: { listChanged: false } }, serverInfo: { name: SERVER_NAME, version: SERVER_VERSION } } };
  } else if (method === "ping") {
    resp = { jsonrpc: "2.0", id, result: {} };
  } else if (method === "tools/list") {
    resp = { jsonrpc: "2.0", id, result: { tools: TOOLS } };
  } else if (method === "tools/call") {
    const out = await runTool(params.name, params.arguments || {});
    resp = { jsonrpc: "2.0", id, result: { content: [{ type: "text", text: JSON.stringify(out, null, 2) }], isError: !out.ok } };
  } else {
    resp = { jsonrpc: "2.0", id, error: { code: -32601, message: `Method not found: ${method}` } };
  }
  process.stdout.write(JSON.stringify(resp) + "\n");
});
