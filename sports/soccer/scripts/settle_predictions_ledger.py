"""
sports/soccer/scripts/settle_predictions_ledger.py
========================================================================================
Automated Post-Match Settlement Engine, Executive Scorecard & Deep Quant Telemetry
========================================================================================
Joins every `PENDING` row in `sports/soccer/data/oracle_predictions_master_ledger.csv`
against completed matches in `sports/soccer/data/soccer_historical.csv` by:
  1. Exact `Match_URL` (primary, collision-proof),
  2. `(Date ±1d, Canonical Home Team, Canonical Away Team)` fallback.

Keeps `oracle_predictions_master_ledger.csv` in the clean, clutter-free EPL 300-Audit
layout for the Director, while saving full Law 11 deep quant metrics (Brier Score,
Log-Loss, Closing-Market Odds, Brier Edge bps, Goal MAE) into:
  - `sports/soccer/data/oracle_quant_audit_telemetry.csv` (machine-readable deep telemetry)
  - `sports/soccer/reports/oracle_live_audit_scorecard.xlsx` (4 tabs):
      Tab 1: `Settled Predictions Log` (Clean EPL 300-Audit mirror)
      Tab 2: `League & Engine Leaderboard`
      Tab 3: `Miss Autopsy`
      Tab 4: `Quant Telemetry (Brier & CLV)`
========================================================================================
"""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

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
    _clean_engine_tier,
    _excel_safe_score,
    _normalize_url,
)

SCORECARD_XLSX = ROOT / "sports/soccer/reports/oracle_live_audit_scorecard.xlsx"
TELEMETRY_CSV = ROOT / "sports/soccer/data/oracle_quant_audit_telemetry.csv"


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


def _logloss(p: float, y: int) -> float:
    if not math.isfinite(p):
        return float("nan")
    pc = min(max(p, 1e-6), 1.0 - 1e-6)
    return -(y * math.log(pc) + (1 - y) * math.log(1.0 - pc))


def _grade_bet_str(bet_str: str, ah: int, aa: int) -> Tuple[str, str]:
    st = str(bet_str or "").strip()
    if not st or st.upper().startswith("PASS") or st.upper().startswith("FORECAST"):
        return "PASS", ""
    m = re.search(r"^(Over 2\.5|Under 2\.5|BTTS Yes|BTTS No)\s*@\s*([0-9]+(?:\.[0-9]+)?)", st)
    if not m:
        return "PASS", ""
    pick, odds = m.group(1), float(m.group(2))
    tot = ah + aa
    btts = (ah >= 1) and (aa >= 1)
    won = (
        (pick == "Over 2.5" and tot >= 3)
        or (pick == "Under 2.5" and tot <= 2)
        or (pick == "BTTS Yes" and btts)
        or (pick == "BTTS No" and not btts)
    )
    return ("WON", f"{odds - 1.0:+.2f}") if won else ("LOST", "-1.00")


def _load_historical_lookup() -> Tuple[Dict[str, Dict], Dict[Tuple[str, str, str], Dict]]:
    cols = [
        "Date", "HomeTeam", "AwayTeam", "FT_HomeScore", "FT_AwayScore",
        "OU25_Over", "OU25_Under", "BTTS_Yes", "BTTS_No", "URL",
    ]
    df = pl.read_csv(MASTER_CSV_PATH, infer_schema_length=0, columns=cols)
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
        dt_p = pd.to_datetime(r["Date"], format="mixed", errors="coerce")
        if pd.notna(dt_p):
            hc = canonicalize_team_name(str(r["HomeTeam"] or ""))
            ac = canonicalize_team_name(str(r["AwayTeam"] or ""))
            for offset in (0, -1, 1):
                d_str = (dt_p + pd.Timedelta(days=offset)).strftime("%Y-%m-%d")
                by_key.setdefault((d_str, hc, ac), rec)
    return by_url, by_key


def _parse_pair(s: str) -> Tuple[int, int] | None:
    clean = str(s or "").replace(" ", "").strip()
    if "-" not in clean:
        return None
    parts = clean.split("-", 1)
    if parts[0].isdigit() and parts[1].isdigit():
        return int(parts[0]), int(parts[1])
    return None


def _build_scorecard_and_telemetry(
    df: pd.DataFrame,
    by_url: Dict[str, Dict],
    by_key: Dict[Tuple[str, str, str], Dict],
    out_xlsx: Path,
    out_tel_csv: Path,
) -> None:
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

    # --- TAB 1: Settled Predictions Log (Clean EPL 300-Audit Mirror) ---
    ws1 = wb.active
    ws1.title = "Settled Predictions Log"
    ws1["A1"] = "ORACLE LIVE PREDICTION LEDGER — WHAT WE THOUGHT VS. WHAT IT TURNED OUT TO BE"
    ws1["A1"].font = f_title
    ws1["A2"] = f"Total Snapshots: {len(df):,} | Settled: {len(settled):,} | Pending: {pending_cnt:,}"
    ws1["A2"].font = Font(name="Segoe UI", size=10, italic=True, color="475569")

    t1_cols = [
        ("Snapshot Date", 13), ("Engine Tier", 22), ("Country", 14), ("Competition", 22),
        ("Date", 13), ("Home Team", 20), ("Away Team", 20),
        ("Exp Goals H (λH)", 13), ("Exp Goals A (λA)", 13), ("Attack Threat Balance Bar", 25),
        ("Shock Alert", 22), ("Most Likely Score", 15), ("Actual Score", 13),
        ("Over 2.5 Prob %", 14), ("Under 2.5 Prob %", 14),
        ("BTTS Yes Prob %", 14), ("BTTS No Prob %", 14),
        ("P(DC 1X)", 10), ("P(DC X2)", 10),
        ("Totals Bet (O/U 2.5)", 26), ("BTTS Bet (Yes/No)", 24),
        ("Totals Result", 12), ("BTTS Result", 12), ("Totals PnL", 11), ("BTTS PnL", 11),
    ]
    for ci, (col, w) in enumerate(t1_cols, 1):
        c = ws1.cell(4, ci, col)
        c.fill = navy
        c.font = f_hdr
        c.alignment = center
        c.border = border
        ws1.column_dimensions[get_column_letter(ci)].width = w
    ws1.row_dimensions[4].height = 24
    ws1.freeze_panes = "A5"

    lb_rows: List[Dict] = []
    miss_rows: List[Tuple] = []
    tel_rows: List[Dict] = []

    for ri, (_, r) in enumerate(settled.iterrows(), 5):
        p_pair = _parse_pair(r.get("Most Likely Score", ""))
        a_pair = _parse_pair(r.get("Actual Score", ""))
        exact = int(p_pair == a_pair) if (p_pair and a_pair) else 0
        p_dir = (1 if p_pair[0] > p_pair[1] else (-1 if p_pair[1] > p_pair[0] else 0)) if p_pair else 0
        a_dir = (1 if a_pair[0] > a_pair[1] else (-1 if a_pair[1] > a_pair[0] else 0)) if a_pair else 0
        dir_hit = int(p_dir == a_dir)
        flip = int(p_dir != 0 and a_dir != 0 and p_dir != a_dir)
        mae = (abs(p_pair[0] - a_pair[0]) + abs(p_pair[1] - a_pair[1])) if (p_pair and a_pair) else 0

        y_ov = int((a_pair[0] + a_pair[1]) >= 3) if a_pair else 0
        y_bt = int(a_pair[0] >= 1 and a_pair[1] >= 1) if a_pair else 0
        p_ov = _f(r.get("Over 2.5 Prob %")) / 100.0
        p_bt = _f(r.get("BTTS Yes Prob %")) / 100.0
        ov_hit = int((p_ov >= 0.50) == (y_ov == 1)) if math.isfinite(p_ov) else 0
        bt_hit = int((p_bt >= 0.50) == (y_bt == 1)) if math.isfinite(p_bt) else 0

        # Look up closing odds from master historical DB for deep Law 11 telemetry
        u = _normalize_url(r.get("Match_URL", ""))
        hrec = by_url.get(u) if u else None
        if hrec is None:
            dt_p = pd.to_datetime(r.get("Date", ""), format="mixed", errors="coerce")
            if pd.notna(dt_p):
                hrec = by_key.get((
                    dt_p.strftime("%Y-%m-%d"),
                    canonicalize_team_name(r.get("Home Team", "")),
                    canonicalize_team_name(r.get("Away Team", "")),
                ))

        p_mkt_ov = _devig_2way(hrec["ou25_o"], hrec["ou25_u"]) if hrec else float("nan")
        p_mkt_bt = _devig_2way(hrec["btts_y"], hrec["btts_n"]) if hrec else float("nan")
        br_ov_mod = (p_ov - y_ov) ** 2 if math.isfinite(p_ov) else float("nan")
        br_ov_mkt = (p_mkt_ov - y_ov) ** 2 if math.isfinite(p_mkt_ov) else float("nan")
        br_bt_mod = (p_bt - y_bt) ** 2 if math.isfinite(p_bt) else float("nan")
        br_bt_mkt = (p_mkt_bt - y_bt) ** 2 if math.isfinite(p_mkt_bt) else float("nan")
        ll_ov_mod = _logloss(p_ov, y_ov)
        ll_ov_mkt = _logloss(p_mkt_ov, y_ov)
        ll_bt_mod = _logloss(p_bt, y_bt)
        ll_bt_mkt = _logloss(p_mkt_bt, y_bt)
        ov_bps = (br_ov_mod - br_ov_mkt) * 10000.0 if (math.isfinite(br_ov_mod) and math.isfinite(br_ov_mkt)) else float("nan")
        bt_bps = (br_bt_mod - br_bt_mkt) * 10000.0 if (math.isfinite(br_bt_mod) and math.isfinite(br_bt_mkt)) else float("nan")

        pnl_sum = (_f(r.get("Totals PnL")) if math.isfinite(_f(r.get("Totals PnL"))) else 0.0) + (
            _f(r.get("BTTS PnL")) if math.isfinite(_f(r.get("BTTS PnL"))) else 0.0
        )

        lb_rows.append({
            "Engine Tier": r["Engine Tier"], "Competition": r["Competition"],
            "Exact": exact, "Dir": dir_hit, "Flip": flip, "MAE": mae,
            "O25": ov_hit, "BTTS": bt_hit, "O25_bps": ov_bps, "BTTS_bps": bt_bps, "PnL": pnl_sum,
        })
        if flip == 1 or mae >= 3:
            miss_rows.append((
                r["Date"], r["Engine Tier"], r["Competition"],
                f"{r['Home Team']} vs {r['Away Team']}",
                r["Most Likely Score"], r["Actual Score"], flip, mae,
                r["Shock Alert"], "OPPOSITE-WINNER FLIP" if flip == 1 else "HIGH GOAL VARIANCE (>=3 MAE)",
            ))
        tel_rows.append({
            "Snapshot Date": r["Snapshot Date"],
            "Engine Tier": r["Engine Tier"],
            "Country": r["Country"],
            "Competition": r["Competition"],
            "Date": r["Date"],
            "Home Team": r["Home Team"],
            "Away Team": r["Away Team"],
            "Most Likely Score": r["Most Likely Score"],
            "Actual Score": r["Actual Score"],
            "Exact Hit": exact,
            "Dir Hit": dir_hit,
            "Opposite Flip": flip,
            "Goal MAE": mae,
            "Model P(O2.5)": round(p_ov, 4) if math.isfinite(p_ov) else "",
            "Close Mkt P(O2.5)": round(p_mkt_ov, 4) if math.isfinite(p_mkt_ov) else "",
            "Brier O2.5 Mod": round(br_ov_mod, 5) if math.isfinite(br_ov_mod) else "",
            "Brier O2.5 Mkt": round(br_ov_mkt, 5) if math.isfinite(br_ov_mkt) else "",
            "O2.5 Edge (bps)": round(ov_bps, 1) if math.isfinite(ov_bps) else "",
            "LL O2.5 Mod": round(ll_ov_mod, 4) if math.isfinite(ll_ov_mod) else "",
            "LL O2.5 Mkt": round(ll_ov_mkt, 4) if math.isfinite(ll_ov_mkt) else "",
            "Model P(BTTS)": round(p_bt, 4) if math.isfinite(p_bt) else "",
            "Close Mkt P(BTTS)": round(p_mkt_bt, 4) if math.isfinite(p_mkt_bt) else "",
            "Brier BTTS Mod": round(br_bt_mod, 5) if math.isfinite(br_bt_mod) else "",
            "Brier BTTS Mkt": round(br_bt_mkt, 5) if math.isfinite(br_bt_mkt) else "",
            "BTTS Edge (bps)": round(bt_bps, 1) if math.isfinite(bt_bps) else "",
            "LL BTTS Mod": round(ll_bt_mod, 4) if math.isfinite(ll_bt_mod) else "",
            "LL BTTS Mkt": round(ll_bt_mkt, 4) if math.isfinite(ll_bt_mkt) else "",
            "Close O2.5 Over": round(hrec["ou25_o"], 2) if (hrec and math.isfinite(hrec["ou25_o"])) else "",
            "Close BTTS Yes": round(hrec["btts_y"], 2) if (hrec and math.isfinite(hrec["btts_y"])) else "",
            "Match_URL": r["Match_URL"],
        })

        for ci, (col, _) in enumerate(t1_cols, 1):
            val = r.get(col, "")
            c = ws1.cell(ri, ci, val)
            c.font = f_body
            c.border = border
            c.alignment = left if col in ("Engine Tier", "Country", "Competition", "Home Team", "Away Team", "Shock Alert", "Totals Bet (O/U 2.5)", "BTTS Bet (Yes/No)") else center
            if col in ("Most Likely Score", "Actual Score"):
                c.number_format = "@"
            if ri % 2 == 1:
                c.fill = zebra
            if col == "Actual Score":
                if exact:
                    c.fill = green
                    c.font = f_bold
                elif flip:
                    c.fill = red
                    c.font = f_bold
                elif dir_hit:
                    c.fill = amber
            elif col in ("Totals Result", "BTTS Result"):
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
        ("O2.5 Brier Δ (bps)", 18), ("BTTS Brier Δ (bps)", 18), ("Net PnL (u)", 12),
    ]
    for ci, (lbl, w) in enumerate(lb_hdrs, 1):
        c = ws2.cell(3, ci, lbl)
        c.fill = slate
        c.font = f_hdr
        c.alignment = center
        c.border = border
        ws2.column_dimensions[get_column_letter(ci)].width = w
    ws2.freeze_panes = "A4"

    if lb_rows:
        lb_df = pd.DataFrame(lb_rows)
        for ri, ((tier, comp), grp) in enumerate(lb_df.groupby(["Engine Tier", "Competition"]), 4):
            o_bps = grp["O25_bps"].dropna()
            b_bps = grp["BTTS_bps"].dropna()
            vals = [
                tier, comp, len(grp),
                f"{grp['Exact'].mean()*100:.1f}%", f"{grp['Dir'].mean()*100:.1f}%",
                f"{grp['Flip'].mean()*100:.1f}%", round(float(grp["MAE"].mean()), 2),
                f"{grp['O25'].mean()*100:.1f}%", f"{grp['BTTS'].mean()*100:.1f}%",
                round(float(o_bps.mean()), 1) if len(o_bps) else "",
                round(float(b_bps.mean()), 1) if len(b_bps) else "",
                round(float(grp["PnL"].sum()), 2),
            ]
            for ci, v in enumerate(vals, 1):
                c = ws2.cell(ri, ci, v)
                c.font = f_body
                c.border = border
                c.alignment = left if ci <= 2 else center
                if ci in (10, 11) and isinstance(v, (int, float)):
                    c.fill = green if v < 0 else (red if v > 50 else amber)

    # --- TAB 3: Miss Autopsy ---
    ws3 = wb.create_sheet("Miss Autopsy")
    ws3["A1"] = "MISS AUTOPSY — FLIPS & HIGH-ERROR MATCHES (KANBAN INPUT)"
    ws3["A1"].font = f_title
    ma_hdrs = [
        ("Date", 13), ("Engine Tier", 22), ("Competition", 24), ("Match", 32),
        ("Pred Score", 12), ("Actual Score", 12), ("Flip", 8), ("Goal MAE", 10),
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

    miss_rows.sort(key=lambda x: (-x[6], -x[7]))
    for ri, row_t in enumerate(miss_rows, 4):
        for ci, v in enumerate(row_t, 1):
            c = ws3.cell(ri, ci, v)
            c.font = f_body
            c.border = border
            c.alignment = left if ci in (2, 3, 4, 9, 10) else center
            if ci == 10:
                c.fill = red if row_t[6] == 1 else amber
                c.font = f_bold

    # --- TAB 4: Quant Telemetry (Brier, Log-Loss & Closing Market CLV) ---
    ws4 = wb.create_sheet("Quant Telemetry (Brier & CLV)")
    ws4["A1"] = "DEEP QUANT TELEMETRY — LAW 11 BRIER SCORE, LOG-LOSS & CLOSING-MARKET BENCHMARKING"
    ws4["A1"].font = f_title
    tel_df = pd.DataFrame(tel_rows)
    if len(tel_df):
        for ci, col in enumerate(tel_df.columns, 1):
            c = ws4.cell(3, ci, col)
            c.fill = slate
            c.font = f_hdr
            c.alignment = center
            c.border = border
            ws4.column_dimensions[get_column_letter(ci)].width = 18 if ci <= 7 else 14
        ws4.freeze_panes = "A4"
        for ri, (_, tr) in enumerate(tel_df.iterrows(), 4):
            for ci, col in enumerate(tel_df.columns, 1):
                v = tr[col]
                c = ws4.cell(ri, ci, v)
                c.font = f_body
                c.border = border
                c.alignment = left if col in ("Engine Tier", "Country", "Competition", "Home Team", "Away Team", "Match_URL") else center
                if col in ("Most Likely Score", "Actual Score"):
                    c.number_format = "@"
                if col in ("O2.5 Edge (bps)", "BTTS Edge (bps)") and isinstance(v, (int, float)):
                    c.fill = green if v < 0 else (red if v > 50 else amber)
        _atomic_write_csv(tel_df, out_tel_csv)

    out_xlsx.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_xlsx)


def main() -> int:
    if not MASTER_LEDGER_PATH.exists():
        print(f"No ledger found at {MASTER_LEDGER_PATH}. Run predict_all_upcoming_universe.py first.")
        return 1

    df = pd.read_csv(MASTER_LEDGER_PATH, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    for c in LEDGER_COLUMNS:
        if c not in df.columns:
            df[c] = ""
    df = df[LEDGER_COLUMNS]
    df["Engine Tier"] = df["Engine Tier"].map(_clean_engine_tier)
    df["Most Likely Score"] = df["Most Likely Score"].map(_excel_safe_score)
    df["Actual Score"] = df["Actual Score"].map(_excel_safe_score)

    by_url, by_key = _load_historical_lookup()
    newly_settled = 0
    for idx in df[df["Status"] != "SETTLED"].index:
        u = _normalize_url(df.at[idx, "Match_URL"])
        rec = by_url.get(u) if u else None
        if rec is None:
            dt_p = pd.to_datetime(df.at[idx, "Date"], format="mixed", errors="coerce")
            if pd.notna(dt_p):
                key = (
                    dt_p.strftime("%Y-%m-%d"),
                    canonicalize_team_name(df.at[idx, "Home Team"]),
                    canonicalize_team_name(df.at[idx, "Away Team"]),
                )
                rec = by_key.get(key)
        if rec is None:
            continue
        ah, aa = rec["ah"], rec["aa"]
        t_res, t_pnl = _grade_bet_str(df.at[idx, "Totals Bet (O/U 2.5)"], ah, aa)
        b_res, b_pnl = _grade_bet_str(df.at[idx, "BTTS Bet (Yes/No)"], ah, aa)
        df.at[idx, "Actual Score"] = f"{ah} - {aa}"
        df.at[idx, "Totals Result"] = t_res
        df.at[idx, "BTTS Result"] = b_res
        df.at[idx, "Totals PnL"] = t_pnl
        df.at[idx, "BTTS PnL"] = b_pnl
        df.at[idx, "Status"] = "SETTLED"
        newly_settled += 1

    _atomic_write_csv(df, MASTER_LEDGER_PATH)
    _build_scorecard_and_telemetry(df, by_url, by_key, SCORECARD_XLSX, TELEMETRY_CSV)

    tot_settled = int((df["Status"] == "SETTLED").sum())
    tot_pending = int((df["Status"] != "SETTLED").sum())
    print("=" * 90)
    print("✅ ORACLE SETTLEMENT COMPLETE (CLEAN EXECUTIVE LEDGER + DEEP QUANT TELEMETRY)")
    print(f"   Newly Settled Now : +{newly_settled} | Total Settled: {tot_settled:,} | Pending: {tot_pending:,}")
    print(f"   Executive Ledger  : {MASTER_LEDGER_PATH}")
    print(f"   Deep Telemetry CSV: {TELEMETRY_CSV}")
    print(f"   4-Tab Scorecard   : {SCORECARD_XLSX}")
    print("=" * 90)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
