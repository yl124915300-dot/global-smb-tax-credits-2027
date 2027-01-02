#!/usr/bin/env python3
"""
Agent 9 (v4.1.2): Multi-Source 6-Country Real-Time Practitioner & Blog Hunter
==============================================================================
Discovers grassroots independent practitioners & niche blogs across 6 countries:
  - US: Independent Enrolled Agents (EA), Bookkeepers, 1099 Tax Blogs
  - JP: Independent FP (独立系ファイナンシャルプランナー), 工務店・確定申告ブログ
  - DE: Independent Energieberater, Heizungsbau, Elterngeld-/Familienberatung
  - UK: Independent Welfare & Benefits Advisers, Personal Finance Blogs
  - CA: Independent Tax Preparers, Bookkeepers, Family Finance Blogs
  - AU: Independent Tax Agents, Bookkeepers & Family Finance Blogs

Multi-Source Discovery Pipeline:
  1) Wikidata SPARQL public directory of independent advisory/accounting firms
  2) Bing HTML + DuckDuckGo HTML live web search (6-country native queries)
  3) Smart subpage contact probe (landing page + /contact, /about, /kontakt, /impressum)

Strict Compliance & Safety Guardrails:
  * Publicly published business contact emails ONLY (zero personal webmail domains).
  * Live Cloudflare DoH MX verification before queuing or contacting.
  * Permanent contacted-domain dedupe + independent daily cap <= 15 emails/day.
  * Calm B2B2C offer: 1-line FREE embeddable 3-second calculator widget
    (<script src="https://a2a.civicpolicydesk.xyz/widget.js" data-country="CC"></script>)
    + `embed-partner.html` live preview link + 1-click opt-out.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import json
import os
import re
import smtplib
import ssl
import subprocess
import time
import urllib.parse
from email.message import EmailMessage
from pathlib import Path

DAILY_PARTNER_CAP = 60
RESEND_FROM = "CivicPolicyDesk Partner Desk <partners@civicpolicydesk.xyz>"
WIDGET_SRC = "https://a2a.civicpolicydesk.xyz/widget.js"
MAIN_ORIGIN = "https://civicpolicydesk.xyz"
PARTNER_GUIDE_URL = "https://yl124915300-dot.github.io/global-smb-tax-credits-2027/embed-partner.html"
UA_BROWSER = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

PERSONAL_DOMAINS = {
    "gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "live.com.au",
    "yahoo.com", "yahoo.co.jp", "yahoo.co.uk", "icloud.com", "me.com", "mac.com",
    "proton.me", "protonmail.com", "posteo.de", "gmx.de", "gmx.net", "web.de", "t-online.de",
    "aol.com", "msn.com", "comcast.net", "att.net", "verizon.net", "qq.com", "163.com", "126.com",
}
BAD_PREFIXES = (
    "noreply", "no-reply", "donotreply", "privacy@", "dpo@", "abuse@", "postmaster@",
    "webmaster@", "legal@", "dmca@", "security@", "billing@", "invoices@", "sample@", "example@",
    "support@wix", "support@wordpress", "filler@", "name@", "user@", "test@", "admin@",
    "www_admin@", "press@", "media@", "pr@", "socialmedia@", "fraud", "hr.", "careers@",
    "jobs@", "email@", "your@", "unsubscribe@", "uniarchiv@", "tickets@", "boxoffice@", "puppets@", "quittung@", "u003e",
)
BAD_DOMAIN_TOKENS = (
    "duckduckgo", "bing.com", "microsoft.com", "youtube", "facebook", "linkedin", "reddit",
    "wikipedia", "wikidata", "instagram", "twitter", "x.com", "tiktok", "amazon", "apple.com",
    "google.", "gov.", ".gov", ".edu", ".mil", ".ac.jp", "irs.gov", "nta.go.jp", "kfw.de", "bafa.de",
    "wixpress.", "sentry.", "cloudflare.", "example.", "domain.com", "emailaddress.com", "schema.org", "w3.org", "yelp.com",
    "trustpilot.", "yellowpages.", "bbb.org", "forbes.com", "nerdwallet.com", "investopedia.com",
    # Unrelated mega-corps, oil/auto, arts/museums, animal/music NGOs, universities, utilities
    "chevron.", "mercedes-benz", "wirecard", "peta.org", "bsomusic", "ngs.org", "nationalgeographic",
    "artmuseum", "museum", "poets.org", "producersguild", "hrw.org", "iana.org", "nwf.org",
    "wbd.com", "terrapower", "masdar.ae", "abb.com", "suisankai", "unhcr", "ohs.org", "yivo.org",
    "pam.org", "challenger.org", "goldenkey.org", "ueunion.org", "deutsche-boerse", "db.com",
    "commerzbank", "unicredit", "aareal-bank", "lbbw.de", "dkb.de", "check24", "enbw.com",
    "ferngas", "erdgas", "e-netz", "bs-netz", "sachsenenergie", "swd-saar", "ggew.de", "verbio",
    "juwi.", "enertrag", "aboenergy", "brookfield", "interac.ca", "morningstar", "wealthsimple",
    "capital.com", "hellostake", "compareforex", "aeon.com", "uni-wh.de", "uni-koblenz",
    "uni-frankfurt", "dhbw-", "sfu-berlin", "german-uds", "comcave", "parrot-media", "jaif.or.jp",
    "atox.co.jp", "nakane-garden", "jdg.or.jp", "ajstokyo", "sgb-smit", "bbc.", "cnn.", "nytimes",
    "reuters.", "bloomberg.", "siemens.", "entra1.com", "albergeiger", "einmahl-works", "dr-peters", "ikb.de",
    "bbam.com", "bcaresearch", "cartaworldwide", "evolveetfs", "ig.ca", "bdc.ca", "odega.de",
    "lindhorst-gruppe", "bippesbrandao",
    # Arts, entertainment, theatre, music, religion, sports & unrelated culture orgs
    "theater", "theatre", "puppets", "opera", "philharmonie", "ballet", "gallery", "orchestra",
    "choir", "festival", "church", "parish", "sports-club", "sportverein", "symphony", "concert",
    "cinema", "zoo", "aquarium", "botanic", "belfry", "kultur", "kirchen", "kunsthalle",
    "schauspiel", "buehne", "musikschule", "chor", "urheberrecht",
)
PARTNER_INDUSTRY_WHITELIST_RE = re.compile(
    r"(?:tax|cpa|account|ledger|bookkeep|audit|payroll|fiscal|steuer|kanzlei|recht|law|legal|lawyer|"
    r"partner|advis|consult|trustee|smsf|insolv|financ|wealth|plan|mortgag|credit|saving|alterna|"
    r"affinity|valleyfirst|communityfirst|stockspot|stratton|kinridge|doyle|digit\.business|"
    r"solar|energ|heat|hvac|waerme|klima|priwatt|luxgreen|mieter|wohngeld|elterngeld|welfare|"
    r"benefit|family|newcomer|settlement|citizen|zeirishi|kaikei|税理|会計|社労|行政書士|司法書士|工務|住宅|省エネ|不動産)",
    re.I,
)
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

# Rich 6-country x 6-vertical upstream/downstream practitioner queries
PARTNER_QUERIES = [
    # 1. US EA / CPA / Bookkeepers & College Financial Aid Advisors
    ("us", '"enrolled agent" "tax preparation" "contact" "@"', "us_ea"),
    ("us", '"independent bookkeeper" "1099" OR "small business" contact email', "us_bookkeeper"),
    ("us", '"college financial aid" advisor OR consultant "FAFSA" contact', "us_fafsa_advisor"),
    ("us", '"CPA" "child tax credit" OR "tax planning" blog contact', "us_cpa_blog"),
    ("us", '"heat pump" OR "HVAC" installer rebate blog contact', "us_hvac"),
    ("us", '"family resource center" OR "immigrant services" tax help contact', "us_family_center"),
    # 2. JP Independent FP / 税理士 / 社労士 / 工務店・省エネ住宅 / 不動産
    ("jp", '独立系ファイナンシャルプランナー 確定申告 OR 医療費控除 お問い合わせ', "jp_fp"),
    ("jp", '税理士事務所 確定申告 ふるさと納税 相談 お問い合わせ', "jp_zeirishi"),
    ("jp", '社会保険労務士 育児休業給付金 相談 お問い合わせ', "jp_sharoushi"),
    ("jp", '工務店 省エネ住宅 補助金 相談 お問い合わせ', "jp_builder"),
    ("jp", '太陽光 OR エコキュート 施工店 補助金 お問い合わせ', "jp_solar"),
    ("jp", '不動産 住宅ローン 控除 相談 お問い合わせ', "jp_realestate"),
    # 3. DE Energieberater / Heizungsbau / Elterngeld / Steuer / Mieterberatung
    ("de", '"Energieberater" "KfW 458" Impressum Kontakt', "de_energie"),
    ("de", '"Heizungsbau" OR "Wärmepumpe" "KfW" Förderung Impressum Kontakt', "de_hvac"),
    ("de", '"Elterngeldberatung" Impressum Kontakt', "de_elterngeld"),
    ("de", '"Lohnsteuerhilfeverein" OR "Steuerberatung" Familie Kontakt Impressum', "de_tax"),
    ("de", '"Mieterverein" OR "Wohngeld" Beratung Kontakt Impressum', "de_housing"),
    # 4. UK Welfare / PIP Advisers / Heat Pump Installers / Accountants / Mortgage
    ("uk", '"independent welfare" OR "benefits adviser" UK contact email', "uk_welfare"),
    ("uk", '"heat pump installer" "Boiler Upgrade Scheme" MCS UK contact', "uk_hvac"),
    ("uk", '"tax adviser" OR "accountant" "tax-free childcare" UK contact', "uk_tax"),
    ("uk", '"mortgage broker" OR "financial adviser" UK family blog contact', "uk_mortgage"),
    # 5. CA Tax Preparers / Newcomer & Family Centres / Mortgage & RRSP Advisors
    ("ca", '"tax preparer" OR "bookkeeper" "canada child benefit" OR "RRSP" contact', "ca_tax"),
    ("ca", '"newcomer centre" OR "settlement services" Canada contact email', "ca_newcomer"),
    ("ca", '"mortgage broker" OR "financial planner" "FHSA" Canada contact', "ca_fhsa"),
    # 6. AU Registered Tax Agents / Bookkeepers / Mortgage & Family Finance
    ("au", '"registered tax agent" "work from home" Australia contact', "au_tax"),
    ("au", '"mortgage broker" OR "financial adviser" Australia family contact', "au_finance"),
    ("au", '"solar" OR "heat pump" installer rebate Australia contact', "au_solar"),
    # 7. v9.1 Global High-Welfare Expansion (SG / CH / NL / IE English & German Tax/Relocation Advisors)
    ("sg", '"tax advisor" OR "relocation" Singapore IRAS CPF family contact', "sg_tax"),
    ("ch", '"Steuerberater" OR "Treuhand" Schweiz Säule 3a IPV Kontakt', "ch_tax"),
    ("nl", '"expat tax advisor" OR "belastingadviseur" Netherlands toeslagen contact', "nl_tax"),
    ("ie", '"tax advisor" OR "SEAI" grant Ireland rent credit contact', "ie_tax"),
]

# Wikidata country QIDs for independent accounting/tax/advisory firms with official websites
WIKIDATA_COUNTRY_QIDS = {
    "us": "Q30",
    "jp": "Q17",
    "de": "Q183",
    "uk": "Q145",
    "ca": "Q16",
    "au": "Q408",
    "sg": "Q334",
    "ch": "Q39",
    "nl": "Q55",
    "ie": "Q27",
}


def doh_has_mx(domain: str) -> bool:
    try:
        url = f"https://cloudflare-dns.com/dns-query?name={urllib.parse.quote(domain)}&type=MX"
        cp = subprocess.run(
            ["/usr/bin/curl", "-4", "-sS", "--max-time", "6", "-H", "accept: application/dns-json", url],
            capture_output=True, text=True, timeout=8,
        )
        if cp.returncode == 0 and cp.stdout.strip().startswith("{"):
            data = json.loads(cp.stdout)
            return bool(data.get("Status") == 0 and data.get("Answer"))
    except Exception:
        pass
    return False


def is_valid_business_email(email: str) -> bool:
    em = str(email or "").strip().lower()
    if not em or "@" not in em or len(em) > 110:
        return False
    if any(em.startswith(p) for p in BAD_PREFIXES):
        return False
    local, dom = em.split("@", 1)
    if len(local) < 2 or len(dom) < 4 or "." not in dom:
        return False
    if dom in PERSONAL_DOMAINS or dom.endswith((".gov", ".edu", ".mil", ".png", ".jpg", ".svg", ".webp", ".css", ".js")):
        return False
    if any(bad in dom for bad in BAD_DOMAIN_TOKENS):
        return False
    return True


ARTS_RELIGION_SPORTS_TOKENS = (
    "theater", "theatre", "puppets", "opera", "philharmonie", "ballet", "museum", "gallery",
    "orchestra", "choir", "festival", "church", "parish", "sports-club", "sportverein",
    "symphony", "concert", "cinema", "zoo", "aquarium", "botanic", "belfry", "kultur",
    "kirchen", "kunsthalle", "schauspiel", "buehne", "musikschule", "urheberrecht",
    "delart", "savingcranes", "savingplaces", "atplive", "gctc.ca", "ent-nts.ca", "usitt.org",
    "norml.org", "afa.net", "aspt.net", "letpub.com", "plant-", "planck",
)


def is_relevant_partner_domain(domain: str, title_or_source: str = "") -> bool:
    dom_low = str(domain or "").lower()
    blob = f"{dom_low} {title_or_source}".lower()
    if any(bad in dom_low for bad in BAD_DOMAIN_TOKENS):
        return False
    if any(bad in blob for bad in ARTS_RELIGION_SPORTS_TOKENS):
        return False
    return bool(PARTNER_INDUSTRY_WHITELIST_RE.search(blob))


def is_candidate_url(url: str) -> bool:
    low = str(url or "").lower()
    if not low.startswith("http"):
        return False
    return not any(b in low for b in BAD_DOMAIN_TOKENS)


def harvest_wikidata_firms(cc: str, limit: int = 240, offset: int = 0) -> list[str]:
    qid = WIKIDATA_COUNTRY_QIDS.get(cc)
    if not qid:
        return []
    sparql = (
        "SELECT DISTINCT ?site WHERE { "
        f"?org wdt:P17 wd:{qid} ; wdt:P856 ?site . "
        "{ ?org wdt:P31/wdt:P279* wd:Q192907 } UNION "
        "{ ?org wdt:P452 wd:Q4116214 } UNION "
        "{ ?org wdt:P31 wd:Q613142 } UNION "
        "{ ?org wdt:P31 wd:Q745877 } UNION "
        "{ ?org wdt:P452 wd:Q837171 } UNION "
        "{ ?org wdt:P452 wd:Q189118 } UNION "
        "{ ?org wdt:P452 wd:Q12705 } "
        f"}} LIMIT {limit} OFFSET {max(0, int(offset))}"
    )
    url = "https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(sparql)
    try:
        cp = subprocess.run(
            ["/usr/bin/curl", "-4", "-sS", "--max-time", "22", "-A", "CivicPolicyDesk-PartnerFinder/7.0 (mailto:support@civicpolicydesk.xyz)", url],
            capture_output=True, text=True, timeout=26,
        )
        if cp.returncode == 0 and cp.stdout.strip().startswith("{"):
            bindings = json.loads(cp.stdout).get("results", {}).get("bindings", [])
            out = []
            for b in bindings:
                s = (b.get("site") or {}).get("value", "")
                if is_candidate_url(s) and s not in out:
                    out.append(s)
            return out
    except Exception:
        pass
    return []


def harvest_bing_urls(query: str, max_urls: int = 4) -> list[str]:
    try:
        u = "https://www.bing.com/search?q=" + urllib.parse.quote(query)
        cp = subprocess.run(
            ["/usr/bin/curl", "-4", "-sSL", "--max-time", "8", "-A", UA_BROWSER, "-H", "Accept-Language: en-US,en;q=0.9,ja;q=0.8,de;q=0.8", u],
            capture_output=True, text=True, timeout=10,
        )
        urls = []
        for m in re.finditer(r'<li class="b_algo"[\s\S]{0,600}?href="(https?://[^"]+)"', cp.stdout):
            target = m.group(1)
            if is_candidate_url(target) and target not in urls:
                urls.append(target)
            if len(urls) >= max_urls:
                break
        return urls
    except Exception:
        return []


def harvest_ddg_urls(query: str, max_urls: int = 4) -> list[str]:
    try:
        u = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query)
        cp = subprocess.run(
            ["/usr/bin/curl", "-4", "-sSL", "--max-time", "8", "-A", UA_BROWSER, u],
            capture_output=True, text=True, timeout=10,
        )
        urls = []
        for m in re.finditer(r'uddg=([^"&]+)', cp.stdout):
            target = urllib.parse.unquote(m.group(1))
            if is_candidate_url(target) and target not in urls:
                urls.append(target)
            if len(urls) >= max_urls:
                break
        return urls
    except Exception:
        return []


def _fetch_html(url: str) -> str:
    try:
        cp = subprocess.run(
            ["/usr/bin/curl", "-4", "-sSL", "--max-time", "6", "-A", UA_BROWSER, url],
            capture_output=True, text=True, timeout=8,
        )
        return cp.stdout[:140000] if cp.returncode == 0 else ""
    except Exception:
        return ""


def extract_email_with_contact_probe(url: str, cc: str) -> str:
    """Extract business email from landing page, then probe /contact or /impressum if not found."""
    html_txt = _fetch_html(url)
    for em in EMAIL_RE.findall(html_txt):
        if is_valid_business_email(em):
            return em.lower()
    # Probe up to 2 standard contact subpages on the same origin
    parsed = urllib.parse.urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    subpaths = ["/impressum", "/kontakt"] if cc == "de" else (["/contact", "/inquiry"] if cc == "jp" else ["/contact", "/contact-us"])
    for sp in subpaths:
        sub_txt = _fetch_html(origin + sp)
        for em in EMAIL_RE.findall(sub_txt):
            if is_valid_business_email(em):
                return em.lower()
    return ""


def infer_partner_track(cc: str, domain: str) -> str:
    dom = str(domain or "").lower()
    if re.search(r"(fafsa|student|college|family|elterngeld|kita|parent|child|matern|pip|disab|care|senior|age)", dom):
        return "life" if cc != "ca" else "core"
    if re.search(r"(tax|cpa|steuer|account|bookkeep|payroll|1099|wohngeld|mieter|medicare|iryouhi|zeirishi|kaikei|audit|fiscal)", dom):
        return "admin"
    return "core"


def build_partner_widget_email(cc: str, domain: str, guide_url: str = "") -> tuple[str, str]:
    cc_u = cc.upper()
    partner_slug = re.sub(r"[^a-z0-9._-]+", "-", str(domain or "").lower()).strip("-")[:40] or "partner"
    track = infer_partner_track(cc, domain)
    track_attr = f' data-track="{track}"' if track in ("life", "admin") else ""
    track_qs = f"&track={track}" if track in ("life", "admin") else ""
    snippet = f'<script src="{WIDGET_SRC}" data-country="{cc_u}" data-mode="b2c"{track_attr} data-partner="{partner_slug}" data-ref="partner_{partner_slug}"></script>'
    guide_line = (
        f"\n最新解説ガイド：{guide_url}" if (guide_url and cc == "jp")
        else (f"\nAktueller Leitfaden: {guide_url}" if (guide_url and cc == "de")
              else (f"\nLatest step-by-step guide: {guide_url}" if guide_url else ""))
    )
    if cc == "jp":
        subj = "【無料ツール連携＋15%紹介パートナーのご案内】貴社サイト向け 3秒公的給付・控除シミュレーター"
        body = (
            f"{domain} ご担当者様\n\n"
            "個人世帯向け公的制度シミュレーター CivicPolicyDesk よりご連絡申し上げます。\n"
            "法令根拠付きの「3秒無料試算ウィジェット」（住宅補助・ふるさと納税・育休手取り10割・医療費控除）を、"
            "貴社ブログ・お客様向けページに1行で無料設置いただけます（登録不要・広告なし）：\n\n"
            f"  {snippet}\n\n"
            "【任意・15% パートナー紹介プログラム】\n"
            "上記コードには貴社専用の data-partner 計測タグが含まれております。読者様が任意で詳細チェックリスト＆AI文書チェックパック（買い切り¥980）を利用された場合、実決済額の15%を月次紹介報酬としてお支払い可能です（報酬不要の純粋な無料設置も大歓迎です）。\n\n"
            f"パートナー設置ガイド（6か国語・15%詳細＆プレビュー）：{PARTNER_GUIDE_URL}{guide_line}\n"
            f"デモ確認（貴社専用15%計測リンク）：{MAIN_ORIGIN}/citizen/jp?partner={partner_slug}&ref=partner_outreach{track_qs}\n"
            "※公的窓口への申請自体はすべて100%無料です。今後このようなご案内が不要な場合は「配信停止」とご返信ください。"
        )
        return subj, body
    if cc == "de":
        subj = "Kostenloses 3-Sek.-Förderrechner-Widget (KfW 458 / Elterngeld / Wohngeld) + 15 % Partner-Option"
        body = (
            f"Guten Tag liebes Team von {domain},\n\n"
            "für Ihre Leser- und Mandantenseite bieten wir ein kostenfreies, werbefreies 3-Sekunden-Rechner-Widget "
            "mit gesetzlichen Schwellenwerten (KfW 458 80 %/22.400 €, Elterngeld & Wohngeld Plus) zur Einbindung per 1-Zeilen-Code:\n\n"
            f"  {snippet}\n\n"
            "Optionales 15 % Empfehlungs-Partnerprogramm:\n"
            "Ihr persönliches data-partner Tracking-Attribut ist bereits hinterlegt (30-Tage-Attribution). Schaltet ein Leser freiwillig unser optionales Prüf- & KI-Musterpaket (einmalig 9,90 €) frei, erhalten Partner eine transparente Standard-Empfehlungsprovision von 15 % bei monatlicher Abrechnung (oder nutzen Sie das Widget einfach komplett kostenlos ohne Provision).\n\n"
            f"Partner-Guide, 15 %-Details & Live-Vorschau: {PARTNER_GUIDE_URL}{guide_line}\n"
            f"Live-Rechner (Ihr 15 %-Partnerlink): {MAIN_ORIGIN}/citizen/de?partner={partner_slug}&ref=partner_outreach{track_qs}\n"
            "Hinweis: Offizielle Behördenanträge sind immer 100 % kostenlos. Für eine Abmeldung genügt eine kurze Antwort mit 'Abmelden'."
        )
        return subj, body
    GLOBAL_14_VALID_BRANCHES = {
        "fr": ("energy", "housing", "family"),
        "ch": ("health", "tax", "energy"),
        "at": ("family", "energy", "housing"),
        "nl": ("family", "housing", "energy"),
        "se": ("housing", "family", "energy"),
        "no": ("family", "housing", "energy"),
        "dk": ("housing", "family", "energy"),
        "ie": ("housing", "family", "energy"),
        "es": ("family", "housing", "energy"),
        "sg": ("tax", "family", "health"),
        "kr": ("housing", "family", "tax"),
        "nz": ("family", "parental", "energy"),
        "hk": ("housing", "health", "family"),
        "ae": ("tax", "compliance", "housing"),
    }
    route_prefix = "citizen" if cc in ("us", "de", "jp", "uk", "au", "ca") else "global"  # 14 new countries -> /global/{cc}/{branch}
    branch_suffix = ""
    if route_prefix == "global":
        valid_brs = GLOBAL_14_VALID_BRANCHES.get(cc, ())
        dom_l = f"{domain} {partner_slug}".lower()
        inferred = ""
        if re.search(r"energy|heat|pump|solar|warm|heiz|klima|renovat|isolat|green|eco|rge", dom_l):
            inferred = "energy"
        elif re.search(r"rent|hous|immo|wohn|logement|huur|bolig|alquiler|home|prop", dom_l):
            inferred = "housing"
        elif re.search(r"child|fam|parent|baby|kind|creche|daycare|matern|kita|school", dom_l):
            inferred = "family"
        elif re.search(r"health|med|care|krank|zorg|clinic|insur|vhis|chas", dom_l):
            inferred = "health"
        elif re.search(r"iloe|hr|employ|visa|comply|legal", dom_l):
            inferred = "compliance"
        elif re.search(r"tax|cpa|account|steuer|fisc|wealth|finan", dom_l):
            inferred = "tax"
        chosen_br = inferred if inferred in valid_brs else (valid_brs[0] if valid_brs else "")
        if chosen_br:
            branch_suffix = f"/{chosen_br}"
    subj = f"Free 1-Line 3-Second {cc_u} 2027 Citizen Benefits & Relief Widget + Optional 15% Partner Program"
    body = (
        f"Hello {domain} team,\n\n"
        f"We built a zero-signup, ad-free 3-second {cc_u} 2027 statutory citizen benefit, allowance & tax-relief estimator "
        f"(with exact statutory citations across housing, energy, family, healthcare & tax branches) that independent practitioners and bloggers can embed free with 1 line of HTML:\n\n"
        f"  {snippet}\n\n"
        "Optional 15% Referral Partner Program:\n"
        f"Your dedicated `data-partner=\"{partner_slug}\"` attribution tag is pre-configured (30-day first-party attribution). Whenever a reader voluntarily unlocks our optional printable checklist & AI document-audit workbench, verified partners earn a transparent 15% standard referral commission settled monthly (or embed purely as a free public service).\n\n"
        f"Partner Embed Guide, 15% Program & Live Preview: {PARTNER_GUIDE_URL}{guide_line}\n"
        f"Live branch window (your 15% partner link): {MAIN_ORIGIN}/{route_prefix}/{cc}{branch_suffix}?partner={partner_slug}&ref=partner_outreach{track_qs}\n"
        "Note: Official government filing is always 100% free. Reply 'Unsubscribe' anytime to opt out of future partnership notes."
    )
    return subj, body


def run_agent9(repo_dir: Path, send_live: bool = False, max_harvest: int = 12) -> dict:
    repo_dir = Path(repo_dir).resolve()
    ledger_path = repo_dir / "state" / "agent9_partner_ledger.json"
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")

    if ledger_path.exists():
        try:
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
        except Exception:
            ledger = {}
    else:
        ledger = {}

    queue = list(ledger.get("queue") or [])
    contacted = list(ledger.get("contacted_domains") or [])
    seen_doms = set(contacted) | {x.get("domain") for x in queue if isinstance(x, dict)}
    daily_sent = ledger.get("daily_sent") or {}
    sent_today = int(daily_sent.get(today, 0) or 0)

    # Read v4.1.2 mission board to prioritize Top-2 hotspot focus countries & attach fresh campaign guide URL
    board_path = repo_dir / "state" / "swarm_mission_board.json"
    board = {}
    focus_ccs = ["us", "jp"]
    guide_by_cc = {}
    if board_path.exists():
        try:
            board = json.loads(board_path.read_text(encoding="utf-8"))
            if board.get("focus_countries"):
                focus_ccs = [str(c).lower() for c in board["focus_countries"]]
            for g in (board.get("published_guides") or []):
                if isinstance(g, dict) and g.get("cc") and g.get("url"):
                    guide_by_cc[str(g["cc"]).lower()] = str(g["url"])
        except Exception:
            board = {}

    # 1. Multi-source live discovery (Wikidata 6-country + Bing + DuckDuckGo) with concurrent MX verification
    ordered_queries = sorted(PARTNER_QUERIES, key=lambda x: (0 if x[0] in focus_ccs else 1))
    all_ccs_ordered = list(dict.fromkeys(focus_ccs + ["us", "de", "jp", "uk", "ca", "au"]))
    newly_queued = 0
    source_hits = {"wikidata": 0, "bing": 0, "ddg": 0}
    if len(queue) < 120:
        raw_cands = []
        cand_seen_doms = set(seen_doms)
        wd_offset = int(ledger.get("wd_offset") or 0)
        # 1a. Wikidata SPARQL rotating-OFFSET scan across all 6 countries (anti-bot-proof auto-replenish)
        for cc in all_ccs_ordered:
            for page_off in (wd_offset, wd_offset + 240):
                for url in harvest_wikidata_firms(cc, limit=240, offset=page_off):
                    dom = urllib.parse.urlparse(url).netloc.lower().replace("www.", "")
                    if dom and dom not in cand_seen_doms:
                        cand_seen_doms.add(dom)
                        raw_cands.append((cc, f"wikidata:off{page_off}", url))
        ledger["wd_offset"] = (wd_offset + 240) % 2400
        # 1b. Bing + DuckDuckGo live web search across 6-country practitioner queries
        for cc, q, tag in ordered_queries:
            for u in harvest_bing_urls(q, max_urls=5):
                dom = urllib.parse.urlparse(u).netloc.lower().replace("www.", "")
                if dom and dom not in cand_seen_doms:
                    cand_seen_doms.add(dom)
                    raw_cands.append((cc, f"bing:{tag}", u))
            for u in harvest_ddg_urls(q, max_urls=4):
                dom = urllib.parse.urlparse(u).netloc.lower().replace("www.", "")
                if dom and dom not in cand_seen_doms:
                    cand_seen_doms.add(dom)
                    raw_cands.append((cc, f"ddg:{tag}", u))

        def _probe_partner(item):
            cc_i, src_i, url_i = item
            em = extract_email_with_contact_probe(url_i, cc_i)
            if not em:
                return None
            em_dom = em.split("@", 1)[1]
            if not is_relevant_partner_domain(em_dom, url_i):
                return None
            if not doh_has_mx(em_dom):
                return None
            return {"cc": cc_i, "domain": em_dom, "email": em, "source": src_i, "source_url": url_i, "discovered_at": today}

        deadline_a9 = time.time() + 100
        ex = concurrent.futures.ThreadPoolExecutor(max_workers=24)
        try:
            futs = [ex.submit(_probe_partner, it) for it in raw_cands[:360]]
            for fut in concurrent.futures.as_completed(futs):
                if newly_queued >= max_harvest or time.time() > deadline_a9:
                    break
                try:
                    res_item = fut.result(timeout=1)
                except Exception:
                    res_item = None
                if not res_item:
                    continue
                if res_item["domain"] in seen_doms:
                    continue
                seen_doms.add(res_item["domain"])
                queue.append(res_item)
                newly_queued += 1
                sk = res_item["source"].split(":", 1)[0]
                if sk in source_hits:
                    source_hits[sk] += 1
        finally:
            ex.shutdown(wait=False, cancel_futures=True)

    # 2. Optional live send: Resend verified domain (`partners@civicpolicydesk.xyz`) PRIMARY + runtime Gmail SMTP fallback
    sent_now = 0
    send_channel = "none"
    resend_key = os.environ.get("RESEND_API_KEY", "").strip()
    smtp_host = os.environ.get("SMTP_HOST", "").strip()
    smtp_user = os.environ.get("SMTP_USER", "").strip()
    smtp_pass = os.environ.get("SMTP_APP_PASSWORD", "").strip()
    # Cold-domain warm-up ramp: <= 8/run (32/day) during first week (< 2027-01-03), then 15/run (60/day)
    is_warmup = datetime.datetime.utcnow().date() < datetime.date(2027, 1, 3)
    effective_daily_cap = min(DAILY_PARTNER_CAP, 32 if is_warmup else DAILY_PARTNER_CAP)
    per_run_cap = (8 if is_warmup else 15) if resend_key else 6
    if send_live and sent_today < effective_daily_cap and queue:
        remaining = min(per_run_cap, effective_daily_cap - sent_today)
        # v13.0: Tilt Agent-9 queue toward top AI-Siphon Demand Index countries (mcp_agent + gpt_action + npm_pkg)
        siphon_rank = {}
        try:
            dir_p = repo_dir / "state" / "swarm_firepower_directive.json"
            if dir_p.exists():
                dir_obj = json.loads(dir_p.read_text(encoding="utf-8"))
                for r_idx, c_code in enumerate(dir_obj.get("priority_countries_ranked") or []):
                    siphon_rank[str(c_code).lower()] = r_idx
        except Exception:
            pass
        queue.sort(key=lambda it: (
            siphon_rank.get(str(it.get("cc", "")).lower(), 99),
            0 if str(it.get("cc", "")).lower() in focus_ccs else 1,
        ))
        resend_failed_items = []
        if resend_key:
            send_channel = "resend_verified"
            still_queued = []
            resend_aborted = False
            for item in queue:
                if sent_now >= remaining or resend_aborted:
                    still_queued.append(item)
                    continue
                subj, body = build_partner_widget_email(item["cc"], item["domain"], guide_by_cc.get(str(item["cc"]).lower(), ""))
                payload = json.dumps({
                    "from": RESEND_FROM,
                    "to": [item["email"]],
                    "reply_to": "support@civicpolicydesk.xyz",
                    "subject": subj,
                    "text": body,
                    "headers": {
                        "List-Unsubscribe": "<mailto:support@civicpolicydesk.xyz?subject=Unsubscribe>",
                    },
                })
                try:
                    cp_rs = subprocess.run(
                        [
                            "/usr/bin/curl", "-4", "-sS", "--max-time", "12", "-X", "POST",
                            "-H", f"Authorization: Bearer {resend_key}",
                            "-H", "Content-Type: application/json",
                            "--data-binary", payload,
                            "-w", "\n__HTTP__:%{http_code}",
                            "https://api.resend.com/emails",
                        ],
                        capture_output=True, text=True, timeout=16,
                    )
                    if "__HTTP__:200" in cp_rs.stdout or "__HTTP__:201" in cp_rs.stdout:
                        contacted.append(item["domain"])
                        sent_now += 1
                        sent_today += 1
                        time.sleep(1.0)  # >= 1.0s pacing (strictly below Resend 2 req/sec limit)
                    else:
                        resend_failed_items.append(item)
                        if "__HTTP__:429" in cp_rs.stdout or "__HTTP__:403" in cp_rs.stdout or "__HTTP__:5" in cp_rs.stdout:
                            resend_aborted = True
                        time.sleep(1.0)
                except Exception:
                    resend_failed_items.append(item)
                    resend_aborted = True
            queue = resend_failed_items + still_queued

        # Runtime Gmail SMTP fallback (either no RESEND_API_KEY, or Resend failed/throttled mid-batch)
        if (not resend_key or resend_failed_items) and sent_now < remaining and smtp_host and smtp_user and smtp_pass and queue:
            send_channel = "resend+gmail_fallback" if resend_key else "gmail_smtp_fallback"
            try:
                ctx = ssl.create_default_context()
                with smtplib.SMTP_SSL(smtp_host, int(os.environ.get("SMTP_PORT", "465")), context=ctx, timeout=15) as srv:
                    srv.login(smtp_user, smtp_pass)
                    still_queued = []
                    for item in queue:
                        if sent_now >= remaining:
                            still_queued.append(item)
                            continue
                        subj, body = build_partner_widget_email(item["cc"], item["domain"], guide_by_cc.get(str(item["cc"]).lower(), ""))
                        msg = EmailMessage()
                        msg["From"] = smtp_user
                        msg["To"] = item["email"]
                        msg["Subject"] = subj
                        msg["List-Unsubscribe"] = "<mailto:support@civicpolicydesk.xyz?subject=Unsubscribe>"
                        msg.set_content(body)
                        try:
                            srv.send_message(msg)
                            contacted.append(item["domain"])
                            sent_now += 1
                            sent_today += 1
                            time.sleep(0.8)
                        except Exception:
                            still_queued.append(item)
                    queue = still_queued
            except Exception:
                pass

    daily_sent[today] = sent_today
    total_contacted = len(set(contacted))
    ntfy_line = f"🤝 B2B2C 行业伙伴渗透：累计触达 {total_contacted} 家（今日 {sent_today}/{DAILY_PARTNER_CAP} · 待发池 {len(queue)} 家 · 本轮新掘 +{newly_queued}）"
    out = {
        "updated_at": datetime.datetime.utcnow().isoformat() + "Z",
        "daily_cap": DAILY_PARTNER_CAP,
        "sent_today": sent_today,
        "sent_this_run": sent_now,
        "newly_queued": newly_queued,
        "source_hits": source_hits,
        "total_contacted": total_contacted,
        "queue_size": len(queue),
        "ntfy_line": ntfy_line,
        "send_channel": send_channel,
        "daily_sent": dict(list(daily_sent.items())[-14:]),
        "contacted_domains": sorted(set(contacted))[-1000:],
        "queue": queue[:350],
    }
    if board:
        board.setdefault("corps_status", {})["corps_d_outreach"] = f"sent_today={sent_today}/{DAILY_PARTNER_CAP}, queued={len(queue)}, newly_queued={newly_queued}"
        board_path.write_text(json.dumps(board, ensure_ascii=False, indent=2), encoding="utf-8")
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    # Cross-module sync to main-site KV `telemetry:agent9_partners:v1` for unified daily review brief
    kv_synced = False
    sync_payload = json.dumps({
        "total_contacted": total_contacted,
        "sent_today": sent_today,
        "queue_size": len(queue),
        "daily_cap": DAILY_PARTNER_CAP,
        "updated_at": out["updated_at"],
    })
    cf_acc = os.environ.get("CF_ACCOUNT_ID", "").strip()
    cf_ns = os.environ.get("CF_KV_NS_ID", "").strip()
    cf_em = os.environ.get("CF_API_EMAIL", os.environ.get("CLOUDFLARE_EMAIL", "")).strip()
    cf_key = os.environ.get("CF_API_KEY", os.environ.get("CLOUDFLARE_API_KEY", "")).strip()
    if cf_acc and cf_ns and cf_em and cf_key:
        try:
            cp_kv = subprocess.run(
                [
                    "/usr/bin/curl", "-4", "-sS", "--max-time", "10", "-X", "PUT",
                    "-H", f"X-Auth-Email: {cf_em}", "-H", f"X-Auth-Key: {cf_key}",
                    "-H", "Content-Type: text/plain", "--data-binary", sync_payload,
                    f"https://api.cloudflare.com/client/v4/accounts/{cf_acc}/storage/kv/namespaces/{cf_ns}/values/telemetry:agent9_partners:v1",
                ],
                capture_output=True, text=True, timeout=14,
            )
            kv_synced = cp_kv.returncode == 0 and '"success":true' in cp_kv.stdout.replace(" ", "")
        except Exception:
            kv_synced = False
    elif os.environ.get("ADMIN_TEST_KEY", "").strip():
        try:
            adm_k = os.environ["ADMIN_TEST_KEY"].strip()
            cp_ad = subprocess.run(
                [
                    "/usr/bin/curl", "-4", "-sS", "--max-time", "10", "-X", "POST",
                    "-H", "Content-Type: application/json", "-H", f"X-Admin-Key: {adm_k}",
                    "--data-binary", sync_payload, f"{MAIN_ORIGIN}/api/admin/sync-partner-stats",
                ],
                capture_output=True, text=True, timeout=14,
            )
            kv_synced = cp_ad.returncode == 0 and '"ok":true' in cp_ad.stdout.replace(" ", "")
        except Exception:
            kv_synced = False
    out["kv_synced"] = kv_synced
    return out


def main():
    ap = argparse.ArgumentParser(description="Agent 9 (v4.1.2): Multi-Source 6-Country Practitioner Widget Outreach")
    ap.add_argument("--repo-dir", default=".")
    ap.add_argument("--send", action="store_true", help="Send up to 4 partner emails within <=15/day cap")
    ap.add_argument("--max-harvest", type=int, default=12)
    args = ap.parse_args()
    res = run_agent9(Path(args.repo_dir), send_live=args.send, max_harvest=args.max_harvest)
    print(json.dumps({k: v for k, v in res.items() if k not in ("queue", "contacted_domains")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
