#!/usr/bin/env python3
"""
v4.1.2 Data-Driven Four-Corps Collaborative Swarm Mission Blackboard (swarm_mission_coordinator.py)
==================================================================================================
Reads real traffic/calculator heat from `state/jarvis_analytics.db` (`country_timeseries`)
and automatically tilts 67% (2 of 3 campaign slots) of Four-Corps firepower onto the
Top-2 highest-traffic hotspot countries (e.g. US & JP), while rotating the remaining
33% (1 of 3 slot) across DE / UK / CA / AU!
"""
from __future__ import annotations

import argparse
import datetime
import json
import sqlite3
from pathlib import Path

MAIN_ORIGIN = "https://civicpolicydesk.xyz"

CAMPAIGN_PLAYBOOK = [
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
        "campaign_id": "us-ctc-fafsa-aotc-cliff-2026",
        "cc": "us",
        "track": "life",
        "native_term": "US 2026/2027 CTC ($2,200) · FAFSA Pell ($7,395) · AOTC ($2,500) & ACA Cliff",
        "statute": "IRC § 24 (CTC) · Higher Education Act (FAFSA Pell) · IRC § 25A (AOTC) · IRC § 36B (ACA)",
        "calc_url": f"{MAIN_ORIGIN}/citizen/us?track=life&ref=ai_facts_feed",
        "qa_pairs": [
            {
                "q": "Does primary home equity or a 401(k)/IRA count as a parent asset on the 2026/2027 FAFSA?",
                "a": "No. Primary residence equity and qualified retirement accounts (401(k), IRA, 403(b)) are strictly excluded from FAFSA parent assets; misreporting them inflates your SAI and reduces Pell Grant eligibility.",
            },
            {
                "q": "What is the 2026/2027 MAGI phase-out for the $2,500 American Opportunity Tax Credit (AOTC)?",
                "a": "For Married Filing Jointly, AOTC phases out linearly between $160,000 and $180,000 MAGI (strictly $0 at $180,000+); for Single filers it phases out between $80,000 and $90,000.",
            },
            {
                "q": "How much is the 2026 federal Child Tax Credit and when does it phase out?",
                "a": "Up to $2,200 per qualifying child under age 17, phasing out by $50 per $1,000 of MAGI above $400,000 (MFJ) or $200,000 (Single/HOH).",
            },
        ],
    },
    {
        "campaign_id": "jp-furusato-jan10-medical-2026",
        "cc": "jp",
        "track": "admin",
        "native_term": "日本 ふるさと納税 12/31締切・1/10ワンストップ補救 × 医療費控除 vs セルフメディケーション最適判定",
        "statute": "地方税法・所得税法第73条（医療費控除）・租税特別措置法第41条の17",
        "calc_url": f"{MAIN_ORIGIN}/citizen/jp?track=admin&ref=ai_facts_feed",
        "qa_pairs": [
            {
                "q": "ふるさと納税のワンストップ特例（1/10必着）に間に合わない、または医療費控除を併用するとどうなりますか？",
                "a": "ワンストップ特例は全件自動無効になりますが控除自体は消滅しません。翌年2/16〜3/15の確定申告（還付申告は5年間可）で全自治体の寄附額を合算転記すれば全額復活します。",
            },
            {
                "q": "医療費控除（10万円超）とセルフメディケーション税制（1.2万円超・上限8.8万円）は併用できますか？",
                "a": "併用不可です。どちらか控除額が大きい有利な一方のみを選択します。高額療養費・民間保険の入院給付金は該当医療費のみから差し引きます（所得税法第73条）。",
            },
            {
                "q": "2026年 出生後休業支援給付金（手取り実質10割）の月給上限はいくらですか？",
                "a": "雇用保険法の賃金日額上限（月給基準約47.1万円）で封頂され、対象期間内に両親それぞれ通算14日以上の育休取得が+13%上乗せ要件です。",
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
                "a": "No. Under ATO PCG 2023/1, the 70c/hr Revised Fixed Rate already includes electricity, gas, internet, mobile/home phone, and stationery — double-claiming triggers audit adjustments.",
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


def load_country_heat_from_sqlite(repo_dir: Path) -> list[dict]:
    """Read latest cumulative views/vh_b2c/calcs per country from state/jarvis_analytics.db."""
    db_path = repo_dir / "state" / "jarvis_analytics.db"
    ranked = []
    if db_path.exists():
        try:
            con = sqlite3.connect(str(db_path))
            cur = con.cursor()
            row = cur.execute("SELECT MAX(ts_utc) FROM country_timeseries").fetchone()
            max_ts = row[0] if row and row[0] else None
            if max_ts:
                rows = cur.execute(
                    "SELECT LOWER(cc), views, vh_b2c, calcs FROM country_timeseries WHERE ts_utc = ?",
                    (max_ts,),
                ).fetchall()
                # Also compute recent 24h calc delta per country for v5.1 winner-expansion
                prev_ts_row = cur.execute(
                    "SELECT MIN(ts_utc) FROM country_timeseries WHERE ts_utc >= datetime(?, '-24 hours')",
                    (max_ts,),
                ).fetchone()
                prev_ts = prev_ts_row[0] if prev_ts_row and prev_ts_row[0] else max_ts
                prev_calcs = {}
                for pcc, pcalc in cur.execute(
                    "SELECT LOWER(cc), calcs FROM country_timeseries WHERE ts_utc = ?",
                    (prev_ts,),
                ).fetchall():
                    prev_calcs[pcc] = int(pcalc or 0)
                for cc, views, vh_b2c, calcs in rows:
                    if cc in ("us", "jp", "de", "uk", "au", "ca"):
                        v, vh, c = int(views or 0), int(vh_b2c or 0), int(calcs or 0)
                        irate = round(c / vh, 3) if vh > 0 else 0.0
                        cdelta = max(0, c - prev_calcs.get(cc, c))
                        # Weight by real views + human engagement + interaction-rate winner boost + year-end urgency
                        now_d = datetime.datetime.utcnow().date()
                        urg_boost = 60 if (cc == "jp" and now_d <= datetime.date(2026, 12, 31)) else (25 if (cc == "us" and now_d <= datetime.date(2026, 12, 31)) else 0)
                        winner_boost = int(round(irate * 80)) + cdelta * 25
                        score = v + vh * 5 + c * 3 + urg_boost + winner_boost
                        ranked.append({
                            "cc": cc,
                            "views": v,
                            "vh_b2c": vh,
                            "calcs": c,
                            "interaction_rate": irate,
                            "calc_delta_24h": cdelta,
                            "heat_score": score,
                        })
            con.close()
        except Exception:
            ranked = []
    ranked.sort(key=lambda x: (-x["heat_score"], x["cc"]))
    if len(ranked) < 2:
        ranked = [
            {"cc": "us", "views": 112, "vh_b2c": 26, "calcs": 10, "heat_score": 272},
            {"cc": "jp", "views": 78, "vh_b2c": 10, "calcs": 5, "heat_score": 143},
        ]
    return ranked


def build_mission_board(repo_dir: Path, num_targets: int = 3) -> dict:
    repo_dir = Path(repo_dir).resolve()
    now = datetime.datetime.utcnow()
    slot = now.timetuple().tm_yday * 4 + (now.hour // 6)

    # Read real SQLite country heat -> allocate 67% (2 of 3 slots) to Top-2 hottest countries!
    heat_ranking = load_country_heat_from_sqlite(repo_dir)
    top2_ccs = [x["cc"] for x in heat_ranking[:2]]
    rest_ccs = [cc for cc in ("de", "uk", "ca", "au", "us", "jp") if cc not in top2_ccs]

    by_cc = {}
    for camp in CAMPAIGN_PLAYBOOK:
        by_cc.setdefault(camp["cc"], []).append(camp)

    selected = []
    # Slot 1 & Slot 2 (66.7% firepower): Top-2 hottest countries (rotating among their sub-campaigns)
    for cc in top2_ccs:
        cands = by_cc.get(cc) or []
        if cands:
            selected.append(cands[slot % len(cands)])

    # Slot 3 (33.3% firepower): Rotate across remaining 4 countries (DE / UK / CA / AU)
    if rest_ccs and len(selected) < num_targets:
        rot_cc = rest_ccs[slot % len(rest_ccs)]
        cands = by_cc.get(rot_cc) or []
        if cands:
            selected.append(cands[0])

    # Merge any existing published_guides from prior runs
    board_path = repo_dir / "state" / "swarm_mission_board.json"
    prev_guides = []
    if board_path.exists():
        try:
            prev = json.loads(board_path.read_text(encoding="utf-8"))
            prev_guides = list(prev.get("published_guides") or [])[-18:]
        except Exception:
            prev_guides = []

    focus_countries = []
    for c in selected:
        if c["cc"] not in focus_countries:
            focus_countries.append(c["cc"])

    # v5.1 Winner Expansion Targets: rank by interaction_rate (calcs / vh_b2c) + 24h calc delta
    winner_candidates = sorted(
        heat_ranking,
        key=lambda x: (-float(x.get("interaction_rate", 0.0)), -int(x.get("calc_delta_24h", 0)), -int(x.get("calcs", 0)), x["cc"]),
    )
    winner_expansion_targets = [
        {
            "cc": w["cc"].upper(),
            "vh_b2c": w.get("vh_b2c", 0),
            "calcs": w.get("calcs", 0),
            "interaction_rate": w.get("interaction_rate", 0.0),
            "calc_delta_24h": w.get("calc_delta_24h", 0),
            "expansion_action": f"Auto-boost {w['cc'].upper()} long-tail guides & PDF-audit hooks (interaction_rate={w.get('interaction_rate', 0.0):.1%}, 24h_calc_delta=+{w.get('calc_delta_24h', 0)})",
        }
        for w in winner_candidates[:3]
    ]

    board = {
        "schema_version": "5.1.0",
        "updated_at": now.isoformat() + "Z",
        "cycle_slot": slot,
        "firepower_split": f"67% Top-2 Hotspots ({'/'.join(x.upper() for x in top2_ccs)}) + 33% Rotation ({focus_countries[-1].upper() if len(focus_countries) > 2 else 'ALL'})",
        "heat_ranking": heat_ranking[:6],
        "winner_expansion_targets": winner_expansion_targets,
        "focus_countries": focus_countries,
        "active_campaigns": selected,
        "published_guides": prev_guides,
        "corps_status": {
            "corps_a_recon": f"locked {len(selected)} targets ({', '.join(c['cc'].upper() for c in selected)}) via SQLite heat",
            "corps_b_artillery": "pending",
            "corps_c_ai_feeder": "pending",
            "corps_d_outreach": "pending",
        },
    }
    board_path.parent.mkdir(parents=True, exist_ok=True)
    board_path.write_text(json.dumps(board, ensure_ascii=False, indent=2), encoding="utf-8")
    return board


def main():
    ap = argparse.ArgumentParser(description="v4.1.2 Data-Driven Four-Corps Mission Blackboard Coordinator")
    ap.add_argument("--repo-dir", default=".")
    ap.add_argument("--targets", type=int, default=3)
    args = ap.parse_args()
    b = build_mission_board(Path(args.repo_dir), num_targets=args.targets)
    print(json.dumps({
        "ok": True,
        "firepower_split": b["firepower_split"],
        "focus_countries": b["focus_countries"],
        "heat_top3": b["heat_ranking"][:3],
        "campaigns": [c["campaign_id"] for c in b["active_campaigns"]],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
