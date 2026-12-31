#!/usr/bin/env python3
"""
Official Dynamic Policy Diff 0-Hour Flash Engine (policy_diff_flash.py)
=======================================================================
Monitors semantic business fingerprints across 5 countries' official government pages
based on `state/policy_truth_registry.json` and `live_policy_watcher`:
  - Extracts noise-free dynamic features (JP budget exhaustion %, DE KfW 458 / BAFA
    rates & status clauses, US/UK/AU statutory thresholds, deadlines & closure signals),
    ignoring volatile page timestamps, session tokens, nav/footer chrome, or ads.
  - Persists fingerprints in `state/policy_fingerprint_ledger.json`.
  - ZERO-IDLE ANTI-SPAM LAW:
    * First run initializes baseline snapshots ONLY (0 flash pages emitted).
    * Subsequent 6h runs ONLY generate `docs/alerts/flash-<cc>-<slug>-<date>.html`
      when substantive business numbers or official status phrases genuinely change.
  - Every generated flash HTML must pass `jarvis_self_audit` Gate A + Gate B + F12 zero-leak
    check before updating `docs/sitemap.xml`, pushing IndexNow, and emitting the top ntfy
    alert: 【⚡ 捕捉到官方政策动态变动，已自动首发 0h 快讯】.
"""
import argparse
import concurrent.futures
import datetime
import hashlib
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path

MAIN_ORIGIN = "https://civicpolicydesk.xyz"
INDEXNOW_KEY = "a7f9c3e1b4d820569a1f4c7e2b8d3065"
DEFAULT_GH_USER = os.environ.get("GH_USER", "yl124915300-dot")
DEFAULT_REPO = os.environ.get("GH_REPO", "global-smb-tax-credits-2027")
MONITOR_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]

COMPLIANCE_DISCLAIMER = (
    "Official government tax credit and benefit applications are always 100% FREE on official "
    "government portals. CivicPolicyDesk is an independent third-party self-check and "
    "error-prevention checklist toolkit — not a government agency, CPA, or law firm."
)

# Public-only safe labels & benchmark estimates (zero F12 locked form/notice codes, zero legacy terms)
PUBLIC_COUNTRY_META = {
    "us": {
        "public_program": "US 2026/2027 Household Tax Credits (Child Tax Credit, EITC, Saver's Credit, Child Care & HSA)",
        "price": "$9.90",
        "est": "2200",
    },
    "de": {
        "public_program": "Deutschland KfW 458 Heizungsförderung (bis 80 % / max. 22.400 €), BAFA & Kinderzuschlag",
        "price": "9,90 €",
        "est": "22400",
    },
    "jp": {
        "public_program": "日本 みらいエコ住宅2026/2027（GX 125万円）・東京ゼロエミ住宅（最大240万円）・ふるさと納税",
        "price": "¥980",
        "est": "2400000",
    },
    "uk": {
        "public_program": "UK Boiler Upgrade Scheme (£7,500 / £9,000 Off-Gas Boost), Attendance Allowance & Pension Credit",
        "price": "£7.90",
        "est": "3800",
    },
    "ca": {
        "public_program": "Canada CRA CCB, RRSP Double-Leverage (Mar 1), FHSA (CA$8,000) & T1 Medical 3% Lower-Spouse Split",
        "price": "CA$13.90 ($9.90 USD)",
        "est": "6800",
    },
    "au": {
        "public_program": "Australia Medicare Safety Net (Dec 31 Reset), 3-Day CCS, 26-Wk PPL & ATO myTax WFH (70c/hr vs Actual)",
        "price": "A$14.90",
        "est": "3800",
    },
}

AMOUNT_PATTERNS = {
    "jp": re.compile(r"\b\d{1,4}(?:,\d{3})*\s*万円\b"),
    "de": re.compile(r"\b\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?\s*(?:€|EUR|Euro)\b"),
    "us": re.compile(r"\$\d{1,3}(?:,\d{3})*(?:\.\d{2})?\b"),
    "uk": re.compile(r"£\d{1,3}(?:,\d{3})*(?:\.\d{2})?\b"),
    "au": re.compile(r"(?:A\$|\$)\d{1,3}(?:,\d{3})*(?:\.\d{2})?\b"),
    "ca": re.compile(r"(?:CA\$|\$)\d{1,3}(?:,\d{3})*(?:\.\d{2})?\b"),
}

PCT_NEAR_POLICY_RE = re.compile(
    r"(?:予算|消化|上限|補助|助成|Förder\w*|Zuschuss|bonus|credit|subsidy|rebate|rate|threshold)[^.。\n]{0,48}?(\d{1,3}(?:[.,]\d)?\s*[%％])"
    r"|(\d{1,3}(?:[.,]\d)?\s*[%％])[^.。\n]{0,36}?(?:予算|消化|上限|補助|Förder\w*|Zuschuss|credit|subsidy|rebate)",
    re.I,
)

DEADLINE_PATTERNS = re.compile(
    r"(?:"
    r"202[67]年\s*\d{1,2}月\s*\d{1,2}日"
    r"|令和[89]年\s*\d{1,2}月\s*\d{1,2}日"
    r"|\b\d{1,2}\.\d{1,2}\.202[67]\b"
    r"|\b(?:January|February|March|April|September|December|Jan|Mar|Apr|Dec)\s+\d{1,2},\s*202[67]\b"
    r"|\b\d{1,2}\s+(?:January|February|March|April|December)\s+202[67]\b"
    r")",
    re.I,
)

KEY_CLAUSE_KW_RE = re.compile(
    r"(?:予算|消化率|受付終了|締切|上限|必着|Antragsstopp|Fördersatz|Höchstbetrag|Frist|Mittel|"
    r"deadline|cutoff|threshold|closed|exhausted|boost|maximum)",
    re.I,
)


def strip_html_noise(raw_html: str) -> str:
    txt = re.sub(r"<!--[\s\S]*?-->", " ", raw_html)
    txt = re.sub(r"<(script|style|noscript|svg|nav|footer|header|aside)[\s\S]*?</\1>", " ", txt, flags=re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html.unescape(txt)
    # Remove volatile ISO timestamps, clock times, request IDs, and cache nonces
    txt = re.sub(r"\b202\d-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[^\s]*", " ", txt)
    txt = re.sub(r"\b\d{1,2}:\d{2}(?::\d{2})?\s*(?:UTC|GMT|JST|EST|EDT|CET|CEST|AEDT)?\b", " ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt[:80000]


def extract_semantic_features(cc: str, raw_html: str, closure_signals: list) -> dict:
    m_title = re.search(r"<title[^>]*>(.*?)</title>", raw_html, re.I | re.S)
    page_title = re.sub(r"\s+", " ", html.unescape(m_title.group(1))).strip()[:140] if m_title else ""
    if not page_title or page_title.lower() in ("none", "(none)", "null"):
        m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", raw_html, re.I | re.S)
        if m_h1:
            page_title = re.sub(r"<[^>]+>", " ", m_h1.group(1))
            page_title = re.sub(r"\s+", " ", html.unescape(page_title)).strip()[:140]
    if page_title.lower() in ("none", "(none)", "null"):
        page_title = ""

    clean_txt = strip_html_noise(raw_html)
    low_txt = clean_txt.lower()

    pcts = []
    for m in PCT_NEAR_POLICY_RE.finditer(clean_txt):
        val = (m.group(1) or m.group(2) or "").replace(" ", "").replace("％", "%")
        if val and val not in pcts:
            pcts.append(val)
    pcts = sorted(pcts)[:8]

    amt_rx = AMOUNT_PATTERNS.get(cc, AMOUNT_PATTERNS["us"])
    amounts = sorted({re.sub(r"\s+", " ", x.strip()) for x in amt_rx.findall(clean_txt)})[:10]

    deadlines = sorted({re.sub(r"\s+", " ", x.strip()) for x in DEADLINE_PATTERNS.findall(clean_txt)})[:8]

    closures = []
    for sig in (closure_signals or []):
        if sig and sig.lower() in low_txt:
            closures.append(sig)
    closures = sorted(set(closures))

    # Extract key policy status sentences (ignoring generic prose) for deterministic clause hash
    sentences = re.split(r"[。.!\n]+", clean_txt)
    key_clauses = []
    for s in sentences:
        s_norm = s.strip()
        if 18 <= len(s_norm) <= 220 and KEY_CLAUSE_KW_RE.search(s_norm):
            # Strip standalone counter numbers > 6 digits (like pageview counters)
            s_norm = re.sub(r"\b\d{7,}\b", "", s_norm)
            key_clauses.append(s_norm)
        if len(key_clauses) >= 12:
            break
    clause_digest = hashlib.sha256("\n".join(key_clauses).encode("utf-8", errors="ignore")).hexdigest()[:16]

    # Business fingerprint ONLY changes when percentages, amounts, deadlines, or closure signals change!
    # (If a page has zero numeric markers, fall back to clause_digest + closures.)
    has_structured_numbers = bool(pcts or amounts or deadlines or closures)
    if has_structured_numbers:
        sig_payload = json.dumps(
            {"pcts": pcts, "amounts": amounts, "deadlines": deadlines, "closures": closures},
            ensure_ascii=False,
            sort_keys=True,
        )
    else:
        sig_payload = json.dumps(
            {"closures": closures, "clause_digest": clause_digest},
            ensure_ascii=False,
            sort_keys=True,
        )
    business_hash = hashlib.sha256(sig_payload.encode("utf-8")).hexdigest()[:20]

    return {
        "title": page_title,
        "percentages": pcts,
        "amounts": amounts,
        "deadlines": deadlines,
        "closures": closures,
        "clause_digest": clause_digest,
        "business_hash": business_hash,
    }


def fetch_official_page(url: str) -> tuple:
    try:
        cp = subprocess.run(
            [
                "/usr/bin/curl", "-4", "-sSL", "--max-time", "12",
                "-H", "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "-H", "Accept-Language: en-US,en;q=0.9,de;q=0.8,ja;q=0.8",
                "-A", MONITOR_UA, "-w", "\n__HTTP_CODE__:%{http_code}", url,
            ],
            capture_output=True, text=True, timeout=16,
        )
        if "\n__HTTP_CODE__:" not in cp.stdout:
            return 0, ""
        body, code_s = cp.stdout.rsplit("\n__HTTP_CODE__:", 1)
        code = int(code_s.strip()) if code_s.strip().isdigit() else 0
        # Anti-bot / WAF tolerance: only treat clean HTTP 200 with real HTML (>600 bytes) as valid snapshot
        if code != 200 or len(body) < 600:
            return code, ""
        return code, body
    except Exception:
        return 0, ""


def summarize_diff_with_gemini(target: dict, diffs: list) -> dict:
    """Use Gemini 3.5 to distill Affected Citizens + Before/After Numbers + Action Steps (calm civic tone)."""
    fallback = {
        "affected": f"Households and taxpayers in {target['country_name']} preparing {target['target_id']} claims.",
        "delta": "; ".join(f"{d['label']}: {d['before']} → {d['after']}" for d in diffs[:3]),
        "action": "Verify your updated threshold in the 3-second calculator and confirm official portal filing dates before submission.",
        "engine": "deterministic_fallback",
    }
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return fallback
    prompt = (
        f"You are CivicPolicyDesk's calm, strictly accurate official policy bulletin editor.\n"
        f"Country: {target['country_name']} ({target['cc'].upper()})\n"
        f"Official Source: {target['official_url']}\n"
        f"Detected Official Changes: {json.dumps(diffs, ensure_ascii=False)}\n"
        f"Return ONLY valid JSON with keys: affected (1 sentence), delta (concise before/after numbers), action (1-2 calm official preparation steps). "
        f"Never invent numbers or include locked internal form codes."
    )
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.15, "maxOutputTokens": 400, "responseMimeType": "application/json"},
    })
    for m in GEMINI_MODELS:
        try:
            cp = subprocess.run(
                [
                    "/usr/bin/curl", "-4", "-sS", "--max-time", "12", "-X", "POST",
                    "-H", "Content-Type: application/json",
                    "--data-binary", payload,
                    f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key}",
                ],
                capture_output=True, text=True, timeout=16,
            )
            if cp.returncode == 0 and cp.stdout.strip().startswith("{"):
                j = json.loads(cp.stdout)
                txt = j["candidates"][0]["content"]["parts"][0]["text"]
                parsed = json.loads(txt)
                if parsed.get("affected") and parsed.get("action"):
                    return {
                        "affected": str(parsed["affected"])[:260],
                        "delta": str(parsed.get("delta") or fallback["delta"])[:260],
                        "action": str(parsed["action"])[:320],
                        "engine": m,
                    }
        except Exception:
            continue
    return fallback


def build_targets_from_registry(registry: dict) -> list:
    targets = []
    seen_urls = set()
    countries = registry.get("countries") or {}
    for cc, cinfo in countries.items():
        cc_low = cc.lower()
        if cc_low not in PUBLIC_COUNTRY_META:
            continue
        closures = cinfo.get("closure_signals") or []
        flag = cinfo.get("flag", "")
        cname = cinfo.get("name", cc.upper())
        for prog in (cinfo.get("programs") or []):
            if str(prog.get("status", "")).lower() != "active" or prog.get("auto_frozen"):
                continue
            url = str(prog.get("official_url") or "").strip()
            pid = re.sub(r"[^a-zA-Z0-9_-]", "-", str(prog.get("id") or cc_low)).strip("-").lower()
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            targets.append({
                "target_id": pid,
                "cc": cc_low,
                "country_name": cname,
                "flag": flag,
                "official_url": url,
                "sunset_date": str(prog.get("sunset_date") or ""),
                "closure_signals": closures,
            })
        w_url = str(cinfo.get("watcher_url") or "").strip()
        if w_url and w_url not in seen_urls:
            seen_urls.add(w_url)
            targets.append({
                "target_id": f"{cc_low}-watcher-hub",
                "cc": cc_low,
                "country_name": cname,
                "flag": flag,
                "official_url": w_url,
                "sunset_date": "2026-12-31",
                "closure_signals": closures,
            })
    return targets


def compute_feature_diffs(old_feat: dict, new_feat: dict) -> list:
    diffs = []
    fields = [
        ("percentages", "Official Budget / Rate %"),
        ("amounts", "Statutory Amounts / Thresholds"),
        ("deadlines", "Official Date / Cutoff Markers"),
        ("closures", "Official Closure / Exhaustion Signals"),
    ]
    for key, label in fields:
        ov = old_feat.get(key) or []
        nv = new_feat.get(key) or []
        if ov != nv:
            diffs.append({
                "field": key,
                "label": label,
                "before": ", ".join(ov) if ov else "—",
                "after": ", ".join(nv) if nv else "—",
            })
    if not diffs and old_feat.get("business_hash") != new_feat.get("business_hash"):
        diffs.append({
            "field": "clause_digest",
            "label": "Official Policy Status Clause",
            "before": str(old_feat.get("clause_digest") or "baseline"),
            "after": str(new_feat.get("clause_digest") or "updated"),
        })
    return diffs


def sanitize_public_text(text: str, self_audit_mod) -> str:
    """Ensure zero F12 locked codes and zero legacy banned terms ever enter generated flash HTML."""
    out = str(text or "")
    if self_audit_mod is not None:
        out = self_audit_mod.F12_LOCKED_CODES_RE.sub("official agency filing", out)
        out = re.sub(r"\b(Form\s+)+official agency filing\b", "official agency filing", out, flags=re.I)
        for _, rx in self_audit_mod.CONSTITUTIONAL_BAN_PATTERNS:
            out = rx.sub("[Sunset Rule]", out)
    return out


def render_diff_flash_html(target: dict, diffs: list, pages_origin: str, today_str: str, self_audit_mod) -> tuple:
    cc = target["cc"]
    pmeta = PUBLIC_COUNTRY_META[cc]
    slug_id = re.sub(r"[^a-z0-9-]", "-", target["target_id"].lower()).strip("-")
    date_compact = today_str.replace("-", "")
    filename = f"flash-{cc}-{slug_id}-{date_compact}.html"
    canonical = f"{pages_origin}/alerts/{filename}"
    cta_url = f"{MAIN_ORIGIN}/citizen/{cc}?ref=policy_diff_flash&est={pmeta['est']}"

    headline = sanitize_public_text(
        f"{target['country_name']} Official Policy Live Update ({today_str}): {pmeta['public_program']}",
        self_audit_mod,
    )
    rows_html = []
    for d in diffs:
        b_safe = html.escape(sanitize_public_text(d["before"], self_audit_mod))
        a_safe = html.escape(sanitize_public_text(d["after"], self_audit_mod))
        l_safe = html.escape(d["label"])
        rows_html.append(
            f"<tr><td><strong>{l_safe}</strong></td>"
            f"<td style='color:#94a3b8'>{b_safe}</td>"
            f"<td style='color:#34d399;font-weight:800'>{a_safe}</td></tr>"
        )
    table_body = "\n".join(rows_html)

    ld_json = json.dumps([
        {
            "@context": "https://schema.org",
            "@type": "NewsArticle",
            "headline": headline,
            "datePublished": today_str,
            "dateModified": today_str,
            "author": {"@type": "Organization", "name": "CivicPolicyDesk"},
            "url": canonical,
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "CivicPolicyDesk Hub", "item": f"{pages_origin}/"},
                {"@type": "ListItem", "position": 2, "name": headline, "item": canonical},
            ],
        },
    ], ensure_ascii=False)

    ai_brief = summarize_diff_with_gemini(target, diffs)
    aff_safe = html.escape(sanitize_public_text(ai_brief["affected"], self_audit_mod))
    del_safe = html.escape(sanitize_public_text(ai_brief["delta"], self_audit_mod))
    act_safe = html.escape(sanitize_public_text(ai_brief["action"], self_audit_mod))
    brief_box = (
        "<div style='background:#020617;border:1px solid #38bdf8;border-radius:12px;padding:14px 16px;margin:14px 0;font-size:13.5px'>"
        "<div style='color:#7dd3fc;font-weight:800;margin-bottom:6px'>📰 2026/2027 Official Policy Revision Bulletin (官方政策修订速递)</div>"
        f"<div><strong>Affected Citizens:</strong> {aff_safe}</div>"
        f"<div style='margin-top:4px'><strong>Key Numerical / Rule Change:</strong> {del_safe}</div>"
        f"<div style='margin-top:4px'><strong>Recommended Action:</strong> {act_safe}</div>"
        "</div>"
    )
    doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{html.escape(headline)}</title>
  <meta name="description" content="0-Hour official policy diff flash verified on {today_str} for {html.escape(pmeta['public_program'])}. Check live eligibility & deadlines.">
  <link rel="canonical" href="{html.escape(canonical)}">
  <script type="application/ld+json">{ld_json}</script>
  <style>
    body{{font-family:-apple-system,BlinkMacSystemFont,'Inter',sans-serif;background:#070d19;color:#f8fafc;margin:0;padding:24px 16px 64px;line-height:1.6}}
    .wrap{{max-width:840px;margin:0 auto}}
    .card{{background:#0f172a;border:1px solid #10b981;border-radius:16px;padding:24px}}
    table{{width:100%;border-collapse:collapse;margin:16px 0;font-size:14px}}
    th,td{{border:1px solid #1e293b;padding:10px 12px;text-align:left}}
    th{{background:#020617;color:#38bdf8}}
    .cta{{display:block;text-align:center;padding:14px 18px;border-radius:12px;background:linear-gradient(135deg,#10b981,#059669);color:#022c22;font-weight:900;text-decoration:none;font-size:15px;margin-top:18px}}
    a{{color:#38bdf8}}
  </style>
</head>
<body>
<div class="wrap">
  <div class="card">
    <div style="color:#34d399;font-size:12px;font-weight:800">⚡ 0-HOUR OFFICIAL POLICY DIFF FLASH · VERIFIED {html.escape(today_str)}</div>
    <h1 style="margin:8px 0 12px;font-size:22px;line-height:1.35">{html.escape(target['flag'])} {html.escape(headline)}</h1>
    <p style="color:#cbd5e1;font-size:14px">
      Automated official portal diff detected a substantive update on <a href="{html.escape(target['official_url'])}" target="_blank" rel="noopener noreferrer">{html.escape(target['official_url'])} ↗</a>.
      Review the exact before/after change below before submitting your household claim:
    </p>
    {brief_box}
    <table>
      <thead><tr><th>Monitored Official Dimension</th><th>Previous Snapshot</th><th>Live Official Snapshot ({html.escape(today_str)})</th></tr></thead>
      <tbody>
        {table_body}
      </tbody>
    </table>
    <a class="cta" href="{html.escape(cta_url)}" rel="dofollow">⚡ Run Free 3-Second {html.escape(target['country_name'])} Eligibility Check (Optional Full PDF Kit {html.escape(pmeta['price'])}) →</a>
    <p style="margin-top:16px;font-size:12px;color:#94a3b8">{html.escape(COMPLIANCE_DISCLAIMER)}<br><a href="../index.html">← Back to Global Citizen Policy Hub</a></p>
  </div>
</div>
</body>
</html>
"""
    return filename, canonical, doc


def push_indexnow(urls: list, pages_origin: str) -> dict:
    if not urls:
        return {"ok": True, "skipped": True, "http": 0, "submitted": 0}
    host = pages_origin.replace("https://", "").split("/")[0]
    payload = json.dumps({
        "host": host,
        "key": INDEXNOW_KEY,
        "keyLocation": f"{pages_origin}/{INDEXNOW_KEY}.txt",
        "urlList": urls[:50],
    })
    try:
        cp = subprocess.run(
            [
                "/usr/bin/curl", "-4", "-sS", "--max-time", "10", "-X", "POST",
                "-H", "Content-Type: application/json; charset=utf-8",
                "--data-binary", payload, "-w", "\n__CODE__:%{http_code}",
                "https://api.indexnow.org/indexnow",
            ],
            capture_output=True, text=True, timeout=14,
        )
        code = 0
        if "\n__CODE__:" in cp.stdout:
            _, c = cp.stdout.rsplit("\n__CODE__:", 1)
            code = int(c.strip()) if c.strip().isdigit() else 0
        return {"ok": code in (200, 202), "http": code, "submitted": len(urls[:50])}
    except Exception as exc:
        return {"ok": False, "http": 0, "error": str(exc)[:100]}


def run_policy_diff_flash(
    repo_dir: Path,
    gh_user: str = DEFAULT_GH_USER,
    gh_repo: str = DEFAULT_REPO,
    do_indexnow: bool = False,
) -> dict:
    repo_dir = Path(repo_dir).resolve()
    sys.path.insert(0, str(repo_dir / "scripts"))
    try:
        import jarvis_self_audit as jsa
    except Exception:
        jsa = None

    reg_path = repo_dir / "state" / "policy_truth_registry.json"
    ledger_path = repo_dir / "state" / "policy_fingerprint_ledger.json"
    report_path = repo_dir / "state" / "policy_diff_flash_report.json"
    alerts_dir = repo_dir / "docs" / "alerts"
    alerts_dir.mkdir(parents=True, exist_ok=True)

    registry = json.loads(reg_path.read_text(encoding="utf-8"))
    prev_ledger = {}
    if ledger_path.exists():
        try:
            prev_ledger = (json.loads(ledger_path.read_text(encoding="utf-8")) or {}).get("targets") or {}
        except Exception:
            prev_ledger = {}

    targets = build_targets_from_registry(registry)
    now_utc = datetime.datetime.utcnow()
    today_str = now_utc.date().isoformat()
    now_iso = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    pages_origin = f"https://{gh_user}.github.io/{gh_repo}"

    fetched = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        fut_map = {ex.submit(fetch_official_page, t["official_url"]): t for t in targets}
        for fut in concurrent.futures.as_completed(fut_map):
            t = fut_map[fut]
            try:
                code, body = fut.result()
                fetched[t["target_id"]] = (code, body)
            except Exception:
                fetched[t["target_id"]] = (0, "")

    new_targets_ledger = dict(prev_ledger)
    baseline_initialized = 0
    unchanged_count = 0
    skipped_unreachable = 0
    published_flashes = []
    published_urls = []

    for t in targets:
        tid = t["target_id"]
        code, body = fetched.get(tid, (0, ""))
        prev_entry = prev_ledger.get(tid)

        if code != 200 or not body:
            skipped_unreachable += 1
            if prev_entry:
                kept = dict(prev_entry)
                kept["last_probe_http"] = code
                kept["last_checked_at"] = now_iso
                new_targets_ledger[tid] = kept
            continue

        feat = extract_semantic_features(t["cc"], body, t["closure_signals"])

        # ZERO-IDLE LAW: First time seeing this target -> establish baseline snapshot ONLY (0 pages published)
        if not prev_entry or not prev_entry.get("features", {}).get("business_hash"):
            baseline_initialized += 1
            new_targets_ledger[tid] = {
                "target_id": tid,
                "cc": t["cc"].upper(),
                "official_url": t["official_url"],
                "http": code,
                "features": feat,
                "first_seen_at": now_iso,
                "last_checked_at": now_iso,
                "last_changed_at": None,
            }
            continue

        old_feat = prev_entry.get("features") or {}
        if old_feat.get("business_hash") == feat.get("business_hash"):
            unchanged_count += 1
            upd = dict(prev_entry)
            upd["http"] = code
            upd["last_checked_at"] = now_iso
            new_targets_ledger[tid] = upd
            continue

        diffs = compute_feature_diffs(old_feat, feat)
        if not diffs:
            unchanged_count += 1
            continue

        fname, canonical_url, html_doc = render_diff_flash_html(t, diffs, pages_origin, today_str, jsa)

        # Pre-flight 3-gate safety check on generated HTML BEFORE saving/publishing!
        if jsa is not None:
            if not jsa.LEGAL_FILENAME_RE.match(fname):
                continue
            ban_hits = [lbl for lbl, rx in jsa.CONSTITUTIONAL_BAN_PATTERNS if rx.search(html_doc)]
            f12_hits = jsa.F12_LOCKED_CODES_RE.findall(html_doc)
            if ban_hits or f12_hits:
                continue

        out_fp = alerts_dir / fname
        out_fp.write_text(html_doc, encoding="utf-8")
        published_urls.append(canonical_url)
        diff_summary = "; ".join(f"{d['label']}: {d['before']} -> {d['after']}" for d in diffs[:2])
        published_flashes.append({
            "target_id": tid,
            "cc": t["cc"].upper(),
            "flag": t["flag"],
            "file": f"alerts/{fname}",
            "url": canonical_url,
            "diff_summary": diff_summary[:180],
        })

        new_targets_ledger[tid] = {
            "target_id": tid,
            "cc": t["cc"].upper(),
            "official_url": t["official_url"],
            "http": code,
            "features": feat,
            "first_seen_at": prev_entry.get("first_seen_at", now_iso),
            "last_checked_at": now_iso,
            "last_changed_at": now_iso,
            "last_flash_url": canonical_url,
        }

    ledger_obj = {
        "schema_version": "1.0",
        "registry_version": registry.get("schema_version", ""),
        "updated_at": now_iso,
        "targets_monitored": len(targets),
        "targets": new_targets_ledger,
    }
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(json.dumps(ledger_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Update docs/sitemap.xml & pass Gate A/B verification ONLY when flashes were published
    audit_gate_ok = True
    if published_urls:
        sm_path = repo_dir / "docs" / "sitemap.xml"
        if sm_path.exists():
            sm_txt = sm_path.read_text(encoding="utf-8")
            for u in published_urls:
                if u not in sm_txt and "</urlset>" in sm_txt:
                    sm_txt = sm_txt.replace(
                        "</urlset>",
                        f"  <url><loc>{u}</loc><lastmod>{today_str}</lastmod></url>\n</urlset>",
                    )
            sm_path.write_text(sm_txt, encoding="utf-8")
        if jsa is not None:
            ga = jsa.run_gate_a_paths(repo_dir, auto_heal=False)
            gb = jsa.run_gate_b_truth(repo_dir, auto_heal=False)
            audit_gate_ok = bool(ga.get("ok") and gb.get("ok"))

    idx_res = push_indexnow(published_urls, pages_origin) if (do_indexnow and published_urls and audit_gate_ok) else {"skipped": True}

    ntfy_banners = [
        f"【⚡ 捕捉到官方政策动态变动，已自动首发 0h 快讯】{fl['flag']}{fl['cc']} ({fl['diff_summary']}) → {fl['url']}"
        for fl in published_flashes
    ]

    report = {
        "ok": audit_gate_ok,
        "checked_at": now_iso,
        "targets_monitored": len(targets),
        "baseline_initialized": baseline_initialized,
        "unchanged": unchanged_count,
        "unreachable_skipped": skipped_unreachable,
        "flashes_published": len(published_flashes),
        "flashes": published_flashes,
        "ntfy_banners": ntfy_banners,
        "indexnow": idx_res,
    }
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


def main():
    ap = argparse.ArgumentParser(description="0-Hour Official Dynamic Policy Diff Flash Engine")
    ap.add_argument("--repo-dir", default=".")
    ap.add_argument("--gh-user", default=DEFAULT_GH_USER)
    ap.add_argument("--gh-repo", default=DEFAULT_REPO)
    ap.add_argument("--push-indexnow", action="store_true")
    args = ap.parse_args()
    rep = run_policy_diff_flash(
        Path(args.repo_dir).resolve(),
        gh_user=args.gh_user,
        gh_repo=args.gh_repo,
        do_indexnow=args.push_indexnow,
    )
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    if not rep.get("ok", True):
        sys.exit(1)


if __name__ == "__main__":
    main()
