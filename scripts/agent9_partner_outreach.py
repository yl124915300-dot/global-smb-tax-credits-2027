#!/usr/bin/env python3
"""
Agent 9: Global B2B2C Practitioner Widget Distribution Outreach Officer
=======================================================================
Discovers grassroots independent practitioners across 6 countries:
  - DE: Independent Energieberater / Heizungsbau / Familienberatung
  - JP: Independent FP (ファイナンシャルプランナー) & 工務店ブログ
  - US: Independent Enrolled Agents (EA) & Bookkeepers
  - UK: Independent Welfare & Benefits Advisors
  - CA: Independent Tax Preparers & Bookkeepers
  - AU: Independent Tax / Family Finance Advisors

Strict Compliance & Safety Guardrails:
  * Publicly published business contact emails ONLY (zero personal webmail domains).
  * Live Cloudflare DoH MX verification before queuing or contacting.
  * Independent daily cap <= 15 emails/day (separate from Agent-7 library outreach).
  * Calm, value-first B2B2C offer: 1-line FREE embeddable 3-second calculator widget
    (<script src="https://a2a.civicpolicydesk.xyz/widget.js" data-country="CC"></script>)
    with clear independent disclaimer and 1-click opt-out.
  * Persists state to `state/agent9_partner_ledger.json` for 6h boss ntfy reporting.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import smtplib
import ssl
import subprocess
import urllib.parse
from email.message import EmailMessage
from pathlib import Path

DAILY_PARTNER_CAP = 15
WIDGET_SRC = "https://a2a.civicpolicydesk.xyz/widget.js"
MAIN_ORIGIN = "https://civicpolicydesk.xyz"
PARTNER_GUIDE_URL = "https://yl124915300-dot.github.io/global-smb-tax-credits-2027/embed-partner.html"

PERSONAL_DOMAINS = {
    "gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "live.com.au",
    "yahoo.com", "yahoo.co.jp", "yahoo.co.uk", "icloud.com", "me.com", "mac.com",
    "proton.me", "protonmail.com", "posteo.de", "gmx.de", "gmx.net", "web.de", "t-online.de",
    "aol.com", "msn.com", "comcast.net", "att.net", "verizon.net", "qq.com", "163.com",
}
BAD_PREFIXES = (
    "noreply", "no-reply", "donotreply", "privacy@", "dpo@", "abuse@", "postmaster@",
    "webmaster@", "legal@", "dmca@", "security@", "billing@", "invoices@", "sample@", "example@",
)
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

PARTNER_QUERIES = [
    ("us", "independent enrolled agent tax preparation blog contact"),
    ("us", "small business bookkeeper 1099 self employed resources"),
    ("ca", "independent tax preparer canada child benefit rrsp blog"),
    ("uk", "independent welfare benefits adviser uk contact"),
    ("au", "independent tax agent work from home deductions australia blog"),
    ("de", "unabhaengiger energieberater kfw 458 kontakt"),
    ("jp", "独立系ファイナンシャルプランナー 医療費控除 育休 お問い合わせ"),
]


def doh_has_mx(domain: str) -> bool:
    try:
        url = f"https://cloudflare-dns.com/dns-query?name={urllib.parse.quote(domain)}&type=MX"
        cp = subprocess.run(
            ["/usr/bin/curl", "-4", "-sS", "--max-time", "6", "-H", "accept: application/dns-json", url],
            capture_output=True, text=True, timeout=8,
        )
        if cp.returncode == 0 and cp.stdout.strip().startswith("{"):
            data = json.loads(cp.stdout)
            return bool(data.get("Status") == 0 and data.get("Answer"))
    except Exception:
        pass
    return False


def is_valid_business_email(email: str) -> bool:
    em = str(email or "").strip().lower()
    if not em or "@" not in em or len(em) > 120:
        return False
    if any(em.startswith(p) for p in BAD_PREFIXES):
        return False
    dom = em.split("@", 1)[1]
    if dom in PERSONAL_DOMAINS or dom.endswith((".gov", ".edu", ".mil", ".png", ".jpg")):
        return False
    if any(bad in dom for bad in ("example.", "wixpress.", "sentry.", "google.", "facebook.")):
        return False
    return True


def harvest_ddg_partner_urls(query: str, max_urls: int = 4) -> list[str]:
    try:
        u = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query)
        cp = subprocess.run(
            [
                "/usr/bin/curl", "-4", "-sSL", "--max-time", "8",
                "-A", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                u,
            ],
            capture_output=True, text=True, timeout=10,
        )
        urls = []
        for m in re.finditer(r'uddg=([^"&]+)', cp.stdout):
            target = urllib.parse.unquote(m.group(1))
            if target.startswith("http") and not any(b in target.lower() for b in ("duckduckgo", "youtube", "facebook", "linkedin", "reddit", "wikipedia", "gov.", ".gov")):
                if target not in urls:
                    urls.append(target)
            if len(urls) >= max_urls:
                break
        return urls
    except Exception:
        return []


def extract_email_from_page(url: str) -> str:
    try:
        cp = subprocess.run(
            [
                "/usr/bin/curl", "-4", "-sSL", "--max-time", "7",
                "-A", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                url,
            ],
            capture_output=True, text=True, timeout=9,
        )
        for em in EMAIL_RE.findall(cp.stdout[:120000]):
            if is_valid_business_email(em):
                return em.lower()
    except Exception:
        pass
    return ""


def build_partner_widget_email(cc: str, domain: str, guide_url: str = "") -> tuple[str, str]:
    cc_u = cc.upper()
    snippet = f'<script src="{WIDGET_SRC}" data-country="{cc_u}" data-mode="b2c" data-ref="partner_{domain}"></script>'
    guide_line = f"\n最新解説ガイド：{guide_url}" if (guide_url and cc == "jp") else (f"\nAktueller Leitfaden: {guide_url}" if (guide_url and cc == "de") else (f"\nLatest step-by-step guide: {guide_url}" if guide_url else ""))
    if cc == "jp":
        subj = "【無料ツール連携のご提案】貴社サイト向け 3秒公的給付・控除シミュレーター埋込ウィジェット"
        body = (
            f"{domain} ご担当者様\n\n"
            "個人世帯向け公的制度シミュレーター CivicPolicyDesk よりご連絡申し上げます。\n"
            "住宅補助・ふるさと納税・育休手取り10割・医療費控除の3秒無料試算ウィジェットを、"
            "貴社ブログ・お客様向けページに1行で無料設置いただけます（登録不要・広告なし）：\n\n"
            f"  {snippet}\n\n"
            f"パートナー設置ガイド（6か国語・プレビュー付）：{PARTNER_GUIDE_URL}{guide_line}\n"
            f"デモ確認：{MAIN_ORIGIN}/citizen/jp\n"
            "※公的窓口への申請自体はすべて100%無料です。今後このようなご案内が不要な場合は「配信停止」とご返信ください。"
        )
        return subj, body
    if cc == "de":
        subj = "Kostenloses 3-Sek.-Förderrechner-Widget (KfW 458 / Elterngeld / Wohngeld) für Ihre Website"
        body = (
            f"Guten Tag liebes Team von {domain},\n\n"
            "für Ihre Kunden-Informationsseite bieten wir ein kostenfreies, werbefreies 3-Sekunden-Rechner-Widget "
            "(KfW 458 80 %/22.400 €, Elterngeld & Wohngeld Plus) zur einfachen Einbindung per 1-Zeilen-Code:\n\n"
            f"  {snippet}\n\n"
            f"Partner-Einbindungsguide & Vorschau: {PARTNER_GUIDE_URL}{guide_line}\n"
            f"Live-Vorschau: {MAIN_ORIGIN}/citizen/de\n"
            "Hinweis: Offizielle Behördenanträge sind immer 100 % kostenlos. Für eine Abmeldung genügt eine kurze Antwort mit 'Abmelden'."
        )
        return subj, body
    subj = f"Free 1-Line 3-Second {cc_u} Tax & Benefit Estimator Widget for {domain} Clients"
    body = (
        f"Hello {domain} team,\n\n"
        f"We built a zero-signup, ad-free 3-second {cc_u} 2026/2027 statutory benefit & tax-credit estimator "
        f"(covering core credits, life-event programs & administrative filing) that independent practitioners can embed free with 1 line of HTML:\n\n"
        f"  {snippet}\n\n"
        f"Partner Embed Guide & Live Preview: {PARTNER_GUIDE_URL}{guide_line}\n"
        f"Live calculator: {MAIN_ORIGIN}/citizen/{cc}\n"
        "Note: Official government filing is always 100% free. Reply 'Unsubscribe' anytime to opt out of future partnership notes."
    )
    return subj, body


def run_agent9(repo_dir: Path, send_live: bool = False, max_harvest: int = 8) -> dict:
    repo_dir = Path(repo_dir).resolve()
    ledger_path = repo_dir / "state" / "agent9_partner_ledger.json"
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")

    if ledger_path.exists():
        try:
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
        except Exception:
            ledger = {}
    else:
        ledger = {}

    queue = list(ledger.get("queue") or [])
    contacted = list(ledger.get("contacted_domains") or [])
    seen_doms = set(contacted) | {x.get("domain") for x in queue if isinstance(x, dict)}
    daily_sent = ledger.get("daily_sent") or {}
    sent_today = int(daily_sent.get(today, 0) or 0)

    # Read v4.1 mission board to prioritize locked focus countries & attach fresh campaign guide URL
    board_path = repo_dir / "state" / "swarm_mission_board.json"
    board = {}
    focus_ccs = []
    guide_by_cc = {}
    if board_path.exists():
        try:
            board = json.loads(board_path.read_text(encoding="utf-8"))
            focus_ccs = [str(c).lower() for c in (board.get("focus_countries") or [])]
            for g in (board.get("published_guides") or []):
                if isinstance(g, dict) and g.get("cc") and g.get("url"):
                    guide_by_cc[str(g["cc"]).lower()] = str(g["url"])
        except Exception:
            board = {}

    # 1. Harvest fresh practitioner business emails (prioritize mission board focus countries)
    ordered_queries = sorted(PARTNER_QUERIES, key=lambda x: (0 if x[0] in focus_ccs else 1))
    newly_queued = 0
    if len(queue) < 30:
        for cc, q in ordered_queries:
            if newly_queued >= max_harvest:
                break
            for url in harvest_ddg_partner_urls(q, max_urls=2):
                if newly_queued >= max_harvest:
                    break
                dom = urllib.parse.urlparse(url).netloc.lower().replace("www.", "")
                if not dom or dom in seen_doms:
                    continue
                em = extract_email_from_page(url)
                if not em:
                    continue
                em_dom = em.split("@", 1)[1]
                if em_dom in seen_doms or not doh_has_mx(em_dom):
                    continue
                seen_doms.add(em_dom)
                queue.append({
                    "cc": cc,
                    "domain": em_dom,
                    "email": em,
                    "source_url": url,
                    "discovered_at": today,
                })
                newly_queued += 1

    # 2. Optional live SMTP send (strictly <= 15/day independent quota)
    sent_now = 0
    smtp_host = os.environ.get("SMTP_HOST", "").strip()
    smtp_user = os.environ.get("SMTP_USER", "").strip()
    smtp_pass = os.environ.get("SMTP_APP_PASSWORD", "").strip()
    if send_live and smtp_host and smtp_user and smtp_pass and sent_today < DAILY_PARTNER_CAP and queue:
        remaining = min(4, DAILY_PARTNER_CAP - sent_today)
        try:
            ctx = ssl.create_default_context()
            with smtplib.SMTP_SSL(smtp_host, int(os.environ.get("SMTP_PORT", "465")), context=ctx, timeout=15) as srv:
                srv.login(smtp_user, smtp_pass)
                still_queued = []
                # Prioritize mission board focus countries first when sending
                queue.sort(key=lambda it: (0 if str(it.get("cc", "")).lower() in focus_ccs else 1))
                for item in queue:
                    if sent_now >= remaining:
                        still_queued.append(item)
                        continue
                    subj, body = build_partner_widget_email(item["cc"], item["domain"], guide_by_cc.get(str(item["cc"]).lower(), ""))
                    msg = EmailMessage()
                    msg["From"] = smtp_user
                    msg["To"] = item["email"]
                    msg["Subject"] = subj
                    msg.set_content(body)
                    try:
                        srv.send_message(msg)
                        contacted.append(item["domain"])
                        sent_now += 1
                        sent_today += 1
                    except Exception:
                        still_queued.append(item)
                queue = still_queued
        except Exception:
            pass

    daily_sent[today] = sent_today
    total_contacted = len(set(contacted))
    ntfy_line = f"🤝 B2B2C 行业伙伴渗透：累计触达 {total_contacted} 家（今日 {sent_today}/{DAILY_PARTNER_CAP} · 待发池 {len(queue)} 家 · 本轮新掘 +{newly_queued}）"
    out = {
        "updated_at": datetime.datetime.utcnow().isoformat() + "Z",
        "daily_cap": DAILY_PARTNER_CAP,
        "sent_today": sent_today,
        "sent_this_run": sent_now,
        "newly_queued": newly_queued,
        "total_contacted": total_contacted,
        "queue_size": len(queue),
        "ntfy_line": ntfy_line,
        "daily_sent": dict(list(daily_sent.items())[-14:]),
        "contacted_domains": sorted(set(contacted))[-500:],
        "queue": queue[:200],
    }
    if board:
        board.setdefault("corps_status", {})["corps_d_outreach"] = f"sent_today={sent_today}/{DAILY_PARTNER_CAP}, queued={len(queue)}, newly_queued={newly_queued}"
        board_path.write_text(json.dumps(board, ensure_ascii=False, indent=2), encoding="utf-8")
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser(description="Agent 9: B2B2C Practitioner Widget Outreach")
    ap.add_argument("--repo-dir", default=".")
    ap.add_argument("--send", action="store_true", help="Send up to 4 partner emails within <=15/day cap")
    args = ap.parse_args()
    res = run_agent9(Path(args.repo_dir), send_live=args.send)
    print(json.dumps({k: v for k, v in res.items() if k not in ("queue", "contacted_domains")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
