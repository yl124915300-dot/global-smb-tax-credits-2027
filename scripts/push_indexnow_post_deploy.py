#!/usr/bin/env python3
"""
Post-Deploy IndexNow Batch Submitter for GitHub Pages (yl124915300-dot.github.io/global-smb-tax-credits-2027)
- Runs AFTER `git push` succeeds so GitHub Pages serves the newly published b2c-*.html guides.
- Ensures the 32-char IndexNow verification key file exists under docs/<INDEXNOW_KEY>.txt.
- Submits newly added/changed docs/guides/*.html URLs (plus homepage & sitemap) to api.indexnow.org & bing.com/indexnow.
- Strictly non-blocking: logs any transient error and exits 0 so the main swarm workflow never fails.
"""
import argparse
import json
import subprocess
import time
import urllib.request
from pathlib import Path

INDEXNOW_KEY = "a7f9c3e1b4d820569a1f4c7e2b8d3065"
ENDPOINTS = [
    "https://api.indexnow.org/indexnow",
    "https://www.bing.com/indexnow",
]


def ensure_key_file(docs_dir: Path) -> Path:
    key_path = docs_dir / f"{INDEXNOW_KEY}.txt"
    if not key_path.exists() or key_path.read_text(encoding="utf-8").strip() != INDEXNOW_KEY:
        key_path.write_text(INDEXNOW_KEY, encoding="utf-8")
    return key_path


def collect_target_urls(repo_dir: Path, pages_origin: str, max_urls: int = 30) -> list:
    urls = []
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
                    urls.append(f"{pages_origin}/{rel}")
    except Exception:
        pass

    if not urls:
        guides_dir = repo_dir / "docs" / "guides"
        if guides_dir.exists():
            recent = sorted(guides_dir.glob("b2c-*.html"), key=lambda p: p.stat().st_mtime, reverse=True)[:10]
            for p in recent:
                urls.append(f"{pages_origin}/guides/{p.name}")

    urls.append(f"{pages_origin}/")
    return list(dict.fromkeys(urls))[:max_urls]


def submit_indexnow(host: str, key_location: str, url_list: list) -> list:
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
                    "User-Agent": "CivicPolicyDesk-IndexNow/1.0",
                },
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                code = resp.getcode()
                results.append({"endpoint": ep, "http": code, "ok": code in (200, 202), "submitted": len(url_list)})
        except Exception as exc:
            results.append({"endpoint": ep, "http": 0, "ok": False, "error": str(exc)[:120]})
    return results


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
    "https://civicpolicydesk.xyz/p/us-irs-sec179-2026",
    "https://civicpolicydesk.xyz/p/de-bafa-kmu-ki-2027",
    "https://civicpolicydesk.xyz/p/jp-jigyo-shokei-seicho-2026",
    "https://civicpolicydesk.xyz/p/uk-shop-small-grant-2027",
    "https://civicpolicydesk.xyz/p/au-qld-construction-grant-2027",
    "https://civicpolicydesk.xyz/llms.txt",
    "https://civicpolicydesk.xyz/sitemap.xml",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-dir", default=".")
    ap.add_argument("--gh-user", default="yl124915300-dot")
    ap.add_argument("--gh-repo", default="global-smb-tax-credits-2027")
    ap.add_argument("--wait-sec", type=int, default=0)
    args = ap.parse_args()

    repo_dir = Path(args.repo_dir).resolve()
    ensure_key_file(repo_dir / "docs")
    pages_origin = f"https://{args.gh_user}.github.io/{args.gh_repo}"
    host = f"{args.gh_user}.github.io"
    key_location = f"{pages_origin}/{INDEXNOW_KEY}.txt"

    if args.wait_sec > 0:
        time.sleep(args.wait_sec)

    urls = collect_target_urls(repo_dir, pages_origin)
    res_pages = submit_indexnow(host, key_location, urls)
    res_main = submit_indexnow(MAIN_SITE_HOST, f"https://{MAIN_SITE_HOST}/{INDEXNOW_KEY}.txt", MAIN_SITE_CORE_URLS)
    print(json.dumps({
        "pages": {"key_location": key_location, "urls_count": len(urls), "results": res_pages},
        "main_site": {"host": MAIN_SITE_HOST, "urls_count": len(MAIN_SITE_CORE_URLS), "results": res_main},
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
