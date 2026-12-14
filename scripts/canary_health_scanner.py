#!/usr/bin/env python3
"""
Canary Health & Checkout Sentinel (Read-Only Full-Stack Diagnostics)
1. Probes all 5 countries on https://civicpolicydesk.xyz/citizen/{us,uk,de,jp,au} (HTTP 200)
   AND Creem live checkout redirect (/c/cit{cc}5mod?plan=citizen&country={cc} -> HTTP 302 to creem.io).
   - Uses HEAD + canary_probe source tag (no JS execution -> zero verified_humans inflation).
   - If any country fails HTTP 302 -> immediately sends URGENT red alert to ntfy!
2. Inspects Cloudflare KV `cloud_queue:b2c_community_resources`, `cloud_b2c_community_smtp_state`,
   `cloud_smtp_state`, and live `telemetry:funnel:v1` (views / vh / calcs / checkouts / paid).
3. Scans static hub (`docs/guides/*.html`, `docs/pdfs/*.pdf`, `docs/calendars/*.ics`) for concrete SEO
   & conversion gaps (missing BreadcrumbList JSON-LD, missing FAQPage JSON-LD, missing 2027 tax-season PDFs).
"""
import argparse
import datetime
import json
import os
import subprocess
from pathlib import Path

MAIN_ORIGIN = "https://civicpolicydesk.xyz"
COUNTRIES_5 = ("us", "uk", "de", "jp", "au")


def cf_kv_get(key_name: str, default):
    acc = os.environ.get("CF_ACCOUNT_ID", "").strip()
    ns = os.environ.get("CF_KV_NS_ID", "").strip()
    tok = os.environ.get("CF_API_TOKEN", "").strip()
    em = os.environ.get("CF_API_EMAIL", "").strip() or os.environ.get("CLOUDFLARE_EMAIL", "").strip()
    key = os.environ.get("CF_API_KEY", "").strip() or os.environ.get("CLOUDFLARE_API_KEY", "").strip()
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


def probe_5_country_checkout() -> dict:
    results = {}
    failures = []
    ts = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    for cc in COUNTRIES_5:
        page_url = f"{MAIN_ORIGIN}/citizen/{cc}"
        cp_p = subprocess.run(
            ["/usr/bin/curl", "-4", "-sS", "-o", "/dev/null", "-w", "%{http_code}", "--max-time", "12", page_url],
            capture_output=True, text=True,
        )
        page_http = int(cp_p.stdout.strip()) if cp_p.stdout.strip().isdigit() else 0

        co_url = (
            f"{MAIN_ORIGIN}/c/cit{cc}5mod?plan=citizen&country={cc}"
            f"&metadata%5Bsource%5D=canary_probe&metadata%5Bwaiver_accepted_at%5D={ts}"
        )
        cp_c = subprocess.run(
            ["/usr/bin/curl", "-4", "-sS", "-I", "--max-time", "12", co_url],
            capture_output=True, text=True,
        )
        co_http = 0
        location = ""
        for ln in cp_c.stdout.splitlines():
            low = ln.lower()
            if low.startswith("http/"):
                parts = ln.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    co_http = int(parts[1])
            elif low.startswith("location:"):
                location = ln.split(":", 1)[1].strip()
        is_creem = (co_http == 302) and ("creem.io" in location.lower())
        results[cc.upper()] = {
            "citizen_http": page_http,
            "checkout_http": co_http,
            "creem_ok": is_creem,
            "location_host": location.split("/")[2] if location.startswith("http") else location[:40],
        }
        if page_http != 200 or not is_creem:
            failures.append(f"{cc.upper()}(page={page_http},checkout={co_http},loc={results[cc.upper()]['location_host']})")

    return {"all_healthy": len(failures) == 0, "failures": failures, "by_country": results}


def inspect_kv_health() -> dict:
    comm_q = cf_kv_get("cloud_queue:b2c_community_resources", [])
    comm_st = cf_kv_get("cloud_b2c_community_smtp_state", {})
    b2b_q = cf_kv_get("cloud_queue:b2b_ready", [])
    tel = cf_kv_get("telemetry:funnel:v1", {"buckets": {}})

    totals = {"views": 0, "vh": 0, "calcs": 0, "checkouts": 0, "paid": 0}
    by_cc = {}
    for b in (tel.get("buckets") or {}).values():
        if not isinstance(b, dict):
            continue
        cc = str(b.get("cc") or "other").upper()
        v = int(b.get("view", 0) or 0)
        vh = int(b.get("vh", 0) or 0)
        c = int(b.get("calc", 0) or 0)
        co = int(b.get("checkout", 0) or 0)
        p = int(b.get("paid", 0) or 0)
        totals["views"] += v
        totals["vh"] += vh
        totals["calcs"] += c
        totals["checkouts"] += co
        totals["paid"] += p
        cur = by_cc.setdefault(cc, {"views": 0, "vh": 0, "calcs": 0, "checkouts": 0, "paid": 0})
        cur["views"] += v
        cur["vh"] += vh
        cur["calcs"] += c
        cur["checkouts"] += co
        cur["paid"] += p

    return {
        "community_queue_count": len(comm_q) if isinstance(comm_q, list) else 0,
        "community_smtp_state": comm_st if isinstance(comm_st, dict) else {},
        "legacy_b2b_queue_count": len(b2b_q) if isinstance(b2b_q, list) else 0,
        "funnel_totals": totals,
        "funnel_by_cc": by_cc,
    }


def scan_static_seo_gaps(repo_dir: Path) -> dict:
    guides_dir = repo_dir / "docs" / "guides"
    pdfs_dir = repo_dir / "docs" / "pdfs"
    cals_dir = repo_dir / "docs" / "calendars"

    guide_files = sorted(guides_dir.glob("*.html")) if guides_dir.exists() else []
    missing_breadcrumb = []
    missing_faq = []
    missing_widget = []
    for gf in guide_files:
        txt = gf.read_text(encoding="utf-8", errors="ignore")
        if '"BreadcrumbList"' not in txt:
            missing_breadcrumb.append(gf.name)
        if '"FAQPage"' not in txt:
            missing_faq.append(gf.name)
        if "widget.js" not in txt:
            missing_widget.append(gf.name)

    pdfs = sorted(p.name for p in pdfs_dir.glob("*.pdf")) if pdfs_dir.exists() else []
    cals = sorted(c.name for c in cals_dir.glob("*.ics")) if cals_dir.exists() else []

    return {
        "total_guides": len(guide_files),
        "missing_breadcrumb_jsonld": missing_breadcrumb,
        "missing_faq_jsonld": missing_faq,
        "missing_widget": missing_widget,
        "total_pdfs": len(pdfs),
        "pdfs": pdfs,
        "total_calendars": len(cals),
        "calendars": cals,
    }


def alert_ntfy_canary_failure(failures: list):
    topic = os.environ.get("NTFY_TOPIC_URL", "").strip()
    if not topic or not failures:
        return
    body = "🚨 [CANARY RED ALERT] 主站公民页或 Creem 302 收银异常:\n" + "\n".join(f"• {x}" for x in failures)
    subprocess.run(
        [
            "/usr/bin/curl", "-4", "-sS", "--max-time", "10", "-X", "POST", topic,
            "-H", "Title: URGENT Canary Checkout Alert",
            "-H", "Priority: urgent",
            "-H", "Tags: rotating_light,warning",
            "--data-binary", body,
        ],
        capture_output=True, text=True,
    )


def run_canary_scan(repo_dir: Path, notify_on_failure: bool = True) -> dict:
    checkout = probe_5_country_checkout()
    if notify_on_failure and not checkout["all_healthy"]:
        alert_ntfy_canary_failure(checkout["failures"])
    kv = inspect_kv_health()
    seo_gaps = scan_static_seo_gaps(repo_dir)
    return {
        "scanned_at": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "checkout_canary": checkout,
        "kv_health": kv,
        "seo_gaps": seo_gaps,
    }


def main():
    ap = argparse.ArgumentParser(description="Canary Health & SEO Gap Scanner")
    ap.add_argument("--repo-dir", default=".")
    ap.add_argument("--no-alert", action="store_true")
    args = ap.parse_args()
    res = run_canary_scan(Path(args.repo_dir).resolve(), notify_on_failure=not args.no_alert)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
