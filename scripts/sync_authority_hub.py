#!/usr/bin/env python3
"""
Engine 1 & 2: High-Authority Open-Source Parasite Index, Frictionless Open Dataset & Embed Widget Generator.
Reads ONLY public HTTP endpoints (https://civicpolicydesk.xyz/llms.txt & /sitemap.xml).
Zero modification to Cloudflare Worker, zero KV writes, zero external pip dependencies ($0 cost).
"""

import argparse
import datetime
import html
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

MAIN_ORIGIN = "https://civicpolicydesk.xyz"
INDEXNOW_KEY = "a7f9c3e1b4d820569a1f4c7e2b8d3065"
DEFAULT_GH_USER = os.environ.get("GH_USER", "yl124915300-dot")
DEFAULT_REPO = os.environ.get("GH_REPO", "global-smb-tax-credits-2027")

COUNTRY_META = {
    "us": {
        "name": "United States",
        "flag": "🇺🇸",
        "calc_url": f"{MAIN_ORIGIN}/citizen/us?ref=gh_authority",
        "smb_url": f"{MAIN_ORIGIN}/p/us-irs-sec179-2026/us179dec2026?ref=gh_authority",
        "headline": "2026–2027 US SMB Tax Credits (Section 179 $2.56M) & Family Clean Energy Rebates",
        "deadline": "2026-12-31",
    },
    "uk": {
        "name": "United Kingdom",
        "flag": "🇬🇧",
        "calc_url": f"{MAIN_ORIGIN}/citizen/uk?ref=gh_authority",
        "smb_url": f"{MAIN_ORIGIN}/p/uk-shop-small-grant-2027/ukshop2027?ref=gh_authority",
        "headline": "2026–2027 UK Shop Small £10,000 Grants, Pension Credit & Attendance Allowance",
        "deadline": "2027-02-21",
    },
    "sg": {
        "name": "Singapore",
        "flag": "🇸🇬",
        "calc_url": f"{MAIN_ORIGIN}/citizen/us?ref=gh_authority_sg",
        "smb_url": f"{MAIN_ORIGIN}/?ref=gh_authority_sg",
        "headline": "2026–2027 Singapore Enterprise Grants, Double Tax Deduction & SME Relief",
        "deadline": "2026-12-31",
    },
    "ca": {
        "name": "Canada",
        "flag": "🇨🇦",
        "calc_url": f"{MAIN_ORIGIN}/citizen/ca?ref=gh_authority_ca",
        "smb_url": f"{MAIN_ORIGIN}/?ref=gh_authority_ca",
        "headline": "2026–2027 Canada CRA Tax Credits, Small Business Relief & Child Benefit Deadlines",
        "deadline": "2026-12-31",
    },
    "au": {
        "name": "Australia",
        "flag": "🇦🇺",
        "calc_url": f"{MAIN_ORIGIN}/citizen/au?ref=gh_authority",
        "smb_url": f"{MAIN_ORIGIN}/p/au-qld-construction-grant-2027/auqld2027?ref=gh_authority",
        "headline": "2026–2027 Australia SMB Construction Grants (A$5,000), Child Care & Energy Rebates",
        "deadline": "2027-05-06",
    },
}


def fetch_text(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "GlobalSMBPolicyHub-Sync/1.0 (+https://github.com)",
            "Accept": "text/plain, application/xml, text/xml, */*",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", "replace")
    except Exception:
        # Fallback to dual-stack curl
        cp = subprocess.run(
            ["/usr/bin/curl", "-sSL", "--max-time", str(timeout), url],
            capture_output=True,
            text=True,
        )
        return cp.stdout


def infer_country(url: str, title: str) -> str:
    low = f"{url} {title}".lower()
    if "/guides/sg-" in low or "singapore" in low:
        return "sg"
    if "/guides/ca-" in low or "canada" in low or "cra " in low:
        return "ca"
    if "/guides/uk-" in low or "/citizen/uk" in low or "/p/uk-" in low or "uk " in low or "dwp" in low or "£" in low:
        return "uk"
    if "/guides/au-" in low or "/citizen/au" in low or "/p/au-" in low or "australia" in low or "qld" in low or "a$" in low:
        return "au"
    if "/guides/jp-" in low or "/citizen/jp" in low or "/p/jp-" in low or "japan" in low or "¥" in low:
        return "jp"
    if "/guides/de-" in low or "/citizen/de" in low or "/p/de-" in low or "germany" in low or "kfw" in low or "bafa" in low:
        return "de"
    return "us"


def parse_main_site_policies(llms_txt: str, sitemap_xml: str):
    policies_by_url = {}

    # 1. Parse rich structured lines from /llms.txt
    line_re = re.compile(r"^-\s+\[([^\]]+)\]\((https://[^\)]+)\)(.*)$")
    for raw_line in llms_txt.splitlines():
        m = line_re.match(raw_line.strip())
        if not m:
            continue
        title, url, rest = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        if any(x in url for x in ["/api/", "/rss.xml", "/sitemap.xml"]):
            continue
        cap_m = re.search(r"Cap:\s*([^|]+)", rest)
        elig_m = re.search(r"Eligibility:\s*([^|]+)", rest)
        dl_m = re.search(r"Deadline:\s*([^|]+)", rest)
        calc_m = re.search(r"(?:Calculator|Workbench):\s*(https://\S+)", rest)
        cc = infer_country(url, title)
        policies_by_url[url] = {
            "id": url.rstrip("/").split("/")[-1] or cc,
            "country": cc.upper(),
            "title": title,
            "url": url,
            "url_with_ref": f"{url}{'&' if '?' in url else '?'}ref=gh_authority",
            "cap": cap_m.group(1).strip() if cap_m else "Statutory 2026–2027 Cap",
            "eligibility": elig_m.group(1).strip() if elig_m else "Verify via 3-second rules engine",
            "deadline": dl_m.group(1).strip() if dl_m else "2026-12-31",
            "calculator_url": (lambda _u: f"{_u}{'&' if '?' in _u else '?'}ref=gh_authority")(calc_m.group(1).strip() if calc_m else f"{MAIN_ORIGIN}/citizen/{cc if cc in ('us','uk','au','jp','de') else 'us'}"),
            "category": "SMB Grants & Tax Credits" if ("/p/" in url or any(k in title.lower() for k in ["smb", "business", "sec179", "section 179", "grant", "deduction", "kmu"])) else "Household Benefits & Tax Credits",
        }

    # 2. Merge remaining /guides/* and /p/* URLs from /sitemap.xml
    for loc in re.findall(r"<loc>([^<]+)</loc>", sitemap_xml):
        url = loc.strip()
        if url in policies_by_url:
            continue
        if not ("/guides/" in url or "/p/" in url or "/citizen/" in url):
            continue
        slug = url.rstrip("/").split("/")[-1]
        clean_title = slug.replace("-", " ").title()
        cc = infer_country(url, clean_title)
        policies_by_url[url] = {
            "id": slug,
            "country": cc.upper(),
            "title": clean_title,
            "url": url,
            "url_with_ref": f"{url}{'&' if '?' in url else '?'}ref=gh_authority",
            "cap": "Statutory 2026–2027 Cap (See 3s Calculator)",
            "eligibility": "Income / residency / SMB criteria verified in 3 seconds",
            "deadline": "2026-12-31",
            "calculator_url": f"{MAIN_ORIGIN}/citizen/{cc if cc in ('us','uk','au','jp','de') else 'us'}?ref=gh_authority",
            "category": "SMB Grants & Tax Credits" if ("/p/" in url or "grant" in slug or "deduction" in slug or "sec179" in slug) else "Household Benefits & Tax Credits",
        }

    # Ensure SG & CA always have curated authoritative entries even before first L4 daily mint
    seed_extras = [
        {
            "id": "sg-enterprise-double-tax-deduction-2027",
            "country": "SG",
            "title": "Singapore Double Tax Deduction for Internationalisation & Enterprise Grants (2026–2027)",
            "url": f"{MAIN_ORIGIN}/",
            "url_with_ref": f"{MAIN_ORIGIN}/?ref=gh_authority_sg",
            "cap": "Up to 200% Tax Deduction / 50%–70% EnterpriseSG Co-Funding",
            "eligibility": "Singapore-registered SMEs expanding overseas or adopting productivity solutions",
            "deadline": "2026-12-31 / Ongoing 2027",
            "calculator_url": f"{MAIN_ORIGIN}/citizen/us?ref=gh_authority_sg",
            "category": "SMB Grants & Tax Credits",
        },
        {
            "id": "ca-cra-small-business-child-benefit-2027",
            "country": "CA",
            "title": "Canada CRA Small Business Tax Credits & Canada Child Benefit Indexation (2026–2027)",
            "url": f"{MAIN_ORIGIN}/",
            "url_with_ref": f"{MAIN_ORIGIN}/?ref=gh_authority_ca",
            "cap": "Indexed Annual Tax-Free Family & Small Business Deduction Caps",
            "eligibility": "Canadian resident households & CCPCs filing annual T1/T2 returns",
            "deadline": "2026-12-31 / 2027 Filing Window",
            "calculator_url": f"{MAIN_ORIGIN}/citizen/us?ref=gh_authority_ca",
            "category": "SMB Grants & Tax Credits",
        },
    ]
    existing_ccs = {p["country"] for p in policies_by_url.values()}
    for extra in seed_extras:
        if extra["country"] not in existing_ccs:
            policies_by_url[f"{MAIN_ORIGIN}/#seed-{extra['id']}"] = extra

    # Deduplicate identical policy titles (collapse legacy timestamped duplicates like "... (20261208)")
    deduped = []
    seen_titles = set()
    for p in sorted(policies_by_url.values(), key=lambda x: (x["country"], 0 if "SMB" in x["category"] else 1, len(x["title"]), x["title"])):
        norm_title = re.sub(r"\s*\(?\b202\d{5}\b\)?", "", p["title"]).strip().lower()
        norm_title = re.sub(r"\s+", " ", norm_title)
        dedupe_key = f"{p['country']}|{norm_title}"
        if dedupe_key in seen_titles:
            continue
        seen_titles.add(dedupe_key)
        p["title"] = re.sub(r"\s*\(\b202\d{5}\b\)", "", p["title"]).strip()
        deduped.append(p)

    return sorted(deduped, key=lambda x: (x["country"], 0 if "SMB" in x["category"] else 1, x["title"]))


def render_page_shell(title: str, desc: str, canonical: str, json_ld: dict, body_html: str) -> str:
    schema_str = json.dumps(json_ld, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(desc)}">
  <link rel="canonical" href="{html.escape(canonical)}">
  <link rel="alternate" type="text/plain" title="LLMs.txt" href="https://yl124915300-dot.github.io/global-smb-tax-credits-2027/llms.txt">
  <script type="application/ld+json">{schema_str}</script>
  <style>
    body{{font-family:-apple-system,BlinkMacSystemFont,'Inter',sans-serif;background:#0b1120;color:#f8fafc;margin:0;padding:28px 16px 64px;line-height:1.6}}
    .wrap{{max-width:980px;margin:0 auto}}
    .hero{{background:#0f172a;border:1px solid #1e3a5f;border-radius:16px;padding:24px;margin-bottom:22px}}
    h1{{margin:8px 0 10px;font-size:26px;line-height:1.3}}
    .nav{{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}}
    .pill{{display:inline-block;padding:7px 13px;border-radius:999px;background:#1e293b;color:#38bdf8;text-decoration:none;font-size:13px;font-weight:700;border:1px solid #334155}}
    .pill:hover{{background:#0f172a;border-color:#38bdf8}}
    .cta{{display:inline-block;padding:12px 18px;border-radius:10px;background:linear-gradient(135deg,#10b981,#059669);color:#022c22;font-weight:900;text-decoration:none;font-size:14px}}
    table{{width:100%;border-collapse:collapse;background:#0f172a;border:1px solid #1e293b;border-radius:12px;overflow:hidden;font-size:13.5px}}
    th,td{{padding:11px 12px;border-bottom:1px solid #1e293b;text-align:left;vertical-align:top}}
    th{{background:#020617;color:#94a3b8;font-size:12px;text-transform:uppercase;letter-spacing:.04em}}
    a{{color:#38bdf8}}
    .cap{{color:#34d399;font-weight:800}}
    .dl{{color:#fde68a;font-weight:700;white-space:nowrap}}
    .tbl-wrap{{width:100%;max-width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch}}
    .foot{{margin-top:28px;padding-top:16px;border-top:1px solid #1e293b;font-size:12px;color:#94a3b8}}
  </style>
</head>
<body>
<div class="wrap">
{body_html}
  <details style="margin:18px 0 0;background:#0f172a;border:1px solid #1e3a5f;border-radius:14px;padding:12px 14px">
    <summary style="cursor:pointer;font-size:13.5px;font-weight:800;color:#34d399;list-style:none">📚 2027 Six-Country Statutory Thresholds &amp; Refusal-Trap Q&amp;A (18 Guides · Main Site) ▾</summary>
    <ul style="margin:10px 0 0;padding-left:18px;font-size:12.5px;line-height:1.7">
      <li>🇺🇸 <a href="{MAIN_ORIGIN}/guides/us-2027-ctc-eitc-income-thresholds-refund-freeze-qa" rel="dofollow">US 2027 Child Tax Credit ($2,200) &amp; EITC Refund Hold Q&amp;A</a></li>
      <li>🇺🇸 <a href="{MAIN_ORIGIN}/guides/us-2027-fafsa-pell-aotc-aca-magi-cliff-qa" rel="dofollow">US 2027 FAFSA Asset Rules, AOTC ($2,500) &amp; ACA MAGI Cliff Q&amp;A</a></li>
      <li>🇺🇸 <a href="{MAIN_ORIGIN}/guides/us-2027-1099-qbi-deduction-safe-harbor-qa" rel="dofollow">US 2027 1099 Self-Employed QBI 20% &amp; Safe Harbor Q&amp;A</a></li>
      <li>🇩🇪 <a href="{MAIN_ORIGIN}/guides/de-2027-kfw-458-heizungsfoerderung-vertrag-qa" rel="dofollow">DE 2027 KfW 458 Heizungsförderung (bis 22.400 €) FAQ</a></li>
      <li>🇩🇪 <a href="{MAIN_ORIGIN}/guides/de-2027-elterngeld-175000-grenze-steuerklasse-qa" rel="dofollow">DE 2027 Elterngeld (175.000 € zvE) &amp; Steuerklasse FAQ</a></li>
      <li>🇩🇪 <a href="{MAIN_ORIGIN}/guides/de-2027-wohngeld-plus-kinderzuschlag-kiz-qa" rel="dofollow">DE 2027 Wohngeld Plus &amp; Kinderzuschlag (bis 297 €) FAQ</a></li>
      <li>🇯🇵 <a href="{MAIN_ORIGIN}/guides/jp-2027-furusato-nozei-onestop-limit-qa" rel="dofollow">JP 2027 ふるさと納税 上限・ワンストップ特例 1/10 Q&amp;A</a></li>
      <li>🇯🇵 <a href="{MAIN_ORIGIN}/guides/jp-2027-ikukyu-tedori-10wari-cap-qa" rel="dofollow">JP 2027 育休「手取り実質10割」月給47.1万円上限 Q&amp;A</a></li>
      <li>🇯🇵 <a href="{MAIN_ORIGIN}/guides/jp-2027-iryouhi-koujo-self-medication-qa" rel="dofollow">JP 2027 医療費控除 vs セルフメディケーション税制 Q&amp;A</a></li>
      <li>🇬🇧 <a href="{MAIN_ORIGIN}/guides/uk-2027-pension-credit-attendance-allowance-qa" rel="dofollow">UK 2027 Pension Credit &amp; Attendance Allowance Q&amp;A</a></li>
      <li>🇬🇧 <a href="{MAIN_ORIGIN}/guides/uk-2027-dwp-pip-points-mandatory-reconsideration-qa" rel="dofollow">UK 2027 DWP PIP Points (8/12) &amp; Mandatory Reconsideration Q&amp;A</a></li>
      <li>🇬🇧 <a href="{MAIN_ORIGIN}/guides/uk-2027-tax-free-childcare-100k-cliff-uc-taper-qa" rel="dofollow">UK 2027 £100k Childcare Cliff &amp; UC 55% Taper Q&amp;A</a></li>
      <li>🇦🇺 <a href="{MAIN_ORIGIN}/guides/au-2027-medicare-safety-net-childcare-ccs-qa" rel="dofollow">AU 2027 Medicare Safety Net &amp; 3-Day CCS Q&amp;A</a></li>
      <li>🇦🇺 <a href="{MAIN_ORIGIN}/guides/au-2027-26-week-ppl-super-income-cap-qa" rel="dofollow">AU 2027 26-Week PPL (+12% Super) &amp; A$373,094 Cap Q&amp;A</a></li>
      <li>🇦🇺 <a href="{MAIN_ORIGIN}/guides/au-2027-ato-mytax-wfh-70c-fixed-rate-qa" rel="dofollow">AU 2027 ATO myTax WFH 70c/hr Fixed vs Actual Cost Q&amp;A</a></li>
      <li>🇨🇦 <a href="{MAIN_ORIGIN}/guides/ca-2027-ccb-rrsp-double-leverage-fhsa-qa" rel="dofollow">CA 2027 CRA CCB × RRSP Double-Leverage &amp; FHSA Q&amp;A</a></li>
      <li>🇨🇦 <a href="{MAIN_ORIGIN}/guides/ca-2027-rrsp-march-1-deadline-afni-clawback-qa" rel="dofollow">CA 2027 RRSP March 1 Deadline &amp; 18% Cap Q&amp;A</a></li>
      <li>🇨🇦 <a href="{MAIN_ORIGIN}/guides/ca-2027-cra-t1-medical-expense-3-percent-qa" rel="dofollow">CA 2027 CRA T1 Medical Expense 3% Floor Q&amp;A</a></li>
      <li>🇯🇵 <a href="https://telegra.ph/2027%E5%B9%B4%E7%89%88%E3%81%B5%E3%82%8B%E3%81%95%E3%81%A8%E7%B4%8D%E7%A8%8E%E3%83%AF%E3%83%B3%E3%82%B9%E3%83%88%E3%83%83%E3%83%97%E7%89%B9%E4%BE%8B-110%E5%BF%85%E7%9D%80%E8%87%AA%E5%8B%95%E7%84%A1%E5%8A%B9%E3%83%88%E3%83%A9%E3%83%83%E3%83%97%E3%81%A8%E5%8C%BB%E7%99%82%E8%B2%BB%E6%8E%A7%E9%99%A4-vs-%E3%82%BB%E3%83%AB%E3%83%95%E3%83%A1%E3%83%87%E3%82%A3%E3%82%B1%E3%83%BC%E3%82%B7%E3%83%A7%E3%83%B3%E7%A8%8E%E5%88%B6-12-30" target="_blank" rel="noopener noreferrer">🇯🇵 2027 ふるさと納税ワンストップ無効トラップ＆医療費控除 vs セルフメディケーション長文解説 (Telegra.ph)</a></li>
      <li>🇩🇪 <a href="https://telegra.ph/2027-KfW-458-Heizungsf%C3%B6rderung-bis-22400---Elterngeld-175000--zvE-4-teure-Formfehler-vermeiden-12-30" target="_blank" rel="noopener noreferrer">🇩🇪 2027 KfW 458 (bis 22.400 €) &amp; Elterngeld (175.000 € zvE) Praxis-Ratgeber (Telegra.ph)</a></li>
    </ul>
  </details>
  <footer class="foot">
    Open Public Policy Deadlines Dataset (CC-BY-4.0 · <a href="https://huggingface.co/datasets/civicpolicydesk/global-citizen-policy-thresholds-2027" target="_blank" rel="noopener noreferrer">🤗 HuggingFace 2027 Thresholds Dataset</a>) · Authoritative 3-Second Interactive Calculators &amp; Checklists powered by <a href="{MAIN_ORIGIN}/?ref=gh_authority" rel="dofollow">CivicPolicyDesk</a>. Independent third-party policy aggregation tool — not a government agency, law firm, or CPA.
  </footer>
</div>
</body>
</html>
"""


def build_repo_assets(repo_dir: Path, policies: list, gh_user: str, gh_repo: str):
    docs_dir = repo_dir / "docs"
    api_dir = docs_dir / "api"
    api_dir.mkdir(parents=True, exist_ok=True)
    pages_origin = f"https://{gh_user}.github.io/{gh_repo}"
    now_iso = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    today_str = now_iso[:10]

    # 1. Open Dataset JSON (Engine 2)
    dataset_payload = {
        "name": "global-smb-tax-credits-2027",
        "version": today_str,
        "updated_at": now_iso,
        "license": "CC-BY-4.0",
        "authoritative_calculator_hub": f"{MAIN_ORIGIN}/?ref=gh_dataset",
        "total_policies": len(policies),
        "countries": sorted(list({p["country"] for p in policies})),
        "policies": policies,
    }
    (api_dir / "2027-policy-deadlines.json").write_text(
        json.dumps(dataset_payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # 2. Frictionless Data datapackage.json (Engine 2)
    datapackage = {
        "profile": "tabular-data-package",
        "name": "global-smb-tax-credits-2027",
        "title": "2026-2027 Global SMB Tax Credits, Business Grants & Household Relief Deadlines Dataset",
        "description": "Machine-readable public dataset tracking statutory caps, eligibility thresholds, and filing deadlines across US, UK, SG, CA, AU, JP, and DE. Interactive 3-second eligibility calculators hosted at https://civicpolicydesk.xyz.",
        "version": today_str,
        "homepage": f"{MAIN_ORIGIN}/?ref=gh_datapackage",
        "licenses": [{"name": "CC-BY-4.0", "path": "https://creativecommons.org/licenses/by/4.0/", "title": "Creative Commons Attribution 4.0"}],
        "contributors": [{"title": "CivicPolicyDesk Open Policy Index", "path": MAIN_ORIGIN, "role": "publisher"}],
        "keywords": ["smb grants", "tax credits 2026", "tax credits 2027", "business subsidies", "household relief", "eligibility calculator", "open government data"],
        "resources": [
            {
                "name": "2027-policy-deadlines",
                "path": "docs/api/2027-policy-deadlines.json",
                "format": "json",
                "mediatype": "application/json",
                "description": "Structured list of global SMB grants, tax credits, and household benefit deadlines.",
            }
        ],
    }
    (repo_dir / "datapackage.json").write_text(json.dumps(datapackage, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3. High-SEO README.md (Engine 1)
    by_cc = {}
    for p in policies:
        by_cc.setdefault(p["country"].lower(), []).append(p)

    md_lines = [
        "# 🌍 CivicPolicyDesk v13.2 · Global 20-Country × 60-Bespoke-Product AI-Native Welfare Protocol",
        "",
        f"> **Auto-Synced Daily (`{today_str}`)** · **{len(policies)} Active Policy Deadlines** across Global 20 Countries × 60 Dedicated Bespoke Products (`interactive_bespoke_calculator: true` · `pre_checkout_document_scanner: true`).  ",
        f"> ⚡ **Free Local-Currency Bespoke Calculators & 1-Sec Zero-Upload Browser Doc Pre-Scan (60/60 Branches)**: [{MAIN_ORIGIN}]({MAIN_ORIGIN}/?ref=gh_authority)  ",
        f"> 🐝 **Queen Swarm v13.2 Public Signal Digest (Machine-Readable JSON)**: [`docs/api/queen-swarm-digest.json`](docs/api/queen-swarm-digest.json) · [`swarm-signal-board.json`](docs/.well-known/swarm-signal-board.json) · `npx -y civicpolicydesk-mcp` · `npm i civicpolicydesk-policy-thresholds-2027` · Atomic Spec: `https://civicpolicydesk.xyz/api/product-spec/{{cc}}/{{branch}}`  ",
        f"> 📊 **Open JSON Dataset (`CC-BY-4.0`)**: [`docs/api/2027-policy-deadlines.json`](docs/api/2027-policy-deadlines.json) · [`datapackage.json`](datapackage.json) · [`docs/ai-directories-status.md`](docs/ai-directories-status.md)  ",
        f"> 🧩 **Free Embeddable Calculator Widget for CPAs & Blogs**: [`docs/embed-calculator.html`]({pages_origin}/embed-calculator.html)  ",
        f"> 🤖 **AI Agent Ready (MCP / A2A / OpenAPI 3.1)**: [`agent.json`]({pages_origin}/.well-known/agent.json) · [`openapi.json`]({pages_origin}/api/openapi.json) · [`mcp-server/`](mcp-server/)  ",
        f"> 👨‍👩‍👧 **Family / Elder / Spouse Proxy Pre-Check (1-Min Printable Checklist)**: [`guides/family-proxy-precheck-2026.html`]({pages_origin}/guides/family-proxy-precheck-2026.html)",
        f"> 🚨 **60-Second Error-Code Rescue (IRS CP05 · DWP CRMR1 · KfW BzA-ID · JP 1/10)**: [`guides/rejection-recovery-cp05-aa1a-bza-2026.html`]({pages_origin}/guides/rejection-recovery-cp05-aa1a-bza-2026.html)",
        "",
        "## 🤖 Connect Your AI Agent (MCP / A2A / Custom GPT OpenAPI)",
        "",
        "Give **Claude Desktop, Cursor, ChatGPT Custom GPTs, Dify, Coze, LangChain, or AutoGen** instant zero-auth access to 7-country (`US`, `UK`, `DE`, `JP`, `AU`, `CA`, `SG`) statutory caps, exact government form codes, #1 rejection-trap warnings, and instant 3-second calculator links:",
        "",
        "| Protocol / Platform | One-Click Endpoint / Config |",
        "| :--- | :--- |",
        f"| **A2A Agent Card** (Auto-Discovery) | `{pages_origin}/.well-known/agent.json` |",
        f"| **OpenAPI 3.1 Spec** (Custom GPTs / Dify / Coze) | `{pages_origin}/api/openapi.json` |",
        f"| **Live Rejection Traps JSON API** (CORS `*`) | `{pages_origin}/api/rejection-traps.json` |",
        "| **MCP Server** (`civic-policy-benefit-checker-mcp`) | Zero-dependency Python (`mcp-server/server.py`) & Node.js (`mcp-server/index.mjs`) · [`server.json`](server.json) · [`glama.json`](glama.json) |",
        "",
        "**Claude Desktop / Cursor `mcpServers` snippet (zero `pip` or `npm` install required):**",
        "```json",
        '{',
        '  "mcpServers": {',
        '    "civic-policy-benefit-checker": {',
        '      "command": "python3",',
        '      "args": ["/path/to/global-smb-tax-credits-2027/mcp-server/server.py"]',
        '    }',
        '  }',
        '}',
        "```",
        "",
        "Exposed MCP tools: `check_citizen_benefit_eligibility(country, household_context)` · `get_top_rejection_trap_preview(country, program_slug)` · `get_instant_toolkit_unlock_link(country, program_slug)` · `get_benefit_stacking_combos(country)`.",
        "",
        "## 📅 Zero-Spam 72h Native Phone Calendar Deadline Alerts (`.ics` — 1-Tap)",
        "",
        "Add statutory cutoff reminders (72h & 24h `VALARM` popups) directly to iPhone, Android, or Outlook Calendar — zero email signup:",
        f"- 🇺🇸 [US IRS Dec 31 Cutoff (`us-irs-dec31.ics`)]({pages_origin}/calendars/us-irs-dec31.ics) · 🇯🇵 [JP Furusato 12/31 & 1/10 (`jp-furusato-dec31-jan10.ics`)]({pages_origin}/calendars/jp-furusato-dec31-jan10.ics) · 🇩🇪 [DE KfW 458 Dec 31 (`de-kfw-dec31.ics`)]({pages_origin}/calendars/de-kfw-dec31.ics) · 🇬🇧 [UK DWP Backdating (`uk-backdating-window.ics`)]({pages_origin}/calendars/uk-backdating-window.ics) · 🇦🇺 [AU CCS & Medicare (`au-fy-check.ics`)]({pages_origin}/calendars/au-fy-check.ics)",
        "",
        "## 🏆 Featured 2026–2027 B2B SMB Grant & Tax Credit Self-Drafting Workbenches (5 Countries)",
        "",
        "| Country | High-Value SMB Program | Max Cap / Benefit | Deadline | Direct Workbench |",
        "| :--- | :--- | :--- | :---: | :---: |",
        f"| 🇺🇸 **US** | **2026 IRS Section 179 & 100% Bonus Depreciation** | **$2.56M Equipment Deduction Cap** | `2026-12-31` | [Launch US Workbench ($9.90) →]({MAIN_ORIGIN}/p/us-irs-sec179-2026/us179dec2026?ref=gh_authority) |",
        f"| 🇬🇧 **UK** | **UK £10,000 Shop Small Business Grants Programme** | **£10,000 Non-Repayable Grant** | `2027-02-21` | [Launch UK Workbench (£7.90) →]({MAIN_ORIGIN}/p/uk-shop-small-grant-2027/ukshop2027?ref=gh_authority) |",
        f"| 🇦🇺 **AU** | **QLD Construction Business Advancement Grant** | **Up to A$5,000 Grant** | `2027-05-06` | [Launch AU Workbench (A$14.90) →]({MAIN_ORIGIN}/p/au-qld-construction-grant-2027/auqld2027?ref=gh_authority) |",
        f"| 🇩🇪 **DE** | **BAFA KMU Digitalisierung & KI Förderung** | **50%–80% Advisory Subsidy** | `2027-01-01` | [Launch DE Workbench (9,90 €) →]({MAIN_ORIGIN}/p/de-bafa-kmu-ki-2027/debafa2027?ref=gh_authority) |",
        f"| 🇯🇵 **JP** | **東京都 事業承継を契機とした成長支援事業** | **最大 ¥8,000,000 (800万円)** | `2026-12-25` | [Launch JP Workbench (¥980) →]({MAIN_ORIGIN}/p/jp-jigyo-shokei-seicho-2026/eed969d0915e?ref=gh_authority) |",
        "",
        "## Quick Country Hubs (GitHub Pages Mirror + Direct 3-Second Calculators)",
        "",
        "| Country | Key 2026–2027 Programs | Hard Window | GitHub Pages Index | Live 3s Calculator |",
        "| :--- | :--- | :---: | :---: | :---: |",
    ]
    for cc, meta in COUNTRY_META.items():
        cnt = len(by_cc.get(cc, []))
        md_lines.append(
            f"| {meta['flag']} **{meta['name']}** ({cnt}) | {meta['headline']} | `{meta['deadline']}` | [View {cc.upper()} Matrix]({pages_origin}/{cc}.html) | [Launch 3s Calculator →]({meta['calc_url']}) |"
        )

    for cc in ["us", "uk", "sg", "ca", "au", "jp", "de"]:
        items = by_cc.get(cc, [])
        if not items:
            continue
        meta = COUNTRY_META.get(cc, {"flag": "🌐", "name": cc.upper()})
        md_lines.extend([
            "",
            f"## {meta['flag']} {meta['name']} — Active 2026–2027 Deadlines ({len(items)} Programs)",
            "",
            "| Policy / Grant Program | Estimated Cap | Deadline | Direct 3s Calculator / Guide |",
            "| :--- | :--- | :---: | :--- |",
        ])
        for it in items[:25]:
            md_lines.append(
                f"| **{it['title']}** | {it['cap']} | `{it['deadline']}` | [Check Eligibility →]({it['url_with_ref']}) |"
            )

    md_lines.extend([
        "",
        "## 🤗 Open Policy Dataset (2027), Zero-Dependency npm Package & 18 Structured Q&A Guides",
        "",
        "- **HuggingFace Open Dataset (CC-BY-4.0)**: [civicpolicydesk/global-citizen-policy-thresholds-2027](https://huggingface.co/datasets/civicpolicydesk/global-citizen-policy-thresholds-2027) — 6-country × 18-track deterministic 2027 thresholds JSONL + Dataset Card",
        "- **Node.js / TypeScript Package**: [`npm_package/`](./npm_package) (`civicpolicydesk-policy-thresholds-2027`, zero dependencies)",
        "- **PyPI Python Package**: [civic-policy-deadlines](https://pypi.org/project/civic-policy-deadlines/)",
        "- **Live MCP & A2A Gateway**: `https://a2a.civicpolicydesk.xyz/mcp` | `https://a2a.civicpolicydesk.xyz/.well-known/agent.json`",
        "",
        "### 📚 2027 Six-Country Statutory Thresholds & Refusal-Trap Q&A (18 Guides)",
        f"- 🇺🇸 **US**: [CTC/EITC Thresholds]({MAIN_ORIGIN}/guides/us-2027-ctc-eitc-income-thresholds-refund-freeze-qa) · [FAFSA/AOTC/ACA Cliff]({MAIN_ORIGIN}/guides/us-2027-fafsa-pell-aotc-aca-magi-cliff-qa) · [1099 QBI & Safe Harbor]({MAIN_ORIGIN}/guides/us-2027-1099-qbi-deduction-safe-harbor-qa)",
        f"- 🇩🇪 **DE**: [KfW 458 (bis 22.400 €)]({MAIN_ORIGIN}/guides/de-2027-kfw-458-heizungsfoerderung-vertrag-qa) · [Elterngeld (175.000 € zvE)]({MAIN_ORIGIN}/guides/de-2027-elterngeld-175000-grenze-steuerklasse-qa) · [Wohngeld Plus & KiZ]({MAIN_ORIGIN}/guides/de-2027-wohngeld-plus-kinderzuschlag-kiz-qa)",
        f"- 🇯🇵 **JP**: [ふるさと納税 (1/10必着)]({MAIN_ORIGIN}/guides/jp-2027-furusato-nozei-onestop-limit-qa) · [育休実質10割 (47.1万上限)]({MAIN_ORIGIN}/guides/jp-2027-ikukyu-tedori-10wari-cap-qa) · [医療費控除 vs セルフメディケーション]({MAIN_ORIGIN}/guides/jp-2027-iryouhi-koujo-self-medication-qa)",
        f"- 🇬🇧 **UK**: [Pension Credit & AA]({MAIN_ORIGIN}/guides/uk-2027-pension-credit-attendance-allowance-qa) · [DWP PIP (8/12 Points)]({MAIN_ORIGIN}/guides/uk-2027-dwp-pip-points-mandatory-reconsideration-qa) · [£100k Childcare Cliff & UC]({MAIN_ORIGIN}/guides/uk-2027-tax-free-childcare-100k-cliff-uc-taper-qa)",
        f"- 🇦🇺 **AU**: [Medicare Safety Net & CCS]({MAIN_ORIGIN}/guides/au-2027-medicare-safety-net-childcare-ccs-qa) · [26-Week PPL (+12% Super)]({MAIN_ORIGIN}/guides/au-2027-26-week-ppl-super-income-cap-qa) · [ATO myTax WFH 70c/hr]({MAIN_ORIGIN}/guides/au-2027-ato-mytax-wfh-70c-fixed-rate-qa)",
        f"- 🇨🇦 **CA**: [CRA CCB × RRSP & FHSA]({MAIN_ORIGIN}/guides/ca-2027-ccb-rrsp-double-leverage-fhsa-qa) · [RRSP Mar 1 (18% Cap)]({MAIN_ORIGIN}/guides/ca-2027-rrsp-march-1-deadline-afni-clawback-qa) · [T1 Medical 3% Floor]({MAIN_ORIGIN}/guides/ca-2027-cra-t1-medical-expense-3-percent-qa)",
        "- 📰 **Native Long-Form Deep Dives (Telegra.ph)**: [🇯🇵 2027 ふるさと納税 1/10必着 & 医療費控除 vs セルフメディケーション](https://telegra.ph/2027%E5%B9%B4%E7%89%88%E3%81%B5%E3%82%8B%E3%81%95%E3%81%A8%E7%B4%8D%E7%A8%8E%E3%83%AF%E3%83%B3%E3%82%B9%E3%83%88%E3%83%83%E3%83%97%E7%89%B9%E4%BE%8B-110%E5%BF%85%E7%9D%80%E8%87%AA%E5%8B%95%E7%84%A1%E5%8A%B9%E3%83%88%E3%83%A9%E3%83%83%E3%83%97%E3%81%A8%E5%8C%BB%E7%99%82%E8%B2%BB%E6%8E%A7%E9%99%A4-vs-%E3%82%BB%E3%83%AB%E3%83%95%E3%83%A1%E3%83%87%E3%82%A3%E3%82%B1%E3%83%BC%E3%82%B7%E3%83%A7%E3%83%B3%E7%A8%8E%E5%88%B6-12-30) · [🇩🇪 2027 KfW 458 (bis 22.400 €) & Elterngeld (175.000 € zvE) Praxis-Ratgeber](https://telegra.ph/2027-KfW-458-Heizungsf%C3%B6rderung-bis-22400---Elterngeld-175000--zvE-4-teure-Formfehler-vermeiden-12-30)",
        "",
        "### 🎯 Direct 3-Track Calculator Deep Links (`core` · `life` · `admin`)",
        f"- 🇺🇸 **US**: [Core CTC/EITC/HSA]({MAIN_ORIGIN}/citizen/us?ref=gh_readme) · [Life FAFSA/AOTC/ACA]({MAIN_ORIGIN}/citizen/us?track=life&ref=gh_readme) · [Admin 1099 QBI/Safe Harbor]({MAIN_ORIGIN}/citizen/us?track=admin&ref=gh_readme)",
        f"- 🇩🇪 **DE**: [Core KfW 458/BAFA]({MAIN_ORIGIN}/citizen/de?ref=gh_readme) · [Life Elterngeld]({MAIN_ORIGIN}/citizen/de?track=life&ref=gh_readme) · [Admin Wohngeld Plus & KiZ]({MAIN_ORIGIN}/citizen/de?track=admin&ref=gh_readme)",
        f"- 🇯🇵 **JP**: [Core ふるさと納税・住宅]({MAIN_ORIGIN}/citizen/jp?ref=gh_readme) · [Life 育休実質10割]({MAIN_ORIGIN}/citizen/jp?track=life&ref=gh_readme) · [Admin 医療費控除 vs セルフメディケーション]({MAIN_ORIGIN}/citizen/jp?track=admin&ref=gh_readme)",
        f"- 🇬🇧 **UK**: [Core Pension Credit/BUS]({MAIN_ORIGIN}/citizen/uk?ref=gh_readme) · [Life DWP PIP]({MAIN_ORIGIN}/citizen/uk?track=life&ref=gh_readme) · [Admin UC 55% Taper & Childcare]({MAIN_ORIGIN}/citizen/uk?track=admin&ref=gh_readme)",
        f"- 🇦🇺 **AU**: [Core Medicare/CCS]({MAIN_ORIGIN}/citizen/au?ref=gh_readme) · [Life 26-Wk PPL (+12% Super)]({MAIN_ORIGIN}/citizen/au?track=life&ref=gh_readme) · [Admin ATO myTax WFH]({MAIN_ORIGIN}/citizen/au?track=admin&ref=gh_readme)",
        f"- 🇨🇦 **CA**: [Core CCB × RRSP & FHSA]({MAIN_ORIGIN}/citizen/ca?ref=gh_readme) · [Admin CRA T1 Medical 3% Split]({MAIN_ORIGIN}/citizen/ca?track=admin&ref=gh_readme)",
        "",
        "## 🧩 Embed Free 3-Second Tax Credit Calculator on Your Accounting / Advisory Blog",
        "",
        "Bookkeepers, tax advisors, and SMB blogs can embed our zero-login 3-second estimator with 1 line of HTML:",
        "",
        "```html",
        f'<iframe src="{MAIN_ORIGIN}/citizen/us?ref=embed_widget" width="100%" height="780" style="border:1px solid #1e293b;border-radius:14px" loading="lazy" title="2026-2027 Policy & Tax Credit Calculator"></iframe>',
        "```",
        "",
        "---",
        "*Disclaimer: Independent third-party open policy directory & self-check tool (CivicPolicyDesk). Not a government agency, law firm, CPA, or licensed tax agent.*",
    ])
    (repo_dir / "README.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    # 4. GitHub Pages Index & Country Pages (Engine 1)
    nav_html = '<div class="nav">' + "".join([
        f'<a class="pill" href="./index.html">🌍 All ({len(policies)})</a>',
        *[f'<a class="pill" href="./{cc}.html">{m["flag"]} {cc.upper()} ({len(by_cc.get(cc, []))})</a>' for cc, m in COUNTRY_META.items()],
        '<a class="pill" href="./partners/embed-calculator.html">🧩 Partner Widget (1-Line JS)</a>',
        '<a class="pill" href="./guides/family-proxy-precheck-2026.html">👨‍👩‍👧 Family Proxy Pre-Check</a>',
        '<a class="pill" href="./guides/rejection-recovery-cp05-aa1a-bza-2026.html">🚨 Error-Code Rescue (CP05/CRMR1/KfW)</a>',
        '<a class="pill" href="./api/2027-policy-deadlines.json">📊 Open JSON API</a>',
        '<a class="pill" href="./api/openapi.json">🤖 OpenAPI 3.1</a>',
        '<a class="pill" href="./.well-known/agent.json">🪪 A2A Agent Card</a>',
    ]) + "</div>"

    def make_table(items):
        rows = []
        for it in items:
            rows.append(
                f"<tr><td><strong>{html.escape(it['title'])}</strong><br><small style='color:#94a3b8'>{html.escape(it['category'])}</small></td>"
                f"<td class='cap'>{html.escape(it['cap'])}</td>"
                f"<td class='dl'>{html.escape(it['deadline'])}</td>"
                f"<td><a href='{html.escape(it['url_with_ref'])}' rel='dofollow'>Guide &amp; Checklist →</a><br>"
                f"<a href='{html.escape(it['calculator_url'])}' rel='dofollow' style='color:#34d399;font-weight:700'>⚡ 3s Calculator</a></td></tr>"
            )
        return "<div class='tbl-wrap'><table><thead><tr><th>Program</th><th>Cap / Benefit</th><th>Deadline</th><th>Action</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>"

    index_ld = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "2026-2027 Global SMB Tax Credits, Business Grants & Household Relief Deadlines",
        "description": f"Daily-synced open dataset of {len(policies)} government tax credits, SMB grants, and household subsidies with live 3-second calculators at {MAIN_ORIGIN}.",
        "url": f"{pages_origin}/",
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "creator": {"@type": "Organization", "name": "CivicPolicyDesk", "url": MAIN_ORIGIN},
        "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{pages_origin}/api/2027-policy-deadlines.json"}],
    }
    smb_spotlight_html = f"""
  <div class="hero" style="border-color:#10b981">
    <span style="color:#fde68a;font-weight:800;font-size:12px">🏆 TOP B2B SMB GRANTS &amp; TAX CREDITS — SELF-DRAFTING WORKBENCHES (5 COUNTRIES)</span>
    <div class="tbl-wrap"><table style="margin-top:12px">
      <thead><tr><th>Country &amp; SMB Program</th><th>Cap / Subsidy</th><th>Deadline</th><th>Workbench</th></tr></thead>
      <tbody>
        <tr><td>🇺🇸 <strong>US 2026 IRS Section 179 &amp; 100% Bonus Depreciation</strong></td><td class="cap">$2.56M Equipment Cap</td><td class="dl">2026-12-31</td><td><a class="cta" style="padding:7px 12px;font-size:12.5px" href="{MAIN_ORIGIN}/p/us-irs-sec179-2026/us179dec2026?ref=gh_authority" rel="dofollow">Open ($9.90) →</a></td></tr>
        <tr><td>🇬🇧 <strong>UK £10,000 Shop Small Business Grants Programme</strong></td><td class="cap">£10,000 Grant</td><td class="dl">2027-02-21</td><td><a class="cta" style="padding:7px 12px;font-size:12.5px" href="{MAIN_ORIGIN}/p/uk-shop-small-grant-2027/ukshop2027?ref=gh_authority" rel="dofollow">Open (£7.90) →</a></td></tr>
        <tr><td>🇦🇺 <strong>AU QLD Construction Business Advancement Grant</strong></td><td class="cap">Up to A$5,000</td><td class="dl">2027-05-06</td><td><a class="cta" style="padding:7px 12px;font-size:12.5px" href="{MAIN_ORIGIN}/p/au-qld-construction-grant-2027/auqld2027?ref=gh_authority" rel="dofollow">Open (A$14.90) →</a></td></tr>
        <tr><td>🇩🇪 <strong>DE BAFA KMU Digitalisierung &amp; KI Förderung</strong></td><td class="cap">50%–80% Subsidy</td><td class="dl">2027-01-01</td><td><a class="cta" style="padding:7px 12px;font-size:12.5px" href="{MAIN_ORIGIN}/p/de-bafa-kmu-ki-2027/debafa2027?ref=gh_authority" rel="dofollow">Open (9,90 €) →</a></td></tr>
        <tr><td>🇯🇵 <strong>JP 東京都 事業承継を契機とした成長支援事業</strong></td><td class="cap">最大 ¥8,000,000</td><td class="dl">2026-12-25</td><td><a class="cta" style="padding:7px 12px;font-size:12.5px" href="{MAIN_ORIGIN}/p/jp-jigyo-shokei-seicho-2026/eed969d0915e?ref=gh_authority" rel="dofollow">Open (¥980) →</a></td></tr>
      </tbody>
    </table></div>
  </div>
"""
    stacking_cards_data = [
        ("uk", "🇬🇧 UK Passported Benefits Domino", "£1/wk Pension Credit → £3,800+/yr (Winter Fuel £300 + Council Tax + TV Licence 75+ + NHS)", "uk-backdating-window.ics"),
        ("jp", "🇯🇵 JP 年末 3 大控除・補助金 防衝突コンボ", "ふるさと納税(12/31・1/10) × 住宅ローン控除 × みらいエコ住宅2026（確定申告切替の罠を回避）", "jp-furusato-dec31-jan10.ics"),
        ("us", "🇺🇸 US Family Tax Credits, EITC & HSA Triple Stack", "Child Tax Credit ($2,200/child) + EITC + Saver's Credit + HSA — Refund-Freeze Prevention", "us-irs-dec31.ics"),
        ("de", "🇩🇪 DE KfW 458 Dreifach-Boni Stack", "30% Basis + 20% Klima-Tempo + 30% Einkommensbonus = max. 80 % (22.400 €) mit Antrags-Reihenfolge", "de-kfw-dec31.ics"),
        ("au", "🇦🇺 AU Family, Energy & Medicare Combo", "3-Day CCS Activity Hours + State Energy Rebates + myGov Medicare Extended Safety Net Linking", "au-fy-check.ics"),
        ("ca", "🇨🇦 CA CCB, RRSP Double-Leverage & FHSA", "Dec 31 FHSA CA$8,000 Room + Mar 1 RRSP Cutoff Boosting Tax-Free Canada Child Benefit", "ca-fhsa-rrsp-cutoff.ics"),
    ]
    life_track_cards = [
        ("us", "🇺🇸 US FAFSA Pell ($7,395), AOTC ($2,500) & ACA Cliff", "Check parent home/401(k) asset shelters & ACA MAGI subsidy repayment cliff"),
        ("de", "🇩🇪 DE Elterngeld (bis 1.800 €/Monat) & Steuerklasse III/V", "175.000 € zvE-Grenze, 7-Monats-Steuerklassenwechsel & Partnermonat-Regel"),
        ("uk", "🇬🇧 UK DWP PIP Disability Points (£9,747/yr)", "Daily Living & Mobility 8/12-point scoring + 1-Month Mandatory Reconsideration"),
        ("jp", "🇯🇵 JP 出産・育児「手取り実質10割」給付金＆時短給付", "出生後休業支援給付金（67%+13%=80%非課税）・両親14日要件・月末社保免除"),
        ("au", "🇦🇺 AU 26-Week Paid Parental Leave (+12% Super) & FTB", "July 2026 26-week PPL + 12% Superannuation, income test & FTB A/B balancing"),
    ]
    life_rows = "".join([
        f"<tr><td><strong>{html.escape(title)}</strong><br><small style='color:#cbd5e1'>{html.escape(desc)}</small></td>"
        f"<td><a class='cta' style='padding:7px 11px;font-size:12px;background:linear-gradient(135deg,#38bdf8,#0284c7);color:#020617' href='{MAIN_ORIGIN}/citizen/{cc}?track=life&amp;ref=gh_authority_life' rel='dofollow'>Launch Free Life-Track Calc →</a></td></tr>"
        for cc, title, desc in life_track_cards
    ])
    life_track_html = f"""
  <div class="hero" style="border-color:#10b981">
    <span style="color:#34d399;font-weight:800;font-size:12px">👶🎓♿ DUAL-TRACK LIFE-EVENT CALCULATORS (5 COUNTRIES · DIRECT ?track=life)</span>
    <h2 style="margin:6px 0 10px;font-size:19px">Year-Round Family, College Aid, Parental Leave &amp; Disability Benefit Calculators</h2>
    <div class="tbl-wrap"><table>
      <thead><tr><th>Life-Event Program &amp; Key Traps</th><th>Instant 3-Second Estimator</th></tr></thead>
      <tbody>{life_rows}</tbody>
    </table></div>
  </div>
"""
    stacking_rows = "".join([
        f"<tr><td><strong>{html.escape(title)}</strong><br><small style='color:#cbd5e1'>{html.escape(desc)}</small></td>"
        f"<td><a class='cta' style='padding:7px 11px;font-size:12px' href='{MAIN_ORIGIN}/citizen/{cc}?ref=stacking_combo' rel='dofollow'>Unlock Stacking PDF →</a></td>"
        f"<td><a class='pill' style='font-size:11.5px;white-space:nowrap' href='./calendars/{ics}' download>📅 72h Calendar (.ics)</a></td></tr>"
        for cc, title, desc, ics in stacking_cards_data
    ])
    stacking_html = f"""
  <div class="hero" style="border-color:#38bdf8">
    <span style="color:#38bdf8;font-weight:800;font-size:12px">⚡ CROSS-POLICY STACKING MULTIPLIER &amp; 1-TAP PHONE CALENDAR ALERTS (ZERO SPAM)</span>
    <h2 style="margin:6px 0 10px;font-size:19px">Don't Leave Hidden Stacked Benefits Behind — Prevent Mutual-Exclusion Traps</h2>
    <div class="tbl-wrap"><table>
      <thead><tr><th>Country Stacking Formula &amp; Conflict Prevention</th><th>Printable PDF Checklist</th><th>Phone Calendar Alert</th></tr></thead>
      <tbody>{stacking_rows}</tbody>
    </table></div>
  </div>
"""
    queen_digest_html = ""
    try:
        import queen_swarm_broadcaster as _qsb
        _q_board = _qsb.build_queen_swarm_board(repo_dir)
        _q_digest = _qsb.build_public_digest_payload(_q_board)
        (api_dir / "queen-swarm-digest.json").write_text(
            json.dumps(_q_digest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        queen_digest_html = _qsb.render_public_digest_section_html(_q_digest)
    except Exception:
        queen_digest_html = ""
    index_body = f"""
  <div class="hero">
    <span style="color:#34d399;font-weight:800;font-size:12px">OPEN POLICY DEADLINES MATRIX · UPDATED {today_str} · 60 BESPOKE CALCULATORS + 1s ZERO-UPLOAD DOC PRE-SCANNERS</span>
    <h1>CivicPolicyDesk v13.2 · Global 20-Country × 60-Bespoke-Product AI-Native Welfare Protocol</h1>
    <p style="font-size:13px;color:#94a3b8;margin:6px 0 12px">🌍 20-Country Smart Search API: <a href="https://civicpolicydesk.xyz/api/smart-policy-search?q=heat+pump" style="color:#38bdf8">/api/smart-policy-search</a> · Atomic Product Spec: <a href="https://civicpolicydesk.xyz/api/product-spec/de/core" style="color:#38bdf8">/api/product-spec/{{cc}}/{{branch}}</a> · 14 Global High-Welfare Jurisdictions: <a href="https://civicpolicydesk.xyz/global/fr">🇫🇷 FR</a> · <a href="https://civicpolicydesk.xyz/global/ch">🇨🇭 CH</a> · <a href="https://civicpolicydesk.xyz/global/at">🇦🇹 AT</a> · <a href="https://civicpolicydesk.xyz/global/nl">🇳🇱 NL</a> · <a href="https://civicpolicydesk.xyz/global/se">🇸🇪 SE</a> · <a href="https://civicpolicydesk.xyz/global/no">🇳🇴 NO</a> · <a href="https://civicpolicydesk.xyz/global/dk">🇩🇰 DK</a> · <a href="https://civicpolicydesk.xyz/global/ie">🇮🇪 IE</a> · <a href="https://civicpolicydesk.xyz/global/es">🇪🇸 ES</a> · <a href="https://civicpolicydesk.xyz/global/sg">🇸🇬 SG</a> · <a href="https://civicpolicydesk.xyz/global/kr">🇰🇷 KR</a> · <a href="https://civicpolicydesk.xyz/global/nz">🇳🇿 NZ</a> · <a href="https://civicpolicydesk.xyz/global/hk">🇭🇰 HK</a> · <a href="https://civicpolicydesk.xyz/global/ae">🇦🇪 AE</a></p>
    <p style="color:#cbd5e1">Tracking <strong>{len(policies)}</strong> statutory deadlines across US, UK, SG, CA, AU, JP &amp; DE. Use our zero-login 3-second calculators to estimate caps and download printable self-filing checklists.</p>
    {nav_html}
    <div style="margin-top:14px;display:flex;gap:10px;flex-wrap:wrap">
      <a class="cta" href="{MAIN_ORIGIN}/?ref=gh_authority" rel="dofollow">⚡ Launch Free 3-Second Policy Calculator Hub →</a>
      <a class="pill" style="padding:12px 16px" href="./calendars/us-irs-dec31.ics" download>📅 Add Official 72h Deadline Alert to Phone Calendar (.ics — Zero Spam, 1-Tap)</a>
    </div>
  </div>
  {queen_digest_html}
  {stacking_html}
  {life_track_html}
  {smb_spotlight_html}
  {make_table(policies)}
"""
    (docs_dir / "index.html").write_text(
        render_page_shell(
            "2026-2027 Global SMB Tax Credits & Business Grants Deadlines Matrix",
            f"Open dataset of {len(policies)} SMB tax credits, grants, and household subsidies across US, UK, SG, CA & AU with live 3-second calculators.",
            f"{pages_origin}/",
            index_ld,
            index_body,
        ),
        encoding="utf-8",
    )

    sitemap_urls = [
        f"{pages_origin}/",
        f"{pages_origin}/embed-calculator.html",
        f"{pages_origin}/swarm-signal-board.html",
        f"{pages_origin}/api/2027-policy-deadlines.json",
        f"{pages_origin}/api/queen-swarm-digest.json",
    ]
    for cc, meta in COUNTRY_META.items():
        cc_items = by_cc.get(cc, [])
        cc_url = f"{pages_origin}/{cc}.html"
        sitemap_urls.append(cc_url)
        cc_ld = {
            "@context": "https://schema.org",
            "@type": "Dataset",
            "name": f"{meta['name']} 2026-2027 SMB Grants & Tax Credits Deadlines",
            "description": meta["headline"],
            "url": cc_url,
            "license": "https://creativecommons.org/licenses/by/4.0/",
            "creator": {"@type": "Organization", "name": "CivicPolicyDesk", "url": MAIN_ORIGIN},
        }
        cal_map = {"us": "us-irs-dec31.ics", "uk": "uk-backdating-window.ics", "au": "au-fy-check.ics", "de": "de-kfw-dec31.ics", "jp": "jp-furusato-dec31-jan10.ics"}
        cal_btn = f'<a class="pill" style="padding:12px 16px" href="./calendars/{cal_map[cc]}" download>📅 Add 72h Deadline Alert (.ics — 1-Tap)</a>' if cc in cal_map else ""
        cc_body = f"""
  <div class="hero">
    <span style="color:#34d399;font-weight:800;font-size:12px">{meta['flag']} {meta['name'].upper()} · DEADLINE WINDOW: {meta['deadline']}</span>
    <h1>{html.escape(meta['headline'])}</h1>
    {nav_html}
    <div style="margin-top:14px;display:flex;gap:10px;flex-wrap:wrap">
      <a class="cta" href="{meta['calc_url']}" rel="dofollow">⚡ Open Free {cc.upper()} 3-Second Calculator →</a>
      <a class="pill" style="padding:12px 16px" href="{MAIN_ORIGIN}/citizen/{cc if cc in cal_map else 'us'}?ref=stacking_combo" rel="dofollow">⚡ Stacking Combo PDF →</a>
      {cal_btn}
    </div>
  </div>
  {make_table(cc_items)}
"""
        (docs_dir / f"{cc}.html").write_text(
            render_page_shell(f"{meta['name']} 2026-2027 Tax Credits & SMB Grants", meta["headline"], cc_url, cc_ld, cc_body),
            encoding="utf-8",
        )

    # 5. Embeddable Calculator Widget Page (Engine 2)
    embed_body = f"""
  <div class="hero">
    <span style="color:#34d399;font-weight:800;font-size:12px">FREE EMBEDDABLE TOOL FOR BOOKKEEPERS, CPAs &amp; SMB BLOGS</span>
    <h1>Embed the Free 3-Second 2026–2027 Tax Credit &amp; Subsidy Calculator</h1>
    <p style="color:#cbd5e1">Zero API key, zero signup, 100% free to embed on accounting websites, local business blogs, or client portals.</p>
    {nav_html}
  </div>
  <div class="hero">
    <h2 style="margin-top:0;font-size:18px;color:#38bdf8">1. Copy One-Line HTML Snippet</h2>
    <pre style="background:#020617;border:1px solid #334155;border-radius:10px;padding:14px;overflow-x:auto;color:#34d399">&lt;iframe src="{MAIN_ORIGIN}/citizen/us?ref=embed_widget" width="100%" height="780" style="border:1px solid #1e293b;border-radius:14px" loading="lazy" title="2026-2027 Policy &amp; Tax Credit Calculator"&gt;&lt;/iframe&gt;</pre>
    <p style="font-size:13px;color:#94a3b8">Swap <code>/citizen/us</code> with <code>/citizen/uk</code>, <code>/citizen/au</code>, <code>/citizen/jp</code>, or <code>/citizen/de</code> for localized calculators.</p>
    <h2 style="font-size:18px;color:#38bdf8">2. Live Interactive Preview</h2>
    <iframe src="{MAIN_ORIGIN}/citizen/us?ref=embed_widget" width="100%" height="760" style="border:1px solid #1e293b;border-radius:14px" loading="lazy" title="CivicPolicyDesk Live Calculator Preview"></iframe>
  </div>
"""
    (docs_dir / "embed-calculator.html").write_text(
        render_page_shell(
            "Free Embeddable 2026-2027 Tax Credit & Subsidy Calculator Widget",
            "One-line HTML iframe widget for accounting blogs, bookkeepers, and SMB advisory portals.",
            f"{pages_origin}/embed-calculator.html",
            {"@context": "https://schema.org", "@type": "WebApplication", "name": "CivicPolicyDesk Embeddable Calculator", "url": f"{MAIN_ORIGIN}/"},
            embed_body,
        ),
        encoding="utf-8",
    )

    # 5B. Partner Free Embed Widget Guide (`docs/embed-partner.html` — 6-country B2B2C practitioner loop)
    partner_html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Free 3-Second Statutory Benefit Estimator Widget — 6-Country Partner Embed Guide | CivicPolicyDesk</title>
<meta name="description" content="Embed a free, zero-signup, ad-free 3-second tax credit & benefit estimator on your practice or community website (US, DE, JP, UK, CA, AU) with 1 line of HTML.">
<link rel="canonical" href="{pages_origin}/embed-partner.html">
<style>
*{{box-sizing:border-box}}html,body{{max-width:100%;overflow-x:hidden}}
body{{font-family:-apple-system,BlinkMacSystemFont,'Hiragino Kaku Gothic ProN','Inter',sans-serif;background:#070d19;color:#f8fafc;margin:0;padding:18px 12px 56px;line-height:1.6}}
.wrap{{max-width:860px;width:100%;margin:0 auto}}
.card{{background:#0f172a;border:1px solid #1e293b;border-radius:16px;padding:18px 14px;margin:14px 0}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}}
.cc-box{{background:#020617;border:1px solid #1e3a5f;border-radius:12px;padding:13px}}
pre{{background:#0b1120;border:1px solid #334155;border-radius:8px;padding:10px;font-size:11.5px;white-space:pre-wrap;word-break:break-word;overflow-wrap:anywhere;color:#7dd3fc;margin:8px 0}}
.btn{{display:inline-block;padding:8px 12px;background:#10b981;color:#022c22;font-weight:800;font-size:12px;border:none;border-radius:8px;cursor:pointer;text-decoration:none}}
</style></head><body><div class="wrap">
  <div class="card" style="border-color:#10b981">
    <div style="color:#34d399;font-size:12px;font-weight:800">🤝 B2B2C FREE PRACTITIONER &amp; COMMUNITY WIDGET PARTNER GUIDE (6 COUNTRIES · 17 TRACKS)</div>
    <h1 style="font-size:21px;margin:8px 0 8px;line-height:1.35">Embed Our Free 3-Second Statutory Benefit &amp; Tax Estimator in 1 Line</h1>
    <p style="font-size:13.5px;color:#cbd5e1;margin:0">Zero development cost · Zero ads · Zero signup for your clients. Built for independent Energieberater, Japanese FP / 工務店 blogs, US Enrolled Agents &amp; bookkeepers, UK welfare advisers, Canadian tax preparers, Australian tax agents, and public libraries.</p>
  </div>
  <div class="card" style="border-color:#38bdf8;background:linear-gradient(135deg,rgba(14,165,233,.10),rgba(16,185,129,.08))">
    <div style="color:#7dd3fc;font-size:12px;font-weight:900;letter-spacing:.03em">🤝 15% REFERRAL PARTNER PROGRAM (OPTIONAL · MONTHLY SETTLEMENT)</div>
    <h2 style="font-size:17px;margin:6px 0 8px;color:#f8fafc">Serve Your Readers Free + Earn 15% Standard Referral Commission</h2>
    <p style="font-size:13px;color:#cbd5e1;margin:0 0 8px">Embedding the 3-second statutory calculator is always <strong>100% free</strong> for your readers (and official government filing is always 100% free). When a reader voluntarily unlocks our optional complete filing checklist &amp; AI photo-audit workbench ($9.90 / 9,90 € / ¥980 / £7.90 / CA$13.90 / A$14.90 one-time), verified partners earn a clean <strong>15% standard referral commission</strong> tracked automatically via 30-day first-party attribution and settled monthly.</p>
    <div style="font-size:12px;color:#93c5fd;line-height:1.6">
      ✓ <strong>How to activate:</strong> Enter your firm domain or handle below to generate your personal <code>data-partner</code> embed tag (no account required to start tracking).<br>
      ✓ <strong>Monthly payout:</strong> Email <a href="mailto:support@civicpolicydesk.xyz" style="color:#34d399">support@civicpolicydesk.xyz</a> with your <code>data-partner</code> ID to claim monthly Wise / SEPA / bank transfer settlement.
    </div>
  </div>
  <div class="card">
    <h2 style="font-size:16px;margin:0 0 8px;color:#38bdf8">1. Personalized Partner Tracking Code Generator (Optional)</h2>
    <p style="font-size:12.5px;color:#94a3b8;margin:0 0 10px">Enter your firm, practice, or blog name to auto-embed your <code>data-partner</code> attribution tag into all 6 country snippets below (leave blank for pure clean code):</p>
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px">
      <input id="partnerNameInput" type="text" placeholder="e.g. mueller-energie or tanaka-fp-blog" oninput="updatePartnerCodes()" style="flex:1 1 200px;min-width:0;max-width:100%;background:#020617;color:#f8fafc;border:1px solid #334155;border-radius:8px;padding:9px 11px;font-size:13px">
      <select id="partnerTrackSelect" onchange="updatePartnerCodes()" style="flex:0 1 220px;min-width:0;max-width:100%;background:#020617;color:#f8fafc;border:1px solid #334155;border-radius:8px;padding:9px 11px;font-size:13px">
        <option value="core">Track: Core (Main Credits / Energy)</option>
        <option value="life">Track: Life (Elterngeld / FAFSA / PIP / PPL / 育休)</option>
        <option value="admin">Track: Admin (1099 QBI / Wohngeld / 医療費控除 / UC / WFH)</option>
      </select>
    </div>
    <div class="grid">
      <div class="cc-box"><strong>🇩🇪 Deutschland (Energieberater · Heizungsbau)</strong><div style="font-size:12px;color:#94a3b8">KfW 458 (80 % / 22.400 €) · Elterngeld · Wohngeld Plus</div><pre id="codeDE">&lt;script src="https://a2a.civicpolicydesk.xyz/widget.js" data-country="DE" data-mode="b2c"&gt;&lt;/script&gt;</pre><button class="btn" type="button" onclick="cp('codeDE',this)">📋 Code kopieren</button></div>
      <div class="cc-box"><strong>🇯🇵 日本（独立系FP・工務店ブログ向け）</strong><div style="font-size:12px;color:#94a3b8">住宅補助・ふるさと納税・育休10割・医療費控除</div><pre id="codeJP">&lt;script src="https://a2a.civicpolicydesk.xyz/widget.js" data-country="JP" data-mode="b2c"&gt;&lt;/script&gt;</pre><button class="btn" type="button" onclick="cp('codeJP',this)">📋 コードをコピー</button></div>
      <div class="cc-box"><strong>🇺🇸 United States (Bookkeepers · Enrolled Agents)</strong><div style="font-size:12px;color:#94a3b8">CTC/EITC/HSA · FAFSA/AOTC · 1099 QBI Safe Harbor</div><pre id="codeUS">&lt;script src="https://a2a.civicpolicydesk.xyz/widget.js" data-country="US" data-mode="b2c"&gt;&lt;/script&gt;</pre><button class="btn" type="button" onclick="cp('codeUS',this)">📋 Copy Embed Code</button></div>
      <div class="cc-box"><strong>🇬🇧 United Kingdom (Welfare &amp; Benefits Advisers)</strong><div style="font-size:12px;color:#94a3b8">Pension Credit/BUS · DWP PIP · UC 55% Taper &amp; TFC</div><pre id="codeUK">&lt;script src="https://a2a.civicpolicydesk.xyz/widget.js" data-country="UK" data-mode="b2c"&gt;&lt;/script&gt;</pre><button class="btn" type="button" onclick="cp('codeUK',this)">📋 Copy Embed Code</button></div>
      <div class="cc-box"><strong>🇨🇦 Canada (Independent Tax Preparers)</strong><div style="font-size:12px;color:#94a3b8">CRA CCB × RRSP Double-Leverage · FHSA · T1 Medical 3%</div><pre id="codeCA">&lt;script src="https://a2a.civicpolicydesk.xyz/widget.js" data-country="CA" data-mode="b2c"&gt;&lt;/script&gt;</pre><button class="btn" type="button" onclick="cp('codeCA',this)">📋 Copy Embed Code</button></div>
      <div class="cc-box"><strong>🇦🇺 Australia (Tax Agents · Family Advisers)</strong><div style="font-size:12px;color:#94a3b8">Medicare Safety Net · 26-Wk PPL · ATO myTax WFH</div><pre id="codeAU">&lt;script src="https://a2a.civicpolicydesk.xyz/widget.js" data-country="AU" data-mode="b2c"&gt;&lt;/script&gt;</pre><button class="btn" type="button" onclick="cp('codeAU',this)">📋 Copy Embed Code</button></div>
    </div>
  </div>
  <div class="card">
    <h2 style="font-size:16px;margin:0 0 8px;color:#34d399">2. Live Widget Preview</h2>
    <script src="https://a2a.civicpolicydesk.xyz/widget.js" data-country="US" data-mode="b2c" data-ref="partner_guide_preview"></script>
    <p style="font-size:12px;color:#94a3b8;margin-top:12px">Official government filing is always 100% FREE on official portals. Partners incur zero fees and zero maintenance. <a href="index.html" style="color:#38bdf8">← Back to Global Citizen Policy Hub</a></p>
  </div>
</div>
<script>
function updatePartnerCodes(){{
  var raw=(document.getElementById('partnerNameInput')||{{}}).value||'';
  var slug=raw.trim().toLowerCase().replace(/[^a-z0-9._-]+/g,'-').replace(/^-+|-+$/g,'').slice(0,40);
  var tr=((document.getElementById('partnerTrackSelect')||{{}}).value||'core').toLowerCase();
  var tAttr=(tr==='life'||tr==='admin')?(' data-track="'+tr+'"'):'';
  var pAttr=slug?(' data-partner="'+slug+'"'):'';
  ['DE','JP','US','UK','CA','AU'].forEach(function(cc){{
    var el=document.getElementById('code'+cc);
    if(el) el.textContent='<script src="https://a2a.civicpolicydesk.xyz/widget.js" data-country="'+cc+'" data-mode="b2c"'+tAttr+pAttr+'><\\/script>';
  }});
}}
function cp(id,btn){{var t=(document.getElementById(id)||{{}}).textContent||'';if(navigator.clipboard)navigator.clipboard.writeText(t).catch(function(){{}});var o=btn.textContent;btn.textContent='✅ Copied!';setTimeout(function(){{btn.textContent=o;}},1800);}}
</script>
</body></html>"""
    (docs_dir / "embed-partner.html").write_text(partner_html, encoding="utf-8")
    if f"{pages_origin}/embed-partner.html" not in sitemap_urls:
        sitemap_urls.append(f"{pages_origin}/embed-partner.html")

    # 6. GitHub Pages sitemap.xml (preserve ALL guides/alerts/checklists + hub pages)
    for _sub in ("guides", "alerts", "checklists"):
        _sp = docs_dir / _sub
        if _sp.exists():
            for _f in sorted(_sp.glob("*")):
                if _f.suffix.lower() in (".html", ".pdf"):
                    _u = f"{pages_origin}/{_sub}/{_f.name}"
                    if _u not in sitemap_urls:
                        sitemap_urls.append(_u)
    sm_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(
        f"  <url><loc>{u}</loc><lastmod>{today_str}</lastmod></url>" for u in sorted(set(sitemap_urls))
    ) + "\n</urlset>\n"
    (docs_dir / "sitemap.xml").write_text(sm_xml, encoding="utf-8")
    (docs_dir / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {pages_origin}/sitemap.xml\n", encoding="utf-8")
    (docs_dir / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY, encoding="utf-8")
    return pages_origin, sitemap_urls


def push_indexnow(pages_origin: str, urls: list):
    host = pages_origin.replace("https://", "").split("/")[0]
    payload = json.dumps({
        "host": host,
        "key": INDEXNOW_KEY,
        "keyLocation": f"{pages_origin}/{INDEXNOW_KEY}.txt",
        "urlList": urls,
    }).encode("utf-8")
    for ep in ["https://www.bing.com/indexnow", "https://api.indexnow.org/indexnow", "https://yandex.com/indexnow"]:
        req = urllib.request.Request(ep, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                if resp.status in (200, 202):
                    return {"ok": True, "endpoint": ep, "http": resp.status, "count": len(urls)}
        except urllib.error.HTTPError as e:
            last = f"{ep}:HTTP_{e.code}"
        except Exception as e:
            last = f"{ep}:{e}"
    return {"ok": False, "error": last}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-dir", default=str(Path(__file__).resolve().parent / DEFAULT_REPO))
    ap.add_argument("--gh-user", default=DEFAULT_GH_USER)
    ap.add_argument("--gh-repo", default=DEFAULT_REPO)
    ap.add_argument("--push-indexnow", action="store_true")
    args = ap.parse_args()

    llms_txt = fetch_text(f"{MAIN_ORIGIN}/llms.txt")
    sitemap_xml = fetch_text(f"{MAIN_ORIGIN}/sitemap.xml")
    policies = parse_main_site_policies(llms_txt, sitemap_xml)
    repo_dir = Path(args.repo_dir)
    pages_origin, sitemap_urls = build_repo_assets(repo_dir, policies, args.gh_user, args.gh_repo)

    idx_res = push_indexnow(pages_origin, sitemap_urls) if args.push_indexnow else {"skipped": True}
    print(json.dumps({
        "ok": True,
        "repo_dir": str(repo_dir),
        "pages_origin": pages_origin,
        "total_policies_synced": len(policies),
        "countries": sorted(list({p["country"] for p in policies})),
        "generated_pages": len(sitemap_urls),
        "indexnow": idx_res,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
