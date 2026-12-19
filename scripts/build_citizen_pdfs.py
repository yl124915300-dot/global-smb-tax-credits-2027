#!/usr/bin/env python3
"""
Channel A: Zero-Dependency Pure-Python Searchable 1-Page Citizen Checklist PDF Generator (PDF SEO)
- Generates valid PDF 1.4 files under docs/pdfs/*.pdf with searchable text + clickable /URI link annotations.
- Every PDF provides 3 concrete free self-check steps + #1 rejection trap + clickable link to
  https://civicpolicydesk.xyz/citizen/{cc}?ref=pdf_seo_organic
- Registers all .pdf URLs into docs/sitemap.xml and pushes to Bing IndexNow.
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

PDF_SPECS = [
    {
        "filename": "2026-irs-cp05-code-570-971-checklist.pdf",
        "cc": "us",
        "title": "2026 IRS Notice CP05 & Transcript Code 570-971 Freeze Checklist",
        "subtitle": "IRS Notice CP05 / Code 570-971 & Schedule 8812 60-Second Self-Rescue Sheet (Free Preview)",
        "meta": "Agency: IRS | Window: 60-120 Day CP05 Review | Cutoff: Dec 31, 2026 (Placed-in-Service)",
        "steps": [
            "Step 1: Pull your IRS Account Transcript and confirm if Code 570 (Hold) is paired with Code 971 (CP05).",
            "Step 2: Audit Schedule 8812, Schedule EIC, and Form 8862 recertification status against your IRS Wage & Income Transcript.",
            "Step 3: Reconcile W-2/1099 federal withholding against Wage Transcript - NEVER file a duplicate Form 1040.",
        ],
        "trap": "TOP FREEZE TRAP: Missing 4-char QM PIN or filing a duplicate 1040 adds 16+ weeks of extra IRS delay.",
        "cta_label": "CLICK HERE: Open Free 3-Second US Tax Credit Calculator & Full Printable PDF Kit",
    },
    {
        "filename": "2026-us-child-tax-credit-2200-worksheet.pdf",
        "cc": "us",
        "title": "2026 US Child Tax Credit ($2,200/Child) Income Limit Worksheet",
        "subtitle": "IRS Schedule 8812 MAGI Phase-Out & Credit Ordering Pre-Check (2026 Tax Year)",
        "meta": "Agency: IRS | Cap: Up to $2,200/child under 17 | Phase-Out: $200k Single / $400k MFJ",
        "steps": [
            "Step 1: Verify each child is under age 17 on Dec 31, 2026, lived with you >6 months, and holds a valid SSN.",
            "Step 2: Check 2026 MAGI ($200,000 Single / $400,000 MFJ) and $2,500+ earned income for refundable ACTC.",
            "Step 3: Order non-refundable credits (Form 2441 & Form 8880) properly before Schedule 8812 Worksheet B.",
        ],
        "trap": "TOP TRAP: Wrong non-refundable credit ordering on Worksheet B permanently forfeits unused 2026 credit.",
        "cta_label": "CLICK HERE: Calculate Your Exact 2026 US Family Tax Credits Free in 3 Seconds",
    },
    {
        "filename": "2026-us-form-5695-heat-pump-qm-pin-checklist.pdf",
        "cc": "us",
        "title": "2026 IRS EITC (Schedule EIC) & HSA (Form 8889) Family Tax Credit Checklist",
        "subtitle": "Placed-in-Service Dec 31 Cutoff & 4-Char Manufacturer QM PIN Audit Sheet",
        "meta": "Agency: IRS | Cap: Up to $2,000 Heat Pump / 30% Solar | Hard Cutoff: Dec 31, 2026",
        "steps": [
            "Step 1: Confirm physical installation ('Placed in Service') is completed on or before December 31, 2026.",
            "Step 2: Obtain the 4-character IRS Qualified Manufacturer (QM) PIN from your HVAC/solar contractor invoice.",
            "Step 3: Subtract utility point-of-sale rebates from gross invoice cost before computing the 30% credit.",
        ],
        "trap": "TOP TRAP: Omitting Form 8862 after a prior EITC/CTC disallowance or mismatching W-2 boxes triggers an automatic 6-16 week CP05 / Code 570 freeze.",
        "cta_label": "CLICK HERE: Verify 2026 US Family Tax Credit Eligibility & Unlock Full Audit-Proof Checklist",
    },
    {
        "filename": "2026-uk-attendance-allowance-aa1a-phrases-sheet.pdf",
        "cc": "uk",
        "title": "2026 UK Attendance Allowance Form AA1A Safe Phrases Sheet",
        "subtitle": "DWP Section 12 Day & Night Care Frequency Wording Guide (Up to GBP 114.60/wk)",
        "meta": "Agency: DWP / GOV.UK | Cap: GBP 76.70 - 114.60/wk (Tax-Free, Not Means-Tested)",
        "steps": [
            "Step 1: Never list medical diagnoses alone - state concrete day/night help frequency and supervision risks.",
            "Step 2: Keep a 7-day Care Diary noting exact duration (e.g. '3x daily for 25 mins, 2x nightly for 20 mins').",
            "Step 3: If refused, submit Form CRMR1 Mandatory Reconsideration strictly within 1 calendar month of letter.",
        ],
        "trap": "TOP REFUSAL TRAP: Over 40% of AA1A claims fail because families describe diagnoses instead of care needs.",
        "cta_label": "CLICK HERE: Run Free 3-Second UK DWP Eligibility Check & AA1A Wording Pack",
    },
    {
        "filename": "2026-uk-pension-credit-3month-backdating-sheet.pdf",
        "cc": "uk",
        "title": "2026 UK Pension Credit 3-Month Backdating & Winter Fuel Domino Sheet",
        "subtitle": "DWP Form PC1 Checklist: How GBP 1/wk Unlocks GBP 3,800+/yr Passported Support",
        "meta": "Agency: DWP | Cap: GBP 238-363/wk + GBP 300 Winter Fuel + 100% Council Tax Relief",
        "steps": [
            "Step 1: Verify State Pension age status - your main home and first GBP 10,000 of savings are ignored.",
            "Step 2: Explicitly write a 3-month backdating request on Form PC1 to cover the prior 3 qualifying months.",
            "Step 3: Tick passported linkage for GBP 300 Winter Fuel, Council Tax Reduction, and Free TV Licence (75+).",
        ],
        "trap": "TOP TRAP: Leaving the 3-month backdating box blank forfeits both prior payments and Winter Fuel linkage.",
        "cta_label": "CLICK HERE: Run Free 3-Second UK Pension Credit & Winter Fuel Estimator",
    },
    {
        "filename": "2026-au-3day-ccs-activity-hours-checklist.pdf",
        "cc": "au",
        "title": "2026 AU 3-Day Child Care Subsidy Guarantee & Activity Hours Checklist",
        "subtitle": "Services Australia CCS Maximiser + myGov Medicare Safety Net Family Linking",
        "meta": "Agency: Services Australia / ATO | Cap: 72-100 Subsidised Hours/Fortnight (Up to 90%)",
        "steps": [
            "Step 1: Add commute travel time, accredited study, and unpaid family business work to paid work hours.",
            "Step 2: Update your 2026-2027 combined family Adjusted Taxable Income (ATI) estimate inside myGov.",
            "Step 3: Register as a 'Medicare Safety Net Family' in myGov to pool out-of-pocket medical costs.",
        ],
        "trap": "TOP TRAP: Omitting commute/study hours costs AU families A$1,200-A$3,800/year in lost CCS hours.",
        "cta_label": "CLICK HERE: Run Free 3-Second AU Child Care & Rebate Calculator",
    },
    {
        "filename": "2026-de-kfw-458-bza-id-contract-checklist.pdf",
        "cc": "de",
        "title": "2026 DE KfW 458 Heizungsfoerderung (70% / 22.400 EUR) BzA-ID Checklist",
        "subtitle": "Aufschiebende Bedingung & 30% Einkommensbonus Pflicht-Reihenfolge (Frist 31.12.2026)",
        "meta": "Behoerde: KfW / BMF | Zuschuss: Bis 80 % (max. 22.400 EUR) | Frist: 31.12.2026",
        "steps": [
            "Step 1: Zuerst BzA-ID durch zertifizierten Energieeffizienz-Experten (EEE) erstellen lassen.",
            "Step 2: Handwerkervertrag NUR mit schriftlicher aufschiebender Bedingung der KfW-Zusage unterschreiben.",
            "Step 3: Fuer den 30%-Einkommensbonus (<= 40.000 EUR zvE) letzte 2 Einkommensteuerbescheide bereithalten.",
        ],
        "trap": "TOP FALLE: Unbedingte Vertragsunterschrift vor BzA-ID vernichtet bis zu 22.400 EUR Zuschuss sofort.",
        "cta_label": "HIER KLICKEN: Kostenloser 3-Sekunden KfW 458 (80 %) & BAFA Einzelmassnahmen Rechner",
    },
    {
        "filename": "2026-jp-furusato-onestop-jan10-checklist.pdf",
        "cc": "jp",
        "title": "2026 Japan Furusato Nozei One-Stop (Jan 10 Cutoff) & Kakutei Shinkoku Rescue",
        "subtitle": "1/10 One-Stop Invalidated / Medical Deduction Conflict Prevention Checklist (JP)",
        "meta": "Agency: NTA Japan | Donation Cutoff: Dec 31, 2026 | One-Stop: Jan 10, 2027 (Final Return: Mar 15)",
        "steps": [
            "Step 1: Verify <= 5 municipalities AND enclose both sides of My Number Card copy before Jan 10 arrival.",
            "Step 2: If filing Medical Expense or Year-1 Mortgage Deduction, ALL One-Stop filings become INVALID.",
            "Step 3: Switch to Feb 16 - Mar 15 Kakutei Shinkoku and re-enter ALL donation receipts (XML/PDF) in e-Tax.",
        ],
        "trap": "TOP TRAP: Filing Kakutei Shinkoku cancels prior One-Stop forms - re-enter EVERY municipality to recover 100%.",
        "cta_label": "CLICK HERE: Open Free 3-Second Japan Furusato & Household Benefit Calculator",
    },
    {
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
]


def _pdf_esc(s: str) -> str:
    # Keep strictly Latin-1 / ASCII safe for Helvetica Type1 PDF 1.4 built-in font
    safe = s.encode("ascii", "replace").decode("ascii")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap_line(text: str, max_chars: int = 86) -> list:
    words = text.split()
    lines, cur = [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) <= max_chars:
            cur = (cur + " " + w).strip()
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]


def write_minimal_pdf(out_path: Path, spec: dict):
    target_url = f"{MAIN_ORIGIN}/citizen/{spec['cc']}?ref=pdf_seo_organic"
    ops = []
    # Header banner box (dark slate)
    ops.append("0.06 0.09 0.16 rg 36 700 540 76 re f")
    ops.append("0.06 0.72 0.50 rg 36 696 540 4 re f")
    # Title & subtitle inside header
    ops.append("1 1 1 rg BT /F2 14 Tf 48 750 Td (" + _pdf_esc(spec["title"][:78]) + ") Tj ET")
    ops.append("0.65 0.85 0.98 rg BT /F1 10 Tf 48 730 Td (" + _pdf_esc(spec["subtitle"][:95]) + ") Tj ET")
    ops.append("0.43 0.90 0.71 rg BT /F1 9 Tf 48 712 Td (" + _pdf_esc(spec["meta"][:100]) + ") Tj ET")

    y = 668
    ops.append("0.08 0.15 0.28 rg BT /F2 12 Tf 44 " + str(y) + " Td (FREE 3-STEP PRE-FILING SELF-CHECK) Tj ET")
    y -= 22
    for step in spec["steps"]:
        for ln in _wrap_line(step, 84):
            ops.append("0.12 0.16 0.22 rg BT /F1 10.5 Tf 48 " + str(y) + " Td (" + _pdf_esc(ln) + ") Tj ET")
            y -= 16
        y -= 8

    # Rejection trap callout box
    y -= 10
    box_h = 56
    ops.append(f"0.99 0.94 0.94 rg 40 {y - box_h + 18} 532 {box_h} re f")
    ops.append(f"0.86 0.15 0.15 RG 1.5 w 40 {y - box_h + 18} 532 {box_h} re S")
    ty = y
    for ln in _wrap_line(spec["trap"], 82):
        ops.append("0.65 0.08 0.08 rg BT /F2 10.5 Tf 50 " + str(ty) + " Td (" + _pdf_esc(ln) + ") Tj ET")
        ty -= 16

    # Clickable CTA button box
    cta_y = y - box_h - 42
    ops.append(f"0.04 0.58 0.41 rg 40 {cta_y} 532 54 re f")
    ops.append("1 1 1 rg BT /F2 11.5 Tf 54 " + str(cta_y + 32) + " Td (" + _pdf_esc(spec["cta_label"][:82]) + ") Tj ET")
    ops.append("0.88 1 0.95 rg BT /F1 10 Tf 54 " + str(cta_y + 14) + " Td (" + _pdf_esc(target_url) + ") Tj ET")

    # Disclaimer footer
    fy = cta_y - 36
    disc1 = "Official government benefit & tax credit applications are always 100% FREE on official government portals."
    disc2 = "CivicPolicyDesk is an independent self-check & checklist tool (not a government agency, law firm, or CPA)."
    ops.append("0.38 0.44 0.52 rg BT /F1 8.5 Tf 44 " + str(fy) + " Td (" + _pdf_esc(disc1) + ") Tj ET")
    ops.append("0.38 0.44 0.52 rg BT /F1 8.5 Tf 44 " + str(fy - 14) + " Td (" + _pdf_esc(disc2) + ") Tj ET")

    stream_bytes = ("\n".join(ops) + "\n").encode("latin-1", "replace")

    objs = []
    # 1: Catalog
    objs.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    # 2: Pages
    objs.append(b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n")
    # 3: Page (with clickable Link annotation 6 0 R over CTA box)
    objs.append(
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 7 0 R /Annots [6 0 R] >>\nendobj\n"
    )
    # 4 & 5: Built-in Helvetica fonts
    objs.append(b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")
    objs.append(b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n")
    # 6: Clickable URI Link Annotation over the green CTA box
    rect = f"[40 {cta_y} 572 {cta_y + 54}]"
    objs.append(
        f"6 0 obj\n<< /Type /Annot /Subtype /Link /Rect {rect} /Border [0 0 0] "
        f"/A << /S /URI /URI ({_pdf_esc(target_url)}) >> >>\nendobj\n".encode("ascii")
    )
    # 7: Content stream
    objs.append(
        f"7 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
        + stream_bytes
        + b"endstream\nendobj\n"
    )

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    out_path.write_bytes(bytes(out))


def build_all_pdfs(repo_dir: Path, gh_user: str, gh_repo: str, push_idx: bool = False) -> dict:
    docs_dir = repo_dir / "docs"
    pdfs_dir = docs_dir / "pdfs"
    pdfs_dir.mkdir(parents=True, exist_ok=True)
    pages_origin = f"https://{gh_user}.github.io/{gh_repo}"
    today_str = datetime.datetime.utcnow().strftime("%Y-%m-%d")

    pdf_urls = []
    for spec in PDF_SPECS:
        p = pdfs_dir / spec["filename"]
        write_minimal_pdf(p, spec)
        pdf_urls.append(f"{pages_origin}/pdfs/{spec['filename']}")

    # Register all PDFs in docs/sitemap.xml
    sm_path = docs_dir / "sitemap.xml"
    if sm_path.exists():
        sm_txt = sm_path.read_text(encoding="utf-8")
        for u in pdf_urls:
            if u not in sm_txt and "</urlset>" in sm_txt:
                sm_txt = sm_txt.replace("</urlset>", f"  <url><loc>{u}</loc><lastmod>{today_str}</lastmod></url>\n</urlset>")
        sm_path.write_text(sm_txt, encoding="utf-8")

    idx_res = {"skipped": True}
    if push_idx and pdf_urls:
        host = pages_origin.replace("https://", "").split("/")[0]
        payload = json.dumps({
            "host": host,
            "key": INDEXNOW_KEY,
            "keyLocation": f"{pages_origin}/{INDEXNOW_KEY}.txt",
            "urlList": pdf_urls,
        })
        cp = subprocess.run(
            ["/usr/bin/curl", "-4", "-sS", "--max-time", "12", "-X", "POST", "https://www.bing.com/indexnow",
             "-H", "Content-Type: application/json", "--data-binary", payload, "-w", "\n__CODE__:%{http_code}"],
            capture_output=True, text=True,
        )
        if "\n__CODE__:" in cp.stdout:
            _, code = cp.stdout.rsplit("\n__CODE__:", 1)
            idx_res = {"ok": code.strip() in ("200", "202"), "http": int(code.strip()) if code.strip().isdigit() else 0, "submitted": len(pdf_urls)}

    return {"ok": True, "pdfs_generated": len(pdf_urls), "pdf_urls": pdf_urls, "indexnow": idx_res}


def main():
    ap = argparse.ArgumentParser(description="Generate searchable 1-page citizen checklist PDFs")
    ap.add_argument("--repo-dir", default=".")
    ap.add_argument("--gh-user", default=DEFAULT_GH_USER)
    ap.add_argument("--gh-repo", default=DEFAULT_REPO)
    ap.add_argument("--push-indexnow", action="store_true")
    args = ap.parse_args()
    res = build_all_pdfs(Path(args.repo_dir).resolve(), args.gh_user, args.gh_repo, push_idx=args.push_indexnow)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
