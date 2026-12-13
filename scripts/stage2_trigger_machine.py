#!/usr/bin/env python3
"""
Stage-2 Autonomous Evolution Trigger State Machine (Post-Stage-2A Net-Delta Mode)
- Zero modifications to Cloudflare Worker production code.
- Stage-2A (5-country Official Gazette badge + 1-tap checkout friction surgery + /guides/* inline widget.js)
  is LIVE as of 2026-12-13. Baseline snapshot: 160 views / 8 calcs / 0 cta_attempt / 0 checkouts / 0 paid.
- Computes net deltas (ΔViews, ΔCalcs, ΔCTA_Attempt, ΔCheckouts) since Stage-2A launch and stops repeating
  already-mounted Stage-2A TRUST_AND_RETENTION alerts.
- Next-tier triggers:
  * Trigger 2B (EMAIL_DEADLINE_CAPTURE): ΔCalcs >= 10 OR ΔCTA_Attempt >= 3, AND paid == 0
  * Trigger 2C (LTV_EXPANSION): Total real Creem paid orders >= 1
  * Trigger C  (HOOK_ATTRIBUTION_WIN): High-leverage ?ref= hook generates checkout >= 1
- Below threshold: clean net-delta progress bar (no alert noise).
"""
import argparse
import datetime
import json
import os
import subprocess
from pathlib import Path

TARGET_COUNTRIES = ("DE", "JP", "US", "UK", "AU")
HIGH_LEVERAGE_HOOKS = (
    "stacking_combo",
    "ics_calendar_alarm",
    "rejection_recovery",
    "mcp_rejection_recovery",
    "guide_inline_widget",
)

STAGE2A_DEPLOYED_AT = "2026-12-13"
STAGE2A_BASELINE = {
    "views": 160,
    "calcs": 8,
    "cta_attempts": 0,
    "checkouts": 0,
    "paid": 0,
    "by_country": {
        "US": {"views": 56, "calcs": 1, "cta_attempts": 0, "checkouts": 0, "paid": 0},
        "UK": {"views": 40, "calcs": 1, "cta_attempts": 0, "checkouts": 0, "paid": 0},
        "DE": {"views": 25, "calcs": 2, "cta_attempts": 0, "checkouts": 0, "paid": 0},
        "JP": {"views": 23, "calcs": 2, "cta_attempts": 0, "checkouts": 0, "paid": 0},
        "AU": {"views": 16, "calcs": 2, "cta_attempts": 0, "checkouts": 0, "paid": 0},
    },
}


def _cf_kv_get(account_id: str, kv_ns_id: str, key: str, api_token: str, api_email: str, api_key: str):
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/storage/kv/namespaces/{kv_ns_id}/values/{key}"
    cmd = ["/usr/bin/curl", "-4", "-sS", "--max-time", "8"]
    if api_token:
        cmd.extend(["-H", f"Authorization: Bearer {api_token}"])
    else:
        cmd.extend(["-H", f"X-Auth-Email: {api_email}", "-H", f"X-Auth-Key: {api_key}"])
    cmd.append(url)
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        if cp.returncode == 0 and cp.stdout.strip().startswith("{"):
            return json.loads(cp.stdout)
    except Exception:
        pass
    return None


def fetch_readonly_cf_funnel() -> dict:
    """Strictly READ-ONLY GET of telemetry:funnel:v1 + stats:citizen:* cta_attempts from Cloudflare KV."""
    account_id = os.environ.get("CF_ACCOUNT_ID", "").strip()
    kv_ns_id = os.environ.get("CF_KV_NS_ID", "").strip()
    api_token = os.environ.get("CF_API_TOKEN", "").strip()
    api_email = os.environ.get("CF_API_EMAIL", "").strip()
    api_key = os.environ.get("CF_API_KEY", "").strip()
    if not (account_id and kv_ns_id and (api_token or (api_email and api_key))):
        return {"buckets": {}, "cta_attempts_by_cc": {}, "_source": "no_cf_readonly_env"}

    parsed = _cf_kv_get(account_id, kv_ns_id, "telemetry:funnel:v1", api_token, api_email, api_key)
    if not isinstance(parsed, dict):
        return {"buckets": {}, "cta_attempts_by_cc": {}, "_source": "cf_fetch_fallback"}

    cta_by_cc = {}
    for cc in TARGET_COUNTRIES:
        st = _cf_kv_get(account_id, kv_ns_id, f"stats:citizen:{cc.lower()}", api_token, api_email, api_key)
        if isinstance(st, dict):
            cta_by_cc[cc] = int(st.get("cta_attempts", 0) or 0)
    parsed["cta_attempts_by_cc"] = cta_by_cc
    parsed["_source"] = "cloudflare_kv_readonly"
    return parsed


def evaluate_stage2_triggers(funnel_data: dict, drafts_dir: Path = None) -> dict:
    buckets = funnel_data.get("buckets") or {}
    cta_attempts_by_cc = funnel_data.get("cta_attempts_by_cc") or {}
    by_cc = {
        cc: {
            "views": 0,
            "calcs": 0,
            "cta_attempts": int(cta_attempts_by_cc.get(cc, 0) or 0),
            "checkouts": 0,
            "paid": 0,
        }
        for cc in TARGET_COUNTRIES
    }
    total_views = 0
    total_calcs = 0
    total_checkouts = 0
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

        total_views += views
        total_calcs += calcs
        total_checkouts += checkouts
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

    total_cta_attempts = sum(m["cta_attempts"] for m in by_cc.values())

    # Compute net deltas since Stage-2A deployment (2026-12-13)
    delta_total = {
        "views": max(0, total_views - STAGE2A_BASELINE["views"]),
        "calcs": max(0, total_calcs - STAGE2A_BASELINE["calcs"]),
        "cta_attempts": max(0, total_cta_attempts - STAGE2A_BASELINE["cta_attempts"]),
        "checkouts": max(0, total_checkouts - STAGE2A_BASELINE["checkouts"]),
        "paid": max(0, total_paid - STAGE2A_BASELINE["paid"]),
    }
    delta_by_cc = {}
    for cc in TARGET_COUNTRIES:
        base = STAGE2A_BASELINE["by_country"][cc]
        cur = by_cc[cc]
        delta_by_cc[cc] = {
            "views": max(0, cur["views"] - base["views"]),
            "calcs": max(0, cur["calcs"] - base["calcs"]),
            "cta_attempts": max(0, cur["cta_attempts"] - base["cta_attempts"]),
            "checkouts": max(0, cur["checkouts"] - base["checkouts"]),
            "paid": max(0, cur["paid"] - base["paid"]),
        }

    signals = []
    drafts_written = []

    # Trigger 2B: Email Deadline Capture (replaces already-mounted Stage-2A TRUST_AND_RETENTION)
    if (delta_total["calcs"] >= 10 or delta_total["cta_attempts"] >= 3) and total_paid == 0:
        signals.append({
            "code": "STAGE-2B READY: EMAIL_DEADLINE_CAPTURE",
            "emoji": "🚨",
            "delta": delta_total,
            "message": (
                f"🚨 [STAGE-2B READY: EMAIL_DEADLINE_CAPTURE] Stage-2A 后净增量 ΔCalcs={delta_total['calcs']}/10, "
                f"ΔCTA_Attempt={delta_total['cta_attempts']}/3, Paid=0 -> "
                "一键激活 stage2_arsenal/deadline_reminder_capture（未付款 72h 截止提醒捕获框）！"
            ),
        })

    # Trigger 2C: First-Order LTV Expansion
    if total_paid >= 1:
        paid_ccs = [cc for cc, m in by_cc.items() if m["paid"] >= 1] or ["GLOBAL"]
        signals.append({
            "code": "STAGE-2C READY: LTV_EXPANSION",
            "emoji": "🚀",
            "countries": paid_ccs,
            "message": (
                f"🚀 [STAGE-2C READY: LTV_EXPANSION] 已达成真实成交 ({total_paid} 单, 国家: {','.join(paid_ccs)}) -> "
                "一键激活 stage2_arsenal/webcal_feed_generator 全年动态日历订阅流 + 逐格交付包！"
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
                    "recommended_action": f"Expand {w['cc']} stacking/rescue templates and mount next stage2_arsenal module.",
                }
                draft_file.write_text(json.dumps(draft_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                drafts_written.append(str(draft_file))

    delta_line = (
        f"Stage-2A LIVE ({STAGE2A_DEPLOYED_AT}) · 净增量 "
        f"ΔViews=+{delta_total['views']} | ΔCalcs=+{delta_total['calcs']}/10 | "
        f"ΔCTA=+{delta_total['cta_attempts']}/3 | ΔCheckouts=+{delta_total['checkouts']} | Paid={total_paid}"
    )
    cc_delta_str = " · ".join(
        f"{cc}(+{delta_by_cc[cc]['views']}V/+{delta_by_cc[cc]['calcs']}C/+{delta_by_cc[cc]['cta_attempts']}A)"
        for cc in TARGET_COUNTRIES
    )

    if signals:
        ntfy_block = "\n".join([f"📈 {delta_line}"] + [s["message"] for s in signals])
    else:
        ntfy_block = f"📊 {delta_line}\n   分国净增: {cc_delta_str} (Stage-2B/2C 待触发)"

    return {
        "ok": True,
        "mode": "POST_STAGE2A_NET_DELTA",
        "stage2a_live_since": STAGE2A_DEPLOYED_AT,
        "stage2a_baseline": STAGE2A_BASELINE,
        "source": funnel_data.get("_source", "injected"),
        "totals": {
            "views": total_views,
            "calcs": total_calcs,
            "cta_attempts": total_cta_attempts,
            "checkouts": total_checkouts,
            "paid": total_paid,
        },
        "delta_since_stage2a": delta_total,
        "delta_by_country": delta_by_cc,
        "by_country": by_cc,
        "total_paid": total_paid,
        "triggered": len(signals) > 0,
        "signals": signals,
        "drafts_written": drafts_written,
        "progress_line": delta_line,
        "ntfy_block": ntfy_block,
    }


def main():
    ap = argparse.ArgumentParser(description="Evaluate Post-Stage-2A Net-Delta Evolution Triggers")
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
