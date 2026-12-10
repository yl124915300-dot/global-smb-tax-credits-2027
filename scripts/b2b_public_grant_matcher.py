#!/usr/bin/env python3
"""
Engine 3: 100% Legal Public Operating-SMB Filing Crawler -> High-ARPU Grant & Tax Credit Matcher.
- STRICTLY EXCLUDES financial shells, SPVs, investment funds, Series LLC crowdfunding vehicles & REITs.
- Targets real operating businesses (Technology, Healthcare, Manufacturing, Construction, Energy, Retail, Services).
- Extracts real industry, city/state, and public contact/website from SEC Form D XML & UK OCDS JSON.
- Writes leads ONLY to private output directory (NEVER inside public GitHub Pages docs/).
"""

import argparse
import datetime
import json
import os
import re
import subprocess
import urllib.request
from pathlib import Path

MAIN_ORIGIN = "https://civicpolicydesk.xyz"

# Strict Financial / SPV / Investment Shell Blacklist
SHELL_SPV_BLACKLIST_RE = re.compile(
    r"(series of|\bfund\b|\bfunds\b|\bventures?\b|\bcapital\b|\bpartners?\b|\bl\.?p\.?\b|\bholdings?\b|"
    r"\btrust\b|\binvestments?\b|\binvestors?\b|\bacquisition\b|\bspv\b|\bfeeder\b|\boffshore\b|\bmaster\b|"
    r"\bcredit\b|\basset management\b|\bequity\b|\bwealth\b|\bportfolio\b|\bfinancial\b|\bsyndicate\b|"
    r"\breit\b|\bmortgage\b|\badvisors?\b|\bopportunit(?:y|ies)\b|\bsecurities\b|\bbancorp\b|\bco-invest\b|"
    r"\bfeeder\b|\bpooled\b|\bvehicle\b|\bangel\b|\bspecial purpose\b|\bcgf20\d\d\b)",
    re.I,
)

EXCLUDED_SEC_INDUSTRIES = {
    "pooled investment fund",
    "banking and financial services",
    "commercial banking",
    "investing",
    "other banking and financial services",
    "real estate",
    "residential",
    "reits and finance",
}

US_WORKBENCH_URL = f"{MAIN_ORIGIN}/p/us-irs-sec179-2026/us179dec2026?metadata[source]=b2b_public_match_us"
UK_WORKBENCH_URL = f"{MAIN_ORIGIN}/p/uk-shop-small-grant-2027/ukshop2027?metadata[source]=b2b_public_match_uk"


def http_get(url: str, ua: str, timeout: int = 10) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "application/json, application/atom+xml, application/xml, text/xml, */*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", "replace")
    except Exception:
        cp = subprocess.run(["/usr/bin/curl", "-4", "-sSL", "--max-time", str(timeout), "-A", ua, url], capture_output=True, text=True)
        return cp.stdout


def xml_tag(xml: str, tag: str) -> str:
    m = re.search(rf"<{tag}[^>]*>([^<]+)</{tag}>", xml, re.I)
    return m.group(1).strip() if m else ""


def is_operating_company_name(name: str) -> bool:
    if not name or len(name) < 3:
        return False
    if SHELL_SPV_BLACKLIST_RE.search(name):
        return False
    return True


def enrich_sec_form_d(index_url: str, ua: str) -> dict:
    """Fetch SEC Form D filing index -> primary_doc.xml to extract real operating industry, location & contact."""
    if not index_url or "sec.gov/Archives/edgar/data/" not in index_url:
        return {}
    base_dir = index_url.rsplit("/", 1)[0]
    xml_url = f"{base_dir}/primary_doc.xml"
    xml = http_get(xml_url, ua, timeout=6)
    if "<edgarSubmission" not in xml and "<offeringData" not in xml:
        return {}
    industry = xml_tag(xml, "industryGroupType")
    if industry and industry.lower() in EXCLUDED_SEC_INDUSTRIES:
        return {"rejected_industry": industry}
    city = xml_tag(xml, "city")
    state = xml_tag(xml, "stateOrCountryDescription") or xml_tag(xml, "stateOrCountry")
    phone = xml_tag(xml, "issuerPhoneNumber")
    first_n = xml_tag(xml, "firstName")
    last_n = xml_tag(xml, "lastName")
    contact = f"{first_n} {last_n}".strip()
    return {
        "industry": industry or "Operating Business",
        "location": ", ".join(x for x in [city, state] if x),
        "contact": contact or "Executive Officer",
        "phone": phone,
        "filing_xml": xml_url,
    }


def fetch_us_operating_smbs(limit: int = 8) -> list:
    ua = "CivicPolicyDesk-PublicResearch/1.0 (support@civicpolicydesk.xyz)"
    url = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type=D&count=100&output=atom"
    atom = http_get(url, ua, timeout=12)
    entities = []
    seen = set()
    probed = 0
    for blk in re.findall(r"<entry>([\s\S]*?)</entry>", atom, re.I):
        tm = re.search(r"<title[^>]*>([^<]+)</title>", blk, re.I)
        lm = re.search(r'<link[^>]+href="([^"]+)"', blk, re.I)
        if not tm:
            continue
        raw_t = tm.group(1).strip()
        m = re.match(r"^D(?:/A)?\s*-\s*(.+?)\s*\((\d+)\)", raw_t)
        name = m.group(1).strip() if m else raw_t
        if not is_operating_company_name(name) or name.lower() in seen:
            continue
        seen.add(name.lower())
        idx_url = lm.group(1).strip() if lm else ""
        if probed >= 14:
            break
        probed += 1
        meta = enrich_sec_form_d(idx_url, ua)
        if meta.get("rejected_industry"):
            continue
        entities.append({
            "country": "US",
            "entity_name": name,
            "industry": meta.get("industry") or "Operating SMB",
            "location": meta.get("location") or "United States",
            "contact": meta.get("contact") or "Operations / Finance Lead",
            "phone": meta.get("phone") or "",
            "website": "",
            "source": "US SEC EDGAR Form D (Operating Entity)",
            "source_url": idx_url,
        })
        if len(entities) >= limit:
            break
    return entities


def fetch_uk_operating_smbs(limit: int = 8) -> list:
    url = "https://www.contractsfinder.service.gov.uk/Published/Notices/OCDS/Search?size=30"
    raw = http_get(url, "CivicPolicyDesk-PublicResearch/1.0", timeout=12)
    entities = []
    seen = set()
    try:
        data = json.loads(raw)
        for rel in (data.get("releases") or []):
            tender = rel.get("tender") or {}
            title = str(tender.get("title") or "").strip()
            for party in (rel.get("parties") or []):
                roles = party.get("roles") or []
                if "supplier" not in roles:
                    continue
                sname = str(party.get("name") or "").strip()
                if not is_operating_company_name(sname) or sname.lower() in seen:
                    continue
                seen.add(sname.lower())
                addr = party.get("address") or {}
                cp = party.get("contactPoint") or {}
                loc = ", ".join(x for x in [str(addr.get("locality") or "").strip(), str(addr.get("region") or "").strip(), "UK"] if x)
                entities.append({
                    "country": "UK",
                    "entity_name": sname,
                    "industry": title[:70] if title else "UK SME Supplier",
                    "location": loc or "United Kingdom",
                    "contact": str(cp.get("name") or cp.get("email") or "Commercial Director").strip(),
                    "phone": str(cp.get("telephone") or "").strip(),
                    "website": str(cp.get("url") or "").strip(),
                    "source": "UK Contracts Finder OCDS (SME Supplier)",
                    "source_url": f"https://www.contractsfinder.service.gov.uk/Notice/{rel.get('id', '')}",
                })
                if len(entities) >= limit:
                    return entities
    except Exception:
        pass
    return entities


def build_matched_record(ent: dict) -> dict:
    cc = ent["country"].upper()
    if cc == "UK":
        policy = "UK 2027 £10,000 Shop Small & SME Grant Self-Drafting Workbench (£29)"
        target_url = UK_WORKBENCH_URL
    else:
        policy = "US 2026 IRS Section 179 ($2.56M Cap) & 100% Bonus Depreciation Audit Kit ($39)"
        target_url = US_WORKBENCH_URL

    draft = (
        f"Subject: 2026-2027 Policy Filing Checklist for {ent['entity_name']}: {policy}\n\n"
        f"Hello {ent.get('contact') or ent['entity_name']} Team ({ent.get('location')}),\n\n"
        f"Based on your public operating business profile in {ent['industry']} ({ent['source']}), "
        f"we compiled an instant self-check eligibility & printable filing workbench for {policy}:\n"
        f"-> {target_url}\n\n"
        f"Disclaimer: CivicPolicyDesk is an independent third-party policy self-check & documentation tool — "
        f"not a government agency, law firm, or CPA. Reply STOP to opt out."
    )
    return {
        **ent,
        "matched_policy": policy,
        "target_url": target_url,
        "compliant_draft": draft,
    }


def notify_ntfy(topic_url: str, matches: list) -> tuple:
    clean_url = str(topic_url or "").strip().strip('"').strip("'")
    if not clean_url or not clean_url.startswith("http"):
        return 0, "missing_or_invalid_topic_url"
    if not matches:
        return 0, "no_matches"
    lines = [
        f"🎯【GitHub 外部引擎 · B2B 实体企业补贴匹配日报】共筛出 {len(matches)} 家真实经营实体（已剔除SPV/基金空壳）:",
    ]
    for idx, m in enumerate(matches[:5], 1):
        lines.append(f"{idx}. [{m['country']}] {m['entity_name']} | 行业: {m['industry'][:26]} | 地区: {m['location'][:22]}")
        lines.append(f"   → 匹配: {m['matched_policy'][:54]}")
    body_bytes = "\n".join(lines).encode("utf-8")
    last_err = ""
    for attempt in range(2):
        req = urllib.request.Request(
            clean_url,
            data=body_bytes,
            headers={"Title": f"GitHub B2B SMB Matches Top 5 ({len(matches)} Total)", "Priority": "default", "Tags": "dart,briefcase"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                return resp.status, ""
        except Exception as e:
            last_err = str(e)[:120]
    return 0, last_err


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-dir", default=str(Path(__file__).resolve().parent / "output"))
    ap.add_argument("--notify-ntfy", action="store_true")
    args = ap.parse_args()

    us_ents = fetch_us_operating_smbs(limit=6)
    uk_ents = fetch_uk_operating_smbs(limit=6)
    matched = [build_matched_record(e) for e in (us_ents + uk_ents)]

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

    payload = {
        "updated_at": now_iso,
        "privacy_notice": "PRIVATE_INTERNAL_ONLY — NEVER COMMIT TO PUBLIC REPO",
        "spv_shell_filter": "ACTIVE",
        "total_matched": len(matched),
        "sources": {"US_SEC_OPERATING_SMBS": len(us_ents), "UK_OCDS_SME_SUPPLIERS": len(uk_ents)},
        "matches": [{k: v for k, v in m.items() if k != "compliant_draft"} for m in matched],
    }
    (out_dir / "b2b_matched_leads.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    md_drafts = [f"# Private 1-to-1 B2B Operating SMB Policy Drafts ({now_iso})\n"]
    for idx, m in enumerate(matched[:10], 1):
        md_drafts.append(
            f"## {idx}. [{m['country']}] {m['entity_name']} — {m['industry']} ({m['location']})\n"
            f"- Contact: {m['contact']} {m['phone']} {m['website']}\n"
            f"- Source: {m['source']}\n"
            f"- Target Workbench: {m['target_url']}\n\n```text\n{m['compliant_draft']}\n```\n"
        )
    (out_dir / "b2b_outreach_drafts.md").write_text("\n".join(md_drafts), encoding="utf-8")

    ntfy_status, ntfy_err = (0, "")
    if args.notify_ntfy:
        ntfy_status, ntfy_err = notify_ntfy(os.environ.get("NTFY_TOPIC_URL", ""), matched)

    print(json.dumps({
        "ok": True,
        "private_output_dir": str(out_dir),
        "total_matched": len(matched),
        "sources": payload["sources"],
        "sample_matches": [
            {
                "country": m["country"],
                "entity": m["entity_name"],
                "industry": m["industry"],
                "location": m["location"],
                "contact": m["contact"],
                "policy": m["matched_policy"],
            }
            for m in matched[:6]
        ],
        "ntfy_status": ntfy_status,
        "ntfy_error": ntfy_err,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
