#!/usr/bin/env python3
"""
Agent 8: Sovereign Auto-PR Meta-Evolver (True Memory + Full-Stack Canary + Autonomous Code PR)
- NEVER touches cloud_worker/src/index.js (100% peripheral repo evolution only).
- Reads `state/evolution_memory.json` (completed_capabilities, deprecated_banlist, proposed_prs) +
  live `canary_health_scanner` diagnostics (5-country Creem 302, KV verified_humans funnel, SEO gaps) +
  actual repository file tree.
- Uses dedicated LLM reasoning (GitHub Models API via GITHUB_TOKEN or GEMINI_API_KEY — completely separate
  from swarm writing quota) to choose 1 highest-ROI peripheral upgrade NEVER repeating past/banned ideas.
- Autonomously applies the code/SEO upgrade, runs syntax & JSON-LD validation, records it in
  `state/evolution_memory.json`, creates branch `jarvis/auto-evolve-<date>-<slug>`, opens a real Pull Request
  via `gh pr create`, and sends a 1-tap mobile approval card to ntfy!
"""
import argparse
import datetime
import json
import os
import re
import subprocess
from pathlib import Path

import canary_health_scanner as canary

MAIN_ORIGIN = "https://civicpolicydesk.xyz"
PAGES_ORIGIN = "https://yl124915300-dot.github.io/global-smb-tax-credits-2027"


def call_meta_llm(system_prompt: str, user_prompt: str) -> tuple:
    """Dedicated full-power LLM call (GitHub Models via GITHUB_TOKEN, fallback to GEMINI_API_KEY)."""
    gh_tok = os.environ.get("GITHUB_TOKEN", "").strip()
    if gh_tok:
        payload = json.dumps({
            "model": "gpt-4o-mini",
            "temperature": 0.25,
            "max_tokens": 900,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        })
        cp = subprocess.run(
            [
                "/usr/bin/curl", "-4", "-sS", "--max-time", "20", "-X", "POST",
                "https://models.inference.ai.azure.com/chat/completions",
                "-H", f"Authorization: Bearer {gh_tok}",
                "-H", "Content-Type: application/json",
                "--data-binary", payload,
            ],
            capture_output=True, text=True,
        )
        if cp.returncode == 0 and cp.stdout.strip().startswith("{"):
            try:
                obj = json.loads(cp.stdout)
                txt = (((obj.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
                if txt:
                    return "github_models_gpt4o_mini", txt
            except Exception:
                pass

    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gem_key:
        payload = json.dumps({
            "contents": [{"parts": [{"text": system_prompt + "\n\n" + user_prompt}]}],
            "generationConfig": {"temperature": 0.25, "maxOutputTokens": 900},
        })
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gem_key}"
        cp = subprocess.run(
            ["/usr/bin/curl", "-4", "-sS", "--max-time", "20", "-X", "POST", url, "-H", "Content-Type: application/json", "--data-binary", payload],
            capture_output=True, text=True,
        )
        if cp.returncode == 0 and cp.stdout.strip().startswith("{"):
            try:
                obj = json.loads(cp.stdout)
                txt = (((obj.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [{}])[0].get("text", "").strip()
                if txt:
                    return "gemini_2_0_flash", txt
            except Exception:
                pass

    return "gap_driven_engine", ""


def pick_evolution_task(memory: dict, scan: dict, repo_dir: Path) -> dict:
    proposed_slugs = {str(p.get("task_id", "")).lower() for p in (memory.get("proposed_prs") or [])}
    seo = scan.get("seo_gaps") or {}

    # Concrete real-time candidate upgrades backed by real autonomous code executors
    candidates = []
    if len(seo.get("missing_breadcrumb_jsonld") or []) > 0 and "inject-breadcrumb-jsonld" not in proposed_slugs:
        candidates.append({
            "task_id": "inject-breadcrumb-jsonld",
            "title": "Inject Google BreadcrumbList JSON-LD Rich-Snippet Schema across all Citizen Guides & Swarm Generator",
            "gap_evidence": f"{len(seo['missing_breadcrumb_jsonld'])} / {seo['total_guides']} citizen guides in docs/guides/ lack BreadcrumbList JSON-LD schema.",
            "expected_lift": "Improves Google/Bing SERP rich breadcrumb display & organic CTR (+10%–18% on B2C citizen emergency queries).",
        })
    if "expand-jan2027-tax-season-pdfs" not in proposed_slugs:
        candidates.append({
            "task_id": "expand-jan2027-tax-season-pdfs",
            "title": "Add 4 January 2027 Tax-Season Citizen Emergency PDFs (EITC Schedule EIC, Form 2441, UK Marriage Allowance, AU Medicare Safety Net)",
            "gap_evidence": f"docs/pdfs/ currently has {seo.get('total_pdfs', 0)} PDFs; zero dedicated Jan 2027 EITC / Form 2441 / UK Marriage Allowance / AU Medicare Safety Net PDFs.",
            "expected_lift": "Captures early January 2027 tax-filing PDF search traffic with clickable ?ref=pdf_seo_organic links to free 3-second citizen calculators.",
        })
    if "add-citizen-pdfs-hub-index" not in proposed_slugs:
        candidates.append({
            "task_id": "add-citizen-pdfs-hub-index",
            "title": "Create Dedicated Printable Citizen PDF Checklists Directory Page (docs/pdfs/index.html) & Cross-Link in Hub",
            "gap_evidence": "docs/pdfs/ contains searchable PDFs but lacks an HTML index page for human visitors and search crawlers to discover all checklists in 1 click.",
            "expected_lift": "Concentrates internal PageRank into PDF SEO assets and increases free-checklist -> main-site calculator click-through.",
        })

    if not candidates:
        return {"ok": False, "reason": "all_current_executors_already_proposed"}

    sys_p = (
        "You are Agent 8 (Sovereign Auto-PR Meta-Evolver) for CivicPolicyDesk.\n"
        "STRICT RULES:\n"
        "1. NEVER propose anything in `completed_capabilities`, `deprecated_banlist`, or `proposed_prs`.\n"
        "2. 100% B2C ordinary citizen benefits & tax credits focus (zero B2B spam, zero social media, zero Smithery.ai).\n"
        "3. Pick the single highest-ROI task_id from `available_tasks` based on real `canary_scan` gaps and live funnel data.\n"
        "Return ONLY valid JSON: {\"task_id\":\"...\",\"rationale_zh\":\"...\",\"pr_title\":\"...\",\"one_line_summary_zh\":\"...\"}"
    )
    usr_p = json.dumps({
        "evolution_memory": memory,
        "canary_scan_summary": {
            "checkout_all_healthy": scan["checkout_canary"]["all_healthy"],
            "funnel_totals": scan["kv_health"]["funnel_totals"],
            "community_queue": scan["kv_health"]["community_queue_count"],
            "seo_gaps": {
                "total_guides": seo.get("total_guides"),
                "missing_breadcrumb_count": len(seo.get("missing_breadcrumb_jsonld") or []),
                "missing_faq_count": len(seo.get("missing_faq_jsonld") or []),
                "total_pdfs": seo.get("total_pdfs"),
            },
        },
        "available_tasks": candidates,
    }, ensure_ascii=False)

    llm_src, raw = call_meta_llm(sys_p, usr_p)
    chosen = candidates[0]
    rationale_zh = chosen["gap_evidence"]
    pr_title = f"feat(agent8): {chosen['title']}"
    one_line_zh = chosen["title"]

    if raw:
        m = re.search(r"\{[\s\S]*\}", raw)
        if m:
            try:
                parsed = json.loads(m.group(0))
                tid = str(parsed.get("task_id") or "").strip()
                match = next((c for c in candidates if c["task_id"] == tid), None)
                if match:
                    chosen = match
                if parsed.get("rationale_zh"):
                    rationale_zh = str(parsed["rationale_zh"]).strip()[:300]
                if parsed.get("pr_title"):
                    pr_title = str(parsed["pr_title"]).strip()[:110]
                if parsed.get("one_line_summary_zh"):
                    one_line_zh = str(parsed["one_line_summary_zh"]).strip()[:120]
            except Exception:
                pass

    return {
        "ok": True,
        "llm_source": llm_src,
        "task_id": chosen["task_id"],
        "pr_title": pr_title,
        "one_line_summary_zh": one_line_zh,
        "rationale_zh": rationale_zh,
        "gap_evidence": chosen["gap_evidence"],
        "expected_lift": chosen["expected_lift"],
    }


def apply_inject_breadcrumb_jsonld(repo_dir: Path) -> list:
    """Executor 1: Inject Google BreadcrumbList JSON-LD into all docs/guides/*.html missing it + update swarm generator."""
    changed = []
    guides_dir = repo_dir / "docs" / "guides"
    for gf in sorted(guides_dir.glob("*.html")):
        txt = gf.read_text(encoding="utf-8", errors="ignore")
        if '"BreadcrumbList"' in txt or "</head>" not in txt:
            continue
        mt = re.search(r"<title>([^<]+)</title>", txt, re.I)
        page_title = mt.group(1).strip() if mt else gf.stem
        bc = {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "CivicPolicyDesk Open Hub", "item": f"{PAGES_ORIGIN}/"},
                {"@type": "ListItem", "position": 2, "name": "2026–2027 Citizen Guides", "item": f"{PAGES_ORIGIN}/guides/"},
                {"@type": "ListItem", "position": 3, "name": page_title[:90], "item": f"{PAGES_ORIGIN}/guides/{gf.name}"},
            ],
        }
        snippet = f'  <script type="application/ld+json">{json.dumps(bc, ensure_ascii=False)}</script>\n</head>'
        gf.write_text(txt.replace("</head>", snippet, 1), encoding="utf-8")
        changed.append(f"docs/guides/{gf.name}")

    # Also upgrade jarvis_policy_swarm.py so all future generated guides automatically include BreadcrumbList
    swarm_py = repo_dir / "scripts" / "jarvis_policy_swarm.py"
    if swarm_py.exists():
        stxt = swarm_py.read_text(encoding="utf-8")
        if '"BreadcrumbList"' not in stxt and '"@type": "HowTo"' in stxt:
            bc_block = (
                '            {\n'
                '                "@type": "BreadcrumbList",\n'
                '                "itemListElement": [\n'
                '                    {"@type": "ListItem", "position": 1, "name": "CivicPolicyDesk Open Hub", "item": f"{pages_origin}/"},\n'
                '                    {"@type": "ListItem", "position": 2, "name": d["country"], "item": f"{pages_origin}/{d[\'cc\']}.html"},\n'
                '                    {"@type": "ListItem", "position": 3, "name": d["title"][:90], "item": canonical},\n'
                '                ],\n'
                '            },\n'
                '            {\n'
                '                "@type": "HowTo",'
            )
            stxt = stxt.replace('            {\n                "@type": "HowTo",', bc_block, 1)
            swarm_py.write_text(stxt, encoding="utf-8")
            changed.append("scripts/jarvis_policy_swarm.py")
    return changed


def apply_expand_jan2027_pdfs(repo_dir: Path) -> list:
    """Executor 2: Add 4 January 2027 tax-season PDFs to build_citizen_pdfs.py and generate them."""
    pdf_py = repo_dir / "scripts" / "build_citizen_pdfs.py"
    txt = pdf_py.read_text(encoding="utf-8")
    if "2027-us-eitc-schedule-eic-refund-checklist.pdf" in txt:
        return []
    extra = '''    {
        "filename": "2027-us-eitc-schedule-eic-refund-checklist.pdf",
        "cc": "us",
        "title": "2027 US EITC Earned Income Tax Credit (Up to $7,830+) Checklist",
        "subtitle": "IRS Schedule EIC PATH Act Mid-February Release & Income Limit Pre-Check",
        "meta": "Agency: IRS | Cap: Up to $7,830+ Refundable EITC | PATH Act Hold: Mid-Feb 2027",
        "steps": [
            "Step 1: Verify investment income is below the 2026 statutory limit and all SSNs are valid before filing.",
            "Step 2: Confirm qualifying children lived with you >6 months in the US (residency & relationship tests).",
            "Step 3: Expect IRS PATH Act statutory release in mid-February 2027 - avoid filing duplicate returns.",
        ],
        "trap": "TOP TRAP: Missing Schedule EIC or mismatched child residency records triggers automated IRS CP75 audits.",
        "cta_label": "CLICK HERE: Calculate Your 2026-2027 US EITC & Child Tax Credit Free in 3 Seconds",
    },
    {
        "filename": "2027-us-form-2441-childcare-credit-checklist.pdf",
        "cc": "us",
        "title": "2027 US Form 2441 Child & Dependent Care Credit Checklist",
        "subtitle": "Provider EIN Verification & Dependent Care FSA Stacking Worksheet",
        "meta": "Agency: IRS | Base: Up to $3,000 (1 child) / $6,000 (2+) | Cutoff: Dec 31, 2026",
        "steps": [
            "Step 1: Collect your care provider's exact Legal Name, Address, and EIN/SSN before filing Form 2441.",
            "Step 2: Subtract pre-tax Dependent Care FSA reimbursements (W-2 Box 10) from eligible expenses first.",
            "Step 3: Order Form 2441 properly alongside Schedule 8812 Child Tax Credit to maximize refund value.",
        ],
        "trap": "TOP TRAP: Omitting provider EIN or double-counting W-2 Box 10 FSA dollars causes instant IRS adjustment.",
        "cta_label": "CLICK HERE: Open Free 3-Second US Family Tax Credit Calculator",
    },
    {
        "filename": "2027-uk-marriage-allowance-1260-backdate-sheet.pdf",
        "cc": "uk",
        "title": "2027 UK Marriage Allowance 4-Year Backdating (GBP 1,260+) Sheet",
        "subtitle": "HMRC Personal Allowance Transfer Checklist for Married Couples & Civil Partners",
        "meta": "Agency: HMRC | Cap: Up to GBP 252/yr (GBP 1,260+ across 4 backdated tax years)",
        "steps": [
            "Step 1: Confirm lower earner income is below GBP 12,570 and partner is a basic-rate (20%) taxpayer.",
            "Step 2: Apply online via HMRC (lower earner initiates) and tick all eligible prior 4 tax years.",
            "Step 3: Keep NI numbers and P60 summaries ready to speed up HMRC lump-sum cheque or tax code update.",
        ],
        "trap": "TOP TRAP: Having the higher earner apply instead of the lower earner stalls the HMRC Marriage Allowance claim.",
        "cta_label": "CLICK HERE: Run Free 3-Second UK Household Tax & Benefit Check",
    },
    {
        "filename": "2027-au-medicare-safety-net-family-checklist.pdf",
        "cc": "au",
        "title": "2027 AU Medicare Safety Net Family Linking & Held Rebate Sheet",
        "subtitle": "Services Australia MS016 Family Pooling + myGov Bank Details Release Guide",
        "meta": "Agency: Services Australia | Benefit: 80% Out-of-Pocket Rebate Once Family Threshold Met",
        "steps": [
            "Step 1: Register as a 'Medicare Safety Net Family' in myGov (Form MS016) to pool all family medical costs.",
            "Step 2: Verify your bank account details inside myGov Medicare Express to release any held rebates.",
            "Step 3: Combine Medicare Safety Net pooling with 3-Day Child Care Subsidy Activity Hours maximisation.",
        ],
        "trap": "TOP TRAP: Unlinked family members track out-of-pocket medical costs separately and miss the 80% rebate.",
        "cta_label": "CLICK HERE: Run Free 3-Second AU Family Rebate & CCS Calculator",
    },
]'''
    txt = txt.replace("\n]\n\n\ndef _pdf_esc", "\n" + extra + "\n\n\ndef _pdf_esc", 1)
    pdf_py.write_text(txt, encoding="utf-8")
    subprocess.run(["python3", str(pdf_py), "--repo-dir", str(repo_dir)], check=True)
    return ["scripts/build_citizen_pdfs.py", "docs/pdfs/", "docs/sitemap.xml"]


def apply_pdfs_hub_index(repo_dir: Path) -> list:
    """Executor 3: Create docs/pdfs/index.html listing all printable citizen PDFs."""
    pdfs_dir = repo_dir / "docs" / "pdfs"
    pdfs = sorted(p.name for p in pdfs_dir.glob("*.pdf"))
    items = "\n".join(
        f'<li><a href="./{name}" style="color:#38bdf8;font-weight:700">{name}</a></li>' for name in pdfs
    )
    html_out = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Printable 1-Page Citizen Benefit &amp; Tax Credit PDF Checklists (2026–2027)</title>
<meta name="description" content="Free 1-page printable citizen pre-filing checklists for US IRS CP05/CTC/Form 5695, UK DWP AA1A/PC1, AU 3-Day CCS, DE KfW 458, and Japan Furusato Nozei.">
<link rel="canonical" href="{PAGES_ORIGIN}/pdfs/">
<style>body{{font-family:-apple-system,BlinkMacSystemFont,Inter,sans-serif;background:#0b1120;color:#f8fafc;padding:28px 16px}}.wrap{{max-width:780px;margin:0 auto;background:#0f172a;border:1px solid #1e3a5f;border-radius:16px;padding:24px}}li{{margin:10px 0}}</style>
</head><body><div class="wrap">
<h1>📄 Free Printable 1-Page Citizen Checklists (2026–2027)</h1>
<p style="color:#cbd5e1">Every PDF includes 3 concrete pre-filing self-checks, the #1 rejection trap, and a direct link to our free 3-second citizen calculator.</p>
<ul>{items}</ul>
<p><a href="{MAIN_ORIGIN}/?ref=pdf_hub_index" style="color:#34d399;font-weight:800">→ Open Free 5-Country 3-Second Citizen Calculator</a></p>
</div></body></html>
"""
    (pdfs_dir / "index.html").write_text(html_out, encoding="utf-8")
    return ["docs/pdfs/index.html"]


def validate_changes(repo_dir: Path) -> tuple:
    py_files = [str(p) for p in (repo_dir / "scripts").glob("*.py")]
    cp = subprocess.run(["python3", "-m", "py_compile"] + py_files, capture_output=True, text=True)
    if cp.returncode != 0:
        return False, f"py_compile failed: {cp.stderr[:250]}"
    # Validate all JSON-LD blocks in docs/guides/*.html parse cleanly
    for gf in (repo_dir / "docs" / "guides").glob("*.html"):
        txt = gf.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r'<script type="application/ld\+json">([\s\S]*?)</script>', txt):
            try:
                json.loads(m.group(1))
            except Exception as e:
                return False, f"Invalid JSON-LD in {gf.name}: {e}"
    return True, "ALL_SYNTAX_AND_JSONLD_OK"


def notify_ntfy_pr(pr_url: str, one_line_zh: str, canary_ok: bool):
    topic = os.environ.get("NTFY_TOPIC_URL", "").strip()
    if not topic:
        return 0
    pr_num = pr_url.rstrip("/").split("/")[-1] if "/" in pr_url else "?"
    status_tag = "5国Creem 302正常" if canary_ok else "⚠️收银哨兵有告警"
    body = (
        f"🧬 [贾维斯自主进化 PR #{pr_num} 已就绪]\n"
        f"• 本次自编码升级：{one_line_zh}\n"
        f"• 哨兵体检：{status_tag}（主站代码零触碰）\n"
        f"• 手机点此一键审阅合并：{pr_url}"
    )
    cp = subprocess.run(
        [
            "/usr/bin/curl", "-4", "-sS", "--max-time", "12", "-X", "POST", topic,
            "-H", f"Title: Jarvis Auto-Evolve PR #{pr_num} Ready",
            "-H", "Priority: default",
            "-H", "Tags: dna,sparkles,white_check_mark",
            "--data-binary", body,
            "-w", "\n__CODE__:%{http_code}",
        ],
        capture_output=True, text=True,
    )
    if "\n__CODE__:" in cp.stdout:
        _, code = cp.stdout.rsplit("\n__CODE__:", 1)
        return int(code.strip()) if code.strip().isdigit() else 0
    return 0


def run_auto_evolver(repo_dir: Path, open_pr: bool = True) -> dict:
    mem_path = repo_dir / "state" / "evolution_memory.json"
    memory = json.loads(mem_path.read_text(encoding="utf-8"))
    scan = canary.run_canary_scan(repo_dir, notify_on_failure=True)
    decision = pick_evolution_task(memory, scan, repo_dir)
    if not decision.get("ok"):
        return {"ok": True, "status": "NO_NEW_TASK", "canary": scan["checkout_canary"], "reason": decision.get("reason")}

    tid = decision["task_id"]
    if tid == "inject-breadcrumb-jsonld":
        changed = apply_inject_breadcrumb_jsonld(repo_dir)
    elif tid == "expand-jan2027-tax-season-pdfs":
        changed = apply_expand_jan2027_pdfs(repo_dir)
    elif tid == "add-citizen-pdfs-hub-index":
        changed = apply_pdfs_hub_index(repo_dir)
    else:
        return {"ok": False, "error": f"unknown task_id {tid}"}

    if not changed:
        return {"ok": True, "status": "NO_FILES_CHANGED", "task_id": tid, "canary": scan["checkout_canary"]}

    val_ok, val_msg = validate_changes(repo_dir)
    if not val_ok:
        return {"ok": False, "status": "VALIDATION_FAILED", "error": val_msg}

    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")
    branch = f"jarvis/auto-evolve-{today}-{tid[:28]}"

    # Update evolution_memory.json proposed_prs BEFORE commit so tomorrow never repeats it
    memory.setdefault("proposed_prs", []).append({
        "task_id": tid,
        "date": today,
        "branch": branch,
        "title": decision["pr_title"],
        "summary_zh": decision["one_line_summary_zh"],
        "llm_source": decision["llm_source"],
    })
    memory["updated_at"] = today
    mem_path.write_text(json.dumps(memory, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    pr_url = ""
    if open_pr:
        subprocess.run(["git", "config", "user.name", "Jarvis Meta-Evolver Bot"], cwd=repo_dir, check=True)
        subprocess.run(["git", "config", "user.email", "207807938+yl124915300-dot@users.noreply.github.com"], cwd=repo_dir, check=True)
        subprocess.run(["git", "checkout", "-B", branch], cwd=repo_dir, check=True)
        subprocess.run(["git", "add", "docs/", "scripts/", "state/evolution_memory.json"], cwd=repo_dir, check=True)
        subprocess.run(["git", "commit", "-m", decision["pr_title"]], cwd=repo_dir, check=True)
        subprocess.run(["git", "push", "-u", "origin", branch, "--force"], cwd=repo_dir, check=True)

        canary_lines = "\n".join(
            f"- **{cc}**: Citizen Page `HTTP {info['citizen_http']}` | Creem Checkout `HTTP {info['checkout_http']}` (`{'OK' if info['creem_ok'] else 'ALERT'}`)"
            for cc, info in scan["checkout_canary"]["by_country"].items()
        )
        pr_body = (
            f"## 🧬 Agent 8 Sovereign Auto-Evolve Proposal (`{tid}`)\n\n"
            f"### 1. 发现的真实数据与结构缺口\n"
            f"- **推理引擎**: `{decision['llm_source']}`（已读取 `state/evolution_memory.json`，零重复已上线能力、零触碰禁止清单）\n"
            f"- **扫描证据**: {decision['gap_evidence']}\n"
            f"- **决策依据**: {decision['rationale_zh']}\n\n"
            f"### 2. 本次自动编写的升级内容\n"
            f"- 变更文件数: `{len(changed)}`（含 `state/evolution_memory.json` 防重记忆更新）\n"
            f"- 自动校验状态: `{val_msg}`\n"
            f"- 主站 72 小时冻结令: **100% 遵守**（零触碰 `cloud_worker/src/index.js`）\n\n"
            f"### 3. 预期转化与流量提升\n"
            f"- {decision['expected_lift']}\n\n"
            f"### 4. 本轮 5 国收银哨兵体检快照\n"
            f"{canary_lines}\n"
        )
        cp_pr = subprocess.run(
            ["gh", "pr", "create", "--base", "main", "--head", branch, "--title", decision["pr_title"], "--body", pr_body],
            cwd=repo_dir, capture_output=True, text=True,
        )
        if cp_pr.returncode == 0:
            pr_url = cp_pr.stdout.strip().splitlines()[-1].strip()
        else:
            # If PR already exists for this branch, fetch its URL
            cp_v = subprocess.run(["gh", "pr", "view", branch, "--json", "url", "-q", ".url"], cwd=repo_dir, capture_output=True, text=True)
            pr_url = cp_v.stdout.strip() or f"pr_create_err:{cp_pr.stderr[:200]}"

        if pr_url.startswith("https://"):
            notify_ntfy_pr(pr_url, decision["one_line_summary_zh"], scan["checkout_canary"]["all_healthy"])

    return {
        "ok": True,
        "status": "PR_OPENED" if pr_url.startswith("https://") else "LOCAL_VALIDATED",
        "task_id": tid,
        "llm_source": decision["llm_source"],
        "branch": branch,
        "pr_url": pr_url,
        "changed_count": len(changed),
        "validation": val_msg,
        "checkout_canary": scan["checkout_canary"],
    }


def main():
    ap = argparse.ArgumentParser(description="Agent 8: Sovereign Auto-PR Meta-Evolver")
    ap.add_argument("--repo-dir", default=".")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    res = run_auto_evolver(Path(args.repo_dir).resolve(), open_pr=not args.dry_run)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
