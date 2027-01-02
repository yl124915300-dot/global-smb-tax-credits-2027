#!/usr/bin/env python3
"""
Post-Deploy IndexNow White-Hat Drip-Queue Submitter (v5.1)
==========================================================
- Submits 150–200 unsubmitted URLs per 6-hour run (white-hat anti-spam pacing)
  using a persistent ledger `state/indexnow_pushed_ledger.json` so 1,000+ pages
  get cleanly indexed over ~30 hours without triggering bulk-submission throttling.
- Always includes core main-site `civicpolicydesk.xyz` routes (all 17 citizen tracks + B2B).
- Optionally submits the Cloudflare Pages mirror host when `--cf-pages-host` is set.
- Strictly non-blocking: exits 0 even on transient network errors.
"""
import argparse
import datetime
import json
import re
import subprocess
import time
import urllib.request
from pathlib import Path

INDEXNOW_KEY = "a7f9c3e1b4d820569a1f4c7e2b8d3065"
ENDPOINTS = [
    "https://api.indexnow.org/indexnow",
    "https://www.bing.com/indexnow",
    "https://yandex.com/indexnow",
]

MAIN_SITE_HOST = "civicpolicydesk.xyz"
MAIN_SITE_CORE_URLS = [
    "https://civicpolicydesk.xyz/",
    "https://civicpolicydesk.xyz/citizen/us",
    "https://civicpolicydesk.xyz/citizen/de",
    "https://civicpolicydesk.xyz/citizen/jp",
    "https://civicpolicydesk.xyz/citizen/uk",
    "https://civicpolicydesk.xyz/citizen/au",
    "https://civicpolicydesk.xyz/citizen/ca",
    "https://civicpolicydesk.xyz/citizen/us?track=life",
    "https://civicpolicydesk.xyz/citizen/de?track=life",
    "https://civicpolicydesk.xyz/citizen/jp?track=life",
    "https://civicpolicydesk.xyz/citizen/uk?track=life",
    "https://civicpolicydesk.xyz/citizen/au?track=life",
    "https://civicpolicydesk.xyz/citizen/us?track=admin",
    "https://civicpolicydesk.xyz/citizen/de?track=admin",
    "https://civicpolicydesk.xyz/citizen/jp?track=admin",
    "https://civicpolicydesk.xyz/citizen/uk?track=admin",
    "https://civicpolicydesk.xyz/citizen/au?track=admin",
    "https://civicpolicydesk.xyz/citizen/ca?track=admin",
    "https://civicpolicydesk.xyz/p/us-irs-sec179-2026",
    "https://civicpolicydesk.xyz/p/de-bafa-kmu-ki-2027",
    "https://civicpolicydesk.xyz/p/jp-jigyo-shokei-seicho-2026",
    "https://civicpolicydesk.xyz/p/uk-shop-small-grant-2027",
    "https://civicpolicydesk.xyz/p/au-qld-construction-grant-2027",
    "https://civicpolicydesk.xyz/llms.txt",
    "https://civicpolicydesk.xyz/llms-full.txt",
    "https://civicpolicydesk.xyz/api/ai-citations.json",
    "https://civicpolicydesk.xyz/sitemap.xml",
]


def ensure_key_file(docs_dir: Path) -> Path:
    key_path = docs_dir / f"{INDEXNOW_KEY}.txt"
    if not key_path.exists() or key_path.read_text(encoding="utf-8").strip() != INDEXNOW_KEY:
        key_path.write_text(INDEXNOW_KEY, encoding="utf-8")
    return key_path


def collect_whitehat_batch(repo_dir: Path, pages_origin: str, batch_size: int = 180) -> tuple[list[str], dict]:
    ledger_path = repo_dir / "state" / "indexnow_pushed_ledger.json"
    pushed: dict[str, str] = {}
    if ledger_path.exists():
        try:
            pushed = json.loads(ledger_path.read_text(encoding="utf-8")).get("pushed_urls") or {}
        except Exception:
            pushed = {}

    # Priority 1: Freshly added/modified guides in latest commit
    priority_urls: list[str] = []
    try:
        cp = subprocess.run(
            ["git", "-C", str(repo_dir), "diff", "--name-only", "HEAD~1", "HEAD"],
            capture_output=True, text=True, timeout=10,
        )
        if cp.returncode == 0:
            for line in cp.stdout.splitlines():
                line = line.strip()
                if line.startswith("docs/guides/") and line.endswith(".html"):
                    rel = line[len("docs/"):]
                    priority_urls.append(f"{pages_origin}/{rel}")
    except Exception:
        pass

    # Priority 2: Unpushed guides in docs/guides/ (prioritize US/JP/DE hotspots first)
    guides_dir = repo_dir / "docs" / "guides"
    all_guide_urls: list[str] = []
    if guides_dir.exists():
        def _rank(p: Path):
            n = p.name.lower()
            if "-us-" in n:
                return (0, n)
            if "-jp-" in n:
                return (1, n)
            if "-de-" in n:
                return (2, n)
            if "-ca-" in n:
                return (3, n)
            if "-uk-" in n:
                return (4, n)
            return (5, n)

        for p in sorted(guides_dir.glob("*.html"), key=_rank):
            u = f"{pages_origin}/guides/{p.name}"
            all_guide_urls.append(u)

    unpushed = [u for u in all_guide_urls if u not in pushed]
    batch: list[str] = []
    for u in priority_urls + unpushed:
        if u not in batch:
            batch.append(u)
        if len(batch) >= batch_size:
            break

    # Always include hub homepage, GEO benchmark page, Queen Swarm signal board & sitemap
    for core_u in (
        f"{pages_origin}/",
        f"{pages_origin}/geo-statutory-benchmarks-2027.html",
        f"{pages_origin}/swarm-signal-board.html",
        f"{pages_origin}/sitemap.xml",
    ):
        if core_u not in batch:
            batch.append(core_u)

    meta = {
        "total_guides": len(all_guide_urls),
        "previously_pushed": len(pushed),
        "remaining_after_batch": max(0, len(unpushed) - len([u for u in batch if u in unpushed])),
        "pushed_dict": pushed,
        "ledger_path": ledger_path,
    }
    return batch, meta


def collect_main_site_sitemap_urls() -> list[str]:
    """Fetch live https://civicpolicydesk.xyz/sitemap.xml (Googlebot UA) and merge with core routes."""
    merged: list[str] = list(MAIN_SITE_CORE_URLS)
    seen = set(merged)
    xml = ""
    ua = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
    try:
        req = urllib.request.Request(f"https://{MAIN_SITE_HOST}/sitemap.xml", headers={"User-Agent": ua})
        with urllib.request.urlopen(req, timeout=15) as resp:
            xml = resp.read().decode("utf-8", errors="ignore")
    except Exception:
        try:
            xml = subprocess.check_output(
                ["curl", "-sS", "--max-time", "15", "-A", ua, f"https://{MAIN_SITE_HOST}/sitemap.xml"],
                text=True, timeout=20,
            )
        except Exception:
            xml = ""
    for loc in re.findall(r"<loc>\s*(https?://[^<\s]+)\s*</loc>", xml, flags=re.I):
        u = loc.strip()
        if u.startswith(f"https://{MAIN_SITE_HOST}/") and u not in seen:
            seen.add(u)
            merged.append(u)
    return merged


def submit_indexnow(host: str, key_location: str, url_list: list) -> list:
    if not url_list:
        return []
    payload = json.dumps({
        "host": host,
        "key": INDEXNOW_KEY,
        "keyLocation": key_location,
        "urlList": url_list,
    }).encode("utf-8")
    results = []
    for ep in ENDPOINTS:
        try:
            req = urllib.request.Request(
                ep,
                data=payload,
                method="POST",
                headers={
                    "Content-Type": "application/json; charset=utf-8",
                    "User-Agent": "CivicPolicyDesk-IndexNow/5.1",
                },
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                code = resp.getcode()
                results.append({"endpoint": ep, "http": code, "ok": code in (200, 202), "submitted": len(url_list)})
        except Exception as exc:
            results.append({"endpoint": ep, "http": 0, "ok": False, "error": str(exc)[:120]})
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-dir", default=".")
    ap.add_argument("--gh-user", default="yl124915300-dot")
    ap.add_argument("--gh-repo", default="global-smb-tax-credits-2027")
    ap.add_argument("--batch-size", type=int, default=180)
    ap.add_argument("--wait-sec", type=int, default=0)
    args = ap.parse_args()

    repo_dir = Path(args.repo_dir).resolve()
    ensure_key_file(repo_dir / "docs")
    pages_origin = f"https://{args.gh_user}.github.io/{args.gh_repo}"
    host = f"{args.gh_user}.github.io"
    key_location = f"{pages_origin}/{INDEXNOW_KEY}.txt"

    if args.wait_sec > 0:
        time.sleep(args.wait_sec)

    urls, meta = collect_whitehat_batch(repo_dir, pages_origin, batch_size=args.batch_size)
    res_pages = submit_indexnow(host, key_location, urls)
    main_urls = collect_main_site_sitemap_urls()
    res_main = submit_indexnow(MAIN_SITE_HOST, f"https://{MAIN_SITE_HOST}/{INDEXNOW_KEY}.txt", main_urls)

    # Record pushed URLs in white-hat ledger if at least one endpoint accepted
    if any(r.get("ok") for r in res_pages):
        now_iso = datetime.datetime.utcnow().isoformat() + "Z"
        pushed = meta["pushed_dict"]
        for u in urls:
            pushed[u] = now_iso
        meta["ledger_path"].parent.mkdir(parents=True, exist_ok=True)
        meta["ledger_path"].write_text(json.dumps({
            "updated_at": now_iso,
            "total_pushed": len(pushed),
            "total_guides": meta["total_guides"],
            "remaining": meta["remaining_after_batch"],
            "pushed_urls": pushed,
        }, indent=2, ensure_ascii=False), encoding="utf-8")

    print(json.dumps({
        "pages": {
            "key_location": key_location,
            "batch_submitted": len(urls),
            "total_guides": meta["total_guides"],
            "remaining_in_queue": meta["remaining_after_batch"],
            "results": res_pages,
        },
        "main_site": {"host": MAIN_SITE_HOST, "urls_count": len(main_urls), "results": res_main},
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
