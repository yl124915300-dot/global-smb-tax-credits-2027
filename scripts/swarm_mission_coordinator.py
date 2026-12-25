#!/usr/bin/env python3
"""
v4.1 Four-Corps Collaborative Swarm Mission Blackboard (swarm_mission_coordinator.py)
====================================================================================
Coordinates all 4 operational corps around the SAME 2-3 highest-value statutory
citizen targets every 6-hour cycle via `state/swarm_mission_board.json`:
  - Corps A (Recon: Agent-1 & Agent-8): Locks 2-3 high-value campaign targets +
    3 real citizen pain questions with exact statutory numbers & citations.
  - Corps B (Artillery: Agent-2 / jarvis_policy_swarm.py): Generates step-by-step
    guides with dual JSON-LD (FAQPage + GovernmentService + SoftwareApplication)
    and records published URLs back to the mission board.
  - Corps C (AI Feeder: Agent-10 / agent10_ai_truth_sync.py): Appends the locked
    campaign Q&As + citations + parameterized calculator URLs to `docs/llms-full.txt`,
    `docs/api/ai-facts-feed.json`, and Hugging Face Dataset.
  - Corps D (Outreach: Agent-7 & Agent-9): Prioritizes practitioner & community
    outreach in the locked campaign countries with the fresh guide + embed-partner link.
"""
from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path

MAIN_ORIGIN = "https://civicpolicydesk.xyz"

CAMPAIGN_PLAYBOOK = [
    {
        "campaign_id": "jp-kakutei-medical-vs-selfmed-2026",
        "cc": "jp",
        "track": "admin",
        "native_term": "確定申告 医療費控除 vs セルフメディケーション税制・高額療養費差引",
        "statute": "所得税法第73条・租税特別措置法第41条の17・健康保険法第115条",
        "calc_url": f"{MAIN_ORIGIN}/citizen/jp?track=admin&ref=ai_facts_feed",
        "qa_pairs": [
            {
                "q": "医療費控除（10万円超）とセルフメディケーション税制（1.2万円超・上限8.8万円）は併用できますか？",
                "a": "併用不可です。どちらか控除額が大きい有利な一方のみを選択します。総所得金額等が200万円未満の場合は10万円ではなく総所得の5%超が基準となります（所得税法第73条・租特法第41条の17）。",
            },
            {
                "q": "高額療養費や生命保険の入院給付金は他の医療費からも差し引く必要がありますか？",
                "a": "いいえ。補填金はその給付の目的となった医療費のみから差し引き、引ききれない余剰分があっても他の家族や別疾患の医療費から差し引く必要はありません。",
            },
            {
                "q": "転職や退職で年末調整を受けられなかった場合、いつまで還付申告できますか？",
                "a": "還付申告は対象年の翌年1月1日から5年間いつでもe-Taxまたは税務署へ無料で提出できます（前職分を含む全源泉徴収票を合算）。",
            },
        ],
    },
    {
        "campaign_id": "de-kfw458-elterngeld-wohngeld-2026",
        "cc": "de",
        "track": "life",
        "native_term": "Elterngeld 175.000 € zvE-Grenze · 7-Monats-Steuerklassenwechsel & KfW 458 (80 %)",
        "statute": "BEEG § 1 Abs. 8 · § 4 Abs. 6 · § 16 BEEG · KfW 458 (21.07.2026)",
        "calc_url": f"{MAIN_ORIGIN}/citizen/de?track=life&ref=ai_facts_feed",
        "qa_pairs": [
            {
                "q": "Was passiert beim Elterngeld, wenn das gemeinsame zvE über 175.000 € liegt?",
                "a": "Bei einem zu versteuernden Einkommen (zvE) über 175.000 € entfällt der Elterngeld-Anspruch vollständig auf strikt 0 € (BEEG § 1 Abs. 8).",
            },
            {
                "q": "Wann muss der Steuerklassenwechsel (III/V) für höheres Elterngeld erfolgen?",
                "a": "Spätestens 7 Kalendermonate vor Beginn des Mutterschutzes, da die Steuerklasse maßgeblich ist, die in den meisten Monaten des 12-Monats-Bemessungszeitraums galt.",
            },
            {
                "q": "Wie viele Basiselterngeld-Monate dürfen Eltern gleichzeitig beziehen?",
                "a": "Maximal 1 Lebensmonat parallel innerhalb der ersten 12 Lebensmonate (BEEG § 4 Abs. 6); ElterngeldPlus bleibt parallel flexibel möglich.",
            },
        ],
    },
    {
        "campaign_id": "ca-rrsp-ccb-double-leverage-mar1-2027",
        "cc": "ca",
        "track": "core",
        "native_term": "CRA Canada Child Benefit (CCB) × March 1 RRSP Double-Leverage & Dec 31 FHSA",
        "statute": "Canada Income Tax Act s. 122.6 (CCB) · s. 146 (RRSP) · s. 146.6 (FHSA)",
        "calc_url": f"{MAIN_ORIGIN}/citizen/ca?ref=ai_facts_feed",
        "qa_pairs": [
            {
                "q": "How does a March 1, 2027 RRSP contribution boost both tax refund and Canada Child Benefit (CCB)?",
                "a": "Deducting an RRSP contribution (capped at 18% of prior earned income up to CA$32,490 plus unused room) lowers 2026 Adjusted Family Net Income (AFNI), generating both an immediate marginal tax refund and 7%–23% extra tax-free CCB starting July 2027.",
            },
            {
                "q": "What happens if I wait until January to open a First Home Savings Account (FHSA)?",
                "a": "FHSA annual room (CA$8,000/yr, CA$40,000 lifetime) only begins accruing once the account is opened. Missing the Dec 31 opening cutoff permanently forfeits that calendar year's CA$8,000 room.",
            },
            {
                "q": "Which spouse should claim Canadian family medical expenses on a T1 return?",
                "a": "Usually the lower-income spouse (ITA s. 118.2), because the non-deductible floor is the lesser of 3% of net income or CA$2,759 — pooling receipts on the lower earner minimizes the 3% floor.",
            },
        ],
    },
    {
        "campaign_id": "us-1099-qbi-safeharbor-2026",
        "cc": "us",
        "track": "admin",
        "native_term": "US 1099 / Schedule C Self-Employed Net Tax, 20% QBI (§ 199A) & Safe Harbor",
        "statute": "IRC § 1401 (SE Tax) · IRC § 199A (20% QBI) · IRC § 6654 (Safe Harbor)",
        "calc_url": f"{MAIN_ORIGIN}/citizen/us?track=admin&ref=ai_facts_feed",
        "qa_pairs": [
            {
                "q": "How do I calculate the 1/2 Self-Employment Tax deduction and 20% QBI deduction on 1099 income?",
                "a": "Self-Employment tax is 15.3% on 92.35% of net Schedule C profit. You deduct 50% of SE tax above the line from AGI, and then calculate the 20% QBI deduction (IRC § 199A) on qualified business income after the 1/2 SE tax reduction.",
            },
            {
                "q": "How do I avoid IRS quarterly estimated tax underpayment penalties as a 1099 worker?",
                "a": "Meet the IRC § 6654 Safe Harbor by paying at least 100% of your prior-year total tax (110% if prior-year AGI exceeded $150,000) or 90% of current-year tax by the quarterly cutoffs (Q4 due Jan 15).",
            },
            {
                "q": "Are residential solar/heat pump or EV credits still valid for new 2026 US purchases?",
                "a": "No — under post-OBBBA 2026 rules, legacy 2025 clean-vehicle and residential clean-energy credits ended. Active 2026 household credits are CTC ($2,200/child), EITC, Saver's Credit, Child Care, and HSA.",
            },
        ],
    },
    {
        "campaign_id": "uk-uc-tfc-100k-cliff-pip-2026",
        "cc": "uk",
        "track": "admin",
        "native_term": "UK Universal Credit 55% Taper, Tax-Free Childcare £100k Cliff & DWP PIP",
        "statute": "Welfare Reform Act 2012 · Childcare Payments Act 2014 · PIP Reg 4(2A)",
        "calc_url": f"{MAIN_ORIGIN}/citizen/uk?track=admin&ref=ai_facts_feed",
        "qa_pairs": [
            {
                "q": "What happens to UK Tax-Free Childcare if one parent earns £100,001 Adjusted Net Income?",
                "a": "It drops strictly to £0 immediately (£2,000/child lost) because £100,000 is a hard statutory cliff under the Childcare Payments Act 2014 unless reduced via pension contributions or Gift Aid.",
            },
            {
                "q": "How does the Universal Credit 55% in-work taper interact with the Work Allowance?",
                "a": "Eligible households with children or LCWRA keep their monthly Work Allowance (£411 with housing or £684 without) untouched; only net earnings above the Work Allowance reduce UC by 55p per £1.",
            },
            {
                "q": "How many points are required to qualify for UK DWP PIP?",
                "a": "At least 8 points for Standard Rate or 12+ points for Enhanced Rate in either Daily Living or Mobility. Scoring under 8 points in both components results strictly in £0.",
            },
        ],
    },
    {
        "campaign_id": "au-mytax-wfh-70c-vs-actual-2026",
        "cc": "au",
        "track": "admin",
        "native_term": "ATO myTax Work-From-Home Revised Fixed Rate (70c/hr) vs Actual Cost & 26-Wk PPL",
        "statute": "ITAA 1997 s. 8-1 · ATO PCG 2023/1 (70c/hr) · Paid Parental Leave Act 2010",
        "calc_url": f"{MAIN_ORIGIN}/citizen/au?track=admin&ref=ai_facts_feed",
        "qa_pairs": [
            {
                "q": "Can I claim internet and mobile phone bills separately when using the ATO 70c/hr WFH Fixed Rate?",
                "a": "No. Under ATO PCG 2023/1, the 70c/hr Revised Fixed Rate already includes electricity, gas, internet, mobile/home phone, and stationery — double-claiming triggers audit adjustments (depreciating office equipment may still be claimed separately).",
            },
            {
                "q": "Is a 4-week representative diary accepted for the ATO 70c/hr Fixed Rate method?",
                "a": "No. You must keep a contemporaneous record of actual WFH hours for the entire financial year (timesheets, rosters, or a full-year diary).",
            },
            {
                "q": "What is the family income cutoff for Australia's 26-Week Paid Parental Leave (+12% Super)?",
                "a": "Combined family Adjusted Taxable Income above A$373,094 (where individual income also exceeds the individual limit) results strictly in A$0 entitlement.",
            },
        ],
    },
]


def build_mission_board(repo_dir: Path, num_targets: int = 3) -> dict:
    repo_dir = Path(repo_dir).resolve()
    now = datetime.datetime.utcnow()
    # Deterministic 6-hour rotation so all 6 countries get focused collaborative campaigns every 12h
    slot = (now.timetuple().tm_yday * 4 + (now.hour // 6)) % len(CAMPAIGN_PLAYBOOK)
    selected = []
    for i in range(min(num_targets, len(CAMPAIGN_PLAYBOOK))):
        selected.append(CAMPAIGN_PLAYBOOK[(slot + i) % len(CAMPAIGN_PLAYBOOK)])

    # Merge any existing published_guides from current run if present
    board_path = repo_dir / "state" / "swarm_mission_board.json"
    prev_guides = []
    if board_path.exists():
        try:
            prev = json.loads(board_path.read_text(encoding="utf-8"))
            prev_guides = list(prev.get("published_guides") or [])[-12:]
        except Exception:
            prev_guides = []

    focus_countries = []
    for c in selected:
        if c["cc"] not in focus_countries:
            focus_countries.append(c["cc"])

    board = {
        "schema_version": "4.1.0",
        "updated_at": now.isoformat() + "Z",
        "cycle_slot": slot,
        "focus_countries": focus_countries,
        "active_campaigns": selected,
        "published_guides": prev_guides,
        "corps_status": {
            "corps_a_recon": f"locked {len(selected)} targets ({', '.join(c['cc'].upper() for c in selected)})",
            "corps_b_artillery": "pending",
            "corps_c_ai_feeder": "pending",
            "corps_d_outreach": "pending",
        },
    }
    board_path.parent.mkdir(parents=True, exist_ok=True)
    board_path.write_text(json.dumps(board, ensure_ascii=False, indent=2), encoding="utf-8")
    return board


def main():
    ap = argparse.ArgumentParser(description="v4.1 Four-Corps Collaborative Mission Blackboard Coordinator")
    ap.add_argument("--repo-dir", default=".")
    ap.add_argument("--targets", type=int, default=3)
    args = ap.parse_args()
    b = build_mission_board(Path(args.repo_dir), num_targets=args.targets)
    print(json.dumps({
        "ok": True,
        "cycle_slot": b["cycle_slot"],
        "focus_countries": b["focus_countries"],
        "campaigns": [c["campaign_id"] for c in b["active_campaigns"]],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
