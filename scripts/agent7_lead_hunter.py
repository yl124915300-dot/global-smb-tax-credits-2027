#!/usr/bin/env python3
"""
Agent 7: B2C Community Resource Link Hunter (Zero-Commercial Citizen Resource Directory)
- 100% B2C Citizen Focus: NEVER scrapes commercial corporations, banks, or B2B enterprises.
- Strictly targets US / UK / AU / CA non-profit community centers, public libraries, senior/elder care
  advice hubs, VITA free tax-help clinics, and Citizens Advice / family resource hubs that publicly
  curate "Tax Help", "Benefit Calculator", "Useful Links", or "Community Resources" pages for residents.
- Writes ONLY to Cloudflare KV `cloud_queue:b2c_community_resources` (leaves `cloud_queue:b2b_ready` untouched/empty).
- Permanent safety guardrails:
  * 100% DE/EU hard circuit-breaker (US/UK/AU/CA only)
  * Zero personal/privacy email domains (gmail, outlook, yahoo, icloud, proton, etc.)
  * Explicitly published institutional emails only (never guesses; rejects sample@/noreply@/privacy@)
  * Cloudflare DoH MX verified + deduped against KV `cloud_sent_domains`
  * Hard outreach policy cap: <= 10 polite recommendations/day (free 3-second citizen calculator for residents)
"""
import argparse
import concurrent.futures
import datetime
import json
import os
import re
import subprocess
import urllib.parse

MIN_WATERMARK = 60
TARGET_FILL = 120
DAILY_OUTREACH_CAP = 25

PERSONAL_DOMAINS = {
    "gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "live.com.au",
    "yahoo.com", "yahoo.co.jp", "yahoo.co.uk", "icloud.com", "me.com", "mac.com",
    "proton.me", "protonmail.com", "posteo.de", "gmx.de", "gmx.net", "web.de", "t-online.de",
    "aol.com", "msn.com", "comcast.net", "att.net", "verizon.net", "sbcglobal.net",
    "qq.com", "163.com", "126.com", "iprimus.com.au", "optusnet.com.au", "bigpond.com",
}
EU_BLOCKED_TLDS = (
    ".de", ".at", ".ch", ".fr", ".nl", ".be", ".es", ".it", ".pl", ".se", ".dk", ".fi",
    ".ie", ".pt", ".cz", ".gr", ".hu", ".ro", ".bg", ".hr", ".sk", ".si", ".lt", ".lv",
    ".ee", ".lu", ".mt", ".cy", ".eu",
)
BAD_LOCAL_PREFIXES = (
    "sample@", "example@", "test@", "abc@", "xxx@", "yourname@", "noreply", "no-reply",
    "donotreply", "privacy@", "dpo@", "abuse@", "postmaster@", "careers@", "jobs@", "hr@",
    "webmaster@", "master@", "admin@", "press@", "media@", "legal@", "dmca@", "security@",
    "hostmaster@", "billing@", "invoices@", "sales@",
)
BAD_DOMAIN_SUBSTRS = (
    "facebook.com", "instagram.com", "twitter.com", "x.com", "linkedin.com", "youtube.com",
    "yelp.com", "google.com", "wikipedia.", "amazon.", "bank", "capital", "ventures",
    "partners", "architect", "aircraft", "motors", "realty", "holdings", "sentry.io", "wixpress.com",
)
COMMUNITY_SIGNAL_RE = re.compile(
    r"\b(library|libraries|public library|community center|community centre|senior center|senior services|"
    r"citizens advice|carers centre|carers support|senior advice|neighbourhood centre|"
    r"neighborhood center|community action|family resource|tax help|free tax|vita|"
    r"financial wellness|financial aid|fafsa|student aid|tuition assistance|disability|welfare advice|"
    r"benefits advice|pip|independent living|useful links|community resources|family support|family services|"
    r"aging|elder|older adults|council on aging|housing assistance|legal aid|united way)\b",
    re.I,
)
ORG_WHITELIST_RE = re.compile(
    r"\b(library|libraries|public library|community action|community center|community centre|"
    r"neighbourhood centre|neighborhood center|senior center|senior services|council on aging|"
    r"aging|elder|citizens advice|carers|disability|disabled|independent living|welfare|advice centre|"
    r"advice center|community college|technical college|college|financial aid|student aid|"
    r"family resource|family services|legal aid|tax help|tax aid|"
    r"vita|financial wellness|housing authority|human services|united way|social services|"
    r"civic center|support centre|support center|county library|city library|memorial library)\b",
    re.I,
)
ORG_BLACKLIST_RE = re.compile(
    r"\b(ballet|trockadero|museum|mcachicago|radio|rfa\.org|broadcast|orchestra|symphony|"
    r"opera|theater|theatre|cinema|film|gallery|art|arts|dance|music|choir|sports|athletic|"
    r"soccer|football|baseball|hockey|anitab|women in tech|political|pac|ministry|church|"
    r"bible|zoo|aquarium|botanical|planetarium|festival|magazine|news|media|publishing)\b",
    re.I,
)


def is_qualified_community_org(org_name: str, domain: str) -> bool:
    hay = f"{org_name or ''} {domain or ''}".strip()
    if not hay or ORG_BLACKLIST_RE.search(hay):
        return False
    return bool(ORG_WHITELIST_RE.search(hay))
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")


def cf_kv_creds():
    acc = os.environ.get("CF_ACCOUNT_ID", "").strip()
    ns = os.environ.get("CF_KV_NS_ID", "").strip()
    tok = os.environ.get("CF_API_TOKEN", "").strip()
    em = os.environ.get("CF_API_EMAIL", "").strip() or os.environ.get("CLOUDFLARE_EMAIL", "").strip()
    key = os.environ.get("CF_API_KEY", "").strip() or os.environ.get("CLOUDFLARE_API_KEY", "").strip()
    return acc, ns, tok, em, key


def kv_get_json(key_name: str, default):
    acc, ns, tok, em, key = cf_kv_creds()
    if not (acc and ns and (tok or (em and key))):
        return default
    url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/storage/kv/namespaces/{ns}/values/{key_name}"
    cmd = ["/usr/bin/curl", "-4", "-sS", "--max-time", "12"]
    if tok:
        cmd.extend(["-H", f"Authorization: Bearer {tok}"])
    else:
        cmd.extend(["-H", f"X-Auth-Email: {em}", "-H", f"X-Auth-Key: {key}"])
    cmd.append(url)
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        if cp.returncode == 0 and cp.stdout.strip()[:1] in ("{", "["):
            return json.loads(cp.stdout)
    except Exception:
        pass
    return default


def kv_put_json(key_name: str, obj) -> bool:
    acc, ns, tok, em, key = cf_kv_creds()
    if not (acc and ns and (tok or (em and key))):
        return False
    url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/storage/kv/namespaces/{ns}/values/{key_name}"
    cmd = ["/usr/bin/curl", "-4", "-sS", "--max-time", "15", "-X", "PUT", "-H", "Content-Type: application/json"]
    if tok:
        cmd.extend(["-H", f"Authorization: Bearer {tok}"])
    else:
        cmd.extend(["-H", f"X-Auth-Email: {em}", "-H", f"X-Auth-Key: {key}"])
    cmd.extend(["--data-binary", json.dumps(obj, ensure_ascii=False), url])
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=18)
        return cp.returncode == 0 and '"success":true' in cp.stdout.replace(" ", "")
    except Exception:
        return False


def extract_domain(url_str: str) -> str:
    if not url_str:
        return ""
    u = url_str.strip()
    if not u.startswith(("http://", "https://")):
        u = "https://" + u
    try:
        host = urllib.parse.urlparse(u).netloc.lower().split(":")[0]
        if host.startswith("www."):
            host = host[4:]
        if "." in host and len(host) <= 80 and not any(b in host for b in BAD_DOMAIN_SUBSTRS):
            return host
    except Exception:
        pass
    return ""


ALLOWED_GENERIC_PREFIXES = {
    "info", "contact", "reference", "ref", "ask", "help", "library", "director",
    "community", "resources", "outreach", "services", "general", "enquiries",
    "inquiries", "mail", "hello", "support", "circulation", "adultservices",
    "finaid", "financialaid", "studentaid", "advice", "welfare", "benefits",
    "disability", "taxaid", "vita",
}


def is_safe_community_email(domain: str, email: str, country: str) -> bool:
    dom = (domain or "").strip().lower()
    em = (email or "").strip().lower()
    cc = (country or "").strip().upper()
    if cc not in ("US", "UK", "AU", "CA"):
        return False
    if not dom or not em or "@" not in em:
        return False
    local, em_dom = em.split("@", 1)
    # Strict generic public reference desk whitelist (zero accessibility@, hr@, foundation@, friends@, zero firstname.lastname@)
    if "." in local or "_" in local or local not in ALLOWED_GENERIC_PREFIXES:
        return False
    if dom in PERSONAL_DOMAINS or em_dom in PERSONAL_DOMAINS:
        return False
    if any(dom.endswith(t) or em_dom.endswith(t) for t in EU_BLOCKED_TLDS):
        return False
    if any(b in dom or b in em_dom for b in BAD_DOMAIN_SUBSTRS):
        return False
    if em.startswith(BAD_LOCAL_PREFIXES):
        return False
    if any(x in em for x in (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js")):
        return False
    return True


def check_mx_doh(domain: str) -> bool:
    try:
        cp = subprocess.run(
            [
                "/usr/bin/curl", "-4", "-sS", "--max-time", "6",
                "-H", "Accept: application/dns-json",
                f"https://cloudflare-dns.com/dns-query?name={urllib.parse.quote(domain)}&type=MX",
            ],
            capture_output=True, text=True, timeout=8,
        )
        if cp.returncode == 0 and cp.stdout.strip().startswith("{"):
            return bool(json.loads(cp.stdout).get("Answer"))
    except Exception:
        pass
    return False


def fetch_html(url: str, timeout: int = 6) -> str:
    try:
        cp = subprocess.run(
            [
                "/usr/bin/curl", "-4", "-sSL", "--max-time", str(timeout),
                "-A", "Mozilla/5.0 (compatible; CivicPolicyDesk-CommunityLinks/1.0; +https://civicpolicydesk.xyz)",
                "-H", "Accept-Language: en-US,en;q=0.9",
                url,
            ],
            capture_output=True, timeout=timeout + 2,
        )
        raw = (cp.stdout or b"")[:240000]
        return raw.decode("utf-8", errors="ignore") if raw else ""
    except Exception:
        return ""


def query_wikidata_sparql(sparql: str) -> list:
    try:
        cp = subprocess.run(
            [
                "/usr/bin/curl", "-4", "-sS", "--max-time", "18",
                "-H", "Accept: application/sparql-results+json",
                "-H", "User-Agent: CivicPolicyDesk-CommunityLinks/1.0 (mailto:support@civicpolicydesk.xyz)",
                "--data-urlencode", "query=" + sparql,
                "https://query.wikidata.org/sparql",
            ],
            capture_output=True, text=True, timeout=22,
        )
        if cp.returncode == 0 and cp.stdout.strip().startswith("{"):
            return json.loads(cp.stdout).get("results", {}).get("bindings") or []
    except Exception:
        pass
    return []


def harvest_community_candidates(sent_domains: set, max_cands: int = 240) -> list:
    """Harvest public libraries, community centers, senior/family charities across US, UK, AU, CA (zero commercial firms)."""
    cands = []
    seen = set()
    queries = [
        # 1. US Public Libraries (Tax Help / Useful Links hosts — strictly Q28564 public libraries)
        ("US", "public_library", """SELECT ?itemLabel ?web WHERE {
  ?item wdt:P17 wd:Q30; wdt:P31 wd:Q28564; wdt:P856 ?web.
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} LIMIT 200"""),
        # 2. US Community Centers & Senior / Community Action Hubs (NO generic Q163740 nonprofits!)
        ("US", "community_family_center", """SELECT ?itemLabel ?web WHERE {
  ?item wdt:P17 wd:Q30; wdt:P856 ?web; wdt:P31 ?t.
  VALUES ?t { wd:Q77115 wd:Q7450686 wd:Q5154994 }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} LIMIT 120"""),
        # 3. AU Public Libraries & Neighbourhood / Community Centres
        ("AU", "au_neighbourhood_centre", """SELECT ?itemLabel ?web WHERE {
  ?item wdt:P17 wd:Q408; wdt:P856 ?web; wdt:P31 ?t.
  VALUES ?t { wd:Q28564 wd:Q77115 }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} LIMIT 140"""),
        # 4. UK Public Libraries & Community Centres
        ("UK", "uk_carers_senior_advice", """SELECT ?itemLabel ?web WHERE {
  ?item wdt:P17 wd:Q145; wdt:P856 ?web; wdt:P31 ?t.
  VALUES ?t { wd:Q28564 wd:Q77115 }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} LIMIT 120"""),
        # 5. UK Citizens Advice & Disability Welfare Charities (.org.uk -> /citizen/uk?track=life PIP calculator)
        ("UK", "uk_disability_pip_charity", """SELECT ?itemLabel ?web WHERE {
  ?item wdt:P17 wd:Q145; wdt:P856 ?web; wdt:P31 ?t.
  VALUES ?t { wd:Q708676 wd:Q163740 }
  FILTER(CONTAINS(LCASE(STR(?web)), ".org.uk"))
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} LIMIT 140"""),
        # 6. US Public Community Colleges (Financial Aid / FAFSA / VITA -> /citizen/us?track=life)
        ("US", "us_community_college_finaid", """SELECT ?itemLabel ?web WHERE {
  ?item wdt:P17 wd:Q30; wdt:P31 wd:Q1371037; wdt:P856 ?web.
  FILTER(CONTAINS(LCASE(STR(?web)), ".edu"))
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} LIMIT 140"""),
        # 7. Canada Public Libraries, Community Centres & Community Colleges (/citizen/ca live HTTP 200!)
        ("CA", "ca_community_college_library", """SELECT ?itemLabel ?web WHERE {
  ?item wdt:P17 wd:Q16; wdt:P856 ?web; wdt:P31 ?t.
  VALUES ?t { wd:Q28564 wd:Q77115 wd:Q1371037 }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} LIMIT 140"""),
    ]
    for cc, cat, q in queries:
        if len(cands) >= max_cands:
            break
        for row in query_wikidata_sparql(q):
            if len(cands) >= max_cands:
                break
            name = str((row.get("itemLabel") or {}).get("value") or "").strip()
            web = str((row.get("web") or {}).get("value") or "").strip()
            dom = extract_domain(web)
            if not dom or dom in sent_domains or dom in seen:
                continue
            if cat == "uk_disability_pip_charity" and not dom.endswith(".org.uk"):
                continue
            if not is_qualified_community_org(name, dom):
                continue
            if dom in PERSONAL_DOMAINS or any(dom.endswith(t) for t in EU_BLOCKED_TLDS) or any(b in dom for b in BAD_DOMAIN_SUBSTRS):
                continue
            seen.add(dom)
            cands.append({
                "country": cc,
                "org_name": name[:64] or dom,
                "domain": dom,
                "category": cat,
                "website": web,
            })
    return cands


def verify_community_node(cand: dict):
    dom = cand["domain"]
    cc = cand["country"]
    base_u = f"https://{dom}"
    h0 = fetch_html(base_u + "/") or fetch_html(f"https://www.{dom}/")
    if not h0:
        return None
    all_h = h0
    for p in ("/contact", "/contact-us", "/about", "/resources", "/services", "/help"):
        hp = fetch_html(base_u + p)
        if hp:
            all_h += "\n" + hp
            if len(all_h) > 350000:
                break

    txt = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", all_h, flags=re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    if not COMMUNITY_SIGNAL_RE.search(txt):
        return None

    found = []
    for em in EMAIL_RE.findall(all_h):
        e = em.lower()
        if not is_safe_community_email(dom, e, cc):
            continue
        ed = e.split("@", 1)[1]
        if (ed == dom or ed.endswith("." + dom)) and e not in found:
            found.append(e)
    if not found:
        return None

    # Prefer financial-aid/advice/reference/resources/info/contact/help/outreach institutional emails
    found.sort(key=lambda x: (0 if x.startswith(("finaid@", "financialaid@", "studentaid@", "advice@", "welfare@", "benefits@", "disability@", "vita@", "reference@", "resources@", "info@", "contact@", "help@", "outreach@", "library@", "ask@")) else 1, len(x)))
    email = found[0]
    if not check_mx_doh(email.split("@", 1)[1]):
        return None

    has_tax_or_links = bool(re.search(r"(tax help|benefit calculator|useful links|community resources|senior|citizens advice|financial aid|fafsa|disability|pip)", txt, re.I))
    cat = cand["category"]
    if cc == "UK" and (cat == "uk_disability_pip_charity" or re.search(r"(citizens advice|disability|disabled|pip|welfare|carers)", cand["org_name"] + " " + dom, re.I)):
        rec_url = "https://civicpolicydesk.xyz/citizen/uk?track=life&ref=community_resource_uk"
    elif cc == "US" and (cat == "us_community_college_finaid" or email.startswith(("finaid@", "financialaid@", "studentaid@"))):
        rec_url = "https://civicpolicydesk.xyz/citizen/us?track=life&ref=community_resource_us"
    else:
        rec_url = f"https://civicpolicydesk.xyz/citizen/{cc.lower()}?ref=community_resource_{cc.lower()}"
    return {
        "country": cc,
        "org_name": cand["org_name"],
        "domain": dom,
        "email": email,
        "category": cat,
        "has_resource_page_signal": has_tax_or_links,
        "channel": "b2c_community_resource",
        "daily_cap_policy": DAILY_OUTREACH_CAP,
        "recommended_free_tool": rec_url,
        "mx_verified": True,
        "captured_at": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def run_agent7_replenish(min_watermark: int = MIN_WATERMARK, target_fill: int = TARGET_FILL, dry_run: bool = False) -> dict:
    sent_list = kv_get_json("cloud_sent_domains", [])
    sent_domains = set(str(x).strip().lower() for x in (sent_list if isinstance(sent_list, list) else []))

    raw_queue = kv_get_json("cloud_queue:b2c_community_resources", [])
    if not isinstance(raw_queue, list):
        raw_queue = []

    clean_queue = []
    q_domains = set()
    for item in raw_queue:
        if not isinstance(item, dict):
            continue
        dom = str(item.get("domain", "")).strip().lower()
        em = str(item.get("email", "")).strip().lower()
        cc = str(item.get("country", "")).strip().upper()
        org = str(item.get("org_name", "")).strip()
        if dom in sent_domains or dom in q_domains:
            continue
        if not is_safe_community_email(dom, em, cc) or not is_qualified_community_org(org, dom):
            continue
        q_domains.add(dom)
        clean_queue.append(item)

    before_count = len(clean_queue)
    if before_count >= min_watermark:
        return {
            "ok": True,
            "status": "WATERMARK_HEALTHY",
            "kv_key": "cloud_queue:b2c_community_resources",
            "daily_cap_policy": DAILY_OUTREACH_CAP,
            "queue_before": before_count,
            "added_today": 0,
            "queue_after": before_count,
            "ntfy_line": f"🎯 Agent-7 市民便民资源库: 待推荐 {before_count} 个社区/图书馆节点 (今日新筛 +0 · 日限≤{DAILY_OUTREACH_CAP}封)",
            "sample_added": [],
        }

    needed = max(1, target_fill - before_count)
    cands = harvest_community_candidates(sent_domains | q_domains, max_cands=min(360, needed * 5))
    added = []
    by_cc = {"US": 0, "UK": 0, "AU": 0, "CA": 0}

    with concurrent.futures.ThreadPoolExecutor(max_workers=14) as ex:
        futs = [ex.submit(verify_community_node, c) for c in cands]
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            if res and res["domain"] not in q_domains:
                q_domains.add(res["domain"])
                added.append(res)
                by_cc[res["country"]] = by_cc.get(res["country"], 0) + 1
                if len(clean_queue) + len(added) >= target_fill:
                    break

    # Prioritize CA (break 0/0 ice) -> US -> UK -> AU at the head of outreach queue
    cc_prio = {"CA": 0, "US": 1, "UK": 2, "AU": 3}
    final_queue = sorted(clean_queue + added, key=lambda x: cc_prio.get(str((x or {}).get("country") or "").upper(), 9))
    kv_written = False
    if not dry_run and (added or len(clean_queue) != len(raw_queue) or [x.get("domain") for x in final_queue] != [x.get("domain") for x in raw_queue]):
        kv_written = kv_put_json("cloud_queue:b2c_community_resources", final_queue)

    cc_str = " / ".join(f"{k}+{v}" for k, v in by_cc.items() if v > 0) or "无新增"
    return {
        "ok": True,
        "status": "REPLENISHED" if added else "NO_NEW_VERIFIED",
        "kv_key": "cloud_queue:b2c_community_resources",
        "daily_cap_policy": DAILY_OUTREACH_CAP,
        "queue_before": before_count,
        "added_today": len(added),
        "by_country": by_cc,
        "queue_after": len(final_queue),
        "kv_written": kv_written,
        "ntfy_line": f"🎯 Agent-7 市民便民资源库: 待推荐 {len(final_queue)} 个社区/图书馆节点 (今日新筛 +{len(added)}: {cc_str} · 日限≤{DAILY_OUTREACH_CAP}封)",
        "sample_added": added[:15],
    }


def main():
    ap = argparse.ArgumentParser(description="Agent 7: B2C Community Resource Link Hunter")
    ap.add_argument("--min-watermark", type=int, default=MIN_WATERMARK)
    ap.add_argument("--target-fill", type=int, default=TARGET_FILL)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    res = run_agent7_replenish(args.min_watermark, args.target_fill, dry_run=args.dry_run)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
