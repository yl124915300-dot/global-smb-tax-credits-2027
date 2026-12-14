#!/usr/bin/env python3
"""
Agent 7: Sovereign Lead Replenisher (Autonomous Public Directory Hunter & 4-Gate Purity Filter)
- Checks Cloudflare KV `cloud_queue:b2b_ready` valid inventory watermark.
- If valid queue < MIN_WATERMARK (60), automatically harvests fresh high-purity leads from
  zero-auth public directories (OpenStreetMap Overpass API + corporate website crawl):
    1) US Multiplier Channel: HVAC / Heat Pump / Solar Installers, Commercial Roofing, Local Bookkeepers
       -> Dec 31 IRS Section 179 & Form 5695 + Free 1-line widget.js partner calculator
    2) Tokyo 23-Ward Physical SMEs: 工務店 / 精密加工 / 印刷 / 看板 / 電気工事
       -> Strict 4-Gate Purity Filter (東京都 HQ, non-listed/<=1億円/non-SaaS, respects 営業メールお断り,
          explicitly published corporate email only, zero sample@ placeholders, DoH MX verified)
- Permanent hard guardrails: 100% DE/EU circuit-breaker, zero personal/privacy email domains,
  deduped against KV `cloud_sent_domains`, never touches `monday_jp_de["de"]`.
"""
import argparse
import concurrent.futures
import datetime
import json
import os
import re
import ssl
import subprocess
import time
import urllib.parse
import urllib.request

MIN_WATERMARK = 60
TARGET_FILL = 75

PERSONAL_DOMAINS = {
    "gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "live.com.au",
    "yahoo.com", "yahoo.co.jp", "yahoo.co.uk", "icloud.com", "me.com", "mac.com",
    "proton.me", "protonmail.com", "posteo.de", "gmx.de", "gmx.net", "web.de", "t-online.de",
    "aol.com", "msn.com", "comcast.net", "att.net", "verizon.net", "sbcglobal.net",
    "qq.com", "163.com", "126.com", "iprimus.com.au", "optusnet.com.au", "bigpond.com",
    "nifty.com", "ocn.ne.jp", "so-net.ne.jp", "ezweb.ne.jp", "docomo.ne.jp", "softbank.ne.jp",
}
EU_BLOCKED_TLDS = (
    ".de", ".at", ".ch", ".fr", ".nl", ".be", ".es", ".it", ".pl", ".se", ".dk", ".fi",
    ".ie", ".pt", ".cz", ".gr", ".hu", ".ro", ".bg", ".hr", ".sk", ".si", ".lt", ".lv",
    ".ee", ".lu", ".mt", ".cy", ".eu",
)
JP_HARD_BLACKLIST = {
    "xtox.co.jp", "yubun.co.jp", "compalyze.co.jp", "kyodoprinting.co.jp",
    "toppan.co.jp", "dnp.co.jp", "hitachi.co.jp", "panasonic.co.jp", "toshiba.co.jp",
}
BAD_LOCAL_PREFIXES = (
    "sample@", "example@", "test@", "abc@", "xxx@", "yourname@", "taro@", "yamada@",
    "noreply", "no-reply", "donotreply", "privacy@", "dpo@", "abuse@", "postmaster@",
    "recruit@", "saiyo@", "careers@", "jobs@", "hr@", "webmaster@", "master@", "admin@",
    "press@", "media@", "legal@", "dmca@", "security@", "hostmaster@",
)
BAD_DOMAIN_SUBSTRS = (
    "facebook.com", "instagram.com", "twitter.com", "x.com", "linkedin.com", "youtube.com",
    "yelp.com", "google.com", "wixsite.com", "wordpress.com", "blogspot.com", "squarespace.com",
    "amazon.", "rakuten.", "yahoo.", "tabelog.", "hotpepper.", "wikipedia.", ".gov", ".edu",
    "homedepot.com", "lowes.com", "walmart.com", "target.com", "costco.com", "hrblock.com",
    "intuit.com", "turbotax.", "jacksonhewitt.com", "libertytax.com", "sentry.io", "wixpress.com",
)

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
NO_SOLICIT_RE = re.compile(
    r"(営業メールお断り|営業はお断り|売り込み禁止|営業目的[^\n。]{0,12}お断り|"
    r"営業[^\n。]{0,12}ご遠慮|セールス[^\n。]{0,12}お断り|勧誘[^\n。]{0,12}お断り|営業メール[^\n。]{0,12}禁止)"
)
JP_LISTED_RE = re.compile(
    r"(東証プライム|東証スタンダード|東証グロース|東京証券取引所|証券コード|上場企業|一部上場|SaaS|AIプラットフォーム)"
)
JP_OTHER_HQ_RE = re.compile(
    r"(本社|本店)[^\n。]{0,40}(大阪府|大阪市|愛知県|名古屋市|福岡県|福岡市|神奈川県|横浜市|川崎市|"
    r"埼玉県|千葉県|兵庫県|神戸市|京都府|京都市|北海道|札幌市|静岡県|広島県|宮城県)"
)
JP_TOKYO_HQ_RE = re.compile(r"(本社|本店|所在地|住所|〒1[0-9]{2}-[0-9]{4})[^\n。]{0,50}(東京都\s*([^\s、,。<「(]{2,6}[区市町村]))")
JP_TOKYO_ANY_RE = re.compile(r"東京都\s*([^\s、,。<「(]{2,6}[区市町村])")
JP_CAP_OVER_100M_RE = re.compile(r"資本金[^\n。]{0,20}([2-9]|[1-9][0-9]+)\s*億円")

SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

# Diverse US metro bounding boxes for HVAC, solar, roofing, plumbing/electrical, bookkeepers
US_OVERPASS_BOXES = [
    ("TX-DFW", "32.55,-97.45,33.15,-96.45"),
    ("TX-HOU", "29.55,-95.75,30.10,-95.05"),
    ("TX-AUS", "30.10,-98.00,30.50,-97.55"),
    ("CA-LA", "33.75,-118.55,34.25,-117.75"),
    ("CA-BAY", "37.25,-122.45,37.88,-121.75"),
    ("CA-SD", "32.65,-117.30,33.05,-116.95"),
    ("FL-MIA", "25.65,-80.45,26.35,-80.05"),
    ("FL-TPA", "27.80,-82.75,28.15,-82.25"),
    ("IL-CHI", "41.65,-88.15,42.15,-87.55"),
    ("AZ-PHX", "33.25,-112.35,33.75,-111.75"),
    ("GA-ATL", "33.55,-84.65,34.10,-84.05"),
    ("NC-CLT", "35.05,-81.05,35.45,-80.60"),
    ("CO-DEN", "39.55,-105.20,39.95,-104.70"),
    ("WA-SEA", "47.40,-122.45,47.85,-122.05"),
    ("OH-COL", "39.80,-83.20,40.20,-82.75"),
    ("NY-NJ", "40.55,-74.35,40.95,-73.70"),
    ("PA-PHL", "39.85,-75.40,40.15,-74.95"),
    ("MA-BOS", "42.20,-71.30,42.50,-70.90"),
]

TOKYO_23_BOX = "35.53,139.56,35.82,139.92"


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


def is_safe_domain_and_email(domain: str, email: str, locale: str) -> bool:
    dom = (domain or "").strip().lower()
    em = (email or "").strip().lower()
    loc = (locale or "").strip().lower()
    if not dom or not em or "@" not in em:
        return False
    if loc.startswith(("de", "fr", "nl", "es", "it")):
        return False
    em_dom = em.split("@", 1)[1]
    if dom in PERSONAL_DOMAINS or em_dom in PERSONAL_DOMAINS:
        return False
    if any(dom.endswith(t) or em_dom.endswith(t) for t in EU_BLOCKED_TLDS):
        return False
    if dom in JP_HARD_BLACKLIST or em_dom in JP_HARD_BLACKLIST:
        return False
    if any(b in dom or b in em_dom for b in BAD_DOMAIN_SUBSTRS):
        return False
    if em.startswith(BAD_LOCAL_PREFIXES):
        return False
    if any(x in em for x in (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js")):
        return False
    return True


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
            data = json.loads(cp.stdout)
            return bool(data.get("Answer"))
    except Exception:
        pass
    return False


def fetch_html(url: str, timeout: int = 6) -> str:
    try:
        cp = subprocess.run(
            [
                "/usr/bin/curl", "-4", "-sSL", "--max-time", str(timeout),
                "-A", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/121.0.0.0 Safari/537.36",
                "-H", "Accept-Language: en-US,en;q=0.9,ja;q=0.8",
                url,
            ],
            capture_output=True, timeout=timeout + 2,
        )
        raw = (cp.stdout or b"")[:250000]
        if not raw:
            return ""
        for enc in ("utf-8", "cp932", "shift_jis", "euc-jp"):
            try:
                return raw.decode(enc)
            except Exception:
                continue
        return raw.decode("utf-8", errors="ignore")
    except Exception:
        return ""


def query_wikidata_sparql(sparql: str) -> list:
    try:
        cp = subprocess.run(
            [
                "/usr/bin/curl", "-4", "-sS", "--max-time", "18",
                "-H", "Accept: application/sparql-results+json",
                "-H", "User-Agent: CivicPolicyDesk-Agent7/1.0 (mailto:support@civicpolicydesk.xyz)",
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


def harvest_wikidata_us(sent_domains: set, max_cands: int = 320) -> list:
    """Datacenter-proof zero-auth Wikidata SPARQL query for non-listed US construction/HVAC/solar/engineering/accounting companies."""
    cands = []
    seen = set()
    # Non-listed US companies (P17=Q30, no stock exchange P414) in construction, solar, HVAC, roofing, architecture, accounting, manufacturing
    queries = [
        """SELECT ?itemLabel ?web WHERE {
  ?item wdt:P17 wd:Q30; wdt:P856 ?web; wdt:P452 ?ind.
  VALUES ?ind { wd:Q385378 wd:Q192042 wd:Q1798773 wd:Q12271 wd:Q43015 wd:Q187939 wd:Q178706 }
  FILTER NOT EXISTS { ?item wdt:P414 ?exch. }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} LIMIT 250""",
        """SELECT ?itemLabel ?web WHERE {
  ?item wdt:P17 wd:Q30; wdt:P856 ?web; wdt:P31 wd:Q4830453; wdt:P452 ?ind.
  VALUES ?ind { wd:Q11661 wd:Q11023 wd:Q190117 wd:Q131569 wd:Q2151621 }
  FILTER NOT EXISTS { ?item wdt:P414 ?exch. }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} LIMIT 250""",
    ]
    for q in queries:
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
            if dom in PERSONAL_DOMAINS or any(dom.endswith(t) for t in EU_BLOCKED_TLDS) or any(b in dom for b in BAD_DOMAIN_SUBSTRS):
                continue
            seen.add(dom)
            cands.append({
                "locale": "en-US",
                "company": name[:60] or dom,
                "domain": dom,
                "osm_email": "",
                "region": "US",
                "category": "us_smb_multiplier",
                "website": web,
            })
    return cands


def harvest_wikidata_tokyo(sent_domains: set, max_cands: int = 220) -> list:
    """Datacenter-proof zero-auth Wikidata SPARQL query for non-listed Tokyo HQ companies (then verified by 4-Gate Tokyo SME filter)."""
    cands = []
    seen = set()
    q = """SELECT ?itemLabel ?web WHERE {
  ?item wdt:P17 wd:Q17; wdt:P856 ?web; wdt:P159 ?hq; wdt:P31/wdt:P279* wd:Q4830453.
  ?hq wdt:P131* wd:Q1490.
  FILTER NOT EXISTS { ?item wdt:P414 ?exch. }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "ja,en". }
} LIMIT 260"""
    for row in query_wikidata_sparql(q):
        if len(cands) >= max_cands:
            break
        name = str((row.get("itemLabel") or {}).get("value") or "").strip()
        web = str((row.get("web") or {}).get("value") or "").strip()
        dom = extract_domain(web)
        if not dom or dom in sent_domains or dom in seen or dom in JP_HARD_BLACKLIST:
            continue
        if not (dom.endswith(".jp") or dom.endswith(".com") or dom.endswith(".net")):
            continue
        if dom in PERSONAL_DOMAINS or any(dom.endswith(t) for t in EU_BLOCKED_TLDS) or any(b in dom for b in BAD_DOMAIN_SUBSTRS):
            continue
        seen.add(dom)
        cands.append({
            "locale": "ja-JP",
            "company": name[:60] or dom,
            "domain": dom,
            "osm_email": "",
            "region": "東京都",
            "category": "tokyo_sme",
            "website": web,
        })
    return cands


def query_overpass(ql: str) -> list:
    for ep in OVERPASS_ENDPOINTS:
        try:
            cp = subprocess.run(
                [
                    "/usr/bin/curl", "-4", "-sS", "--max-time", "16",
                    "-H", "User-Agent: CivicPolicyDesk-Agent7/1.0 (+https://civicpolicydesk.xyz)",
                    "--data-urlencode", "data=" + ql,
                    ep,
                ],
                capture_output=True, text=True, timeout=20,
            )
            if cp.returncode == 0 and cp.stdout.strip().startswith("{"):
                obj = json.loads(cp.stdout)
                elems = obj.get("elements") or []
                if elems:
                    return elems
        except Exception:
            continue
    return []


def harvest_uk_ocds_candidates(sent_domains: set, max_cands: int = 80) -> list:
    """Datacenter-proof zero-auth UK Contracts Finder OCDS API (native contactPoint.email, never IP-banned on GitHub Actions)."""
    cands = []
    seen = set()
    for page in (1, 2):
        if len(cands) >= max_cands:
            break
        url = f"https://www.contractsfinder.service.gov.uk/Published/Notices/OCDS/Search?size=50&page={page}&stages=award"
        try:
            cp = subprocess.run(["/usr/bin/curl", "-4", "-sSL", "--max-time", "15", url], capture_output=True, text=True, timeout=18)
            if cp.returncode != 0 or not cp.stdout.strip().startswith("{"):
                continue
            releases = (json.loads(cp.stdout).get("releases") or [])
            for rel in releases:
                for party in (rel.get("parties") or []):
                    roles = [str(r).lower() for r in (party.get("roles") or [])]
                    if "supplier" not in roles and "tenderer" not in roles:
                        continue
                    cp_obj = party.get("contactPoint") or {}
                    em = str(cp_obj.get("email") or "").strip().lower()
                    web = str(cp_obj.get("url") or (party.get("identifier") or {}).get("uri") or "").strip()
                    dom = (em.split("@")[1] if "@" in em else "") or extract_domain(web)
                    name = str(party.get("name") or dom).strip()
                    if not dom or dom in sent_domains or dom in seen:
                        continue
                    if dom in PERSONAL_DOMAINS or any(dom.endswith(t) for t in EU_BLOCKED_TLDS) or any(b in dom for b in BAD_DOMAIN_SUBSTRS):
                        continue
                    seen.add(dom)
                    cands.append({
                        "locale": "en-GB",
                        "company": name[:60],
                        "domain": dom,
                        "osm_email": em,
                        "region": "UK",
                        "category": "uk_sme_supplier",
                        "website": web or f"https://{dom}",
                    })
        except Exception:
            continue
    return cands


def harvest_us_candidates(sent_domains: set, max_cands: int = 320) -> list:
    cands = []
    seen = set()
    for metro, bbox in US_OVERPASS_BOXES:
        if len(cands) >= max_cands:
            break
        time.sleep(0.8)
        ql = f"""[out:json][timeout:14];
(
  node["craft"~"hvac|roofer|solar|electrician|plumber|carpenter|metal_construction"]["website"]({bbox});
  way["craft"~"hvac|roofer|solar|electrician|plumber|carpenter|metal_construction"]["website"]({bbox});
  node["office"~"accountant|tax_advisor|construction|energy_supplier"]["website"]({bbox});
  way["office"~"accountant|tax_advisor|construction|energy_supplier"]["website"]({bbox});
  node["craft"~"hvac|roofer|solar|electrician|plumber|carpenter|metal_construction"]["email"]({bbox});
  way["craft"~"hvac|roofer|solar|electrician|plumber|carpenter|metal_construction"]["email"]({bbox});
  node["office"~"accountant|tax_advisor|construction|energy_supplier"]["email"]({bbox});
  node["craft"]["contact:email"]({bbox});
  node["office"~"accountant|tax_advisor|construction"]["contact:email"]({bbox});
);
out tags 90;"""
        elems = query_overpass(ql)
        for el in elems:
            tags = el.get("tags") or {}
            name = (tags.get("name") or tags.get("addr:housename") or "").strip()
            web = (tags.get("website") or tags.get("contact:website") or "").strip()
            osm_em = (tags.get("email") or tags.get("contact:email") or "").strip().lower()
            dom = extract_domain(web) or (osm_em.split("@")[1] if "@" in osm_em else "")
            if not dom or dom in sent_domains or dom in seen:
                continue
            if dom in PERSONAL_DOMAINS or any(dom.endswith(t) for t in EU_BLOCKED_TLDS) or any(b in dom for b in BAD_DOMAIN_SUBSTRS):
                continue
            seen.add(dom)
            cat = tags.get("craft") or tags.get("office") or "smb"
            cands.append({
                "locale": "en-US",
                "company": name[:60] or dom,
                "domain": dom,
                "osm_email": osm_em,
                "region": metro,
                "category": cat,
                "website": web or f"https://{dom}",
            })
    return cands


def harvest_tokyo_candidates(sent_domains: set, max_cands: int = 160) -> list:
    cands = []
    seen = set()
    ql = f"""[out:json][timeout:16];
(
  node["craft"]["website"]({TOKYO_23_BOX});
  way["craft"]["website"]({TOKYO_23_BOX});
  node["office"~"construction|architect|company|tax_advisor|accountant"]["website"]({TOKYO_23_BOX});
  way["office"~"construction|architect|company|tax_advisor|accountant"]["website"]({TOKYO_23_BOX});
  node["shop"~"hardware|trade|copyshop"]["website"]({TOKYO_23_BOX});
);
out tags 220;"""
    elems = query_overpass(ql)
    for el in elems:
        if len(cands) >= max_cands:
            break
        tags = el.get("tags") or {}
        name = (tags.get("name") or tags.get("name:ja") or "").strip()
        web = (tags.get("website") or tags.get("contact:website") or "").strip()
        osm_em = (tags.get("email") or tags.get("contact:email") or "").strip().lower()
        dom = extract_domain(web) or (osm_em.split("@")[1] if "@" in osm_em else "")
        if not dom or dom in sent_domains or dom in seen or dom in JP_HARD_BLACKLIST:
            continue
        if not (dom.endswith(".jp") or dom.endswith(".com") or dom.endswith(".net")):
            continue
        if dom in PERSONAL_DOMAINS or any(dom.endswith(t) for t in EU_BLOCKED_TLDS) or any(b in dom for b in BAD_DOMAIN_SUBSTRS):
            continue
        seen.add(dom)
        cands.append({
            "locale": "ja-JP",
            "company": name[:60] or dom,
            "domain": dom,
            "osm_email": osm_em,
            "region": "東京都",
            "category": tags.get("craft") or tags.get("office") or tags.get("industrial") or "tokyo_sme",
            "website": web or f"https://{dom}",
        })
    return cands


def verify_us_candidate(cand: dict):
    dom = cand["domain"]
    loc = cand.get("locale", "en-US")
    osm_em = cand.get("osm_email", "")
    found = []
    if osm_em and is_safe_domain_and_email(dom, osm_em, loc):
        ed = osm_em.split("@", 1)[1]
        if ed == dom or ed.endswith("." + dom):
            found.append(osm_em)

    if not found:
        base_u = f"https://{dom}"
        h0 = fetch_html(base_u + "/") or fetch_html(f"https://www.{dom}/")
        if not h0:
            return None
        all_h = h0
        for p in ("/contact", "/contact-us", "/about", "/about-us"):
            if len(found) > 0:
                break
            hp = fetch_html(base_u + p)
            if hp:
                all_h += "\n" + hp
        for em in EMAIL_RE.findall(all_h):
            e = em.lower()
            if not is_safe_domain_and_email(dom, e, loc):
                continue
            ed = e.split("@", 1)[1]
            if (ed == dom or ed.endswith("." + dom)) and e not in found:
                found.append(e)

    if not found:
        return None
    found.sort(key=lambda x: (0 if x.startswith(("info@", "contact@", "sales@", "service@", "office@", "hello@", "estimates@")) else 1, len(x)))
    email = found[0]
    if not check_mx_doh(email.split("@", 1)[1]):
        return None

    return {
        "locale": loc,
        "company": cand["company"],
        "domain": dom,
        "email": email,
        "region": cand["region"],
        "category": cand["category"],
        "source": "agent7_uk_ocds_sme" if loc == "en-GB" else "agent7_osm_us_multiplier",
        "mx_verified": True,
        "captured_at": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def verify_tokyo_candidate(cand: dict):
    dom = cand["domain"]
    base_u = f"https://www.{dom}"
    h0 = fetch_html(base_u + "/")
    if not h0:
        base_u = f"https://{dom}"
        h0 = fetch_html(base_u + "/")
    if not h0:
        return None

    all_h = h0
    for p in ("/company/", "/company.html", "/contact/", "/contact.html", "/about/", "/privacy/", "/inquiry/"):
        hp = fetch_html(base_u + p)
        if hp:
            all_h += "\n" + hp
            if len(all_h) > 350000:
                break

    txt = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", all_h, flags=re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = re.sub(r"\s+", " ", txt)

    # Strict 4-Gate Tokyo SME Purity Filter
    if NO_SOLICIT_RE.search(txt):
        return None
    if JP_LISTED_RE.search(txt) or JP_CAP_OVER_100M_RE.search(txt):
        return None
    if JP_OTHER_HQ_RE.search(txt):
        return None
    m_hq = JP_TOKYO_HQ_RE.search(txt) or JP_TOKYO_ANY_RE.search(txt)
    if not m_hq:
        return None
    ward = "東京都" + (m_hq.group(3) if m_hq.lastindex and m_hq.lastindex >= 3 else m_hq.group(1))

    found = []
    osm_em = cand.get("osm_email", "")
    if osm_em and is_safe_domain_and_email(dom, osm_em, "ja-JP"):
        ed = osm_em.split("@", 1)[1]
        if ed == dom or ed.endswith("." + dom):
            found.append(osm_em)

    for em in EMAIL_RE.findall(all_h):
        e = em.lower()
        if not is_safe_domain_and_email(dom, e, "ja-JP"):
            continue
        ed = e.split("@", 1)[1]
        if (ed == dom or ed.endswith("." + dom)) and e not in found:
            found.append(e)

    if not found:
        return None
    found.sort(key=lambda x: (0 if x.startswith(("info@", "contact@", "inquiry@", "toiawase@", "sales@", "mail@")) else 1, len(x)))
    email = found[0]
    if not check_mx_doh(email.split("@", 1)[1]):
        return None

    return {
        "locale": "ja-JP",
        "company": cand["company"],
        "domain": dom,
        "email": email,
        "region": ward,
        "category": cand["category"],
        "source": "agent7_osm_tokyo_sme",
        "mx_verified": True,
        "captured_at": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def run_agent7_replenish(min_watermark: int = MIN_WATERMARK, target_fill: int = TARGET_FILL, dry_run: bool = False) -> dict:
    sent_list = kv_get_json("cloud_sent_domains", [])
    sent_domains = set(str(x).strip().lower() for x in (sent_list if isinstance(sent_list, list) else []))

    raw_queue = kv_get_json("cloud_queue:b2b_ready", [])
    if not isinstance(raw_queue, list):
        raw_queue = []

    # Clean existing queue against permanent guardrails & sent ledger
    clean_queue = []
    q_domains = set()
    for item in raw_queue:
        if not isinstance(item, dict):
            continue
        dom = str(item.get("domain", "")).strip().lower()
        em = str(item.get("email", "")).strip().lower()
        loc = str(item.get("locale", "en-US")).strip()
        if dom in sent_domains or dom in q_domains:
            continue
        if not is_safe_domain_and_email(dom, em, loc):
            continue
        q_domains.add(dom)
        clean_queue.append(item)

    before_count = len(clean_queue)
    if before_count >= min_watermark:
        return {
            "ok": True,
            "status": "WATERMARK_HEALTHY",
            "min_watermark": min_watermark,
            "queue_before": before_count,
            "added_today": 0,
            "queue_after": before_count,
            "ntfy_line": f"🎯 Agent-7 弹药库水位: 待发 {before_count} 条 (今日自动新补 +0 条 · 水位充足>=60)",
            "sample_added": [],
        }

    needed = max(1, target_fill - before_count)
    exclude = sent_domains | q_domains

    # Primary: Datacenter-proof zero-auth Wikidata SPARQL (fast, never IP-banned on GitHub Actions!)
    us_cands = harvest_wikidata_us(exclude, max_cands=min(360, needed * 6))
    jp_cands = harvest_wikidata_tokyo(exclude, max_cands=min(220, needed * 4))
    # Secondary fallback if Wikidata returns few
    if len(us_cands) < 40:
        us_cands.extend(harvest_us_candidates(exclude, max_cands=80))
    if len(jp_cands) < 30:
        jp_cands.extend(harvest_tokyo_candidates(exclude, max_cands=80))
    en_cands = us_cands

    added = []
    us_added = 0
    uk_added = 0
    jp_added = 0
    en_cap = max(35, int(needed * 0.72))
    jp_cap = max(15, needed - en_cap + 15)

    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        en_futs = [ex.submit(verify_us_candidate, c) for c in en_cands]
        for fut in concurrent.futures.as_completed(en_futs):
            res = fut.result()
            if res and res["domain"] not in q_domains:
                q_domains.add(res["domain"])
                added.append(res)
                if res["locale"] == "en-GB":
                    uk_added += 1
                else:
                    us_added += 1
                if (us_added + uk_added) >= en_cap and len(clean_queue) + len(added) >= target_fill:
                    break

    with concurrent.futures.ThreadPoolExecutor(max_workers=14) as ex:
        jp_futs = [ex.submit(verify_tokyo_candidate, c) for c in jp_cands]
        for fut in concurrent.futures.as_completed(jp_futs):
            res = fut.result()
            if res and res["domain"] not in q_domains:
                q_domains.add(res["domain"])
                added.append(res)
                jp_added += 1
                if jp_added >= jp_cap and len(clean_queue) + len(added) >= target_fill + 10:
                    break

    final_queue = clean_queue + added
    kv_written = False
    if not dry_run and (added or len(clean_queue) != len(raw_queue)):
        kv_written = kv_put_json("cloud_queue:b2b_ready", final_queue)

    return {
        "ok": True,
        "status": "REPLENISHED" if added else "NO_NEW_VERIFIED",
        "min_watermark": min_watermark,
        "target_fill": target_fill,
        "queue_before": before_count,
        "added_today": len(added),
        "added_us": us_added,
        "added_uk": uk_added,
        "added_jp": jp_added,
        "queue_after": len(final_queue),
        "kv_written": kv_written,
        "ntfy_line": (
            f"🎯 Agent-7 弹药库水位: 待发 {len(final_queue)} 条 "
            f"(今日自动新补 +{len(added)} 条: US +{us_added} / UK +{uk_added} / 东京SME +{jp_added})"
        ),
        "sample_added": added[:15],
    }


def main():
    ap = argparse.ArgumentParser(description="Agent 7: Sovereign Lead Replenisher")
    ap.add_argument("--min-watermark", type=int, default=MIN_WATERMARK)
    ap.add_argument("--target-fill", type=int, default=TARGET_FILL)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    res = run_agent7_replenish(args.min_watermark, args.target_fill, dry_run=args.dry_run)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
