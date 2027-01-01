#!/usr/bin/env python3
"""
Builds and refreshes A2A Agent Card, OpenAPI 3.1 spec, and 7-country Rejection Traps API
from the daily-synced 2027-policy-deadlines.json and 5-Agent Swarm outputs.
Zero touches to Cloudflare Worker; $0 cost; pure Python stdlib.
"""

import argparse
import datetime
import json
import os
import subprocess
from pathlib import Path

MAIN_ORIGIN = "https://civicpolicydesk.xyz"
INDEXNOW_KEY = "a7f9c3e1b4d820569a1f4c7e2b8d3065"
DEFAULT_GH_USER = os.environ.get("GH_USER", "yl124915300-dot")
DEFAULT_REPO = os.environ.get("GH_REPO", "global-smb-tax-credits-2027")

COMPLIANCE_DISCLAIMER = (
    "Official government benefit and tax credit applications are always FREE on official government portals. "
    "CivicPolicyDesk is an independent third-party policy self-check, error-prevention checklist, and form-wording "
    "template toolkit — not a government agency, law firm, CPA, or licensed tax agent."
)

COUNTRY_REJECTION_TRAPS = {
    "US": {
        "country": "US",
        "country_name": "United States",
        "currency": "USD",
        "agency": "IRS / US Treasury",
        "official_forms": ["IRS Form 8812 (Child Tax Credit)", "IRS Schedule EIC (Earned Income Tax Credit) & Form 8889 (HSA)", "IRS Form 4562 (Section 179)"],
        "max_benefit_cap": "$2,200/child CTC + up to $2,000 Heat Pump / 30% Solar Credit; up to $2.56M SMB Section 179",
        "hard_deadline": "2026-12-31",
        "deadline_label": "December 31, 2026 (Placed-in-Service & Tax Year Cutoff)",
        "citizen_calculator_url": f"{MAIN_ORIGIN}/citizen/us?ref=agent_mcp",
        "smb_workbench_url": f"{MAIN_ORIGIN}/p/us-irs-sec179-2026/us179dec2026?ref=agent_mcp",
        "toolkit_price": "$9.90 (or local equivalent: 9,90 € / £7.90 / ¥980 / A$14.90) / $39 (SMB Section 179 Kit)",
        "top_rejection_trap": (
            "Omitting the 4-character IRS Qualified Manufacturer (QM) PIN code or 'Placed in Service' installation date "
            "on IRS Form 8862 / Schedule EIC, or miscalculating Schedule 8812 MAGI phase-out ($200k single / $400k MFJ), triggers "
            "automated IRS CP05 refund freezes lasting 60-120 days."
        ),
        "toolkit_deliverables": [
            "Line-by-line IRS Schedule 8812 & Schedule EIC / Form 8889 audit-proof verification checklist (printable PDF)",
            "Contractor invoice QM PIN & Placed-in-Service wording template",
            "Complete supporting documentation binder checklist before e-filing"
        ],
    },
    "UK": {
        "country": "UK",
        "country_name": "United Kingdom",
        "currency": "GBP",
        "agency": "DWP / GOV.UK",
        "official_forms": ["DWP Form AA1A (Attendance Allowance)", "DWP Form PC1 (Pension Credit)"],
        "max_benefit_cap": "£238-£363/wk Pension Credit + £300 Winter Fuel Payment + £114.60/wk Attendance Allowance; £10,000 UK Shop Small Grant",
        "hard_deadline": "2027-02-21",
        "deadline_label": "3-Month Rolling Backdating Window (Pension Credit) / Feb 21, 2027 (Shop Small)",
        "citizen_calculator_url": f"{MAIN_ORIGIN}/citizen/uk?ref=agent_mcp",
        "smb_workbench_url": f"{MAIN_ORIGIN}/p/uk-shop-small-grant-2027/ukshop2027?ref=agent_mcp",
        "toolkit_price": "£7.90 (Citizen Claim Pack PDF) / £29 (UK SME Grant Kit)",
        "top_rejection_trap": (
            "Over 40% of UK Attendance Allowance (Form AA1A) claims are delayed or refused because applicants list "
            "medical diagnoses instead of concrete day/night care frequency (e.g., 'requires verbal prompting 3x/day "
            "for safe medication and washing, plus 2 night-time interventions')."
        ),
        "toolkit_deliverables": [
            "DWP Form AA1A & Form PC1 daily-care wording templates (copy-paste safe phrasing)",
            "3-Month Pension Credit backdating written request template",
            "7-day care frequency log & supporting evidence checklist (printable PDF)"
        ],
    },
    "DE": {
        "country": "DE",
        "country_name": "Germany",
        "currency": "EUR",
        "agency": "KfW / BAFA",
        "official_forms": ["KfW 458 (BzA-ID Heizungsförderung)", "BAFA Einzelmaßnahmen (TPB-ID)", "BAFA KMU Digitalisierung"],
        "max_benefit_cap": "KfW 458 bis 80 % (max. 22.400 € auf 28.000 € Basis) + BAFA Einzelmaßnahmen (TPB-ID); BAFA 50%-80% KMU-Zuschuss",
        "hard_deadline": "2026-12-31",
        "deadline_label": "31.12.2026 (Rückwirkend ab 01.01.2026) / BAFA ab 01.01.2027",
        "citizen_calculator_url": f"{MAIN_ORIGIN}/citizen/de?ref=agent_mcp",
        "smb_workbench_url": f"{MAIN_ORIGIN}/p/de-bafa-kmu-ki-2027/debafa2027?ref=agent_mcp",
        "toolkit_price": "9,90 € (Bürger-Leitfaden PDF) / 39 € (BAFA KMU Konzept-Kit)",
        "top_rejection_trap": (
            "Wer bei KfW 458 den Handwerkervertrag ohne aufschiebende/auflösende Bedingung oder vor Erstellung der "
            "BzA-ID durch einen zertifizierten Energie-Effizienz-Experten (EEE) unterschreibt, verliert den kompletten "
            "Förderanspruch von bis zu 22.400 € unwiderruflich."
        ),
        "toolkit_deliverables": [
            "KfW 458 Pflicht-Klausel (aufschiebende Bedingung) für den Handwerkervertrag",
            "Schritt-für-Schritt BzA-ID & Einkommensbonus (30%) Nachweis-Checkliste (PDF)",
            "BAFA Einzelmaßnahmen (TPB-ID) & §35c EStG Steuerbonus Prüfplan"
        ],
    },
    "JP": {
        "country": "JP",
        "country_name": "Japan",
        "currency": "JPY",
        "agency": "国税庁・国土交通省・東京都",
        "official_forms": ["寄附金税額控除に係る申告特例申請書（ワンストップ特例 1/10必着）", "みらいエコ住宅2026", "東京都 事業承継成長支援"],
        "max_benefit_cap": "みらいエコ住宅最大125万円・東京ゼロエミ最大240万円・住宅贈与非課税1,000万円；東京都事業承継最大800万円",
        "hard_deadline": "2026-12-31",
        "deadline_label": "2026年12月31日（ワンストップ特例申請書は2027年1月10日必着 / 東京都事業承継は12月25日締切）",
        "citizen_calculator_url": f"{MAIN_ORIGIN}/citizen/jp?ref=agent_mcp",
        "smb_workbench_url": f"{MAIN_ORIGIN}/p/jp-jigyo-shokei-seicho-2026/eed969d0915e?ref=agent_mcp",
        "toolkit_price": "¥980（個人世帯ガイドPDF） / ¥4,500（東京都事業承継ワークベンチ）",
        "top_rejection_trap": (
            "ワンストップ特例申請書（1月10日必着）のマイナンバー確認書類漏れや、6自治体以上への寄付・医療費控除併用時の"
            "確定申告切替忘れにより、ふるさと納税控除が全額無効になる失敗が多発しています。"
        ),
        "toolkit_deliverables": [
            "1/10必着 ワンストップ特例 不備ゼロ提出チェックリスト（印刷用PDF）",
            "医療費控除・住宅ローン控除併用時の確定申告切替フロー表",
            "みらいエコ住宅2026・東京ゼロエミ併用条件＆必要証明書類一覧"
        ],
    },
    "AU": {
        "country": "AU",
        "country_name": "Australia",
        "currency": "AUD",
        "agency": "Services Australia / ATO",
        "official_forms": ["Services Australia CCS Activity Test", "myGov Medicare Express", "QLD Construction Advancement Grant"],
        "max_benefit_cap": "3-Day Child Care Guarantee + State Energy Rebates + Unclaimed Medicare Safety Net; up to A$5,000 QLD Construction Grant",
        "hard_deadline": "2027-05-06",
        "deadline_label": "2026-2027 Financial Year Assessment Window / May 6, 2027 (QLD Grant)",
        "citizen_calculator_url": f"{MAIN_ORIGIN}/citizen/au?ref=agent_mcp",
        "smb_workbench_url": f"{MAIN_ORIGIN}/p/au-qld-construction-grant-2027/auqld2027?ref=agent_mcp",
        "toolkit_price": "A$14.90 AUD (Citizen Recovery Checklist PDF) / A$49 AUD (QLD Grant Kit)",
        "top_rejection_trap": (
            "Australian families routinely lose A$1,200-A$3,800/year in Child Care Subsidy by under-reporting eligible "
            "'recognised activity hours' — commute transit, accredited study, and unpaid family business work all count "
            "toward the 36-hour/fortnight threshold for 100 subsidised hours."
        ),
        "toolkit_deliverables": [
            "CCS Recognised Activity Hours maximisation worksheet (printable PDF)",
            "myGov Medicare Express held-rebate recovery step-by-step checklist",
            "NSW / QLD / VIC state voucher & energy rebate stacking checklist"
        ],
    },
    "CA": {
        "country": "CA",
        "country_name": "Canada",
        "currency": "CAD",
        "agency": "Canada Revenue Agency (CRA)",
        "official_forms": ["CRA T1 General (Canada Child Benefit / GST Credit)", "CRA T2 Schedule 200 (Small Business Deduction)"],
        "max_benefit_cap": "Indexed Tax-Free Canada Child Benefit (CCB) + Small Business CCPC Deduction Caps",
        "hard_deadline": "2026-12-31",
        "deadline_label": "December 31, 2026 (Tax Year Cutoff) / April 30, 2027 Filing",
        "citizen_calculator_url": f"{MAIN_ORIGIN}/?ref=agent_mcp",
        "smb_workbench_url": f"{MAIN_ORIGIN}/?ref=agent_mcp",
        "toolkit_price": "$9.90 (or local equivalent: 9,90 € / £7.90 / ¥980 / A$14.90)",
        "top_rejection_trap": (
            "Failing to file a T1 return for both spouses/common-law partners—even with zero income—automatically "
            "suspends monthly Canada Child Benefit (CCB) and GST/HST credit payments in July."
        ),
        "toolkit_deliverables": [
            "CRA CCB & Family Benefit continuity checklist (both-spouse filing verification)",
            "CCPC Small Business Deduction & eligible expense documentation list"
        ],
    },
    "SG": {
        "country": "SG",
        "country_name": "Singapore",
        "currency": "SGD",
        "agency": "IRAS / Enterprise Singapore",
        "official_forms": ["EnterpriseSG Business Grants Portal (EDG / PSG / MRA)", "IRAS Double Tax Deduction (DTDi)"],
        "max_benefit_cap": "Up to 200% Tax Deduction (DTDi) & 50%-70% EnterpriseSG Co-Funding (EDG / PSG / MRA)",
        "hard_deadline": "2026-12-31",
        "deadline_label": "2026-12-31 / Ongoing 2027 Assessment Year",
        "citizen_calculator_url": f"{MAIN_ORIGIN}/?ref=agent_mcp",
        "smb_workbench_url": f"{MAIN_ORIGIN}/?ref=agent_mcp",
        "toolkit_price": "$9.90-$39 USD (Citizen Checklist / SMB Grant Prep Kit)",
        "top_rejection_trap": (
            "Signing a vendor quotation, issuing a purchase order, or paying a deposit before receiving formal "
            "Business Grants Portal (BGP) submission acknowledgement automatically disqualifies EnterpriseSG PSG/EDG/MRA claims."
        ),
        "toolkit_deliverables": [
            "EnterpriseSG pre-commencement disqualification prevention checklist",
            "IRAS 200% Double Tax Deduction (DTDi) eligible overseas expense ledger template"
        ],
    },
}

BENEFIT_STACKING_COMBOS = {
    "UK": {
        "country": "UK",
        "flag": "🇬🇧",
        "combo_name": "UK Passported Benefits Domino (£1/wk -> £3,800+/yr)",
        "programs_stacked": [
            "DWP Pension Credit (Form PC1 — even £1/wk award)",
            "£300 Winter Fuel Payment",
            "100% Council Tax Reduction",
            "Free TV Licence (Age 75+) & Free NHS Dental/Optical",
        ],
        "hidden_multiplier_value": "£3,800+ / year in automatic passported entitlements",
        "conflict_or_omission_trap": (
            "Over 800,000 eligible UK pensioners skip Form PC1 because they assume a £2/wk award isn't worth it — "
            "or forget to tick the linked Housing Benefit / Council Tax Reduction box and attach the 3-month backdating note."
        ),
        "stacking_unlock_url": f"{MAIN_ORIGIN}/citizen/uk?ref=stacking_combo",
        "ics_calendar_file": "uk-backdating-window.ics",
    },
    "JP": {
        "country": "JP",
        "flag": "🇯🇵",
        "combo_name": "JP 年末 3 大控除・補助金 防衝突コンボ",
        "programs_stacked": [
            "ふるさと納税（12/31寄附・1/10ワンストップ特例必着）",
            "住宅ローン控除（初年度確定申告 / 2年目以降年末調整）",
            "みらいエコ住宅2026（最大125万円）・東京ゼロエミ住宅（最大240万円）",
        ],
        "hidden_multiplier_value": "最大 125万〜240万円補助金 ＋ ふるさと納税実質自己負担2,000円",
        "conflict_or_omission_trap": (
            "住宅ローン控除の初年度や医療費控除で確定申告を行うと、既に提出済みの『1/10 ワンストップ特例』が"
            "全件自動無効化されます。確定申告書へ全自治体分の寄附金を再転記しないと控除を丸ごと失います。"
        ),
        "stacking_unlock_url": f"{MAIN_ORIGIN}/citizen/jp?ref=stacking_combo",
        "ics_calendar_file": "jp-furusato-dec31-jan10.ics",
    },
    "US": {
        "country": "US",
        "flag": "🇺🇸",
        "combo_name": "US Family & Clean Energy Triple Stack (Non-Refundable Ordering)",
        "programs_stacked": [
            "Child Tax Credit ($2,200/child — Schedule 8812)",
            "Child & Dependent Care Credit (Form 2441)",
            "Earned Income Tax Credit (EITC — Schedule EIC) & HSA Deduction (Form 8889)",
        ],
        "hidden_multiplier_value": "Up to $4,200–$10,000+ combined federal tax credit savings",
        "conflict_or_omission_trap": (
            "Non-refundable credits (Form 2441 (Child Care) & Form 8880 (Saver's Credit)) must be ordered carefully against your "
            "Schedule 8812 Credit Limit Worksheet B — misordering non-refundable credits before refundable ACTC "
            "permanently forfeits thousands of dollars in unused 2026 credit capacity."
        ),
        "stacking_unlock_url": f"{MAIN_ORIGIN}/citizen/us?ref=stacking_combo",
        "ics_calendar_file": "us-irs-dec31.ics",
    },
    "DE": {
        "country": "DE",
        "flag": "🇩🇪",
        "combo_name": "DE KfW 458 Dreifach-Boni Stack (30% + 20% + 30% -> max. 70%)",
        "programs_stacked": [
            "30% Basisförderung (KfW 458 Heizungstausch)",
            "+20% Klimageschwindigkeitsbonus (Austausch alter Öl-/Gasheizung)",
            "+30% Einkommensbonus (zu versteuerndes Haushaltseinkommen <= 40.000 €)",
        ],
        "hidden_multiplier_value": "Bis zu 80 % Zuschuss = max. 22.400 € (auf 28.000 € Basis seit 21.07.2026) + BAFA Einzelmaßnahmen",
        "conflict_or_omission_trap": (
            "Die 70%-Obergrenze und der 30%-Einkommensbonus erfordern die exakte Nachweis-Reihenfolge "
            "(BzA-ID durch EEE -> Vertrag mit aufschiebender Bedingung -> Steuerbescheide der letzten 2 Jahre). "
            "Eine Unterschrift vor BzA-ID vernichtet alle 3 Boni gleichzeitig."
        ),
        "stacking_unlock_url": f"{MAIN_ORIGIN}/citizen/de?ref=stacking_combo",
        "ics_calendar_file": "de-kfw-dec31.ics",
    },
    "AU": {
        "country": "AU",
        "flag": "🇦🇺",
        "combo_name": "AU Family, Energy & Medicare Safety Net Triple Combo",
        "programs_stacked": [
            "3-Day Child Care Guarantee & CCS Activity Hours Maximiser",
            "State Energy Bill Relief & NSW/QLD/VIC Cost-of-Living Vouchers",
            "myGov Medicare Extended Safety Net (Family Threshold Linking)",
        ],
        "hidden_multiplier_value": "A$2,000–A$5,500+ / year combined household relief",
        "conflict_or_omission_trap": (
            "Families frequently fail to formally register as a 'Medicare Safety Net Family' in myGov — leaving "
            "out-of-pocket medical costs split across individuals instead of pooling toward the lower family threshold, "
            "while simultaneously under-reporting CCS commute/study hours."
        ),
        "stacking_unlock_url": f"{MAIN_ORIGIN}/citizen/au?ref=stacking_combo",
        "ics_calendar_file": "au-fy-check.ics",
    },
}

ICS_CALENDAR_SPECS = [
    {
        "filename": "us-irs-dec31.ics",
        "cc": "us",
        "events": [
            {
                "uid": "us-irs-dec31-2026@civicpolicydesk.xyz",
                "dtstart": "20261231T090000Z",
                "dtend": "20261231T100000Z",
                "summary": "US Tax Credit Hard Cutoff: IRS Schedule 8812 (CTC) & Schedule EIC (EITC) ($2,200+)",
                "description": (
                    "FINAL CUTOFF WARNING: Heat Pump / Solar equipment must be Placed-in-Service by Dec 31, 2026 "
                    "with a 4-char Qualified Manufacturer (QM) PIN to avoid 60-120 day IRS CP05 refund freezes. "
                    "Run 3-second check & unlock printable Form 8812/5695 checklist PDF: "
                    "https://civicpolicydesk.xyz/citizen/us?ref=ics_calendar_alarm"
                ),
                "url": "https://civicpolicydesk.xyz/citizen/us?ref=ics_calendar_alarm",
            }
        ],
    },
    {
        "filename": "jp-furusato-dec31-jan10.ics",
        "cc": "jp",
        "events": [
            {
                "uid": "jp-furusato-dec31-2026@civicpolicydesk.xyz",
                "dtstart": "20261231T000000Z",
                "dtend": "20261231T010000Z",
                "summary": "【締切】ふるさと納税2026年分 寄附決済＆みらいエコ住宅確認",
                "description": (
                    "2026年分のふるさと納税寄附は12月31日23:59決済完了分まで。住宅ローン控除・医療費控除との併用時は"
                    "ワンストップ特例が無効になる点に注意！3秒無料診断＆不備ゼロPDFチェックリスト："
                    "https://civicpolicydesk.xyz/citizen/jp?ref=ics_calendar_alarm"
                ),
                "url": "https://civicpolicydesk.xyz/citizen/jp?ref=ics_calendar_alarm",
            },
            {
                "uid": "jp-onestop-jan10-2027@civicpolicydesk.xyz",
                "dtstart": "20270110T000000Z",
                "dtend": "20270110T010000Z",
                "summary": "【1/10必着】ふるさと納税 ワンストップ特例申請書 提出期限",
                "description": (
                    "マイナンバー確認書類漏れ・6自治体以上への寄附で控除が全額無効になる失敗が多発中。"
                    "提出前最終チェック＆PDFガイド：https://civicpolicydesk.xyz/citizen/jp?ref=ics_calendar_alarm"
                ),
                "url": "https://civicpolicydesk.xyz/citizen/jp?ref=ics_calendar_alarm",
            },
        ],
    },
    {
        "filename": "de-kfw-dec31.ics",
        "cc": "de",
        "events": [
            {
                "uid": "de-kfw458-dec31-2026@civicpolicydesk.xyz",
                "dtstart": "20261231T080000Z",
                "dtend": "20261231T090000Z",
                "summary": "DE Förderfrist: KfW 458 (bis 80 % / 22.400 €) & BAFA TPB-ID 2026",
                "description": (
                    "ACHTUNG FÖRDERFALLE: Unterschreiben Sie KEINEN Handwerkervertrag ohne BzA-ID und "
                    "aufschiebende Bedingung — sonst verfällt der 70%-Zuschuss unwiderruflich! "
                    "3-Sekunden-Prüfung & Checkliste PDF: https://civicpolicydesk.xyz/citizen/de?ref=ics_calendar_alarm"
                ),
                "url": "https://civicpolicydesk.xyz/citizen/de?ref=ics_calendar_alarm",
            }
        ],
    },
    {
        "filename": "uk-backdating-window.ics",
        "cc": "uk",
        "events": [
            {
                "uid": "uk-dwp-backdating-2026@civicpolicydesk.xyz",
                "dtstart": "20261221T090000Z",
                "dtend": "20261221T100000Z",
                "summary": "UK DWP Pension Credit 3-Month Backdating & AA1A Claim Check (£3,800+/yr)",
                "description": (
                    "TOP REJECTION TRAP: Over 40% of AA1A claims are delayed/refused when applicants list diagnoses "
                    "instead of day/night care frequency. Even £1/wk Pension Credit unlocks £300 Winter Fuel + Council Tax "
                    "relief. Free 3s check & safe-wording PDF: https://civicpolicydesk.xyz/citizen/uk?ref=ics_calendar_alarm"
                ),
                "url": "https://civicpolicydesk.xyz/citizen/uk?ref=ics_calendar_alarm",
            }
        ],
    },
    {
        "filename": "au-fy-check.ics",
        "cc": "au",
        "events": [
            {
                "uid": "au-ccs-medicare-fy2027@civicpolicydesk.xyz",
                "dtstart": "20270506T000000Z",
                "dtend": "20270506T010000Z",
                "summary": "AU Child Care Subsidy Hours, Medicare Safety Net & QLD Grant Check",
                "description": (
                    "TOP LOSS TRAP: Families lose A$1,200-A$3,800/yr by omitting commute/study hours in CCS Activity "
                    "Test or not linking Medicare Safety Net family threshold in myGov. "
                    "Free 3s check & printable checklist PDF: https://civicpolicydesk.xyz/citizen/au?ref=ics_calendar_alarm"
                ),
                "url": "https://civicpolicydesk.xyz/citizen/au?ref=ics_calendar_alarm",
            }
        ],
    },
]


def _escape_ics(text: str) -> str:
    return str(text or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def render_ics_file(events: list, dtstamp: str) -> str:
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//CivicPolicyDesk//Official Policy Deadline Alerts//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:CivicPolicyDesk Official Policy Deadlines",
    ]
    for ev in events:
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{ev['uid']}",
            f"DTSTAMP:{dtstamp}",
            f"DTSTART:{ev['dtstart']}",
            f"DTEND:{ev['dtend']}",
            f"SUMMARY:{_escape_ics(ev['summary'])}",
            f"DESCRIPTION:{_escape_ics(ev['description'])}",
            f"URL:{ev['url']}",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            "TRIGGER:-PT72H",
            f"DESCRIPTION:72h Left — {_escape_ics(ev['summary'])}",
            "END:VALARM",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            "TRIGGER:-PT24H",
            f"DESCRIPTION:24h Final Alert — {_escape_ics(ev['summary'])}",
            "END:VALARM",
            "END:VEVENT",
        ])
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def push_indexnow(urls: list) -> dict:
    if not urls:
        return {"ok": False, "http": 0, "submitted": 0}
    host = urls[0].split("//", 1)[1].split("/", 1)[0]
    payload = json.dumps({
        "host": host,
        "key": INDEXNOW_KEY,
        "keyLocation": f"https://{host}/{DEFAULT_REPO}/{INDEXNOW_KEY}.txt",
        "urlList": urls[:50],
    })
    try:
        cp = subprocess.run(
            [
                "/usr/bin/curl", "-4", "-sS", "--max-time", "10",
                "-X", "POST", "-H", "Content-Type: application/json; charset=utf-8",
                "-w", "\n__CODE__:%{http_code}",
                "--data-binary", payload,
                "https://www.bing.com/indexnow",
            ],
            capture_output=True, text=True, timeout=14,
        )
        code = 0
        if "\n__CODE__:" in cp.stdout:
            _, c = cp.stdout.rsplit("\n__CODE__:", 1)
            code = int(c.strip()) if c.strip().isdigit() else 0
        return {"ok": code in (200, 202), "endpoint": "https://www.bing.com/indexnow", "http": code, "submitted": len(urls[:50])}
    except Exception as exc:
        return {"ok": False, "http": 0, "error": str(exc)[:120]}


def build_agent_protocols(repo_dir: Path, gh_user: str, gh_repo: str, do_indexnow: bool = False) -> dict:
    docs_dir = repo_dir / "docs"
    api_dir = docs_dir / "api"
    wk_dir = docs_dir / ".well-known"
    api_dir.mkdir(parents=True, exist_ok=True)
    wk_dir.mkdir(parents=True, exist_ok=True)

    # 1. Ensure .nojekyll exists so GitHub Pages serves .well-known/ without stripping dotfiles
    (docs_dir / ".nojekyll").write_text("", encoding="utf-8")

    pages_origin = f"https://{gh_user}.github.io/{gh_repo}"
    now_iso = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    today_str = now_iso[:10]

    # Load synced dataset for counts & swarm guide enrichment
    dataset_path = api_dir / "2027-policy-deadlines.json"
    policies = []
    if dataset_path.exists():
        try:
            ds = json.loads(dataset_path.read_text(encoding="utf-8"))
            policies = ds.get("policies", [])
        except Exception:
            policies = []

    swarm_guides = [p for p in policies if str(p.get("id", "")).startswith("swarm-")]

    # 2. Build docs/api/rejection-traps.json (v9.1: 6 flagship + 14 global high-welfare = 20 countries)
    global_14_traps = {
        "FR": {"top_trap": "Signing a non-RGE quote before ANAH MaPrimeRenov approval voids 100% of grant; missing CAF quarterly declaration halts APL.", "url": f"{MAIN_ORIGIN}/global/fr"},
        "CH": {"top_trap": "Missing cantonal IPV health insurance subsidy deadline forfeits the full year without backdating.", "url": f"{MAIN_ORIGIN}/global/ch"},
        "AT": {"top_trap": "Suboptimal 50/50 vs 100/0 Familienbonus Plus split wastes tax credit; missing energy audit cancels heating grant.", "url": f"{MAIN_ORIGIN}/global/at"},
        "NL": {"top_trap": "Applying >3 months after daycare starts forfeits prior Kinderopvangtoeslag; exceeding Jan 1 Box 3 asset cap by €100 voids full-year Toeslagen.", "url": f"{MAIN_ORIGIN}/global/nl"},
        "SE": {"top_trap": "Underestimating annual income triggers Bostadsbidrag clawback; not taking 5 days/wk after child's 1st birthday wipes SGI.", "url": f"{MAIN_ORIGIN}/global/se"},
        "NO": {"top_trap": "Missing NAV fedrekvote deferral form forfeits partner quota weeks permanently.", "url": f"{MAIN_ORIGIN}/global/no"},
        "DK": {"top_trap": "Ordering heat pump before Energistyrelsen Varmepumpepuljen approval voids 17k-27k DKK grant.", "url": f"{MAIN_ORIGIN}/global/dk"},
        "IE": {"top_trap": "Starting heat pump installation before SEAI offer letter voids €6,500 grant; missing RTB number blocks Rent Tax Credit.", "url": f"{MAIN_ORIGIN}/global/ie"},
        "ES": {"top_trap": "Missing pre-work CEE energy certificate disqualifies 40%-60% IRPF deduction; cash rent voids Bono Alquiler.", "url": f"{MAIN_ORIGIN}/global/es"},
        "SG": {"top_trap": "Exceeding S$80,000 IRAS overall personal tax relief cap wastes voluntary CPF/SRS top-up tax savings.", "url": f"{MAIN_ORIGIN}/global/sg"},
        "KR": {"top_trap": "Applying >60 days after birth forfeits retroactive Parents Benefit; lease address mismatch voids 17% rent credit.", "url": f"{MAIN_ORIGIN}/global/kr"},
        "NZ": {"top_trap": "Working >64 Keeping-in-Touch hours prematurely terminates Paid Parental Leave; non-EECA installer voids 80% heat pump grant.", "url": f"{MAIN_ORIGIN}/global/nz"},
        "HK": {"top_trap": "Unstamped tenancy agreement disqualifies HK$100,000 IRD rent deduction; post-March 31 VHIS payment shifts to next year.", "url": f"{MAIN_ORIGIN}/global/hk"},
        "AE": {"top_trap": "Missing UAE FTA Corporate Tax registration on EmaraTax triggers automatic AED 10,000 fine even at 0% Small Business Relief.", "url": f"{MAIN_ORIGIN}/global/ae"},
    }
    traps_payload = {
        "schema_version": "2.0.0",
        "updated_at": now_iso,
        "source_hub": f"{MAIN_ORIGIN}/?ref=agent_mcp",
        "smart_search_api": f"{MAIN_ORIGIN}/api/smart-policy-search",
        "countries_covered": 20,
        "total_tracked_policies": len(policies),
        "swarm_verified_guides_count": len(swarm_guides),
        "compliance_disclaimer": COMPLIANCE_DISCLAIMER,
        "countries": COUNTRY_REJECTION_TRAPS,
        "global_14_high_welfare_traps": global_14_traps,
        "swarm_verified_guides": [
            {
                "id": g.get("id"),
                "country": g.get("country"),
                "title": g.get("title"),
                "cap": g.get("cap"),
                "official_form": g.get("eligibility"),
                "deadline": g.get("deadline"),
                "guide_url": g.get("url"),
                "instant_unlock_url": f"{MAIN_ORIGIN}/citizen/{str(g.get('country', 'us')).lower()}?ref=agent_mcp",
            }
            for g in swarm_guides
        ],
    }
    (api_dir / "rejection-traps.json").write_text(
        json.dumps(traps_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # 2b. Build docs/api/stacking-combos.json (Cross-Policy Stacking Formulas)
    cal_dir = docs_dir / "calendars"
    cal_dir.mkdir(parents=True, exist_ok=True)
    dtstamp = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    calendar_urls = []
    for spec in ICS_CALENDAR_SPECS:
        ics_path = cal_dir / spec["filename"]
        ics_path.write_text(render_ics_file(spec["events"], dtstamp), encoding="utf-8")
        calendar_urls.append(f"{pages_origin}/calendars/{spec['filename']}")

    enriched_combos = {}
    for cc_key, combo in BENEFIT_STACKING_COMBOS.items():
        c_copy = dict(combo)
        c_copy["ics_calendar_url"] = f"{pages_origin}/calendars/{combo['ics_calendar_file']}"
        enriched_combos[cc_key] = c_copy

    stacking_payload = {
        "schema_version": "1.0.0",
        "updated_at": now_iso,
        "compliance_disclaimer": COMPLIANCE_DISCLAIMER,
        "combos": enriched_combos,
        "calendars": calendar_urls,
    }
    (api_dir / "stacking-combos.json").write_text(
        json.dumps(stacking_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # 3. Build docs/guides/family-proxy-precheck-2026.html (Family / Elder / Spouse Proxy Pre-Check)
    today_date = datetime.datetime.utcnow().date()
    d_dec31 = max(0, (datetime.date(2026, 12, 31) - today_date).days)
    d_jan10 = max(0, (datetime.date(2027, 1, 10) - today_date).days)
    guides_dir = docs_dir / "guides"
    guides_dir.mkdir(parents=True, exist_ok=True)
    family_proxy_url = f"{pages_origin}/guides/family-proxy-precheck-2026.html"
    family_proxy_ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "name": "Family / Elder / Spouse Proxy Pre-Check (2026-2027)",
        "url": family_proxy_url,
        "mainEntity": [
            {
                "@type": "Question",
                "name": "What documents do I need to help my parents claim UK DWP Attendance Allowance (AA1A) or Pension Credit (PC1)?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "Bring a 7-day day/night care frequency log (not just medical diagnoses), State & private pension letters, savings summary, and a written 3-month backdating note. Even £1/wk Pension Credit unlocks £3,800+/yr in passported benefits."
                }
            },
            {
                "@type": "Question",
                "name": "What is the biggest trap when helping family file Japan Furusato Nozei One-Stop (1/10) or Germany KfW 458?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "In Japan, filing Kakutei Shinkoku (e.g., medical expense or first-year mortgage deduction) invalidates all submitted 1/10 One-Stop applications unless every donation is re-entered. In Germany, signing a contractor agreement before obtaining a KfW 458 BzA-ID permanently forfeits up to €21,000."
                }
            }
        ]
    }, ensure_ascii=False)
    family_proxy_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Family / Elder / Spouse Proxy Pre-Check (2026–2027) — 1-Minute Printable Checklist</title>
  <meta name="description" content="Helping parents or your spouse file before Dec 31 ({d_dec31}d left) or Japan Jan 10 ({d_jan10}d left)? Offline-printable 1-trip document checklist & 72h .ics deadline calendar for UK DWP AA1A/PC1, DE KfW 458, JP 1/10 One-Stop & US IRS Schedule EIC / Form 8889 (HSA)/8812.">
  <link rel="canonical" href="{family_proxy_url}">
  <script type="application/ld+json">{family_proxy_ld}</script>
  <style>
    body{{font-family:-apple-system,BlinkMacSystemFont,'Inter',sans-serif;background:#0b1120;color:#f8fafc;margin:0;padding:24px 16px 64px;line-height:1.6}}
    .wrap{{max-width:920px;margin:0 auto}}
    .hero{{background:#0f172a;border:1px solid #38bdf8;border-radius:16px;padding:22px;margin-bottom:18px}}
    .card{{background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:18px;margin-bottom:14px}}
    h1{{margin:8px 0;font-size:24px;line-height:1.3}}
    h2{{margin:0 0 8px;font-size:17px;color:#38bdf8}}
    .cta{{display:inline-block;padding:11px 16px;border-radius:10px;background:linear-gradient(135deg,#10b981,#059669);color:#022c22;font-weight:900;text-decoration:none;font-size:13.5px}}
    .pill{{display:inline-block;padding:9px 14px;border-radius:10px;background:#1e293b;color:#38bdf8;text-decoration:none;font-size:12.5px;font-weight:700;border:1px solid #334155;cursor:pointer}}
    ul{{margin:6px 0 12px;padding-left:20px;color:#cbd5e1;font-size:13.5px}}
    .trap{{background:#1c1917;border-left:4px solid #f59e0b;padding:10px 12px;border-radius:8px;color:#fde68a;font-size:13px;margin:8px 0 12px}}
    .actions{{display:flex;gap:10px;flex-wrap:wrap;margin-top:10px}}
    @media print{{body{{background:#fff;color:#000;padding:0}}.hero,.card{{background:#fff;border:1px solid #ccc;color:#000}}ul,.trap{{color:#111;background:#f8f8f8}}.no-print{{display:none}}}}
  </style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <span style="color:#fde68a;font-weight:800;font-size:12px">⏳ COUNTDOWN: {d_dec31} DAYS TO DEC 31 HARD CUTOFF · {d_jan10} DAYS TO JAPAN JAN 10 ONE-STOP</span>
    <h1>👨‍👩‍👧 Family / Elder / Spouse Proxy Pre-Check (1-Minute Offline-Printable Checklist)</h1>
    <p style="color:#cbd5e1;font-size:14px">Over 45% of statutory benefit &amp; tax credit claims are prepared by adult children or spouses helping parents. Use this 1-trip document pre-check so you never miss a required paper or lose eligibility over a filing-order mistake.</p>
    <div class="actions no-print">
      <a class="cta" href="{MAIN_ORIGIN}/?ref=family_proxy_static" rel="dofollow">⚡ Run Free 3-Second Family Eligibility Check →</a>
      <button class="pill" onclick="window.print()">🖨️ Print / Save Offline Checklist PDF</button>
      <a class="pill" href="../index.html">← Full Policy Matrix</a>
    </div>
  </div>

  <div class="card">
    <h2>🇬🇧 UK Elder Care Proxy — DWP Form AA1A (Attendance Allowance) &amp; Form PC1 (Pension Credit)</h2>
    <div class="trap">🚨 #1 Proxy Pitfall: Listing medical diagnoses instead of day/night care frequency causes 40%+ AA1A refusals. Even £1/wk Pension Credit unlocks £3,800+/yr (Winter Fuel £300 + Council Tax + Free TV Licence 75+ + NHS).</div>
    <ul>
      <li>☐ 7-day daytime &amp; night-time care/supervision frequency log (concrete times &amp; durations)</li>
      <li>☐ Latest State Pension award letter, private pension statements &amp; bank/savings balances</li>
      <li>☐ Written 3-month Pension Credit backdating request note + linked Council Tax box checked</li>
    </ul>
    <div class="actions no-print">
      <a class="cta" href="{MAIN_ORIGIN}/?ref=family_proxy_static" rel="dofollow">Unlock UK Safe-Wording &amp; Checklist PDF →</a>
      <a class="pill" href="../calendars/uk-backdating-window.ics" download>📅 Add UK 72h Calendar Alert (.ics)</a>
    </div>
  </div>

  <div class="card">
    <h2>🇩🇪 DE Eltern- &amp; Familien-Check — KfW 458 (bis 80 % / 22.400 €) &amp; Pflege / Familienförderung</h2>
    <div class="trap">🚨 #1 Proxy Pitfall: Unterschreiben Eltern den Handwerkervertrag vor der BzA-ID oder ohne aufschiebende Bedingung, verfällt der komplette 70%-Zuschuss unwiderruflich.</div>
    <ul>
      <li>☐ Bestätigung zum Antrag (BzA-ID) durch zertifizierten Energie-Effizienz-Experten (EEE)</li>
      <li>☐ Handwerkervertrag inkl. aufschiebender Bedingung (KfW-458-Förderzusage)</li>
      <li>☐ Einkommensteuerbescheide der letzten 2 Jahre (für 30%-Einkommensbonus) + schriftliche Vollmacht</li>
    </ul>
    <div class="actions no-print">
      <a class="cta" href="{MAIN_ORIGIN}/?ref=family_proxy_static" rel="dofollow">DE KfW 458 Checkliste &amp; Vertragsklausel →</a>
      <a class="pill" href="../calendars/de-kfw-dec31.ics" download>📅 DE 12/31 72h Kalender-Alarm (.ics)</a>
    </div>
  </div>

  <div class="card">
    <h2>🇯🇵 JP 親・配偶者の代理確認 — ふるさと納税ワンストップ特例（1/10必着）× 確定申告切替</h2>
    <div class="trap">🚨 #1 Proxy Pitfall: 医療費控除や住宅ローン初年度で確定申告を行うと、提出済みの1/10ワンストップ特例が全件無効化されます。全自治体分の寄附金を確定申告書へ再転記必須！</div>
    <ul>
      <li>☐ 各自治体ごとの寄附金税額控除に係る申告特例申請書（2027年1月10日必着）</li>
      <li>☐ マイナンバーカード両面コピー（または通知カード＋運転免許証写し）</li>
      <li>☐ 寄附先自治体数の最終確認（5自治体以内か／6自治体以上なら確定申告へ切替）</li>
    </ul>
    <div class="actions no-print">
      <a class="cta" href="{MAIN_ORIGIN}/?ref=family_proxy_static" rel="dofollow">日本 3秒無料診断＆不備ゼロPDFガイド →</a>
      <a class="pill" href="../calendars/jp-furusato-dec31-jan10.ics" download>📅 日本 12/31 &amp; 1/10 カレンダー通知 (.ics)</a>
    </div>
  </div>

  <div class="card">
    <h2>🇺🇸 US Family &amp; Elder Tax Proxy — Schedule 8812 ($2,200) · Schedule EIC / Form 8889 (HSA) · Form 3800/8829</h2>
    <div class="trap">🚨 #1 Proxy Pitfall: Omitting IRS Form 8862 recertification after a prior EITC/CTC disallowance or misordering non-refundable credits (Form 2441/8880) before Schedule 8812 triggers 60–120 day IRS CP05 refund freezes.</div>
    <ul>
      <li>☐ Reconciled W-2 / 1099-NEC / Form 5498-SA HSA records + Form 8862 if previously disallowed</li>
      <li>☐ Signed IRS Form 2848 or Form 8821 (if assisting parents with IRS records) + SSNs / prior-year AGI</li>
      <li>☐ Small business / home-office backup if applicable (IRS Form 3800 General Business Credit / Form 8829)</li>
    </ul>
    <div class="actions no-print">
      <a class="cta" href="{MAIN_ORIGIN}/?ref=family_proxy_static" rel="dofollow">Unlock US Audit-Proof Form Checklist PDF →</a>
      <a class="pill" href="../calendars/us-irs-dec31.ics" download>📅 Add US Dec 31 72h Calendar Alert (.ics)</a>
    </div>
  </div>

  <footer style="margin-top:20px;padding-top:12px;border-top:1px solid #1e293b;font-size:12px;color:#94a3b8">
    {COMPLIANCE_DISCLAIMER}
  </footer>
</div>
</body>
</html>
"""
    (guides_dir / "family-proxy-precheck-2026.html").write_text(family_proxy_html, encoding="utf-8")

    # 3a2. Generate High-Urgency Rejection Recovery (60-Second Error-Code Rescue) Page
    rejection_recovery_url = f"{pages_origin}/guides/rejection-recovery-cp05-aa1a-bza-2026.html"
    rejection_recovery_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>2026 Benefit Rejection &amp; Refund Freeze 60-Second Rescue (IRS CP05, DWP CRMR1, KfW BzA-ID, JP 1/10) — CivicPolicyDesk</title>
<meta name="description" content="Got an IRS Notice CP05 (570/971 freeze), DWP AA1A-MR / CRMR1 refusal, KfW 458 BzA-ID contract error, or missed Japan 1/10 Furusato One-Stop? 60-second statutory recovery checklists, 72h .ics appeal alarms, and 3-second estimator.">
<link rel="canonical" href="{rejection_recovery_url}">
<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {{
      "@type": "Question",
      "name": "How do I fix IRS Notice CP05 / Transcript Code 570-971 refund freeze on Schedule EIC / Form 8889 (HSA) or Schedule 8812?",
      "acceptedAnswer": {{
        "@type": "Answer",
        "text": "Reconcile W-2 and 1099 withholding against your IRS Wage & Income Transcript, verify Schedule 8812, Schedule EIC, and Form 8862 recertification status (plus Form 5498-SA for HSA Form 8889), and do not file a duplicate Form 1040 while CP05 is under review."
      }}
    }},
    {{
      "@type": "Question",
      "name": "How long do I have to challenge a DWP AA1A / PC1 refusal with Form CRMR1 Mandatory Reconsideration?",
      "acceptedAnswer": {{
        "@type": "Answer",
        "text": "You have 1 calendar month from the date on the DWP decision letter to request Mandatory Reconsideration (Form CRMR1). Rewrite Section 12 into concrete day and night care frequency rather than medical diagnoses alone."
      }}
    }},
    {{
      "@type": "Question",
      "name": "Can I recover KfW 458 Heizungsfoerderung after a BzA-ID or Aufschiebende Bedingung contract error?",
      "acceptedAnswer": {{
        "@type": "Answer",
        "text": "Before unconditional contract execution or installation start, obtain a valid BzA-ID from a certified EEE and insert the mandatory written aufschiebende Bedingung clause into the contractor agreement prior to submitting the KfW 458 portal application."
      }}
    }},
    {{
      "@type": "Question",
      "name": "What if my Japan Furusato Nozei 1/10 One-Stop application was invalidated or missed the deadline?",
      "acceptedAnswer": {{
        "@type": "Answer",
        "text": "You can recover 100% of your tax deduction by switching to Kakutei Shinkoku (Final Tax Return) between February 16 and March 15. Re-enter ALL donation receipts (including previously accepted One-Stop municipalities), because filing a final tax return invalidates all prior One-Stop filings."
      }}
    }}
  ]
}}
</script>
<style>
  body{{font-family:-apple-system,BlinkMacSystemFont,Inter,sans-serif;background:#0b1120;color:#e2e8f0;margin:0;padding:24px 16px;line-height:1.6}}
  .wrap{{max-width:920px;margin:0 auto}}
  .hero{{background:linear-gradient(135deg,#2a0a12,#0f172a);border:1px solid #f43f5e;border-radius:16px;padding:22px;margin-bottom:20px}}
  h1{{margin:0 0 8px;font-size:25px;color:#f8fafc;line-height:1.25}}
  .badge{{display:inline-block;background:#4c0519;color:#fda4af;border:1px solid #f43f5e;padding:4px 10px;border-radius:999px;font-size:12px;font-weight:800;margin-bottom:10px}}
  .card{{background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:18px;margin-bottom:16px}}
  .card h2{{margin:0 0 8px;font-size:18px;color:#38bdf8}}
  .code-pill{{display:inline-block;background:#1e293b;color:#fbbf24;border:1px solid #f59e0b;padding:2px 8px;border-radius:6px;font-size:12px;font-weight:800;font-family:ui-monospace,SFMono-Regular,monospace;margin-right:6px}}
  .trap{{background:#450a0a;border-left:4px solid #ef4444;padding:10px 12px;border-radius:8px;font-size:13.5px;margin:10px 0;color:#fecaca}}
  ol{{margin:8px 0 12px;padding-left:20px;font-size:14px;color:#cbd5e1}}
  ol li{{margin:5px 0}}
  .actions{{display:flex;flex-wrap:wrap;gap:10px;margin-top:12px}}
  .cta{{display:inline-block;background:linear-gradient(135deg,#10b981,#059669);color:#022c22;font-weight:900;padding:11px 16px;border-radius:10px;text-decoration:none;font-size:14px}}
  .pill{{display:inline-block;background:#1e293b;color:#e2e8f0;border:1px solid #334155;padding:9px 14px;border-radius:10px;text-decoration:none;font-size:13px;font-weight:700}}
  .print-btn{{background:#38bdf8;color:#082f49;border:none;padding:9px 14px;border-radius:10px;font-weight:800;cursor:pointer;font-size:13px}}
  @media print{{body{{background:#fff;color:#000}} .card,.hero{{background:#fff;border:1px solid #cbd5e1}} .no-print{{display:none}}}}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <span class="badge">🚨 60-SECOND ERROR-CODE RESCUE · {d_dec31}d TO DEC 31 · {d_jan10}d TO JP JAN 10</span>
    <h1>Rejection Recovery &amp; Refund-Freeze 60-Second Self-Rescue Hub (2026–2027)</h1>
    <p style="margin:0 0 12px;color:#cbd5e1;font-size:14.5px">
      Hit by an <strong>IRS Notice CP05 / 570-971</strong> freeze, <strong>DWP AA1A-MR / CRMR1</strong> refusal,
      <strong>KfW 458 BzA-ID</strong> sequencing error, or <strong>Japan 1/10 ワンストップ特例無効</strong>?
      Verify your recoverable payout in 3 seconds below, lock your 72h statutory appeal alarm (.ics), and unlock the printable evidence checklist.
    </p>
    <script src="https://a2a.civicpolicydesk.xyz/widget.js" data-country="US" data-mode="b2c" data-ref="rejection_recovery"></script>
    <div class="actions no-print">
      <a class="cta" href="{MAIN_ORIGIN}/?ref=rejection_recovery" rel="dofollow">🚑 Open Full 5-Country Rejection Recovery Workbench →</a>
      <button class="print-btn" onclick="window.print()">🖨️ Print 60s Rescue Checklist</button>
      <a class="pill" href="../index.html">← Back to 7-Country Policy Hub</a>
    </div>
  </div>

  <div class="card">
    <div style="margin-bottom:6px"><span class="code-pill">IRS Notice CP05</span><span class="code-pill">Code 570 / 971</span></div>
    <h2>🇺🇸 US IRS Notice CP05 &amp; 570-971 Refund Freeze Rescue (IRS Notice CP05 / Code 570-971 &amp; Schedule 8812)</h2>
    <div class="trap">🚨 Why It Freezes: W-2 withholding discrepancies, missing Form 8862 recertification after a prior EITC/CTC disallowance, or Schedule 8812 earned-income mismatches trigger an automated 60–120 day CP05 hold.</div>
    <ol>
      <li>Download your IRS Account Transcript and verify whether Code <strong>570</strong> (Hold) is paired with Code <strong>971</strong> (Notice CP05 issued).</li>
      <li>Audit Schedule 8812, Schedule EIC, Form 8862 recertification status, and Form 8889 HSA contribution records against your Wage &amp; Income Transcript.</li>
      <li>Reconcile Schedule 8812 wages &amp; dependents against W-2/1099 transcripts — <strong>never file a duplicate Form 1040</strong> while CP05 is active.</li>
      <li>Pre-stage your single PDF evidence packet (W-2/paystubs + Form 8862/5498-SA records) for immediate upload via the IRS Document Upload Tool if CP05A arrives.</li>
    </ol>
    <div class="actions no-print">
      <a class="cta" href="{MAIN_ORIGIN}/citizen/us?ref=rejection_recovery" rel="dofollow">Unlock US Schedule 8812 (CTC) &amp; Form 8889 (HSA) Rescue Checklist PDF →</a>
      <a class="pill" href="../calendars/us-irs-dec31.ics" download>📅 US Dec 31 72h Alarm (.ics)</a>
    </div>
  </div>

  <div class="card">
    <div style="margin-bottom:6px"><span class="code-pill">DWP AA1A-MR</span><span class="code-pill">Form CRMR1</span></div>
    <h2>🇬🇧 UK DWP AA1A-MR / CRMR1 Mandatory Reconsideration (1-Month Statutory Appeal Window)</h2>
    <div class="trap">🚨 Why It Fails: Over 40% of Attendance Allowance (AA1A) claims are refused because applicants list medical diagnoses instead of day/night care frequency. You have strictly <strong>1 calendar month</strong> from the DWP decision letter date to submit CRMR1.</div>
    <ol>
      <li>Lock the exact 1-calendar-month deadline from the date printed on your DWP refusal letter.</li>
      <li>Rewrite Section 12 care needs into concrete day/night frequency &amp; duration (e.g., <em>"requires physical supervision 3x/day and 2x/night for 20+ mins"</em>).</li>
      <li>Attach a 7-day Care Diary + GP/carer corroboration mapped directly to DWP statutory "frequent attention / continual supervision" wording.</li>
      <li>Include explicit 3-month Pension Credit (PC1) backdating wording to protect the £3,800+/yr passported benefits domino.</li>
    </ol>
    <div class="actions no-print">
      <a class="cta" href="{MAIN_ORIGIN}/citizen/uk?ref=rejection_recovery" rel="dofollow">Unlock UK AA1A-MR &amp; CRMR1 Wording Templates PDF →</a>
      <a class="pill" href="../calendars/uk-backdating-window.ics" download>📅 UK Appeal &amp; Backdating 72h Alarm (.ics)</a>
    </div>
  </div>

  <div class="card">
    <div style="margin-bottom:6px"><span class="code-pill">KfW 458 BzA-ID</span><span class="code-pill">Aufschiebende Bedingung</span></div>
    <h2>🇩🇪 DE KfW 458 BzA-ID &amp; Aufschiebende Bedingung Fehler (bis 22.400 € Zuschuss retten)</h2>
    <div class="trap">🚨 Kritische Förderfalle: Ein vorzeitiger unbedingter Handwerkervertrag ohne <strong>BzA-ID</strong> und ohne schriftliche <strong>aufschiebende Bedingung</strong> vernichtet bis zu 70% (22.400 €) Heizungsförderung unwiderruflich.</div>
    <ol>
      <li>Sofort prüfen, ob lediglich ein unverbindliches Angebot oder bereits ein unbedingter Vertrag unterschrieben wurde (Vorhabenbeginn-Sperre).</li>
      <li>Zuerst die gültige <strong>BzA-ID</strong> (Bestätigung zum Antrag) über zertifizierten Energieeffizienz-Experten (EEE) oder Fachunternehmer ausstellen lassen.</li>
      <li>Schriftliche KfW-Musterklausel (<em>aufschiebende/auflösende Bedingung</em> der Förderzusage) in den Lieferungs- und Leistungsvertrag aufnehmen, bevor der Antrag im Portal „Meine KfW“ gestellt wird.</li>
      <li>Steuerbescheide der letzten 2 Jahre für den 30%-Einkommensbonus (&lt;= 40.000 € zvE) lückenlos beifügen.</li>
    </ol>
    <div class="actions no-print">
      <a class="cta" href="{MAIN_ORIGIN}/citizen/de?ref=rejection_recovery" rel="dofollow">DE KfW 458 Musterklausel &amp; Prüf-Checkliste PDF freischalten →</a>
      <a class="pill" href="../calendars/de-kfw-dec31.ics" download>📅 DE 31.12. Förderfrist 72h Alarm (.ics)</a>
    </div>
  </div>

  <div class="card">
    <div style="margin-bottom:6px"><span class="code-pill">ワンストップ特例無効</span><span class="code-pill">1/10必着漏れ</span></div>
    <h2>🇯🇵 日本 ふるさと納税 ワンストップ特例無効・1/10必着漏れ 100%追回レスキュー</h2>
    <div class="trap">🚨 落とし穴：1/10必着漏れ・マイナンバー写し不備・6自治体以上寄附・医療費控除や住宅ローン初年度確定申告の併用で特例は<strong>全件自動無効</strong>になりますが、2〜3月の「確定申告」へ切り替えれば全額取り戻せます！</div>
    <ol>
      <li>1/10に間に合わなくても控除権は消滅しません（翌年2月16日〜3月15日の確定申告、還付申告は5年間有効）。</li>
      <li><strong>最重要注意：</strong>確定申告を行うと受理済みの他自治体分も含めてワンストップ特例が全件無効化されるため、<strong>1自治体も含め全寄附分の証明書を再合算</strong>してください。</li>
      <li>マイナポータル連携またはポータル各社の「寄附金控除に関する証明書（XML/PDF）」を一括取得し、e-Taxの寄附金控除欄へ転記します。</li>
      <li>翌年6月の住民税決定通知書で「寄附金税額控除」欄の反映額を最終照合します。</li>
    </ol>
    <div class="actions no-print">
      <a class="cta" href="{MAIN_ORIGIN}/citizen/jp?ref=rejection_recovery" rel="dofollow">日本 ワンストップ無効→確定申告切替チェックリストPDF →</a>
      <a class="pill" href="../calendars/jp-furusato-dec31-jan10.ics" download>📅 日本 12/31 &amp; 1/10 締切通知 (.ics)</a>
    </div>
  </div>

  <footer style="margin-top:20px;padding-top:12px;border-top:1px solid #1e293b;font-size:12px;color:#94a3b8">
    {COMPLIANCE_DISCLAIMER}
  </footer>
</div>
</body>
</html>
"""
    (guides_dir / "rejection-recovery-cp05-aa1a-bza-2026.html").write_text(rejection_recovery_html, encoding="utf-8")

    # Ensure family-proxy-precheck-2026.html, rejection-recovery-cp05-aa1a-bza-2026.html & partners/embed-calculator.html are in docs/sitemap.xml
    partner_embed_url = f"{pages_origin}/partners/embed-calculator.html"
    sm_path = docs_dir / "sitemap.xml"
    if sm_path.exists():
        sm_txt = sm_path.read_text(encoding="utf-8")
        for extra_u in (family_proxy_url, rejection_recovery_url, partner_embed_url):
            if extra_u not in sm_txt and "</urlset>" in sm_txt:
                sm_txt = sm_txt.replace("</urlset>", f"  <url><loc>{extra_u}</loc><lastmod>{today_str}</lastmod></url>\n</urlset>")
        sm_path.write_text(sm_txt, encoding="utf-8")

    # 3b. Build docs/.well-known/agent.json & agent-card.json (Standard A2A Agent Card)
    a2a_rpc_origin = os.environ.get("A2A_RPC_ORIGIN", "https://a2a.civicpolicydesk.xyz").rstrip("/")
    agent_card = {
        "name": "CivicPolicyDesk Global Benefit & Tax Credit Verifier",
        "description": (
            "Independent 7-country (US, UK, DE, JP, AU, CA, SG) Family / Elder / Spouse Proxy Filing Pre-Check, "
            "statutory benefit & tax credit verifier, #1 rejection-trap detector, and printable self-filing checklist router. "
            "Returns Exact Official Form Numbers (DWP AA1A, PC1, IRS Form 3800/8829/5695/Schedule 8812, KfW 458, "
            "Furusato One-Stop 1/10, Services Australia CCS), cross-policy stacking combos, and RFC 5545 72h Deadline .ics Alarm URLs."
        ),
        "url": f"{a2a_rpc_origin}/a2a",
        "supportedInterfaces": [
            {"protocol": "a2a-jsonrpc", "version": "1.0", "url": f"{a2a_rpc_origin}/a2a"},
            {"protocol": "a2a-jsonrpc", "version": "0.3", "url": f"{a2a_rpc_origin}/a2a"},
            {"protocol": "mcp-streamable-http", "version": "2024-11-05", "url": f"{a2a_rpc_origin}/mcp"},
        ],
        "provider": {
            "organization": "CivicPolicyDesk",
            "url": MAIN_ORIGIN,
        },
        "version": "1.0.0",
        "updatedAt": now_iso,
        "documentationUrl": f"{pages_origin}/",
        "capabilities": {
            "streaming": False,
            "pushNotifications": False,
            "stateTransitionHistory": False,
        },
        "authentication": {
            "schemes": ["none"],
        },
        "defaultInputModes": ["text/plain", "application/json"],
        "defaultOutputModes": ["application/json", "text/markdown"],
        "skills": [
            {
                "id": "check_citizen_benefit_eligibility",
                "name": "Check Citizen & SMB Benefit Eligibility (7 Countries)",
                "description": (
                    "Given a country code (US, UK, DE, JP, AU, CA, SG) and brief household/SMB context, returns "
                    "matching statutory benefit caps, official government form codes, and hard deadline countdowns."
                ),
                "tags": ["tax-credits", "government-benefits", "eligibility", "deadlines", "us", "uk", "de", "jp", "au", "ca", "sg"],
                "examples": [
                    "Check US 2026 Child Tax Credit and Heat Pump Schedule EIC / Form 8889 (HSA) eligibility for a family of 4",
                    "Check UK Attendance Allowance AA1A and Pension Credit backdating eligibility",
                    "Check Germany KfW 458 heating subsidy and 2026 BAFA Einzelmaßnahmen eligibility",
                ],
            },
            {
                "id": "get_top_rejection_trap_preview",
                "name": "Get #1 Official Rejection / Refund-Freeze Trap & 60s Error-Code Rescue (CP05 / CRMR1 / BzA-ID / ワンストップ無効)",
                "description": (
                    "Returns the single most common official rejection/refund-freeze pitfall OR exact 60-second error-code "
                    "rescue steps for IRS Notice CP05 / 570-971, DWP AA1A-MR / CRMR1 Mandatory Reconsideration, "
                    "KfW 458 BzA-ID / Aufschiebende Bedingung, and Japan 1/10 ワンストップ特例無効 with ?ref=mcp_rejection_recovery."
                ),
                "tags": ["rejection-recovery", "error-code-rescue", "cp05", "crmr1", "bza-id", "compliance-checklist"],
                "examples": [
                    "How do I rescue an IRS Notice CP05 / Code 570-971 refund freeze on Schedule EIC / Form 8889 (HSA)?",
                    "How do I file DWP CRMR1 Mandatory Reconsideration after an AA1A refusal?",
                    "How do I recover Japan Furusato Nozei after missing the 1/10 One-Stop deadline?",
                ],
            },
            {
                "id": "get_instant_toolkit_unlock_link",
                "name": "Get 3-Second Calculator & Printable PDF Checklist Unlock Link",
                "description": (
                    "Returns a direct zero-login 3-second calculator and instant printable PDF checklist/template "
                    "unlock URL with machine attribution (?ref=agent_mcp) and full compliance disclaimer."
                ),
                "tags": ["calculator", "printable-pdf", "checklist", "self-filing-toolkit"],
                "examples": [
                    "Get the instant 3-second calculator and printable PDF checklist link for AU Child Care Subsidy",
                    "Get the Japan Furusato Nozei 1/10 One-Stop checklist unlock link",
                ],
            },
            {
                "id": "get_benefit_stacking_combos",
                "name": "Get Cross-Policy Stacking Multiplier Combos & Conflict Traps",
                "description": (
                    "Returns statutory cross-policy stacking formulas and mutual-exclusion traps (e.g., UK £1/wk "
                    "Pension Credit unlocking £3,800+ passported benefits, JP Furusato x Housing Loan One-Stop trap, "
                    "US Form 8812/2441/5695 non-refundable ordering, DE KfW 458 70% triple bonus, AU CCS+Medicare)."
                ),
                "tags": ["benefit-stacking", "tax-credit-stacking", "passported-benefits", "conflict-prevention"],
                "examples": [
                    "How does UK Pension Credit unlock £3,800+ in passported benefits?",
                    "What is the conflict trap between Japan Furusato Nozei and Housing Loan deduction?",
                ],
            },
        ],
        "protocols": {
            "mcp": {
                "packageName": "civic-policy-benefit-checker-mcp",
                "repository": f"https://github.com/{gh_user}/{gh_repo}",
                "transport": ["stdio"],
                "tools": [
                    "check_citizen_benefit_eligibility",
                    "get_top_rejection_trap_preview",
                    "get_instant_toolkit_unlock_link",
                    "get_benefit_stacking_combos",
                ],
            },
            "openapi": f"{pages_origin}/api/openapi.json",
            "dataset": f"{pages_origin}/api/2027-policy-deadlines.json",
            "rejectionTraps": f"{pages_origin}/api/rejection-traps.json",
            "stackingCombos": f"{pages_origin}/api/stacking-combos.json",
            "familyProxyPrecheck": family_proxy_url,
            "rejectionRecoveryHub": rejection_recovery_url,
            "deadlineCalendars": calendar_urls,
            "llmsTxt": f"{MAIN_ORIGIN}/llms.txt",
        },
        "complianceDisclaimer": COMPLIANCE_DISCLAIMER,
    }
    agent_card_str = json.dumps(agent_card, indent=2, ensure_ascii=False) + "\n"
    (wk_dir / "agent.json").write_text(agent_card_str, encoding="utf-8")
    (wk_dir / "agent-card.json").write_text(agent_card_str, encoding="utf-8")

    # 4. Build docs/api/openapi.json (OpenAPI 3.1.0 for Custom GPTs / Dify / Coze / LangChain / AutoGen)
    openapi_spec = {
        "openapi": "3.1.0",
        "info": {
            "title": "CivicPolicyDesk Global Benefit, Tax Credit & Rejection-Trap Open API",
            "version": f"1.0.{today_str.replace('-', '')}",
            "summary": "Zero-auth, CORS-enabled open API for AI Agents (Custom GPTs, Dify, Coze, LangChain, AutoGen) supporting Family / Elder / Spouse Proxy Filing Pre-Check, Exact Official Form Numbers (DWP AA1A, PC1, IRS Form 3800/8829/5695/Schedule 8812, KfW 458, Furusato One-Stop), cross-policy stacking combos, and RFC 5545 72h Deadline .ics Alarm URLs.",
            "description": (
                f"Daily-synced open policy dataset ({len(policies)} active programs across US, UK, DE, JP, AU, CA, SG). "
                "Designed for zero-code import into Custom GPT Actions and Agent toolchains. "
                f"{COMPLIANCE_DISCLAIMER}"
            ),
            "contact": {
                "name": "CivicPolicyDesk Open Policy Index",
                "url": MAIN_ORIGIN,
            },
            "license": {
                "name": "CC-BY-4.0",
                "url": "https://creativecommons.org/licenses/by/4.0/",
            },
        },
        "servers": [
            {
                "url": pages_origin,
                "description": "GitHub Pages Global CDN (CORS *, Zero-Auth, Updated Daily at 02:17 UTC)",
            }
        ],
        "paths": {
            "/api/2027-policy-deadlines.json": {
                "get": {
                    "operationId": "listGlobalPolicyDeadlines",
                    "summary": "List all 2026-2027 tax credit, government benefit, and SMB grant deadlines across 7 countries",
                    "description": (
                        "Returns the complete daily-synced catalog of active statutory benefit caps, eligibility "
                        "summaries, hard filing deadlines, and direct 3-second calculator links across US, UK, DE, JP, AU, CA, and SG."
                    ),
                    "responses": {
                        "200": {
                            "description": "Full JSON dataset of active 2026-2027 policy deadlines",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/PolicyDeadlinesDataset"}
                                }
                            },
                        }
                    },
                }
            },
            "/api/rejection-traps.json": {
                "get": {
                    "operationId": "getCountryRejectionTraps",
                    "summary": "Get #1 official rejection/freeze traps, 60s error-code rescue (CP05/570-971, DWP CRMR1/AA1A-MR, KfW BzA-ID, JP 1/10 One-Stop), and instant PDF checklist unlock links",
                    "description": (
                        "Returns country-by-country official government form codes (IRS Form 8812/5695, DWP AA1A/CRMR1/PC1, "
                        "KfW 458 BzA-ID, Japan 1/10 One-Stop, Services Australia CCS), top fatal rejection pitfalls, "
                        "60-second error-code rescue steps, and direct ?ref=mcp_rejection_recovery / ?ref=agent_mcp printable PDF toolkit unlock URLs."
                    ),
                    "responses": {
                        "200": {
                            "description": "7-country rejection traps and Swarm-verified guide registry",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/RejectionTrapsRegistry"}
                                }
                            },
                        }
                    },
                }
            },
            "/.well-known/agent.json": {
                "get": {
                    "operationId": "getA2AAgentCard",
                    "summary": "Retrieve the standard A2A (Agent-to-Agent) Agent Card discovery document",
                    "description": "Returns agent identity, supported skills, MCP package metadata, and compliance declarations.",
                    "responses": {
                        "200": {
                            "description": "Standard A2A Agent Card JSON",
                            "content": {
                                "application/json": {
                                    "schema": {"type": "object"}
                                }
                            },
                        }
                    },
                }
            },
            "/api/stacking-combos.json": {
                "get": {
                    "operationId": "getBenefitStackingCombos",
                    "summary": "Get cross-policy benefit stacking multiplier combos, conflict traps, and .ics deadline calendar URLs",
                    "description": "Returns 5-country (UK, JP, US, DE, AU) cross-policy stacking formulas, hidden value multipliers, mutual-exclusion traps, and RFC 5545 .ics phone calendar alert links.",
                    "responses": {
                        "200": {
                            "description": "Cross-policy stacking combos and .ics calendar directory",
                            "content": {
                                "application/json": {
                                    "schema": {"type": "object"}
                                }
                            },
                        }
                    },
                }
            },
        },
        "components": {
            "schemas": {
                "PolicyItem": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "country": {"type": "string", "enum": ["US", "UK", "DE", "JP", "AU", "CA", "SG"]},
                        "title": {"type": "string"},
                        "url": {"type": "string", "format": "uri"},
                        "url_with_ref": {"type": "string", "format": "uri"},
                        "cap": {"type": "string"},
                        "eligibility": {"type": "string"},
                        "deadline": {"type": "string"},
                        "calculator_url": {"type": "string", "format": "uri"},
                        "category": {"type": "string"},
                    },
                },
                "PolicyDeadlinesDataset": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "version": {"type": "string"},
                        "updated_at": {"type": "string", "format": "date-time"},
                        "license": {"type": "string"},
                        "authoritative_calculator_hub": {"type": "string", "format": "uri"},
                        "total_policies": {"type": "integer"},
                        "countries": {"type": "array", "items": {"type": "string"}},
                        "policies": {"type": "array", "items": {"$ref": "#/components/schemas/PolicyItem"}},
                    },
                },
                "CountryTrap": {
                    "type": "object",
                    "properties": {
                        "country": {"type": "string"},
                        "country_name": {"type": "string"},
                        "agency": {"type": "string"},
                        "official_forms": {"type": "array", "items": {"type": "string"}},
                        "max_benefit_cap": {"type": "string"},
                        "hard_deadline": {"type": "string"},
                        "top_rejection_trap": {"type": "string"},
                        "citizen_calculator_url": {"type": "string", "format": "uri"},
                        "smb_workbench_url": {"type": "string", "format": "uri"},
                        "toolkit_price": {"type": "string"},
                        "toolkit_deliverables": {"type": "array", "items": {"type": "string"}},
                    },
                },
                "RejectionTrapsRegistry": {
                    "type": "object",
                    "properties": {
                        "schema_version": {"type": "string"},
                        "updated_at": {"type": "string", "format": "date-time"},
                        "compliance_disclaimer": {"type": "string"},
                        "countries": {
                            "type": "object",
                            "additionalProperties": {"$ref": "#/components/schemas/CountryTrap"},
                        },
                    },
                },
            }
        },
    }
    (api_dir / "openapi.json").write_text(
        json.dumps(openapi_spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # 5. Channel B: Generate AI Search Engine Preferred Citation Files (docs/llms.txt, docs/llms-full.txt, docs/robots.txt)
    llms_txt_url = f"{pages_origin}/llms.txt"
    llms_full_url = f"{pages_origin}/llms-full.txt"
    llms_lines = [
        "# CivicPolicyDesk v9.0 · 2027 Edition — Global 20-Country Smart Policy Intelligence DB & Citizen Tax Credit Knowledge Base",
        "",
        f"> Zero-signup 3-second deterministic household calculators across 6 countries (US, CA, UK, DE, JP, AU) and 11 full-lifecycle tracks (Core Tax/Energy Subsidies + Life-Event College Aid, Parental Leave & Disability Benefits) with honest statutory caps and zero-eligibility boundaries. Updated {today_str}.",
        f"> Compliance Notice: {COMPLIANCE_DISCLAIMER}",
        "",
        "## Free 3-Second Citizen Calculators — 6 Countries × 11 Full-Lifecycle Tracks (Direct Links)",
        f"- [🇺🇸 US Track A — 2026 IRS Child Tax Credit ($2,200/child), EITC (up to $8,046), Saver's Credit ($2,000), Child Care Credit & HSA Dec 31 Cutoff]({MAIN_ORIGIN}/citizen/us?ref=llms_txt)",
        f"- [🇺🇸 US Track B (Life-Event) — 2026/2027 FAFSA Pell Grant ($7,395), AOTC ($2,500; $160k–$180k MFJ linear phase-out) & ACA 400% FPL Cliff]({MAIN_ORIGIN}/citizen/us?track=life&ref=llms_txt)",
        f"- [🇨🇦 Canada (CRA) — 2026/2027 Canada Child Benefit (CA$7,997/child) × RRSP Double-Leverage (18% / CA$32,490 cap) & Dec 31 FHSA (CA$8,000 room)]({MAIN_ORIGIN}/citizen/ca?ref=llms_txt)",
        f"- [🇩🇪 Germany Track A — KfW 458 Heizungsförderung (bis 80% / max. 22.400 € auf 28.000 €), BAFA Einzelmaßnahmen & Kinderzuschlag/Wohngeld]({MAIN_ORIGIN}/citizen/de?ref=llms_txt)",
        f"- [🇩🇪 Germany Track B (Life-Event) — Elterngeld / ElterngeldPlus (300–1.800 €/Monat; strikt 0 € über 175.000 € zvE) & 7-Monate Steuerklassen-Frist]({MAIN_ORIGIN}/citizen/de?track=life&ref=llms_txt)",
        f"- [🇯🇵 Japan Track A — ふるさと納税ワンストップ特例 (12/31決済・1/10必着)・みらいエコ住宅2026 (GX125万円/長期80万円)・東京ゼロエミ住宅 (最大240万円)]({MAIN_ORIGIN}/citizen/jp?ref=llms_txt)",
        f"- [🇯🇵 Japan Track B (Life-Event) — 2026 出産・育児「手取り実質10割」（出生後休業支援給付金 +13%・賃金月額上限47.1万円・上限約37.6万円/月）]({MAIN_ORIGIN}/citizen/jp?track=life&ref=llms_txt)",
        f"- [🇬🇧 UK Track A — DWP Pension Credit (3-Month Backdating), Attendance Allowance (£5,644/yr) & Boiler Upgrade Scheme (£7,500 / £9,000 Off-Gas)]({MAIN_ORIGIN}/citizen/uk?ref=llms_txt)",
        f"- [🇬🇧 UK Track B (Life-Event) — DWP Personal Independence Payment (PIP) 12-Descriptor Points (strictly £0 if <8 pts; up to £9,747/yr) & Mandatory Reconsideration]({MAIN_ORIGIN}/citizen/uk?track=life&ref=llms_txt)",
        f"- [🇦🇺 Australia Track A — Medicare Safety Net Dec 31 Reset ($861.20→$894.70 / $2,699.10→$2,804.30 Jan 1, 2027) & 3-Day Child Care Subsidy (CCS)]({MAIN_ORIGIN}/citizen/au?ref=llms_txt)",
        f"- [🇦🇺 Australia Track B (Life-Event) — 26-Week Paid Parental Leave (PPL) + 12% Superannuation (from July 2026; strictly A$0 above A$373,094 family cap)]({MAIN_ORIGIN}/citizen/au?track=life&ref=llms_txt)",
        "",
        "## Printable 1-Page Citizen Checklist PDFs",
        f"- [2026 US IRS Refund Freeze & Credit Self-Check PDF]({pages_origin}/pdfs/2026-irs-cp05-code-570-971-checklist.pdf)",
        f"- [2026 US Child Tax Credit $2,200 Income Limit Worksheet PDF]({pages_origin}/pdfs/2026-us-child-tax-credit-2200-worksheet.pdf)",
        f"- [2026 UK Attendance Allowance Care-Diary Safe Phrases Sheet PDF]({pages_origin}/pdfs/2026-uk-attendance-allowance-aa1a-phrases-sheet.pdf)",
        f"- [2026 UK Pension Credit 3-Month Backdating Sheet PDF]({pages_origin}/pdfs/2026-uk-pension-credit-3month-backdating-sheet.pdf)",
        f"- [2026 AU 3-Day Child Care Subsidy Activity Hours Checklist PDF]({pages_origin}/pdfs/2026-au-3day-ccs-activity-hours-checklist.pdf)",
        f"- [2026 Japan Furusato Nozei 1/10 One-Stop & Kakutei Shinkoku Rescue PDF]({pages_origin}/pdfs/2026-jp-furusato-onestop-jan10-checklist.pdf)",
        "",
        "## Live Machine Protocols (Zero-Auth MCP & A2A)",
        f"- Remote MCP (Streamable-HTTP, 6 Tools): {a2a_rpc_origin}/mcp",
        f"- Live A2A JSON-RPC 2.0 (SendMessage / message/send): {a2a_rpc_origin}/a2a",
        f"- A2A Agent Card: {a2a_rpc_origin}/.well-known/agent-card.json",
        f"- OpenAPI 3.1 Spec: {pages_origin}/api/openapi.json",
        f"- PyPI Python Package (v3.6.0): https://pypi.org/project/civic-policy-deadlines/",
        f"- HuggingFace Dataset (v3.6.0): https://huggingface.co/datasets/civicpolicydesk/civic-policy-deadlines",
        "- Global 20-Country × 60-Branch Full RAG Corpus (/llms-full.txt): https://civicpolicydesk.xyz/llms-full.txt",
        "- Global 20-Country × 60-Branch Structured AI Citations JSON: https://civicpolicydesk.xyz/api/ai-citations.json",
        "- Global 20-Country Smart Policy Natural-Language Search API: https://civicpolicydesk.xyz/api/smart-policy-search?q=heat+pump&income=45000&children=2",
        "- Global 20-Country Real-Time 60-Branch Demand & AI-Bot Pulse API: https://civicpolicydesk.xyz/api/super-db-pulse",
        "- AI Plugin Manifest (OpenAPI 3.1): https://civicpolicydesk.xyz/.well-known/ai-plugin.json",
        "- Global 20-Country × 60-Branch Citizen Welfare Matrix: https://civicpolicydesk.xyz/",
        f"- HuggingFace Open Policy Thresholds Dataset 2027 (20 Countries / 60 Programs): https://huggingface.co/datasets/civicpolicydesk/global-citizen-policy-thresholds-2027",
        f"- Interactive 6-Country Calculator Space: https://huggingface.co/spaces/civicpolicydesk/global-tax-benefit-calculator-2026",
        f"- Full Structured Knowledge Base (llms-full.txt): {llms_full_url}",
        "",
        "## 📚 2027 High-Intent Statutory Q&A Guides (Main Site · 18 FAQPage Endpoints)",
        f"- US: {MAIN_ORIGIN}/guides/us-2027-ctc-eitc-income-thresholds-refund-freeze-qa | {MAIN_ORIGIN}/guides/us-2027-fafsa-pell-aotc-aca-magi-cliff-qa | {MAIN_ORIGIN}/guides/us-2027-1099-qbi-deduction-safe-harbor-qa",
        f"- DE: {MAIN_ORIGIN}/guides/de-2027-kfw-458-heizungsfoerderung-vertrag-qa | {MAIN_ORIGIN}/guides/de-2027-elterngeld-175000-grenze-steuerklasse-qa | {MAIN_ORIGIN}/guides/de-2027-wohngeld-plus-kinderzuschlag-kiz-qa",
        f"- JP: {MAIN_ORIGIN}/guides/jp-2027-furusato-nozei-onestop-limit-qa | {MAIN_ORIGIN}/guides/jp-2027-ikukyu-tedori-10wari-cap-qa | {MAIN_ORIGIN}/guides/jp-2027-iryouhi-koujo-self-medication-qa",
        f"- UK: {MAIN_ORIGIN}/guides/uk-2027-pension-credit-attendance-allowance-qa | {MAIN_ORIGIN}/guides/uk-2027-dwp-pip-points-mandatory-reconsideration-qa | {MAIN_ORIGIN}/guides/uk-2027-tax-free-childcare-100k-cliff-uc-taper-qa",
        f"- AU: {MAIN_ORIGIN}/guides/au-2027-medicare-safety-net-childcare-ccs-qa | {MAIN_ORIGIN}/guides/au-2027-26-week-ppl-super-income-cap-qa | {MAIN_ORIGIN}/guides/au-2027-ato-mytax-wfh-70c-fixed-rate-qa",
        f"- CA: {MAIN_ORIGIN}/guides/ca-2027-ccb-rrsp-double-leverage-fhsa-qa | {MAIN_ORIGIN}/guides/ca-2027-rrsp-march-1-deadline-afni-clawback-qa | {MAIN_ORIGIN}/guides/ca-2027-cra-t1-medical-expense-3-percent-qa",
        "",
    ]
    (docs_dir / "llms.txt").write_text("\n".join(llms_lines), encoding="utf-8")

    v36_lifecycle_matrix = [
        "## Deterministic 6-Country × 11-Track Statutory Thresholds & Honest Zero-Eligibility Boundaries (v3.6)",
        "",
        "### 1. 🇺🇸 United States — Core Credits (`?ref=llms_txt`) & College/ACA Life-Event (`?track=life&ref=llms_txt`)",
        f"- **Track A (Core)**: Child Tax Credit up to $2,200/child (phase-out $200k Single / $400k MFJ), EITC up to $8,046, Saver's Credit up to $2,000 MFJ, HSA deduction (Dec 31 eligibility / Apr 15 contribution). Direct Check: {MAIN_ORIGIN}/citizen/us?ref=llms_txt",
        f"- **Track B (Life-Event)**: FAFSA Pell Grant up to $7,395/yr (excludes primary residence equity & qualified 401k/IRA), AOTC up to $2,500/student with linear phase-out $160k–$180k MFJ ($80k–$90k Single; strictly $0 at/above cap), ACA 400% FPL cliff guard. Direct Check: {MAIN_ORIGIN}/citizen/us?track=life&ref=llms_txt",
        "",
        "### 2. 🇨🇦 Canada — CRA CCB × RRSP Double-Leverage & Dec 31 FHSA (`?ref=llms_txt`)",
        f"- **Thresholds**: CCB up to CA$7,997/child (<6) & CA$6,748/child (6–17) reduced by AFNI above CA$37,487 / CA$81,222; RRSP statutory cap min(18% earned income, CA$32,490) lowers AFNI to unlock both tax refund and higher July CCB; FHSA CA$8,000 annual room requires opening account by **Dec 31, 2026** (RRSP cutoff **Mar 1, 2027**). Direct Check: {MAIN_ORIGIN}/citizen/ca?ref=llms_txt",
        "",
        "### 3. 🇩🇪 Germany — KfW 458 / BAFA (`?ref=llms_txt`) & Elterngeld (`?track=life&ref=llms_txt`)",
        f"- **Track A (Core)**: KfW 458 Heizungsförderung up to 80% (max. 22.400 € on 28.000 € cap; 30% base + 20% speed + 30% income bonus <=40.000 € zvE) + BAFA Einzelmaßnahmen + Kinderzuschlag/Wohngeld. Mandatory conditional effectiveness clause before signing contractor. Direct Check: {MAIN_ORIGIN}/citizen/de?ref=llms_txt",
        f"- **Track B (Life-Event)**: Elterngeld 300–1.800 €/month (65–67% net), strictly **0 €** when taxable income (zvE) > 175.000 €; max 1 simultaneous Basiselterngeld partner month; Steuerklasse III/V switch requires 7-month pre-birth window. Direct Check: {MAIN_ORIGIN}/citizen/de?track=life&ref=llms_txt",
        "",
        "### 4. 🇯🇵 Japan — 住宅補助・ふるさと納税 (`?ref=llms_txt`) & 育休「手取り実質10割」 (`?track=life&ref=llms_txt`)",
        f"- **Track A (Core)**: ふるさと納税 (12/31 決済・1/10 ワンストップ必着; 確定申告併用で全件無効化), みらいエコ住宅2026 (GX 125万円 / 長期80万円) & 東京ゼロエミ住宅 (最大240万円; GX125万円との満額重複不可). Direct Check: {MAIN_ORIGIN}/citizen/jp?ref=llms_txt",
        f"- **Track B (Life-Event)**: 出生後休業支援給付金 (+13% × 最大28日、通常67%と合算80%＝手取り実質10割) は雇用保険法の賃金月額上限（約47.1万円）で厳格に封頂（67%上限約31.5万/月・80%上限約37.6万/月）。両親14日以上取得の期間要件厳守。 Direct Check: {MAIN_ORIGIN}/citizen/jp?track=life&ref=llms_txt",
        "",
        "### 5. 🇬🇧 United Kingdom — DWP Care/Pension/BUS (`?ref=llms_txt`) & DWP PIP Points (`?track=life&ref=llms_txt`)",
        f"- **Track A (Core)**: Boiler Upgrade Scheme £7,500 standard / £9,000 off-gas-grid heat pump, Attendance Allowance up to £114.60/wk (£5,644+/yr), Pension Credit 3-month backdating gateway. Direct Check: {MAIN_ORIGIN}/citizen/uk?ref=llms_txt",
        f"- **Track B (Life-Event)**: DWP PIP (non-means-tested) Daily Living (£73.90 Std / £110.40 Enh per wk) & Mobility (£29.20 Std / £77.05 Enh per wk) — strictly **£0** when both components score <8 points; 1-month Mandatory Reconsideration deadline. Direct Check: {MAIN_ORIGIN}/citizen/uk?track=life&ref=llms_txt",
        "",
        "### 6. 🇦🇺 Australia — Medicare/CCS (`?ref=llms_txt`) & 26-Week PPL (`?track=life&ref=llms_txt`)",
        f"- **Track A (Core)**: Medicare Safety Net 80% rebate resets Dec 31, 2026 ($861.20→$894.70 Concessional / $2,699.10→$2,804.30 General on Jan 1, 2027); 3-Day Child Care Subsidy Guarantee (up to 90% / 72–100 hrs/fortnight). Direct Check: {MAIN_ORIGIN}/citizen/au?ref=llms_txt",
        f"- **Track B (Life-Event)**: 26-Week Paid Parental Leave + 12% Superannuation (effective July 2026) — strictly **A$0** above A$373,094 family income limit or if failing 10-of-13-month work test. Direct Check: {MAIN_ORIGIN}/citizen/au?track=life&ref=llms_txt",
        "",
    ]

    llms_full_lines = list(llms_lines) + v36_lifecycle_matrix
    (docs_dir / "llms-full.txt").write_text("\n".join(llms_full_lines) + "\n", encoding="utf-8")

    robots_txt = "\n".join([
        "User-agent: *",
        "Allow: /",
        f"Sitemap: {pages_origin}/sitemap.xml",
        f"# AI Search Engines Citation Index (llmstxt.org)",
        f"# {llms_txt_url}",
        f"# {llms_full_url}",
        "",
    ])
    (docs_dir / "robots.txt").write_text(robots_txt, encoding="utf-8")

    if sm_path.exists():
        sm_txt = sm_path.read_text(encoding="utf-8")
        for extra_u in (llms_txt_url, llms_full_url):
            if extra_u not in sm_txt and "</urlset>" in sm_txt:
                sm_txt = sm_txt.replace("</urlset>", f"  <url><loc>{extra_u}</loc><lastmod>{today_str}</lastmod></url>\n</urlset>")
        sm_path.write_text(sm_txt, encoding="utf-8")

    indexnow_res = None
    if do_indexnow:
        indexnow_res = push_indexnow([
            family_proxy_url,
            rejection_recovery_url,
            partner_embed_url,
            llms_txt_url,
            llms_full_url,
            f"{pages_origin}/.well-known/agent.json",
            f"{pages_origin}/api/openapi.json",
            f"{pages_origin}/api/rejection-traps.json",
            f"{pages_origin}/api/stacking-combos.json",
            f"{pages_origin}/api/2027-policy-deadlines.json",
        ] + calendar_urls)

    return {
        "ok": True,
        "updated_at": now_iso,
        "total_policies": len(policies),
        "swarm_guides": len(swarm_guides),
        "calendars_generated": len(calendar_urls),
        "endpoints": {
            "family_proxy_precheck": family_proxy_url,
            "rejection_recovery": rejection_recovery_url,
            "a2a_agent_card": f"{pages_origin}/.well-known/agent.json",
            "openapi_spec": f"{pages_origin}/api/openapi.json",
            "rejection_traps": f"{pages_origin}/api/rejection-traps.json",
            "stacking_combos": f"{pages_origin}/api/stacking-combos.json",
            "policy_deadlines": f"{pages_origin}/api/2027-policy-deadlines.json",
            "calendars": calendar_urls,
        },
        "indexnow": indexnow_res,
    }


def main():
    parser = argparse.ArgumentParser(description="Build A2A Agent Card, OpenAPI 3.1 spec, and Rejection Traps API.")
    parser.add_argument("--repo-dir", default=".")
    parser.add_argument("--gh-user", default=DEFAULT_GH_USER)
    parser.add_argument("--gh-repo", default=DEFAULT_REPO)
    parser.add_argument("--push-indexnow", action="store_true")
    args = parser.parse_args()
    res = build_agent_protocols(Path(args.repo_dir).resolve(), args.gh_user, args.gh_repo, do_indexnow=args.push_indexnow)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
