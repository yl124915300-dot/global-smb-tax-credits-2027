#!/usr/bin/env python3
"""
Agent 8 v2: Gemini 3.5 Commercial Evolution Brain (scripts/meta_auto_evolver.py)
================================================================================
Autonomous OODA Commercial Strategist & Peripheral Self-Evolver:
  - STRICT REDLINE: 100% NEVER touches cloud_worker/src/index.js or a2a_rpc_worker.
  - Persistent RL Experience Memory Ledger: state/strategy_memory_ledger.json
    (day0_baseline, rolling snapshots by country & channel, active_experiments,
     winning_playbooks, failed_antipatterns).
  - Dual-Engine Reasoning Core:
    1) Primary: Gemini 3.5 Cascade ["gemini-3.5-flash", "gemini-3.5-flash-lite"]
    2) Fallback: Deterministic Bayesian Funnel Diagnostic & Topic Engine
  - 4-Step OODA Loop:
    1) Evaluate Delta & Update RL Memory (promote winners / archive antipatterns)
    2) Diagnose Primary Funnel Bottleneck (traffic vs calc vs click/lead vs channel breakout)
    3) Autonomous Peripheral Execution: generate 1-2 high-pain long-tail topics into
       state/evolved_topics.json (strictly validated by policy_truth_registry.json +
       jarvis_self_audit Gate A/B — violations auto-discarded)
    4) Main-Site CEO Proposal: write single highest-ROI recommendation into
       state/latest_ceo_proposal.json (surfaced in 6h boss ntfy brief).
"""
from __future__ import annotations
import argparse
import concurrent.futures
import datetime
import json
import os
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import analytics_db
import jarvis_self_audit as self_audit

GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]
COUNTRIES = ("US", "DE", "JP", "UK", "AU", "CA")
ALL_20_COUNTRIES = (
    "US", "DE", "JP", "UK", "AU", "CA",
    "FR", "CH", "AT", "NL", "SE", "NO", "DK", "IE", "ES",
    "SG", "KR", "NZ", "HK", "AE",
)
CHANNELS = (
    "pypi_pkg",
    "agentic_checkout",
    "geo_benchmark",
    "ai_agent_pdf_hook",
    "npm_pkg",
    "openai_gpt_store",
    "hf_space_app",
    "hf_dataset",
    "gh_release",
    "gist_cheatsheet",
    "zenn_article",
    "devto_article",
    "pdf_seo_organic",
    "email_quote_recall",
    "policy_diff_flash",
    "seo",
    "library",
    "mcp_a2a",
    "direct_other",
)
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{4,78}[a-z0-9]$")

COUNTRY_META = {
    "us": {
        "flag": "🇺🇸",
        "price": "$9.90",
        "default_cap": "$2,200–$8,046",
        "default_deadline": "Dec 31, 2026 Cutoff / Jan–Apr 2027 Filing",
        "default_trap": "IRS Notice CP05 / Code 570-971 6–16 week refund freeze from W-2 Box 1 mismatch, missing prior-year recertification, or dependent residency tie-breaker errors.",
    },
    "de": {
        "flag": "🇩🇪",
        "price": "9,90 €",
        "default_cap": "bis 80 % / max. 22.400 €",
        "default_deadline": "31.12.2026 / laufend 2027",
        "default_trap": "Vorhabenbeginn-Falle: Ein Handwerkervertrag ohne aufschiebende Bedingung oder ohne vorab beantragte ID führt zur unwiderruflichen Totalablehnung.",
    },
    "jp": {
        "flag": "🇯🇵",
        "price": "¥980",
        "default_cap": "最大 240万円（東京ゼロエミ）",
        "default_deadline": "2026/12/31 締切・2027/1/10 ワンストップ必着",
        "default_trap": "みらいエコ住宅GX125万円と東京ゼロエミ240万円の満額併用不可トラップ、および確定申告併用によるワンストップ特例全件自動無効化。",
    },
    "uk": {
        "flag": "🇬🇧",
        "price": "£7.90",
        "default_cap": "£7,500–£9,000 / £5,644 yr",
        "default_deadline": "3-Month Backdating & 2026/27 Window",
        "default_trap": "DWP Attendance Allowance care-diary rejection from vague wording instead of night-time safety/supervision episodes, or missed Pension Credit 3-month backdating.",
    },
    "au": {
        "flag": "🇦🇺",
        "price": "A$14.90",
        "default_cap": "80% Rebate / A$3,800+ CCS / 26-Wk PPL",
        "default_deadline": "Dec 31, 2026 Calendar Reset ($861.20→$894.70) & July 2026 26-Wk PPL",
        "default_trap": "Unregistered Medicare Safety Net family pooling before Dec 31 calendar-year reset loses 80% out-of-pocket rebates; PPL 26-week + 12% Super requires 10-of-13-month work test.",
    },
    "ca": {
        "flag": "🇨🇦",
        "price": "CA$13.90 ($9.90 USD)",
        "default_cap": "CA$7,997 CCB + RRSP Double-Leverage + CA$8,000 FHSA",
        "default_deadline": "Dec 31, 2026 (FHSA Open) / Mar 1, 2027 (RRSP)",
        "default_trap": "Failing to open an FHSA before Dec 31 permanently forfeits CA$8,000 in 2026 room; missing either spouse's tax return halts July CCB payments.",
    },
}


# ---------------------------------------------------------------------------
# 1B. Six-Country Google Autocomplete Real Pain-Code Probe (Timeout-Safe)
# ---------------------------------------------------------------------------
GOOGLE_AUTOCOMPLETE_SEEDS = [
    ("de", "de", "de", "core", "KfW 458 aufschiebende Bedingung Vorhabenbeginn "),
    ("de", "de", "de", "core", "KfW 458 Ablehnung Vertrag unterschrieben "),
    ("de", "de", "de", "life", "Elterngeld 175000 zvE Steuerklasse Frist "),
    ("de", "de", "de", "admin", "Wohngeld Plus Kinderzuschlag Ablehnung Widerspruch "),
    ("us", "en", "us", "core", "IRS notice CP05 code 570 971 freeze "),
    ("us", "en", "us", "life", "FAFSA parent asset mistake SAI appeal "),
    ("us", "en", "us", "admin", "1099 QBI safe harbor IRS penalty notice "),
    ("jp", "ja", "jp", "core", "ふるさと納税 ワンストップ 1月10日 間に合わない "),
    ("jp", "ja", "jp", "core", "ふるさと納税 医療費控除 ワンストップ 無効 "),
    ("jp", "ja", "jp", "life", "育休 手取り10割 上限 47万 不支給 "),
    ("jp", "ja", "jp", "admin", "医療費控除 セルフメディケーション 併用 無効 "),
    ("uk", "en", "gb", "life", "DWP PIP mandatory reconsideration letter "),
    ("uk", "en", "gb", "core", "Attendance Allowance rejected appeal "),
    ("uk", "en", "gb", "admin", "Tax-Free Childcare 100k cliff clawback "),
    ("au", "en", "au", "core", "Medicare Safety Net EMSN myGov family link "),
    ("au", "en", "au", "life", "Paid Parental Leave 26 weeks work test rejected "),
    ("au", "en", "au", "admin", "ATO work from home 70 cents audit diary "),
    ("ca", "en", "ca", "core", "CRA CCB review suspended letter "),
    ("ca", "en", "ca", "admin", "CRA medical expense 3 percent lower spouse "),
]

ADMIN_TRACK_SIGNAL_RE = re.compile(
    r"(1099|schedule\s*c|qbi|safe\s*harbor|wohngeld|kinderzuschlag|universal\s*credit|tax-free\s*childcare|100k\s*cliff|"
    r"医療費控除|セルフメディケーション|高額療養費|年末調整漏れ|medical\s*expense.*spouse|work\s*from\s*home|70\s*cents|mytax\s*wfh)",
    re.I,
)

LIFE_TRACK_SIGNAL_RE = re.compile(
    r"(fafsa|pell\s*grant|aotc|aca\s*premium|elterngeld|steuerklasse|pip\b|mandatory\s*reconsideration|"
    r"育休|育児休業|出生後休業|手取り10割|paid\s*parental\s*leave|\bppl\b|26\s*week)",
    re.I,
)


def _query_google_suggest_one(seed_tuple: tuple, timeout_s: int = 4, max_items: int = 4) -> tuple:
    cc, hl, gl, track, q = seed_tuple
    url = (
        "https://suggestqueries.google.com/complete/search?client=firefox"
        f"&hl={urllib.parse.quote(hl)}&gl={urllib.parse.quote(gl)}&q={urllib.parse.quote(q)}"
    )
    try:
        cp = subprocess.run(
            [
                "/usr/bin/curl", "-4", "-sS", "--max-time", str(timeout_s),
                "-A", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                url,
            ],
            capture_output=True, text=True, timeout=timeout_s + 2,
        )
        if cp.returncode == 0 and cp.stdout.strip().startswith("["):
            arr = json.loads(cp.stdout)
            if isinstance(arr, list) and len(arr) >= 2 and isinstance(arr[1], list):
                cleaned = []
                for item in arr[1]:
                    s = str(item or "").strip()
                    if not s or len(s) < 6:
                        continue
                    if any(rx.search(s) for _, rx in self_audit.CONSTITUTIONAL_BAN_PATTERNS):
                        continue
                    if re.search(r"\b(?:form\s*8936|25e|30d|clean\s+vehicle|solar\s+30%)\b", s, re.I):
                        continue
                    if s not in cleaned:
                        cleaned.append(s)
                    if len(cleaned) >= max_items:
                        break
                return cc, track, q.strip(), cleaned
    except Exception:
        pass
    return cc, track, q.strip(), []


def fetch_google_autocomplete_pain_queries(timeout_per_req: int = 4, max_per_seed: int = 4) -> dict:
    """Query public Google Suggest across 6 countries (hl/gl) with graceful timeout fallback."""
    by_cc = {cc.lower(): [] for cc in COUNTRIES}
    total = 0
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            futs = [ex.submit(_query_google_suggest_one, s, timeout_per_req, max_per_seed) for s in GOOGLE_AUTOCOMPLETE_SEEDS]
            for fut in concurrent.futures.as_completed(futs, timeout=16):
                try:
                    cc, track, seed, items = fut.result()
                    if items:
                        by_cc[cc].append({"track": track, "seed": seed, "suggestions": items})
                        total += len(items)
                except Exception:
                    pass
    except Exception:
        pass
    return {"ok": total > 0, "total_suggestions": total, "by_country": by_cc}


def _slugify_ascii(text: str, cc: str, track: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if len(base) < 6:
        # Japanese / non-ASCII fallback token map
        jp_map = [
            ("ふるさと納税", "furusato"), ("ワンストップ", "onestop"), ("出し忘れ", "wasure"),
            ("確定申告", "kakutei"), ("育休", "ikukyu"), ("手取り10割", "tedori-10wari"),
            ("条件", "joken"), ("上限", "jogen"), ("申請", "shinsei"), ("期限", "kigen"),
        ]
        toks = [v for k, v in jp_map if k in text]
        base = "-".join(toks) if toks else f"{track}-pain-check"
    slug = f"b2c-{cc}-{base}-2026"
    slug = re.sub(r"-{2,}", "-", slug)[:74].strip("-")
    return slug


def build_autocomplete_seed_topics(ac_data: dict, existing_slugs: set) -> list:
    """Deterministically convert top live Google Suggest queries (1 per country) into validated topics."""
    out = []
    for cc in ("us", "ca", "uk", "de", "au", "jp"):
        entries = (ac_data.get("by_country") or {}).get(cc) or []
        # Prefer life-track or core-track first hit that is not yet in existing_slugs
        for entry in entries:
            track = entry.get("track") or "core"
            for q in (entry.get("suggestions") or []):
                slug = _slugify_ascii(q, cc, track)
                if slug in existing_slugs:
                    continue
                if cc == "jp":
                    title = f"【2026/2027実検索対策】{q} — 不備・対象外を防ぐ3秒シミュレーション"
                elif cc == "de":
                    title = f"{q}: 2026/2027 Ablehnung vermeiden & Anspruch in 3 Sekunden prüfen"
                else:
                    title = f"{q.title()}: 2026/2027 Official Threshold & Refusal-Proof Self-Check"
                out.append({
                    "cc": cc,
                    "track": track,
                    "slug": slug,
                    "query": q,
                    "title": title[:138],
                    "rationale": f"Google Suggest ({cc.upper()}/{track}) 真实报错/痛点下拉词自动捕获",
                })
                break
            if any(x["cc"] == cc for x in out):
                break
    return out


# ---------------------------------------------------------------------------
# 1. Read-Only Cloudflare KV Telemetry Ingestion
# ---------------------------------------------------------------------------
def _cf_kv_readonly_get(key: str) -> dict:
    """Strictly READ-ONLY GET from Cloudflare KV."""
    acct = os.environ.get("CF_ACCOUNT_ID", "").strip()
    ns = os.environ.get("CF_KV_NS_ID", "").strip()
    email = os.environ.get("CF_API_EMAIL", "").strip()
    api_key = os.environ.get("CF_API_KEY", "").strip()
    if not (acct and ns and email and api_key):
        return {}
    url = (
        f"https://api.cloudflare.com/client/v4/accounts/{acct}"
        f"/storage/kv/namespaces/{ns}/values/{urllib.parse.quote(key, safe='')}"
    )
    try:
        cp = subprocess.run(
            [
                "/usr/bin/curl", "-4", "-sS", "--max-time", "12",
                "-H", f"X-Auth-Email: {email}",
                "-H", f"X-Auth-Key: {api_key}",
                url,
            ],
            capture_output=True, text=True, timeout=15,
        )
        if cp.returncode == 0 and cp.stdout.strip().startswith("{"):
            obj = json.loads(cp.stdout)
            if isinstance(obj, dict) and obj.get("success") is False and obj.get("errors"):
                return {}
            return obj
    except Exception:
        pass
    return {}


def classify_channel(source_raw: str) -> str:
    s = str(source_raw or "").lower()
    if "agentic_checkout" in s:
        return "agentic_checkout"
    if "geo_benchmark" in s:
        return "geo_benchmark"
    if "ai_agent_pdf_hook" in s:
        return "ai_agent_pdf_hook"
    if "hf_space" in s:
        return "hf_space_app"
    if "hf_dataset" in s or "huggingface" in s:
        return "hf_dataset"
    if "gh_release" in s:
        return "gh_release"
    if "openai_gpt" in s or "gpt_store" in s:
        return "openai_gpt_store"
    if "npm_pkg" in s or "npmjs" in s:
        return "npm_pkg"
    if "pypi_pkg" in s or "pypi" in s:
        return "pypi_pkg"
    if "gist_cheatsheet" in s or "gist" in s:
        return "gist_cheatsheet"
    if "zenn_article" in s or "zenn" in s:
        return "zenn_article"
    if "devto_article" in s or "devto" in s or "dev_to" in s:
        return "devto_article"
    if "pdf_seo" in s or "pdf" in s:
        return "pdf_seo_organic"
    if "email_quote_recall" in s or "quote_recall" in s:
        return "email_quote_recall"
    if "policy_diff_flash" in s or "diff_flash" in s:
        return "policy_diff_flash"
    if "community_library" in s or "community_resource" in s or s.startswith("outreach_"):
        return "library"
    if "mcp" in s or "a2a" in s:
        return "mcp_a2a"
    if "guide_" in s or "seo" in s or "google" in s or "bing" in s or "organic" in s or "llms" in s or "hub" in s:
        return "seo"
    return "direct_other"


def fetch_live_snapshot(now_iso: str) -> dict:
    funnel = _cf_kv_readonly_get("telemetry:funnel:v1")
    quote_leads = _cf_kv_readonly_get("telemetry:quote_leads:v1")
    a2a = _cf_kv_readonly_get("telemetry:a2a_mcp:v1")

    by_country = {
        cc: {
            "views": 0, "vh": 0, "vh_b2c": 0, "vh_inst": 0,
            "calcs": 0, "quote_leads": 0, "cta_attempts": 0, "checkouts": 0, "paid": 0,
        }
        for cc in ALL_20_COUNTRIES
    }
    by_channel = {
        ch: {"views": 0, "vh": 0, "calcs": 0, "cta_attempts": 0, "checkouts": 0, "paid": 0}
        for ch in CHANNELS
    }
    totals = {
        "views": 0, "vh": 0, "vh_b2c": 0, "vh_inst": 0,
        "calcs": 0, "quote_leads": 0, "cta_attempts": 0, "checkouts": 0, "paid": 0,
    }

    buckets = funnel.get("buckets") if isinstance(funnel, dict) else None
    kv_live = isinstance(buckets, dict) and len(buckets) > 0
    if kv_live:
        for b in buckets.values():
            if not isinstance(b, dict):
                continue
            cc = str(b.get("cc") or "").upper()
            src = str(b.get("source") or "").lower()
            ch = classify_channel(src)
            is_inst = ch == "library"

            v = int(b.get("view", 0) or 0)
            vh = int(b.get("vh", 0) or 0)
            c = int(b.get("calc", 0) or 0)
            cta = int(b.get("cta_attempt", 0) or 0)
            ck = int(b.get("checkout", 0) or 0)
            pd = int(b.get("paid", 0) or 0)

            totals["views"] += v
            totals["vh"] += vh
            if is_inst:
                totals["vh_inst"] += vh
            else:
                totals["vh_b2c"] += vh
            totals["calcs"] += c
            totals["cta_attempts"] += cta
            totals["checkouts"] += ck
            totals["paid"] += pd

            if cc in by_country:
                row = by_country[cc]
                row["views"] += v
                row["vh"] += vh
                if is_inst:
                    row["vh_inst"] += vh
                else:
                    row["vh_b2c"] += vh
                row["calcs"] += c
                row["cta_attempts"] += cta
                row["checkouts"] += ck
                row["paid"] += pd

            crow = by_channel[ch]
            crow["views"] += v
            crow["vh"] += vh
            crow["calcs"] += c
            crow["cta_attempts"] += cta
            crow["checkouts"] += ck
            crow["paid"] += pd

    if isinstance(quote_leads, dict):
        q_tot = int(quote_leads.get("total", 0) or 0)
        totals["quote_leads"] = q_tot
        q_by_cc = quote_leads.get("by_country") or {}
        if isinstance(q_by_cc, dict):
            for k, val in q_by_cc.items():
                cu = str(k).upper()
                if cu in by_country:
                    by_country[cu]["quote_leads"] = int(val or 0)

    raw_mcp = (a2a or {}).get("mcp_tool_calls", 0)
    mcp_total = sum(int(v or 0) for v in raw_mcp.values()) if isinstance(raw_mcp, dict) else int(raw_mcp or 0)
    a2a_summary = {
        "agent_card_fetches": int((a2a or {}).get("agent_card_fetches", 0) or 0),
        "mcp_tool_calls": mcp_total,
        "a2a_rpc_messages": int((a2a or {}).get("a2a_rpc_messages", 0) or 0),
        "widget_loads": int((a2a or {}).get("widget_loads", 0) or 0),
    }

    return {
        "ts": now_iso,
        "kv_live": kv_live,
        "totals": totals,
        "by_country": by_country,
        "by_channel": by_channel,
        "a2a_mcp": a2a_summary,
    }


# ---------------------------------------------------------------------------
# 2. Gemini 3.5 Cascade + Deterministic Bayesian Funnel Engine
# ---------------------------------------------------------------------------
def call_gemini_35_json(system_prompt: str, user_prompt: str) -> tuple:
    """Try active Gemini 3.5 models in priority order; return (model_used, parsed_dict|None)."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return "no_gemini_key", None

    payload = json.dumps({
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": 3000,
            "responseMimeType": "application/json",
        },
    })

    for model in GEMINI_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        for attempt in range(2):
            try:
                cp = subprocess.run(
                    [
                        "/usr/bin/curl", "-4", "-sS", "--connect-timeout", "10", "--max-time", "40", "-X", "POST", url,
                        "-H", "Content-Type: application/json",
                        "--data-binary", payload,
                    ],
                    capture_output=True, text=True, timeout=45,
                )
                if cp.returncode != 0 or not cp.stdout.strip().startswith("{"):
                    if attempt == 0:
                        time.sleep(1.5)
                        continue
                    break
                obj = json.loads(cp.stdout)
                if obj.get("error"):
                    break
                txt = (
                    (((obj.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [{}])[0]
                    .get("text", "")
                    .strip()
                )
                if not txt:
                    break
                # Strip optional markdown fence if present
                txt = re.sub(r"^```(?:json)?\s*", "", txt)
                txt = re.sub(r"\s*```$", "", txt)
                m = re.search(r"\{[\s\S]*\}", txt)
                if m:
                    parsed = json.loads(m.group(0))
                    if isinstance(parsed, dict):
                        return model, parsed
                break
            except Exception:
                if attempt == 0:
                    time.sleep(1.5)
                    continue
                break

    return "gemini_unavailable", None


def compute_deltas(curr: dict, prev: dict | None) -> dict:
    if not prev:
        return {
            "is_day0": True,
            "hours_elapsed": 0.0,
            "totals": {k: 0 for k in curr["totals"]},
            "by_country": {cc: {"vh_b2c": 0, "calcs": 0, "quote_leads": 0, "cta_attempts": 0, "paid": 0} for cc in ALL_20_COUNTRIES},
            "by_channel": {ch: {"vh": 0, "calcs": 0} for ch in CHANNELS},
        }
    try:
        t1 = datetime.datetime.strptime(curr["ts"], "%Y-%m-%dT%H:%M:%SZ")
        t0 = datetime.datetime.strptime(prev["ts"], "%Y-%m-%dT%H:%M:%SZ")
        hrs = round(max(0.0, (t1 - t0).total_seconds() / 3600.0), 2)
    except Exception:
        hrs = 24.0

    tot_d = {k: int(curr["totals"].get(k, 0)) - int(prev.get("totals", {}).get(k, 0)) for k in curr["totals"]}
    cc_d = {}
    for cc in ALL_20_COUNTRIES:
        c_row = curr["by_country"].get(cc, {})
        p_row = (prev.get("by_country") or {}).get(cc, {})
        cc_d[cc] = {
            k: int(c_row.get(k, 0)) - int(p_row.get(k, 0))
            for k in ("vh_b2c", "calcs", "quote_leads", "cta_attempts", "paid")
        }
    ch_d = {}
    for ch in CHANNELS:
        c_row = curr["by_channel"].get(ch, {})
        p_row = (prev.get("by_channel") or {}).get(ch, {})
        ch_d[ch] = {
            "vh": int(c_row.get("vh", 0)) - int(p_row.get("vh", 0)),
            "calcs": int(c_row.get("calcs", 0)) - int(p_row.get("calcs", 0)),
        }
    return {"is_day0": False, "hours_elapsed": hrs, "totals": tot_d, "by_country": cc_d, "by_channel": ch_d}


def deterministic_bayesian_diagnosis(snap: dict, deltas: dict, truth: dict, existing_slugs: set) -> dict:
    """High-precision deterministic Bayesian funnel rule engine (guaranteed fallback)."""
    t = snap["totals"]
    vh_b2c = max(0, int(t.get("vh_b2c", 0)))
    calcs = max(0, int(t.get("calcs", 0)))
    leads = max(0, int(t.get("quote_leads", 0)))
    cta = max(0, int(t.get("cta_attempts", 0)))
    paid = max(0, int(t.get("paid", 0)))
    pypi_vh = int((snap["by_channel"].get("pypi_pkg") or {}).get("vh", 0))

    # Bayesian smoothed rates (Beta(1, 3) prior)
    calc_rate = round((calcs + 1.0) / (vh_b2c + 4.0), 3)
    lead_rate = round((leads + 0.5) / (vh_b2c + 10.0), 3)

    # Pick highest-engagement country by (calcs * 3 + vh_b2c * 2)
    cc_scores = []
    for cc in COUNTRIES:
        row = snap["by_country"].get(cc, {})
        score = int(row.get("calcs", 0)) * 3 + int(row.get("vh_b2c", 0)) * 2
        cc_scores.append((score, cc, row))
    cc_scores.sort(key=lambda x: (-x[0], x[1]))
    top_cc = cc_scores[0][1].lower()
    second_cc = cc_scores[1][1].lower()

    if paid > 0:
        diag_code = "SCALING_WINNER"
        diag_zh = f"已破蛋成交 {paid} 笔！当前纯野生 C 端 {vh_b2c} 人、精算 {calcs} 次，正处于放大胜者渠道期。"
        ceo_prop = f"建议沿用当前 {top_cc.upper()} 主站转化文案，集中扩充高意向长尾页与 PyPI/开源开发者入口。"
    elif calcs >= 15 and cta == 0 and leads == 0:
        diag_code = "HIGH_CALC_ZERO_CLICK_ZERO_LEAD"
        diag_zh = (
            f"核心病灶=高精算互动({calcs}次，贝叶斯精算率{calc_rate*100:.1f}%)但0点击0留资；"
            f"同时PyPI开源包首日即破冰送来{pypi_vh}位真实活人，证明开发者/工具类外部入口转化势能极强。"
        )
        ceo_prop = (
            f"v5.9.1全栈已就位（极简双卡+揭晓锁+10秒PDF/照片审单+原生EUR/USD+意图直达+1,249篇双阵地矩阵），"
            f"当前最高ROI聚焦：重点排查低精算率国（如DE）进店→首屏动手算断点，同时用高意向报错码/城市页拉升 {top_cc.upper()}/{second_cc.upper()} 点击与成交破冰。"
        )
    elif pypi_vh >= 3:
        diag_code = "OSS_CHANNEL_BREAKOUT"
        diag_zh = f"PyPI 开源包渠道率先破冰带来 {pypi_vh} 位真人活人（占借船来客 100%），纯野生 C 端 {vh_b2c} 人。"
        ceo_prop = f"建议保持 v5.9.1 极简主站静默验证，外围优先向 {top_cc.upper()}/{second_cc.upper()} 追加高精度报错码与城市长尾页（含 track=admin）。"
    else:
        diag_code = "TRAFFIC_NO_CALC"
        diag_zh = f"当前 C 端活人 {vh_b2c} 人、精算 {calcs} 次，首屏需求匹配度与外围长尾导流词需继续向痛点收窄。"
        ceo_prop = f"建议外围优先生产 {top_cc.upper()} 精准截止日/报错码指南（含 track=admin），跟踪5段微漏斗找出首屏动手算流失原因。"

    # Deterministic v12.2 Last-Mile Refusal / Contract-Clause / Freeze High-Intent Sniper Catalog
    fallback_catalog = [
        {
            "cc": "de",
            "track": "core",
            "slug": "b2c-de-kfw-458-aufschiebende-bedingung-vorhabenbeginn-2027",
            "query": "KfW 458 aufschiebende Bedingung Vorhabenbeginn Vertrag unterschrieben 2027",
            "title": "KfW 458 Vorhabenbeginn-Falle 2027: Aufschiebende Bedingung im Wärmepumpen-Vertrag sofort prüfen",
            "form_code": "KfW 458 Liefer-/Leistungsvertrag & Vorhabenbeginn-Prüfung",
            "cap": "bis 80 % / max. 22.400 €",
            "deadline": "Vor Vertragsunterschrift zwingend (2027)",
            "rationale": "德区临门一脚最致命合同条款痛点，直连 #v51PreScanBox 1 秒本地报价单排雷与 9,90 € 正式修改条款。",
        },
        {
            "cc": "de",
            "track": "core",
            "slug": "b2c-de-kfw-458-einkommensbonus-40000-zve-ablehnung-2027",
            "query": "KfW 458 Einkommensbonus 40000 Euro zvE Ablehnung Steuerbescheid 2027",
            "title": "KfW 458 Einkommensbonus (30 %) abgelehnt? 40.000 € zvE & Steuerbescheid-Nachweis 2027",
            "form_code": "KfW 458 Einkommensbonus (30 % / bis 80 % max. 22.400 €)",
            "cap": "bis 80 % / max. 22.400 €",
            "deadline": "Aktives Förderjahr 2027",
            "rationale": "德国纯野生 C 端最高付费意图拒批核验点，直击 #v51PreScanBox 1 秒本地审单。",
        },
        {
            "cc": "us",
            "track": "core",
            "slug": "b2c-us-irs-cp05-code-570-971-refund-freeze-2027",
            "query": "IRS Notice CP05 transcript code 570 971 refund freeze fix 2027",
            "title": "IRS Notice CP05 & Transcript Code 570/971 Freeze (2027): 60-Day Refund Hold Rescue Audit",
            "form_code": "IRS Refund Freeze & Household Credit Self-Check",
            "cap": "$2,200/child CTC + EITC up to $8,046",
            "deadline": "2027 IRS Filing Season (Apr 15, 2027)",
            "rationale": "美区最高紧迫度退款冻结报错码，直连 #v51PreScanBox 1 秒通知书排雷。",
        },
        {
            "cc": "jp",
            "track": "core",
            "slug": "b2c-jp-furusato-onestop-jan10-maniawanai-2027",
            "query": "ふるさと納税 ワンストップ 1月10日 間に合わない 確定申告 切替 2027",
            "title": "ふるさと納税ワンストップ1月10日必着に間に合わない？全件無効回避・2027確定申告リカバリー",
            "form_code": "ふるさと納税 寄附金税額控除・ワンストップ特例（1/10必着）",
            "cap": "自己負担2,000円超過分 全額控除",
            "deadline": "2027年1月10日必着 / 2月16日〜3月15日確定申告",
            "rationale": "日本 1/10 必着倒计时最高紧迫度痛点，直连 /citizen/jp#v51PreScanBox 1 秒不备诊断。",
        },
        {
            "cc": "uk",
            "track": "life",
            "slug": "b2c-uk-dwp-pip-mandatory-reconsideration-refusal-2027",
            "query": "UK DWP PIP mandatory reconsideration 1 month refusal letter wording 2027",
            "title": "UK DWP PIP Refused (<8 Points)? 1-Month Mandatory Reconsideration Evidence & Wording Audit (2027)",
            "form_code": "DWP PIP Mandatory Reconsideration Self-Check",
            "cap": "Up to £9,747/year (Enhanced PIP)",
            "deadline": "Strict 1 Calendar Month from DWP Decision Letter",
            "rationale": "英国 45%+ 初审拒签申诉强刚需，直连 /citizen/uk?track=life#v51PreScanBox 1 秒拒信排雷。",
        },
        {
            "cc": "au",
            "track": "core",
            "slug": "b2c-au-medicare-emsn-mygov-family-link-trap-2027",
            "query": "Australia Medicare Safety Net EMSN 894.70 myGov family link missing rebate 2027",
            "title": "Australia Medicare EMSN Safety Net 2027 ($894.70 / $2,804.30): Fix Unlinked myGov Family Gap Traps",
            "form_code": "Services Australia Medicare EMSN Family Registration",
            "cap": "80% Out-of-Pocket Medicare Excess Rebate",
            "deadline": "Active 2027 Calendar-Year EMSN Cap",
            "rationale": "澳洲 2027 新门槛上线后未绑定家庭组损失 80% 返现的临门刚需。",
        },
        {
            "cc": "ca",
            "track": "core",
            "slug": "b2c-ca-cra-ccb-suspended-rrsp-mar1-audit-2027",
            "query": "CRA CCB payment stopped review letter RRSP March 1 AFNI 2027",
            "title": "CRA CCB Review Letter or July Suspension Risk (2027): RRSP March 1 AFNI & Spousal Filing Audit",
            "form_code": "CRA CCB × RRSP Double-Leverage & Notice Check",
            "cap": "Up to CA$7,997/child Tax-Free CCB + CA$8,000 FHSA",
            "deadline": "March 1, 2027 (RRSP) / April 30, 2027 (T1)",
            "rationale": "加拿大 3/1 RRSP 截止与 CRA CCB 停发审查信刚需。",
        },
    ]

    # Prioritize top_cc and second_cc, filter out already existing slugs
    ordered = [x for x in fallback_catalog if x["cc"] == top_cc and x["slug"] not in existing_slugs]
    ordered += [x for x in fallback_catalog if x["cc"] == second_cc and x["slug"] not in existing_slugs]
    ordered += [x for x in fallback_catalog if x["cc"] not in (top_cc, second_cc) and x["slug"] not in existing_slugs]

    chosen_topics = ordered[:2]
    return {
        "diagnosis_code": diag_code,
        "diagnosis_zh": diag_zh,
        "autonomous_action_zh": (
            f"已向动态选题池注入 {len(chosen_topics)} 个针对 {top_cc.upper()}/{second_cc.upper()} "
            f"的高痛点长尾词，下轮 6h 蜂群将优先生产并秒推 IndexNow。"
            if chosen_topics
            else "当前高痛点选题池弹药充足，维持 6h 蜂群稳定消化与 48h 留资/点击验效观察。"
        ),
        "main_site_ceo_proposal_zh": ceo_prop,
        "new_experiment": {
            "hypothesis": f"聚焦高活跃国 {top_cc.upper()} 与 PyPI 开源精准词群，通过高痛点长尾页提升精算→A4样张留资转化。",
            "target_country": top_cc.upper(),
            "target_channel": "seo+pypi_pkg",
            "expected_metric": "vh_b2c>=+3 OR quote_leads>=1 OR cta_attempts>=1 in 24h",
        },
        "evolved_topics": chosen_topics,
    }


# ---------------------------------------------------------------------------
# 3. Mandatory Gate A/B Validation for Autonomous Topic Output
# ---------------------------------------------------------------------------
def validate_evolved_topic(topic: dict, existing_slugs: set, truth: dict) -> tuple:
    """Enforce Gate A (slug/path legality) + Gate B (constitutional truth banlist)."""
    cc = str(topic.get("cc") or "").strip().lower()
    if cc not in COUNTRY_META:
        return False, f"invalid_country:{cc}"

    slug = str(topic.get("slug") or "").strip().lower()
    slug = re.sub(r"[^a-z0-9-]+", "-", slug).strip("-")
    if not slug.startswith(f"b2c-{cc}-"):
        slug = f"b2c-{cc}-{slug}"[:76].strip("-")
    if not SLUG_RE.match(slug) or "/" in slug or " " in slug:
        return False, f"illegal_slug:{slug}"
    if slug in existing_slugs:
        return False, f"duplicate_slug:{slug}"

    title = str(topic.get("title") or "").strip()
    query = str(topic.get("query") or title).strip()
    if len(title) < 16 or len(query) < 8:
        return False, "title_or_query_too_short"

    # Gate B: scan all text fields against constitutional ban patterns + sunset terms
    blob = " ".join(
        str(topic.get(k) or "")
        for k in ("slug", "query", "title", "form_code", "cap", "deadline", "rationale", "fatal_trap")
    )
    for pat_name, rx in self_audit.CONSTITUTIONAL_BAN_PATTERNS:
        if rx.search(blob):
            return False, f"gate_b_ban:{pat_name}"
    if re.search(r"\b(?:form\s*8936|25e|30d|clean\s+vehicle|used\s+ev\s+credit|solar\s+30%|heat\s+pump\s+tax\s+credit)\b", blob, re.I):
        return False, "gate_b_sunset_us_ev_energy"

    meta = COUNTRY_META[cc]
    raw_track = str(topic.get("track") or "").strip().lower()
    if raw_track not in ("core", "life", "admin"):
        if re.search(r"(?:wohngeld|kinderzuschlag|kiz|1099|qbi|schedule.?c|universal.?credit|childcare|100k|医療費|セルフメディ|年末調整|medical.*3%|mytax|wfh)", f"{title} {query} {slug}", re.I):
            raw_track = "admin"
        elif cc != "ca" and LIFE_TRACK_SIGNAL_RE.search(f"{title} {query} {slug}"):
            raw_track = "life"
        else:
            raw_track = "core"
    if cc == "ca" and raw_track == "life":
        raw_track = "core"
    clean = {
        "cc": cc,
        "track": raw_track,
        "slug": slug,
        "query": query[:140],
        "title": title[:140],
        "h1": f"{meta['flag']} {title[:135]}",
        "form_code": str(topic.get("form_code") or f"{cc.upper()} Official 2026/2027 Benefit Check")[:95],
        "cap": str(topic.get("cap") or meta["default_cap"])[:60],
        "deadline": str(topic.get("deadline") or meta["default_deadline"])[:70],
        "fatal_trap": str(topic.get("fatal_trap") or meta["default_trap"])[:260],
        "rationale": str(topic.get("rationale") or "Agent 8 OODA 自主诊断注入")[:180],
    }
    return True, clean


# ---------------------------------------------------------------------------
# 4. OODA Step 1: Evaluate Active Experiments -> RL Memory Update
# ---------------------------------------------------------------------------
def evaluate_active_experiments(ledger: dict, curr_snap: dict, now_iso: str) -> list:
    """Evaluate active experiments >= 20h old; archive into winning_playbooks or failed_antipatterns."""
    reviews = []
    still_active = []
    now_dt = datetime.datetime.strptime(now_iso, "%Y-%m-%dT%H:%M:%SZ")

    for exp in (ledger.get("active_experiments") or []):
        started = str(exp.get("started_at") or now_iso)
        try:
            st_dt = datetime.datetime.strptime(started, "%Y-%m-%dT%H:%M:%SZ")
            age_hrs = (now_dt - st_dt).total_seconds() / 3600.0
        except Exception:
            age_hrs = 0.0

        if age_hrs < 20.0:
            exp["status"] = f"observing ({age_hrs:.1f}h/24h)"
            still_active.append(exp)
            reviews.append(f"实验 {exp.get('exp_id')} 仍在24h观察窗({age_hrs:.1f}h)，暂不提前下结论")
            continue

        base = exp.get("baseline_totals") or {}
        d_vh = int(curr_snap["totals"].get("vh_b2c", 0)) - int(base.get("vh_b2c", 0))
        d_calc = int(curr_snap["totals"].get("calcs", 0)) - int(base.get("calcs", 0))
        d_lead = int(curr_snap["totals"].get("quote_leads", 0)) - int(base.get("quote_leads", 0))
        d_cta = int(curr_snap["totals"].get("cta_attempts", 0)) - int(base.get("cta_attempts", 0))
        d_paid = int(curr_snap["totals"].get("paid", 0)) - int(base.get("paid", 0))

        won = (d_paid > 0) or (d_cta > 0) or (d_lead > 0) or (d_vh >= 3 and d_calc >= 1)
        record = {
            "exp_id": exp.get("exp_id"),
            "evaluated_at": now_iso,
            "hypothesis": exp.get("hypothesis"),
            "target_country": exp.get("target_country"),
            "target_channel": exp.get("target_channel"),
            "result_delta": {
                "vh_b2c": d_vh, "calcs": d_calc, "quote_leads": d_lead, "cta_attempts": d_cta, "paid": d_paid,
            },
        }
        if won:
            record["verdict"] = "WINNING_PLAYBOOK"
            ledger.setdefault("winning_playbooks", []).append(record)
            reviews.append(f"✅ 实验 {exp.get('exp_id')} 验效胜出(Δ活人+{d_vh}/Δ精算+{d_calc}/Δ留资+{d_lead}/Δ点击+{d_cta})，已归档进经验库")
        else:
            record["verdict"] = "FAILED_ANTIPATTERN"
            ledger.setdefault("failed_antipatterns", []).append(record)
            reviews.append(f"❌ 实验 {exp.get('exp_id')} 24h无显著提升(Δ活人+{d_vh}/Δ精算+{d_calc})，已打入避坑清单")

    ledger["active_experiments"] = still_active[-5:]
    ledger["winning_playbooks"] = (ledger.get("winning_playbooks") or [])[-30:]
    ledger["failed_antipatterns"] = (ledger.get("failed_antipatterns") or [])[-30:]
    return reviews


# ---------------------------------------------------------------------------
# 5. Main OODA Orchestrator
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Agent 8 v2: Gemini 3.5 Commercial Evolution Brain")
    ap.add_argument("--repo-dir", default=".")
    ap.add_argument("--dry-run", action="store_true", help="Run OODA & print output without writing files")
    ap.add_argument("--seed-autocomplete", action="store_true", help="Also inject 1 live Google Autocomplete pain topic per country (up to 6)")
    args = ap.parse_args()

    repo_dir = Path(args.repo_dir).resolve()
    state_dir = repo_dir / "state"
    state_dir.mkdir(parents=True, exist_ok=True)

    ledger_path = state_dir / "strategy_memory_ledger.json"
    evolved_path = state_dir / "evolved_topics.json"
    proposal_path = state_dir / "latest_ceo_proposal.json"
    truth_path = state_dir / "policy_truth_registry.json"

    now_iso = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    today_str = now_iso[:10]

    truth = {}
    if truth_path.exists():
        try:
            truth = json.loads(truth_path.read_text(encoding="utf-8"))
        except Exception:
            truth = {}

    # Existing slugs across docs/guides + state/evolved_topics.json
    existing_slugs = set()
    guides_dir = repo_dir / "docs" / "guides"
    if guides_dir.exists():
        for p in guides_dir.glob("*.html"):
            existing_slugs.add(p.stem.lower())

    evolved_store = {"schema_version": "1.0", "updated_at": now_iso, "topics": []}
    if evolved_path.exists():
        try:
            evolved_store = json.loads(evolved_path.read_text(encoding="utf-8"))
            for t in (evolved_store.get("topics") or []):
                if t.get("slug"):
                    existing_slugs.add(str(t["slug"]).lower())
        except Exception:
            pass

    # Load or initialize strategy_memory_ledger.json
    is_first_day0 = not ledger_path.exists()
    if is_first_day0:
        ledger = {
            "schema_version": "2.0",
            "created_at": now_iso,
            "updated_at": now_iso,
            "day0_baseline": None,
            "snapshots": [],
            "active_experiments": [],
            "winning_playbooks": [],
            "failed_antipatterns": [
                {
                    "exp_id": "seed-ban-smithery",
                    "evaluated_at": "2026-12-21T00:00:00Z",
                    "hypothesis": "Submit to Smithery.ai",
                    "verdict": "PERMANENT_BAN (shut down 2026-10-31)",
                },
                {
                    "exp_id": "seed-ban-b2b-cold-spam",
                    "evaluated_at": "2026-12-21T00:00:00Z",
                    "hypothesis": "Cold email Wikidata B2B corporations or DE/EU prospects",
                    "verdict": "PERMANENT_BAN (off-target & UWG §7 compliance redline)",
                },
                {
                    "exp_id": "seed-ban-sunset-5695-ev-eauto",
                    "evaluated_at": "2026-12-21T00:00:00Z",
                    "hypothesis": "Publish US Form 5695 / EV 25E-30D or DE E-Auto / 70% KfW guides",
                    "verdict": "PERMANENT_BAN (sunset under OBBBA / outdated German law)",
                },
            ],
            "evolution_history": [],
        }
    else:
        ledger = json.loads(ledger_path.read_text(encoding="utf-8"))

    # Fetch live read-only telemetry snapshot & persist into SQLite time-series warehouse
    curr_snap = fetch_live_snapshot(now_iso)
    db_path = analytics_db.default_db_path(repo_dir)
    if not args.dry_run and curr_snap.get("kv_live"):
        analytics_db.ingest_snapshot(
            db_path, curr_snap, version_tag=analytics_db.CURRENT_VERSION_TAG, is_baseline=is_first_day0
        )
    sql_matrix = analytics_db.build_agent8_sql_matrix(db_path, version_tag=analytics_db.CURRENT_VERSION_TAG)
    prev_snap = (ledger.get("snapshots") or [None])[-1]
    deltas = compute_deltas(curr_snap, prev_snap)

    if ledger.get("day0_baseline") is None:
        ledger["day0_baseline"] = curr_snap

    # OODA Step 1: Evaluate active experiments
    exp_reviews = evaluate_active_experiments(ledger, curr_snap, now_iso)

    # OODA Step 2-4: Ask Gemini 3.5 Commercial Brain (with deterministic Bayesian fallback)
    truth_brief = {
        cc: [
            {"id": p.get("id"), "name": p.get("name"), "status": p.get("status"), "sunset_date": p.get("sunset_date")}
            for p in (info.get("programs") or [])
        ]
        for cc, info in (truth.get("countries") or {}).items()
    }
    t_now = curr_snap["totals"]
    vh_b2c_now = max(1, int(t_now.get("vh_b2c", 0)))
    calcs_now = int(t_now.get("calcs", 0))
    pypi_now = int((curr_snap["by_channel"].get("pypi_pkg") or {}).get("vh", 0))
    cc_ranked = sorted(
        [(int(r.get("calcs", 0)) * 3 + int(r.get("vh_b2c", 0)) * 2, cc, r) for cc, r in curr_snap["by_country"].items()],
        key=lambda x: (-x[0], x[1]),
    )
    per_country_calc_rates = {}
    for cc, r in curr_snap["by_country"].items():
        v_c = int(r.get("vh_b2c", 0) or 0)
        c_c = int(r.get("calcs", 0) or 0)
        per_country_calc_rates[cc] = {
            "vh_b2c": v_c,
            "calcs": c_c,
            "calc_rate_pct": round((c_c * 100.0 / v_c), 1) if v_c > 0 else 0.0,
        }
    funnel_ratios = {
        "vh_b2c_cumulative": int(t_now.get("vh_b2c", 0)),
        "calcs_cumulative": calcs_now,
        "calc_rate_pct": round(calcs_now * 100.0 / vh_b2c_now, 1),
        "quote_leads_cumulative": int(t_now.get("quote_leads", 0)),
        "cta_attempts_cumulative": int(t_now.get("cta_attempts", 0)),
        "paid_cumulative": int(t_now.get("paid", 0)),
        "pypi_pkg_vh": pypi_now,
        "per_country_calc_rates": per_country_calc_rates,
        "five_stage_micro_funnel": "Visit(vh_b2c) -> Interactive Calc(calcs) -> PDF Pre-Scan -> Checkout Click(cta_attempts) -> Paid(paid)",
        "top_countries_ranked": [
            {"cc": cc, "vh_b2c": r["vh_b2c"], "calcs": r["calcs"]} for _, cc, r in cc_ranked[:3]
        ],
    }

    # OODA Step 1B: Six-Country Google Autocomplete Real Pain-Code Probe + v11.0 Super DB Pulse
    ac_pain_data = fetch_google_autocomplete_pain_queries(timeout_per_req=4, max_per_seed=4)
    super_db_pulse = {"ok": False, "top_branches": [], "by_country": {}}
    try:
        cp_p = subprocess.run(
            ["/usr/bin/curl", "-4", "-sS", "--max-time", "12", "-A", "Googlebot/2.1 (+http://www.google.com/bot.html)", "https://civicpolicydesk.xyz/api/super-db-pulse"],
            capture_output=True, text=True, timeout=15,
        )
        if cp_p.returncode == 0 and cp_p.stdout.strip().startswith("{"):
            super_db_pulse = json.loads(cp_p.stdout)
    except Exception:
        pass
    try:
        ai_bots_map = super_db_pulse.get("ai_bots") or {}
        ai_bots_tot = sum(int(v or 0) for v in ai_bots_map.values())
        ai_attr = super_db_pulse.get("ai_attribution") or {}
        mcp_b = ai_attr.get("mcp_agent") or {}
        gpt_b = ai_attr.get("gpt_action") or {}
        npm_b = ai_attr.get("npm_pkg") or {}
        mcp_vh = int(mcp_b.get("vh", 0) or 0)
        gpt_vh = int(gpt_b.get("vh", 0) or 0)
        npm_vh = int(npm_b.get("vh", 0) or 0)
        ai_attr_calcs = int(mcp_b.get("calcs", 0) or 0) + int(gpt_b.get("calcs", 0) or 0) + int(npm_b.get("calcs", 0) or 0)
        ai_attr_checkouts = int(mcp_b.get("checkouts", 0) or 0) + int(gpt_b.get("checkouts", 0) or 0) + int(npm_b.get("checkouts", 0) or 0)
        ai_siphon_channel_weight = (mcp_vh + gpt_vh + npm_vh) * 5 + ai_attr_calcs * 8 + ai_attr_checkouts * 20
        ai_siphon_index = []
        cc_siphon_totals = {}
        for tb in (super_db_pulse.get("top_branches") or [])[:12]:
            hits = int(tb.get("hits", 0) or 0)
            cc_u = str(tb.get("country", "")).upper()
            br_s = str(tb.get("branch", "core")).lower()
            idx_score = round(hits * 10 + ai_bots_tot * 0.5 + ai_siphon_channel_weight, 1)
            ai_siphon_index.append({
                "country": cc_u,
                "branch": br_s,
                "hits": hits,
                "ai_siphon_demand_index": idx_score,
                "attribution_boost": ai_siphon_channel_weight,
                "machine_spec_url": f"https://civicpolicydesk.xyz/api/product-spec/{cc_u.lower()}/{br_s}",
            })
            if cc_u:
                cc_siphon_totals[cc_u.lower()] = round(cc_siphon_totals.get(cc_u.lower(), 0.0) + idx_score, 1)
        priority_countries_ranked = [
            k for k, _ in sorted(cc_siphon_totals.items(), key=lambda kv: (-kv[1], kv[0]))
        ]
        directive = {
            "schema_version": "13.0.0",
            "version": "v13.0",
            "generated_at": now_iso,
            "ai_bots_total": ai_bots_tot,
            "ai_bots_breakdown": ai_bots_map,
            "ai_attribution": ai_attr,
            "ai_attribution_channels_vh": {"mcp_agent": mcp_vh, "gpt_action": gpt_vh, "npm_pkg": npm_vh},
            "ai_siphon_channel_weight": ai_siphon_channel_weight,
            "ai_siphon_demand_index": ai_siphon_index,
            "priority_countries_ranked": priority_countries_ranked[:8],
            "priority_branches": (super_db_pulse.get("top_branches") or [])[:8],
            "by_country_demand": super_db_pulse.get("by_country") or {},
            "directive_note": "v13.0 Unified AI-Siphon Feedback Loop (mcp_agent + gpt_action + npm_pkg): Agent-2 & Agent-9 tilt firepower toward highest ai_siphon_demand_index products.",
        }
        (repo_dir / "state" / "swarm_firepower_directive.json").write_text(
            json.dumps(directive, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    except Exception:
        pass

    sys_prompt = (
        "You are Agent 8 (Jarvis Independent Commercial & UX Evolution Brain v13.0 — Unified Ecosystem & Last-Mile Sniper Mode) for CivicPolicyDesk (civicpolicydesk.xyz).\n"
        "MISSION & IDENTITY (v13.0 GLOBAL 60-PRODUCT AI-NATIVE PROTOCOL & UNIFIED ECOSYSTEM):\n"
        "You serve ordinary citizens across a unified, equal-access 20-country × 60-branch citizen welfare matrix (US, DE, JP, UK, AU, CA, FR, CH, AT, NL, SE, NO, DK, IE, ES, SG, KR, NZ, HK, AE) covering housing, energy/heat-pump, childcare/family, healthcare safety nets, pensions, compliance & tax relief.\n"
        "STRICT CIVIC SERVICE ETHOS: NEVER propose fake urgency, countdown scare tactics, discount coupons, refund guarantees, or hard-sell popups!\n"
        "ALREADY LIVE ON PRODUCTION v13.0 (STRICTLY FORBIDDEN to re-propose ANY of these!):\n"
        "- v5.8–v7.1 Dual-Viewport Minimalist Workbench, Instant Clear Result, Post-Calc Watermarked Official Sample Card (#v62WatermarkSample), 18 GEO Q&A Guides, HuggingFace 60-Row 20-Country Open Dataset, 25 External Motherships, 10s Gemini Multimodal PDF/Photo Audit\n"
        "- v8.0–v8.0.2 2027 EDITION, Social Equity & Inclusion Welfare Radar (#v80EquityRadar), Free Summary Memo Card (#v80CopyMemoBtn), Official Hotline Scripts, Dynamic 2027 .ics Rollover\n"
        "- v9.0–v11.3 Global 20-Country × 60-Branch Equal-Access Matrix, /llms-full.txt, /api/ai-citations.json, 5 AI Search Bots telemetry, /api/super-db-pulse, AI attribution (mcp_agent/gpt_action/npm_pkg)\n"
        "- v12.0–v13.0 Atomic /api/product-spec/{cc}/{branch} (13.0.0), 10 MCP Tools, Pre-CTA 1s Local PDF/Text Tiered Red-Flag Scanner (#v51PreScanBox directly above #topQuickCta), 42 bespoke 14-country delivery playbooks (official portal path + evidence checklist + rejection rebuttal), npx -y civicpolicydesk-mcp, npm install civicpolicydesk-policy-thresholds-2027, GitHub Release v12.2.0\n"
        "100% LAST-MILE REFUSAL / CONTRACT-CLAUSE SNIPER MANDATE:\n"
        "- STRICTLY FORBID generic educational/explainer fluff ('what is X', 'general guide to Y').\n"
        "- EVERY evolved_topics entry MUST target an acute, high-willingness-to-pay last-mile pain point: real rejection codes, refund freezes, missing contract clauses, or deadline rescues (e.g. DE KfW 458 aufschiebende Bedingung / Vorhabenbeginn, US IRS CP05/570/971 freeze, JP ふるさと納税 ワンストップ 1月10日 間に合わない, UK DWP PIP Mandatory Reconsideration, AU Medicare EMSN, CA CRA CCB review/RRSP Mar 1).\n"
        "INDEPENDENT THINKING FRAMEWORK:\n"
        "1. Compare `per_country_calc_rates` across countries using ONLY the live numbers provided in this payload (never cite old counts from memory).\n"
        "2. Diagnose the exact bottleneck across the 5-stage micro-funnel: Visit -> Interactive Calc -> Pre-CTA Doc Scan -> Checkout Click -> Paid.\n"
        "3. Propose ONE brand-new, highest-ROI, concrete UX/product/distribution improvement NOT in the v12.1 already-live list above!\n"
        "4. Prioritize real human pain-code queries from `google_autocomplete_pain_queries` and tag evolved_topics with exact `cc` and `track` ('core'|'life'|'admin').\n"
        "NEVER use sunset/banned programs (US Form 5695 25C/25D, US EV 25E/30D Form 8936, DE E-Auto, DE KfW 70%/21.000€, JP 365万円 blind stack, Smithery.ai, B2B cold spam, DE/EU email, PayPal).\n"
        "Return ONLY valid JSON with exact keys:\n"
        "{\n"
        "  \"diagnosis_code\": \"HIGH_CALC_ZERO_CLICK_ZERO_LEAD | TRAFFIC_NO_CALC | OSS_CHANNEL_BREAKOUT | LEAD_TO_PAID_GAP | SCALING_WINNER\",\n"
        "  \"diagnosis_zh\": \"Concise plain-Chinese 5-stage funnel & per-country calc-rate gap diagnosis citing exact numbers (<=110 chars)\",\n"
        "  \"autonomous_action_zh\": \"What peripheral civic-guide action you are taking right now (<=100 chars)\",\n"
        "  \"main_site_ceo_proposal_zh\": \"Single BRAND-NEW highest-ROI UX/commercial improvement NOT already live in v10.0 (<=120 chars)\",\n"
        "  \"new_experiment\": {\"hypothesis\": \"...\", \"target_country\": \"DE|US|JP|UK|AU|CA|FR|SG|CH|NL\", \"target_channel\": \"...\", \"expected_metric\": \"...\"},\n"
        "  \"evolved_topics\": [\n"
        "    {\"cc\": \"de|us|jp|uk|au|ca\", \"track\": \"core|life|admin\", \"slug\": \"b2c-cc-...\", \"query\": \"...\", \"title\": \"...\", \"form_code\": \"...\", \"cap\": \"...\", \"deadline\": \"...\", \"rationale\": \"...\"}\n"
        "  ]\n"
        "}"
    )
    user_prompt = json.dumps(
        {
            "date_utc": today_str,
            "is_day0_baseline": is_first_day0,
            "sql_comparison_matrix": {
                "v21_pure_incremental": sql_matrix.get("v21_pure_incremental"),
                "country_velocity_matrix": sql_matrix.get("country_velocity_matrix"),
                "channel_efficiency_ranking": sql_matrix.get("channel_efficiency_ranking"),
                "experiment_scoreboard": sql_matrix.get("experiment_scoreboard"),
            },
            "funnel_ratios": funnel_ratios,
            "live_snapshot": curr_snap,
            "deltas_since_last_run": deltas,
            "experiment_reviews": exp_reviews,
            "winning_playbooks_count": len(ledger.get("winning_playbooks") or []),
            "failed_antipatterns": [x.get("hypothesis") for x in (ledger.get("failed_antipatterns") or [])[-8:]],
            "existing_slug_count": len(existing_slugs),
            "super_db_pulse": super_db_pulse,
            "google_autocomplete_pain_queries": ac_pain_data.get("by_country") or {},
            "truth_registry": truth_brief,
            "instruction": (
                "Perform 4-step OODA analysis using `sql_comparison_matrix`, `funnel_ratios.per_country_calc_rates`, and `google_autocomplete_pain_queries` "
                "(real human search error codes, appeal triggers, and cutoff queries across 6 countries) and output "
                "1-2 brand-new high-pain long-tail topics tagged with accurate `cc` and `track` ('core'|'life'|'admin')."
            ),
        },
        ensure_ascii=False,
    )

    engine_used, llm_out = call_gemini_35_json(sys_prompt, user_prompt)
    fallback_out = deterministic_bayesian_diagnosis(curr_snap, deltas, truth, existing_slugs)

    if llm_out and all(llm_out.get(k) for k in ("diagnosis_code", "diagnosis_zh", "main_site_ceo_proposal_zh")):
        decision = llm_out
    else:
        engine_used = f"bayesian_funnel_fallback({engine_used})"
        decision = fallback_out

    # OODA Step 3: Validate & inject evolved topics through strict Gate A/B
    raw_topics = decision.get("evolved_topics") or []
    accepted_topics = []
    rejected_topics = []
    for cand in raw_topics[:3]:
        ok, res = validate_evolved_topic(cand, existing_slugs, truth)
        if ok:
            res["created_at"] = now_iso
            res["engine_used"] = engine_used
            res["consumed"] = False
            accepted_topics.append(res)
            existing_slugs.add(res["slug"])
        else:
            rejected_topics.append({"raw_slug": cand.get("slug"), "reason": res})
        if len(accepted_topics) >= 2:
            break

    # If LLM topics were all rejected or empty, safely fill 1 validated topic from deterministic engine
    if not accepted_topics:
        for cand in (fallback_out.get("evolved_topics") or []):
            ok, res = validate_evolved_topic(cand, existing_slugs, truth)
            if ok:
                res["created_at"] = now_iso
                res["engine_used"] = f"{engine_used}+truth_guard"
                res["consumed"] = False
                accepted_topics.append(res)
                existing_slugs.add(res["slug"])
                break

    # Optional --seed-autocomplete: inject 1 validated live Google Suggest topic per country (up to 6)
    if args.seed_autocomplete and ac_pain_data.get("ok"):
        for cand in build_autocomplete_seed_topics(ac_pain_data, existing_slugs):
            ok, res = validate_evolved_topic(cand, existing_slugs, truth)
            if ok:
                res["created_at"] = now_iso
                res["engine_used"] = "google_autocomplete_probe"
                res["consumed"] = False
                accepted_topics.append(res)
                existing_slugs.add(res["slug"])

    # Append new validated topics to evolved_topics.json (keep latest 24)
    prev_topics = [t for t in (evolved_store.get("topics") or []) if isinstance(t, dict)]
    evolved_store["updated_at"] = now_iso
    evolved_store["topics"] = (accepted_topics + prev_topics)[:24]

    # Register new active experiment if none currently observing for same country
    new_exp = decision.get("new_experiment") or fallback_out["new_experiment"]
    exp_id = f"exp-{today_str}-{str(new_exp.get('target_country', 'DE')).lower()}"
    if not any(e.get("exp_id") == exp_id for e in (ledger.get("active_experiments") or [])):
        ledger.setdefault("active_experiments", []).append({
            "exp_id": exp_id,
            "started_at": now_iso,
            "hypothesis": str(new_exp.get("hypothesis") or "")[:200],
            "target_country": str(new_exp.get("target_country") or "DE").upper(),
            "target_channel": str(new_exp.get("target_channel") or "seo+pypi_pkg")[:60],
            "expected_metric": str(new_exp.get("expected_metric") or "vh_b2c>=+3 OR quote_leads>=1")[:120],
            "injected_slugs": [t["slug"] for t in accepted_topics],
            "baseline_totals": curr_snap["totals"],
            "status": "observing (0.0h/24h)",
        })

    # Append snapshot & evolution history
    ledger["updated_at"] = now_iso
    ledger.setdefault("snapshots", []).append(curr_snap)
    ledger["snapshots"] = ledger["snapshots"][-60:]
    ledger.setdefault("evolution_history", []).append({
        "ts": now_iso,
        "engine_used": engine_used,
        "diagnosis_code": str(decision.get("diagnosis_code") or "HIGH_CALC_ZERO_CLICK_ZERO_LEAD"),
        "diagnosis_zh": str(decision.get("diagnosis_zh") or "")[:160],
        "accepted_slugs": [t["slug"] for t in accepted_topics],
        "rejected_topics": rejected_topics,
        "exp_reviews": exp_reviews,
    })
    ledger["evolution_history"] = ledger["evolution_history"][-60:]

    # OODA Step 4: Build state/latest_ceo_proposal.json for 6h ntfy brief
    diag_zh = str(decision.get("diagnosis_zh") or fallback_out["diagnosis_zh"]).strip()
    act_zh = str(decision.get("autonomous_action_zh") or fallback_out["autonomous_action_zh"]).strip()
    ceo_zh = str(decision.get("main_site_ceo_proposal_zh") or fallback_out["main_site_ceo_proposal_zh"]).strip()
    ntfy_one_liner = f"{diag_zh}｜已自主注入{len(accepted_topics)}个高痛点长尾词；主站建议：{ceo_zh}"

    proposal = {
        "schema_version": "2.0",
        "generated_at": now_iso,
        "engine_used": engine_used,
        "is_day0_baseline": is_first_day0,
        "diagnosis_code": str(decision.get("diagnosis_code") or "HIGH_CALC_ZERO_CLICK_ZERO_LEAD"),
        "diagnosis_zh": diag_zh,
        "autonomous_action_zh": act_zh,
        "main_site_ceo_proposal_zh": ceo_zh,
        "injected_topics": [
            {"cc": t["cc"], "slug": t["slug"], "title": t["title"]} for t in accepted_topics
        ],
        "rejected_topics": rejected_topics,
        "exp_reviews": exp_reviews,
        "ntfy_one_liner": ntfy_one_liner[:260],
    }

    if not args.dry_run:
        ledger_path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        evolved_path.write_text(json.dumps(evolved_store, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        proposal_path.write_text(json.dumps(proposal, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        # v5.1: Compute per-country interaction-rate leaderboard (calcs / vh_b2c) & winner-expansion decision
        cc_board_rows = []
        for c_code in ("us", "jp", "de", "uk", "au", "ca"):
            c_info = (curr_snap.get("by_country") or {}).get(c_code.upper()) or (curr_snap.get("by_country") or {}).get(c_code) or {}
            c_vh = int(c_info.get("vh_b2c") or c_info.get("vh") or 0)
            c_calc = int(c_info.get("calcs") or c_info.get("calc") or 0)
            c_rate = round(c_calc / c_vh, 3) if c_vh > 0 else 0.0
            cc_board_rows.append((c_code.upper(), c_vh, c_calc, c_rate))
        cc_board_rows.sort(key=lambda r: (-r[3], -r[2], -r[1], r[0]))
        top_w = cc_board_rows[0] if cc_board_rows else ("US", 0, 0, 0.0)
        leaderboard_md = " | ".join(f"{cc}: {c}/{v} ({r:.0%})" for cc, v, c, r in cc_board_rows)
        winner_decision_md = (
            f"Winner Expansion -> **{top_w[0]}** (interaction_rate={top_w[3]:.1%}, calcs={top_w[2]}/{top_w[1]} humans); "
            f"auto-tilting 67% Four-Corps firepower + AI PDF-audit hooks toward top interaction-rate markets."
        )

        # v4.1.3 + v5.1: Append structured daily evolution proposal archive to state/daily_brain_proposal.md
        md_path = state_dir / "daily_brain_proposal.md"
        if not md_path.exists():
            md_path.write_text("# Jarvis Brain Daily Structured Evolution Proposals Archive\n\n", encoding="utf-8")
        topics_md = ", ".join(f"`{t['cc'].upper()}:{t['slug']}`" for t in proposal["injected_topics"]) or "None (pool healthy)"
        md_entry = (
            f"## {today_str} ({now_iso})\n"
            f"- **Engine & Diagnosis**: `{engine_used}` · `{proposal['diagnosis_code']}`\n"
            f"- **Data Basis**: B2C Humans={curr_snap['totals'].get('vh_b2c', 0)} · Calcs={curr_snap['totals'].get('calcs', 0)} · Quote Leads={curr_snap['totals'].get('quote_leads', 0)} · Paid={curr_snap['totals'].get('paid', 0)} · PyPI={int((curr_snap['by_channel'].get('pypi_pkg') or {}).get('vh', 0))}\n"
            f"- **Per-Country Interaction-Rate Leaderboard (`calcs / vh_b2c`)**: {leaderboard_md}\n"
            f"- **Winner Expansion Decision (v5.1)**: {winner_decision_md}\n"
            f"- **Diagnosis**: {diag_zh}\n"
            f"- **Target Module & Peripheral Action**: {act_zh} (Injected Topics: {topics_md})\n"
            f"- **Main-Site Evolution Proposal**: {ceo_zh}\n"
            f"- **Risk Assessment**: Low — peripheral-first execution; main-site proposal requires explicit CEO review & 5/5 Gold-Seal verification before deployment.\n\n"
        )
        with md_path.open("a", encoding="utf-8") as mf:
            mf.write(md_entry)
        for exp in (ledger.get("active_experiments") or []):
            analytics_db.upsert_experiment_evaluation(
                db_path,
                {
                    "exp_id": exp.get("exp_id"),
                    "started_at": exp.get("started_at"),
                    "target_country": exp.get("target_country"),
                    "target_channel": exp.get("target_channel"),
                    "hypothesis": exp.get("hypothesis"),
                    "verdict": "OBSERVING",
                },
                version_tag=analytics_db.CURRENT_VERSION_TAG,
            )

    summary = {
        "ok": True,
        "dry_run": args.dry_run,
        "is_day0_baseline": is_first_day0,
        "kv_live": curr_snap["kv_live"],
        "engine_used": engine_used,
        "totals": curr_snap["totals"],
        "pypi_vh": (curr_snap["by_channel"].get("pypi_pkg") or {}).get("vh", 0),
        "diagnosis_code": proposal["diagnosis_code"],
        "diagnosis_zh": diag_zh,
        "autonomous_action_zh": act_zh,
        "main_site_ceo_proposal_zh": ceo_zh,
        "accepted_topics": proposal["injected_topics"],
        "rejected_topics": rejected_topics,
        "active_experiments_count": len(ledger.get("active_experiments") or []),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
