#!/usr/bin/env python3
"""
Engine 3 (Scaled Funnel): 60-80 Public Operating-SMB Scanner + Zero-Cost Contact & MX Enricher.
- STRICTLY EXCLUDES financial shells, SPVs, investment funds, Series LLC crowdfunding vehicles & REITs.
- STRICTLY EXCLUDES DE/EU cold-email targets (US & UK operating SMBs only).
- Scans homepage + /contact + /contact-us + /about + /privacy + /terms for public business emails
  (filtering out privacy@/dpo@/noreply@ and personal/EU domains), verifying MX via Cloudflare DoH.
- Stops early once >= target_emails (default 6) brand-new (not in SHA-256 sent_hashes.json) MX-valid emails are found.
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import urllib.parse
from pathlib import Path

MAIN_ORIGIN = "https://civicpolicydesk.xyz"

SHELL_SPV_BLACKLIST_RE = re.compile(
    r"(series of|\bfund\b|\bfunds\b|\bventures?\b|\bcapital\b|\bpartners?\b|\bl\.?p\.?\b|\bholdings?\b|"
    r"\btrust\b|\binvestments?\b|\binvestors?\b|\bacquisition\b|\bspv\b|\bfeeder\b|\boffshore\b|\bmaster\b|"
    r"\bcredit\b|\basset management\b|\bequity\b|\bwealth\b|\bportfolio\b|\bfinancial\b|\bsyndicate\b|"
    r"\breit\b|\bmortgage\b|\badvisors?\b|\bopportunit(?:y|ies)\b|\bsecurities\b|\bbancorp\b|\bco-invest\b|"
    r"\bpooled\b|\bvehicle\b|\bangel\b|\bspecial purpose\b|\bcgf20\d\d\b|\bmanagement co\b|\bcouncil\b|"
    r"\bnhs\b|\buniversity\b|\bcollege\b|\bpolice\b|\bauthority\b|\bministry\b|\bdepartment for\b|\bborough\b)",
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

PERSONAL_OR_BAD_EMAIL_DOMAINS = {
    "gmail.com", "googlemail.com", "yahoo.com", "hotmail.com", "outlook.com", "live.com", "icloud.com",
    "me.com", "aol.com", "proton.me", "protonmail.com", "tutanota.com", "tuta.io", "posteo.de", "posteo.net",
    "gmx.de", "gmx.net", "web.de", "example.com", "domain.com", "sentry.io", "wixpress.com", "w3.org",
    "schema.org", "sec.gov", "gov.uk", "contractsfinder.service.gov.uk", "cloudflare.com", "github.com",
    "wordpress.org", "wordpress.com", "squarespace.com", "shopify.com", "hubspot.com", "mailchimp.com",
    "google.com", "gstatic.com", "amazonaws.com", "azure.com",
}

BLOCKED_TLDS = (".de", ".at", ".ch", ".fr", ".it", ".es", ".nl", ".be", ".se", ".pl", ".eu", ".gov", ".edu", ".mil", ".gov.uk", ".ac.uk", ".nhs.uk")

DIRECTORY_DOMAINS_RE = re.compile(
    r"(linkedin\.com|bloomberg\.com|crunchbase\.com|sec\.gov|wikipedia\.org|facebook\.com|twitter\.com|"
    r"x\.com|instagram\.com|youtube\.com|pitchbook\.com|dnb\.com|zoominfo\.com|opencorporates\.com|"
    r"gov\.uk|companieshouse|yelp\.com|glassdoor\.com|indeed\.com|reuters\.com|yahoo\.com|marketwatch\.com|"
    r"duckduckgo\.com|google\.com|bing\.com|amazon\.com|apple\.com)",
    re.I,
)

US_WORKBENCH_URL = f"{MAIN_ORIGIN}/p/us-irs-sec179-2026/us179dec2026?ref=b2b_direct&metadata[source]=b2b_direct_us"
UK_WORKBENCH_URL = f"{MAIN_ORIGIN}/p/uk-shop-small-grant-2027/ukshop2027?ref=b2b_direct&metadata[source]=b2b_direct_uk"


def sha256_hex(val: str) -> str:
    return hashlib.sha256(val.strip().lower().encode("utf-8")).hexdigest()


def load_sent_hashes(path: Path) -> set:
    if not path or not path.exists():
        return set()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return set(data.get("email_hashes", [])) | set(data.get("domain_hashes", []))
    except Exception:
        return set()


def http_get(url: str, ua: str, timeout: int = 7) -> str:
    try:
        cp = subprocess.run(
            ["/usr/bin/curl", "-4", "-sSL", "--max-time", str(timeout), "-A", ua, url],
            capture_output=True, text=True, timeout=timeout + 2,
        )
        return cp.stdout[:220000]
    except Exception:
        return ""


def xml_tag(xml: str, tag: str) -> str:
    m = re.search(rf"<{tag}[^>]*>([^<]+)</{tag}>", xml, re.I)
    return m.group(1).strip() if m else ""


def is_operating_company_name(name: str) -> bool:
    if not name or len(name) < 3:
        return False
    if SHELL_SPV_BLACKLIST_RE.search(name):
        return False
    return True


def clean_company_for_search(name: str) -> str:
    s = re.sub(r"^(?:DFAN14A|DEFA14A|D(?:/A)?)\s*-\s*", "", name, flags=re.I)
    s = re.sub(r"\(\d{6,}\).*$", "", s)
    s = re.sub(r"/\s*[A-Z]{2}\s*/", "", s)
    s = re.sub(r"&amp;", "&", s)
    s = re.sub(r"\s+", " ", s).strip(" ,.-")
    return s


def is_valid_business_email(email: str) -> bool:
    e = email.strip().lower().strip(".,;:\"'<>()")
    if not re.match(r"^[a-z0-9._%+-]{2,64}@[a-z0-9.-]+\.[a-z]{2,12}$", e):
        return False
    local, dom = e.split("@", 1)
    if dom in PERSONAL_OR_BAD_EMAIL_DOMAINS or any(dom.endswith(t) for t in BLOCKED_TLDS):
        return False
    if any(bad in local for bad in [
        "noreply", "no-reply", "donotreply", "privacy", "dpo", "gdpr", "dataprotection",
        "abuse", "postmaster", "mailer-daemon", "webmaster", "example", "unsubscribe",
        "accessibility", "security", "vulnerability", "copyright", "dmca", "legal", "press",
    ]):
        return False
    if any(dom.endswith(ext) for ext in [".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js"]):
        return False
    return True


def verify_mx_doh(domain: str) -> bool:
    url = f"https://cloudflare-dns.com/dns-query?name={urllib.parse.quote(domain)}&type=MX"
    try:
        cp = subprocess.run(
            ["/usr/bin/curl", "-4", "-sS", "--max-time", "4", "-H", "Accept: application/dns-json", url],
            capture_output=True, text=True, timeout=6,
        )
        data = json.loads(cp.stdout)
        return bool(data.get("Status") == 0 and data.get("Answer"))
    except Exception:
        return False


def discover_company_website(company_name: str, country: str) -> str:
    clean = clean_company_for_search(company_name)
    cb_raw = http_get(
        f"https://autocomplete.clearbit.com/v1/companies/suggest?query={urllib.parse.quote(clean)}",
        "CivicPolicyDesk-Research/1.0",
        timeout=4,
    )
    try:
        arr = json.loads(cb_raw)
        if isinstance(arr, list) and arr:
            for item in arr[:3]:
                dom = str(item.get("domain") or "").strip().lower()
                if dom and not DIRECTORY_DOMAINS_RE.search(dom) and not any(dom.endswith(t) for t in BLOCKED_TLDS):
                    return f"https://{dom}"
    except Exception:
        pass

    base = re.sub(r"\b(inc|incorporated|llc|ltd|limited|corp|corporation|co|plc|group|services|consulting|systems|enterprises|therapeutics|technologies|solutions|international|global|usa|uk)\b", "", clean, flags=re.I)
    tokens = [t.lower() for t in re.findall(r"[A-Za-z0-9]+", base) if len(t) >= 2]
    if not tokens:
        return ""
    slug_full = "".join(tokens[:2])
    slug_first = tokens[0]
    tlds = [".co.uk", ".com", ".uk"] if country.upper() == "UK" else [".com", ".io", ".ai"]
    candidates = []
    for s in ([slug_full, slug_first] if slug_full != slug_first else [slug_full]):
        if len(s) < 4:
            continue
        for tld in tlds:
            candidates.append(f"{s}{tld}")
    for dom in candidates[:4]:
        if verify_mx_doh(dom):
            probe = http_get(f"https://{dom}", "Mozilla/5.0 (compatible; CivicPolicyDesk-Research/1.0)", timeout=4)
            if probe and slug_first in probe.lower():
                return f"https://{dom}"
    return ""


def enrich_contact_info(ent: dict, sent_hashes: set) -> dict:
    existing_email = str(ent.get("public_email") or "").strip().lower()
    website = str(ent.get("website") or "").strip()

    if existing_email and is_valid_business_email(existing_email):
        dom = existing_email.split("@", 1)[1]
        if sha256_hex(existing_email) not in sent_hashes and sha256_hex(dom) not in sent_hashes:
            if verify_mx_doh(dom):
                ent["public_email"] = existing_email
                ent["mx_valid"] = True
                if not website:
                    ent["website"] = f"https://{dom}"
                return ent

    if not website or DIRECTORY_DOMAINS_RE.search(website):
        website = discover_company_website(ent["entity_name"], ent["country"])
    ent["website"] = website
    ent["public_email"] = ""
    ent["contact_url"] = ""
    ent["mx_valid"] = False
    if not website:
        return ent

    try:
        host_dom = (urllib.parse.urlparse(website).hostname or "").lower().removeprefix("www.")
        if host_dom and sha256_hex(host_dom) in sent_hashes:
            return ent
    except Exception:
        host_dom = ""

    ua = "Mozilla/5.0 (compatible; CivicPolicyDesk-Research/1.0)"
    base_url = website.rstrip("/")
    pages_to_scan = [
        base_url,
        f"{base_url}/contact",
        f"{base_url}/contact-us",
        f"{base_url}/about",
        f"{base_url}/privacy",
        f"{base_url}/terms",
    ]
    found_emails = []
    contact_link = ""

    for idx, page_url in enumerate(pages_to_scan):
        body = http_get(page_url, ua, timeout=4)
        if not body:
            continue
        if idx == 0 and not contact_link:
            cm = re.search(r'href=["\']([^"\']*contact[^"\']*)["\']', body, re.I)
            if cm:
                cl = urllib.parse.urljoin(website, cm.group(1))
                if cl.startswith("http"):
                    contact_link = cl
                    if cl not in pages_to_scan:
                        pages_to_scan.insert(1, cl)
        for em in re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,12}", body):
            el = em.lower()
            if is_valid_business_email(el) and el not in found_emails:
                found_emails.append(el)
        if found_emails:
            break

    ent["contact_url"] = contact_link or f"{base_url}/contact"
    # Prefer role/business addresses (contact@, info@, hello@, office@, sales@, enquiries@)
    found_emails.sort(key=lambda e: (0 if re.match(r"^(contact|info|hello|office|sales|enquiries|inquiries|finance|hello|admin)@", e) else 1, len(e)))
    for em in found_emails[:3]:
        dom = em.split("@", 1)[1]
        if sha256_hex(em) in sent_hashes or sha256_hex(dom) in sent_hashes:
            continue
        if verify_mx_doh(dom):
            ent["public_email"] = em
            ent["mx_valid"] = True
            break
    return ent


def enrich_sec_form_d(index_url: str, ua: str) -> dict:
    if not index_url or "sec.gov/Archives/edgar/data/" not in index_url:
        return {}
    base_dir = index_url.rsplit("/", 1)[0]
    xml_url = f"{base_dir}/primary_doc.xml"
    xml = http_get(xml_url, ua, timeout=5)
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
    return {
        "industry": industry or "Operating Business",
        "location": ", ".join(x for x in [city, state] if x),
        "contact": f"{first_n} {last_n}".strip() or "Executive Officer",
        "phone": phone,
    }


def fetch_uk_ocds_smbs(target_emails: int, sent_hashes: set) -> tuple:
    """Scan up to 50 UK Contracts Finder OCDS notices, reading native contactPoint.email & identifier.uri first."""
    url = "https://www.contractsfinder.service.gov.uk/Published/Notices/OCDS/Search?size=50"
    raw = http_get(url, "CivicPolicyDesk-PublicResearch/1.0", timeout=12)
    entities = []
    seen = set()
    email_hits = 0
    scanned = 0
    try:
        data = json.loads(raw)
        for rel in (data.get("releases") or []):
            tender = rel.get("tender") or {}
            title = str(tender.get("title") or "").strip()
            for party in (rel.get("parties") or []):
                roles = party.get("roles") or []
                if "supplier" not in roles:
                    continue
                sname = clean_company_for_search(str(party.get("name") or ""))
                if not is_operating_company_name(sname) or sname.lower() in seen:
                    continue
                seen.add(sname.lower())
                scanned += 1
                addr = party.get("address") or {}
                cp = party.get("contactPoint") or {}
                ident = party.get("identifier") or {}
                details = party.get("details") or {}
                raw_url = str(cp.get("url") or details.get("url") or ident.get("uri") or "").strip()
                if raw_url and not raw_url.startswith("http"):
                    raw_url = f"https://{raw_url}"
                loc = ", ".join(x for x in [str(addr.get("locality") or "").strip(), str(addr.get("region") or "").strip(), "UK"] if x)
                ent = {
                    "country": "UK",
                    "entity_name": sname,
                    "industry": title[:70] if title else "UK SME Supplier",
                    "location": loc or "United Kingdom",
                    "contact": str(cp.get("name") or "Commercial Director").strip(),
                    "phone": str(cp.get("telephone") or "").strip(),
                    "website": raw_url,
                    "public_email": str(cp.get("email") or "").strip().lower(),
                    "source": "UK Contracts Finder OCDS (SME Supplier)",
                    "source_url": f"https://www.contractsfinder.service.gov.uk/Notice/{rel.get('id', '')}",
                }
                ent = enrich_contact_info(ent, sent_hashes)
                entities.append(ent)
                if ent.get("mx_valid") and ent.get("public_email"):
                    email_hits += 1
                if email_hits >= target_emails or scanned >= 28:
                    return entities, scanned, email_hits
    except Exception:
        pass
    return entities, scanned, email_hits


def fetch_us_sec_smbs(target_emails: int, sent_hashes: set) -> tuple:
    """Scan up to 40 US SEC EDGAR Form D operating companies until target_emails MX-valid emails are reached."""
    ua = "CivicPolicyDesk-PublicResearch/1.0 (support@civicpolicydesk.xyz)"
    url = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type=D&count=100&output=atom"
    atom = http_get(url, ua, timeout=12)
    entities = []
    seen = set()
    email_hits = 0
    scanned = 0
    for blk in re.findall(r"<entry>([\s\S]*?)</entry>", atom, re.I):
        tm = re.search(r"<title[^>]*>([^<]+)</title>", blk, re.I)
        lm = re.search(r'<link[^>]+href="([^"]+)"', blk, re.I)
        if not tm:
            continue
        raw_t = tm.group(1).strip()
        m = re.match(r"^D(?:/A)?\s*-\s*(.+?)\s*\((\d+)\)", raw_t)
        name = clean_company_for_search(m.group(1).strip() if m else raw_t)
        if not is_operating_company_name(name) or name.lower() in seen:
            continue
        seen.add(name.lower())
        scanned += 1
        idx_url = lm.group(1).strip() if lm else ""
        meta = enrich_sec_form_d(idx_url, ua)
        if meta.get("rejected_industry"):
            continue
        ent = {
            "country": "US",
            "entity_name": name,
            "industry": meta.get("industry") or "Operating SMB",
            "location": meta.get("location") or "United States",
            "contact": meta.get("contact") or "Operations / Finance Lead",
            "phone": meta.get("phone") or "",
            "website": "",
            "public_email": "",
            "source": "US SEC EDGAR Form D (Operating Entity)",
            "source_url": idx_url,
        }
        ent = enrich_contact_info(ent, sent_hashes)
        entities.append(ent)
        if ent.get("mx_valid") and ent.get("public_email"):
            email_hits += 1
        if email_hits >= target_emails or scanned >= 36:
            break
    return entities, scanned, email_hits


def build_matched_record(ent: dict) -> dict:
    cc = ent["country"].upper()
    if cc == "UK":
        policy = "UK 2027 £10,000 Shop Small & SME Grant Self-Drafting Workbench (£29)"
        target_url = UK_WORKBENCH_URL
        deadline_note = "21 Feb 2027"
    else:
        policy = "US 2026 IRS Section 179 ($2.56M Cap) & 100% Bonus Depreciation Audit Kit ($39)"
        target_url = US_WORKBENCH_URL
        deadline_note = "Dec 31, 2026"

    subj = f"2026-2027 Filing Checklist for {ent['entity_name']} ({deadline_note} Cutoff)"
    draft = (
        f"Hello {ent.get('contact') or ent['entity_name']} Team,\n\n"
        f"Ahead of the {deadline_note} statutory window, we prepared a 3-second self-check estimator & printable "
        f"filing workbench for {policy}, tailored for operating businesses in {ent['industry']} ({ent.get('location')}):\n"
        f"{target_url}\n\n"
        f"It includes an instant eligibility check, Form/compliance pitfall checklist, and printable PDF toolkit (one-time access, no subscription).\n\n"
        f"---\n"
        f"Disclaimer: CivicPolicyDesk (https://civicpolicydesk.xyz) is an independent third-party policy self-check & documentation tool — "
        f"not a government agency, law firm, or CPA. All official filings must be submitted directly to the relevant government portal.\n"
        f"To opt out of any future policy notices, simply reply STOP."
    )
    return {**ent, "matched_policy": policy, "target_url": target_url, "email_subject": subj, "compliant_draft": draft}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-dir", default=str(Path(__file__).resolve().parent / "output"))
    ap.add_argument("--hashes-file", default=str(Path(__file__).resolve().parent / "global-smb-tax-credits-2027" / "scripts" / "sent_hashes.json"))
    ap.add_argument("--target-emails", type=int, default=6)
    args = ap.parse_args()

    sent_hashes = load_sent_hashes(Path(args.hashes_file))
    uk_ents, uk_scanned, uk_emails = fetch_uk_ocds_smbs(target_emails=max(3, args.target_emails // 2), sent_hashes=sent_hashes)
    rem = max(3, args.target_emails - uk_emails)
    us_ents, us_scanned, us_emails = fetch_us_sec_smbs(target_emails=rem, sent_hashes=sent_hashes)

    all_ents = uk_ents + us_ents
    all_ents.sort(key=lambda x: (0 if (x.get("mx_valid") and x.get("public_email")) else 1, 0 if x.get("website") else 1))
    matched = [build_matched_record(e) for e in all_ents]

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

    emails_found = sum(1 for m in matched if m.get("mx_valid") and m.get("public_email"))
    websites_found = sum(1 for m in matched if m.get("website"))

    payload = {
        "updated_at": now_iso,
        "privacy_notice": "PRIVATE_INTERNAL_ONLY — NEVER COMMIT TO PUBLIC REPO",
        "spv_shell_filter": "ACTIVE",
        "total_scanned": uk_scanned + us_scanned,
        "total_matched": len(matched),
        "emails_enriched": emails_found,
        "websites_enriched": websites_found,
        "sources": {"US_SEC_SCANNED": us_scanned, "US_EMAILS": us_emails, "UK_OCDS_SCANNED": uk_scanned, "UK_EMAILS": uk_emails},
        "matches": matched,
    }
    (out_dir / "b2b_matched_leads.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    md_drafts = [f"# Private 1-to-1 B2B Operating SMB Policy Drafts ({now_iso})\n"]
    for idx, m in enumerate(matched[:15], 1):
        md_drafts.append(
            f"## {idx}. [{m['country']}] {m['entity_name']} — {m['industry']} ({m['location']})\n"
            f"- Public Email: `{m.get('public_email') or 'N/A'}` (MX Valid: `{m.get('mx_valid')}`)\n"
            f"- Website: {m.get('website') or 'N/A'} | Contact Page: {m.get('contact_url') or 'N/A'}\n"
            f"- Target Workbench: {m['target_url']}\n\n```text\nSubject: {m['email_subject']}\n\n{m['compliant_draft']}\n```\n"
        )
    (out_dir / "b2b_outreach_drafts.md").write_text("\n".join(md_drafts), encoding="utf-8")

    print(json.dumps({
        "ok": True,
        "total_scanned": uk_scanned + us_scanned,
        "total_matched": len(matched),
        "emails_enriched": emails_found,
        "websites_enriched": websites_found,
        "sources": payload["sources"],
        "ready_email_targets": [
            {"country": m["country"], "entity": m["entity_name"], "email": m["public_email"], "website": m["website"]}
            for m in matched if m.get("mx_valid") and m.get("public_email")
        ],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
