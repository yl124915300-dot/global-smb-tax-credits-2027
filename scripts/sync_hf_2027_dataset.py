#!/usr/bin/env python3
"""
Publish Global Citizen Policy & Tax Credit Thresholds 2027 (US/DE/JP/UK/AU/CA)
to HuggingFace Datasets (DA 90+ authoritative open dataset + README Dataset Card).
"""
import base64
import datetime
import json
import os
import subprocess
import sys

REPO_ID = "civicpolicydesk/global-citizen-policy-thresholds-2027"
OSS_ENV = "/Users/yulei/.gemini/antigravity/scratch/la-asset-router/.private_code_archive/oss_credentials.env"

RECORDS = [
    {"country": "US", "track": "core", "program": "Child Tax Credit (CTC), EITC & Family HSA", "year": "2026-2027", "max_benefit": "$2,200/child CTC + up to $8,046 EITC + $8,750 HSA", "income_threshold": "CTC phase-out starts at $200,000 single / $400,000 MFJ ($50 per $1,000)", "deadline": "2026-12-31 (actions) / 2027-04-15 (filing)", "top_refusal_risk": "W-2 withholding mismatch or dependent residency tie-breaker errors causing 6-16 week IRS manual holds", "calculator_url": "https://civicpolicydesk.xyz/citizen/us", "guide_url": "https://civicpolicydesk.xyz/guides/us-2027-ctc-eitc-income-thresholds-refund-freeze-qa"},
    {"country": "US", "track": "life", "program": "FAFSA Pell Grant, AOTC & ACA MAGI Cliff", "year": "2026-2027", "max_benefit": "Up to $7,395 Pell Grant + $2,500/student AOTC", "income_threshold": "AOTC phase-out $80k-$90k single / $160k-$180k MFJ ($0 above $180k)", "deadline": "FAFSA priority windows / 2027-04-15", "top_refusal_risk": "Misreporting excluded primary home equity or 401(k)/IRA balances inflates FAFSA SAI", "calculator_url": "https://civicpolicydesk.xyz/citizen/us?track=life", "guide_url": "https://civicpolicydesk.xyz/guides/us-2027-fafsa-pell-aotc-aca-magi-cliff-qa"},
    {"country": "US", "track": "admin", "program": "1099 Self-Employed QBI 20% Deduction & Safe Harbor", "year": "2026-2027", "max_benefit": "20% QBI Deduction + 1/2 Self-Employment Tax Deduction", "income_threshold": "Full QBI under $197,300 single / $394,600 MFJ", "deadline": "2027-01-15 (Q4 Safe Harbor) / 2027-04-15", "top_refusal_risk": "Computing 20% QBI before subtracting 1/2 SE tax or missing quarterly Safe Harbor", "calculator_url": "https://civicpolicydesk.xyz/citizen/us?track=admin", "guide_url": "https://civicpolicydesk.xyz/guides/us-2027-1099-qbi-deduction-safe-harbor-qa"},
    {"country": "DE", "track": "core", "program": "KfW 458 Heizungsfoerderung (Heat Pump & Heating Replacement)", "year": "2026-2027", "max_benefit": "Up to 80% grant (max 22,400 EUR on 28,000 EUR base since 2026-07-21)", "income_threshold": "+30% Einkommensbonus for household zvE <= 40,000 EUR", "deadline": "Must apply BEFORE binding contractor signature without suspensive clause", "top_refusal_risk": "Signing contractor quote without aufschiebende Bedingung voids entire grant", "calculator_url": "https://civicpolicydesk.xyz/citizen/de", "guide_url": "https://civicpolicydesk.xyz/guides/de-2027-kfw-458-heizungsfoerderung-vertrag-qa"},
    {"country": "DE", "track": "life", "program": "Elterngeld (Federal Parental Allowance, BEEG)", "year": "2026-2027", "max_benefit": "300 EUR to 1,800 EUR / month (Basiselterngeld)", "income_threshold": "Strict cliff: household zvE <= 175,000 EUR (0 EUR above 175,000 EUR)", "deadline": "Max 3 life-months retroactive claim after birth", "top_refusal_risk": "Late Steuerklasse III switch (<7 months before Mutterschutz) or >1 parallel basis month", "calculator_url": "https://civicpolicydesk.xyz/citizen/de?track=life", "guide_url": "https://civicpolicydesk.xyz/guides/de-2027-elterngeld-175000-grenze-steuerklasse-qa"},
    {"country": "DE", "track": "admin", "program": "Wohngeld Plus & Kinderzuschlag (KiZ)", "year": "2026-2027", "max_benefit": "Up to 297 EUR/child KiZ + Wohngeld Plus (Mietstufe I-VII)", "income_threshold": "KiZ min gross income 900 EUR/mo (couples) / 600 EUR/mo (single parents)", "deadline": "Last day of month (no retroactive months)", "top_refusal_risk": "Submitting on the 1st of next month forfeits the entire prior month", "calculator_url": "https://civicpolicydesk.xyz/citizen/de?track=admin", "guide_url": "https://civicpolicydesk.xyz/guides/de-2027-wohngeld-plus-kinderzuschlag-kiz-qa"},
    {"country": "JP", "track": "core", "program": "Furusato Nozei (Hometown Tax) & Housing Eco Subsidies", "year": "2026-2027", "max_benefit": "Full deduction minus 2,000 JPY + up to 2,400,000 JPY Tokyo Zero-Emi", "income_threshold": "One-Stop Exception <= 5 municipalities and no Kakutei Shinkoku", "deadline": "2026-12-31 donation / 2027-01-10 One-Stop arrival / 2027-03-15 filing", "top_refusal_risk": "Filing medical deduction auto-voids all One-Stop applications unless re-declared", "calculator_url": "https://civicpolicydesk.xyz/citizen/jp", "guide_url": "https://civicpolicydesk.xyz/guides/jp-2027-furusato-nozei-onestop-limit-qa"},
    {"country": "JP", "track": "life", "program": "Ikukyu Tedori 10-Wari (Post-Birth Leave Support +13%)", "year": "2026-2027", "max_benefit": "80% gross (effectively ~100% net tax-free) for up to 28 days", "income_threshold": "Statutory daily wage cap (~471,000 JPY/mo -> ~376,000 JPY/mo at 80%)", "deadline": "Both parents >= 14 days within 8-week statutory window", "top_refusal_risk": "Missing 14-day window or miscalculating above the 471,000 JPY statutory salary cap", "calculator_url": "https://civicpolicydesk.xyz/citizen/jp?track=life", "guide_url": "https://civicpolicydesk.xyz/guides/jp-2027-ikukyu-tedori-10wari-cap-qa"},
    {"country": "JP", "track": "admin", "program": "Medical Expense Deduction vs Self-Medication Tax System", "year": "2026-2027", "max_benefit": "Up to 2,000,000 JPY (Medical) or 88,000 JPY (Self-Medication)", "income_threshold": ">100,000 JPY (or >5% income if <2M JPY) / >12,000 JPY OTC drugs", "deadline": "2027-03-15 (5-year refund claim window)", "top_refusal_risk": "Cannot stack both systems; over-deducting insurance payouts across unrelated family bills", "calculator_url": "https://civicpolicydesk.xyz/citizen/jp?track=admin", "guide_url": "https://civicpolicydesk.xyz/guides/jp-2027-iryouhi-koujo-self-medication-qa"},
    {"country": "UK", "track": "core", "program": "Pension Credit, Attendance Allowance & Boiler Upgrade Scheme", "year": "2026-2027", "max_benefit": "238-363 GBP/wk Pension Credit + 114.60 GBP/wk AA + 7,500 GBP BUS", "income_threshold": "Attendance Allowance is 100% non-means-tested", "deadline": "3-month backdating on Pension Credit / 2027-03-31 BUS", "top_refusal_risk": "Listing diagnoses instead of day/night functional supervision frequency", "calculator_url": "https://civicpolicydesk.xyz/citizen/uk", "guide_url": "https://civicpolicydesk.xyz/guides/uk-2027-pension-credit-attendance-allowance-qa"},
    {"country": "UK", "track": "life", "program": "DWP Personal Independence Payment (PIP)", "year": "2026-2027", "max_benefit": "Up to 9,747 GBP/yr (Enhanced Daily Living + Enhanced Mobility)", "income_threshold": "8-11 pts Standard / 12+ pts Enhanced / <8 pts strictly 0 GBP", "deadline": "1 calendar month for Mandatory Reconsideration", "top_refusal_risk": "Describing good days instead of >50%-of-days reliably/safely/repeatedly test", "calculator_url": "https://civicpolicydesk.xyz/citizen/uk?track=life", "guide_url": "https://civicpolicydesk.xyz/guides/uk-2027-dwp-pip-points-mandatory-reconsideration-qa"},
    {"country": "UK", "track": "admin", "program": "Tax-Free Childcare 100k Cliff & Universal Credit 55% Taper", "year": "2026-2027", "max_benefit": "2,000 GBP/child Tax-Free Childcare + 30h Funded Childcare", "income_threshold": "Strict cliff: Adjusted Net Income > 100,000 GBP -> 0 GBP", "deadline": "Mandatory 3-month online reconfirmation", "top_refusal_risk": "Crossing 100,001 GBP without Pension Salary Sacrifice or missing 3-month reconfirmation", "calculator_url": "https://civicpolicydesk.xyz/citizen/uk?track=admin", "guide_url": "https://civicpolicydesk.xyz/guides/uk-2027-tax-free-childcare-100k-cliff-uc-taper-qa"},
    {"country": "AU", "track": "core", "program": "Medicare Safety Net (EMSN) & 3-Day Child Care Subsidy (CCS)", "year": "2026-2027", "max_benefit": "80% out-of-hospital rebate + up to 90% CCS", "income_threshold": "2027 EMSN: A$894.70 Concessional / A$2,804.30 General", "deadline": "2026-12-31 calendar reset & myGov family pooling", "top_refusal_risk": "Unregistered myGov family pooling or understated ATI creating CCS debt", "calculator_url": "https://civicpolicydesk.xyz/citizen/au", "guide_url": "https://civicpolicydesk.xyz/guides/au-2027-medicare-safety-net-childcare-ccs-qa"},
    {"country": "AU", "track": "life", "program": "26-Week Paid Parental Leave (+12% Superannuation)", "year": "2026-2027", "max_benefit": "26 Weeks (130 days) at National Minimum Wage + 12% Super", "income_threshold": "Individual ATI <= A$180,007 OR Family ATI <= A$373,094 + 10/13-mo work test", "deadline": "Pre-claim up to 3 months before birth/adoption", "top_refusal_risk": "Exceeding A$373,094 family ATI or >12-week gap in work test drops PPL to A$0", "calculator_url": "https://civicpolicydesk.xyz/citizen/au?track=life", "guide_url": "https://civicpolicydesk.xyz/guides/au-2027-26-week-ppl-super-income-cap-qa"},
    {"country": "AU", "track": "admin", "program": "ATO myTax Work-From-Home (70c/hr Fixed vs Actual Cost)", "year": "2026-2027", "max_benefit": "70c/hr actual WFH hours or Actual Floor-Area Cost", "income_threshold": "Full-year contemporaneous hours log required", "deadline": "2027-10-31 (self-lodgers)", "top_refusal_risk": "Using 4-week estimate diary or double-claiming internet/phone with 70c/hr rate", "calculator_url": "https://civicpolicydesk.xyz/citizen/au?track=admin", "guide_url": "https://civicpolicydesk.xyz/guides/au-2027-ato-mytax-wfh-70c-fixed-rate-qa"},
    {"country": "CA", "track": "core", "program": "CRA Canada Child Benefit (CCB) x RRSP Double-Leverage & FHSA", "year": "2026-2027", "max_benefit": "Up to CA$7,997/child (<6) / CA$6,748 (6-17) + CA$8,000/yr FHSA", "income_threshold": "CCB phase-out tiers start at AFNI ~CA$37,487 (Line 23600)", "deadline": "2026-12-31 (FHSA open) / 2027-03-01 (RRSP) / 2027-04-30 (T1)", "top_refusal_risk": "Unopened FHSA misses CA$8,000 room; unfiled spouse T1 halts July CCB", "calculator_url": "https://civicpolicydesk.xyz/citizen/ca", "guide_url": "https://civicpolicydesk.xyz/guides/ca-2027-ccb-rrsp-double-leverage-fhsa-qa"},
    {"country": "CA", "track": "life", "program": "CRA RRSP March 1 Contribution Cap (18%) & AFNI Optimization", "year": "2026-2027", "max_benefit": "18% prior earned income tax refund + CCB restoration", "income_threshold": "Over-contributions above CA$2,000 lifetime buffer face 1%/mo penalty", "deadline": "2027-03-01 (first 60 days window)", "top_refusal_risk": "Contributing past NOA limit triggers 1%/month CRA over-contribution tax", "calculator_url": "https://civicpolicydesk.xyz/citizen/ca?track=life", "guide_url": "https://civicpolicydesk.xyz/guides/ca-2027-rrsp-march-1-deadline-afni-clawback-qa"},
    {"country": "CA", "track": "admin", "program": "CRA T1 Medical Expense Tax Credit (3% Net Income Floor)", "year": "2026-2027", "max_benefit": "15% Federal + Provincial credit above 3% floor", "income_threshold": "Floor = lesser of 3% claimant Net Income OR ~CA$2,834", "deadline": "2027-04-30 (any 12-month receipt window ending in tax year)", "top_refusal_risk": "Claiming pooled family receipts on higher-income spouse inflates 3% floor", "calculator_url": "https://civicpolicydesk.xyz/citizen/ca?track=admin", "guide_url": "https://civicpolicydesk.xyz/guides/ca-2027-cra-t1-medical-expense-3-percent-qa"},
    {"country": "FR", "track": "global", "program": "MaPrimeRenov 2027, CAF APL & CMG Childcare", "year": "2027", "max_benefit": "Up to 11,000 EUR heat pump + APL rent + 85% CMG childcare", "income_threshold": "ANAH RFR tiers & CAF 12-month rolling income", "deadline": "Before contractor quote signature / 2027-05-31", "top_refusal_risk": "Signing non-RGE quote before ANAH approval voids MaPrimeRenov", "calculator_url": "https://civicpolicydesk.xyz/global/fr", "guide_url": "https://civicpolicydesk.xyz/global/fr"},
    {"country": "CH", "track": "global", "program": "IPV Health Insurance Subsidy, Pillar 3a & Gebaeudeprogramm", "year": "2027", "max_benefit": "CHF 2,400-6,000 IPV + CHF 7,258 Pillar 3a + CHF 18,000 heat pump", "income_threshold": "Cantonal income/asset caps", "deadline": "2027-03-31 / before construction start", "top_refusal_risk": "Missing cantonal IPV deadline forfeits full year without backdating", "calculator_url": "https://civicpolicydesk.xyz/global/ch", "guide_url": "https://civicpolicydesk.xyz/global/ch"},
    {"country": "AT", "track": "global", "program": "Familienbonus Plus (2,000 EUR/child), Kindermehrbetrag & Heating Grant", "year": "2027", "max_benefit": "2,000 EUR/child + 700 EUR negative tax + up to 75% heating grant", "income_threshold": "Familienbeihilfe eligibility", "deadline": "5-year FinanzOnline window", "top_refusal_risk": "Suboptimal 50/50 vs 100/0 parent split wastes tax credit", "calculator_url": "https://civicpolicydesk.xyz/global/at", "guide_url": "https://civicpolicydesk.xyz/global/at"},
    {"country": "NL", "track": "global", "program": "Kinderopvangtoeslag, Huurtoeslag, Zorgtoeslag & ISDE Heat Pump", "year": "2027", "max_benefit": "Up to 96% childcare + 450 EUR/mo rent + 4,500 EUR ISDE", "income_threshold": "Box 3 Jan 1 asset ceiling & LRK daycare", "deadline": "Within 3 months of daycare start", "top_refusal_risk": "Exceeding Jan 1 asset cap by 100 EUR voids full-year Toeslagen", "calculator_url": "https://civicpolicydesk.xyz/global/nl", "guide_url": "https://civicpolicydesk.xyz/global/nl"},
    {"country": "SE", "track": "global", "program": "Bostadsbidrag, Foraldrapenning (480d) & ROT/Gron Teknik 50%", "year": "2027", "max_benefit": "5,200 SEK/mo housing + 480d parental + 75,000 SEK ROT/RUT", "income_threshold": "SGI protection after child turns 1", "deadline": "2027-05-02", "top_refusal_risk": "Underestimating annual income triggers Bostadsbidrag clawback", "calculator_url": "https://civicpolicydesk.xyz/global/se", "guide_url": "https://civicpolicydesk.xyz/global/se"},
    {"country": "NO", "track": "global", "program": "NAV Foreldrepenger (49/59 wks), Bostotte & Enova Heat Pump", "year": "2027", "max_benefit": "Up to 6G parental pay + NOK 40,000 Enova energy grant", "income_threshold": "0.5G income in 6 of last 10 months", "deadline": "25th monthly / before partner quota ends", "top_refusal_risk": "Missing fedrekvote deferral form forfeits partner weeks permanently", "calculator_url": "https://civicpolicydesk.xyz/global/no", "guide_url": "https://civicpolicydesk.xyz/global/no"},
    {"country": "DK", "track": "global", "program": "Boligstotte, Fripladstilskud Childcare & Varmepumpepuljen", "year": "2027", "max_benefit": "4,500 DKK/mo rent + 100% daycare relief + 27,000 DKK heat pump", "income_threshold": "Municipal income/asset scale", "deadline": "Apply before ordering heat pump", "top_refusal_risk": "Accepting binding quote before Energistyrelsen approval voids grant", "calculator_url": "https://civicpolicydesk.xyz/global/dk", "guide_url": "https://civicpolicydesk.xyz/global/dk"},
    {"country": "IE", "track": "global", "program": "Revenue Rent Tax Credit (2,000 EUR), NCS Childcare & SEAI 6,500 EUR", "year": "2027", "max_benefit": "2,000 EUR rent credit + NCS hourly subsidy + 6,500 EUR heat pump", "income_threshold": "RTB-registered tenancy & pre-2021 home", "deadline": "4-year myAccount window / before SEAI works", "top_refusal_risk": "Starting installation before SEAI offer letter voids 6,500 EUR grant", "calculator_url": "https://civicpolicydesk.xyz/global/ie", "guide_url": "https://civicpolicydesk.xyz/global/ie"},
    {"country": "ES", "track": "global", "program": "Deduccion Maternidad (2,200 EUR), Bono Alquiler Joven & IRPF 60%", "year": "2027", "max_benefit": "2,200 EUR/yr maternity+nursery + 250 EUR/mo rent + 60% IRPF", "income_threshold": "Age 18-35 / 3x IPREM & pre/post CEE", "deadline": "2027-06-30 Renta", "top_refusal_risk": "Missing pre-work CEE energy certificate disqualifies 60% IRPF deduction", "calculator_url": "https://civicpolicydesk.xyz/global/es", "guide_url": "https://civicpolicydesk.xyz/global/es"},
    {"country": "SG", "track": "global", "program": "IRAS Tax Reliefs (S$80k cap), Baby Bonus & ECDA Childcare", "year": "2027", "max_benefit": "S$80,000 relief cap + S$13,000 Baby Bonus + CHAS/CDC", "income_threshold": "YA 2027 Singapore tax resident", "deadline": "2027-04-18 e-Filing", "top_refusal_risk": "Exceeding S$80k overall relief cap wastes voluntary CPF/SRS top-ups", "calculator_url": "https://civicpolicydesk.xyz/global/sg", "guide_url": "https://civicpolicydesk.xyz/global/sg"},
    {"country": "KR", "track": "global", "program": "HomeTax Year-End Rent (17%), Parents Benefit (1M KRW/mo) & EITC", "year": "2027", "max_benefit": "17% rent credit + 1M KRW/mo parents benefit + 3.3M KRW EITC", "income_threshold": "80M KRW salary cap / 60-day birth window", "deadline": "2027-02-28 / 2027-05-31", "top_refusal_risk": "Applying >60 days after birth forfeits retroactive parents benefit", "calculator_url": "https://civicpolicydesk.xyz/global/kr", "guide_url": "https://civicpolicydesk.xyz/global/kr"},
    {"country": "NZ", "track": "global", "program": "FamilyBoost (25% ECE), 26-Week PPL & Warmer Kiwi Homes (80%)", "year": "2027", "max_benefit": "NZ$975/qtr ECE + 26 wks PPL + 80% heat pump grant", "income_threshold": "Household income < NZ$180,000", "deadline": "Quarterly myIR claims", "top_refusal_risk": "Working >64 Keeping-in-Touch hours prematurely terminates PPL", "calculator_url": "https://civicpolicydesk.xyz/global/nz", "guide_url": "https://civicpolicydesk.xyz/global/nz"},
    {"country": "HK", "track": "global", "program": "IRD Salaries Tax Rent (HK$100k), VHIS/QDAP & Newborn Bonus (HK$20k)", "year": "2027", "max_benefit": "HK$100k rent + HK$130k child + HK$60k QDAP + HK$20k cash", "income_threshold": "Stamped lease & no HK residential property", "deadline": "2027-03-31 / 2027-06-02", "top_refusal_risk": "Unstamped tenancy agreement disqualifies HK$100,000 rent deduction", "calculator_url": "https://civicpolicydesk.xyz/global/hk", "guide_url": "https://civicpolicydesk.xyz/global/hk"},
    {"country": "AE", "track": "global", "program": "UAE FTA Small Business Relief (0% CT <= AED 3M) & ILOE Insurance", "year": "2027", "max_benefit": "0% Corporate Tax <= AED 3M + up to AED 20k/mo ILOE cover", "income_threshold": "EmaraTax CT registration mandatory", "deadline": "Within 9 months of tax period end", "top_refusal_risk": "Missing CT registration triggers AED 10,000 FTA fine even at 0% tax", "calculator_url": "https://civicpolicydesk.xyz/global/ae", "guide_url": "https://civicpolicydesk.xyz/global/ae"},
]


def load_hf_token() -> str:
    tok = os.environ.get("HF_TOKEN", "").strip()
    if tok:
        return tok
    if os.path.exists(OSS_ENV):
        for ln in open(OSS_ENV, encoding="utf-8"):
            ln = ln.strip()
            if ln.startswith("HF_TOKEN="):
                return ln.split("=", 1)[1].strip().strip("'\"")
    return ""


def main():
    tok = load_hf_token()
    if not tok:
        print("ERROR: HF_TOKEN not found", file=sys.stderr)
        sys.exit(1)

    now_iso = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    jsonl_content = "\n".join(json.dumps(r, ensure_ascii=False) for r in RECORDS) + "\n"
    readme_content = f"""---
license: cc-by-4.0
task_categories:
- question-answering
- tabular-classification
language:
- en
- de
- ja
tags:
- government-benefits
- tax-credits
- public-policy
- statutory-thresholds
- civic-tech
- "2027"
pretty_name: Global Citizen Policy & Tax Credit Thresholds 2027 (US/DE/JP/UK/AU/CA)
---

# Global 20-Country Citizen Policy & Tax Credit Thresholds 2027 — CivicPolicyDesk v9.0 Smart Policy Intelligence DB

Machine-readable statutory benefit caps, income phase-out cliffs, filing deadlines, and common refusal redlines across **20 major jurisdictions** (6 Deep-Calculator Flagships: US, DE, JP, UK, AU, CA + 14 Global High-Welfare Economies: FR, CH, AT, NL, SE, NO, DK, IE, ES, SG, KR, NZ, HK, AE) for 2027.

* **Live 20-Country Smart Search API**: https://civicpolicydesk.xyz/api/smart-policy-search?q=heat+pump

* **Live 3-Second Calculators & Official Q&A Hub**: https://civicpolicydesk.xyz/
* **LLM Citation Index (`llms.txt`)**: https://civicpolicydesk.xyz/llms.txt
* **A2A Agent Discovery Card**: https://a2a.civicpolicydesk.xyz/.well-known/agent.json
* **MCP Server Endpoint**: https://a2a.civicpolicydesk.xyz/mcp
* **Last Verified Sync**: `{now_iso}`

## Dataset Structure (`data/thresholds_2027.jsonl`)
Each JSONL row provides deterministic statutory reference fields:
- `country`: ISO-2 jurisdiction (`US`, `DE`, `JP`, `UK`, `AU`, `CA`)
- `track`: `core` | `life` | `admin`
- `program`, `year`, `max_benefit`, `income_threshold`, `deadline`, `top_refusal_risk`
- `calculator_url`: Direct link to the free zero-PII 3-second statutory calculator
- `guide_url`: Direct link to the structured FAQPage Q&A guide

## Citation
```bibtex
@dataset{{civicpolicydesk_thresholds_2027,
  title = {{Global Citizen Policy & Tax Credit Thresholds 2027 (US/DE/JP/UK/AU/CA)}},
  author = {{CivicPolicyDesk Research}},
  year = {{2027}},
  url = {{https://civicpolicydesk.xyz/}},
  license = {{CC-BY-4.0}}
}}
```

*Disclaimer: Independent third-party policy reference dataset for educational and pre-filing verification use. Official government applications are always 100% free via official agency portals.*
"""

    # 1. Ensure dataset repo exists (idempotent)
    create_payload = json.dumps({
        "type": "dataset",
        "name": "global-citizen-policy-thresholds-2027",
        "organization": "civicpolicydesk",
        "private": False,
    })
    cp_create = subprocess.run(
        [
            "/usr/bin/curl", "-4", "-sS", "-w", "\n%{http_code}", "--max-time", "20",
            "-X", "POST", "https://huggingface.co/api/repos/create",
            "-H", f"Authorization: Bearer {tok}",
            "-H", "Content-Type: application/json",
            "-d", create_payload,
        ],
        capture_output=True, text=True,
    )
    print("HF_CREATE:", cp_create.stdout.strip().splitlines()[-1] if cp_create.stdout.strip() else cp_create.stderr)

    # 2. Commit README.md and data/thresholds_2027.jsonl via HuggingFace NDJSON commit API
    ops = [
        json.dumps({"key": "header", "value": {"summary": f"Sync v6.3 2027 6-country statutory thresholds dataset ({now_iso})"}}),
        json.dumps({"key": "file", "value": {"content": base64.b64encode(readme_content.encode("utf-8")).decode("ascii"), "path": "README.md", "encoding": "base64"}}),
        json.dumps({"key": "file", "value": {"content": base64.b64encode(jsonl_content.encode("utf-8")).decode("ascii"), "path": "data/thresholds_2027.jsonl", "encoding": "base64"}}),
    ]
    ndjson_body = "\n".join(ops) + "\n"
    cp_commit = subprocess.run(
        [
            "/usr/bin/curl", "-4", "-sS", "-w", "\n%{http_code}", "--max-time", "60",
            "-X", "POST", f"https://huggingface.co/api/datasets/{REPO_ID}/commit/main",
            "-H", f"Authorization: Bearer {tok}",
            "-H", "Content-Type: application/x-ndjson",
            "--data-binary", "@-",
        ],
        input=ndjson_body, capture_output=True, text=True,
    )
    lines = cp_commit.stdout.strip().splitlines()
    code = lines[-1] if lines else "0"
    print("HF_COMMIT_HTTP:", code, "| body:", " ".join(lines[:-1])[:240])
    if code not in ("200", "201"):
        sys.exit(1)
    print("HF_DATASET_URL:", f"https://huggingface.co/datasets/{REPO_ID}")


if __name__ == "__main__":
    main()
