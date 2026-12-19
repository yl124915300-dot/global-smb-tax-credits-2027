#!/usr/bin/env python3
"""
Idempotent GitHub Gist Cheat-Sheet Publisher (5-Country White-Hat SEO Matrix)
- Strictly limited to 5 curated, policy_truth_registry.json-verified cheat sheets (1 per country: US/JP/DE/AU/UK).
- Tracks published Gist IDs in state/gist_registry.json so re-runs UPDATE existing gists instead of duplicating.
- Gracefully checks `gh` binary & `gist` token scope before publishing; never forces errors if scope is missing.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

GIST_SPECS = {
    "us": {
        "file": "2026-IRS-Notice-CP05-Code-570-971-CTC-EITC-Freeze-Checklist.md",
        "desc": "2026 IRS Notice CP05 / Code 570-971 Freeze Checklist (Schedule 8812 CTC, Schedule EIC, Form 8862 & Form 8889 HSA — Post-OBBBA Active Rules)",
    },
    "jp": {
        "file": "2026-Furusato-Nozei-Jan10-Deadline-and-Mirai-Eco-GX-Stacking-Trap.md",
        "desc": "2026 Japan Furusato Nozei (Jan 10 Deadline) & Mirai Eco Housing GX 125万 vs Tokyo Zero-Emi Non-Stacking Trap Checklist",
    },
    "de": {
        "file": "2026-KfW-458-80-Percent-Heizungsfoerderung-and-BAFA-TPB-ID-Checklist.md",
        "desc": "2026 Germany KfW 458 (80% / max 22,400 EUR since 21.07.2026) & BAFA TPB-ID Anti-Rejection Checklist",
    },
    "au": {
        "file": "2026-Medicare-Safety-Net-Dec31-Reset-and-FTB-Balancing-Checklist.md",
        "desc": "2026 Australia Medicare Safety Net ($861.20 / $2,699.10 Dec 31 Reset -> Jan 1 2027 Indexation) & CCS/FTB Balancing Checklist",
    },
    "uk": {
        "file": "2026-DWP-Attendance-Allowance-AA1A-and-BUS-9000-Grant-Checklist.md",
        "desc": "2026-2027 UK DWP Attendance Allowance (AA1A Section 12), Pension Credit PC1 & Boiler Upgrade Scheme (£7,500/£9,000 Boost) Checklist",
    },
}


def find_gh_bin() -> str:
    for cand in [
        shutil.which("gh"),
        "/Users/yulei/.gemini/antigravity/scratch/la-asset-router/bin/gh",
        "/opt/homebrew/bin/gh",
        "/usr/local/bin/gh",
    ]:
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return ""


def check_gist_scope(gh_bin: str) -> tuple:
    cp = subprocess.run([gh_bin, "auth", "status"], capture_output=True, text=True, timeout=15)
    out = (cp.stdout or "") + "\n" + (cp.stderr or "")
    has_gist = bool(re.search(r"'gist'|\"gist\"|\bgist\b", out))
    return cp.returncode == 0 and has_gist, out.strip()


def load_registry(reg_path: Path) -> dict:
    if reg_path.exists():
        try:
            return json.loads(reg_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"gists": {}}


def save_registry(reg_path: Path, data: dict):
    reg_path.parent.mkdir(parents=True, exist_ok=True)
    reg_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def publish_one(gh_bin: str, cc: str, gists_dir: Path, reg: dict, dry_run: bool = False) -> dict:
    spec = GIST_SPECS[cc]
    fpath = gists_dir / spec["file"]
    if not fpath.exists():
        return {"cc": cc, "ok": False, "error": f"missing_file:{fpath}"}
    existing = (reg.get("gists") or {}).get(cc) or {}
    gist_id = existing.get("id", "")
    if dry_run:
        return {"cc": cc, "ok": True, "action": "dry_run_update" if gist_id else "dry_run_create", "file": spec["file"], "existing_url": existing.get("url")}

    if gist_id:
        cp = subprocess.run(
            [gh_bin, "gist", "edit", gist_id, "-f", spec["file"], str(fpath)],
            capture_output=True, text=True, timeout=30,
        )
        if cp.returncode == 0:
            return {"cc": cc, "ok": True, "action": "updated", "id": gist_id, "url": existing.get("url")}
        return {"cc": cc, "ok": False, "action": "update_failed", "error": (cp.stderr or cp.stdout).strip()[:200]}

    cp = subprocess.run(
        [gh_bin, "gist", "create", "--public", "-d", spec["desc"], str(fpath)],
        capture_output=True, text=True, timeout=30,
    )
    if cp.returncode != 0:
        return {"cc": cc, "ok": False, "action": "create_failed", "error": (cp.stderr or cp.stdout).strip()[:200]}
    url = cp.stdout.strip().splitlines()[-1].strip()
    new_id = url.rstrip("/").split("/")[-1]
    reg.setdefault("gists", {})[cc] = {
        "id": new_id,
        "url": url,
        "file": spec["file"],
        "desc": spec["desc"],
    }
    return {"cc": cc, "ok": True, "action": "created", "id": new_id, "url": url}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-dir", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--only", help="Comma-separated country codes to publish (e.g. us or jp,de,au,uk)")
    ap.add_argument("--all", action="store_true", help="Publish/update all 5 curated country cheat sheets")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    repo_dir = Path(args.repo_dir).resolve()
    gists_dir = repo_dir / "gists"
    reg_path = repo_dir / "state" / "gist_registry.json"

    if args.only:
        targets = [x.strip().lower() for x in args.only.split(",") if x.strip().lower() in GIST_SPECS]
    elif args.all:
        targets = list(GIST_SPECS.keys())
    else:
        targets = ["us"]

    gh_bin = find_gh_bin()
    if not gh_bin:
        print(json.dumps({"ok": False, "error": "gh_cli_not_found", "hint": "Install gh or add bin/gh to PATH"}))
        sys.exit(0)

    has_scope, auth_out = check_gist_scope(gh_bin)
    if not has_scope and not args.dry_run:
        print(json.dumps({
            "ok": False,
            "error": "missing_gist_scope",
            "hint": f"{gh_bin} auth refresh -s gist",
            "auth_output": auth_out[:300],
        }, indent=2, ensure_ascii=False))
        sys.exit(0)

    reg = load_registry(reg_path)
    results = []
    for cc in targets:
        results.append(publish_one(gh_bin, cc, gists_dir, reg, dry_run=args.dry_run))
    if not args.dry_run:
        save_registry(reg_path, reg)

    print(json.dumps({"ok": all(r.get("ok") for r in results), "results": results}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
