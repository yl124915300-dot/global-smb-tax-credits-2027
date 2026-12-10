#!/usr/bin/env python3
"""
Cloud-Autonomous Compliant B2B Precision Mailer (SHA-256 Privacy-Safe Cross-Day Dedupe + ntfy Report).
- Hard daily cap: MAX_DAILY_SEND = 6 (US & UK operating SMBs ONLY; DE/EU permanently blocked).
- Privacy-safe SHA-256 hash ledger (scripts/sent_hashes.json): stores ONLY irreversible hashes of email & domain
  so GitHub Actions achieves 100% cross-day permanent deduplication with ZERO PII in the public repository!
- Random 3-6s delay between sends, 2-error SMTP circuit breaker, and direct ntfy delivery report.
"""

import argparse
import datetime
import hashlib
import html
import json
import os
import random
import smtplib
import ssl
import subprocess
import time
import urllib.parse
from email.mime.text import MIMEText
from pathlib import Path

MAX_DAILY_SEND = 6
ALLOWED_COUNTRIES = {"US", "UK"}


def sha256_hex(val: str) -> str:
    return hashlib.sha256(val.strip().lower().encode("utf-8")).hexdigest()


def load_env(env_path: Path) -> dict:
    out = {}
    if not env_path.exists():
        return out
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def notify_ntfy(topic_url: str, sent_list: list, total_today: int, matches: list, errors: list) -> int:
    clean_url = str(topic_url or "").strip().strip('"').strip("'")
    if not clean_url or not clean_url.startswith("http"):
        return 0
    lines = [
        f"🎯【GitHub 云端 B2B 精准触达日报】今日实发 {len(sent_list)} 封 (当日累计 {total_today}/{MAX_DAILY_SEND}) | 扫描命中 {len(matches)} 家:",
    ]
    for idx, s in enumerate(sent_list, 1):
        lines.append(f"{idx}. ✅ [{s['country']}] {s['entity']} → {s['email']}")
    if not sent_list:
        ready = [m for m in matches if m.get("website") or m.get("public_email")][:5]
        lines.append("• 今日无新增发信（已达上限或无新邮箱），Top 实体参考:")
        for m in ready:
            lines.append(f"  - [{m['country']}] {m['entity_name']} | {m.get('public_email') or m.get('website')}")
    if errors:
        lines.append(f"⚠️ SMTP 异常: {'; '.join(errors[:2])}")
    body = "\n".join(lines)
    cp = subprocess.run(
        [
            "/usr/bin/curl", "-4", "-sS", "--max-time", "15", "-X", "POST", clean_url,
            "-H", f"Title: GitHub B2B Precision Send ({len(sent_list)} Sent / {total_today} Today)",
            "-H", "Priority: default",
            "-H", "Tags: envelope,dart,briefcase",
            "--data-binary", body,
            "-w", "\n__CODE__:%{http_code}",
        ],
        capture_output=True, text=True,
    )
    if "\n__CODE__:" in cp.stdout:
        _, code = cp.stdout.rsplit("\n__CODE__:", 1)
        return int(code.strip()) if code.strip().isdigit() else 0
    return 0


def build_one_click_html(matches: list, email_hashes: set, out_html: Path):
    rows = []
    for m in matches[:20]:
        em = m.get("public_email") or ""
        web = m.get("contact_url") or m.get("website") or ""
        subj = m.get("email_subject") or f"2026-2027 Policy Checklist for {m['entity_name']}"
        body = m.get("compliant_draft") or ""
        already_sent = bool(em and sha256_hex(em) in email_hashes)
        status_badge = '<span style="color:#34d399;font-weight:800">✅ SMTP SENT</span>' if already_sent else '<span style="color:#fde68a;font-weight:700">READY</span>'
        mailto_btn = (
            f'<a class="btn" href="mailto:{urllib.parse.quote(em)}?subject={urllib.parse.quote(subj)}&body={urllib.parse.quote(body)}">✉️ Mailto ({html.escape(em)})</a>'
            if em else '<span style="color:#64748b">No public email</span>'
        )
        web_btn = f'<a class="btn2" target="_blank" rel="noopener" href="{html.escape(web)}">🌐 Contact Page →</a>' if web else ""
        rows.append(
            f"<tr><td><strong>[{html.escape(m['country'])}] {html.escape(m['entity_name'])}</strong><br><small style='color:#94a3b8'>{html.escape(m['industry'])} · {html.escape(m['location'])}</small></td>"
            f"<td>{status_badge}</td><td style='display:flex;flex-direction:column;gap:6px'>{mailto_btn}{web_btn}</td></tr>"
        )
    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>One-Click B2B Precision Outreach Panel</title>
<style>body{{font-family:-apple-system,BlinkMacSystemFont,'Inter',sans-serif;background:#0b1120;color:#f8fafc;padding:24px;margin:0}}
.wrap{{max-width:960px;margin:0 auto}}table{{width:100%;border-collapse:collapse;background:#0f172a;border:1px solid #1e293b;border-radius:12px;overflow:hidden;font-size:13.5px}}
th,td{{padding:12px;border-bottom:1px solid #1e293b;text-align:left;vertical-align:top}}th{{background:#020617;color:#94a3b8}}
.btn{{display:inline-block;padding:8px 12px;background:#10b981;color:#022c22;font-weight:800;border-radius:8px;text-decoration:none;font-size:12.5px}}
.btn2{{display:inline-block;padding:7px 12px;background:#1e293b;color:#38bdf8;border:1px solid #334155;font-weight:700;border-radius:8px;text-decoration:none;font-size:12px}}</style>
</head><body><div class="wrap">
<h1>🎯 One-Click B2B Precision Outreach Panel (US $39 / UK £29)</h1>
<table><thead><tr><th>Operating SMB</th><th>Status</th><th>Action</th></tr></thead><tbody>{"".join(rows)}</tbody></table>
</div></body></html>"""
    out_html.write_text(doc, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-dir", default=str(Path(__file__).resolve().parent / "output"))
    ap.add_argument("--hashes-file", default=str(Path(__file__).resolve().parent / "global-smb-tax-credits-2027" / "scripts" / "sent_hashes.json"))
    ap.add_argument("--notify-ntfy", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    out_dir = Path(args.output_dir)
    leads_path = out_dir / "b2b_matched_leads.json"
    hashes_path = Path(args.hashes_file)
    html_path = out_dir / "one_click_b2b_send.html"

    if not leads_path.exists():
        print(json.dumps({"ok": False, "error": "missing_b2b_matched_leads.json"}))
        return

    leads_data = json.loads(leads_path.read_text(encoding="utf-8"))
    matches = leads_data.get("matches") or []

    hash_db = json.loads(hashes_path.read_text(encoding="utf-8")) if hashes_path.exists() else {"email_hashes": [], "domain_hashes": [], "daily_counts": {}}
    email_hashes = set(hash_db.get("email_hashes", []))
    domain_hashes = set(hash_db.get("domain_hashes", []))
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")
    sent_today = int(hash_db.get("daily_counts", {}).get(today, 0))

    env = load_env(Path(__file__).resolve().parent.parent / ".env")
    smtp_user = os.environ.get("SMTP_USER") or env.get("SMTP_USER", "")
    smtp_pass = os.environ.get("SMTP_APP_PASSWORD") or env.get("SMTP_APP_PASSWORD", "")
    smtp_host = os.environ.get("SMTP_HOST") or env.get("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.environ.get("SMTP_PORT") or env.get("SMTP_PORT", "465"))

    sent_this_run = []
    errors = []

    if smtp_user and smtp_pass and not args.dry_run and sent_today < MAX_DAILY_SEND:
        ctx = ssl.create_default_context()
        try:
            with smtplib.SMTP_SSL(smtp_host, smtp_port, context=ctx, timeout=15) as server:
                server.login(smtp_user, smtp_pass)
                for m in matches:
                    if sent_today >= MAX_DAILY_SEND:
                        break
                    cc = str(m.get("country", "")).upper()
                    em = str(m.get("public_email") or "").strip().lower()
                    if cc not in ALLOWED_COUNTRIES or not em or not m.get("mx_valid") or em.endswith(".de"):
                        continue
                    dom = em.split("@", 1)[1]
                    eh, dh = sha256_hex(em), sha256_hex(dom)
                    if eh in email_hashes or dh in domain_hashes:
                        continue
                    msg = MIMEText(m["compliant_draft"], "plain", "utf-8")
                    msg["Subject"] = m["email_subject"]
                    msg["From"] = f"CivicPolicyDesk Policy Desk <{smtp_user}>"
                    msg["To"] = em
                    msg["Reply-To"] = "support@civicpolicydesk.xyz"
                    try:
                        server.sendmail(smtp_user, [em], msg.as_string())
                        sent_this_run.append({"country": cc, "entity": m["entity_name"], "email": em})
                        email_hashes.add(eh)
                        domain_hashes.add(dh)
                        sent_today += 1
                        hash_db.setdefault("daily_counts", {})[today] = sent_today
                        time.sleep(random.uniform(3.0, 5.5))
                    except Exception as se:
                        errors.append(f"{em}:{str(se)[:80]}")
                        if len(errors) >= 2:
                            break
        except Exception as conn_err:
            errors.append(f"smtp_connect:{str(conn_err)[:100]}")

    hash_db["email_hashes"] = sorted(list(email_hashes))
    hash_db["domain_hashes"] = sorted(list(domain_hashes))
    hash_db["updated_at"] = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    hashes_path.parent.mkdir(parents=True, exist_ok=True)
    hashes_path.write_text(json.dumps(hash_db, indent=2), encoding="utf-8")
    build_one_click_html(matches, email_hashes, html_path)

    ntfy_http = 0
    if args.notify_ntfy:
        ntfy_http = notify_ntfy(os.environ.get("NTFY_TOPIC_URL", ""), sent_this_run, sent_today, matches, errors)

    print(json.dumps({
        "ok": True,
        "smtp_configured": bool(smtp_user and smtp_pass),
        "sent_this_run_count": len(sent_this_run),
        "sent_this_run": sent_this_run,
        "sent_today_total": sent_today,
        "daily_cap": MAX_DAILY_SEND,
        "total_hashed_entities": len(email_hashes),
        "errors": errors,
        "ntfy_http": ntfy_http,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
