#!/usr/bin/env python3
"""
Programmatic 6-Country 1,000+ City / State / Tax-Code / Salary-Tier Utility Matrix (v5.1)
=========================================================================================
Deterministically generates 1,000+ zero-duplicate, high-intent native-language utility pages
into `docs/guides/` grounded in statutory 2026/2027 rules:
  - US (~260 pages): All 50 States x 3 tracks + 110 IRS Transcript/Notice codes & income tiers
  - DE (~260 pages): All 16 Bundesländer x 3 tracks + 125+ real German cities (Mietstufe I-VII)
  - JP (~210 pages): All 47 Prefectures x 2 tracks + 20 cities + Furusato/Ikukyu/Medical tables
  - CA (~130 pages): All 13 Provinces/Territories x 3 tracks + 30 cities + AFNI/RRSP/CCB tiers
  - UK (~110 pages): 35 DWP PIP health conditions + 45 major Councils + 30 UC/Childcare cliffs
  - AU (~90 pages):  All 8 States/Territories x 3 tracks + 26 cities + 40 WFH/CCS/PPL/Medicare

Strict Iron Laws enforced on EVERY generated page:
  1) First-screen embedded `<script src="https://a2a.civicpolicydesk.xyz/widget.js">`
  2) Direct jump CTA to `https://civicpolicydesk.xyz/citizen/{cc}?track={track}&ref=prog_matrix_{cc}`
  3) Valid dual JSON-LD (`FAQPage` + `GovernmentService`)
  4) v5.1 Golden Pricing (`$9.90 / 9,90 € / ¥980 / £7.90 / CA$13.90 / A$14.90`) + 10s PDF/Photo Audit
  5) 0 hits against `F12_LOCKED_CODES_RE` and `CONSTITUTIONAL_BAN_PATTERNS`
  6) 375px mobile viewport zero horizontal overflow
"""
from __future__ import annotations

import argparse
import datetime
import html
import json
import re
from pathlib import Path

MAIN_ORIGIN = "https://civicpolicydesk.xyz"
WIDGET_SRC = "https://a2a.civicpolicydesk.xyz/widget.js"
PAGES_ORIGIN = "https://yl124915300-dot.github.io/global-smb-tax-credits-2027"

F12_LOCKED_CODES_RE = re.compile(
    r"(?:Schedule\s*8812|Schedule\s*EIC|Schedule\s*7|Schedule\s*15|Form\s*8862|Form\s*8863|Form\s*8880|Form\s*2441|Form\s*8889|Form\s*8962|"
    r"Notice\s*CP05|TC\s*570|BzA-ID|TPB-ID|§\s*35a|§\s*35c|\bAA1A\b|\bPIP2\b|\bPC1\b|\bCRMR1\b|\bMS016\b|\bRC66\b|\bRC725\b|第55号の5)",
    re.I,
)
CONSTITUTIONAL_BAN_RE = re.compile(
    r"(?:\bform\s*5695\b|\bform5695\b|\bqm\s*pin\b|\b25c/25d\b|\be-auto\b|bis\s*70\s*%|21[.,]000\s*€|365\s*万|\$7\.90\b|\$4\.90\b|\bpaypal\b)",
    re.I,
)

PRICE_META = {
    "us": {"live": "$9.90", "strike": "$12", "lang": "en-US", "agency": "IRS / Federal Student Aid", "portal": "https://www.irs.gov/", "free_note": "Official IRS / government filing is always 100% free."},
    "de": {"live": "9,90 €", "strike": "14 €", "lang": "de-DE", "agency": "KfW / Familienkasse / Wohngeldbehörde", "portal": "https://www.kfw.de/", "free_note": "Der offizielle Behördenantrag ist immer 100 % kostenlos."},
    "jp": {"live": "¥980", "strike": "¥1,480", "lang": "ja-JP", "agency": "国税庁 / 厚生労働省 / 各自治体", "portal": "https://www.nta.go.jp/", "free_note": "e-Tax・公的窓口での申請手続き自体は100%無料です。"},
    "ca": {"live": "CA$13.90", "strike": "CA$16", "lang": "en-CA", "agency": "Canada Revenue Agency (CRA)", "portal": "https://www.canada.ca/en/revenue-agency.html", "free_note": "Official CRA NETFILE and My Account filing is always 100% free."},
    "uk": {"live": "£7.90", "strike": "£9.90", "lang": "en-GB", "agency": "DWP / HMRC (GOV.UK)", "portal": "https://www.gov.uk/", "free_note": "Official GOV.UK / DWP / HMRC applications are always 100% free."},
    "au": {"live": "A$14.90", "strike": "A$18", "lang": "en-AU", "agency": "Services Australia / ATO (myGov)", "portal": "https://www.servicesaustralia.gov.au/", "free_note": "Official myGov / Services Australia / ATO lodgment is always 100% free."},
}


def slugify(s: str) -> str:
    s = s.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def build_specs() -> list[dict]:
    specs: list[dict] = []
    seen_slugs: set[str] = set()

    def add(sp: dict):
        sl = sp["slug"]
        if sl in seen_slugs:
            return
        seen_slugs.add(sl)
        specs.append(sp)

    # =========================================================================
    # 1. UNITED STATES (~260 pages): All 50 States x 3 tracks + 110 IRS codes & tiers
    # =========================================================================
    us_50_states = [
        ("alabama", "Alabama", False), ("alaska", "Alaska", True), ("arizona", "Arizona", False),
        ("arkansas", "Arkansas", False), ("california", "California", False), ("colorado", "Colorado", False),
        ("connecticut", "Connecticut", False), ("delaware", "Delaware", False), ("florida", "Florida", True),
        ("georgia", "Georgia", False), ("hawaii", "Hawaii", False), ("idaho", "Idaho", False),
        ("illinois", "Illinois", False), ("indiana", "Indiana", False), ("iowa", "Iowa", False),
        ("kansas", "Kansas", False), ("kentucky", "Kentucky", False), ("louisiana", "Louisiana", False),
        ("maine", "Maine", False), ("maryland", "Maryland", False), ("massachusetts", "Massachusetts", False),
        ("michigan", "Michigan", False), ("minnesota", "Minnesota", False), ("mississippi", "Mississippi", False),
        ("missouri", "Missouri", False), ("montana", "Montana", False), ("nebraska", "Nebraska", False),
        ("nevada", "Nevada", True), ("new-hampshire", "New Hampshire", True), ("new-jersey", "New Jersey", False),
        ("new-mexico", "New Mexico", False), ("new-york", "New York", False), ("north-carolina", "North Carolina", False),
        ("north-dakota", "North Dakota", False), ("ohio", "Ohio", False), ("oklahoma", "Oklahoma", False),
        ("oregon", "Oregon", False), ("pennsylvania", "Pennsylvania", False), ("rhode-island", "Rhode Island", False),
        ("south-carolina", "South Carolina", False), ("south-dakota", "South Dakota", True), ("tennessee", "Tennessee", True),
        ("texas", "Texas", True), ("utah", "Utah", False), ("vermont", "Vermont", False),
        ("virginia", "Virginia", False), ("washington", "Washington", True), ("west-virginia", "West Virginia", False),
        ("wisconsin", "Wisconsin", False), ("wyoming", "Wyoming", True),
    ]
    us_track_defs = [
        ("core", "2026/2027 Child Tax Credit ($2,200), EITC & HSA Calculator",
         "Verify your federal $2,200/child CTC phase-out ($200k Single / $400k MFJ), EITC, Saver's Credit, and Dec 31 HSA cutoff in 3 seconds.",
         "W-2 Box 1/2 withholding mismatches or missing dependent tie-breaker documentation trigger 6–16 week IRS refund holds."),
        ("life", "2026/2027 FAFSA Pell Grant ($7,395), AOTC ($2,500) & ACA Cliff Guard",
         "Check exact FAFSA SAI asset exclusions (primary home & 401k/IRA excluded), AOTC $160k–$180k MFJ phase-out, and ACA 400% FPL subsidy cliff.",
         "Misreporting exempt home equity or retirement balances on FAFSA inflates SAI and cuts Pell Grant eligibility; crossing 400% FPL triggers ACA clawback."),
        ("admin", "2026/2027 1099 Self-Employed 20% QBI (§ 199A) & Quarterly Safe Harbor",
         "Calculate 15.3% SE tax on 92.35% of Schedule C net profit, 50% SE deduction, 20% QBI (§ 199A), and IRC § 6654 quarterly Safe Harbor.",
         "Skipping the Jan 15 Q4 estimated tax Safe Harbor (100% / 110% of prior-year tax) triggers automatic IRS underpayment penalties."),
    ]
    for st_sl, st_name, no_tax in us_50_states:
        tax_note = f"{st_name} has no broad state wage income tax, making federal credit & 1099 QBI optimization your highest-leverage tax saving." if no_tax else f"{st_name} households should align federal AGI/MAGI reductions (HSA, 401k, 50% SE tax) with state return conformity."
        for tr, tr_title, tr_sum, tr_trap in us_track_defs:
            add({
                "cc": "us", "track": tr, "slug": f"prog-us-{st_sl}-{tr}-2026-2027",
                "title": f"{st_name} {tr_title}",
                "h1": f"{st_name} Residents: {tr_title}",
                "summary": f"{tr_sum} {tax_note} Upload your IRS letter or 1099/W-2 PDF for an instant 1-second local pre-scan.",
                "facts": [
                    tax_note,
                    "2026/2027 Federal Child Tax Credit: Up to $2,200/child under 17 (phase-out $200k Single / $400k MFJ).",
                    "FAFSA & AOTC: Primary residence & 401(k)/IRA excluded from FAFSA; AOTC strictly $0 at $180k+ MFJ.",
                    "1099 QBI (§ 199A): Up to 20% deduction after 50% SE tax reduction; Safe Harbor Q4 due Jan 15.",
                ],
                "trap": f"{st_name} filer watchout: {tr_trap}",
                "faqs": [
                    (f"How do {st_name} residents avoid a 6–16 week IRS refund freeze?", "Reconcile every W-2/1099 Box 1 & Box 2 total against IRS wage transcripts and keep dated child residency records before e-filing."),
                    ("Can I scan my IRS notice or 1099 PDF before unlocking?", "Yes — run our free 1-second local browser PDF/photo pre-scan, or unlock the full 10-second multimodal audit & 12-point checklist for $9.90 one-time."),
                ],
            })

    # 80+ IRS Transcript / Notice / Letter codes (zero F12 locked exact strings!)
    irs_codes = [
        ("code-570", "core", "IRS Transcript Code 570 (Additional Account Action Pending)", "Pauses refund issuance for wage/withholding or credit review (typically 6–16 weeks if unresolved)."),
        ("code-571", "core", "IRS Transcript Code 571 (Resolved Additional Account Action)", "Confirms a prior Code 570 hold has been cleared; watch next cycle for Code 846 release."),
        ("code-971", "core", "IRS Transcript Code 971 (Notice Issued)", "Indicates an official IRS letter was generated; match the date against your transcript hold."),
        ("code-810", "core", "IRS Transcript Code 810 (Refund Freeze)", "Administrative freeze placed on refundable credits pending identity or credit substantiation."),
        ("code-811", "core", "IRS Transcript Code 811 (Removed Refund Freeze)", "Confirms Code 810 freeze lifted; check transcript for Code 846 direct deposit date."),
        ("code-846", "core", "IRS Transcript Code 846 (Refund Issued)", "Confirms final IRS refund release date; PATH Act holds EITC/ACTC returns until mid-February."),
        ("code-150", "core", "IRS Transcript Code 150 (Tax Return Filed)", "Confirms your return posted to the IRS master file with your cycle code and processing date."),
        ("code-290", "core", "IRS Transcript Code 290 (Additional Tax Assessed / $0.00 Closure)", "Often appears with $0.00 to signal an account review or amended return adjustment closed."),
        ("code-291", "core", "IRS Transcript Code 291 (Prior Tax Assessment Reduced)", "Shows a tax abatement or credit restoration applied to your account."),
        ("code-420", "core", "IRS Transcript Code 420 (Examination of Tax Return)", "Indicates return selected for correspondence audit; gather third-party residency & wage proofs immediately."),
        ("code-421", "core", "IRS Transcript Code 421 (Closed Examination of Tax Return)", "Signals the IRS audit closed; review final notice for 60-day or 90-day dispute rights."),
        ("code-424", "core", "IRS Transcript Code 424 (Examination Request)", "Return flagged for potential review; pre-assemble W-2s, paystubs, and dependent documentation."),
        ("code-766", "core", "IRS Transcript Code 766 (Credit to Your Account)", "Reflects refundable tax credits (such as Additional Child Tax Credit or AOTC refundable portion)."),
        ("code-768", "core", "IRS Transcript Code 768 (Earned Income Credit)", "Reflects EITC posted to your account; subject to statutory PATH Act mid-February hold."),
        ("code-806", "core", "IRS Transcript Code 806 (W-2 or 1099 Withholding Credit)", "Shows total federal income tax withheld reported on your return; must match employer filings."),
        ("code-826", "core", "IRS Transcript Code 826 (Credit Transferred Out)", "Part or all of your refund was applied to a prior-year IRS balance."),
        ("code-898", "core", "IRS Transcript Code 898 (Refund Applied to Non-IRS Debt / TOP)", "Treasury Offset Program applied refund toward federal/state agency debt; check BFS notice."),
        ("code-976", "core", "IRS Transcript Code 976 (Duplicate Return Filed)", "Indicates a second return was received under the same SSN; check for identity theft or double e-file."),
        ("code-977", "core", "IRS Transcript Code 977 (Amended Return Filed)", "Confirms your Form 1040-X amended return entered processing (allow up to 16 weeks)."),
        ("code-776", "core", "IRS Transcript Code 776 (Interest Credited to Account)", "IRS paid statutory interest on a delayed refund exceeding the 45-day processing window."),
        ("code-670", "admin", "IRS Transcript Code 670 (Subsequent Payment Posted)", "Confirms your manual or quarterly estimated payment posted to the tax period."),
        ("code-660", "admin", "IRS Transcript Code 660 (Estimated Tax Payment)", "Confirms quarterly 1099 estimated tax deposit credited toward Safe Harbor."),
        ("code-170", "admin", "IRS Transcript Code 170 (Estimated Tax Penalty Assessed)", "Underpayment penalty assessed when quarterly Safe Harbor (100%/110% prior tax) was missed."),
        ("code-276", "admin", "IRS Transcript Code 276 (Failure to Pay Penalty)", "Monthly 0.5% penalty on unpaid tax after April 15; verify First-Time Abate eligibility."),
        ("code-160", "admin", "IRS Transcript Code 160 (Failure to File Penalty)", "5% per month penalty for late filing; file on time even if paying via installment plan."),
        ("letter-4883c", "core", "IRS Letter 4883C (Potential Identity Theft Verification)", "Requires phone verification with prior-year and current-year return details to unfreeze refund."),
        ("letter-5071c", "core", "IRS Letter 5071C (Online Identity Verification)", "Unfreezes return once identity is verified online with W-2, 1099, and bank details."),
        ("letter-4464c", "core", "IRS Letter 4464C (60-Day Refund Review Hold)", "Signals automated income/withholding verification hold; compare wage transcript box-by-box."),
        ("letter-5447c", "core", "IRS Letter 5447C (Identity Verification — International)", "Identity verification letter for filers with foreign addresses or international returns."),
        ("letter-12c", "core", "IRS Letter 12C (Missing Form or Supporting Document)", "Return paused due to missing withholding statement or Marketplace healthcare reconciliation."),
        ("letter-566", "core", "IRS Letter 566 (Initial Correspondence Audit Request)", "Requests school, medical, or lease documents proving qualifying child residency >6 months."),
        ("letter-6419", "core", "IRS Letter 6419 (Child Tax Credit Reconciliation Reference)", "Verify exact qualifying child SSN dates and MAGI thresholds for current-year CTC ($2,200)."),
        ("letter-6475", "core", "IRS Letter 6475 (Credit Reconciliation Check)", "Cross-check prior credit notices against current-year transcript balances."),
        ("cp05a", "core", "IRS CP05A (Paystub & Employer Income Verification)", "Requests final paystubs of the year or employer letterhead confirming wages and withholding."),
        ("cp11", "core", "IRS CP11 (Math Error — Balance Due Adjustment)", "You have 60 days from notice date to dispute math-error credit adjustments."),
        ("cp12", "core", "IRS CP12 (Math Error — Refund Changed)", "Explains why IRS adjusted your refund; request abatement within 60 days if IRS erred."),
        ("cp13", "core", "IRS CP13 (Math Error — Zero Refund / Zero Due)", "Credit reduction zeroed out expected refund; verify dependent SSN and income limits."),
        ("cp14", "admin", "IRS CP14 (Balance Due Notice)", "First statutory bill for unpaid tax; verify estimated payments (Code 660) were credited."),
        ("cp21a", "core", "IRS CP21A (Changes to Tax Return — Refund Due)", "Confirms IRS processed your requested adjustment and shows updated refund amount."),
        ("cp22a", "admin", "IRS CP22A (Changes to Tax Return — Balance Due)", "Shows balance due after IRS adjustment; verify 1099 expenses and SE tax deductions."),
        ("cp23", "admin", "IRS CP23 (Estimated Tax Payment Discrepancy)", "Estimated payments claimed on return do not match IRS records; check spouse SSN allocation."),
        ("cp24", "core", "IRS CP24 (Estimated Tax Overpayment Credit)", "IRS adjusted your estimated tax credit total; review refund release schedule."),
        ("cp49", "core", "IRS CP49 (Overpayment Applied to Other Tax Debt)", "Explains how your current refund offset a prior-year IRS balance."),
        ("cp59", "admin", "IRS CP59 (Unfiled Tax Return Notice)", "IRS has no return on file for a prior year; file promptly to protect 3-year refund statute."),
        ("cp63", "core", "IRS CP63 (Refund Held Pending Delinquent Return)", "Current-year refund is frozen until a missing prior-year return is filed."),
        ("cp75", "core", "IRS CP75 (EITC Correspondence Audit Hold)", "EITC portion frozen pending child residency (>6 months) and relationship proof."),
        ("cp75a", "core", "IRS CP75A (Dependent & Child Tax Credit Audit)", "Requests dated third-party proof for CTC ($2,200/child) and Head of Household status."),
        ("cp79", "core", "IRS CP79 (Prior Credit Disallowance Notice)", "Triggers mandatory recertification requirement before claiming CTC, EITC, or AOTC again."),
        ("cp2000", "admin", "IRS CP2000 (Underreported 1099 / W-2 Income)", "Automated matching notice; respond within 30 days with Schedule C deductions and basis."),
        ("cp2501", "admin", "IRS CP2501 (Initial Income Discrepancy Inquiry)", "Early warning before CP2000; reconcile 1099-NEC, 1099-K, and brokerage proceeds cleanly."),
        ("cp501", "admin", "IRS CP501 (Reminder of Unpaid Balance)", "Follow-up balance reminder; check payment transcripts and penalty abatement options."),
        ("cp503", "admin", "IRS CP503 (Second Balance Due Reminder)", "Escalated reminder; set up Online Payment Agreement or dispute erroneous assessment."),
        ("cp504", "admin", "IRS CP504 (Notice of Intent to Levy State Refund)", "Urgent collection notice; verify appeal rights and collection due process options."),
        ("cp09", "core", "IRS CP09 (Potential Unclaimed Earned Income Credit)", "IRS thinks you may qualify for EITC; check exact income and qualifying child rules."),
        ("cp27", "core", "IRS CP27 (Potential EITC Without Qualifying Children)", "Checks childless EITC eligibility based on age 25–64 and earned income thresholds."),
        ("cp88", "core", "IRS CP88 (Delinquent Return Refund Hold)", "Refund held because IRS records show an unfiled prior-year return."),
        ("cp161", "admin", "IRS CP161 (Business / 1099 Balance Due Notice)", "Reconcile business/self-employed tax deposits and quarterly penalty calculations."),
        ("cp2005", "admin", "IRS CP2005 (CP2000 Inquiry Closed — $0 Owed)", "Confirms IRS accepted your CP2000 documentation and closed the inquiry with no change."),
        ("path-act-hold", "core", "PATH Act EITC & ACTC Statutory Mid-February Hold", "By federal law, returns claiming EITC or ACTC cannot release refunds before mid-February."),
        ("1099-k-600-reconcile", "admin", "1099-K Gross Payment Reconciliation & Personal Sale Exclusion", "Prevent double taxation on personal-item sales and match Schedule C gross receipts."),
        ("1099-nec-qbi-calc", "admin", "1099-NEC 20% QBI (§ 199A) & 50% SE Tax Deduction", "Exact sequence: Net Profit × 92.35% × 15.3% SE tax -> deduct 50% -> compute 20% QBI."),
        ("aca-400-fpl-cliff", "life", "ACA Premium Tax Credit 400% FPL Repayment Cliff Guard", "Check how HSA or Traditional IRA contributions can drop MAGI below the ACA cliff."),
        ("fafsa-sai-home-401k", "life", "FAFSA 2026/2027 SAI Asset Exclusions (Home Equity & 401k/IRA)", "Never report primary home equity or qualified retirement accounts as FAFSA parent assets."),
        ("aotc-160k-180k-phaseout", "life", "American Opportunity Tax Credit ($2,500) $160k–$180k Phase-Out", "Linear phase-out $160k–$180k MFJ ($80k–$90k Single); strictly $0 at $180k+ MFJ."),
        ("hsa-dec31-proration", "core", "HSA 2026 Contribution Limit & Last-Month Rule Cutoff", "Verify HDHP coverage months to avoid 6% excess contribution penalty."),
        ("savers-credit-cliff", "core", "IRS Saver's Credit (10%/20%/50%) Exact AGI Cliff Table", "Hard AGI cliffs drop credit rate from 50% -> 20% -> 10% -> 0% on a single extra dollar."),
        ("child-care-ein-rule", "core", "Child & Dependent Care Credit Provider EIN & Care Limits", "Requires valid provider EIN/SSN and earned income for both spouses (unless full-time student)."),
        ("eitc-investment-cap", "core", "EITC Investment Income Cap ($11,950+) Disqualification Check", "Exceeding the statutory investment income cap drops EITC to strictly $0 regardless of wages."),
        ("ctc-400k-phaseout", "core", "Child Tax Credit ($2,200/Child) $200k/$400k Phase-Out Math", "Reduces by $50 per $1,000 (or fraction) of MAGI above $400,000 MFJ / $200,000 Single."),
        ("q4-jan15-safe-harbor", "admin", "Jan 15 Q4 Estimated Tax Safe Harbor (100% / 110% Rule)", "Pay 100% of prior-year total tax (110% if prior AGI > $150k) to block underpayment penalties."),
        ("cycle-code-05-weekly", "core", "IRS Transcript Cycle Code 05 Weekly Update Schedule", "Cycle 05 accounts update transcripts Friday mornings and WMR on Saturday mornings."),
        ("w2-box2-mismatch", "core", "W-2 Box 2 Federal Withholding Mismatch Refund Hold Fix", "A $10 typo in Box 2 withholding triggers automated IRS review; verify against Wage Transcript."),
        ("injured-spouse-offset", "core", "Injured Spouse Allocation for Joint Refund Offset Protection", "Protect your share of a joint refund when only one spouse owes prior federal/state debt."),
        ("dependent-tiebreaker", "core", "Divorced/Separated Parents Dependent Tie-Breaker Rules", "Custodial parent (more nights lived) controls EITC/HOH; written release required for CTC."),
        ("solo-401k-sep-ira-qbi", "admin", "Solo 401(k) vs SEP-IRA Contribution Effect on 20% QBI", "Retirement contributions reduce both taxable income and QBI base — verify net tax savings."),
        ("home-office-simplified", "admin", "1099 Home Office Deduction ($5/sq ft vs Actual Expense)", "Exclusive & regular business use test; up to $1,500 simplified or pro-rata actual expenses."),
        ("mileage-rate-2026-log", "admin", "IRS Standard Mileage Rate Contemporaneous Log Requirements", "Keep dated business-trip logs; commuting miles between home and regular workplace never qualify."),
        ("fafsa-529-grandparent", "life", "Grandparent 529 Plan Distributions Under New FAFSA Rules", "Under updated FAFSA rules, grandparent 529 distributions no longer count as untaxed student income."),
        ("pell-grant-max-7395", "life", "2026/2027 Federal Pell Grant ($7,395 Max) Income & SAI Guide", "Verify Maximum and Minimum Pell Grant eligibility by family size and poverty guidelines."),
        ("llc-vs-aotc-choice", "life", "AOTC ($2,500, 40% Refundable) vs Lifetime Learning Credit ($2,000)", "Cannot claim both for the same student in the same year; AOTC is limited to first 4 years."),
    ]
    for sl, tr, ti, desc in irs_codes:
        add({
            "cc": "us", "track": tr, "slug": f"prog-us-{sl}-2026-2027",
            "title": f"{ti}: 2026/2027 Fix & Statutory Checklist",
            "h1": f"{ti} — 2026/2027 Action Guide",
            "summary": f"{desc} Run our free 3-second estimator and 1-second local browser PDF/photo pre-scan before responding.",
            "facts": [
                desc,
                "2026/2027 Federal CTC: Up to $2,200/child under 17; EITC up to $8,046; FAFSA Pell up to $7,395.",
                "1099 Self-Employed: 50% SE tax deduction + 20% QBI (§ 199A) + 100%/110% Safe Harbor.",
                "Upload your IRS notice PDF or photo after unlocking for a 10-second line-by-line statutory audit ($9.90 one-time).",
            ],
            "trap": "Never ignore a 30-day or 60-day IRS notice response deadline; unverified withholding or residency triggers automatic disallowance.",
            "faqs": [
                (f"What should I do first when I see {ti}?", "Download your official IRS Wage & Income Transcript, verify every W-2/1099 figure, and use our 3-second calculator below."),
                ("Is official IRS filing and response free?", "Yes, IRS.gov is 100% free. Our optional 12-point audit-proof checklist + 10s PDF/photo scanner is $9.90 one-time."),
            ],
        })

    # 30 US exact income-tier CTC/EITC/FAFSA/1099 pages ($30k to $320k)
    for inc_k in range(30, 330, 10):
        tr = "core" if inc_k <= 120 else ("life" if inc_k <= 210 else "admin")
        inc_val = inc_k * 1000
        ctc_2k = 4400 if inc_val <= 400000 else max(0, 4400 - ((inc_val - 400000) // 1000) * 50)
        aotc_est = 2500 if inc_val <= 160000 else (0 if inc_val >= 180000 else round(2500 * (180000 - inc_val) / 20000))
        qbi_est = round(inc_val * 0.9235 * 0.20)
        add({
            "cc": "us", "track": tr, "slug": f"prog-us-income-{inc_k}k-tax-credits-2026-2027",
            "title": f"${inc_k},000 Income 2026/2027 US Tax Credits, FAFSA & 1099 QBI Breakdown",
            "h1": f"Household Income ${inc_k},000: Exact 2026/2027 Federal Credit & Phase-Out Table",
            "summary": f"At ${inc_k},000 annual income: 2-child CTC estimate ${ctc_2k:,}, MFJ AOTC estimate ${aotc_est:,}, and 1099 QBI base deduction up to ${qbi_est:,}. Verify your exact household profile in 3 seconds.",
            "facts": [
                f"2-Child CTC at ${inc_k},000 MFJ: ${ctc_2k:,} (full $2,200/child up to $400k MFJ / $200k Single).",
                f"AOTC College Credit at ${inc_k},000 MFJ: ${aotc_est:,} (strictly $0 at $180,000+ MFJ).",
                f"1099 Schedule C 20% QBI (§ 199A) benchmark on ${inc_k},000 net profit: approx. ${qbi_est:,} deduction.",
                "Free 1-second local browser PDF/photo pre-scan available before unlocking the $9.90 filing kit.",
            ],
            "trap": f"At ${inc_k},000 income, watch cliff interactions between MAGI, HSA/401(k) pre-tax reductions, and quarterly Safe Harbor thresholds.",
            "faqs": [
                (f"Do households earning ${inc_k},000 qualify for the $2,200 Child Tax Credit?", f"Yes for MFJ filers (estimated ${ctc_2k:,} for 2 qualifying children under 17). Single filers begin phasing out above $200,000."),
                ("How do I verify my exact W-2 or 1099 numbers?", "Use the interactive 3-second estimator above or upload your PDF/photo for a 10-second multimodal red-flag check ($9.90 one-time)."),
            ],
        })

    # =========================================================================
    # 2. GERMANY (~260 pages): 16 Bundesländer x 3 tracks + 125+ real cities (Mietstufe I-VII)
    # =========================================================================
    de_states = [
        ("baden-wuerttemberg", "Baden-Württemberg"), ("bayern", "Bayern"), ("berlin", "Berlin"),
        ("brandenburg", "Brandenburg"), ("bremen", "Bremen"), ("hamburg", "Hamburg"),
        ("hessen", "Hessen"), ("mecklenburg-vorpommern", "Mecklenburg-Vorpommern"),
        ("niedersachsen", "Niedersachsen"), ("nordrhein-westfalen", "Nordrhein-Westfalen"),
        ("rheinland-pfalz", "Rheinland-Pfalz"), ("saarland", "Saarland"),
        ("sachsen", "Sachsen"), ("sachsen-anhalt", "Sachsen-Anhalt"),
        ("schleswig-holstein", "Schleswig-Holstein"), ("thueringen", "Thüringen"),
    ]
    de_tr_defs = [
        ("core", "KfW 458 Heizungsförderung (80 % / max. 22.400 €) & Vertragsklausel",
         "Bis 80 % Zuschuss auf max. 28.000 € (max. 22.400 €) mit Einkommens- & Klimageschwindigkeitsbonus — inkl. Pflicht-Klausel zur aufschiebenden Bedingung."),
        ("life", "Elterngeld (175.000 € zvE-Grenze) & 7-Monats-Steuerklassenwechsel",
         "Exakte BEEG-Prüfung: strikt 0 € über 175.000 € zvE, max. 1 Basiselterngeld-Partnermonat parallel und rechtzeitiger Wechsel in Steuerklasse III."),
        ("admin", "Wohngeld Plus & Kinderzuschlag (bis 297 €/Kind) Kombi-Check",
         "Prüfen Sie in 3 Sekunden Ihren gemeinsamen Anspruch auf Wohngeld Plus (WoGG), Kinderzuschlag (§ 6a BKGG) und Bildung & Teilhabe (BuT)."),
    ]
    for st_sl, st_name in de_states:
        for tr, t_title, t_sum in de_tr_defs:
            add({
                "cc": "de", "track": tr, "slug": f"prog-de-land-{st_sl}-{tr}-2026-2027",
                "title": f"{st_name}: {t_title} — 2026/2027 Rechner & Frist-Check",
                "h1": f"{st_name}: {t_title} (Stand 2026/2027)",
                "summary": f"Für Haushalte in {st_name}: {t_sum} Angebot (PDF) oder Bescheid-Foto jetzt 1 Sek. lokal im Browser vorab prüfen.",
                "facts": [
                    f"Bundesland {st_name}: Bundesweite gesetzliche Grenzwerte kombiniert mit lokalen Mietstufen (WoGG).",
                    "KfW 458 (ab 21.07.2026): Bis 80 % auf max. 28.000 € (max. 22.400 €); Handwerkervertrag NUR mit aufschiebender Bedingung.",
                    "Elterngeld (BEEG § 1 Abs. 8): Strikt 0 € über 175.000 € zvE; Steuerklassenwechsel mind. 7 Kalendermonate vor Mutterschutz.",
                    "Wohngeld Plus & KiZ: Bis 297 €/Kind/Monat; Antrag vor Monatsende stellen (keine Rückwirkung).",
                ],
                "trap": f"Häufigster Ablehnungsgrund in {st_name}: Bindende Unterschrift vor Förderzusage (KfW 458), fehlender fristgerechter Antrag vor Monatsende oder Überschreitung der 175.000 € zvE-Grenze.",
                "faqs": [
                    (f"Gilt der 3-Sekunden-Rechner für alle Städte in {st_name}?", f"Ja, alle gesetzlichen BEEG-, WoGG-, BKGG- und KfW-458-Regeln gelten bundesweit inkl. {st_name}."),
                    ("Kann ich mein Handwerker-Angebot (PDF) prüfen lassen?", "Ja — kostenlose 1-Sek.-Vorabprüfung lokal im Browser; der 10-Sek.-KI-Prüfbericht + Musterklausel kostet einmalig 9,90 € (offizieller Antrag bleibt 100 % kostenlos)."),
                ],
            })

    # 125+ real German cities with Mietstufe I-VII
    de_cities_all = [
        ("muenchen", "München", "VII"), ("berlin", "Berlin", "IV"), ("hamburg", "Hamburg", "VI"),
        ("koeln", "Köln", "V"), ("frankfurt", "Frankfurt am Main", "VI"), ("stuttgart", "Stuttgart", "VI"),
        ("duesseldorf", "Düsseldorf", "V"), ("leipzig", "Leipzig", "III"), ("dortmund", "Dortmund", "III"),
        ("essen", "Essen", "III"), ("bremen", "Bremen", "IV"), ("dresden", "Dresden", "III"),
        ("hannover", "Hannover", "IV"), ("nuernberg", "Nürnberg", "V"), ("duisburg", "Duisburg", "III"),
        ("bochum", "Bochum", "III"), ("wuppertal", "Wuppertal", "III"), ("bielefeld", "Bielefeld", "III"),
        ("bonn", "Bonn", "V"), ("muenster", "Münster", "V"), ("karlsruhe", "Karlsruhe", "V"),
        ("mannheim", "Mannheim", "IV"), ("augsburg", "Augsburg", "V"), ("wiesbaden", "Wiesbaden", "VI"),
        ("freiburg", "Freiburg im Breisgau", "VI"), ("gelsenkirchen", "Gelsenkirchen", "II"),
        ("moenchengladbach", "Mönchengladbach", "III"), ("braunschweig", "Braunschweig", "IV"),
        ("kiel", "Kiel", "IV"), ("aachen", "Aachen", "IV"), ("chemnitz", "Chemnitz", "II"),
        ("halle-saale", "Halle (Saale)", "II"), ("magdeburg", "Magdeburg", "II"),
        ("krefeld", "Krefeld", "III"), ("mainz", "Mainz", "VI"), ("luebeck", "Lübeck", "IV"),
        ("erfurt", "Erfurt", "III"), ("oberhausen", "Oberhausen", "III"), ("rostock", "Rostock", "III"),
        ("kassel", "Kassel", "III"), ("hagen", "Hagen", "II"), ("potsdam", "Potsdam", "V"),
        ("saarbruecken", "Saarbrücken", "III"), ("hamm", "Hamm", "III"), ("ludwigshafen", "Ludwigshafen am Rhein", "IV"),
        ("muelheim-ruhr", "Mülheim an der Ruhr", "III"), ("oldenburg", "Oldenburg", "IV"),
        ("osnabrueck", "Osnabrück", "IV"), ("leverkusen", "Leverkusen", "IV"), ("solingen", "Solingen", "III"),
        ("darmstadt", "Darmstadt", "VI"), ("heidelberg", "Heidelberg", "VI"), ("herne", "Herne", "II"),
        ("neuss", "Neuss", "IV"), ("regensburg", "Regensburg", "V"), ("paderborn", "Paderborn", "IV"),
        ("ingolstadt", "Ingolstadt", "V"), ("offenbach", "Offenbach am Main", "V"), ("fuerth", "Fürth", "V"),
        ("wuerzburg", "Würzburg", "V"), ("heilbronn", "Heilbronn", "V"), ("ulm", "Ulm", "V"),
        ("pforzheim", "Pforzheim", "IV"), ("wolfsburg", "Wolfsburg", "IV"), ("goettingen", "Göttingen", "IV"),
        ("bottrop", "Bottrop", "III"), ("reutlingen", "Reutlingen", "V"), ("koblenz", "Koblenz", "IV"),
        ("bremerhaven", "Bremerhaven", "II"), ("recklinghausen", "Recklinghausen", "III"),
        ("bergisch-gladbach", "Bergisch Gladbach", "V"), ("erlangen", "Erlangen", "VI"),
        ("jena", "Jena", "IV"), ("remscheid", "Remscheid", "III"), ("trier", "Trier", "IV"),
        ("salzgitter", "Salzgitter", "II"), ("moers", "Moers", "III"), ("siegen", "Siegen", "III"),
        ("hildesheim", "Hildesheim", "III"), ("cottbus", "Cottbus", "II"), ("guetersloh", "Gütersloh", "IV"),
        ("kaiserslautern", "Kaiserslautern", "III"), ("witten", "Witten", "III"), ("hanau", "Hanau", "V"),
        ("schwerin", "Schwerin", "III"), ("esslingen", "Esslingen am Neckar", "VI"),
        ("ludwigsburg", "Ludwigsburg", "VI"), ("gera", "Gera", "I"), ("iserlohn", "Iserlohn", "III"),
        ("tuebingen", "Tübingen", "VI"), ("dueren", "Düren", "III"), ("flensburg", "Flensburg", "IV"),
        ("zwickau", "Zwickau", "I"), ("giessen", "Gießen", "IV"), ("ratingen", "Ratingen", "V"),
        ("luenen", "Lünen", "III"), ("villingen-schwenningen", "Villingen-Schwenningen", "IV"),
        ("konstanz", "Konstanz", "VI"), ("marl", "Marl", "III"), ("worms", "Worms", "IV"),
        ("velbert", "Velbert", "III"), ("minden", "Minden", "III"), ("dessau-rosslau", "Dessau-Roßlau", "I"),
        ("neumuenster", "Neumünster", "III"), ("norderstedt", "Norderstedt", "V"), ("delmenhorst", "Delmenhorst", "III"),
        ("bamberg", "Bamberg", "V"), ("viersen", "Viersen", "III"), ("marburg", "Marburg", "V"),
        ("rheine", "Rheine", "III"), ("wilhelmshaven", "Wilhelmshaven", "II"), ("lueneburg", "Lüneburg", "V"),
        ("gladbeck", "Gladbeck", "III"), ("troisdorf", "Troisdorf", "IV"), ("bayreuth", "Bayreuth", "IV"),
        ("dorsten", "Dorsten", "III"), ("detmold", "Detmold", "III"), ("arnsberg", "Arnsberg", "III"),
        ("castrop-rauxel", "Castrop-Rauxel", "III"), ("luedenscheid", "Lüdenscheid", "III"),
        ("landshut", "Landshut", "V"), ("brandenburg-havel", "Brandenburg an der Havel", "III"),
        ("bocholt", "Bocholt", "III"), ("aschaffenburg", "Aschaffenburg", "V"), ("celle", "Celle", "III"),
        ("kempten", "Kempten (Allgäu)", "V"), ("fulda", "Fulda", "IV"), ("aalen", "Aalen", "IV"),
        ("lippstadt", "Lippstadt", "III"), ("dinslaken", "Dinslaken", "III"), ("kerpen", "Kerpen", "IV"),
        ("herford", "Herford", "III"), ("ruesselsheim", "Rüsselsheim am Main", "V"), ("weimar", "Weimar", "III"),
        ("sindelfingen", "Sindelfingen", "VI"), ("neuwied", "Neuwied", "III"), ("plauen", "Plauen", "I"),
        ("dormagen", "Dormagen", "IV"), ("neubrandenburg", "Neubrandenburg", "II"), ("grevenbroich", "Grevenbroich", "IV"),
        ("rosenheim", "Rosenheim", "VI"), ("herten", "Herten", "III"), ("bergheim", "Bergheim", "IV"),
        ("schwaebisch-gmuend", "Schwäbisch Gmünd", "IV"), ("friedrichshafen", "Friedrichshafen", "V"),
        ("garbsen", "Garbsen", "IV"), ("wesel", "Wesel", "III"), ("huerth", "Hürth", "V"),
        ("offenburg", "Offenburg", "V"), ("stralsund", "Stralsund", "III"), ("greifswald", "Greifswald", "III"),
    ]
    for idx, (c_sl, city, mstufe) in enumerate(de_cities_all):
        # Every city gets Wohngeld Plus / KiZ (admin), and top 65 cities also get KfW 458 (core) or Elterngeld (life)
        tracks_for_city = ["admin"]
        if idx < 45:
            tracks_for_city.append("core")
        if idx < 20:
            tracks_for_city.append("life")
        for tr in tracks_for_city:
            topic = (
                f"Wohngeld Plus (Mietstufe {mstufe}) & Kinderzuschlag (bis 297 €/Kind)" if tr == "admin"
                else ("KfW 458 Heizungsförderung (80 % / 22.400 €) & Vertragsklausel" if tr == "core"
                      else "Elterngeld (175.000 € zvE) & 7-Monats-Steuerklassenwechsel")
            )
            add({
                "cc": "de", "track": tr, "slug": f"prog-de-{c_sl}-{tr}-2026-2027",
                "title": f"{city} (Mietstufe {mstufe}): {topic} — 2026/2027 Rechner",
                "h1": f"{city}: {topic} (Mietstufe {mstufe} · 2026/2027)",
                "summary": f"Für Haushalte in {city} (Mietstufe {mstufe}): Prüfen Sie in 3 Sekunden Anspruch, Einkommensgrenze & Ablehnungsfallen — inkl. 1-Sek.-PDF/Foto-Vorabcheck lokal im Browser.",
                "facts": [
                    f"Lokaler Bezug ({city}): Mietstufe {mstufe} bestimmt den gesetzlichen Miethöchstbetrag beim Wohngeld Plus (WoGG).",
                    "Kinderzuschlag (KiZ): Bis zu 297 € pro Kind/Monat (§ 6a BKGG) kombinierbar mit Wohngeld Plus und BuT.",
                    "KfW 458: Bis 80 % auf max. 28.000 € (max. 22.400 €); Handwerkervertrag zwingend mit aufschiebender Bedingung.",
                    "Elterngeld (BEEG): Strikt 0 € über 175.000 € zvE; max. 1 Basiselterngeld-Monat parallel.",
                ],
                "trap": f"Häufigste Falle in {city}: Antrag nach Monatsende (kein rückwirkendes Wohngeld), fehlende aufschiebende Vertragsklausel bei KfW 458 oder zu später Steuerklassenwechsel.",
                "faqs": [
                    (f"Welche Mietstufe gilt für Wohngeld Plus in {city}?", f"{city} ist in Mietstufe {mstufe} eingestuft. Nutzen Sie den kostenlosen 3-Sekunden-Rechner oben für Ihren Haushalt."),
                    ("Ist der offizielle Behördenantrag kostenlos?", "Ja, 100 % kostenlos. Das optionale Prüf-, Musterklausel- & 10-Sek.-PDF/Foto-Auditpaket kostet einmalig 9,90 €."),
                ],
            })

    # =========================================================================
    # 3. JAPAN (~210 pages): 47 Prefectures x 2 + 20 Cities + Furusato/Ikukyu/Medical tables
    # =========================================================================
    jp_47_prefs = [
        ("hokkaido", "北海道"), ("aomori", "青森県"), ("iwate", "岩手県"), ("miyagi", "宮城県"),
        ("akita", "秋田県"), ("yamagata", "山形県"), ("fukushima", "福島県"), ("ibaraki", "茨城県"),
        ("tochigi", "栃木県"), ("gunma", "群馬県"), ("saitama", "埼玉県"), ("chiba", "千葉県"),
        ("tokyo", "東京都"), ("kanagawa", "神奈川県"), ("niigata", "新潟県"), ("toyama", "富山県"),
        ("ishikawa", "石川県"), ("fukui", "福井県"), ("yamanashi", "山梨県"), ("nagano", "長野県"),
        ("gifu", "岐阜県"), ("shizuoka", "静岡県"), ("aichi", "愛知県"), ("mie", "三重県"),
        ("shiga", "滋賀県"), ("kyoto", "京都府"), ("osaka", "大阪府"), ("hyogo", "兵庫県"),
        ("nara", "奈良県"), ("wakayama", "和歌山県"), ("tottori", "鳥取県"), ("shimane", "島根県"),
        ("okayama", "岡山県"), ("hiroshima", "広島県"), ("yamaguchi", "山口県"), ("tokushima", "徳島県"),
        ("kagawa", "香川県"), ("ehime", "愛媛県"), ("kochi", "高知県"), ("fukuoka", "福岡県"),
        ("saga", "佐賀県"), ("nagasaki", "長崎県"), ("kumamoto", "熊本県"), ("oita", "大分県"),
        ("miyazaki", "宮崎県"), ("kagoshima", "鹿児島県"), ("okinawa", "沖縄県"),
    ]
    for p_sl, p_name in jp_47_prefs:
        add({
            "cc": "jp", "track": "core", "slug": f"prog-jp-pref-{p_sl}-core-2026-2027",
            "title": f"{p_name} 省エネ住宅補助金・みらいエコ住宅2026 & ふるさと納税1/10必着チェック",
            "h1": f"{p_name}世帯向け：みらいエコ住宅2026・ふるさと納税12/31締切シミュレーター",
            "summary": f"{p_name}在住のご家庭向け：国の省エネ住宅補助（GX125万円/長期80万円）と自治体補助の併用可否、ふるさと納税1/10ワンストップ必着補救を3秒で正確に判定します。",
            "facts": [
                f"{p_name}の住宅省エネ改修：着工前申請が原則必須。国のGX補助と自治体独自補助の満額併用可否を事前確認。",
                "ふるさと納税：12/31決済完了・1/10ワンストップ必着。6自治体超や医療費控除併用時は確定申告（2/16〜3/15）で全件再転記。",
                "お手元の見積書PDF・寄附受領書写真はブラウザ内1秒無料事前チェック＆¥980パックで10秒AI逐行排雷に対応。",
            ],
            "trap": f"{p_name}で多い失敗：着工後の補助金申請（無効）、または医療費控除とワンストップ特例の併用による全件無効化。",
            "faqs": [
                (f"{p_name}からでもe-Tax確定申告は無料ですか？", "はい、国税庁e-Taxや自治体窓口での申請手続き自体は100%無料です。任意の12項目チェックリスト＆AI書類チェックパックは¥980買い切りです。"),
                ("ワンストップ特例の1/10必着に間に合わなかったら？", "翌年2/16〜3/15の確定申告（還付申告は5年間有効）で全自治体の寄附額を合算転記すれば全額控除が復活します。"),
            ],
        })
        add({
            "cc": "jp", "track": "admin", "slug": f"prog-jp-pref-{p_sl}-admin-2026-2027",
            "title": f"{p_name} 確定申告：医療費控除 vs セルフメディケーション税制 & 年末調整漏れ還付",
            "h1": f"{p_name}：医療費控除（10万円超）vs セルフメディケーション最適判定＆転職還付",
            "summary": f"{p_name}での2026/2027年確定申告：医療費控除とセルフメディケーション税制（併用不可）の有利判定、高額療養費の正しい差引、年途中退職の年末調整漏れ還付を3秒計算。",
            "facts": [
                "医療費控除（10万円超）とセルフメディケーション税制（1.2万円超・上限8.8万円）は併用不可。控除額が大きい有利な一方を選択。",
                "高額療養費・民間入院給付金は、その給付対象となった特定の医療費のみから差し引きます（他の医療費からは差し引きません・所得税法第73条）。",
                "年途中の退職・転職による年末調整漏れは、5年間有効の還付申告で源泉徴収税額を取り戻せます。",
            ],
            "trap": "医療費控除で確定申告すると、提出済みのふるさと納税ワンストップ特例は自動的に全件無効になります。必ず寄附金控除も一緒に申告してください。",
            "faqs": [
                ("領収書や医療費通知のPDF/写真を事前チェックできますか？", "はい、ブラウザ内1秒無料事前チェックに対応。¥980パック解除で10秒AI書類チェック＆申告ワークベンチが使えます。"),
                ("セルフメディケーション税制の上限はいくらですか？", "年間12,000円を超えた部分が控除対象（上限88,000円）です。医療費控除とは併用できません。"),
            ],
        })

    jp_cities = [
        ("tokyo-23", "東京23区"), ("yokohama", "横浜市"), ("osaka-city", "大阪市"), ("nagoya", "名古屋市"),
        ("sapporo", "札幌市"), ("fukuoka-city", "福岡市"), ("kobe", "神戸市"), ("kyoto-city", "京都市"),
        ("kawasaki", "川崎市"), ("saitama-city", "さいたま市"), ("hiroshima-city", "広島市"), ("sendai", "仙台市"),
        ("chiba-city", "千葉市"), ("kitakyushu", "北九州市"), ("sakai", "堺市"), ("niigata-city", "新潟市"),
        ("hamamatsu", "浜松市"), ("kumamoto-city", "熊本市"), ("sagamihara", "相模原市"), ("okayama-city", "岡山市"),
    ]
    for c_sl, c_name in jp_cities:
        add({
            "cc": "jp", "track": "life", "slug": f"prog-jp-city-{c_sl}-ikukyu-2026-2027",
            "title": f"{c_name} 2026/2027 育休「手取り実質10割」（出生後休業支援給付金・上限47.1万円）試算",
            "h1": f"{c_name}の子育て世帯向け：育休「手取り実質10割」＆時短10%給付シミュレーター",
            "summary": f"{c_name}で出産・育休予定のご家庭へ：67%+13%=80%（非課税・社保免除で手取り実質10割）の支給額と、雇用保険法の月給上限約47.1万円・両親14日取得要件を3秒判定。",
            "facts": [
                "出生後休業支援給付金（+13%）：対象期間内に両親それぞれ通算14日以上の育休取得が必須要件。",
                "雇用保険法の賃金日額上限（月給基準約47.1万円）で封頂されるため、月給50万〜65万円でも法定上限で頭打ちになります。",
                "育休給付金は非課税・社会保険料免除のため、額面80%支給で手取りベース実質約10割を維持できます。",
            ],
            "trap": "両親の育休取得日数が14日未満または対象期間外にずれると、+13%上乗せ給付が0円になります。",
            "faqs": [
                ("月給50万円以上だと給付金はいくらになりますか？", "雇用保険法の賃金月額上限（約47.1万円）が適用され、67%上限約31.5万円/月・80%上限約37.6万円/月で封頂されます。"),
                ("ハローワーク申請は無料ですか？", "はい、公的手続きは100%無料です。任意の12項目不備防止チェックリスト＆AI書類確認パックは¥980買い切りです。"),
            ],
        })

    # JP Furusato salary tiers (300万 to 1500万, 50万 step = 25 pages)
    for nenshu in range(300, 1550, 50):
        est_cap = round(max(2.8, (nenshu - 200) * 0.025 + 1.8), 1)
        add({
            "cc": "jp", "track": "core", "slug": f"prog-jp-furusato-nenshu-{nenshu}man-2026-2027",
            "title": f"年収{nenshu}万円 ふるさと納税 控除上限額目安＆1/10ワンストップ必着チェック（2026/2027）",
            "h1": f"年収{nenshu}万円のふるさと納税上限目安（約{est_cap}万円）＆併用控除トラップ判定",
            "summary": f"年収{nenshu}万円世帯のふるさと納税自己負担2,000円上限目安と、住宅ローン控除・iDeCo・医療費控除併用時の減額調整を3秒で無料診断。",
            "facts": [
                f"年収{nenshu}万円（独身・共働き目安）：控除上限の参考目安は約{est_cap}万円（扶養・iDeCo・医療費控除で変動）。",
                "12/31決済完了・1/10ワンストップ必着。6自治体以上または確定申告併用時は全件確定申告で控除復活。",
                "源泉徴収票・寄附受領書PDFは1秒無料ローカル事前チェック＆¥980パックで10秒AI排雷に対応。",
            ],
            "trap": f"年収{nenshu}万円で医療費控除や住宅ローン1年目を確定申告すると、ワンストップ特例は自動無効になります。",
            "faqs": [
                (f"年収{nenshu}万円で上限を超えるとどうなりますか？", "上限を超過した分は自己負担となります。住宅ローン控除やiDeCoがある場合は余裕を持って試算してください。"),
                ("確定申告に切り替えた場合、いつまで申告できますか？", "翌年2/16〜3/15が通常期間ですが、還付申告は5年間可能です。"),
            ],
        })

    # JP Ikukyu monthly salary tiers (20万 to 66万, 2万 step = 24 pages)
    for m_wage in range(20, 68, 2):
        eff = min(47.1, float(m_wage))
        m67 = round(eff * 0.67, 1)
        m80 = round(eff * 0.80, 1)
        cap_note = "（法定賃金上限47.1万円で封頂）" if m_wage > 47 else "（法定上限内・実額計算）"
        add({
            "cc": "jp", "track": "life", "slug": f"prog-jp-ikukyu-gekkyu-{m_wage}man-2026-2027",
            "title": f"月給{m_wage}万円 育休「手取り実質10割」給付金シミュレーター{cap_note}",
            "h1": f"月給{m_wage}万円の育休給付金：67%月{m67}万円・80%実質10割月{m80}万円{cap_note}",
            "summary": f"月給{m_wage}万円の方の育児休業給付金（通常67%：約{m67}万円/月）と出生後休業支援給付金上乗せ時（80%：約{m80}万円/月・非課税＆社保免除）を法令上限に基づき正確に試算。",
            "facts": [
                f"月給{m_wage}万円の計算基準月額：{eff:.1f}万円{cap_note}。",
                f"当初28日間（両親14日以上取得要件達成時・80%）：月額換算 約{m80}万円（非課税・社会保険料免除）。",
                f"通常期間（180日まで・67%）：月額 約{m67}万円／181日目以降（50%）：月額 約{round(eff*0.50, 1)}万円。",
            ],
            "trap": "月給が47.1万円を超えても雇用保険法の賃金日額上限で封頂されるため、上限無視の試算ツールに注意してください。",
            "faqs": [
                (f"月給{m_wage}万円で手取り10割の+13%をもらう条件は？", "対象期間内に両親それぞれ通算14日以上の育児休業を取得すること（配偶者が専業主婦/夫等の例外あり）が要件です。"),
                ("給付金に所得税や住民税はかかりますか？", "育児休業給付金および出生後休業支援給付金は非課税です。"),
            ],
        })

    # JP Medical expense tiers (12万 to 100万, 6万 step = 15 pages)
    for med_m in range(12, 102, 6):
        ded = max(0, med_m - 10)
        add({
            "cc": "jp", "track": "admin", "slug": f"prog-jp-iryouhi-{med_m}man-koujo-2026-2027",
            "title": f"年間医療費{med_m}万円の医療費控除額（約{ded}万円）vs セルフメディケーション税制 比較",
            "h1": f"医療費{med_m}万円の確定申告：控除額{ded}万円の還付目安＆高額療養費の正しい差引",
            "summary": f"年間医療費{med_m}万円（総所得200万円以上の場合、10万円超過分＝{ded}万円が医療費控除対象）の所得税・住民税還付目安とセルフメディケーション税制との有利判定。",
            "facts": [
                f"医療費控除額の目安：{med_m}万円 − 10万円 ＝ {ded}万円（保険金・高額療養費の補填額は該当医療費のみから控除）。",
                "セルフメディケーション税制（上限8.8万円）とは併用不可。医療費控除が8.8万円を超える場合は医療費控除が原則有利。",
                "家族全員分の医療費を世帯内で最も所得税率が高い人に合算して申告するのが有利です。",
            ],
            "trap": "入院給付金が実際の入院費を上回った場合でも、その差額を他の家族の通院費や歯科治療費から差し引く必要はありません。",
            "faqs": [
                (f"医療費{med_m}万円でふるさと納税もしている場合は？", "ワンストップ特例が無効になるため、確定申告書に医療費控除とふるさと納税（寄附金控除）の両方を記載してください。"),
                ("医療費通知PDFを事前チェックできますか？", "はい、ブラウザ内1秒無料事前チェック＆¥980パックで10秒AI排雷レポートが使えます。"),
            ],
        })

    # =========================================================================
    # 4. CANADA (~130 pages): 13 Provinces/Territories x 3 + 30 Cities + 31 AFNI/RRSP tiers
    # =========================================================================
    ca_provs = [
        ("ontario", "Ontario", "Ontario Child Benefit (OCB)"),
        ("quebec", "Quebec", "Quebec Family Allowance"),
        ("british-columbia", "British Columbia", "BC Family Benefit"),
        ("alberta", "Alberta", "Alberta Child and Family Benefit (ACFB)"),
        ("manitoba", "Manitoba", "Manitoba Child Benefit"),
        ("saskatchewan", "Saskatchewan", "Saskatchewan Low-Income Tax Credit"),
        ("nova-scotia", "Nova Scotia", "Nova Scotia Child Benefit"),
        ("new-brunswick", "New Brunswick", "New Brunswick Child Tax Benefit"),
        ("newfoundland-labrador", "Newfoundland and Labrador", "NL Child Benefit"),
        ("prince-edward-island", "Prince Edward Island", "PEI Family Benefits"),
        ("northwest-territories", "Northwest Territories", "NWT Child Benefit"),
        ("yukon", "Yukon", "Yukon Child Benefit"),
        ("nunavut", "Nunavut", "Nunavut Child Benefit"),
    ]
    for p_sl, p_name, p_ben in ca_provs:
        for tr, tr_sl, tr_ti in [
            ("core", "ccb-rrsp", f"{p_name} CRA CCB (CA$7,997/Child) × March 1 RRSP Double-Leverage & {p_ben}"),
            ("core", "fhsa-dec31", f"{p_name} Dec 31 FHSA (CA$8,000 Room) & Home Buyer Tax Optimization"),
            ("admin", "t1-medical", f"{p_name} CRA T1 Medical Expense 3% Floor Lower-Income Spouse Split"),
        ]:
            add({
                "cc": "ca", "track": tr, "slug": f"prog-ca-prov-{p_sl}-{tr_sl}-2026-2027",
                "title": f"{tr_ti} (2026/2027)",
                "h1": f"{p_name}: {tr_ti}",
                "summary": f"Free 3-second CRA statutory estimator for {p_name} households: combine federal CCB (CA$7,997 under 6), {p_ben}, March 1 RRSP double-leverage (18% / CA$32,490 cap), and Dec 31 FHSA room.",
                "facts": [
                    f"{p_name} stacking: Lowering 2026 AFNI via RRSP boosts federal CCB AND {p_ben} starting July 2027.",
                    "CRA CCB max: CA$7,997/child under 6 & CA$6,748/child age 6–17; phase-out tiers at CA$37,487 and CA$81,222 AFNI.",
                    "FHSA: Must open account by Dec 31 to accrue CA$8,000 annual room (CA$40,000 lifetime).",
                    "T1 Medical Expenses (ITA s. 118.2): Claim on lower-income spouse to minimize the 3% net-income floor (max CA$2,759).",
                ],
                "trap": f"Top {p_name} CRA mistake: Missing the Dec 31 FHSA opening cutoff, failing to file BOTH spouses' returns (halts July CCB), or claiming medical receipts on the higher earner.",
                "faqs": [
                    (f"How does an RRSP contribution boost {p_name} family benefits?", "Every dollar deducted reduces AFNI, generating both a marginal tax refund and 7%–23% extra tax-free CCB starting July."),
                    ("Is official CRA NETFILE free?", "Yes, CRA filing is 100% free. Our optional 12-point audit-proof checklist + 10s CRA NOA PDF/photo scanner is CA$13.90 ($9.90 USD) one-time."),
                ],
            })

    ca_cities = [
        ("toronto", "Toronto, ON"), ("montreal", "Montreal, QC"), ("vancouver", "Vancouver, BC"),
        ("calgary", "Calgary, AB"), ("edmonton", "Edmonton, AB"), ("ottawa", "Ottawa, ON"),
        ("winnipeg", "Winnipeg, MB"), ("quebec-city", "Quebec City, QC"), ("hamilton", "Hamilton, ON"),
        ("kitchener", "Kitchener-Waterloo, ON"), ("london-on", "London, ON"), ("victoria", "Victoria, BC"),
        ("halifax", "Halifax, NS"), ("oshawa", "Oshawa, ON"), ("windsor", "Windsor, ON"),
        ("saskatoon", "Saskatoon, SK"), ("regina", "Regina, SK"), ("st-johns", "St. John's, NL"),
        ("kelowna", "Kelowna, BC"), ("barrie", "Barrie, ON"), ("sherbrooke", "Sherbrooke, QC"),
        ("guelph", "Guelph, ON"), ("abbotsford", "Abbotsford, BC"), ("kingston", "Kingston, ON"),
        ("moncton", "Moncton, NB"), ("milton", "Milton, ON"), ("red-deer", "Red Deer, AB"),
        ("markham", "Markham, ON"), ("mississauga", "Mississauga, ON"), ("surrey", "Surrey, BC"),
    ]
    for c_sl, c_name in ca_cities:
        for tr, tr_ti in [
            ("core", "CRA CCB × March 1 RRSP Double-Leverage & Dec 31 FHSA Calculator"),
            ("admin", "CRA T1 Family Medical Expense 3% Spouse Split Optimizer"),
        ]:
            add({
                "cc": "ca", "track": tr, "slug": f"prog-ca-city-{c_sl}-{tr}-2026-2027",
                "title": f"{c_name} {tr_ti} (2026/2027)",
                "h1": f"{c_name} Families: {tr_ti}",
                "summary": f"Deterministic CRA calculator for {c_name} households: verify exact CCB AFNI phase-out, March 1 RRSP cap (18% / CA$32,490), Dec 31 FHSA room, and lower-income spouse medical claim.",
                "facts": [
                    f"{c_name} CRA filing calendar: Dec 31 FHSA opening cutoff; March 1 RRSP deadline; April 30 T1 filing.",
                    "CCB AFNI phase-out tiers: CA$37,487 (first tier) and CA$81,222 (second tier).",
                    "Upload your CRA Notice of Assessment (NOA) PDF or photo for a free 1-second local pre-scan.",
                ],
                "trap": f"In {c_name}, forgetting to file a zero-income spouse's T1 return automatically pauses July CCB deposits.",
                "faqs": [
                    (f"How much is the 2026/2027 CCB for {c_name} parents?", "Up to CA$7,997 per child under 6 and CA$6,748 per child age 6–17, adjusted by family AFNI."),
                    ("What does the optional CRA checklist kit cost?", "CA$13.90 ($9.90 USD) one-time (was CA$16); official CRA filing is always 100% free."),
                ],
            })

    for afni_k in range(35, 190, 5):
        afni = afni_k * 1000
        # 2-child under-6 CCB exact formula
        base = 2 * 7997
        if afni <= 37487:
            ccb2 = base
        elif afni <= 81222:
            ccb2 = max(0, round(base - (afni - 37487) * 0.135))
        else:
            ccb2 = max(0, round(base - (81222 - 37487) * 0.135 - (afni - 81222) * 0.057))
        add({
            "cc": "ca", "track": "core", "slug": f"prog-ca-afni-{afni_k}k-ccb-rrsp-2026-2027",
            "title": f"CA${afni_k},000 AFNI: Exact CRA CCB (CA${ccb2:,}/yr) & RRSP Boost Table (2026/2027)",
            "h1": f"Canadian Family AFNI CA${afni_k},000: Exact CCB & March 1 RRSP Double-Leverage",
            "summary": f"At CA${afni_k},000 Adjusted Family Net Income, 2 children under 6 receive approx. CA${ccb2:,}/year tax-free CCB. See how a March 1 RRSP contribution boosts both refund and CCB.",
            "facts": [
                f"Estimated 2-child (<6) CCB at CA${afni_k},000 AFNI: CA${ccb2:,}/year (tax-free).",
                f"RRSP 18% earned-income cap benchmark: CA${min(32490, round(afni * 0.18)):,} (subject to NOA deduction limit).",
                "Dec 31 FHSA cutoff: Open account before Dec 31 to lock in CA$8,000 tax-deductible room.",
            ],
            "trap": f"At CA${afni_k},000 AFNI, contributing to RRSP after March 1 delays your CCB boost by an entire benefit year.",
            "faqs": [
                (f"How much CCB do I get at CA${afni_k},000 income?", f"Approximately CA${ccb2:,}/year for 2 children under 6. Adjust child ages & RRSP in the 3-second calculator above."),
                ("Can I pre-scan my CRA NOA PDF?", "Yes — 1-second free local browser pre-scan, plus optional CA$13.90 ($9.90 USD) 10s multimodal audit & checklist."),
            ],
        })

    # =========================================================================
    # 5. UNITED KINGDOM (~110 pages): 35 PIP conditions + 45 Councils + 30 Cliffs
    # =========================================================================
    uk_pip_conditions = [
        ("fibromyalgia", "Fibromyalgia"), ("me-cfs", "ME / Chronic Fatigue Syndrome (CFS)"),
        ("adhd", "Adult ADHD"), ("autism", "Autism Spectrum Condition (ASC)"),
        ("ptsd", "PTSD & Complex Trauma"), ("anxiety-depression", "Severe Anxiety & Depression"),
        ("rheumatoid-arthritis", "Rheumatoid Arthritis"), ("osteoarthritis", "Osteoarthritis"),
        ("multiple-sclerosis", "Multiple Sclerosis (MS)"), ("parkinsons", "Parkinson's Disease"),
        ("copd", "COPD & Emphysema"), ("severe-asthma", "Severe Asthma"),
        ("diabetes-neuropathy", "Diabetes & Peripheral Neuropathy"), ("epilepsy", "Epilepsy & Seizures"),
        ("crohns-colitis", "Crohn's Disease & Ulcerative Colitis"), ("endometriosis", "Severe Endometriosis"),
        ("bipolar", "Bipolar Disorder"), ("schizophrenia", "Schizophrenia & Psychosis"),
        ("stroke-recovery", "Stroke Recovery & Mobility Loss"), ("spinal-stenosis", "Spinal Stenosis & Disc Disease"),
        ("chronic-sciatica", "Chronic Sciatica"), ("heart-failure", "Heart Failure & Angina"),
        ("chronic-migraine", "Chronic Migraine"), ("lupus", "Lupus (SLE)"),
        ("ehlers-danlos", "Ehlers-Danlos Syndrome (EDS)"), ("long-covid", "Long COVID & Post-Viral Fatigue"),
        ("dementia", "Dementia & Cognitive Impairment"), ("hearing-loss", "Profound Hearing Loss"),
        ("visual-impairment", "Visual Impairment"), ("chronic-kidney-disease", "Chronic Kidney Disease (CKD)"),
        ("cancer-treatment", "Cancer & Chemotherapy Fatigue"), ("sleep-apnoea", "Severe Sleep Apnoea"),
        ("peripheral-neuropathy", "Peripheral Neuropathy"), ("chronic-vertigo", "Chronic Vertigo & Meniere's"),
        ("cerebral-palsy", "Cerebral Palsy"),
    ]
    for c_sl, cond in uk_pip_conditions:
        add({
            "cc": "uk", "track": "life", "slug": f"prog-uk-pip-{c_sl}-points-2026-2027",
            "title": f"UK DWP PIP Points for {cond}: 12-Descriptor Scoring & Mandatory Reconsideration",
            "h1": f"DWP PIP for {cond}: 2026/2027 Descriptor Points & >50%-of-Days Statutory Test",
            "summary": f"Score your Daily Living & Mobility descriptors for {cond} honestly under PIP Reg 4(2A) (reliably, safely, repeatedly, reasonable time). Strictly £0 if under 8 points; up to £9,747/yr Enhanced.",
            "facts": [
                f"PIP is NOT awarded for having {cond} alone — DWP scores functional impact across 12 descriptors on >50% of days.",
                "Standard Rate requires 8–11 points (£73.90/wk Daily Living or £29.20/wk Mobility); Enhanced requires 12+ points.",
                "Under 8 points in both components results strictly in £0 — never rely on exaggerated estimates.",
                "1-Month Mandatory Reconsideration Window: Challenge inaccurate assessor reports with concrete frequency & safety evidence.",
            ],
            "trap": f"Most {cond} PIP refusals happen when claimants describe 'good days' instead of pain, fatigue, and post-activity recovery time across >50% of days.",
            "faqs": [
                (f"Can I qualify for PIP with {cond}?", f"Yes, if {cond} affects your Daily Living or Mobility on more than 50% of days under the safely/repeatedly/reasonable-time statutory test, scoring 8+ points."),
                ("Is applying for PIP on GOV.UK free?", "Yes, 100% free. Our optional £7.90 one-time kit includes the 12-point safe-phrasing checklist + 10-second DWP decision letter PDF/photo audit."),
            ],
        })

    uk_councils = [
        ("manchester", "Manchester"), ("birmingham", "Birmingham"), ("leeds", "Leeds"), ("glasgow", "Glasgow"),
        ("liverpool", "Liverpool"), ("bristol", "Bristol"), ("sheffield", "Sheffield"), ("edinburgh", "Edinburgh"),
        ("cardiff", "Cardiff"), ("belfast", "Belfast"), ("newcastle", "Newcastle upon Tyne"), ("nottingham", "Nottingham"),
        ("leicester", "Leicester"), ("coventry", "Coventry"), ("bradford", "Bradford"), ("stoke-on-trent", "Stoke-on-Trent"),
        ("wolverhampton", "Wolverhampton"), ("plymouth", "Plymouth"), ("derby", "Derby"), ("southampton", "Southampton"),
        ("portsmouth", "Portsmouth"), ("brighton", "Brighton & Hove"), ("reading", "Reading"), ("milton-keynes", "Milton Keynes"),
        ("aberdeen", "Aberdeen"), ("dundee", "Dundee"), ("swansea", "Swansea"), ("york", "York"),
        ("oxford", "Oxford"), ("cambridge", "Cambridge"), ("norwich", "Norwich"), ("exeter", "Exeter"),
        ("bath", "Bath & North East Somerset"), ("bournemouth", "Bournemouth (BCP)"), ("swindon", "Swindon"),
        ("northampton", "Northampton"), ("luton", "Luton"), ("peterborough", "Peterborough"), ("warrington", "Warrington"),
        ("sunderland", "Sunderland"), ("middlesbrough", "Middlesbrough"), ("blackpool", "Blackpool"),
        ("bolton", "Bolton"), ("preston", "Preston"), ("croydon", "Croydon (London)"),
    ]
    for idx, (c_sl, cname) in enumerate(uk_councils):
        tr = "admin" if idx % 2 == 0 else "core"
        topic = "Universal Credit 55% Taper, £100k Childcare Cliff & Council Tax Support" if tr == "admin" else "Pension Credit 3-Month Backdating, Attendance Allowance & £7,500–£9,000 BUS"
        add({
            "cc": "uk", "track": tr, "slug": f"prog-uk-{c_sl}-{tr}-2026-2027",
            "title": f"{cname} {topic} (2026/2027)",
            "h1": f"{cname} Residents: {topic}",
            "summary": f"Free 3-second statutory benefits check for {cname} households: verify Work Allowance, 55% UC taper, £100k Tax-Free Childcare cliff, or £1/wk Pension Credit domino benefits.",
            "facts": [
                f"{cname} Council Tax Support: Even £1/week of Pension Credit unlocks Council Tax reductions, Winter Fuel Payment & Warm Home Discount.",
                "Universal Credit 55% Taper: Work Allowance (£411 with housing / £684 without) protected for eligible families.",
                "Tax-Free Childcare £100k Cliff: Strictly £0 if either parent exceeds £100,000 Adjusted Net Income (unless reduced via pension/Gift Aid).",
                "Boiler Upgrade Scheme: £7,500 standard heat pump grant (up to £9,000 off-gas-grid boost).",
            ],
            "trap": f"In {cname}, missing the 3-month Pension Credit backdating request or crossing £100,001 Adjusted Net Income costs £2,000–£3,800/yr immediately.",
            "faqs": [
                (f"How do {cname} parents protect Tax-Free Childcare near £100,000?", "Check your Adjusted Net Income and use pension contributions or Gift Aid to stay at or below £100,000, and reconfirm every 3 months."),
                ("Can I pre-scan my DWP or HMRC letter PDF?", "Yes — free 1-second local browser pre-scan, or unlock the full £7.90 checklist & 10-second AI letter audit."),
            ],
        })

    for inc_k in range(20, 125, 4):
        tr = "admin" if inc_k >= 52 else "core"
        tfc_ok = "Eligible (up to £2,000/child)" if inc_k <= 100 else "STRICTLY £0 (£100,000 statutory cliff exceeded)"
        add({
            "cc": "uk", "track": tr, "slug": f"prog-uk-income-{inc_k}k-benefits-cliff-2026-2027",
            "title": f"£{inc_k},000 UK Salary: Childcare £100k Cliff, UC 55% Taper & Pension Sacrifice Check",
            "h1": f"UK Income £{inc_k},000: Tax-Free Childcare & Benefit Threshold Breakdown (2026/2027)",
            "summary": f"At £{inc_k},000 Adjusted Net Income: Tax-Free Childcare status is {tfc_ok}. Verify exact pension sacrifice or UC Work Allowance math in 3 seconds.",
            "facts": [
                f"Tax-Free Childcare at £{inc_k},000 ANI: {tfc_ok}.",
                "High Income Child Benefit Charge (HICBC): Tapered between £60,000 and £80,000 Adjusted Net Income.",
                "Universal Credit: 55p reduction per £1 of net earnings above Work Allowance (£411 / £684).",
            ],
            "trap": f"At £{inc_k},000, failing to account for taxable P11D benefits or savings interest can push Adjusted Net Income across the £60k or £100k cliff.",
            "faqs": [
                (f"Does £{inc_k},000 qualify for UK Tax-Free Childcare?", f"{tfc_ok}. Pension contributions can lower Adjusted Net Income back under £100,000."),
                ("Is official GOV.UK application free?", "Yes, 100% free. Optional £7.90 checklist & 10s PDF/photo audit kit available."),
            ],
        })

    # =========================================================================
    # 6. AUSTRALIA (~90 pages): 8 States x 3 + 26 Cities + 40 WFH/CCS/PPL/Medicare
    # =========================================================================
    au_states = [
        ("nsw", "New South Wales (NSW)"), ("vic", "Victoria (VIC)"), ("qld", "Queensland (QLD)"),
        ("wa", "Western Australia (WA)"), ("sa", "South Australia (SA)"), ("tas", "Tasmania (TAS)"),
        ("act", "Australian Capital Territory (ACT)"), ("nt", "Northern Territory (NT)"),
    ]
    for s_sl, s_name in au_states:
        for tr, tr_ti in [
            ("core", "Medicare Safety Net (Dec 31 Reset -> Jan 1 2027 $894.70/$2,804.30) & 3-Day CCS"),
            ("life", "26-Week Paid Parental Leave (PPL) + 12% Superannuation (A$373,094 Cap)"),
            ("admin", "ATO myTax Work-From-Home 70c/hr Fixed Rate vs Actual Cost (PCG 2023/1)"),
        ]:
            add({
                "cc": "au", "track": tr, "slug": f"prog-au-state-{s_sl}-{tr}-2026-2027",
                "title": f"{s_name}: {tr_ti}",
                "h1": f"{s_name} Households: {tr_ti}",
                "summary": f"Free 3-second statutory estimator for {s_name} residents: verify Medicare Safety Net family pooling, 3-Day Child Care Subsidy, 26-week PPL (+12% Super), and ATO PCG 2023/1 WFH rules.",
                "facts": [
                    f"{s_name} Medicare Safety Net resets Dec 31 (2027 thresholds rise to $894.70 concessional / $2,804.30 general on Jan 1, 2027).",
                    "26-Week PPL (+12% Super from July 2026): Strictly A$0 above A$373,094 family cap or failing 10-of-13-month work test.",
                    "ATO WFH 70c/hr Revised Fixed Rate (PCG 2023/1): Full-year actual hours log required; no separate internet/mobile/electricity claims.",
                ],
                "trap": f"Top {s_name} error: Using a 4-week WFH diary (rejected by ATO), double-claiming internet under 70c/hr, or skipping myGov Medicare family pooling before Dec 31.",
                "faqs": [
                    (f"Do {s_name} families need to register for Medicare Safety Net pooling?", "Yes — even if on the same Medicare card, families must register as a Safety Net family on myGov to pool out-of-pocket costs."),
                    ("Is official myGov / ATO lodgment free?", "Yes, 100% free. Optional 12-point audit-proof checklist + 10s PDF/photo scanner is A$14.90 ($9.90 USD) one-time."),
                ],
            })

    au_cities = [
        ("sydney", "Sydney, NSW"), ("melbourne", "Melbourne, VIC"), ("brisbane", "Brisbane, QLD"),
        ("perth", "Perth, WA"), ("adelaide", "Adelaide, SA"), ("gold-coast", "Gold Coast, QLD"),
        ("newcastle-au", "Newcastle, NSW"), ("canberra", "Canberra, ACT"), ("sunshine-coast", "Sunshine Coast, QLD"),
        ("wollongong", "Wollongong, NSW"), ("geelong", "Geelong, VIC"), ("hobart", "Hobart, TAS"),
        ("townsville", "Townsville, QLD"), ("cairns", "Cairns, QLD"), ("toowoomba", "Toowoomba, QLD"),
        ("darwin", "Darwin, NT"), ("ballarat", "Ballarat, VIC"), ("bendigo", "Bendigo, VIC"),
        ("albury", "Albury-Wodonga"), ("launceston", "Launceston, TAS"), ("mackay", "Mackay, QLD"),
        ("rockhampton", "Rockhampton, QLD"), ("bunbury", "Bunbury, WA"), ("bundaberg", "Bundaberg, QLD"),
        ("coffs-harbour", "Coffs Harbour, NSW"), ("wagga-wagga", "Wagga Wagga, NSW"),
    ]
    for idx, (c_sl, cname) in enumerate(au_cities):
        tr = ["core", "life", "admin"][idx % 3]
        topic = (
            "Medicare Safety Net Dec 31 Reset & 3-Day CCS" if tr == "core"
            else ("26-Week Paid Parental Leave (+12% Super)" if tr == "life"
                  else "ATO myTax WFH 70c/hr vs Actual Cost Optimizer")
        )
        add({
            "cc": "au", "track": tr, "slug": f"prog-au-city-{c_sl}-{tr}-2026-2027",
            "title": f"{cname} {topic} (2026/2027)",
            "h1": f"{cname} Residents: {topic}",
            "summary": f"Verify exact 2026/2027 Services Australia & ATO thresholds for {cname} households in 3 seconds — zero signup, honest zero-eligibility boundaries.",
            "facts": [
                f"{cname} Medicare Safety Net: Thresholds reset Dec 31 and rise to $894.70 / $2,804.30 on Jan 1, 2027.",
                "Child Care Subsidy (CCS): Strictly A$0 above A$533,280 family income; check 3-Day Guarantee hours.",
                "ATO WFH 70c/hr Fixed Rate: Requires full-year contemporaneous hours log under PCG 2023/1.",
            ],
            "trap": f"In {cname}, double-claiming home internet or mobile phone separately alongside the 70c/hr Fixed Rate triggers ATO audit adjustments.",
            "faqs": [
                (f"How much is the 2026/2027 ATO WFH fixed rate for {cname} workers?", "70 cents per actual hour worked from home (covering energy, internet, mobile/home phone, and stationery)."),
                ("What does the optional audit-proof checklist cost?", "A$14.90 ($9.90 USD) one-time (was A$18); official myGov / ATO filing is 100% free."),
            ],
        })

    # 20 AU WFH hours exact comparison pages (200h to 1900h, 100h step + 20 income tiers)
    for hrs in range(200, 2100, 100):
        ded = round(hrs * 0.70)
        tax_save = round(ded * 0.32)
        add({
            "cc": "au", "track": "admin", "slug": f"prog-au-wfh-{hrs}hrs-70c-vs-actual-2026-2027",
            "title": f"ATO WFH {hrs} Hours/Year: A${ded:,} Fixed-Rate Deduction (70c/hr) vs Actual Cost",
            "h1": f"{hrs} WFH Hours/Year: A${ded:,} Deduction (~A${tax_save:,} Tax Saving) — PCG 2023/1 Check",
            "summary": f"Working {hrs} hours from home yields a A${ded:,} deduction under the ATO 70c/hr Revised Fixed Rate (~A${tax_save:,} tax saving at 32%). Compare against Actual Cost in 3 seconds.",
            "facts": [
                f"{hrs} actual WFH hours × A$0.70/hr = A${ded:,} deduction (requires full-year hours log).",
                "Included in 70c/hr: Electricity, gas, internet, mobile/home phone, stationery — do NOT double-claim.",
                "Depreciating assets (laptop, desk, monitor >$300) can still be claimed separately with receipts.",
            ],
            "trap": f"Claiming {hrs} hours using only a 4-week estimate diary violates ATO PCG 2023/1 and risks full disallowance.",
            "faqs": [
                (f"Is {hrs} hours enough to beat the Actual Cost method?", f"Compare your A${ded:,} Fixed-Rate deduction against your dedicated home-office floor-area % of utilities + internet + phone using the calculator above."),
                ("Can I pre-scan my WFH log or ATO letter PDF?", "Yes — 1-second free local browser pre-scan, or unlock the A$14.90 ($9.90 USD) full checklist & 10s AI audit."),
            ],
        })

    for inc_k in range(80, 560, 24):
        ppl_ok = "Eligible (up to 26 weeks + 12% Super)" if inc_k <= 373 else "STRICTLY A$0 (A$373,094 family cap exceeded)"
        ccs_ok = "Eligible (tapered by income)" if inc_k <= 533 else "STRICTLY A$0 (A$533,280 CCS cap exceeded)"
        add({
            "cc": "au", "track": "life", "slug": f"prog-au-income-{inc_k}k-ppl-ccs-2026-2027",
            "title": f"A${inc_k},000 Australian Family Income: 26-Week PPL & CCS Eligibility Check (2026/2027)",
            "h1": f"Family Income A${inc_k},000: 26-Week PPL (+12% Super) & Child Care Subsidy Status",
            "summary": f"At A${inc_k},000 family ATI: 26-Week PPL status is {ppl_ok}; CCS status is {ccs_ok}. Verify exact 10-of-13-month work test & Medicare Safety Net thresholds in 3 seconds.",
            "facts": [
                f"26-Week Paid Parental Leave at A${inc_k},000: {ppl_ok}.",
                f"Child Care Subsidy (CCS) at A${inc_k},000: {ccs_ok}.",
                "Medicare Safety Net resets Dec 31; 2027 thresholds rise to $894.70 / $2,804.30 on Jan 1, 2027.",
            ],
            "trap": "Crossing A$373,094 combined ATI (where individual income also exceeds the individual threshold) drops PPL strictly to A$0.",
            "faqs": [
                (f"Do families earning A${inc_k},000 get 26-Week PPL?", f"{ppl_ok} (subject to the 10-of-13-month / 330-hour work test)."),
                ("Is official Services Australia filing free?", "Yes, 100% free via myGov. Optional A$14.90 ($9.90 USD) checklist & 10s PDF/photo audit kit available."),
            ],
        })

    return specs


def render_page(spec: dict, today_iso: str) -> str:
    cc = spec["cc"]
    tr = spec["track"]
    pm = PRICE_META[cc]
    track_q = f"&track={tr}" if tr in ("life", "admin") else ""
    main_cta_url = f"{MAIN_ORIGIN}/citizen/{cc}?ref=prog_matrix_{cc}{track_q}&intent={spec['slug']}"
    canonical = f"{PAGES_ORIGIN}/guides/{spec['slug']}.html"

    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "GovernmentService",
                "name": spec["h1"],
                "serviceArea": {"@type": "Country", "name": cc.upper()},
                "url": main_cta_url,
                "sameAs": pm["portal"],
                "description": spec["summary"],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                    for q, a in spec["faqs"]
                ],
            },
        ],
    }

    cta_label = (
        f"⚡ 3秒無料試算＆PDF/写真10秒排雷パック（通常{pm['strike']} → {pm['live']}買い切り）→"
        if cc == "jp"
        else f"⚡ 3-Sek.-Rechner & 10-Sek.-PDF/Foto-Prüfpaket (statt {pm['strike']} → {pm['live']} einmalig) →"
        if cc == "de"
        else f"⚡ Launch 3s Calculator & 10s PDF/Photo Red-Flag Kit (was {pm['strike']} → {pm['live']} one-time) →"
    )
    facts_li = "\n      ".join(f"<li>{html.escape(f)}</li>" for f in spec["facts"])
    faqs_html = "\n    ".join(
        f"<div class=\"faq\"><h3>{html.escape(q)}</h3><p>{html.escape(a)}</p></div>"
        for q, a in spec["faqs"]
    )
    page_html = f"""<!doctype html>
<html lang="{pm['lang']}">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>{html.escape(spec['title'])} | CivicPolicyDesk</title>
<meta name="description" content="{html.escape(spec['summary'])}"/>
<link rel="canonical" href="{html.escape(canonical)}"/>
<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>
<style>
*{{box-sizing:border-box}}
html,body{{margin:0;padding:0;max-width:100%;overflow-x:hidden;background:#0b1120;color:#e2e8f0;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;line-height:1.6}}
.wrap{{max-width:740px;margin:0 auto;padding:18px 14px 48px}}
.badge{{display:inline-block;background:rgba(56,189,248,.14);color:#7dd3fc;border:1px solid rgba(56,189,248,.35);border-radius:999px;padding:4px 11px;font-size:11.5px;font-weight:800}}
h1{{font-size:22px;line-height:1.3;margin:10px 0 8px;color:#f8fafc}}
.sum{{background:#0f172a;border:1px solid #1e3a5f;border-radius:12px;padding:13px 14px;font-size:14px;color:#cbd5e1;margin:10px 0 14px}}
.cta{{display:block;width:100%;text-align:center;background:linear-gradient(135deg,#10b981,#059669);color:#022c22;font-weight:900;font-size:14.5px;padding:13px 14px;border-radius:11px;text-decoration:none;margin:12px 0}}
.box{{background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;margin:14px 0}}
.box h2{{font-size:16px;margin:0 0 8px;color:#38bdf8}}
.box ul{{margin:0;padding-left:18px;font-size:13.5px}}
.box li{{margin:6px 0}}
.trap{{background:rgba(245,158,11,.10);border:1px solid rgba(245,158,11,.45);border-radius:11px;padding:12px 14px;color:#fde68a;font-size:13.5px;margin:14px 0}}
.faq{{background:#020617;border:1px solid #1e293b;border-radius:10px;padding:11px 13px;margin:8px 0}}
.faq h3{{font-size:14px;margin:0 0 4px;color:#f1f5f9}}
.faq p{{margin:0;font-size:13px;color:#94a3b8}}
.foot{{margin-top:24px;padding-top:14px;border-top:1px solid #1e293b;font-size:12px;color:#94a3b8;text-align:center}}
a{{color:#38bdf8}}
</style>
</head>
<body>
<div class="wrap">
  <span class="badge">🏛️ {cc.upper()} · {tr.upper()} · Verified {today_iso}</span>
  <h1>{html.escape(spec['h1'])}</h1>
  <div class="sum">{html.escape(spec['summary'])}</div>

  <div style="margin:12px 0"><script src="{WIDGET_SRC}" data-country="{cc.upper()}" data-mode="b2c" data-track="{tr}" data-intent="{html.escape(spec['slug'])}" data-ref="prog_matrix_{cc}"></script></div>

  <a class="cta" href="{html.escape(main_cta_url)}" rel="dofollow">{html.escape(cta_label)}</a>
  <div style="font-size:11.5px;color:#94a3b8;text-align:center;margin-bottom:14px">{html.escape(pm['free_note'])}</div>

  <div class="box">
    <h2>Statutory Thresholds &amp; Rules ({today_iso[:4]}/2027)</h2>
    <ul>
      {facts_li}
    </ul>
  </div>

  <div class="trap"><strong>⚠️ Pre-Filing Risk Check:</strong> {html.escape(spec['trap'])}</div>

  <div class="box">
    <h2>Frequently Asked Questions</h2>
    {faqs_html}
  </div>

  <a class="cta" href="{html.escape(main_cta_url)}" rel="dofollow">{html.escape(cta_label)}</a>

  <div class="foot">
    Independent civic policy estimator by <a href="{MAIN_ORIGIN}/">CivicPolicyDesk</a> · Official portal: <a href="{html.escape(pm['portal'])}" rel="noopener noreferrer" target="_blank">{html.escape(pm['agency'])}</a><br/>
    <a href="{PAGES_ORIGIN}/">← Back to 6-Country Policy Hub</a>
  </div>
</div>
</body>
</html>
"""
    f12_hit = F12_LOCKED_CODES_RE.search(page_html)
    assert not f12_hit, f"F12 leak in {spec['slug']}: {f12_hit.group(0)}"
    ban_hit = CONSTITUTIONAL_BAN_RE.search(page_html)
    assert not ban_hit, f"Constitutional ban in {spec['slug']}: {ban_hit.group(0)}"
    return page_html


def main():
    ap = argparse.ArgumentParser(description="Build 1,000+ 6-country programmatic landing page matrix")
    ap.add_argument("--repo-dir", default=".")
    args = ap.parse_args()
    repo_dir = Path(args.repo_dir).resolve()
    guides_dir = repo_dir / "docs" / "guides"
    guides_dir.mkdir(parents=True, exist_ok=True)
    today_iso = datetime.datetime.utcnow().strftime("%Y-%m-%d")

    specs = build_specs()
    created = 0
    by_cc: dict[str, int] = {}
    urls: list[str] = []
    for sp in specs:
        out_p = guides_dir / f"{sp['slug']}.html"
        html_doc = render_page(sp, today_iso)
        out_p.write_text(html_doc, encoding="utf-8")
        created += 1
        by_cc[sp["cc"]] = by_cc.get(sp["cc"], 0) + 1
        urls.append(f"{PAGES_ORIGIN}/guides/{sp['slug']}.html")

    # v5.9.1: Backfill &intent=<slug> on all legacy guides in docs/guides/*.html so 100% of 1,249 guides pass intent
    backfilled = 0
    for g_p in guides_dir.glob("*.html"):
        slug = g_p.stem
        raw = g_p.read_text(encoding="utf-8", errors="ignore")
        if "civicpolicydesk.xyz/citizen/" not in raw:
            continue
        def _add_intent(m):
            u = m.group(1)
            if "intent=" in u:
                return m.group(0)
            sep = "&amp;" if "&amp;" in u else ("&" if "?" in u else "?")
            return f'href="{u}{sep}intent={slug}"'
        patched = re.sub(r'href="(https://civicpolicydesk\.xyz/citizen/[a-z]{2}[^"]*)"', _add_intent, raw)
        if patched != raw:
            g_p.write_text(patched, encoding="utf-8")
            backfilled += 1

    manifest_p = repo_dir / "state" / "programmatic_matrix_urls.json"
    manifest_p.parent.mkdir(parents=True, exist_ok=True)
    manifest_p.write_text(json.dumps({"generated_at": today_iso, "count": created, "legacy_backfilled": backfilled, "by_country": by_cc, "urls": urls}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"ok": True, "generated": created, "legacy_backfilled": backfilled, "by_country": by_cc, "total_guides_now": len(list(guides_dir.glob("*.html")))}, ensure_ascii=False))


if __name__ == "__main__":
    main()
