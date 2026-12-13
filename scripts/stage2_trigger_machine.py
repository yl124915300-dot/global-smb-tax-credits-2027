#!/usr/bin/env python3
"""
Stage-2 Autonomous Evolution Trigger State Machine (Non-Bot Human Funnel Evaluator)
- Zero modifications to Cloudflare Worker production code.
- Evaluates 3 hard Stage-2 evolution triggers:
  Trigger A (TRUST_AND_RETENTION): Single country human views >= 10 OR checkout_intent >= 3, AND paid == 0
  Trigger B (LTV_EXPANSION): Total real Creem paid orders >= 1
  Trigger C (HOOK_ATTRIBUTION_WIN): Any ?ref=stacking_combo or ?ref=ics_calendar_alarm bucket with checkout >= 1
- Below threshold: silent concise progress bar (no alert noise).
"""
import argparse
import datetime
import json
import os
import subprocess
from pathlib import Path

TARGET_COUNTRIES = ("DE", "JP", "US", "UK", "AU")
HIGH_LEVERAGE_HOOKS = ("stacking_combo", "ics_calendar_alarm")


def fetch_readonly_cf_funnel() -> dict:
    """Strictly READ-ONLY GET of telemetry:funnel:v1 from Cloudflare KV if credentials are provided."""
    account_id = os.environ.get("CF_ACCOUNT_ID", "").strip()
    kv_ns_id = os.environ.get("CF_KV_NS_ID", "").strip()
    api_token = os.environ.get("CF_API_TOKEN", "").strip()
    api_email = os.environ.get("CF_API_EMAIL", "").strip()
    api_key = os.environ.get("CF_API_KEY", "").strip()
    if not (account_id and kv_ns_id and (api_token or (api_email and api_key))):
        return {"buckets": {}, "_source": "no_cf_readonly_env"}
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/storage/kv/namespaces/{kv_ns_id}/values/telemetry:funnel:v1"
    cmd = ["/usr/bin/curl", "-4", "-sS", "--max-time", "8"]
    if api_token:
        cmd.extend(["-H", f"Authorization: Bearer {api_token}"])
    else:
        cmd.extend(["-H", f"X-Auth-Email: {api_email}", "-H", f"X-Auth-Key: {api_key}"])
    cmd.append(url)
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        if cp.returncode == 0 and cp.stdout.strip().startswith("{"):
            parsed = json.loads(cp.stdout)
            parsed["_source"] = "cloudflare_kv_readonly"
            return parsed
    except Exception:
        pass
    return {"buckets": {}, "_source": "cf_fetch_fallback"}


def evaluate_stage2_triggers(funnel_data: dict, drafts_dir: Path = None) -> dict:
    buckets = funnel_data.get("buckets") or {}
    by_cc = {cc: {"views": 0, "calcs": 0, "checkouts": 0, "paid": 0} for cc in TARGET_COUNTRIES}
    total_paid = 0
    winning_hooks = []

    for key, stats in buckets.items():
        if not isinstance(stats, dict):
            continue
        parts = str(key).split("|")
        cc = str(stats.get("cc") or (parts[0] if parts else "")).strip().upper()
        source = str(stats.get("source") or (parts[1] if len(parts) > 1 else "")).strip().lower()
        path = str(stats.get("page") or (parts[2] if len(parts) > 2 else "")).strip().lower()

        views = int(stats.get("view", 0) or 0)
        calcs = int(stats.get("calc", 0) or 0)
        checkouts = int(stats.get("checkout", 0) or 0)
        paid = int(stats.get("paid", 0) or 0)
        total_paid += paid

        if cc in by_cc:
            by_cc[cc]["views"] += views
            by_cc[cc]["calcs"] += calcs
            by_cc[cc]["checkouts"] += checkouts
            by_cc[cc]["paid"] += paid

        for hook in HIGH_LEVERAGE_HOOKS:
            if (hook in source or hook in path) and checkouts >= 1:
                winning_hooks.append({
                    "cc": cc or "GLOBAL",
                    "hook": hook,
                    "checkouts": checkouts,
                    "paid": paid,
                    "bucket_key": key,
                })

    signals = []
    drafts_written = []

    # Trigger A: Trust & Retention Rescue
    trust_hits = [
        cc for cc, m in by_cc.items()
        if (m["views"] >= 10 or m["checkouts"] >= 3) and m["paid"] == 0
    ]
    if trust_hits:
        detail = ", ".join(f"{cc}(V={by_cc[cc]['views']}/C={by_cc[cc]['checkouts']}/Paid=0)" for cc in trust_hits)
        signals.append({
            "code": "STAGE-2 READY: TRUST_AND_RETENTION",
            "emoji": "🚨",
            "countries": trust_hits,
            "message": (
                f"🚨 [STAGE-2 READY: TRUST_AND_RETENTION] {detail} -> "
                "一键激活 stage2_arsenal/official_verification_badge（官方公报核验时间戳）+ 未付款到期提醒捕获框！"
            ),
        })

    # Trigger B: First-Order LTV Expansion
    if total_paid >= 1:
        paid_ccs = [cc for cc, m in by_cc.items() if m["paid"] >= 1] or ["GLOBAL"]
        signals.append({
            "code": "STAGE-2 READY: LTV_EXPANSION",
            "emoji": "🚀",
            "countries": paid_ccs,
            "message": (
                f"🚀 [STAGE-2 READY: LTV_EXPANSION] 已达成真实成交 ({total_paid} 单, 国家: {','.join(paid_ccs)}) -> "
                "一键激活 Family Proxy（父母/配偶代办裂变）+ stage2_arsenal/webcal_feed_generator 全年日历订阅流！"
            ),
        })

    # Trigger C: Hook Attribution Win -> Auto-draft country expansion JSON
    if winning_hooks:
        hook_summary = ", ".join(f"{w['cc']}:{w['hook']}(checkout={w['checkouts']})" for w in winning_hooks[:3])
        signals.append({
            "code": "STAGE-2 READY: HOOK_ATTRIBUTION_WIN",
            "emoji": "🎯",
            "hooks": winning_hooks,
            "message": f"🎯 [HOOK WIN] 高杠杆钩子触发高意向结账: {hook_summary} -> 已自动生成对应国家扩充 JSON 草案！",
        })
        if drafts_dir is not None:
            drafts_dir.mkdir(parents=True, exist_ok=True)
            today = datetime.datetime.utcnow().strftime("%Y-%m-%d")
            for w in winning_hooks:
                draft_file = drafts_dir / f"expansion_{w['cc'].lower()}_{w['hook']}.json"
                draft_payload = {
                    "generated_at": today,
                    "status": "DORMANT_DRAFT_AWAITING_APPROVAL",
                    "country": w["cc"],
                    "winning_hook": w["hook"],
                    "observed_checkouts": w["checkouts"],
                    "recommended_action": f"Expand {w['cc']} stacking/calendar templates and mount stage2_arsenal modules.",
                }
                draft_file.write_text(json.dumps(draft_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                drafts_written.append(str(draft_file))

    progress_str = " · ".join(f"{cc} {by_cc[cc]['views']}/10" for cc in TARGET_COUNTRIES)
    if signals:
        ntfy_block = "\n".join(s["message"] for s in signals)
    else:
        ntfy_block = f"📊 Stage-2 Sample Progress: {progress_str} (Paid: {total_paid} · Dormant)"

    return {
        "ok": True,
        "source": funnel_data.get("_source", "injected"),
        "by_country": by_cc,
        "total_paid": total_paid,
        "triggered": len(signals) > 0,
        "signals": signals,
        "drafts_written": drafts_written,
        "progress_line": f"Sample Progress: {progress_str}",
        "ntfy_block": ntfy_block,
    }


def main():
    ap = argparse.ArgumentParser(description="Evaluate Stage-2 Autonomous Evolution Triggers")
    ap.add_argument("--funnel-json", help="Optional path to funnel JSON file for offline dry-run")
    ap.add_argument("--drafts-dir", help="Optional directory to write Trigger C expansion JSON drafts")
    args = ap.parse_args()

    if args.funnel_json:
        data = json.loads(Path(args.funnel_json).read_text(encoding="utf-8"))
        data["_source"] = "local_dryrun_json"
    else:
        data = fetch_readonly_cf_funnel()

    drafts_path = Path(args.drafts_dir) if args.drafts_dir else None
    res = evaluate_stage2_triggers(data, drafts_dir=drafts_path)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
