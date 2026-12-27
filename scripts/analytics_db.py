#!/usr/bin/env python3
"""
Jarvis Zero-Dependency SQLite Time-Series Analytics Warehouse (scripts/analytics_db.py)
=======================================================================================
Stores structured 6-hourly & daily snapshots into `state/jarvis_analytics.db` using
Python's built-in `sqlite3` (zero external dependencies):
  1. funnel_timeseries      - Global funnel metrics tagged by version (e.g. v2.1-trifecta)
  2. country_timeseries     - Per-country (US/DE/JP/UK/AU) vh_b2c, calc rate, leads, checkouts
  3. channel_timeseries     - Per-channel (pypi_pkg/gist/zenn/devto/pdf/seo/library/mcp_a2a)
  4. experiment_evaluations - Strict SQL pre-24h vs post-24h experiment lift scoring

Provides `build_agent8_sql_matrix()` to feed Agent 8 (Gemini 3.5 Commercial Evolution Brain)
with pure v2.1 incremental conversion rates (stripping out legacy v1.0 50-user baseline),
6h/24h country velocity slopes, and channel acquisition efficiency rankings.
"""
from __future__ import annotations

import argparse
import datetime
import json
import sqlite3
from pathlib import Path

CURRENT_VERSION_TAG = "v4.2-990"
COUNTRIES = ("US", "DE", "JP", "UK", "AU", "CA")
CHANNELS = (
    "pypi_pkg",
    "agentic_checkout",
    "geo_benchmark",
    "ai_agent_pdf_hook",
    "hf_space_app",
    "hf_dataset",
    "gh_release",
    "gist_cheatsheet",
    "zenn_article",
    "devto_article",
    "pdf_seo_organic",
    "email_quote_recall",
    "policy_diff_flash",
    "seo",
    "library",
    "mcp_a2a",
    "direct_other",
)


def default_db_path(repo_dir: Path | None = None) -> Path:
    root = repo_dir.resolve() if repo_dir else Path(__file__).resolve().parent.parent
    return root / "state" / "jarvis_analytics.db"


def get_conn(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=DELETE;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn


def init_db(db_path: Path) -> None:
    """Idempotently create the 4 core time-series analytics tables."""
    with get_conn(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS funnel_timeseries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts_utc TEXT UNIQUE NOT NULL,
                version_tag TEXT NOT NULL DEFAULT 'v2.1-trifecta',
                is_baseline INTEGER NOT NULL DEFAULT 0,
                views INTEGER NOT NULL DEFAULT 0,
                vh INTEGER NOT NULL DEFAULT 0,
                vh_b2c INTEGER NOT NULL DEFAULT 0,
                vh_inst INTEGER NOT NULL DEFAULT 0,
                calcs INTEGER NOT NULL DEFAULT 0,
                quote_leads INTEGER NOT NULL DEFAULT 0,
                cta_attempts INTEGER NOT NULL DEFAULT 0,
                checkouts INTEGER NOT NULL DEFAULT 0,
                paid INTEGER NOT NULL DEFAULT 0,
                a2a_calls INTEGER NOT NULL DEFAULT 0,
                mcp_calls INTEGER NOT NULL DEFAULT 0,
                widget_loads INTEGER NOT NULL DEFAULT 0,
                delta_vh_b2c INTEGER NOT NULL DEFAULT 0,
                delta_calcs INTEGER NOT NULL DEFAULT 0,
                delta_quote_leads INTEGER NOT NULL DEFAULT 0,
                delta_cta INTEGER NOT NULL DEFAULT 0,
                delta_paid INTEGER NOT NULL DEFAULT 0
            );

            CREATE INDEX IF NOT EXISTS idx_funnel_version_ts
                ON funnel_timeseries(version_tag, ts_utc);

            CREATE TABLE IF NOT EXISTS country_timeseries (
                ts_utc TEXT NOT NULL,
                cc TEXT NOT NULL,
                version_tag TEXT NOT NULL DEFAULT 'v2.1-trifecta',
                views INTEGER NOT NULL DEFAULT 0,
                vh_b2c INTEGER NOT NULL DEFAULT 0,
                vh_inst INTEGER NOT NULL DEFAULT 0,
                calcs INTEGER NOT NULL DEFAULT 0,
                quote_leads INTEGER NOT NULL DEFAULT 0,
                cta_attempts INTEGER NOT NULL DEFAULT 0,
                checkouts INTEGER NOT NULL DEFAULT 0,
                paid INTEGER NOT NULL DEFAULT 0,
                calc_rate_pct REAL NOT NULL DEFAULT 0.0,
                delta_vh_b2c INTEGER NOT NULL DEFAULT 0,
                delta_calcs INTEGER NOT NULL DEFAULT 0,
                delta_quote_leads INTEGER NOT NULL DEFAULT 0,
                delta_checkouts INTEGER NOT NULL DEFAULT 0,
                delta_paid INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (ts_utc, cc)
            );

            CREATE INDEX IF NOT EXISTS idx_country_cc_ts
                ON country_timeseries(cc, ts_utc);

            CREATE TABLE IF NOT EXISTS channel_timeseries (
                ts_utc TEXT NOT NULL,
                channel TEXT NOT NULL,
                version_tag TEXT NOT NULL DEFAULT 'v2.1-trifecta',
                views INTEGER NOT NULL DEFAULT 0,
                vh INTEGER NOT NULL DEFAULT 0,
                calcs INTEGER NOT NULL DEFAULT 0,
                cta_attempts INTEGER NOT NULL DEFAULT 0,
                checkouts INTEGER NOT NULL DEFAULT 0,
                paid INTEGER NOT NULL DEFAULT 0,
                delta_vh INTEGER NOT NULL DEFAULT 0,
                delta_calcs INTEGER NOT NULL DEFAULT 0,
                calc_efficiency_pct REAL NOT NULL DEFAULT 0.0,
                PRIMARY KEY (ts_utc, channel)
            );

            CREATE INDEX IF NOT EXISTS idx_channel_name_ts
                ON channel_timeseries(channel, ts_utc);

            CREATE TABLE IF NOT EXISTS experiment_evaluations (
                exp_id TEXT PRIMARY KEY,
                version_tag TEXT NOT NULL DEFAULT 'v2.1-trifecta',
                started_at TEXT NOT NULL,
                evaluated_at TEXT,
                target_country TEXT,
                target_channel TEXT,
                hypothesis TEXT,
                pre_24h_vh_b2c INTEGER NOT NULL DEFAULT 0,
                post_24h_vh_b2c INTEGER NOT NULL DEFAULT 0,
                pre_24h_calcs INTEGER NOT NULL DEFAULT 0,
                post_24h_calcs INTEGER NOT NULL DEFAULT 0,
                pre_24h_leads INTEGER NOT NULL DEFAULT 0,
                post_24h_leads INTEGER NOT NULL DEFAULT 0,
                pre_24h_cta INTEGER NOT NULL DEFAULT 0,
                post_24h_cta INTEGER NOT NULL DEFAULT 0,
                lift_score REAL NOT NULL DEFAULT 0.0,
                verdict TEXT NOT NULL DEFAULT 'OBSERVING'
            );
            """
        )


def ingest_snapshot(
    db_path: Path,
    snapshot: dict,
    version_tag: str = CURRENT_VERSION_TAG,
    is_baseline: bool = False,
) -> dict:
    """
    Idempotently ingest a structured snapshot (matching meta_auto_evolver.fetch_live_snapshot format)
    into funnel_timeseries, country_timeseries, and channel_timeseries.
    """
    init_db(db_path)
    ts_utc = str(snapshot.get("ts") or datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"))
    totals = snapshot.get("totals") or {}
    by_cc = snapshot.get("by_country") or {}
    by_ch = snapshot.get("by_channel") or {}
    a2a = snapshot.get("a2a_mcp") or {}

    with get_conn(db_path) as conn:
        # Check if this exact ts_utc already exists (idempotent guard)
        existing = conn.execute(
            "SELECT id FROM funnel_timeseries WHERE ts_utc = ?", (ts_utc,)
        ).fetchone()
        if existing:
            return {"ok": True, "inserted": False, "ts_utc": ts_utc, "reason": "already_exists"}

        # Determine if this is the first row for this version_tag -> auto-mark as baseline
        has_version_base = conn.execute(
            "SELECT 1 FROM funnel_timeseries WHERE version_tag = ? AND is_baseline = 1 LIMIT 1",
            (version_tag,),
        ).fetchone()
        mark_baseline = 1 if (is_baseline or not has_version_base) else 0

        prev_f = conn.execute(
            "SELECT * FROM funnel_timeseries ORDER BY ts_utc DESC LIMIT 1"
        ).fetchone()

        vh_b2c = int(totals.get("vh_b2c", 0) or 0)
        calcs = int(totals.get("calcs", 0) or 0)
        leads = int(totals.get("quote_leads", 0) or 0)
        cta = int(totals.get("cta_attempts", 0) or 0)
        paid = int(totals.get("paid", 0) or 0)

        d_vh_b2c = vh_b2c - int(prev_f["vh_b2c"]) if prev_f else 0
        d_calcs = calcs - int(prev_f["calcs"]) if prev_f else 0
        d_leads = leads - int(prev_f["quote_leads"]) if prev_f else 0
        d_cta = cta - int(prev_f["cta_attempts"]) if prev_f else 0
        d_paid = paid - int(prev_f["paid"]) if prev_f else 0

        a2a_msgs = int(a2a.get("a2a_rpc_messages", 0) or 0)
        mcp_calls = int(a2a.get("mcp_tool_calls", 0) or 0)
        w_loads = int(a2a.get("widget_loads", 0) or 0)

        conn.execute(
            """
            INSERT INTO funnel_timeseries (
                ts_utc, version_tag, is_baseline, views, vh, vh_b2c, vh_inst, calcs,
                quote_leads, cta_attempts, checkouts, paid, a2a_calls, mcp_calls, widget_loads,
                delta_vh_b2c, delta_calcs, delta_quote_leads, delta_cta, delta_paid
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ts_utc, version_tag, mark_baseline,
                int(totals.get("views", 0) or 0),
                int(totals.get("vh", 0) or 0),
                vh_b2c,
                int(totals.get("vh_inst", 0) or 0),
                calcs, leads, cta,
                int(totals.get("checkouts", 0) or 0),
                paid, a2a_msgs, mcp_calls, w_loads,
                d_vh_b2c, d_calcs, d_leads, d_cta, d_paid,
            ),
        )

        # Ingest country_timeseries
        for cc in COUNTRIES:
            r = by_cc.get(cc) or by_cc.get(cc.lower()) or {}
            prev_c = conn.execute(
                "SELECT * FROM country_timeseries WHERE cc = ? ORDER BY ts_utc DESC LIMIT 1",
                (cc,),
            ).fetchone()
            c_vh = int(r.get("vh_b2c", 0) or 0)
            c_calcs = int(r.get("calcs", 0) or 0)
            c_leads = int(r.get("quote_leads", 0) or 0)
            c_ck = int(r.get("checkouts", 0) or 0)
            c_pd = int(r.get("paid", 0) or 0)
            rate = round((c_calcs * 100.0 / c_vh), 2) if c_vh > 0 else 0.0

            conn.execute(
                """
                INSERT OR IGNORE INTO country_timeseries (
                    ts_utc, cc, version_tag, views, vh_b2c, vh_inst, calcs,
                    quote_leads, cta_attempts, checkouts, paid, calc_rate_pct,
                    delta_vh_b2c, delta_calcs, delta_quote_leads, delta_checkouts, delta_paid
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ts_utc, cc, version_tag,
                    int(r.get("views", 0) or 0),
                    c_vh,
                    int(r.get("vh_inst", 0) or 0),
                    c_calcs, c_leads,
                    int(r.get("cta_attempts", 0) or 0),
                    c_ck, c_pd, rate,
                    c_vh - int(prev_c["vh_b2c"]) if prev_c else 0,
                    c_calcs - int(prev_c["calcs"]) if prev_c else 0,
                    c_leads - int(prev_c["quote_leads"]) if prev_c else 0,
                    c_ck - int(prev_c["checkouts"]) if prev_c else 0,
                    c_pd - int(prev_c["paid"]) if prev_c else 0,
                ),
            )

        # Ingest channel_timeseries
        for ch in CHANNELS:
            r = by_ch.get(ch) or {}
            prev_ch = conn.execute(
                "SELECT * FROM channel_timeseries WHERE channel = ? ORDER BY ts_utc DESC LIMIT 1",
                (ch,),
            ).fetchone()
            ch_vh = int(r.get("vh", 0) or 0)
            ch_calcs = int(r.get("calcs", 0) or 0)
            eff = round((ch_calcs * 100.0 / ch_vh), 2) if ch_vh > 0 else 0.0

            conn.execute(
                """
                INSERT OR IGNORE INTO channel_timeseries (
                    ts_utc, channel, version_tag, views, vh, calcs,
                    cta_attempts, checkouts, paid, delta_vh, delta_calcs, calc_efficiency_pct
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ts_utc, ch, version_tag,
                    int(r.get("views", 0) or 0),
                    ch_vh, ch_calcs,
                    int(r.get("cta_attempts", 0) or 0),
                    int(r.get("checkouts", 0) or 0),
                    int(r.get("paid", 0) or 0),
                    ch_vh - int(prev_ch["vh"]) if prev_ch else 0,
                    ch_calcs - int(prev_ch["calcs"]) if prev_ch else 0,
                    eff,
                ),
            )

    return {"ok": True, "inserted": True, "ts_utc": ts_utc, "is_baseline": bool(mark_baseline)}


def upsert_experiment_evaluation(db_path: Path, exp: dict, version_tag: str = CURRENT_VERSION_TAG) -> None:
    """Record or update an experiment's pre-24h vs post-24h SQL evaluation."""
    init_db(db_path)
    exp_id = str(exp.get("exp_id") or "").strip()
    if not exp_id:
        return
    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO experiment_evaluations (
                exp_id, version_tag, started_at, evaluated_at, target_country, target_channel,
                hypothesis, pre_24h_vh_b2c, post_24h_vh_b2c, pre_24h_calcs, post_24h_calcs,
                pre_24h_leads, post_24h_leads, pre_24h_cta, post_24h_cta, lift_score, verdict
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(exp_id) DO UPDATE SET
                evaluated_at=excluded.evaluated_at,
                post_24h_vh_b2c=excluded.post_24h_vh_b2c,
                post_24h_calcs=excluded.post_24h_calcs,
                post_24h_leads=excluded.post_24h_leads,
                post_24h_cta=excluded.post_24h_cta,
                lift_score=excluded.lift_score,
                verdict=excluded.verdict
            """,
            (
                exp_id,
                version_tag,
                str(exp.get("started_at") or ""),
                str(exp.get("evaluated_at") or ""),
                str(exp.get("target_country") or ""),
                str(exp.get("target_channel") or ""),
                str(exp.get("hypothesis") or "")[:240],
                int(exp.get("pre_24h_vh_b2c", 0) or 0),
                int(exp.get("post_24h_vh_b2c", 0) or 0),
                int(exp.get("pre_24h_calcs", 0) or 0),
                int(exp.get("post_24h_calcs", 0) or 0),
                int(exp.get("pre_24h_leads", 0) or 0),
                int(exp.get("post_24h_leads", 0) or 0),
                int(exp.get("pre_24h_cta", 0) or 0),
                int(exp.get("post_24h_cta", 0) or 0),
                float(exp.get("lift_score", 0.0) or 0.0),
                str(exp.get("verdict") or "OBSERVING"),
            ),
        )


def _hours_between(ts_a: str, ts_b: str) -> float:
    try:
        t1 = datetime.datetime.strptime(ts_b[:19], "%Y-%m-%dT%H:%M:%S")
        t0 = datetime.datetime.strptime(ts_a[:19], "%Y-%m-%dT%H:%M:%S")
        return round(max(0.0, (t1 - t0).total_seconds() / 3600.0), 1)
    except Exception:
        return 0.0


def build_agent8_sql_matrix(db_path: Path, version_tag: str = CURRENT_VERSION_TAG) -> dict:
    """
    Run 3 core analytical SQL queries to feed Agent 8 (Gemini 3.5) and the 6h boss brief:
      1) v2.1 pure incremental funnel (stripping out historical v1.0 baseline drag)
      2) 6h & 24h per-country velocity slope comparison
      3) Channel acquisition efficiency ranking
    """
    init_db(db_path)
    with get_conn(db_path) as conn:
        total_rows = conn.execute("SELECT COUNT(*) AS c FROM funnel_timeseries").fetchone()["c"]
        base_row = conn.execute(
            """
            SELECT * FROM funnel_timeseries
            WHERE version_tag = ? AND is_baseline = 1
            ORDER BY ts_utc ASC LIMIT 1
            """,
            (version_tag,),
        ).fetchone()
        latest_row = conn.execute(
            "SELECT * FROM funnel_timeseries ORDER BY ts_utc DESC LIMIT 1"
        ).fetchone()

        if not latest_row:
            return {
                "ok": False,
                "total_snapshots": 0,
                "v21_pure_incremental": {},
                "country_velocity_matrix": [],
                "channel_efficiency_ranking": [],
                "experiment_scoreboard": [],
                "ntfy_v21_delta_line": "📊 v2.1上线后纯增量：SQLite时序仓刚初始化，等待下一轮6h采样切片",
            }

        ref_row = base_row or latest_row
        hours_since_v21 = _hours_between(ref_row["ts_utc"], latest_row["ts_utc"])
        inc_vh_b2c = int(latest_row["vh_b2c"]) - int(ref_row["vh_b2c"])
        inc_calcs = int(latest_row["calcs"]) - int(ref_row["calcs"])
        inc_leads = int(latest_row["quote_leads"]) - int(ref_row["quote_leads"])
        inc_cta = int(latest_row["cta_attempts"]) - int(ref_row["cta_attempts"])
        inc_ck = int(latest_row["checkouts"]) - int(ref_row["checkouts"])
        inc_paid = int(latest_row["paid"]) - int(ref_row["paid"])

        v21_pure = {
            "version_tag": version_tag,
            "baseline_ts_utc": ref_row["ts_utc"],
            "latest_ts_utc": latest_row["ts_utc"],
            "hours_observed": hours_since_v21,
            "baseline_stripped_vh_b2c": int(ref_row["vh_b2c"]),
            "baseline_stripped_calcs": int(ref_row["calcs"]),
            "pure_delta_vh_b2c": inc_vh_b2c,
            "pure_delta_calcs": inc_calcs,
            "pure_delta_quote_leads": inc_leads,
            "pure_delta_cta_attempts": inc_cta,
            "pure_delta_checkouts": inc_ck,
            "pure_delta_paid": inc_paid,
            "pure_calc_rate_pct": round(inc_calcs * 100.0 / inc_vh_b2c, 1) if inc_vh_b2c > 0 else 0.0,
            "pure_lead_rate_pct": round(inc_leads * 100.0 / inc_vh_b2c, 1) if inc_vh_b2c > 0 else 0.0,
            "pure_cta_rate_pct": round(inc_cta * 100.0 / inc_vh_b2c, 1) if inc_vh_b2c > 0 else 0.0,
        }

        # Query 2: Per-country 6h / 24h velocity slope
        latest_ts = latest_row["ts_utc"]
        try:
            dt_now = datetime.datetime.strptime(latest_ts[:19], "%Y-%m-%dT%H:%M:%S")
            ts_6h_ago = (dt_now - datetime.timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M:%SZ")
            ts_24h_ago = (dt_now - datetime.timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
        except Exception:
            ts_6h_ago = latest_ts
            ts_24h_ago = latest_ts

        country_matrix = []
        for cc in COUNTRIES:
            cur_c = conn.execute(
                "SELECT * FROM country_timeseries WHERE cc = ? ORDER BY ts_utc DESC LIMIT 1",
                (cc,),
            ).fetchone()
            if not cur_c:
                continue
            r_6h = conn.execute(
                "SELECT * FROM country_timeseries WHERE cc = ? AND ts_utc <= ? ORDER BY ts_utc DESC LIMIT 1",
                (cc, ts_6h_ago),
            ).fetchone() or conn.execute(
                "SELECT * FROM country_timeseries WHERE cc = ? ORDER BY ts_utc ASC LIMIT 1",
                (cc,),
            ).fetchone()
            r_24h = conn.execute(
                "SELECT * FROM country_timeseries WHERE cc = ? AND ts_utc <= ? ORDER BY ts_utc DESC LIMIT 1",
                (cc, ts_24h_ago),
            ).fetchone() or conn.execute(
                "SELECT * FROM country_timeseries WHERE cc = ? ORDER BY ts_utc ASC LIMIT 1",
                (cc,),
            ).fetchone()
            r_base = conn.execute(
                "SELECT * FROM country_timeseries WHERE cc = ? AND ts_utc = ? LIMIT 1",
                (cc, ref_row["ts_utc"]),
            ).fetchone() or cur_c

            country_matrix.append({
                "cc": cc,
                "vh_b2c": int(cur_c["vh_b2c"]),
                "calcs": int(cur_c["calcs"]),
                "calc_rate_pct": float(cur_c["calc_rate_pct"]),
                "quote_leads": int(cur_c["quote_leads"]),
                "delta_6h_vh_b2c": int(cur_c["vh_b2c"]) - int(r_6h["vh_b2c"]),
                "delta_24h_vh_b2c": int(cur_c["vh_b2c"]) - int(r_24h["vh_b2c"]),
                "delta_24h_calcs": int(cur_c["calcs"]) - int(r_24h["calcs"]),
                "v21_delta_vh_b2c": int(cur_c["vh_b2c"]) - int(r_base["vh_b2c"]),
                "v21_delta_calcs": int(cur_c["calcs"]) - int(r_base["calcs"]),
            })
        country_matrix.sort(key=lambda x: (-x["delta_24h_vh_b2c"], -x["vh_b2c"], -x["calcs"]))

        # Query 3: Channel acquisition efficiency ranking
        channel_ranking = []
        for ch in CHANNELS:
            cur_ch = conn.execute(
                "SELECT * FROM channel_timeseries WHERE channel = ? ORDER BY ts_utc DESC LIMIT 1",
                (ch,),
            ).fetchone()
            if not cur_ch:
                continue
            base_ch = conn.execute(
                "SELECT * FROM channel_timeseries WHERE channel = ? AND ts_utc = ? LIMIT 1",
                (ch, ref_row["ts_utc"]),
            ).fetchone() or cur_ch
            channel_ranking.append({
                "channel": ch,
                "vh": int(cur_ch["vh"]),
                "calcs": int(cur_ch["calcs"]),
                "v21_delta_vh": int(cur_ch["vh"]) - int(base_ch["vh"]),
                "v21_delta_calcs": int(cur_ch["calcs"]) - int(base_ch["calcs"]),
                "calc_efficiency_pct": float(cur_ch["calc_efficiency_pct"]),
            })
        channel_ranking.sort(key=lambda x: (-x["v21_delta_vh"], -x["vh"], -x["calcs"]))

        exps = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM experiment_evaluations ORDER BY started_at DESC LIMIT 10"
            ).fetchall()
        ]

        ntfy_line = (
            f"📊 v2.1上线后纯增量（剔除旧版{ref_row['vh_b2c']}人基线·已观察{hours_since_v21}h）："
            f"+{inc_vh_b2c} 野生买家 · +{inc_calcs} 精算 · +{inc_leads} 留资 · +{inc_cta} 点击 · +{inc_paid} 成交"
        )

        return {
            "ok": True,
            "total_snapshots": int(total_rows),
            "v21_pure_incremental": v21_pure,
            "country_velocity_matrix": country_matrix,
            "channel_efficiency_ranking": channel_ranking,
            "experiment_scoreboard": exps,
            "ntfy_v21_delta_line": ntfy_line,
        }


def seed_v21_baseline_from_ledger(repo_dir: Path) -> dict:
    """Seed the clean v2.1-trifecta Day-0 baseline from state/strategy_memory_ledger.json if DB is empty."""
    db_path = default_db_path(repo_dir)
    init_db(db_path)
    ledger_path = repo_dir / "state" / "strategy_memory_ledger.json"
    if not ledger_path.exists():
        return {"ok": False, "reason": "ledger_missing"}
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    day0 = ledger.get("day0_baseline")
    res = {"ok": True, "seeded": 0}
    if isinstance(day0, dict):
        r = ingest_snapshot(db_path, day0, version_tag=CURRENT_VERSION_TAG, is_baseline=True)
        if r.get("inserted"):
            res["seeded"] += 1
    for snap in (ledger.get("snapshots") or []):
        if isinstance(snap, dict):
            r = ingest_snapshot(db_path, snap, version_tag=CURRENT_VERSION_TAG, is_baseline=False)
            if r.get("inserted"):
                res["seeded"] += 1
    for exp in (ledger.get("active_experiments") or []):
        if isinstance(exp, dict):
            upsert_experiment_evaluation(
                db_path,
                {
                    "exp_id": exp.get("exp_id"),
                    "started_at": exp.get("started_at"),
                    "target_country": exp.get("target_country"),
                    "target_channel": exp.get("target_channel"),
                    "hypothesis": exp.get("hypothesis"),
                    "verdict": "OBSERVING",
                },
                version_tag=CURRENT_VERSION_TAG,
            )
    return res


def main():
    ap = argparse.ArgumentParser(description="Jarvis SQLite Time-Series Analytics Warehouse")
    ap.add_argument("--repo-dir", default=".")
    ap.add_argument("--seed-from-ledger", action="store_true")
    ap.add_argument("--report", action="store_true")
    args = ap.parse_args()

    repo_dir = Path(args.repo_dir).resolve()
    db_path = default_db_path(repo_dir)
    init_db(db_path)

    out = {"db_path": str(db_path)}
    if args.seed_from_ledger:
        out["seed"] = seed_v21_baseline_from_ledger(repo_dir)
    if args.report or not args.seed_from_ledger:
        out["matrix"] = build_agent8_sql_matrix(db_path)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
