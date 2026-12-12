#!/usr/bin/env python3
"""
Cloud-autonomous Glama.ai listing detector & punkpeye/awesome-mcp-servers PR trigger.
Runs daily inside GitHub Actions (zero local daemons, $0 cost).
- Probes Glama public server URLs.
- Once HTTP 200 is detected:
  1) Auto-injects the Glama badge & MCP Inspector link into README.md & scripts/sync_authority_hub.py.
  2) Sends an ntfy alert with the live Glama URL and 1-click punkpeye PR link.
  3) If GH_CROSS_REPO_TOKEN is configured, automatically opens the punkpeye/awesome-mcp-servers PR.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

CANDIDATE_URLS = [
    "https://glama.ai/mcp/servers/@yl124915300-dot/global-smb-tax-credits-2027",
    "https://glama.ai/mcp/servers/yl124915300-dot/global-smb-tax-credits-2027",
    "https://glama.ai/mcp/servers/@yl124915300-dot/civic-policy-benefit-checker-mcp",
]
PUNKPEYE_COMPARE_URL = (
    "https://github.com/punkpeye/awesome-mcp-servers/compare/"
    "main...yl124915300-dot:awesome-mcp-servers:add-civic-policy-benefit-checker-mcp?expand=1"
)


def probe_http(url: str) -> int:
    try:
        cp = subprocess.run(
            ["/usr/bin/curl", "-4", "-sS", "-o", "/dev/null", "-w", "%{http_code}", "--max-time", "8", url],
            capture_output=True, text=True, timeout=12,
        )
        return int(cp.stdout.strip()) if cp.stdout.strip().isdigit() else 0
    except Exception:
        return 0


def notify_ntfy(title: str, body: str) -> int:
    topic_url = os.environ.get("NTFY_TOPIC_URL", "").strip().strip('"').strip("'")
    if not topic_url.startswith("http"):
        return 0
    cp = subprocess.run(
        [
            "/usr/bin/curl", "-4", "-sS", "--max-time", "10", "-X", "POST", topic_url,
            "-H", f"Title: {title}",
            "-H", "Priority: high",
            "-H", "Tags: rocket,white_check_mark",
            "--data-binary", body,
            "-w", "\n__CODE__:%{http_code}",
        ],
        capture_output=True, text=True,
    )
    if "\n__CODE__:" in cp.stdout:
        _, c = cp.stdout.rsplit("\n__CODE__:", 1)
        return int(c.strip()) if c.strip().isdigit() else 0
    return 0


def main():
    repo_dir = Path(__file__).resolve().parent.parent
    readme = repo_dir / "README.md"
    readme_txt = readme.read_text(encoding="utf-8") if readme.exists() else ""

    if "glama.ai/mcp/servers/" in readme_txt and "/badge" in readme_txt:
        print(json.dumps({"status": "already_injected", "glama_live": True}))
        return

    live_url = None
    for u in CANDIDATE_URLS:
        if probe_http(u) == 200:
            live_url = u
            break

    if not live_url:
        print(json.dumps({"status": "pending_glama_review", "glama_live": False}))
        return

    # 1. Inject Glama badge into README.md & scripts/sync_authority_hub.py
    subprocess.run([sys.executable, str(repo_dir / "scripts" / "inject_glama_badge.py"), live_url], check=True)

    # 2. Optional automated PR creation if cross-repo token is provided
    pr_url = ""
    token = os.environ.get("GH_CROSS_REPO_TOKEN", "").strip()
    if token:
        payload = json.dumps({
            "title": "Add yl124915300-dot/global-smb-tax-credits-2027 MCP server (Finance & Fintech)",
            "head": "yl124915300-dot:add-civic-policy-benefit-checker-mcp",
            "base": "main",
            "body": (
                f"Adds **yl124915300-dot/global-smb-tax-credits-2027** (`civic-policy-benefit-checker-mcp`) under Finance & Fintech.\n\n"
                f"- **Glama Listing & Backlink**: {live_url} (badge added to `README.md`)\n"
                "- **Zero-dependency Python & Node.js MCP server (4 tools)**: US/JP/DE/UK/AU (+CA/SG) 2026-2027 hard-deadline tax credits & government benefits, exact official form codes, cross-policy stacking combos, #1 rejection traps, and RFC 5545 `.ics` 72h calendar alerts."
            ),
        })
        cp = subprocess.run(
            [
                "/usr/bin/curl", "-4", "-sS", "--max-time", "15", "-X", "POST",
                "https://api.github.com/repos/punkpeye/awesome-mcp-servers/pulls",
                "-H", f"Authorization: Bearer {token}",
                "-H", "Accept: application/vnd.github+json",
                "--data-binary", payload,
            ],
            capture_output=True, text=True,
        )
        try:
            pr_url = json.loads(cp.stdout).get("html_url", "")
        except Exception:
            pr_url = ""

    # 3. Notify mobile ntfy
    msg = (
        f"🎉 Glama 已审核通过并上线：{live_url}\n"
        f"✅ 已自动将 Glama 徽章与 MCP Inspector 反链写入 README.md！\n"
        + (f"🚀 已自动提交 punkpeye 99k★ PR：{pr_url}" if pr_url else f"👉 点此一键发出 punkpeye 99k★ PR：{PUNKPEYE_COMPARE_URL}")
    )
    ntfy_http = notify_ntfy("Glama Live! Badge Injected -> Ready for punkpeye 99k PR", msg)
    print(json.dumps({"status": "glama_live_and_injected", "live_url": live_url, "pr_url": pr_url, "ntfy_http": ntfy_http}))


if __name__ == "__main__":
    main()
