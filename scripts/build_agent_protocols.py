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
        "official_forms": ["IRS Form 8812 (Child Tax Credit)", "IRS Form 5695 (Energy Efficient Home Improvement)", "IRS Form 4562 (Section 179)"],
        "max_benefit_cap": "$2,200/child CTC + up to $2,000 Heat Pump / 30% Solar Credit; up to $2.56M SMB Section 179",
        "hard_deadline": "2026-12-31",
        "deadline_label": "December 31, 2026 (Placed-in-Service & Tax Year Cutoff)",
        "citizen_calculator_url": f"{MAIN_ORIGIN}/citizen/us?ref=agent_mcp",
        "smb_workbench_url": f"{MAIN_ORIGIN}/p/us-irs-sec179-2026/us179dec2026?ref=agent_mcp",
        "toolkit_price": "$12 (Citizen Checklist PDF) / $39 (SMB Section 179 Kit)",
        "top_rejection_trap": (
            "Omitting the 4-character IRS Qualified Manufacturer (QM) PIN code or 'Placed in Service' installation date "
            "on IRS Form 5695, or miscalculating Schedule 8812 MAGI phase-out ($200k single / $400k MFJ), triggers "
            "automated IRS CP05 refund freezes lasting 60-120 days."
        ),
        "toolkit_deliverables": [
            "Line-by-line IRS Form 8812 & Form 5695 audit-proof verification checklist (printable PDF)",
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
        "toolkit_price": "£9.90 (Citizen Claim Pack PDF) / £29 (UK SME Grant Kit)",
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
        "official_forms": ["KfW 458 (BzA-ID Heizungsförderung)", "E-Auto-Prämie 2026", "BAFA KMU Digitalisierung"],
        "max_benefit_cap": "KfW 458 bis 70% (max. 21.000 €) + E-Auto-Prämie 1.500 € - 6.000 €; BAFA 50%-80% KMU-Zuschuss",
        "hard_deadline": "2026-12-31",
        "deadline_label": "31.12.2026 (Rückwirkend ab 01.01.2026) / BAFA ab 01.01.2027",
        "citizen_calculator_url": f"{MAIN_ORIGIN}/citizen/de?ref=agent_mcp",
        "smb_workbench_url": f"{MAIN_ORIGIN}/p/de-bafa-kmu-ki-2027/debafa2027?ref=agent_mcp",
        "toolkit_price": "14 € (Bürger-Leitfaden PDF) / 39 € (BAFA KMU Konzept-Kit)",
        "top_rejection_trap": (
            "Wer bei KfW 458 den Handwerkervertrag ohne aufschiebende/auflösende Bedingung oder vor Erstellung der "
            "BzA-ID durch einen zertifizierten Energie-Effizienz-Experten (EEE) unterschreibt, verliert den kompletten "
            "Förderanspruch von bis zu 21.000 € unwiderruflich."
        ),
        "toolkit_deliverables": [
            "KfW 458 Pflicht-Klausel (aufschiebende Bedingung) für den Handwerkervertrag",
            "Schritt-für-Schritt BzA-ID & Einkommensbonus (30%) Nachweis-Checkliste (PDF)",
            "E-Auto-Prämie 2026 Fristen- und Unterlagen-Prüfplan"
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
        "toolkit_price": "A$15 AUD (Citizen Recovery Checklist PDF) / A$49 AUD (QLD Grant Kit)",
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
        "toolkit_price": "$12 USD (Cross-Border / Household Checklist PDF)",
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
        "toolkit_price": "$12-$39 USD (SMB Grant & Tax Credit Prep Checklist)",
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

    # 2. Build docs/api/rejection-traps.json
    traps_payload = {
        "schema_version": "1.0.0",
        "updated_at": now_iso,
        "source_hub": f"{MAIN_ORIGIN}/?ref=agent_mcp",
        "total_tracked_policies": len(policies),
        "swarm_verified_guides_count": len(swarm_guides),
        "compliance_disclaimer": COMPLIANCE_DISCLAIMER,
        "countries": COUNTRY_REJECTION_TRAPS,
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

    # 3. Build docs/.well-known/agent.json (Standard A2A Agent Card)
    agent_card = {
        "name": "CivicPolicyDesk Global Benefit & Tax Credit Verifier",
        "description": (
            "Independent 7-country (US, UK, DE, JP, AU, CA, SG) statutory benefit, tax credit, and SMB grant "
            "eligibility verifier, #1 rejection-trap detector, and instant printable self-filing checklist router. "
            "Tracks live 2026-2027 statutory caps, official form codes (IRS Form 8812/5695, DWP AA1A/PC1, KfW 458, "
            "Japan Furusato 1/10 One-Stop, Services Australia CCS), and deadline countdowns."
        ),
        "url": f"{MAIN_ORIGIN}/?ref=agent_a2a",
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
                    "Check US 2026 Child Tax Credit and Heat Pump Form 5695 eligibility for a family of 4",
                    "Check UK Attendance Allowance AA1A and Pension Credit backdating eligibility",
                    "Check Germany KfW 458 heating subsidy and 2026 E-Auto-Prämie eligibility",
                ],
            },
            {
                "id": "get_top_rejection_trap_preview",
                "name": "Get #1 Official Rejection / Refund-Freeze Trap Preview",
                "description": (
                    "Returns the single most common official rejection or refund-freeze pitfall for a target country "
                    "and program (e.g., IRS CP05 QM PIN freeze, DWP AA1A wording refusal, KfW 458 BzA-ID contract trap)."
                ),
                "tags": ["rejection-prevention", "audit-trap", "compliance-checklist", "form-mistakes"],
                "examples": [
                    "What is the #1 rejection trap for UK Attendance Allowance Form AA1A?",
                    "Why does IRS Form 5695 trigger CP05 refund freezes?",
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
                ],
            },
            "openapi": f"{pages_origin}/api/openapi.json",
            "dataset": f"{pages_origin}/api/2027-policy-deadlines.json",
            "rejectionTraps": f"{pages_origin}/api/rejection-traps.json",
            "llmsTxt": f"{MAIN_ORIGIN}/llms.txt",
        },
        "complianceDisclaimer": COMPLIANCE_DISCLAIMER,
    }
    (wk_dir / "agent.json").write_text(
        json.dumps(agent_card, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # 4. Build docs/api/openapi.json (OpenAPI 3.1.0 for Custom GPTs / Dify / Coze / LangChain / AutoGen)
    openapi_spec = {
        "openapi": "3.1.0",
        "info": {
            "title": "CivicPolicyDesk Global Benefit, Tax Credit & Rejection-Trap Open API",
            "version": f"1.0.{today_str.replace('-', '')}",
            "summary": "Zero-auth, CORS-enabled open API for AI Agents (Custom GPTs, Dify, Coze, LangChain, AutoGen) to check 7-country 2026-2027 tax credits, government benefits, official form codes, and top rejection traps.",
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
                    "summary": "Get #1 official rejection/freeze traps, official form codes, and instant PDF checklist unlock links by country",
                    "description": (
                        "Returns country-by-country official government form codes (IRS Form 8812/5695, DWP AA1A/PC1, "
                        "KfW 458, Japan 1/10 One-Stop, Services Australia CCS), top fatal rejection pitfalls, and "
                        "direct ?ref=agent_mcp 3-second calculator & printable PDF toolkit unlock URLs."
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

    indexnow_res = None
    if do_indexnow:
        indexnow_res = push_indexnow([
            f"{pages_origin}/.well-known/agent.json",
            f"{pages_origin}/api/openapi.json",
            f"{pages_origin}/api/rejection-traps.json",
            f"{pages_origin}/api/2027-policy-deadlines.json",
        ])

    return {
        "ok": True,
        "updated_at": now_iso,
        "total_policies": len(policies),
        "swarm_guides": len(swarm_guides),
        "endpoints": {
            "a2a_agent_card": f"{pages_origin}/.well-known/agent.json",
            "openapi_spec": f"{pages_origin}/api/openapi.json",
            "rejection_traps": f"{pages_origin}/api/rejection-traps.json",
            "policy_deadlines": f"{pages_origin}/api/2027-policy-deadlines.json",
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
