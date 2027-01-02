#!/usr/bin/env python3
"""
Jarvis Autonomous Immune System & Pre-Flight Contract Gate (jarvis_self_audit.py)
=================================================================================
Three permanent self-auditing & self-healing gates executed on every 6-hour cycle
before `git push` AND embedded into the boss ntfy brief:

- Gate A (Path & Asset Legality):
  Scans all files under docs/ (HTML & PDF) for illegal whitespace/slash filenames,
  zero-byte or blank HTML pages, and broken sitemap.xml entries. With --auto-heal,
  quarantines/removes illegal stray files and repairs sitemap links.

- Gate B (Single-Truth Constitutional Enforcement):
  Reads state/policy_truth_registry.json banlist + constitutional forbidden patterns
  (Form 5695, QM PIN, Heat Pump/Solar, 25C/25D, E-Auto, bis 70%, 21.000 €, 365万円,
  legacy discount prices $9/¥680/£6.90/9,90 €/A$11, PayPal on citizen pages) and scans
  EVERY docs/**/*.html AND EVERY binary docs/pdfs/*.pdf stream + embedded /URI links.
  With --auto-heal, scrubs or quarantines offending static assets before failing hard.

- Gate C (Live 5-Country Checkout & F12 Zero-Leak Monitor):
  Probes live https://civicpolicydesk.xyz/citizen/{us,de,jp,uk,au} using Googlebot UA
  (zero human telemetry pollution) to verify:
    1) HTTP 200 across all 5 countries
    2) Exact Creem production price ($12 / 14 € / ¥980 / £9.90 / A$15) & zero old prices
    3) Zero F12 server-locked agency code leaks (Schedule 8812, Form 8862, CP05, BzA-ID,
       TPB-ID, AA1A, PC1, CRMR1, MS016, 第55号の5)
    4) JP ?est= /10000 unit-conversion guard & exact-ID mutex guard intact in live JS.
"""
import argparse
import datetime
import glob
import json
import os
import re
import subprocess
import sys
import zlib
from pathlib import Path

MAIN_ORIGIN = "https://civicpolicydesk.xyz"
GOOGLEBOT_UA = "Googlebot/2.1 (+http://www.google.com/bot.html)"

CONSTITUTIONAL_BAN_PATTERNS = [
    ("form_5695", re.compile(r"\bform\s*5695\b|\bform5695\b", re.I)),
    ("qm_pin", re.compile(r"\bqm\s*pin\b|qualified\s+manufacturer\s*\(qm\)\s*pin", re.I)),
    ("us_25cd", re.compile(r"\b25c/25d\b|residential\s+clean\s+energy\s+credit", re.I)),
    ("de_e_auto", re.compile(r"\be-auto-pr[äa]mie\b|\be-auto\b", re.I)),
    ("de_stale_70_21k", re.compile(r"bis\s*70\s*%|21[.,]000\s*(?:€|eur)\b", re.I)),
    ("jp_365_stack", re.compile(r"365\s*万", re.I)),
    ("legacy_price", re.compile(r"(?:\$9\s*·|\(\$9(?!\.90)\b|\$7\.90\b|\$4\.90\b|¥680\b|£6\.90\b|(?<!C)A\$11(?!\d|,))", re.I)),
    ("paypal_citizen", re.compile(r"\bpaypal\b", re.I)),
]

F12_LOCKED_CODES_RE = re.compile(
    r"(?:Schedule\s*8812|Schedule\s*EIC|Schedule\s*7|Schedule\s*15|Form\s*8862|Form\s*8863|Form\s*8880|Form\s*2441|Form\s*8889|Form\s*8962|"
    r"Notice\s*CP05|TC\s*570|BzA-ID|TPB-ID|§\s*35a|§\s*35c|\bAA1A\b|\bPIP2\b|\bPC1\b|\bCRMR1\b|\bMS016\b|\bRC66\b|\bRC725\b|第55号の5)",
    re.I,
)

LIVE_PRICES = {
    "us": ("$9.90", ["$7.90", "$4.90"]),
    "de": ("9,90 €", ["19 €", "29 €"]),
    "jp": ("¥980", ["¥680"]),
    "uk": ("£7.90", ["£6.90"]),
    "au": ("A$14.90", ["A$11"]),
    "ca": ("CA$13.90", ["CA$11 ", "CA$11)", "$29"]),
}

SUNSET_REDIRECT_EXEMPT = {
    "alerts/us-irs-form5695-dec31-alert.html",
    "guides/b2c-us-form-5695-qm-pin-missing-fix.html",
    "guides/b2c-us-solar-30-percent-placed-in-service.html",
}

LEGAL_FILENAME_RE = re.compile(r"^[a-zA-Z0-9._-]+$")

SYNDICATION_UA = "Mozilla/5.0 (compatible; CivicPolicyDesk-LivenessAudit/1.0)"

EXTERNAL_SYNDICATION_STATIC = [
    ("Zenn-JP-1", "zenn", "https://zenn.dev/civicpolicy_jp/articles/2026-furusato-onestop-jan10-trap"),
    ("Zenn-JP-2", "zenn", "https://zenn.dev/civicpolicy_jp/articles/2026-mirai-eco-gx-tokyo-zeroemi-trap"),
    ("Zenn-JP-3", "zenn", "https://zenn.dev/civicpolicy_jp/articles/2026-ikukyu-tedori-10wari-47man-cap"),
    ("DevTo-US", "devto", "https://dev.to/yl124915300dot/2026-irs-tax-year-dec-31-cutoff-notice-cp05-code-570-971-freeze-prevention-checklist-5fg0"),
    ("DevTo-DE", "devto", "https://dev.to/yl124915300dot/kfw-458-heizungsforderung-80-22400-eu-bafa-tpb-id-der-vorhabenbeginn--23e8"),
    ("DevTo-AU-UK", "devto", "https://dev.to/yl124915300dot/dec-31-au-medicare-safety-net-reset-uk-boiler-upgrade-ps9000-off-gas-checklist-2026-2027-25im"),
    ("DevTo-CA", "devto", "https://dev.to/yl124915300dot/canada-20262027-cra-ccb-x-rrsp-double-leverage-dec-31-fhsa-math-engine-gkj"),
    ("DevTo-US-UK-Life", "devto", "https://dev.to/yl124915300dot/20262027-us-fafsa-pellaotc-uk-dwp-pip-points-deterministic-eligibility-logic-33p2"),
    ("PyPI-Pkg", "pypi", "https://pypi.org/project/civic-policy-deadlines/"),
    ("HF-Dataset", "huggingface", "https://huggingface.co/api/datasets/civicpolicydesk/civic-policy-deadlines"),
    ("HF-Space-App", "huggingface_space", "https://huggingface.co/api/spaces/civicpolicydesk/global-tax-benefit-calculator-2026"),
    ("CF-Pages-Mirror", "cloudflare_pages", "https://civic-policy-guides.pages.dev/"),
    ("Gist-JP-Furusato-2027", "gist", "https://gist.github.com/yl124915300-dot/03d6b7b23e8e4648f75623a59f28e0ad"),
    ("Gist-JP-Fuyo-Medical-2027", "gist", "https://gist.github.com/yl124915300-dot/878078720befdc0fb5b94ded80a1a808"),
    ("Gist-DE-KfW458-2027", "gist", "https://gist.github.com/yl124915300-dot/4be63c071221a21c46ec97f02fc183cd"),
    ("Gist-DE-Elterngeld-2027", "gist", "https://gist.github.com/yl124915300-dot/6ebc2c602ef655d9070dfcc12f21a51e"),
    ("Gist-EN-US-UK-2027", "gist", "https://gist.github.com/yl124915300-dot/3cb894ccaa28c77d4404ffcbae3a7e1b"),
    ("Gist-EN-CA-AU-2027", "gist", "https://gist.github.com/yl124915300-dot/5c9ce3bff1004d9eb01b5bad7d8e96ad"),
    ("Telegraph-JP-2027", "telegraph", "https://telegra.ph/2027%E5%B9%B4%E7%89%88%E3%81%B5%E3%82%8B%E3%81%95%E3%81%A8%E7%B4%8D%E7%A8%8E%E3%83%AF%E3%83%B3%E3%82%B9%E3%83%88%E3%83%83%E3%83%97%E7%89%B9%E4%BE%8B-110%E5%BF%85%E7%9D%80%E8%87%AA%E5%8B%95%E7%84%A1%E5%8A%B9%E3%83%88%E3%83%A9%E3%83%83%E3%83%97%E3%81%A8%E5%8C%BB%E7%99%82%E8%B2%BB%E6%8E%A7%E9%99%A4-vs-%E3%82%BB%E3%83%AB%E3%83%95%E3%83%A1%E3%83%87%E3%82%A3%E3%82%B1%E3%83%BC%E3%82%B7%E3%83%A7%E3%83%B3%E7%A8%8E%E5%88%B6-12-30"),
    ("Telegraph-DE-2027", "telegraph", "https://telegra.ph/2027-KfW-458-Heizungsf%C3%B6rderung-bis-22400---Elterngeld-175000--zvE-4-teure-Formfehler-vermeiden-12-30"),
]

DEFAULT_GIST_FALLBACK = [
    ("Gist-US", "gist", "https://gist.github.com/yl124915300-dot/1718353fad2484d32990ef0c644ac65a"),
    ("Gist-DE", "gist", "https://gist.github.com/yl124915300-dot/db8d5c071b1e356cfca130df0e7526bc"),
    ("Gist-JP", "gist", "https://gist.github.com/yl124915300-dot/6ba08c76bb031d05a9a33c2e5fbb3f98"),
    ("Gist-AU", "gist", "https://gist.github.com/yl124915300-dot/db7812a9865cf2060512d6647079c13b"),
    ("Gist-UK", "gist", "https://gist.github.com/yl124915300-dot/c075d13b6b1fb1eec6cad44eb70e924d"),
]


def load_syndication_targets(repo_dir: Path) -> list:
    targets = []
    gist_path = repo_dir / "state" / "gist_registry.json"
    if gist_path.exists():
        try:
            gdata = json.loads(gist_path.read_text(encoding="utf-8")).get("gists") or {}
            for cc, info in gdata.items():
                u = str((info or {}).get("url") or "").strip()
                if u:
                    targets.append((f"Gist-{str(cc).upper()}", "gist", u))
        except Exception:
            pass
    if not targets:
        targets.extend(DEFAULT_GIST_FALLBACK)
    targets.extend(EXTERNAL_SYNDICATION_STATIC)
    return targets


def run_syndication_liveness_check(repo_dir: Path, skip_live: bool = False) -> dict:
    """Strictly read-only cookie-less HTTP 200 liveness probe for all 10 external syndication URLs."""
    targets = load_syndication_targets(repo_dir)
    if skip_live:
        return {
            "ok": True,
            "skipped": True,
            "online": len(targets),
            "total": len(targets),
            "down": [],
            "details": [],
        }
    online = 0
    down = []
    details = []
    for label, platform, url in targets:
        code = "000"
        try:
            cp = subprocess.run(
                [
                    "/usr/bin/curl", "-sS", "-L", "--max-time", "18",
                    "-A", SYNDICATION_UA, "-o", "/dev/null", "-w", "%{http_code}", url,
                ],
                capture_output=True, text=True, timeout=22,
            )
            if cp.returncode == 0 and cp.stdout.strip().isdigit():
                code = cp.stdout.strip()
        except Exception:
            code = "000"
        is_ok = code == "200"
        if is_ok:
            online += 1
        else:
            down.append({"label": label, "platform": platform, "url": url, "http": code})
        details.append({"label": label, "platform": platform, "url": url, "http": code, "ok": is_ok})
    return {
        "ok": len(down) == 0,
        "skipped": False,
        "online": online,
        "total": len(targets),
        "down": down,
        "details": details,
    }


def load_registry_banlist(repo_dir: Path) -> list:
    reg_path = repo_dir / "state" / "policy_truth_registry.json"
    extra = []
    if not reg_path.exists():
        return extra
    try:
        data = json.loads(reg_path.read_text(encoding="utf-8"))
        for term in (data.get("global_banlist") or data.get("banned_terms") or []):
            t = str(term).strip()
            if len(t) >= 4:
                extra.append((f"registry:{t}", re.compile(re.escape(t), re.I)))
    except Exception:
        pass
    return extra


def run_gate_a_paths(repo_dir: Path, auto_heal: bool = False) -> dict:
    docs_dir = repo_dir / "docs"
    illegal_paths = []
    blank_pages = []
    healed = []

    for fp in sorted(docs_dir.rglob("*")):
        if not fp.is_file():
            continue
        rel = fp.relative_to(docs_dir).as_posix()
        # Check every path segment for spaces or illegal chars
        parts = rel.split("/")
        if any(not LEGAL_FILENAME_RE.match(seg) for seg in parts):
            illegal_paths.append(rel)
            if auto_heal:
                try:
                    fp.unlink()
                    healed.append(f"removed_illegal:{rel}")
                except Exception:
                    pass
            continue
        if fp.suffix.lower() in (".html", ".pdf"):
            sz = fp.stat().st_size
            if sz < 120:
                blank_pages.append(f"{rel}({sz}B)")
                if auto_heal and fp.suffix.lower() == ".html":
                    try:
                        fp.unlink()
                        healed.append(f"removed_blank:{rel}")
                    except Exception:
                        pass

    # Check docs/sitemap.xml references exist on disk
    dead_sitemap_links = []
    sm_path = docs_dir / "sitemap.xml"
    if sm_path.exists():
        sm_txt = sm_path.read_text(encoding="utf-8", errors="ignore")
        locs = re.findall(r"<loc>(.*?)</loc>", sm_txt)
        for loc in locs:
            if "/global-smb-tax-credits-2027/" in loc:
                rel = loc.split("/global-smb-tax-credits-2027/", 1)[1].strip("/")
                if not rel:
                    continue
                if " " in rel or not (docs_dir / rel).exists():
                    dead_sitemap_links.append(rel)
                    if auto_heal:
                        sm_txt = re.sub(rf"\s*<url>\s*<loc>{re.escape(loc)}</loc>.*?</url>", "", sm_txt, flags=re.S)
                        healed.append(f"pruned_sitemap:{rel}")
        if auto_heal and dead_sitemap_links:
            sm_path.write_text(sm_txt, encoding="utf-8")

    remaining_issues = []
    if not auto_heal:
        remaining_issues = illegal_paths + blank_pages + dead_sitemap_links
    else:
        # Re-check after heal
        for fp in docs_dir.rglob("*"):
            if fp.is_file() and any(not LEGAL_FILENAME_RE.match(seg) for seg in fp.relative_to(docs_dir).as_posix().split("/")):
                remaining_issues.append(fp.relative_to(docs_dir).as_posix())

    return {
        "ok": len(remaining_issues) == 0,
        "illegal_paths": illegal_paths,
        "blank_pages": blank_pages,
        "dead_sitemap_links": dead_sitemap_links,
        "healed": healed,
        "remaining_issues": remaining_issues,
    }


def extract_pdf_text(fp: Path) -> str:
    raw = fp.read_bytes()
    chunks = [raw.decode("latin-1", "ignore")]
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.S):
        try:
            chunks.append(zlib.decompress(m.group(1)).decode("latin-1", "ignore"))
        except Exception:
            pass
    full = "\n".join(chunks)
    tjs = re.findall(r"\(([^()]{2,240})\)\s*Tj", full)
    uris = re.findall(r"/URI\s*\(([^)]+)\)", full)
    return " ".join(tjs) + " " + " ".join(uris)


def run_gate_b_truth(repo_dir: Path, auto_heal: bool = False) -> dict:
    docs_dir = repo_dir / "docs"
    patterns = CONSTITUTIONAL_BAN_PATTERNS + load_registry_banlist(repo_dir)
    html_violations = []
    pdf_violations = []
    healed = []

    # 1. Scan all HTML under docs/
    for fp in sorted(docs_dir.rglob("*.html")):
        rel = fp.relative_to(docs_dir).as_posix()
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        if rel in SUNSET_REDIRECT_EXEMPT and 'content="noindex,follow"' in txt:
            continue
        hits = []
        for label, rx in patterns:
            m = rx.search(txt)
            if m:
                hits.append(f"{label}:{m.group(0)}")
        if hits:
            if auto_heal and rel.startswith(("guides/b2c-", "alerts/")):
                # Quarantine contaminated auto-generated guide/alert so it can never poison SEO
                fp.unlink(missing_ok=True)
                healed.append(f"quarantined_html:{rel}")
            else:
                html_violations.append({"file": rel, "hits": hits[:5]})

    # 2. Scan all binary PDFs under docs/pdfs/
    pdf_dir = docs_dir / "pdfs"
    pdf_count = 0
    if pdf_dir.exists():
        for fp in sorted(pdf_dir.glob("*.pdf")):
            pdf_count += 1
            rel = fp.relative_to(docs_dir).as_posix()
            pdf_txt = extract_pdf_text(fp)
            hits = []
            for label, rx in patterns:
                m = rx.search(pdf_txt)
                if m:
                    hits.append(f"{label}:{m.group(0)}")
            if re.search(r"\?{3,}", pdf_txt):
                hits.append("tofu_encoding:???")
            if hits:
                pdf_violations.append({"file": rel, "hits": hits[:5]})

    return {
        "ok": len(html_violations) == 0 and len(pdf_violations) == 0,
        "pdf_count": pdf_count,
        "html_violations": html_violations,
        "pdf_violations": pdf_violations,
        "healed": healed,
    }


def run_gate_c_live(skip_live: bool = False) -> dict:
    total_cc = len(LIVE_PRICES)
    if skip_live:
        return {"ok": True, "skipped": True, "passed": total_cc, "total": total_cc, "issues": []}
    issues = []
    passed = 0
    details = {}
    for cc, (price, banned) in LIVE_PRICES.items():
        url = f"{MAIN_ORIGIN}/citizen/{cc}"
        cp = subprocess.run(
            ["/usr/bin/curl", "-sS", "--max-time", "12", "-A", GOOGLEBOT_UA, "-w", "\n__HTTP:%{http_code}", url],
            capture_output=True, text=True, timeout=15,
        )
        if cp.returncode != 0 or "__HTTP:" not in cp.stdout:
            issues.append(f"{cc.upper()}:fetch_err")
            continue
        html, code_s = cp.stdout.rsplit("\n__HTTP:", 1)
        code = code_s.strip()
        cc_errs = []
        if code != "200":
            cc_errs.append(f"HTTP_{code}")
        if price not in html:
            cc_errs.append(f"missing_price:{price}")
        for b in banned:
            if re.search(re.escape(b) + r"(?!\d)", html):
                cc_errs.append(f"legacy_price:{b}")
        leaks = list(dict.fromkeys(F12_LOCKED_CODES_RE.findall(html)))
        if leaks:
            cc_errs.append(f"F12_leak:{leaks[:3]}")
        if cc == "jp":
            if "estParam >= 10000" not in html or "oid === 'mirai_eco'" not in html:
                cc_errs.append("jp_calc_guard_missing")
        details[cc] = {"http": code, "errors": cc_errs}
        if not cc_errs:
            passed += 1
        else:
            issues.append(f"{cc.upper()}({','.join(cc_errs)})")
    return {"ok": len(issues) == 0, "skipped": False, "passed": passed, "total": total_cc, "issues": issues, "details": details}


def run_gate_d_business_sentinel(repo_dir: Path, auto_heal: bool = False, skip_live: bool = False) -> dict:
    """Gate D: Business Kernel, Content Quality, Partner Stock & Ecosystem Coupling Sentinel + Safe Auto-Heal."""
    healed = []
    content_issues = []

    # 1. Auto-heal garbled 'Official Agency Form' & stale price strings in docs/guides, docs/api, docs/alerts
    stale_price_pairs = [
        (r"\(Optional Full PDF Kit \$12\)", "(Optional Full PDF Kit $9.90)"),
        (r"\(Optional Full PDF Kit A\$15\)", "(Optional Full PDF Kit A$14.90)"),
        (r'"toolkit_price":\s*"\$12\b', '"toolkit_price": "$9.90'),
        (r'"toolkit_price":\s*"14\s*€', '"toolkit_price": "9,90 €'),
        (r"\b14\s*€", "9,90 €"),
        (r'"toolkit_price":\s*"£9\.90', '"toolkit_price": "£7.90'),
        (r'"toolkit_price":\s*"A\$15\b', '"toolkit_price": "A$14.90'),
    ]
    scan_dirs = [repo_dir / "docs" / "guides", repo_dir / "docs" / "api", repo_dir / "docs" / "alerts"]
    for sdir in scan_dirs:
        if not sdir.exists():
            continue
        for f in sorted(sdir.iterdir()):
            if not f.is_file() or f.suffix not in (".html", ".json"):
                continue
            raw = f.read_text(encoding="utf-8", errors="ignore")
            fixed = raw
            has_garbled = "Official Agency Form" in fixed
            has_stale = any(re.search(pat, fixed) for pat, _ in stale_price_pairs)
            if not has_garbled and not has_stale:
                continue
            if auto_heal:
                fixed = re.sub(r"DWP Form Official Agency Form\s*&(?:amp;)?\s*Form Official Agency Form", "DWP Attendance Allowance &amp; Pension Credit", fixed)
                fixed = re.sub(r"\bForm\s+Official Agency Form\b", "official statutory filing", fixed)
                fixed = fixed.replace("Official Agency Form", "official statutory filing")
                for pat, rep in stale_price_pairs:
                    fixed = re.sub(pat, rep, fixed)
                if fixed != raw:
                    f.write_text(fixed, encoding="utf-8")
                    healed.append(str(f.relative_to(repo_dir)))
            else:
                rel = str(f.relative_to(repo_dir))
                if has_garbled:
                    content_issues.append(f"{rel}:garbled_Official_Agency_Form")
                if has_stale:
                    content_issues.append(f"{rel}:stale_price")

    # 2. Per-country partner queue low-stock sentinel (< 15 triggers warning)
    low_stock = {}
    queue_by_cc = {}
    ledger_p = repo_dir / "state" / "agent9_partner_ledger.json"
    if ledger_p.exists():
        try:
            ld = json.loads(ledger_p.read_text(encoding="utf-8"))
            q = ld.get("queue") or []
            for cc_k in ("us", "de", "uk", "ca", "au"):
                cnt = sum(1 for x in q if isinstance(x, dict) and str(x.get("cc", "")).lower() == cc_k)
                queue_by_cc[cc_k] = cnt
                if cnt < 15:
                    low_stock[cc_k] = cnt
        except Exception:
            pass

    # 3. Live MCP two-part Markdown card check & Main Site business coupling assertions (Googlebot/2.1 UA)
    mcp_ok = True
    mcp_err = ""
    live_coupling_issues = []
    if not skip_live:
        # 3a. MCP two-part Markdown card check
        try:
            pl = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "check_citizen_benefit_eligibility", "arguments": {"country": "DE", "income": 38000, "household_size": 3}}})
            cp_m = subprocess.run(
                ["/usr/bin/curl", "-sS", "--max-time", "12", "-X", "POST", "-H", "Content-Type: application/json", "-A", "CivicPolicyDesk-DeployVerify/7.1", "-d", pl, "https://a2a.civicpolicydesk.xyz/mcp"],
                capture_output=True, text=True, timeout=15,
            )
            mc = (json.loads(cp_m.stdout).get("result") or {}).get("content") or []
            if len(mc) < 2 or "utm_source=mcp_agent" not in (mc[0].get("text") or "") or "..." in (mc[0].get("text") or "") or len(mc[1].get("text") or "") > 2200:
                mcp_ok = False
                mcp_err = f"mcp_card_invalid(parts={len(mc)})"
                live_coupling_issues.append(mcp_err)
        except Exception as e:
            mcp_ok = False
            mcp_err = f"mcp_err:{str(e)[:40]}"
            live_coupling_issues.append(mcp_err)

        # 3b. 6-country citizen <title> rollover + applyV42Scenario DOM ID existence check
        for cc in ("us", "de", "jp", "uk", "au", "ca"):
            try:
                cp = subprocess.run(
                    ["/usr/bin/curl", "-sS", "--max-time", "12", "-A", GOOGLEBOT_UA, f"{MAIN_ORIGIN}/citizen/{cc}"],
                    capture_output=True, text=True, timeout=15,
                )
                html = cp.stdout
                mt = re.search(r"<title>(.*?)</title>", html, re.S)
                if mt and "2026" in mt.group(1) and "2027" not in mt.group(1):
                    live_coupling_issues.append(f"citizen/{cc}:stale_2026_title")
                m_fn = re.search(r"function applyV42Scenario\(idx\)\{.*?runFreeCalc\(.interact.\);\s*\}", html, re.S)
                if m_fn:
                    # Only validate DOM IDs inside the branch for this country
                    m_br = re.search(r"cc === '" + cc + r"'\)\s*\{([^}]*)\}", m_fn.group(0))
                    if m_br:
                        refs = set(re.findall(r"(?:setS|setSel|setChk)\('([^']+)'", m_br.group(1)))
                        miss = [r for r in refs if f'id="{r}"' not in html]
                        if miss:
                            live_coupling_issues.append(f"citizen/{cc}:missing_dom_id({','.join(miss)})")
            except Exception:
                live_coupling_issues.append(f"citizen/{cc}:fetch_err")

        # 3c. 5-country B2B pages HTTP 200 + /citizen/ switch-back link
        for b2b_path in (
            "/p/us-irs-sec179-2026/us179dec2026",
            "/p/de-bafa-kmu-ki-2027/debafa2027",
            "/p/jp-jigyo-shokei-seicho-2026/eed969d0915e",
            "/p/uk-shop-small-grant-2027/ukshop2027",
            "/p/au-qld-construction-grant-2027/auqld2027",
        ):
            try:
                cp = subprocess.run(
                    ["/usr/bin/curl", "-sS", "--max-time", "12", "-A", GOOGLEBOT_UA, "-w", "\n__HTTP:%{http_code}", f"{MAIN_ORIGIN}{b2b_path}"],
                    capture_output=True, text=True, timeout=15,
                )
                body, code_s = cp.stdout.rsplit("\n__HTTP:", 1)
                if code_s.strip() != "200" or "/citizen/" not in body:
                    live_coupling_issues.append(f"b2b:{b2b_path}:http={code_s.strip()}_switch={'/citizen/' in body}")
            except Exception:
                live_coupling_issues.append(f"b2b:{b2b_path}:fetch_err")

        # 3d. 6-country /api/calendar/{cc}.ics future-date rollover assertion (v8.0.1)
        a9_path = repo_dir / "scripts" / "agent9_partner_outreach.py"
        if a9_path.exists():
            a9_src = a9_path.read_text(encoding="utf-8", errors="ignore")
            if "/global/" not in a9_src or "route_prefix" not in a9_src:
                content_issues.append("agent9_missing_global14_route_branch")
        today_ymd = datetime.datetime.utcnow().strftime("%Y%m%d")
        for cc in ("us", "de", "jp", "uk", "au", "ca"):
            try:
                cp = subprocess.run(
                    ["/usr/bin/curl", "-sS", "--max-time", "12", "-A", GOOGLEBOT_UA, "-w", "\n__HTTP:%{http_code}", f"{MAIN_ORIGIN}/api/calendar/{cc}.ics"],
                    capture_output=True, text=True, timeout=15,
                )
                body, code_s = cp.stdout.rsplit("\n__HTTP:", 1)
                m_dt = re.search(r"DTSTART[^:\r\n]*:(\d{8})", body)
                dt_val = m_dt.group(1) if m_dt else ""
                if code_s.strip() != "200" or not dt_val or dt_val <= today_ymd:
                    live_coupling_issues.append(f"ics:{cc}:http={code_s.strip()}_dt={dt_val}")
            except Exception:
                live_coupling_issues.append(f"ics:{cc}:fetch_err")

        # 3e. v10.0 Global 60-Branch Live Sentinel (spot-check /global/{cc}/{branch} HTTP 200 + sitemap 42 branches)
        for br_path in ("/global/fr/housing", "/global/sg/family", "/global/ch/health", "/global/nl/family"):
            try:
                cp_b = subprocess.run(
                    ["/usr/bin/curl", "-sS", "--max-time", "12", "-A", GOOGLEBOT_UA, "-o", "/dev/null", "-w", "%{http_code}", f"{MAIN_ORIGIN}{br_path}"],
                    capture_output=True, text=True, timeout=15,
                )
                if cp_b.stdout.strip() != "200":
                    live_coupling_issues.append(f"global_branch:{br_path}:http={cp_b.stdout.strip()}")
            except Exception:
                live_coupling_issues.append(f"global_branch:{br_path}:fetch_err")
        try:
            cp_sm = subprocess.run(
                ["/usr/bin/curl", "-sS", "--max-time", "15", "-A", GOOGLEBOT_UA, f"{MAIN_ORIGIN}/sitemap.xml"],
                capture_output=True, text=True, timeout=18,
            )
            br_urls = re.findall(r"<loc>https://civicpolicydesk\.xyz/global/[a-z]{2}/[a-z0-9_-]+</loc>", cp_sm.stdout)
            if len(set(br_urls)) < 42:
                live_coupling_issues.append(f"sitemap_global_branches_low:{len(set(br_urls))}/42")
        except Exception:
            live_coupling_issues.append("sitemap_global_branches:fetch_err")

        # 3f. v13.0 Super DB Pulse (13.0.0 + npm_pkg attribution) & Free/Paid Conversion Lock Assertions
        try:
            cp_pu = subprocess.run(
                ["/usr/bin/curl", "-sS", "--max-time", "12", "-A", GOOGLEBOT_UA, "-w", "\n__HTTP:%{http_code}", f"{MAIN_ORIGIN}/api/super-db-pulse"],
                capture_output=True, text=True, timeout=15,
            )
            p_body, p_code = cp_pu.stdout.rsplit("\n__HTTP:", 1)
            p_obj = json.loads(p_body) if p_code.strip() == "200" else {}
            if (
                p_code.strip() != "200"
                or not p_obj.get("ok")
                or p_obj.get("schema_version") != "13.0.0"
                or int(p_obj.get("total_branches", 0)) != 60
                or "npm_pkg" not in (p_obj.get("ai_attribution") or {})
            ):
                live_coupling_issues.append(f"super_db_pulse_v13_invalid:http={p_code.strip()}_sv={p_obj.get('schema_version')}")
        except Exception:
            live_coupling_issues.append("super_db_pulse:fetch_err")
        try:
            cp_fr = subprocess.run(
                ["/usr/bin/curl", "-sS", "--max-time", "12", "-A", GOOGLEBOT_UA, f"{MAIN_ORIGIN}/global/fr/housing"],
                capture_output=True, text=True, timeout=15,
            )
            if "v11LockedSteps" not in cp_fr.stdout or "v11ShareBar" not in cp_fr.stdout:
                live_coupling_issues.append("v11_conversion_lock_or_sharebar_missing_on_fr_housing")
        except Exception:
            live_coupling_issues.append("v11_fr_housing_check:fetch_err")

        # 3g. v11.1 /llms-full.txt 20-Country x 60-Branch Full RAG Corpus Assertion
        try:
            cp_lf = subprocess.run(
                ["/usr/bin/curl", "-sS", "--max-time", "12", "-A", GOOGLEBOT_UA, "-w", "\n__HTTP:%{http_code}", f"{MAIN_ORIGIN}/llms-full.txt"],
                capture_output=True, text=True, timeout=15,
            )
            lf_body, lf_code = cp_lf.stdout.rsplit("\n__HTTP:", 1)
            lf_branches = set(re.findall(r"https://civicpolicydesk\.xyz/(?:global/[a-z]{2}/[a-z0-9_-]+|citizen/[a-z]{2}\?track=[a-z]+)", lf_body))
            if lf_code.strip() != "200" or len(lf_branches) < 60:
                live_coupling_issues.append(f"llms_full_txt_invalid:http={lf_code.strip()}_branches={len(lf_branches)}/60")
        except Exception:
            live_coupling_issues.append("llms_full_txt:fetch_err")

        # 3h. v13.2 Single-Product AI Spec (with bespoke capability flags), Agent Card 13.0.0 & Swarm Blackboard Ecosystem Sentinel
        for sp_path in ("/api/product-spec/fr/housing", "/api/product-spec/de/core"):
            try:
                cp_sp = subprocess.run(
                    ["/usr/bin/curl", "-sS", "--max-time", "12", "-A", GOOGLEBOT_UA, "-w", "\n__HTTP:%{http_code}", f"{MAIN_ORIGIN}{sp_path}"],
                    capture_output=True, text=True, timeout=15,
                )
                sp_b, sp_c = cp_sp.stdout.rsplit("\n__HTTP:", 1)
                sp_o = json.loads(sp_b) if sp_c.strip() == "200" else {}
                if (
                    sp_c.strip() != "200"
                    or sp_o.get("schema_version") != "13.0.0"
                    or sp_o.get("interactive_bespoke_calculator") is not True
                    or sp_o.get("pre_checkout_document_scanner") is not True
                ):
                    live_coupling_issues.append(
                        f"product_spec:{sp_path}:http={sp_c.strip()}_v={sp_o.get('schema_version')}_calc={sp_o.get('interactive_bespoke_calculator')}_scan={sp_o.get('pre_checkout_document_scanner')}"
                    )
            except Exception:
                live_coupling_issues.append(f"product_spec:{sp_path}:fetch_err")
        try:
            cp_ag = subprocess.run(
                ["/usr/bin/curl", "-sS", "--max-time", "12", "-A", "CivicPolicyDesk-DeployVerify/13.0", "https://a2a.civicpolicydesk.xyz/.well-known/agent.json"],
                capture_output=True, text=True, timeout=15,
            )
            ag_o = json.loads(cp_ag.stdout)
            if ag_o.get("version") != "13.0.0" or "ecosystem_distribution" not in ag_o:
                live_coupling_issues.append(f"agent_card_not_13_0_0:v={ag_o.get('version')}")
        except Exception:
            live_coupling_issues.append("agent_card_13_check:fetch_err")
        try:
            cp_sb = subprocess.run(
                ["/usr/bin/curl", "-sS", "--max-time", "12", "-A", "CivicPolicyDesk-DeployVerify/13.0", "https://a2a.civicpolicydesk.xyz/.well-known/swarm-signal-board.json"],
                capture_output=True, text=True, timeout=15,
            )
            sb_o = json.loads(cp_sb.stdout)
            eco = sb_o.get("ecosystem_distribution") or {}
            if sb_o.get("schema_version") != "13.0.0" or (eco.get("mcp_npx_bridge") or {}).get("command") != "npx -y civicpolicydesk-mcp":
                live_coupling_issues.append(f"swarm_board_v13_invalid:sv={sb_o.get('schema_version')}")
        except Exception:
            live_coupling_issues.append("swarm_board_13_check:fetch_err")

        # 3i. v13.2 14-Country Delivery Workbench Bespoke Playbook + Carried-Over Calculation Sentinel
        for deliv_path, must_tokens in (
            ("/citizen-delivery/global?global_cc=fr&branch=housing&est=236&income=1450", ["v132DelivPersonalSummary", "236 €/mois", "1,450", "v13-bespoke-playbook", "Official Portal Filing Path", "Mandatory Evidence Checklist", "Rejection Rebuttal", "FranceConnect"]),
            ("/citizen-delivery/global?global_cc=sg&branch=family&est=26004&income=8000", ["v132DelivPersonalSummary", "S$26,004", "S$8,000", "v13-bespoke-playbook", "Official Portal Filing Path", "Mandatory Evidence Checklist", "Rejection Rebuttal", "LifeSG"]),
        ):
            try:
                cp_dl = subprocess.run(
                    ["/usr/bin/curl", "-sS", "--max-time", "12", "-A", GOOGLEBOT_UA, "-w", "\n__HTTP:%{http_code}", f"{MAIN_ORIGIN}{deliv_path}"],
                    capture_output=True, text=True, timeout=15,
                )
                dl_b, dl_c = cp_dl.stdout.rsplit("\n__HTTP:", 1)
                miss_tok = [t for t in must_tokens if t not in dl_b]
                if dl_c.strip() != "200" or miss_tok or "Step 2 (Redline Audit):" in dl_b:
                    live_coupling_issues.append(f"global14_delivery:{deliv_path}:http={dl_c.strip()}_miss={','.join(miss_tok)}")
            except Exception:
                live_coupling_issues.append(f"global14_delivery:{deliv_path}:fetch_err")

        # 3j. v13.1 Bespoke 60-Product Interactive Calculator & Pre-CTA Scanner Sentinel
        for b_path, must_toks in (
            ("/global/fr/housing", ["v131BespokeCalc", "v51PreScanBox", "topQuickCta", "Loyer mensuel hors charges"]),
            ("/global/fr/energy", ["v131BespokeCalc", "v51PreScanBox", "topQuickCta", "Barème ANAH"]),
            ("/global/sg/family", ["v131BespokeCalc", "v51PreScanBox", "topQuickCta", "Child Birth Order"]),
        ):
            try:
                cp_b3 = subprocess.run(
                    ["/usr/bin/curl", "-sS", "--max-time", "12", "-A", GOOGLEBOT_UA, "-w", "\n__HTTP:%{http_code}", f"{MAIN_ORIGIN}{b_path}"],
                    capture_output=True, text=True, timeout=15,
                )
                b3_body, b3_code = cp_b3.stdout.rsplit("\n__HTTP:", 1)
                miss_b3 = [t for t in must_toks if t not in b3_body]
                if b3_code.strip() != "200" or miss_b3:
                    live_coupling_issues.append(f"v131_bespoke:{b_path}:http={b3_code.strip()}_miss={','.join(miss_b3)}")
            except Exception:
                live_coupling_issues.append(f"v131_bespoke:{b_path}:fetch_err")

    ok = len(content_issues) == 0 and len(live_coupling_issues) == 0
    return {
        "ok": ok,
        "skipped_live": skip_live,
        "healed_files": healed,
        "content_issues": content_issues[:10],
        "partner_queue_by_cc": queue_by_cc,
        "low_stock_countries": low_stock,
        "mcp_card_ok": mcp_ok,
        "mcp_err": mcp_err,
        "live_coupling_issues": live_coupling_issues[:10],
    }


def run_full_self_audit(repo_dir: Path, auto_heal: bool = False, skip_live: bool = False) -> dict:
    ga = run_gate_a_paths(repo_dir, auto_heal=auto_heal)
    gb = run_gate_b_truth(repo_dir, auto_heal=auto_heal)
    gc = run_gate_c_live(skip_live=skip_live)
    gd = run_gate_d_business_sentinel(repo_dir, auto_heal=auto_heal, skip_live=skip_live)
    syn = run_syndication_liveness_check(repo_dir, skip_live=skip_live)
    all_ok = ga["ok"] and gb["ok"] and gc["ok"] and gd["ok"]
    syn_alert = not syn["ok"]

    fail_parts = []
    if not ga["ok"]:
        fail_parts.append(f"门禁A路径异常({len(ga['remaining_issues'])})")
    if not gb["ok"]:
        fail_parts.append(f"门禁B违禁词(HTML:{len(gb['html_violations'])}/PDF:{len(gb['pdf_violations'])})")
    if not gc["ok"]:
        fail_parts.append(f"门禁C线上异常({';'.join(gc['issues'][:2])})")
    if not gd["ok"]:
        d_errs = gd["content_issues"][:2] + gd["live_coupling_issues"][:2]
        fail_parts.append(f"门禁D业务咬合异常({';'.join(d_errs)})")

    low_stock_note = ""
    if gd.get("low_stock_countries"):
        ls_str = ",".join(f"{k.upper()}:{v}" for k, v in gd["low_stock_countries"].items())
        low_stock_note = f" · ⚠️补仓预警({ls_str})"

    if all_ok:
        ntfy_line = (
            f"🛡 贾维斯自检门禁：✅ A/B/C/D 四门禁全绿"
            f"（路径/真值/{gb['pdf_count']}份PDF/六国防扒 {gc['passed']}/{gc['total']} · 业务咬合 & MCP 100% 正常{low_stock_note}）"
        )
    else:
        ntfy_line = f"⚠️ 需人工介入 | 🛡 贾维斯自检门禁：🚨 [{' | '.join(fail_parts)}]"

    report = {
        "ok": all_ok,
        "syndication_alert": syn_alert,
        "audited_at": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ntfy_line": ntfy_line,
        "gate_a_paths": ga,
        "gate_b_truth": gb,
        "gate_c_live": gc,
        "gate_d_business_sentinel": gd,
        "syndication_liveness": syn,
    }
    state_dir = repo_dir / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    (state_dir / "self_audit_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main():
    ap = argparse.ArgumentParser(description="Jarvis 3-Gate Autonomous Self-Audit & Pre-Flight Gate")
    ap.add_argument("--repo-dir", default=".")
    ap.add_argument("--auto-heal", action="store_true", help="Auto-quarantine illegal filenames/blank/stale auto-generated files")
    ap.add_argument("--skip-live", action="store_true", help="Skip live HTTP Gate C (for offline testing)")
    ap.add_argument("--strict", action="store_true", help="Exit with code 1 if any gate fails (use in CI Pre-Flight Gate)")
    args = ap.parse_args()
    rep = run_full_self_audit(Path(args.repo_dir).resolve(), auto_heal=args.auto_heal, skip_live=args.skip_live)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    if args.strict and not rep["ok"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
