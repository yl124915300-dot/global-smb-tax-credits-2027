# Stage-2 Dormant Arsenal (Pre-Built, Zero Production Interference)

> **Status**: `DORMANT_READY_TO_MOUNT` — None of these modules are mounted to live Cloudflare Worker (`cloud_worker/src/index.js`) production routes until a Stage-2 trigger fires.

## Modules Ready for 1-Minute Activation
1. **`webcal_feed_generator/`** (`generator.py` + `annual_calendar_templates.json`) — Subscribable full-year RFC 5545 `webcal://` streams (`REFRESH-INTERVAL;VALUE=DURATION:P1D`, 72h & 24h `VALARM`s) for US/JP/DE/UK/AU.
2. **`official_verification_badge/`** (`badge_data.json` + `badge_component.js`) — Lightweight "Last Verified against Official Gazette (IRS / NTA / BMF / GOV.UK / ATO)" trust bar for Trigger A (`TRUST_AND_RETENTION`).
3. **`fulfillment_action_pack/`** (`action_packs_us_jp_de.json` + `renderer.js`) — Anti-refund box-by-box fulfillment checklists + FREE official portal links + merged **Family Proxy (父母/配偶代办裂变)** handoff module for Trigger B (`LTV_EXPANSION`).
4. **`../scripts/stage2_trigger_machine.py`** — Read-only Stage-2 Trigger State Machine integrated into daily cloud `ntfy` reports.
