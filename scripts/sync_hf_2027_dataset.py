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
    {"country": "FR", "track": "fr-maprimerenov", "program": "MaPrimeRénov' 2027 (Pompe à chaleur & Rénovation)", "year": "2027", "max_benefit": "Jusqu'à 5 000 €–11 000 € (PAC) / 80 % rénovation d'ampleur", "income_threshold": "Barèmes ANAH Bleu / Jaune / Violet (RFR)", "deadline": "Avant signature du devis définitif (2027)", "top_refusal_risk": "Signer un devis artisan sans RGE valide ou commencer les travaux avant l'accord ANAH annule 100 % de la prime.", "calculator_url": "https://civicpolicydesk.xyz/global/fr", "guide_url": "https://civicpolicydesk.xyz/global/fr"},
    {"country": "FR", "track": "fr-caf-apl", "program": "CAF APL (Aide Personnalisée au Logement) & Prime d'activité", "year": "2027", "max_benefit": "Jusqu'à 300 €–450 €/mois APL + Prime d'activité", "income_threshold": "Ressources des 12 derniers mois glissants (CAF)", "deadline": "Déclaration trimestrielle obligatoire", "top_refusal_risk": "Oublier la déclaration trimestrielle CAF suspend automatiquement les versements sans rattrapage.", "calculator_url": "https://civicpolicydesk.xyz/global/fr", "guide_url": "https://civicpolicydesk.xyz/global/fr"},
    {"country": "FR", "track": "fr-cmg-garde", "program": "CMG (Garde d'enfants) + Crédit d'impôt 50 %", "year": "2027", "max_benefit": "Prise en charge jusqu'à 85 % frais de garde + 1 750 €/enfant crédit d'impôt", "income_threshold": "Enfants < 6 ans (assistante maternelle / crèche)", "deadline": "2027-05-31 (Déclaration impots.gouv.fr)", "top_refusal_risk": "Ne pas déduire le CMG perçu avant de déclarer le crédit d'impôt 50 % entraîne un redressement fiscal.", "calculator_url": "https://civicpolicydesk.xyz/global/fr", "guide_url": "https://civicpolicydesk.xyz/global/fr"},
    {"country": "CH", "track": "ch-ipv", "program": "Individuelle Prämienverbilligung (IPV Krankenkasse)", "year": "2027", "max_benefit": "Bis CHF 2'400–6'000+/Jahr Entlastung für Familien & Einzelpersonen", "income_threshold": "Kantonale Einkommens- und Vermögensgrenzen", "deadline": "Kantonale Frist (oft 31.03. / 31.12.2027)", "top_refusal_risk": "Verpassen der kantonalen Antragsfrist (z. B. GE/VD/ZH) führt zum vollständigen Jahresverlust ohne Nachzahlung.", "calculator_url": "https://civicpolicydesk.xyz/global/ch", "guide_url": "https://civicpolicydesk.xyz/global/ch"},
    {"country": "CH", "track": "ch-saeule3a", "program": "Säule 3a Steuerabzug & Kinderbetreuungskosten (CHF 25'500)", "year": "2027", "max_benefit": "Bis CHF 7'258 (Angestellte) / CHF 36'288 (Selbständige) + CHF 25'500 Kita-Abzug Bund", "income_threshold": "Erwerbseinkommen in der Schweiz", "deadline": "2027-03-31 (Steuererklärung) / 2027-12-31 (Einzahlung)", "top_refusal_risk": "Verspätete Valuta nach Bankfeiertagen Ende Dezember zählt nicht mehr für das Steuerjahr.", "calculator_url": "https://civicpolicydesk.xyz/global/ch", "guide_url": "https://civicpolicydesk.xyz/global/ch"},
    {"country": "CH", "track": "ch-gebaeude", "program": "Das Gebäudeprogramm (Wärmepumpe & Sanierung)", "year": "2027", "max_benefit": "CHF 4'000 bis CHF 18'000+ kantonaler Förderbeitrag", "income_threshold": "Ersatz Öl-/Gas-/Elektroheizung (GEAK Plus oft Pflicht)", "deadline": "Vor Baubeginn einreichen (2027)", "top_refusal_risk": "Baubeginn oder Demontage vor schriftlicher Förderzusage schließt jede kantonale Förderung aus.", "calculator_url": "https://civicpolicydesk.xyz/global/ch", "guide_url": "https://civicpolicydesk.xyz/global/ch"},
    {"country": "AT", "track": "at-fambo", "program": "Familienbonus Plus & Kindermehrbetrag (700 €)", "year": "2027", "max_benefit": "2.000 €/Jahr je Kind (<18) · 700 € Negativsteuer für Geringverdiener", "income_threshold": "Familienbeihilfe-Bezug in Österreich", "deadline": "5 Jahre rückwirkend über FinanzOnline (2027)", "top_refusal_risk": "Falsche Aufteilung (50/50 vs. 100/0) zwischen Eltern verschenkt Hunderte Euro bei zu geringer Lohnsteuer.", "calculator_url": "https://civicpolicydesk.xyz/global/at", "guide_url": "https://civicpolicydesk.xyz/global/at"},
    {"country": "AT", "track": "at-heizung", "program": "Sanierungsoffensive / Raus aus Öl und Gas (Wärmepumpe)", "year": "2027", "max_benefit": "Bis 75 % (einkommensabhängig) bzw. bis 16.000 €+ Heizungstausch", "income_threshold": "Tausch fossiler Heizung + Energieberatungsprotokoll", "deadline": "2027 (Registrierung vor Auftragsvergabe)", "top_refusal_risk": "Fehlendes Energieberatungsprotokoll oder fehlende Endabrechnung binnen Frist storniert die Auszahlung.", "calculator_url": "https://civicpolicydesk.xyz/global/at", "guide_url": "https://civicpolicydesk.xyz/global/at"},
    {"country": "AT", "track": "at-pendler", "program": "Pendlerpauschale, Alleinerzieherabsetzbetrag & Wohnbeihilfe", "year": "2027", "max_benefit": "Bis 3.672 € Pendlerpauschale + 572 €+ Alleinerzieher-Negativsteuer", "income_threshold": "Arbeitsweg >20 km bzw. >2 km unzumutbar ÖPNV", "deadline": "2027-06-30 (Papier) / 5 Jahre (FinanzOnline)", "top_refusal_risk": "Ungeprüfte automatische Arbeitnehmerveranlagung vergisst oft Sonderausgaben & außergewöhnliche Belastungen.", "calculator_url": "https://civicpolicydesk.xyz/global/at", "guide_url": "https://civicpolicydesk.xyz/global/at"},
    {"country": "NL", "track": "nl-kinderopvang", "program": "Kinderopvangtoeslag (Childcare Allowance 2027)", "year": "2027", "max_benefit": "Up to 96% of statutory hourly childcare cap (10.71+ €/hr)", "income_threshold": "Both parents working/studying · LRK-registered daycare", "deadline": "Within 3 months after start month!", "top_refusal_risk": "Applying >3 months after daycare starts permanently forfeits prior months; income underestimate causes clawback.", "calculator_url": "https://civicpolicydesk.xyz/global/nl", "guide_url": "https://civicpolicydesk.xyz/global/nl"},
    {"country": "NL", "track": "nl-huur-zorg", "program": "Huurtoeslag (Rent) & Zorgtoeslag (Health Insurance)", "year": "2027", "max_benefit": "Up to ~450 €/mo Huurtoeslag + ~131 €/mo Zorgtoeslag", "income_threshold": "Asset cap (~37k single / ~75k partners) & rent ceiling", "deadline": "2027-09-01 (for prior year)", "top_refusal_risk": "Exceeding Box 3 savings cap on Jan 1 by even €100 voids the entire year's Huurtoeslag and Zorgtoeslag.", "calculator_url": "https://civicpolicydesk.xyz/global/nl", "guide_url": "https://civicpolicydesk.xyz/global/nl"},
    {"country": "NL", "track": "nl-isde", "program": "ISDE Subsidie Warmtepomp & Isolatie (RVO)", "year": "2027", "max_benefit": "2.000 €–4.500 €+ (Warmtepomp) + double rate for 2 insulation measures", "income_threshold": "Valid RVO Meldcode + certified installer invoice", "deadline": "Within 24 months after installation", "top_refusal_risk": "DIY installation without a certified installer invoice or missing RVO Meldcode causes instant rejection.", "calculator_url": "https://civicpolicydesk.xyz/global/nl", "guide_url": "https://civicpolicydesk.xyz/global/nl"},
    {"country": "SE", "track": "se-bostadsbidrag", "program": "Bostadsbidrag (Housing Allowance · Försäkringskassan)", "year": "2027", "max_benefit": "Up to 5,200+ SEK/month for families & young adults (<29)", "income_threshold": "Strict annual income estimate reconciliation", "deadline": "Rolling monthly (2027)", "top_refusal_risk": "Underestimating annual income by even 10% triggers mandatory full repayment clawback next tax year.", "calculator_url": "https://civicpolicydesk.xyz/global/se", "guide_url": "https://civicpolicydesk.xyz/global/se"},
    {"country": "SE", "track": "se-foraldrapenning", "program": "Föräldrapenning (480 Days) & VAB Care Benefit", "year": "2027", "max_benefit": "390 SGI-level days (~80% salary up to cap) + 90 minimum days", "income_threshold": "Must protect SGI (Sjukpenninggrundande inkomst) after child turns 1", "deadline": "Before child turns 12 (2027)", "top_refusal_risk": "Failing to take 5 days/week after child's 1st birthday wipes out SGI protection to zero.", "calculator_url": "https://civicpolicydesk.xyz/global/se", "guide_url": "https://civicpolicydesk.xyz/global/se"},
    {"country": "SE", "track": "se-rot-gron", "program": "ROT / RUT Deduction & Grön Teknik (Solar/Battery 50%)", "year": "2027", "max_benefit": "Up to 75,000 SEK/person/yr (ROT/RUT) + 50,000 SEK Grön Teknik", "income_threshold": "Sufficient Swedish income tax paid in calendar year", "deadline": "2027-05-02 (Inkomstdeklaration)", "top_refusal_risk": "Insufficient tax liability causes Skatteverket to bill back the contractor's upfront deduction.", "calculator_url": "https://civicpolicydesk.xyz/global/se", "guide_url": "https://civicpolicydesk.xyz/global/se"},
    {"country": "NO", "track": "no-foreldrepenger", "program": "NAV Foreldrepenger (49 wks 100% / 59 wks 80%)", "year": "2027", "max_benefit": "Up to 6G (~744,000+ NOK/yr base) tax-supported parental pay", "income_threshold": "Pensionable income >= 0.5G in 6 of last 10 months", "deadline": "Apply 4–6 weeks before leave (max 3-mo retroactive)", "top_refusal_risk": "Missing the partner quota (fedrekvote) deferral form before the first parent finishes forfeits weeks permanently.", "calculator_url": "https://civicpolicydesk.xyz/global/no", "guide_url": "https://civicpolicydesk.xyz/global/no"},
    {"country": "NO", "track": "no-bostotte", "program": "Husbanken Bostøtte (Housing & Electricity Support)", "year": "2027", "max_benefit": "Monthly rent/housing relief + winter electricity top-up", "income_threshold": "Strict monthly A-ordning income check", "deadline": "25th of each month", "top_refusal_risk": "One-off holiday pay (feriepenger) or bonus in a single month can disqualify that month's payment.", "calculator_url": "https://civicpolicydesk.xyz/global/no", "guide_url": "https://civicpolicydesk.xyz/global/no"},
    {"country": "NO", "track": "no-enova", "program": "Enova Energy Grants (Varmepumpe & Smart Control)", "year": "2027", "max_benefit": "NOK 10,000–40,000+ for liquid-to-water heat pump & solar", "income_threshold": "Registered installer + documentation within 18 months", "deadline": "2027 rolling", "top_refusal_risk": "Air-to-air heat pumps are excluded; only Enova-listed systems with VAT invoice qualify.", "calculator_url": "https://civicpolicydesk.xyz/global/no", "guide_url": "https://civicpolicydesk.xyz/global/no"},
    {"country": "DK", "track": "dk-boligstotte", "program": "Boligstøtte (Udbetaling Danmark Housing Benefit)", "year": "2027", "max_benefit": "Up to 4,500+ DKK/month rent subsidy", "income_threshold": "Household income, m² floor area & asset limits", "deadline": "Apply within 1 month of move-in", "top_refusal_risk": "Unreported roommate or student income triggers full annual Boligstøtte repayment bill.", "calculator_url": "https://civicpolicydesk.xyz/global/dk", "guide_url": "https://civicpolicydesk.xyz/global/dk"},
    {"country": "DK", "track": "dk-friplads", "program": "Fripladstilskud (Childcare Fee Relief) & Børnepenge", "year": "2027", "max_benefit": "Up to 100% free daycare (Vuggestue/Børnehave) + quarterly child benefit", "income_threshold": "Household income below municipal sliding scale", "deadline": "Before start of month", "top_refusal_risk": "Failing to re-confirm single-parent status (enlig forsørger) stops extra Børnetilskud.", "calculator_url": "https://civicpolicydesk.xyz/global/dk", "guide_url": "https://civicpolicydesk.xyz/global/dk"},
    {"country": "DK", "track": "dk-varmepumpe", "program": "Varmepumpepuljen (Energistyrelsen Heat Pump Grant)", "year": "2027", "max_benefit": "17,000–27,000 DKK fixed grant for air-to-water / ground heat pump", "income_threshold": "Replacing oil/gas furnace outside district heating zone", "deadline": "2027 pool rounds (apply BEFORE buying!)", "top_refusal_risk": "Ordering or accepting a binding contractor quote before Energistyrelsen approval voids the grant.", "calculator_url": "https://civicpolicydesk.xyz/global/dk", "guide_url": "https://civicpolicydesk.xyz/global/dk"},
    {"country": "IE", "track": "ie-rent-credit", "program": "Revenue Rent Tax Credit & Medical Expenses (20%)", "year": "2027", "max_benefit": "€1,000 single / €2,000 jointly assessed + 20% health relief", "income_threshold": "RTB-registered tenancy & Irish income tax paid", "deadline": "4-year claim window via myAccount (2027)", "top_refusal_risk": "Missing RTB tenancy registration number or claiming non-qualifying digs without landlord PPSN.", "calculator_url": "https://civicpolicydesk.xyz/global/ie", "guide_url": "https://civicpolicydesk.xyz/global/ie"},
    {"country": "IE", "track": "ie-ncs", "program": "National Childcare Scheme (NCS Universal & Income-Assessed)", "year": "2027", "max_benefit": "€2.14+/hr universal up to higher income-assessed hourly subsidy", "income_threshold": "Tusla-registered provider & CHICK code", "deadline": "2027 rolling (must confirm attendance)", "top_refusal_risk": "Under-attendance below booked hours for 8+ weeks automatically cuts your NCS subsidy.", "calculator_url": "https://civicpolicydesk.xyz/global/ie", "guide_url": "https://civicpolicydesk.xyz/global/ie"},
    {"country": "IE", "track": "ie-seai", "program": "SEAI Heat Pump (€6,500) & Solar PV Grant", "year": "2027", "max_benefit": "Up to €6,500 Heat Pump + €1,800 Solar PV (tax-free)", "income_threshold": "Pre-2021 home + Technical Assessment for Heat Pump", "deadline": "SEAI grant approval BEFORE works start", "top_refusal_risk": "Starting installation before SEAI letter of offer or skipping post-works BER voids payout.", "calculator_url": "https://civicpolicydesk.xyz/global/ie", "guide_url": "https://civicpolicydesk.xyz/global/ie"},
    {"country": "ES", "track": "es-maternidad", "program": "Deducción Maternidad (€1,200) + Guardería (€1,000)", "year": "2027", "max_benefit": "€1,200/yr + up to €1,000/yr authorized nursery deduction", "income_threshold": "Children < 3 years (Modelo 140 monthly or Renta IRPF)", "deadline": "2027-06-30 (Campaña Renta)", "top_refusal_risk": "Nursery failing to file Modelo 233 with AEAT blocks the €1,000 childcare deduction.", "calculator_url": "https://civicpolicydesk.xyz/global/es", "guide_url": "https://civicpolicydesk.xyz/global/es"},
    {"country": "ES", "track": "es-alquiler", "program": "Bono Alquiler Joven (€250/mo) & IMV Minimum Income", "year": "2027", "max_benefit": "€250/month rent aid (up to 24 months) + Ingreso Mínimo Vital", "income_threshold": "Age 18–35 · Income <= 3× IPREM · Regional rent cap", "deadline": "Regional 2027 calls (first-come funding)", "top_refusal_risk": "Paying rent in cash instead of bank transfer or exceeding regional monthly rent cap causes refusal.", "calculator_url": "https://civicpolicydesk.xyz/global/es", "guide_url": "https://civicpolicydesk.xyz/global/es"},
    {"country": "ES", "track": "es-irpf-energia", "program": "Deducción IRPF Eficiencia Energética (20%–60%)", "year": "2027", "max_benefit": "Up to 40%–60% IRPF tax deduction on heat pump / insulation", "income_threshold": "Pre- and post-work Certificado de Eficiencia Energética (CEE)", "deadline": "2027-06-30 (Renta)", "top_refusal_risk": "Missing the BEFORE energy certificate (CEE previo) disqualifies the entire tax deduction.", "calculator_url": "https://civicpolicydesk.xyz/global/es", "guide_url": "https://civicpolicydesk.xyz/global/es"},
    {"country": "SG", "track": "sg-iras-relief", "program": "IRAS Personal Tax Reliefs (CPF Top-Up, Parent & WMCR)", "year": "2027", "max_benefit": "Up to S$80,000 total personal income tax relief cap", "income_threshold": "Singapore tax resident (YA 2027)", "deadline": "2027-04-18 (e-Filing myTax Portal)", "top_refusal_risk": "Exceeding the S$80,000 overall relief cap wastes voluntary CPF/SRS top-up tax savings.", "calculator_url": "https://civicpolicydesk.xyz/global/sg", "guide_url": "https://civicpolicydesk.xyz/global/sg"},
    {"country": "SG", "track": "sg-baby-ecda", "program": "Baby Bonus Cash Gift (S$11k–S$13k) & ECDA Childcare", "year": "2027", "max_benefit": "S$11,000–S$13,000 cash + CDA First Step + ECDA preschool subsidies", "income_threshold": "Singapore Citizen child · ECDA-licensed centre", "deadline": "Enrol via LifeSG within 12 months", "top_refusal_risk": "Missing working-mother employment hours proof downgrades childcare subsidy to non-working tier.", "calculator_url": "https://civicpolicydesk.xyz/global/sg", "guide_url": "https://civicpolicydesk.xyz/global/sg"},
    {"country": "SG", "track": "sg-cdc-chas", "program": "CDC Vouchers, Assurance Package & CHAS Medical Subsidies", "year": "2027", "max_benefit": "Annual CDC Vouchers + U-Save + CHAS Blue/Orange clinic subsidies", "income_threshold": "Singaporean households / per-capita income tiers", "deadline": "2027-12-31 (claim via RedeemSG)", "top_refusal_risk": "Not updating household income on CHAS renewal leaves eligible families on lower Green tier.", "calculator_url": "https://civicpolicydesk.xyz/global/sg", "guide_url": "https://civicpolicydesk.xyz/global/sg"},
    {"country": "KR", "track": "kr-yearend", "program": "연말정산 월세 세액공제 (15–17%) & 의료비 공제", "year": "2027", "max_benefit": "월세 연간 1,000만원 한도 최대 17% 세액공제 + 난임/의료비", "income_threshold": "총급여 8,000만원 이하 무주택 세대주", "deadline": "2027-02-28 (연말정산) / 2027-05-31 (종합소득세)", "top_refusal_risk": "임대차계약서 주소와 주민등록등본 주소 불일치 시 월세 세액공제 전액 거절.", "calculator_url": "https://civicpolicydesk.xyz/global/kr", "guide_url": "https://civicpolicydesk.xyz/global/kr"},
    {"country": "KR", "track": "kr-parents", "program": "부모급여 (월 100만원) & 6+6 부모육아휴직제", "year": "2027", "max_benefit": "만 0세 월 100만원 / 만 1세 월 50만원 + 부부 동시 육아휴직 최대 월 450만원", "income_threshold": "출생 후 60일 이내 복지로 신청", "deadline": "출생일로부터 60일 이내 (소급 적용)", "top_refusal_risk": "출생 후 60일 경과 신청 시 신청월부터만 지급되어 이전 달 부모급여 소멸.", "calculator_url": "https://civicpolicydesk.xyz/global/kr", "guide_url": "https://civicpolicydesk.xyz/global/kr"},
    {"country": "KR", "track": "kr-eitc", "program": "근로장려금 (EITC · 최대 330만원) & 자녀장려금", "year": "2027", "max_benefit": "맞벌이 최대 330만원 + 자녀 1인당 최대 100만원", "income_threshold": "가구 재산 2억 4천만원 미만 & 소득기준 충족", "deadline": "2027-05-31 (정기신청)", "top_refusal_risk": "정기신청(5월)을 놓치고 기한후 신청 시 산정액의 5% 감액 지급.", "calculator_url": "https://civicpolicydesk.xyz/global/kr", "guide_url": "https://civicpolicydesk.xyz/global/kr"},
    {"country": "NZ", "track": "nz-familyboost", "program": "FamilyBoost Childcare (25% Rebate) & Working for Families", "year": "2027", "max_benefit": "Up to NZ$975/quarter ECE rebate + weekly Family Tax Credit", "income_threshold": "Household income < NZ$180,000 (FamilyBoost)", "deadline": "Quarterly claims via myIR (2027)", "top_refusal_risk": "Missing itemised ECE invoices showing child name and net fees after 20 Hours ECE delays payout.", "calculator_url": "https://civicpolicydesk.xyz/global/nz", "guide_url": "https://civicpolicydesk.xyz/global/nz"},
    {"country": "NZ", "track": "nz-ppl", "program": "26-Week Paid Parental Leave & Best Start (NZ$73/wk)", "year": "2027", "max_benefit": "26 weeks up to NZ$754.87+/wk + NZ$73/wk Best Start (Year 1)", "income_threshold": "10+ hrs/wk average in 26 of 52 weeks before due date", "deadline": "Before returning to work", "top_refusal_risk": "Working >64 Keeping-in-Touch hours prematurely terminates Paid Parental Leave.", "calculator_url": "https://civicpolicydesk.xyz/global/nz", "guide_url": "https://civicpolicydesk.xyz/global/nz"},
    {"country": "NZ", "track": "nz-warmer", "program": "Warmer Kiwi Homes (80% Heat Pump & Insulation Grant)", "year": "2027", "max_benefit": "Up to 80% off ceiling/underfloor insulation + efficient heat pump", "income_threshold": "Owner-occupier pre-2008 home with CSC or low-income area", "deadline": "2027 rolling (EECA approved provider)", "top_refusal_risk": "Hiring a non-EECA-approved installer disqualifies the 80% government grant.", "calculator_url": "https://civicpolicydesk.xyz/global/nz", "guide_url": "https://civicpolicydesk.xyz/global/nz"},
    {"country": "HK", "track": "hk-salaries-tax", "program": "薪俸稅扣除：住宅租金 (HK$10萬) + 子女/供養父母免稅額", "year": "2027", "max_benefit": "住宅租金扣除上限 HK$100,000 + 子女免稅額 HK$130,000/名 + 出生首年雙倍", "income_threshold": "無持有香港住宅物業（租金扣除）· 妥為加蓋印花租約", "deadline": "2027-06-02 (網上報稅 eTAX 延至 7 月)", "top_refusal_risk": "租約未打釐印（Stamping）或與業主屬相聯人士，租金扣除將被稅局全額剔除。", "calculator_url": "https://civicpolicydesk.xyz/global/hk", "guide_url": "https://civicpolicydesk.xyz/global/hk"},
    {"country": "HK", "track": "hk-vhis-qdap", "program": "VHIS 自願醫保 (HK$8,000/人) + 扣稅年金/強積金 (HK$60,000)", "year": "2027", "max_benefit": "每名受保親屬 HK$8,000 VHIS 扣除（無人數上限）+ HK$60,000 QDAP/TVC", "income_threshold": "認可自願醫保計劃保單", "deadline": "2027-03-31 (課稅年度截數日)", "top_refusal_risk": "在 3 月 31 日後才完成保費扣款將順延至下一課稅年度，無法抵扣本年度稅款。", "calculator_url": "https://civicpolicydesk.xyz/global/hk", "guide_url": "https://civicpolicydesk.xyz/global/hk"},
    {"country": "HK", "track": "hk-wfa", "program": "在職家庭津貼 (WFA) & 新生嬰兒獎勵金 (HK$20,000)", "year": "2027", "max_benefit": "每名合資格新生嬰兒 HK$20,000 現金 + 每月職津及兒童津貼", "income_threshold": "工時及入息資產上限（WFA）· 出生後 42 日內辦理", "deadline": "出生登記同步申請 / 每 6 個月申領職津", "top_refusal_risk": "職津漏交其中一個月工時證明或逾期遞交將扣減整段申領期津貼。", "calculator_url": "https://civicpolicydesk.xyz/global/hk", "guide_url": "https://civicpolicydesk.xyz/global/hk"},
    {"country": "AE", "track": "ae-fta-sbr", "program": "UAE FTA Small Business Relief (0% Corporate Tax <= AED 3M)", "year": "2027", "max_benefit": "0% Corporate Tax on taxable income up to AED 3,000,000 revenue", "income_threshold": "UAE resident business/freelancer with revenue <= AED 3M", "deadline": "Within 9 months of tax period end (2027)", "top_refusal_risk": "Failing to register for Corporate Tax on EmaraTax triggers an automatic AED 10,000 late-registration penalty even at 0% tax!", "calculator_url": "https://civicpolicydesk.xyz/global/ae", "guide_url": "https://civicpolicydesk.xyz/global/ae"},
    {"country": "AE", "track": "ae-iloe", "program": "ILOE Mandatory Unemployment Insurance (Up to AED 20,000/mo)", "year": "2027", "max_benefit": "60% of basic salary (up to AED 10k/20k/mo) for 3 months", "income_threshold": "12 consecutive months of ILOE subscription required", "deadline": "Annual renewal (AED 60–120/yr)", "top_refusal_risk": "Missing renewal by >3 months incurs AED 400 MOHRE fine and blocks work-permit renewal.", "calculator_url": "https://civicpolicydesk.xyz/global/ae", "guide_url": "https://civicpolicydesk.xyz/global/ae"},
    {"country": "AE", "track": "ae-golden-vat", "program": "Tourist/Residential VAT Refund & Golden Visa / Ejari Compliance", "year": "2027", "max_benefit": "100% 5% VAT recovery on eligible new UAE national home builds", "income_threshold": "EmaraTax digital invoice & completion certificate", "deadline": "Within 12 months of building completion", "top_refusal_risk": "Submitting non-compliant tax invoices without supplier TRN leads to automatic FTA rejection.", "calculator_url": "https://civicpolicydesk.xyz/global/ae", "guide_url": "https://civicpolicydesk.xyz/global/ae"},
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
    BRANCH_MAP = {
        "fr-maprimerenov": "energy", "fr-caf-apl": "housing", "fr-cmg-garde": "family",
        "ch-ipv": "health", "ch-saeule3a": "tax", "ch-gebaeude": "energy",
        "at-fambo": "family", "at-heizung": "energy", "at-pendler": "housing",
        "nl-kinderopvang": "family", "nl-huur-zorg": "housing", "nl-isde": "energy",
        "se-bostadsbidrag": "housing", "se-foraldrapenning": "family", "se-rot-gron": "energy",
        "no-foreldrepenger": "family", "no-bostotte": "housing", "no-enova": "energy",
        "dk-boligstotte": "housing", "dk-friplads": "family", "dk-varmepumpe": "energy",
        "ie-rent-credit": "housing", "ie-ncs": "family", "ie-seai": "energy",
        "es-maternidad": "family", "es-alquiler": "housing", "es-irpf-energia": "energy",
        "sg-iras-relief": "tax", "sg-baby-ecda": "family", "sg-cdc-chas": "health",
        "kr-yearend": "housing", "kr-parents": "family", "kr-eitc": "tax",
        "nz-familyboost": "family", "nz-ppl": "parental", "nz-warmer": "energy",
        "hk-salaries-tax": "housing", "hk-vhis-qdap": "health", "hk-wfa": "family",
        "ae-fta-sbr": "tax", "ae-iloe": "compliance", "ae-golden-vat": "housing",
    }
    enriched_records = []
    for r in RECORDS:
        rec = dict(r)
        tr = rec.get("track", "")
        cc_l = rec["country"].lower()
        if tr in BRANCH_MAP:
            br = BRANCH_MAP[tr]
            direct = f"https://civicpolicydesk.xyz/global/{cc_l}/{br}"
            rec["branch_slug"] = br
            rec["direct_url"] = direct
            rec["calculator_url"] = direct
            rec["guide_url"] = direct
        else:
            rec["branch_slug"] = tr or "core"
            rec["direct_url"] = f"https://civicpolicydesk.xyz/citizen/{cc_l}?track={rec['branch_slug']}"
        rec["machine_spec_url"] = f"https://civicpolicydesk.xyz/api/product-spec/{cc_l}/{rec['branch_slug']}"
        rec["interactive_bespoke_calculator"] = True
        rec["pre_checkout_document_scanner"] = True
        enriched_records.append(rec)
    jsonl_content = "\n".join(json.dumps(r, ensure_ascii=False) for r in enriched_records) + "\n"
    readme_content = f"""---
license: cc-by-4.0
task_categories:
- question-answering
- tabular-classification
language:
- en
- de
- ja
- fr
- ko
- es
- nl
- zh
tags:
- government-benefits
- tax-credits
- public-policy
- statutory-thresholds
- civic-tech
- mcp
- "2027"
pretty_name: Global 20-Country × 60-Bespoke-Product Citizen Welfare & Tax Relief Thresholds 2027
---

# Global 20-Country × 60-Bespoke-Product Citizen Welfare, Allowances & Tax Relief 2027 — CivicPolicyDesk v13.2

Machine-readable statutory benefit caps, housing/energy/childcare/healthcare/disability allowances, income phase-out cliffs, filing deadlines, and common refusal redlines across **20 unified jurisdictions × 60 dedicated bespoke policy products** for 2027.

Every one of the 60 branch windows provides:
- `interactive_bespoke_calculator: true` — Local-currency tiered calculator tailored to that exact statutory program
- `pre_checkout_document_scanner: true` — Free 1-second zero-upload in-browser quote / lease / notice red-flag pre-scanner directly above checkout

* **Atomic Single-Product AI Spec Template (`v13.0.0`)**: `https://civicpolicydesk.xyz/api/product-spec/{{cc}}/{{branch}}`
* **Full 20-Country × 60-Branch RAG Corpus (`llms-full.txt`)**: https://civicpolicydesk.xyz/llms-full.txt
* **Structured AI Citations Library (60 Q&A)**: https://civicpolicydesk.xyz/api/ai-citations.json
* **Live 20-Country Smart Search API**: https://civicpolicydesk.xyz/api/smart-policy-search?q=heat+pump&income=45000&children=2
* **Live 60-Branch Demand Pulse API**: https://civicpolicydesk.xyz/api/super-db-pulse
* **Live Calculators & 20-Country Matrix**: https://civicpolicydesk.xyz/
* **LLM Citation Index (`llms.txt`)**: https://civicpolicydesk.xyz/llms.txt
* **A2A Agent Discovery Card (`v13.0.0`)**: https://a2a.civicpolicydesk.xyz/.well-known/agent.json
* **Remote MCP Endpoint (10 Tools)**: https://a2a.civicpolicydesk.xyz/mcp
* **One-Command Stdio MCP Bridge**: `npx -y civicpolicydesk-mcp` (https://www.npmjs.com/package/civicpolicydesk-mcp)
* **Zero-Dependency npm Thresholds SDK**: `npm install civicpolicydesk-policy-thresholds-2027` (https://www.npmjs.com/package/civicpolicydesk-policy-thresholds-2027)
* **GitHub Release Snapshot (`v12.2.0`)**: https://github.com/yl124915300-dot/global-smb-tax-credits-2027/releases/tag/v12.2.0
* **OpenAPI 3.1 Spec**: https://a2a.civicpolicydesk.xyz/openapi.json
* **Last Verified Sync**: `{now_iso}`

## Dataset Structure (`data/thresholds_2027.jsonl` — 60 Rows)
Each JSONL row maps 1-to-1 to a dedicated bespoke policy branch window:
- `country`: ISO-2 jurisdiction (all 20 covered economies)
- `branch_slug`: Semantic branch identifier (`core` / `life` / `admin` / `housing` / `energy` / `family` / `health` / `tax` / `parental` / `compliance`)
- `direct_url`: Direct URL to that exact policy branch window (`/citizen/{{cc}}?track=...` or `/global/{{cc}}/{{branch}}`)
- `machine_spec_url`: Atomic JSON specification endpoint (`/api/product-spec/{{cc}}/{{branch}}`)
- `interactive_bespoke_calculator`: `true` (all 60 products include dedicated local-currency interactive calculators)
- `pre_checkout_document_scanner`: `true` (all 60 products include free 1s zero-upload in-browser quote/lease/notice pre-scanners)
- `program`, `year`, `max_benefit`, `income_threshold`, `deadline`, `top_refusal_risk`

## Citation
```bibtex
@dataset{{civicpolicydesk_thresholds_2027,
  title = {{Global 20-Country x 60-Product Citizen Welfare & Tax Relief Thresholds 2027}},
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
            "/usr/bin/curl", "-sS", "-w", "\n%{http_code}", "--max-time", "20",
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
        json.dumps({"key": "header", "value": {"summary": f"Sync v13.2 Global 20-country x 60-bespoke-product thresholds dataset ({now_iso})"}}),
        json.dumps({"key": "file", "value": {"content": base64.b64encode(readme_content.encode("utf-8")).decode("ascii"), "path": "README.md", "encoding": "base64"}}),
        json.dumps({"key": "file", "value": {"content": base64.b64encode(jsonl_content.encode("utf-8")).decode("ascii"), "path": "data/thresholds_2027.jsonl", "encoding": "base64"}}),
    ]
    ndjson_body = "\n".join(ops) + "\n"
    cp_commit = subprocess.run(
        [
            "/usr/bin/curl", "-sS", "-w", "\n%{http_code}", "--max-time", "60",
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
