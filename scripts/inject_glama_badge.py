#!/usr/bin/env python3
"""
One-command Glama.ai MCP Server badge injector.
Usage:
  python3 scripts/inject_glama_badge.py https://glama.ai/mcp/servers/@yl124915300-dot/global-smb-tax-credits-2027
Injects the official Glama MCP badge & Inspector link into README.md and scripts/sync_authority_hub.py
so punkpeye/awesome-mcp-servers' automated backlink check passes immediately.
"""
import sys
from pathlib import Path


def main():
    if len(sys.argv) < 2 or not sys.argv[1].startswith("https://glama.ai/mcp/servers/"):
        print("Usage: python3 scripts/inject_glama_badge.py https://glama.ai/mcp/servers/<slug>")
        sys.exit(1)
    glama_url = sys.argv[1].strip().rstrip("/")
    badge_md = (
        f"[![CivicPolicyDesk MCP server]({glama_url}/badge)]({glama_url})\n\n"
        f"> 🧪 **Try online without installing**: Browse tools, check quality score, or test live with "
        f"[MCP Inspector on Glama]({glama_url})."
    )
    repo_dir = Path(__file__).resolve().parent.parent
    readme = repo_dir / "README.md"
    txt = readme.read_text(encoding="utf-8")
    if glama_url not in txt:
        anchor = "## 🤖 Connect Your AI Agent (MCP / A2A / Custom GPT OpenAPI)"
        if anchor in txt:
            txt = txt.replace(anchor, anchor + "\n\n" + badge_md, 1)
            readme.write_text(txt, encoding="utf-8")
            print(f"[OK] Injected Glama badge into {readme}")
    else:
        print("[SKIP] Glama badge already present in README.md")

    sync_py = repo_dir / "scripts" / "sync_authority_hub.py"
    stxt = sync_py.read_text(encoding="utf-8")
    if glama_url not in stxt:
        target = '        "## 🤖 Connect Your AI Agent (MCP / A2A / Custom GPT OpenAPI)",'
        replacement = (
            '        "## 🤖 Connect Your AI Agent (MCP / A2A / Custom GPT OpenAPI)",\n'
            '        "",\n'
            f'        "[![CivicPolicyDesk MCP server]({glama_url}/badge)]({glama_url})",\n'
            f'        "> 🧪 **Try online**: Browse tools & test live with [MCP Inspector on Glama]({glama_url}).",'
        )
        if target in stxt:
            sync_py.write_text(stxt.replace(target, replacement, 1), encoding="utf-8")
            print(f"[OK] Persisted Glama badge into {sync_py}")


if __name__ == "__main__":
    main()
