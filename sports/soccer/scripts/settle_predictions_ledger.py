"""
sports/soccer/scripts/settle_predictions_ledger.py
========================================================================================
Automated Post-Match Settlement Engine & Visual Live Audit Scorecard
========================================================================================
Joins every `PENDING` snapshot in `sports/soccer/data/oracle_predictions_master_ledger.csv`
against completed matches in `sports/soccer/data/soccer_historical.csv` by:
  1. Exact `Match_URL` (primary, collision-proof),
  2. `(Date ±1d, Canonical HomeTeam, Canonical AwayTeam)` fallback.

Grades every settled row on:
  - Scoreline Reality: `Actual_Score`, `Exact_Hit`, `Dir_Hit`, `Opposite_Flip`, `Goal_MAE`
  - Probability Accuracy: `O25_Hit`, `BTTS_Hit`, live `Brier_O25_Mod` vs `Brier_O25_Mkt`,
    `Brier_BTTS_Mod` vs `Brier_BTTS_Mkt` (Power-devigged closing market)
  - Real Ticket P&L: flat 1.0u `WON` / `LOST` on every active `+5%` EV pick

Outputs:
  - Atomically updated `sports/soccer/data/oracle_predictions_master_ledger.csv`
  - 3-Tab Visual Audit Workbook `sports/soccer/reports/oracle_live_audit_scorecard.xlsx`:
      Tab 1: `Settled Predictions Log`
      Tab 2: `League & Engine Leaderboard`
      Tab 3: `Miss Autopsy`
========================================================================================
"""

from __future__ import annotations

import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import openpyxl
import pandas as pd
import polars as pl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sports.soccer.engine.data_sanitizer import MASTER_CSV_PATH, canonicalize_team_name
from sports.soccer.engine.prediction_ledger import (
    LEDGER_COLUMNS,
    MASTER_LEDGER_PATH,
    _atomic_write_csv,
    _normalize_url,
)

SCORECARD_XLSX = ROOT / "sports/soccer/reports/oracle_live_audit_scorecard.xlsx"


def _f(v: object) -> float:
    try:
        x = float(v)
        return x if math.isfinite(x) else float("nan")
    except Exception:
        return float("nan")


def _devig_2way(o1: float, o2: float) -> float:
    if not (math.isfinite(o1) and math.isfinite(o2) and o1 > 1.01 and o2 > 1.01):
        return float("nan")
    p1, p2 = 1.0 / o1, 1.0 / o2
    return p1 / (p1 + p2)


def _parse_active_ticket(tot_str: str, btts_str: str) -> Tuple[str, str, float]:
    """Extracts an active ticket if `Totals_Bet` or `BTTS_Bet` is neither PASS nor FORECAST ONLY."""
    for mkt, s in [("Totals", tot_str), ("BTTS", btts_str)]:
        st = str(s or "").strip()
        if not st or st.upper().startswith("PASS") or st.upper().startswith("FORECAST"):
            continue
        m = re.search(r"^(Over 2\.5|Under 2\.5|BTTS Yes|BTTS No)\s*@\s*([0-9]+(?:\.[0-9]+)?)", st)
        if m:
            return mkt, m.group(1), float(m.group(2))
    return "", "", float("nan")


def _grade_ticket(pick: str, odds: float, ah: int, aa: int) -> Tuple[str, float]:
    if not pick or not math.isfinite(odds):
        return "", float("nan")
    tot = ah + aa
    btts = (ah >= 1) and (aa >= 1)
    won = (
        (pick == "Over 2.5" and tot >= 3)
        or (pick == "Under 2.5" and tot <= 2)
        or (pick == "BTTS Yes" and btts)
        or (pick == "BTTS No" and not btts)
    )
    return ("WON", round(odds - 1.0, 3)) if won else ("LOST", -1.0)


def _load_historical_lookup(min_match_date: str) -> Tuple[Dict[str, Dict], Dict[Tuple[str, str, str], Dict]]:
    """Loads recent completed matches from `soccer_historical.csv` via Polars (<0.5s)."""
    cols = [
        "Date", "HomeTeam", "AwayTeam", "FT_HomeScore", "FT_AwayScore",
        "OU25_Over", "OU25_Under", "BTTS_Yes", "BTTS_No", "URL",
    ]
    df = pl.read_csv(MASTER_CSV_PATH, infer_schema_length=0, columns=cols)
    # Filter to 2026+ or recent window to keep lookup instant
    df = df.filter(pl.col("Date").str.contains("2026|2027") & pl.col("FT_HomeScore").is_not_null())
    by_url: Dict[str, Dict] = {}
    by_key: Dict[Tuple[str, str, str], Dict] = {}
    for r in df.iter_rows(named=True):
        hs, as_ = _f(r["FT_HomeScore"]), _f(r["FT_AwayScore"])
        if not (math.isfinite(hs) and math.isfinite(as_)):
            continue
        rec = {
            "ah": int(round(hs)),
            "aa": int(round(as_)),
            "ou25_o": _f(r["OU25_Over"]),
            "ou25_u": _f(r["OU25_Under"]),
            "btts_y": _f(r["BTTS_Yes"]),
            "btts_n": _f(r["BTTS_No"]),
        }
        u = _normalize_url(r["URL"])
        if u:
            by_url[u] = rec
        dt_parsed = pd.to_datetime(r["Date"], format="mixed", errors="coerce")
        if pd.notna(dt_parsed):
            h_can = canonicalize_team_name(str(r["HomeTeam"] or ""))
            a_can = canonicalize_team_name(str(r["AwayTeam"] or ""))
            for offset in (0, -1, 1):
                d_str = (dt_parsed + pd.Timedelta(days=offset)).strftime("%Y-%m-%d")
                by_key.setdefault((d_str, h_can, a_can), rec)
    return by_url, by_key


def _build_scorecard_workbook(df: pd.DataFrame, out_xlsx: Path) -> None:
    wb = openpyxl.Workbook()
    navy = PatternFill("solid", fgColor="1B365D")
    slate = PatternFill("solid", fgColor="2B4C7E")
    green = PatternFill("solid", fgColor="D4EDDA")
    red = PatternFill("solid", fgColor="F8D7DA")
    amber = PatternFill("solid", fgColor="FEF3C7")
    zebra = PatternFill("solid", fgColor="F8FAFC")
    f_title = Font(name="Segoe UI", size=13, bold=True, color="1B365D")
    f_hdr = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
    f_body = Font(name="Segoe UI", size=10, color="1E293B")
    f_bold = Font(name="Segoe UI", size=10, bold=True, color="1E293B")
    thin = Side(style="thin", color="CBD5E0")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    center = Alignment(horizontal="center", vertical="center")
    left = Alignment(horizontal="left", vertical="center")

    settled = df[df["Status"] == "SETTLED"].copy()
    pending_cnt = int((df["Status"] != "SETTLED").sum())

    # --- TAB 1: Settled Predictions Log ---
    ws1 = wb.active
    ws1.title = "Settled Predictions Log"
    ws1["A1"] = "ORACLE LIVE PREDICTION AUDIT — SETTLED MATCHES LOG"
    ws1["A1"].font = f_title
    ws1["A2"] = f"Total Ledger Snapshots: {len(df):,} | Settled: {len(settled):,} | Pending: {pending_cnt:,}"
    ws1["A2"].font = Font(name="Segoe UI", size=10, italic=True, color="475569")

    t1_cols = [
        ("Snapshot_Date", "Snapshot Date", 13),
        ("Engine_Tier", "Engine Tier", 22),
        ("Country", "Country", 14),
        ("Competition", "Competition", 22),
        ("Match_Date", "Match Date", 13),
        ("HomeTeam", "Home Team", 20),
        ("AwayTeam", "Away Team", 20),
        ("Most_Likely_Score", "Pred Score", 11),
        ("Actual_Score", "Actual Score", 12),
        ("Exact_Hit", "Exact", 8),
        ("Dir_Hit", "Dir", 8),
        ("Opposite_Flip", "Flip", 8),
        ("Goal_MAE", "Goal MAE", 10),
        ("Prob_Over25", "P(O2.5)", 10),
        ("O25_Hit", "O2.5 Hit", 9),
        ("Prob_BTTS", "P(BTTS)", 10),
        ("BTTS_Hit", "BTTS Hit", 9),
        ("Ticket_Pick", "Active Ticket", 15),
        ("Ticket_Odds", "Odds", 8),
        ("Ticket_Result", "Result", 10),
        ("Ticket_PnL", "PnL (u)", 10),
    ]
    for ci, (_, lbl, w) in enumerate(t1_cols, 1):
        c = ws1.cell(4, ci, lbl)
        c.fill = navy
        c.font = f_hdr
        c.alignment = center
        c.border = border
        ws1.column_dimensions[get_column_letter(ci)].width = w
    ws1.row_dimensions[4].height = 24
    ws1.freeze_panes = "A5"

    for ri, (_, r) in enumerate(settled.iterrows(), 5):
        for ci, (col, _, _) in enumerate(t1_cols, 1):
            val = r.get(col, "")
            c = ws1.cell(ri, ci, val)
            c.font = f_body
            c.border = border
            c.alignment = left if col in ("Engine_Tier", "Country", "Competition", "HomeTeam", "AwayTeam") else center
            if ri % 2 == 1:
                c.fill = zebra
            if col in ("Exact_Hit", "Dir_Hit", "O25_Hit", "BTTS_Hit") and str(val) == "1":
                c.fill = green
                c.font = f_bold
            elif col == "Opposite_Flip" and str(val) == "1":
                c.fill = red
                c.font = f_bold
            elif col == "Ticket_Result":
                if str(val) == "WON":
                    c.fill = green
                    c.font = f_bold
                elif str(val) == "LOST":
                    c.fill = red
                    c.font = f_bold

    # --- TAB 2: League & Engine Leaderboard ---
    ws2 = wb.create_sheet("League & Engine Leaderboard")
    ws2["A1"] = "LIVE AUDIT LEADERBOARD — BY ENGINE TIER & COMPETITION"
    ws2["A1"].font = f_title
    lb_hdrs = [
        ("Engine Tier", 24), ("Competition", 28), ("Settled", 10),
        ("Exact %", 10), ("Dir %", 10), ("Flip %", 10), ("Avg MAE", 10),
        ("O2.5 Hit %", 11), ("BTTS Hit %", 11),
        ("O2.5 Brier Δ (bps)", 18), ("BTTS Brier Δ (bps)", 18),
        ("Tickets", 10), ("Net PnL (u)", 12),
    ]
    for ci, (lbl, w) in enumerate(lb_hdrs, 1):
        c = ws2.cell(3, ci, lbl)
        c.fill = slate
        c.font = f_hdr
        c.alignment = center
        c.border = border
        ws2.column_dimensions[get_column_letter(ci)].width = w
    ws2.freeze_panes = "A4"

    if len(settled):
        s_num = settled.copy()
        for col in ("Exact_Hit", "Dir_Hit", "Opposite_Flip", "Goal_MAE", "O25_Hit", "BTTS_Hit",
                    "Brier_O25_Mod", "Brier_O25_Mkt", "Brier_BTTS_Mod", "Brier_BTTS_Mkt", "Ticket_PnL"):
            s_num[col] = pd.to_numeric(s_num[col], errors="coerce")

        ri = 4
        for (tier, comp), grp in s_num.groupby(["Engine_Tier", "Competition"]):
            n_g = len(grp)
            d_ov = (grp["Brier_O25_Mod"] - grp["Brier_O25_Mkt"]).dropna()
            d_bt = (grp["Brier_BTTS_Mod"] - grp["Brier_BTTS_Mkt"]).dropna()
            t_pnl = grp["Ticket_PnL"].dropna()
            vals = [
                tier, comp, n_g,
                f"{grp['Exact_Hit'].mean()*100:.1f}%",
                f"{grp['Dir_Hit'].mean()*100:.1f}%",
                f"{grp['Opposite_Flip'].mean()*100:.1f}%",
                round(float(grp["Goal_MAE"].mean()), 2),
                f"{grp['O25_Hit'].mean()*100:.1f}%",
                f"{grp['BTTS_Hit'].mean()*100:.1f}%",
                round(float(d_ov.mean() * 10000), 1) if len(d_ov) else "",
                round(float(d_bt.mean() * 10000), 1) if len(d_bt) else "",
                int(len(t_pnl)),
                round(float(t_pnl.sum()), 2) if len(t_pnl) else 0.0,
            ]
            for ci, v in enumerate(vals, 1):
                c = ws2.cell(ri, ci, v)
                c.font = f_body
                c.border = border
                c.alignment = left if ci <= 2 else center
                if ci in (10, 11) and isinstance(v, (int, float)):
                    c.fill = green if v < 0 else (red if v > 50 else amber)
            ri += 1

    # --- TAB 3: Miss Autopsy ---
    ws3 = wb.create_sheet("Miss Autopsy")
    ws3["A1"] = "MISS AUTOPSY — HIGHEST-ERROR & OPPOSITE-FLIP MATCHES (KANBAN INPUT)"
    ws3["A1"].font = f_title
    ma_hdrs = [
        ("Match Date", 13), ("Engine Tier", 22), ("Competition", 24), ("Match", 32),
        ("Pred Score", 11), ("Actual Score", 12), ("Flip", 8), ("Goal MAE", 10),
        ("Shock Alert", 24), ("Autopsy Flag", 28),
    ]
    for ci, (lbl, w) in enumerate(ma_hdrs, 1):
        c = ws3.cell(3, ci, lbl)
        c.fill = navy
        c.font = f_hdr
        c.alignment = center
        c.border = border
        ws3.column_dimensions[get_column_letter(ci)].width = w
    ws3.freeze_panes = "A4"

    if len(settled):
        s_a = settled.copy()
        s_a["_mae"] = pd.to_numeric(s_a["Goal_MAE"], errors="coerce").fillna(0)
        s_a["_flp"] = pd.to_numeric(s_a["Opposite_Flip"], errors="coerce").fillna(0)
        misses = s_a[(s_a["_flp"] == 1) | (s_a["_mae"] >= 3.0)].sort_values(["_flp", "_mae"], ascending=False)
        for ri, (_, r) in enumerate(misses.iterrows(), 4):
            flag = "OPPOSITE-WINNER FLIP" if r["_flp"] == 1 else "HIGH GOAL VARIANCE (>=3 MAE)"
            vals = [
                r["Match_Date"], r["Engine_Tier"], r["Competition"],
                f"{r['HomeTeam']} vs {r['AwayTeam']}",
                r["Most_Likely_Score"], r["Actual_Score"],
                int(r["_flp"]), round(float(r["_mae"]), 1),
                r["Shock_Alert"], flag,
            ]
            for ci, v in enumerate(vals, 1):
                c = ws3.cell(ri, ci, v)
                c.font = f_body
                c.border = border
                c.alignment = left if ci in (2, 3, 4, 9, 10) else center
                if ci == 10:
                    c.fill = red if r["_flp"] == 1 else amber
                    c.font = f_bold

    out_xlsx.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_xlsx)


def main() -> int:
    if not MASTER_LEDGER_PATH.exists():
        print(f"No ledger found at {MASTER_LEDGER_PATH}. Run predict_all_upcoming_universe.py first.")
        return 1

    df = pd.read_csv(MASTER_LEDGER_PATH, dtype=str, keep_default_na=False)
    for c in LEDGER_COLUMNS:
        if c not in df.columns:
            df[c] = ""
    df = df[LEDGER_COLUMNS]

    pending_mask = df["Status"] != "SETTLED"
    by_url, by_key = _load_historical_lookup("2026-01-01")
    now_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    newly_settled = 0
    for idx in df[pending_mask].index:
        u = _normalize_url(df.at[idx, "Match_URL"])
        rec = by_url.get(u) if u else None
        if rec is None:
            dt_p = pd.to_datetime(df.at[idx, "Match_Date"], format="mixed", errors="coerce")
            if pd.notna(dt_p):
                key = (
                    dt_p.strftime("%Y-%m-%d"),
                    canonicalize_team_name(df.at[idx, "HomeTeam"]),
                    canonicalize_team_name(df.at[idx, "AwayTeam"]),
                )
                rec = by_key.get(key)
        if rec is None:
            continue

        ah, aa = rec["ah"], rec["aa"]
        mls = str(df.at[idx, "Most_Likely_Score"]).strip()
        if "-" in mls:
            ph, pa = map(int, mls.split("-")[:2])
        else:
            ph, pa = 1, 1

        p_dir = 1 if ph > pa else (-1 if pa > ph else 0)
        a_dir = 1 if ah > aa else (-1 if aa > ah else 0)
        exact = int(ph == ah and pa == aa)
        dir_hit = int(p_dir == a_dir)
        flip = int(p_dir != 0 and a_dir != 0 and p_dir != a_dir)
        mae = abs(ph - ah) + abs(pa - aa)

        y_ov = int((ah + aa) >= 3)
        y_bt = int(ah >= 1 and aa >= 1)
        p_ov = _f(df.at[idx, "Prob_Over25"])
        p_bt = _f(df.at[idx, "Prob_BTTS"])
        ov_hit = int((p_ov >= 0.50) == (y_ov == 1)) if math.isfinite(p_ov) else ""
        bt_hit = int((p_bt >= 0.50) == (y_bt == 1)) if math.isfinite(p_bt) else ""

        p_mkt_ov = _devig_2way(rec["ou25_o"], rec["ou25_u"])
        p_mkt_bt = _devig_2way(rec["btts_y"], rec["btts_n"])
        br_ov_mod = round((p_ov - y_ov) ** 2, 5) if math.isfinite(p_ov) else ""
        br_ov_mkt = round((p_mkt_ov - y_ov) ** 2, 5) if math.isfinite(p_mkt_ov) else ""
        br_bt_mod = round((p_bt - y_bt) ** 2, 5) if math.isfinite(p_bt) else ""
        br_bt_mkt = round((p_mkt_bt - y_bt) ** 2, 5) if math.isfinite(p_mkt_bt) else ""

        t_mkt, t_pick, t_odds = _parse_active_ticket(df.at[idx, "Totals_Bet"], df.at[idx, "BTTS_Bet"])
        t_res, t_pnl = _grade_ticket(t_pick, t_odds, ah, aa)

        df.at[idx, "Status"] = "SETTLED"
        df.at[idx, "Actual_Score"] = f"{ah}-{aa}"
        df.at[idx, "Actual_H"] = str(ah)
        df.at[idx, "Actual_A"] = str(aa)
        df.at[idx, "Exact_Hit"] = str(exact)
        df.at[idx, "Dir_Hit"] = str(dir_hit)
        df.at[idx, "Opposite_Flip"] = str(flip)
        df.at[idx, "Goal_MAE"] = str(mae)
        df.at[idx, "O25_Hit"] = str(ov_hit)
        df.at[idx, "BTTS_Hit"] = str(bt_hit)
        df.at[idx, "Brier_O25_Mod"] = str(br_ov_mod)
        df.at[idx, "Brier_O25_Mkt"] = str(br_ov_mkt)
        df.at[idx, "Brier_BTTS_Mod"] = str(br_bt_mod)
        df.at[idx, "Brier_BTTS_Mkt"] = str(br_bt_mkt)
        df.at[idx, "Closing_O25_Over"] = f"{rec['ou25_o']:.2f}" if math.isfinite(rec["ou25_o"]) else ""
        df.at[idx, "Closing_BTTS_Yes"] = f"{rec['btts_y']:.2f}" if math.isfinite(rec["btts_y"]) else ""
        df.at[idx, "Ticket_Market"] = t_mkt
        df.at[idx, "Ticket_Pick"] = t_pick
        df.at[idx, "Ticket_Odds"] = f"{t_odds:.2f}" if math.isfinite(t_odds) else ""
        df.at[idx, "Ticket_Result"] = t_res
        df.at[idx, "Ticket_PnL"] = f"{t_pnl:+.2f}" if math.isfinite(t_pnl) else ""
        df.at[idx, "Settled_At_UTC"] = now_ts
        newly_settled += 1

    _atomic_write_csv(df, MASTER_LEDGER_PATH)
    _build_scorecard_workbook(df, SCORECARD_XLSX)

    tot_settled = int((df["Status"] == "SETTLED").sum())
    tot_pending = int((df["Status"] != "SETTLED").sum())
    print("=" * 90)
    print(f"✅ ORACLE PREDICTION SETTLEMENT COMPLETE")
    print(f"   Newly Settled Now : +{newly_settled} | Total Settled: {tot_settled:,} | Pending: {tot_pending:,}")
    print(f"   Master Ledger CSV : {MASTER_LEDGER_PATH}")
    print(f"   Audit Scorecard   : {SCORECARD_XLSX}")
    print("=" * 90)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
