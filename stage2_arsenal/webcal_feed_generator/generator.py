#!/usr/bin/env python3
"""
[DORMANT STAGE-2 ARSENAL MODULE — NOT MOUNTED TO PRODUCTION]
webcal_feed_generator: Generates full-year subscribable RFC 5545 webcal:// (.ics) streams
for US, JP, DE, UK, AU so one-time visitors become year-round phone calendar subscribers.
"""
import datetime
import json
from pathlib import Path

TEMPLATES_PATH = Path(__file__).resolve().parent / "annual_calendar_templates.json"


def _esc(val: str) -> str:
    return str(val or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def generate_webcal_stream(country: str) -> str:
    data = json.loads(TEMPLATES_PATH.read_text(encoding="utf-8"))
    cc = str(country or "US").upper()
    cfg = data["countries"].get(cc)
    if not cfg:
        raise ValueError(f"Unsupported country for webcal feed: {cc}")
    dtstamp = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//CivicPolicyDesk//Annual WebCal Benefit Feed//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_esc(cfg['cal_name'])}",
        "REFRESH-INTERVAL;VALUE=DURATION:P1D",
        "X-PUBLISHED-TTL:PT24H",
    ]
    for ev in cfg["events"]:
        url = cfg["attribution_url"]
        desc = f"{ev['desc']} Free 3s check & printable checklist: {url}"
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{ev['uid']}@civicpolicydesk.xyz",
            f"DTSTAMP:{dtstamp}",
            f"DTSTART:{ev['dtstart']}",
            f"SUMMARY:{_esc(ev['summary'])}",
            f"DESCRIPTION:{_esc(desc)}",
            f"URL:{url}",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            "TRIGGER:-PT72H",
            f"DESCRIPTION:72h Reminder — {_esc(ev['summary'])}",
            "END:VALARM",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            "TRIGGER:-PT24H",
            f"DESCRIPTION:24h Final Cutoff — {_esc(ev['summary'])}",
            "END:VALARM",
            "END:VEVENT",
        ])
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


if __name__ == "__main__":
    for cc in ("US", "JP", "DE", "UK", "AU"):
        ics = generate_webcal_stream(cc)
        print(f"[WEBCAL_DRYRUN] {cc}: {len(ics)} bytes | REFRESH-INTERVAL={'REFRESH-INTERVAL' in ics}")
