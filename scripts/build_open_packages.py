#!/usr/bin/env python3
"""
DA-98 Open-Source Bait Package Builder (build_open_packages.py)
===============================================================
Compiles `state/policy_truth_registry.json` into three zero-dependency, high-utility
public open-source packages under `syndicate_kits/oss_packages/`:
  1) npm package (`civic-policy-deadlines`) -> CLI `npx civic-policy-deadlines [us|de|jp|uk|au]` + `?ref=npm_pkg`
  2) PyPI package (`civic-policy-deadlines`) -> Python API + CLI `civic-policy-deadlines` + `?ref=pypi_pkg`
  3) HuggingFace Dataset (`civic-policy-deadlines`) -> Dataset Card YAML + `data/deadlines.jsonl` + `?ref=hf_dataset`

Hard Guardrails:
  - Anti-Freeloader Physical Redline: Runs `jarvis_self_audit` Gate B (legacy tax banlist) AND
    Gate C (`F12_LOCKED_CODES_RE` + paid template markers) across EVERY generated file.
    Exposes ONLY public program names, statutory deadlines, max headline amounts, and 1-sentence
    public risk summaries — ZERO locked internal form/box/notice codes, ZERO 12-point checklists,
    and ZERO appeal/contract templates.
  - Anti-Ban Release Throttle Lock (`release_ledger.json`): Blocks version bumps unless
    `policy_truth_registry.json` `schema_version` changed OR >= 7 days elapsed since last release.
"""
import argparse
import base64
import datetime
import hashlib
import io
import json
import os
import re
import stat
import sys
import tarfile
import zipfile
from pathlib import Path

PACKAGE_NAME = "civic-policy-deadlines"
PY_MODULE_NAME = "civic_policy_deadlines"
MAIN_ORIGIN = "https://civicpolicydesk.xyz"
GITHUB_REPO_URL = "https://github.com/yl124915300-dot/global-smb-tax-credits-2027"
THROTTLE_MIN_DAYS = 7

MIT_LICENSE_TEXT = """MIT License

Copyright (c) 2026 CivicPolicyDesk Open Policy Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

# Public-only curated display metadata mapped by active registry program ID.
# Contains 100% public program titles, headline caps, and 1-sentence public risk notes
# (zero internal form numbers, box numbers, notice codes, or paid templates).
PUBLIC_PROGRAM_CATALOG = {
    "us_ctc_eitc_hsa_2026": {
        "country_code": "US",
        "country_name": "United States",
        "program_name": "US 2026 Household Tax Credits (Child Tax Credit, EITC, Saver's Credit, Child Care Credit & HSA Deduction)",
        "max_benefit_headline": "Up to $2,200/child CTC + EITC + up to $2,000 Saver's Credit",
        "est_param": "2200",
        "public_risk_summary": "Mismatched W-2 wage withholding figures, missing prior-year recertification filings, or dependent tie-breaker errors can trigger 6-to-16-week automated IRS refund holds.",
    },
    "de_kfw458_bafa_2026": {
        "country_code": "DE",
        "country_name": "Germany",
        "program_name": "KfW 458 Heizungsfoerderung (up to 80% / max. 22,400 EUR on 28,000 EUR cap) & BAFA Einzelmassnahmen",
        "max_benefit_headline": "Up to 80% grant / max. 22,400 EUR",
        "est_param": "22400",
        "public_risk_summary": "Signing an unconditional contractor agreement before obtaining the mandatory pre-application confirmation ID and conditional effectiveness clause causes permanent grant disqualification.",
    },
    "de_estg_kiz_wohngeld_2026": {
        "country_code": "DE",
        "country_name": "Germany",
        "program_name": "German Household Energy Tax Bonus, Craftsman Deduction & Kinderzuschlag / Wohngeld Plus",
        "max_benefit_headline": "20% tax deduction + up to 292 EUR/month per child Kinderzuschlag",
        "est_param": "22400",
        "public_risk_summary": "Cash payments instead of bank transfers or double-claiming the same invoice alongside federal heating grants disqualifies the year-end tax deduction.",
    },
    "jp_mirai_eco_gx_2026": {
        "country_code": "JP",
        "country_name": "Japan",
        "program_name": "みらいエコ住宅2026 (GX志向型 125万円 / 長期優良住宅 80万円)",
        "max_benefit_headline": "最大 125万円 (第2期予算81%到達・早期終了警戒)",
        "est_param": "1250000",
        "public_risk_summary": "国のGX志向型(125万円)は東京都の東京ゼロエミ住宅(最大240万円)と原則として満額併用できません（契約・着工前の制度選択が必須）。",
    },
    "jp_tokyo_zero_emi_2026": {
        "country_code": "JP",
        "country_name": "Japan",
        "program_name": "東京ゼロエミ住宅 (最大240万円・2027年3月31日締切)",
        "max_benefit_headline": "最大 240万円 (+太陽光・蓄電池助成)",
        "est_param": "2400000",
        "public_risk_summary": "着工前の事前設計確認・申請が必須であり、国のGX125万円枠との単純な満額二重計上は認められません。",
    },
    "jp_furusato_zoyo_2026": {
        "country_code": "JP",
        "country_name": "Japan",
        "program_name": "ふるさと納税ワンストップ特例 (1/10必着) ＆ 住宅取得等資金贈与非課税 (12/31締切)",
        "max_benefit_headline": "贈与非課税 最大1,000万円 / ふるさと納税 自己負担2,000円",
        "est_param": "80000",
        "public_risk_summary": "6自治体以上への寄附や医療費控除・住宅ローン初年度確定申告との併用により、提出済みのワンストップ特例が全件自動無効化されます。",
    },
    "uk_bus_2026_2027": {
        "country_code": "UK",
        "country_name": "United Kingdom",
        "program_name": "UK Boiler Upgrade Scheme (£7,500 Standard / £9,000 Off-Gas-Grid Heat Pump Boost)",
        "max_benefit_headline": "£7,500 standard / £9,000 off-gas-grid voucher",
        "est_param": "3800",
        "public_risk_summary": "Commissioning work without an MCS-certified installer submitting the grant voucher application beforehand permanently voids eligibility.",
    },
    "uk_dwp_aa1a_pc1_hicbc_2026": {
        "country_code": "UK",
        "country_name": "United Kingdom",
        "program_name": "UK DWP Attendance Allowance, Pension Credit (3-Month Backdating) & Child Benefit High-Income Taper",
        "max_benefit_headline": "Up to £114.60/wk Attendance Allowance + £3,800+/yr Pension Credit gateway",
        "est_param": "3800",
        "public_risk_summary": "Over 40% of care allowance claims face refusal when applicants list medical diagnoses rather than concrete day-and-night care supervision frequency.",
    },
    "au_medicare_safety_net_2026": {
        "country_code": "AU",
        "country_name": "Australia",
        "program_name": "Australia Extended Medicare Safety Net (Dec 31 Calendar Reset -> Jan 1, 2027 Indexation)",
        "max_benefit_headline": "80% out-of-pocket rebate above $861.20 Concessional / $2,699.10 General threshold",
        "est_param": "3800",
        "public_risk_summary": "Household members are not automatically pooled for Safety Net thresholds — unregistered families forfeit 80% out-of-pocket rebates before the Dec 31 reset.",
    },
    "au_ccs_3day_2026": {
        "country_code": "AU",
        "country_name": "Australia",
        "program_name": "Australia 3-Day Child Care Subsidy (CCS) Guarantee & Annual Family Tax Benefit Balancing",
        "max_benefit_headline": "Up to 90% Child Care Subsidy (72-100 subsidised hrs/fortnight)",
        "est_param": "3800",
        "public_risk_summary": "Omitting recognized commute travel, study, or unpaid family business hours from the fortnightly activity declaration reduces subsidised hours by A$1,200-A$3,800/yr.",
    },
}

PAID_DELIVERY_LEAK_RE = re.compile(
    r"(?:12\s*Box-by-Box|Box-by-Box\s*Checklist|Musterklausel\s*§|Mandatory\s*Reconsideration\s*Letter\s*Template|申立書テンプレート)",
    re.I,
)


def bump_patch_semver(ver: str) -> str:
    parts = [int(x) if x.isdigit() else 0 for x in str(ver or "1.0.0").split(".")]
    while len(parts) < 3:
        parts.append(0)
    parts[2] += 1
    return f"{parts[0]}.{parts[1]}.{parts[2]}"


def resolve_release_version(out_dir: Path, registry_schema_ver: str, request_bump: bool) -> tuple:
    """Enforce the 7-day & schema_version anti-ban release throttle lock."""
    ledger_path = out_dir / "release_ledger.json"
    now_utc = datetime.datetime.utcnow()
    now_iso = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    if not ledger_path.exists():
        ledger = {
            "package_name": PACKAGE_NAME,
            "current_version": "1.0.0",
            "last_registry_schema_version": registry_schema_ver,
            "last_version_bump_at": now_iso,
            "throttle_min_days": THROTTLE_MIN_DAYS,
            "throttle_status": "INITIAL_BASELINE_1.0.0",
            "published_targets": {"npm": False, "pypi": False, "huggingface": False},
        }
        return "1.0.0", ledger, ledger_path

    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    cur_ver = str(ledger.get("current_version") or "1.0.0")
    last_schema = str(ledger.get("last_registry_schema_version") or "")
    last_bump_s = str(ledger.get("last_version_bump_at") or now_iso)
    try:
        last_dt = datetime.datetime.strptime(last_bump_s[:19], "%Y-%m-%dT%H:%M:%S")
    except Exception:
        last_dt = now_utc
    elapsed_days = (now_utc - last_dt).total_seconds() / 86400.0

    if not request_bump:
        ledger["throttle_status"] = f"LOCKED_REBUILD_SAME_VERSION ({cur_ver})"
        return cur_ver, ledger, ledger_path

    schema_changed = (registry_schema_ver != last_schema)
    cooldown_passed = (elapsed_days >= THROTTLE_MIN_DAYS)
    if schema_changed or cooldown_passed:
        new_ver = bump_patch_semver(cur_ver)
        reason = "REGISTRY_SCHEMA_CHANGED" if schema_changed else f"COOLDOWN_{elapsed_days:.1f}D_PASSED"
        ledger["current_version"] = new_ver
        ledger["last_registry_schema_version"] = registry_schema_ver
        ledger["last_version_bump_at"] = now_iso
        ledger["throttle_status"] = f"BUMPED_TO_{new_ver} ({reason})"
        return new_ver, ledger, ledger_path

    remaining = max(0.1, THROTTLE_MIN_DAYS - elapsed_days)
    ledger["throttle_status"] = (
        f"THROTTLED_NO_BUMP (schema {registry_schema_ver} unchanged & {remaining:.1f}d left in 7d anti-spam lock)"
    )
    return cur_ver, ledger, ledger_path


def compile_public_records(registry: dict, ref_tag: str) -> list:
    records = []
    schema_ver = str(registry.get("schema_version") or "2026-12-18.1")
    verified_date = str(registry.get("last_verified_date") or "2026-12-18")
    countries = registry.get("countries") or {}

    for cc_key in ("us", "de", "jp", "uk", "au"):
        cinfo = countries.get(cc_key) or {}
        for prog in (cinfo.get("programs") or []):
            if str(prog.get("status", "")).lower() != "active" or prog.get("auto_frozen"):
                continue
            pid = str(prog.get("id") or "")
            pub = PUBLIC_PROGRAM_CATALOG.get(pid)
            if not pub:
                continue
            cc_low = pub["country_code"].lower()
            records.append({
                "program_id": pid,
                "country_code": pub["country_code"],
                "country_name": pub["country_name"],
                "program_name": pub["program_name"],
                "max_benefit_headline": pub["max_benefit_headline"],
                "statutory_deadline": str(prog.get("sunset_date") or ""),
                "official_portal_url": str(prog.get("official_url") or ""),
                "public_risk_summary": pub["public_risk_summary"],
                "calculator_url": f"{MAIN_ORIGIN}/citizen/{cc_low}?ref={ref_tag}&est={pub['est_param']}",
                "last_verified_date": verified_date,
                "schema_version": schema_ver,
                "disclaimer": "Official government applications are always 100% free on official portals.",
            })
    return records


def build_npm_package(npm_dir: Path, version: str, records: list) -> list:
    (npm_dir / "bin").mkdir(parents=True, exist_ok=True)
    (npm_dir / "data").mkdir(parents=True, exist_ok=True)
    (npm_dir / "dist").mkdir(parents=True, exist_ok=True)

    pkg_json = {
        "name": PACKAGE_NAME,
        "version": version,
        "description": "Zero-dependency 2026-2027 statutory household tax credit & subsidy deadline reference + countdown CLI (US, DE, JP, UK, AU).",
        "main": "./index.js",
        "bin": {
            PACKAGE_NAME: "./bin/cli.js"
        },
        "files": [
            "index.js",
            "bin/cli.js",
            "data/deadlines.json",
            "README.md",
            "LICENSE"
        ],
        "scripts": {
            "test": "node ./bin/cli.js us"
        },
        "keywords": [
            "tax-credits",
            "subsidies",
            "deadlines",
            "civic-tech",
            "public-policy",
            "kfw-458",
            "furusato",
            "medicare-safety-net",
            "boiler-upgrade-scheme",
            "irs"
        ],
        "author": "CivicPolicyDesk Open Policy Contributors",
        "license": "MIT",
        "repository": {
            "type": "git",
            "url": f"git+{GITHUB_REPO_URL}.git"
        },
        "homepage": f"{MAIN_ORIGIN}/?ref=npm_pkg"
    }

    data_json_str = json.dumps(records, indent=2, ensure_ascii=False) + "\n"

    # Portable ES6 core logic (works in Node.js AND testable directly in Apple JavaScriptCore jsc!)
    index_js = f"""'use strict';

var DEADLINES_DATA = {json.dumps(records, ensure_ascii=False, indent=2)};

function listCountries() {{
  return ['US', 'DE', 'JP', 'UK', 'AU'];
}}

function getDeadlines(countryCode) {{
  if (!countryCode || String(countryCode).toUpperCase() === 'ALL') {{
    return DEADLINES_DATA.slice();
  }}
  var target = String(countryCode).trim().toUpperCase();
  if (target === 'GB') target = 'UK';
  return DEADLINES_DATA.filter(function (item) {{
    return item.country_code === target;
  }});
}}

function daysRemaining(deadlineIso, todayIso) {{
  var base = todayIso ? new Date(todayIso + 'T00:00:00Z') : new Date();
  var todayUtc = Date.UTC(base.getUTCFullYear(), base.getUTCMonth(), base.getUTCDate());
  var parts = String(deadlineIso || '').split('-');
  if (parts.length < 3) return null;
  var dueUtc = Date.UTC(parseInt(parts[0], 10), parseInt(parts[1], 10) - 1, parseInt(parts[2], 10));
  return Math.round((dueUtc - todayUtc) / 86400000);
}}

function formatDeadlineTable(countryCode, todayIso) {{
  var rows = getDeadlines(countryCode);
  if (!rows.length) {{
    return 'No active programs found for country "' + countryCode + '". Supported: us, de, jp, uk, au.';
  }}
  var lines = [];
  lines.push('==============================================================================');
  lines.push('  CIVIC POLICY DEADLINES (2026-2027 VERIFIED STATUTORY CUTOFFS)');
  lines.push('==============================================================================');
  for (var i = 0; i < rows.length; i++) {{
    var r = rows[i];
    var dLeft = daysRemaining(r.statutory_deadline, todayIso);
    var badge = dLeft === null ? 'ACTIVE' : (dLeft >= 0 ? (dLeft + ' days left') : 'ROLLOVER WINDOW');
    lines.push('');
    lines.push('[' + r.country_code + '] ' + r.program_name);
    lines.push('  • Statutory Cutoff : ' + r.statutory_deadline + ' (' + badge + ')');
    lines.push('  • Max Headline Cap : ' + r.max_benefit_headline);
    lines.push('  • Key Public Risk  : ' + r.public_risk_summary);
    lines.push('  • 3-Sec Calculator : ' + r.calculator_url);
    lines.push('  • Official Portal  : ' + r.official_portal_url + ' (Official filing is 100% FREE)');
  }}
  lines.push('');
  lines.push('------------------------------------------------------------------------------');
  lines.push('Note: Official government portals are always FREE. Independent reference data.');
  lines.push('==============================================================================');
  return lines.join('\\n');
}}

if (typeof module !== 'undefined' && module.exports) {{
  module.exports = {{
    DEADLINES_DATA: DEADLINES_DATA,
    listCountries: listCountries,
    getDeadlines: getDeadlines,
    daysRemaining: daysRemaining,
    formatDeadlineTable: formatDeadlineTable
  }};
}}
"""

    cli_js = """#!/usr/bin/env node
'use strict';

var api = require('../index.js');
var args = process.argv.slice(2);

if (args.indexOf('--help') !== -1 || args.indexOf('-h') !== -1) {
  console.log('Usage: npx civic-policy-deadlines [us|de|jp|uk|au|all] [--json]');
  process.exit(0);
}

var asJson = args.indexOf('--json') !== -1;
var ccArg = 'ALL';
for (var i = 0; i < args.length; i++) {
  if (args[i].indexOf('-') !== 0) {
    ccArg = args[i];
    break;
  }
}

if (asJson) {
  console.log(JSON.stringify(api.getDeadlines(ccArg), null, 2));
} else {
  console.log(api.formatDeadlineTable(ccArg));
}
"""

    readme_md = f"""# {PACKAGE_NAME}

Zero-dependency **2026–2027 statutory household tax credit & subsidy deadline reference** and instant terminal countdown table covering **United States (`US`), Germany (`DE`), Japan (`JP`), United Kingdom (`UK`), and Australia (`AU`)**.

## Instant CLI Usage (`npx`)

```bash
# View all 5 countries' active statutory cutoffs & live countdowns
npx {PACKAGE_NAME}

# Filter by country code (us | de | jp | uk | au)
npx {PACKAGE_NAME} us
npx {PACKAGE_NAME} de
npx {PACKAGE_NAME} jp

# Output raw structured JSON for scripts / AI agents
npx {PACKAGE_NAME} de --json
```

## JavaScript / TypeScript API

```js
const {{ getDeadlines, daysRemaining, formatDeadlineTable }} = require('{PACKAGE_NAME}');

console.log(getDeadlines('DE'));
console.log(formatDeadlineTable('US'));
```

## Free 3-Second Browser Self-Check Calculators (Zero Signup)

- **US Household Tax Credits (2026)**: [{MAIN_ORIGIN}/citizen/us]({MAIN_ORIGIN}/citizen/us?ref=npm_pkg&est=2200)
- **Germany KfW 458 (80% / 22,400 EUR) & BAFA**: [{MAIN_ORIGIN}/citizen/de]({MAIN_ORIGIN}/citizen/de?ref=npm_pkg&est=22400)
- **Japan みらいエコ住宅2026 / 東京ゼロエミ / ふるさと納税**: [{MAIN_ORIGIN}/citizen/jp]({MAIN_ORIGIN}/citizen/jp?ref=npm_pkg&est=2400000)
- **UK Boiler Upgrade (£9,000 Off-Gas) & DWP Backdating**: [{MAIN_ORIGIN}/citizen/uk]({MAIN_ORIGIN}/citizen/uk?ref=npm_pkg&est=3800)
- **Australia Medicare Safety Net & 3-Day CCS**: [{MAIN_ORIGIN}/citizen/au]({MAIN_ORIGIN}/citizen/au?ref=npm_pkg&est=3800)

## Compliance & Open Data Notice

Official government benefit and tax credit applications are **always 100% FREE** on official government portals (`irs.gov`, `kfw.de`, `nta.go.jp`, `gov.uk`, `servicesaustralia.gov.au`). Licensed under MIT.
"""

    written = []
    files_map = {
        npm_dir / "package.json": json.dumps(pkg_json, indent=2, ensure_ascii=False) + "\n",
        npm_dir / "data" / "deadlines.json": data_json_str,
        npm_dir / "index.js": index_js,
        npm_dir / "bin" / "cli.js": cli_js,
        npm_dir / "README.md": readme_md,
        npm_dir / "LICENSE": MIT_LICENSE_TEXT,
    }
    for fp, content in files_map.items():
        fp.write_text(content, encoding="utf-8")
        written.append(fp)

    cli_path = npm_dir / "bin" / "cli.js"
    cli_path.chmod(cli_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    # Pre-pack standard npm tarball `package/...` into dist/civic-policy-deadlines-<ver>.tgz
    tgz_path = npm_dir / "dist" / f"{PACKAGE_NAME}-{version}.tgz"
    with tarfile.open(tgz_path, "w:gz") as tf:
        for rel in ["package.json", "index.js", "bin/cli.js", "data/deadlines.json", "README.md", "LICENSE"]:
            tf.add(npm_dir / rel, arcname=f"package/{rel}")

    return written


def build_pypi_package(pypi_dir: Path, version: str, records: list) -> list:
    mod_dir = pypi_dir / PY_MODULE_NAME
    dist_dir = pypi_dir / "dist"
    mod_dir.mkdir(parents=True, exist_ok=True)
    dist_dir.mkdir(parents=True, exist_ok=True)

    pyproject_toml = f"""[build-system]
requires = ["setuptools>=61.0"]
build-backend = "setuptools.build_meta"

[project]
name = "{PACKAGE_NAME}"
version = "{version}"
description = "Zero-dependency 2026-2027 statutory household tax credit and subsidy deadline reference & CLI (US, DE, JP, UK, AU)."
readme = "README.md"
license = {{text = "MIT"}}
requires-python = ">=3.8"
authors = [
  {{name = "CivicPolicyDesk Open Policy Contributors"}}
]
keywords = ["tax-credits", "subsidies", "deadlines", "civic-tech", "public-policy", "kfw-458", "furusato", "irs"]
classifiers = [
  "Development Status :: 5 - Production/Stable",
  "Intended Audience :: Developers",
  "Intended Audience :: Financial and Insurance Industry",
  "License :: OSI Approved :: MIT License",
  "Programming Language :: Python :: 3",
  "Topic :: Office/Business :: Financial"
]
dependencies = []

[project.urls]
Homepage = "{MAIN_ORIGIN}/?ref=pypi_pkg"
Repository = "{GITHUB_REPO_URL}"

[project.scripts]
{PACKAGE_NAME} = "{PY_MODULE_NAME}.cli:main"

[tool.setuptools.package-data]
{PY_MODULE_NAME} = ["deadlines.json"]
"""

    init_py = f'''"""Zero-dependency 2026-2027 statutory household tax credit & subsidy deadline dataset."""
import datetime
import json
from pathlib import Path
from typing import List, Optional

__version__ = "{version}"

_DATA_PATH = Path(__file__).resolve().parent / "deadlines.json"
DEADLINES_DATA: List[dict] = json.loads(_DATA_PATH.read_text(encoding="utf-8"))


def list_countries() -> List[str]:
    return ["US", "DE", "JP", "UK", "AU"]


def get_deadlines(country_code: Optional[str] = None) -> List[dict]:
    if not country_code or str(country_code).strip().upper() == "ALL":
        return list(DEADLINES_DATA)
    target = str(country_code).strip().upper()
    if target == "GB":
        target = "UK"
    return [row for row in DEADLINES_DATA if row["country_code"] == target]


def days_remaining(statutory_deadline: str, today: Optional[datetime.date] = None) -> Optional[int]:
    ref = today or datetime.date.today()
    try:
        due = datetime.date.fromisoformat(str(statutory_deadline)[:10])
        return (due - ref).days
    except Exception:
        return None


def format_deadline_table(country_code: Optional[str] = None, today: Optional[datetime.date] = None) -> str:
    rows = get_deadlines(country_code)
    if not rows:
        return f'No active programs found for country "{{country_code}}". Supported: us, de, jp, uk, au.'
    lines = [
        "=" * 78,
        "  CIVIC POLICY DEADLINES (2026-2027 VERIFIED STATUTORY CUTOFFS)",
        "=" * 78,
    ]
    for r in rows:
        d_left = days_remaining(r["statutory_deadline"], today=today)
        badge = "ACTIVE" if d_left is None else (f"{{d_left}} days left" if d_left >= 0 else "ROLLOVER WINDOW")
        lines.extend([
            "",
            f"[{{r['country_code']}}] {{r['program_name']}}",
            f"  • Statutory Cutoff : {{r['statutory_deadline']}} ({{badge}})",
            f"  • Max Headline Cap : {{r['max_benefit_headline']}}",
            f"  • Key Public Risk  : {{r['public_risk_summary']}}",
            f"  • 3-Sec Calculator : {{r['calculator_url']}}",
            f"  • Official Portal  : {{r['official_portal_url']}} (Official filing is 100% FREE)",
        ])
    lines.extend([
        "",
        "-" * 78,
        "Note: Official government portals are always FREE. Independent reference data.",
        "=" * 78,
    ])
    return "\\n".join(lines)
'''

    cli_py = f"""\"\"\"CLI entrypoint for {PACKAGE_NAME}.\"\"\"
import argparse
import json
import sys
from . import format_deadline_table, get_deadlines


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="2026-2027 statutory household tax credit & subsidy deadlines CLI")
    ap.add_argument("country", nargs="?", default="ALL", help="Country code: us, de, jp, uk, au, or all")
    ap.add_argument("--json", action="store_true", help="Output structured JSON")
    args = ap.parse_args(argv)
    if args.json:
        print(json.dumps(get_deadlines(args.country), indent=2, ensure_ascii=False))
    else:
        print(format_deadline_table(args.country))
    return 0


if __name__ == "__main__":
    sys.exit(main())
"""

    main_py = "import sys\nfrom .cli import main\n\nif __name__ == '__main__':\n    sys.exit(main())\n"

    readme_md = f"""# {PACKAGE_NAME}

Zero-dependency Python library & CLI for **2026–2027 statutory household tax credit & subsidy deadlines** across **US, Germany (`DE`), Japan (`JP`), United Kingdom (`UK`), and Australia (`AU`)**.

## Installation & CLI

```bash
pip install {PACKAGE_NAME}

# Print live countdown table in terminal
{PACKAGE_NAME}
{PACKAGE_NAME} us
{PACKAGE_NAME} de --json
```

## Python API (Zero Dependencies)

```python
from {PY_MODULE_NAME} import get_deadlines, format_deadline_table

for item in get_deadlines("DE"):
    print(item["program_name"], item["statutory_deadline"], item["calculator_url"])

print(format_deadline_table("JP"))
```

## Free 3-Second Browser Calculators (Zero Signup)

- **US Household Tax Credits (2026)**: {MAIN_ORIGIN}/citizen/us?ref=pypi_pkg&est=2200
- **Germany KfW 458 (80% / 22,400 EUR) & BAFA**: {MAIN_ORIGIN}/citizen/de?ref=pypi_pkg&est=22400
- **Japan みらいエコ住宅2026 / 東京ゼロエミ / ふるさと納税**: {MAIN_ORIGIN}/citizen/jp?ref=pypi_pkg&est=2400000
- **UK Boiler Upgrade (£9,000 Off-Gas) & DWP Backdating**: {MAIN_ORIGIN}/citizen/uk?ref=pypi_pkg&est=3800
- **Australia Medicare Safety Net & 3-Day CCS**: {MAIN_ORIGIN}/citizen/au?ref=pypi_pkg&est=3800

## Compliance Notice

Official government portals are always **100% FREE**. Independent MIT-licensed public deadline reference package.
"""

    data_json_str = json.dumps(records, indent=2, ensure_ascii=False) + "\n"

    files_map = {
        pypi_dir / "pyproject.toml": pyproject_toml,
        pypi_dir / "README.md": readme_md,
        pypi_dir / "LICENSE": MIT_LICENSE_TEXT,
        mod_dir / "__init__.py": init_py,
        mod_dir / "cli.py": cli_py,
        mod_dir / "__main__.py": main_py,
        mod_dir / "deadlines.json": data_json_str,
    }
    written = []
    for fp, content in files_map.items():
        fp.write_text(content, encoding="utf-8")
        written.append(fp)

    # Build deterministic PEP 427 pure-Python Wheel (.whl) & sdist (.tar.gz) using stdlib only!
    dist_info = f"{PY_MODULE_NAME}-{version}.dist-info"
    metadata_txt = (
        "Metadata-Version: 2.1\n"
        f"Name: {PACKAGE_NAME}\n"
        f"Version: {version}\n"
        "Summary: Zero-dependency 2026-2027 statutory household tax credit and subsidy deadline reference & CLI (US, DE, JP, UK, AU).\n"
        f"Home-page: {MAIN_ORIGIN}/?ref=pypi_pkg\n"
        "Author: CivicPolicyDesk Open Policy Contributors\n"
        "License: MIT\n"
        "Keywords: tax-credits,subsidies,deadlines,civic-tech,public-policy,kfw-458,furusato,irs\n"
        "Classifier: License :: OSI Approved :: MIT License\n"
        "Classifier: Programming Language :: Python :: 3\n"
        "Requires-Python: >=3.8\n"
        "Description-Content-Type: text/markdown\n\n"
        + readme_md
    )
    wheel_txt = (
        "Wheel-Version: 1.0\n"
        "Generator: civic-policy-stdlib-builder (1.0)\n"
        "Root-Is-Purelib: true\n"
        "Tag: py3-none-any\n"
    )
    entry_points_txt = f"[console_scripts]\n{PACKAGE_NAME} = {PY_MODULE_NAME}.cli:main\n"

    whl_entries = [
        (f"{PY_MODULE_NAME}/__init__.py", init_py.encode("utf-8")),
        (f"{PY_MODULE_NAME}/cli.py", cli_py.encode("utf-8")),
        (f"{PY_MODULE_NAME}/__main__.py", main_py.encode("utf-8")),
        (f"{PY_MODULE_NAME}/deadlines.json", data_json_str.encode("utf-8")),
        (f"{dist_info}/METADATA", metadata_txt.encode("utf-8")),
        (f"{dist_info}/WHEEL", wheel_txt.encode("utf-8")),
        (f"{dist_info}/entry_points.txt", entry_points_txt.encode("utf-8")),
        (f"{dist_info}/LICENSE", MIT_LICENSE_TEXT.encode("utf-8")),
    ]
    record_lines = []
    for arc, raw in whl_entries:
        digest = base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).decode("ascii").rstrip("=")
        record_lines.append(f"{arc},sha256={digest},{len(raw)}")
    record_lines.append(f"{dist_info}/RECORD,,")
    record_bytes = ("\n".join(record_lines) + "\n").encode("utf-8")

    whl_path = dist_dir / f"{PY_MODULE_NAME}-{version}-py3-none-any.whl"
    with zipfile.ZipFile(whl_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for arc, raw in whl_entries:
            zf.writestr(arc, raw)
        zf.writestr(f"{dist_info}/RECORD", record_bytes)

    sdist_root = f"{PY_MODULE_NAME}-{version}"
    sdist_path = dist_dir / f"{PY_MODULE_NAME}-{version}.tar.gz"
    with tarfile.open(sdist_path, "w:gz") as tf:
        for rel in [
            "pyproject.toml",
            "README.md",
            "LICENSE",
            f"{PY_MODULE_NAME}/__init__.py",
            f"{PY_MODULE_NAME}/cli.py",
            f"{PY_MODULE_NAME}/__main__.py",
            f"{PY_MODULE_NAME}/deadlines.json",
        ]:
            tf.add(pypi_dir / rel, arcname=f"{sdist_root}/{rel}")
        pkg_info_bytes = metadata_txt.encode("utf-8")
        ti = tarfile.TarInfo(name=f"{sdist_root}/PKG-INFO")
        ti.size = len(pkg_info_bytes)
        tf.addfile(ti, io.BytesIO(pkg_info_bytes))

    return written


def build_hf_dataset(hf_dir: Path, version: str, records: list) -> list:
    data_dir = hf_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    jsonl_str = "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n"
    json_str = json.dumps(records, indent=2, ensure_ascii=False) + "\n"

    readme_md = f"""---
license: mit
task_categories:
  - question-answering
  - text-retrieval
language:
  - en
  - de
  - ja
tags:
  - public-policy
  - tax-credits
  - household-subsidies
  - statutory-deadlines
  - rag
  - civic-tech
pretty_name: Global Household Tax Credit & Subsidy Statutory Deadlines (2026-2027)
size_categories:
  - n<1K
configs:
  - config_name: default
    data_files:
      - split: train
        path: data/deadlines.jsonl
---

# Global Household Tax Credit & Subsidy Statutory Deadlines (2026–2027) — v{version}

Clean, RAG-ready structured dataset of active **2026–2027 statutory household tax credit, energy grant, and family benefit deadlines** across **5 jurisdictions (`US`, `DE`, `JP`, `UK`, `AU`)**, maintained for LLM grounding, AI assistants, and civic-tech applications.

## Dataset Schema (`data/deadlines.jsonl`)

| Field | Type | Description |
| :--- | :--- | :--- |
| `program_id` | `string` | Stable canonical program identifier |
| `country_code` | `string` | ISO country code (`US`, `DE`, `JP`, `UK`, `AU`) |
| `country_name` | `string` | Full jurisdiction name |
| `program_name` | `string` | Active public statutory program name |
| `max_benefit_headline` | `string` | Verified maximum statutory grant / tax credit headline cap |
| `statutory_deadline` | `string` | ISO-8601 hard cutoff or tax-year reset date (`YYYY-MM-DD`) |
| `official_portal_url` | `string` | Direct official government agency portal URL |
| `public_risk_summary` | `string` | Concise 1-sentence public disqualification / delay risk warning |
| `calculator_url` | `string` | Free zero-signup interactive 3-second household eligibility estimator |
| `last_verified_date` | `string` | Date verified against official agency publications |

## Interactive Zero-Signup Household Estimators

- **United States (`US`)**: {MAIN_ORIGIN}/citizen/us?ref=hf_dataset&est=2200
- **Germany (`DE`)**: {MAIN_ORIGIN}/citizen/de?ref=hf_dataset&est=22400
- **Japan (`JP`)**: {MAIN_ORIGIN}/citizen/jp?ref=hf_dataset&est=2400000
- **United Kingdom (`UK`)**: {MAIN_ORIGIN}/citizen/uk?ref=hf_dataset&est=3800
- **Australia (`AU`)**: {MAIN_ORIGIN}/citizen/au?ref=hf_dataset&est=3800

## Quick Load with HuggingFace `datasets` or `pandas`

```python
import pandas as pd

df = pd.read_json("hf://datasets/civicpolicydesk/{PACKAGE_NAME}/data/deadlines.jsonl", lines=True)
print(df[["country_code", "program_name", "statutory_deadline", "max_benefit_headline"]])
```

## Compliance & Public Portal Disclaimer

Official government tax credit and benefit applications are **always 100% FREE** on official government portals. This dataset is an independent MIT-licensed public policy reference resource.
"""

    files_map = {
        hf_dir / "README.md": readme_md,
        hf_dir / "LICENSE": MIT_LICENSE_TEXT,
        data_dir / "deadlines.jsonl": jsonl_str,
        data_dir / "deadlines.json": json_str,
    }
    written = []
    for fp, content in files_map.items():
        fp.write_text(content, encoding="utf-8")
        written.append(fp)
    return written


def audit_generated_files(files: list, repo_dir: Path) -> dict:
    """Enforce zero legacy banned terms AND zero F12/paid-delivery leaks across EVERY generated file."""
    sys.path.insert(0, str(repo_dir / "scripts"))
    import jarvis_self_audit as jsa

    ban_patterns = list(jsa.CONSTITUTIONAL_BAN_PATTERNS) + jsa.load_registry_banlist(repo_dir)
    violations = []

    for fp in files:
        txt = fp.read_text(encoding="utf-8")
        file_hits = []
        for label, rx in ban_patterns:
            m = rx.search(txt)
            if m:
                file_hits.append(f"banned_legacy({label}:{m.group(0)})")
        f12 = jsa.F12_LOCKED_CODES_RE.findall(txt)
        if f12:
            file_hits.append(f"f12_locked_code({list(dict.fromkeys(f12))[:3]})")
        paid_hit = PAID_DELIVERY_LEAK_RE.findall(txt)
        if paid_hit:
            file_hits.append(f"paid_template_leak({paid_hit[:2]})")
        if file_hits:
            violations.append({"file": str(fp), "hits": file_hits})

    return {
        "ok": len(violations) == 0,
        "files_scanned": len(files),
        "violations": violations,
    }


def main():
    ap = argparse.ArgumentParser(description="Build npm / PyPI / HuggingFace open-source bait packages")
    ap.add_argument("--repo-dir", default=".")
    ap.add_argument(
        "--out-dir",
        default="",
        help="Output root for oss_packages (defaults to ../../syndicate_kits/oss_packages)",
    )
    ap.add_argument("--bump-version", action="store_true", help="Request semver patch bump (subject to 7d throttle lock)")
    args = ap.parse_args()

    repo_dir = Path(args.repo_dir).resolve()
    out_dir = Path(args.out_dir).resolve() if args.out_dir else (repo_dir.parent.parent / "syndicate_kits" / "oss_packages").resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    reg_path = repo_dir / "state" / "policy_truth_registry.json"
    registry = json.loads(reg_path.read_text(encoding="utf-8"))
    schema_ver = str(registry.get("schema_version") or "2026-12-18.1")

    version, ledger, ledger_path = resolve_release_version(out_dir, schema_ver, request_bump=args.bump_version)

    npm_records = compile_public_records(registry, ref_tag="npm_pkg")
    pypi_records = compile_public_records(registry, ref_tag="pypi_pkg")
    hf_records = compile_public_records(registry, ref_tag="hf_dataset")

    written_files = []
    written_files.extend(build_npm_package(out_dir / "npm", version, npm_records))
    written_files.extend(build_pypi_package(out_dir / "pypi", version, pypi_records))
    written_files.extend(build_hf_dataset(out_dir / "huggingface", version, hf_records))

    audit = audit_generated_files(written_files, repo_dir)
    if not audit["ok"]:
        print(json.dumps({"ok": False, "error": "ANTI_FREELOADER_OR_TRUTH_LEAK_DETECTED", "audit": audit}, indent=2, ensure_ascii=False))
        sys.exit(1)

    ledger["last_built_at"] = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    ledger["active_programs_exported"] = len(npm_records)
    ledger["leak_audit"] = audit
    ledger_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({
        "ok": True,
        "package_name": PACKAGE_NAME,
        "version": version,
        "throttle_status": ledger["throttle_status"],
        "active_programs_exported": len(npm_records),
        "out_dir": str(out_dir),
        "artifacts": {
            "npm_tarball": str(out_dir / "npm" / "dist" / f"{PACKAGE_NAME}-{version}.tgz"),
            "pypi_wheel": str(out_dir / "pypi" / "dist" / f"{PY_MODULE_NAME}-{version}-py3-none-any.whl"),
            "pypi_sdist": str(out_dir / "pypi" / "dist" / f"{PY_MODULE_NAME}-{version}.tar.gz"),
            "hf_jsonl": str(out_dir / "huggingface" / "data" / "deadlines.jsonl"),
        },
        "leak_audit": audit,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
