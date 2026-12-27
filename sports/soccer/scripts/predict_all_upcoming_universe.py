"""
sports/soccer/scripts/predict_all_upcoming_universe.py
========================================================================================
Universal Upcoming Soccer Forecaster — Full Audit-Template Visual Intelligence Edition
========================================================================================
Scores EVERY upcoming fixture in `sports/soccer/data/soccer_upcoming.csv` across the
entire global soccer universe (~281–377+ matches across 3 days) using the full visual
intelligence layout of `premier_league_season_audit_300_matches.xlsx`:
  - Tier 1 (Emerald Green Highlight): English Premier League (Crown Jewel — Option B-2.1
    Forward-Coherent DIBP-MLE serialized `ChampionBundle`).
  - Tier 1 (Mint Green Highlight): All other 11 Trained Green-Tier Oracle Leagues using
    their exact serialized `ChampionBundle` (100% Train/Serve Parity).
  - Tier 2 (Vanilla Dixon-Coles Universe): All remaining global competitions scored via
    Market-Implied (λH, λA) + Diagonal-Inflated Dixon-Coles 10x10 matrix (Forecast Only).

Includes ALL analytical & visual columns:
  - Attack Threat Balance Bar, Shock Alert, Winner Shock (0-10), Most Likely Score,
    Flip Risk % & Flip Risk Flag, Tempo Shock (-10..+10), Tempo Bar, Over/Under 2.5 %,
    BTTS Shock (-10..+10), BTTS Yes/No %, P(DC 1X), P(DC X2), Odds 1X, Odds X2,
    1X2 Fair Probs, Market Odds, Totals/BTTS Decisions, plus Tab 2 `Dixon Coles Matrix`
    for all Tier 1 fixtures and Tab 3 `Competition Summary`.

Output:
  - `sports/soccer/reports/soccer_upcoming_predictions.xlsx`
========================================================================================
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        pass

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from sports.soccer.engine.competition_registry import resolve_competition
from sports.soccer.engine.data_sanitizer import (
    canonicalize_team_name,
    sanitize_odds_dataframe,
)
from sports.soccer.engine.prediction_ledger import MASTER_LEDGER_PATH, append_predictions_to_master_ledger
from sports.soccer.engine.scoreline_harmonizer import compute_3d_market_shocks
from sports.soccer.engine.vnext2_pipeline import (
    PLAIN_ENGLISH_SHOCK_ALERTS,
    ChampionBundle,
    _build_upgraded_dibp_matrix,
    _extract_dibp_matrix_metrics,
    _solve_match_display_xgs,
)

SOCCER_DIR = ROOT_DIR / "sports/soccer"
DATA_DIR = SOCCER_DIR / "data"
REPORTS_DIR = SOCCER_DIR / "reports"
LEAGUES_DIR = SOCCER_DIR / "leagues"

DEFAULT_UPCOMING_CSV = DATA_DIR / "soccer_upcoming.csv"
DEFAULT_OUT_EXCEL = REPORTS_DIR / "soccer_upcoming_predictions.xlsx"


def load_all_champion_bundles() -> Dict[str, ChampionBundle]:
    bundles: Dict[str, ChampionBundle] = {}
    for bp in sorted(LEAGUES_DIR.rglob("models/champion_bundle.joblib")):
        if "archive" in bp.parts:
            continue
        try:
            b: ChampionBundle = joblib.load(bp)
            bundles[b.league_key] = b
        except Exception as exc:
            print(f"[WARN] Could not load bundle {bp}: {exc}")
    return bundles


def format_threat_bar(lh: float, la: float) -> str:
    tot = max(lh + la, 0.01)
    h_pct = int(round(100.0 * lh / tot))
    a_pct = 100 - h_pct
    blocks = max(0, min(10, int(round(h_pct / 10.0))))
    bar = "█" * blocks + "|" + "░" * (10 - blocks)
    return f"◄ {h_pct}% [{bar}] {a_pct}% ►"


def format_tempo_bar(lh: float, la: float) -> str:
    """Visual expected-total-goals tempo bar anchored on 1.5..4.0 expected goals."""
    tot = lh + la
    norm = max(0.0, min(1.0, (tot - 1.50) / 2.50))
    blocks = max(0, min(10, int(round(norm * 10.0))))
    bar = "█" * blocks + "░" * (10 - blocks)
    lbl = "Grind" if tot < 2.25 else ("Fast" if tot >= 3.05 else "Mid")
    return f"[{bar}] {tot:.2f}g ({lbl})"


def compute_flip_risk(mls: str, p_h: float, p_a: float) -> Tuple[float, str]:
    """Computes exact opposite-winner flip probability for the predicted Most Likely Score."""
    try:
        parts = str(mls).split("-")
        h, a = int(parts[0]), int(parts[1])
    except Exception:
        return 0.0, "Safe (Draw)"
    if h > a:
        risk = p_a * 100.0
    elif a > h:
        risk = p_h * 100.0
    else:
        return 0.0, "Safe (Draw)"
    if risk < 20.0:
        flag = "Low Risk"
    elif risk < 35.0:
        flag = "Moderate"
    else:
        flag = "High Flip Risk"
    return round(risk, 1), flag


def _pick_vanilla_coherent_scoreline(mat: np.ndarray, lh: float, la: float) -> str:
    """Coherent Dixon-Coles scoreline selector (low-flip risk-minimized MAP over 10x10 matrix)."""
    n = mat.shape[0]
    p_h = float(np.tril(mat, -1).sum())
    p_a = float(np.triu(mat, 1).sum())
    best_score = "1-1"
    best_val = -1e9
    for h in range(min(n, 7)):
        for a in range(min(n, 7)):
            p_ij = float(mat[h, a])
            if h > a:
                flip_pen = 1.15 * p_a
            elif a > h:
                flip_pen = 1.15 * p_h
            else:
                flip_pen = 0.0
            dist_pen = 0.015 * ((h - lh) ** 2 + (a - la) ** 2)
            score_val = p_ij - 0.12 * flip_pen - dist_pen
            if score_val > best_val:
                best_val = score_val
                best_score = f"{h}-{a}"
    return best_score


def _safe_float(v: Any) -> float:
    try:
        f = float(v)
        return f if math.isfinite(f) else float("nan")
    except (TypeError, ValueError):
        return float("nan")


def _compute_best_dc_odds(row: pd.Series) -> Tuple[Any, Any]:
    """Returns retail DC_FT_1X / DC_FT_X2 if present, else dutched 1X2 equivalent."""
    o1x = _safe_float(row.get("DC_FT_1X"))
    ox2 = _safe_float(row.get("DC_FT_X2"))
    o1, ox, o2 = _safe_float(row.get("FT_HomeOdds")), _safe_float(row.get("FT_DrawOdds")), _safe_float(row.get("FT_AwayOdds"))
    if not math.isfinite(o1x) and math.isfinite(o1) and math.isfinite(ox) and o1 > 1.01 and ox > 1.01:
        o1x = 1.0 / (1.0 / o1 + 1.0 / ox)
    if not math.isfinite(ox2) and math.isfinite(o2) and math.isfinite(ox) and o2 > 1.01 and ox > 1.01:
        ox2 = 1.0 / (1.0 / o2 + 1.0 / ox)
    return (round(o1x, 2) if math.isfinite(o1x) else None), (round(ox2, 2) if math.isfinite(ox2) else None)


def score_vanilla_dc_row(row: pd.Series) -> Dict[str, Any]:
    """Scores any global fixture via Market-Implied (λH, λA) + Diagonal-Inflated Dixon-Coles."""
    oh = _safe_float(row.get("FT_HomeOdds"))
    od = _safe_float(row.get("FT_DrawOdds"))
    oa = _safe_float(row.get("FT_AwayOdds"))
    o25 = _safe_float(row.get("OU25_Over"))
    u25 = _safe_float(row.get("OU25_Under"))
    by = _safe_float(row.get("BTTS_Yes"))
    bn = _safe_float(row.get("BTTS_No"))

    p_mkt_ov = float("nan")
    if math.isfinite(o25) and math.isfinite(u25) and o25 > 1.01 and u25 > 1.01:
        inv_o, inv_u = 1.0 / o25, 1.0 / u25
        if inv_o + inv_u > 0.0:
            p_mkt_ov = float(inv_o / (inv_o + inv_u))
    p_ov_target = p_mkt_ov if math.isfinite(p_mkt_ov) else 0.50

    xh, xa, _, _, _ = _solve_match_display_xgs(
        oh, od, oa, p_ov_target, p_mkt_ov, 1.45, 1.15, -0.06, 0.008,
    )
    lh = float(np.clip(xh, 0.25, 4.20))
    la = float(np.clip(xa, 0.25, 4.20))

    mat = _build_upgraded_dibp_matrix(lh, la, rho=-0.06, delta_diag=0.008)
    _, _, p_h, p_d, p_a, p_o25, p_btts, _ = _extract_dibp_matrix_metrics(mat)
    p_1x = p_h + p_d
    p_x2 = p_d + p_a
    mls = _pick_vanilla_coherent_scoreline(mat, lh, la)
    flip_pct, flip_flag = compute_flip_risk(mls, p_h, p_a)

    # Compute exact 3D market shocks against neutral baseline (1.45 vs 1.15)
    base_mat = _build_upgraded_dibp_matrix(1.45, 1.15, rho=-0.06, delta_diag=0.008)
    _, _, bh0, bd0, ba0, bov0, bbt0, _ = _extract_dibp_matrix_metrics(base_mat)
    sh = compute_3d_market_shocks(
        pd.DataFrame([row]),
        np.array([bh0 + bd0]),
        np.array([bd0 + ba0]),
        np.array([bov0]),
        np.array([bbt0]),
    )[0]
    alert_lbl = PLAIN_ENGLISH_SHOCK_ALERTS.get(sh["shock_alert"], sh["shock_alert"])
    odds_1x, odds_x2 = _compute_best_dc_odds(row)

    return {
        "Tier_Rank": 3,
        "Confidence_Tier": "⚪ VANILLA DC (Universe)",
        "Country": str(row.get("Country", "")),
        "Competition": str(row.get("Competition", "")),
        "Date": str(row.get("Date", "")),
        "Time": str(row.get("Time", "")),
        "HomeTeam": str(row.get("HomeTeam", "")),
        "AwayTeam": str(row.get("AwayTeam", "")),
        "Exp_H": round(lh, 2),
        "Exp_A": round(la, 2),
        "Threat_Bar": format_threat_bar(lh, la),
        "Shock_Alert": alert_lbl,
        "Winner_Shock": sh["winner_shock"],
        "Most_Likely_Score": mls,
        "Flip_Risk_Pct": flip_pct,
        "Flip_Risk_Flag": flip_flag,
        "Tempo_Shock": sh["tempo_shock"],
        "Tempo_Bar": format_tempo_bar(lh, la),
        "Over_25_Pct": round(p_o25 * 100.0, 1),
        "Under_25_Pct": round((1.0 - p_o25) * 100.0, 1),
        "BTTS_Shock": sh["btts_shock"],
        "BTTS_Yes_Pct": round(p_btts * 100.0, 1),
        "BTTS_No_Pct": round((1.0 - p_btts) * 100.0, 1),
        "P_DC_1X": round(p_1x, 3),
        "P_DC_X2": round(p_x2, 3),
        "Odds_1X": odds_1x,
        "Odds_X2": odds_x2,
        "Home_Win_Pct": round(p_h * 100.0, 1),
        "Draw_Pct": round(p_d * 100.0, 1),
        "Away_Win_Pct": round(p_a * 100.0, 1),
        "FT_HomeOdds": round(oh, 2) if math.isfinite(oh) else None,
        "FT_DrawOdds": round(od, 2) if math.isfinite(od) else None,
        "FT_AwayOdds": round(oa, 2) if math.isfinite(oa) else None,
        "OU25_Over": round(o25, 2) if math.isfinite(o25) else None,
        "OU25_Under": round(u25, 2) if math.isfinite(u25) else None,
        "BTTS_Yes_Odds": round(by, 2) if math.isfinite(by) else None,
        "BTTS_No": round(bn, 2) if math.isfinite(bn) else None,
        "URL": str(row.get("URL", "")),
        "Totals_Bet": "FORECAST ONLY (Vanilla)",
        "BTTS_Bet": "FORECAST ONLY (Vanilla)",
        "Engine_Note": "Vanilla Market-Implied Dixon-Coles (Forecast Only)",
    }


def _collapse_6x6(mat: np.ndarray) -> np.ndarray:
    out = np.zeros((6, 6), dtype=float)
    for r in range(mat.shape[0]):
        rr = min(r, 5)
        for c in range(mat.shape[1]):
            cc = min(c, 5)
            out[rr, cc] += mat[r, c]
    return out


def build_universe_workbook(
    df_all: pd.DataFrame,
    tier1_matrices: List[Dict[str, Any]],
    out_excel: Path,
    n_bundles: int,
) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Scoreline Matrix & Totals"

    # Institutional Palette
    navy = PatternFill(start_color="1B365D", end_color="1B365D", fill_type="solid")
    slate = PatternFill(start_color="2B4C7E", end_color="2B4C7E", fill_type="solid")
    epl_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
    oracle_fill = PatternFill(start_color="E2F4E9", end_color="E2F4E9", fill_type="solid")
    zebra_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
    alert_red = PatternFill(start_color="FDE2E2", end_color="FDE2E2", fill_type="solid")
    alert_amber = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
    alert_blue = PatternFill(start_color="DBEAFE", end_color="DBEAFE", fill_type="solid")
    peak_fill = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")

    f_title = Font(name="Segoe UI", size=14, bold=True, color="1B365D")
    f_sub = Font(name="Segoe UI", size=9, italic=True, color="4A5568")
    f_hdr = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
    f_epl = Font(name="Segoe UI", size=9, bold=True, color="006100")
    f_ora = Font(name="Segoe UI", size=9, bold=True, color="155724")
    f_reg = Font(name="Segoe UI", size=9, color="1E293B")
    f_mls = Font(name="Segoe UI", size=10, bold=True, color="0F172A")
    f_bar = Font(name="Consolas", size=8, color="334155")
    f_warn = Font(name="Segoe UI", size=9, bold=True, color="991B1B")
    f_amber = Font(name="Segoe UI", size=9, bold=True, color="92400E")
    f_blue = Font(name="Segoe UI", size=9, bold=True, color="1E40AF")

    center = Alignment(horizontal="center", vertical="center")
    left = Alignment(horizontal="left", vertical="center")
    border = Border(
        left=Side(style="thin", color="CBD5E0"),
        right=Side(style="thin", color="CBD5E0"),
        top=Side(style="thin", color="CBD5E0"),
        bottom=Side(style="thin", color="CBD5E0"),
    )

    n_epl = int((df_all["Tier_Rank"] == 1).sum())
    n_ora = int((df_all["Tier_Rank"] == 2).sum())
    n_van = int((df_all["Tier_Rank"] == 3).sum())

    ws["A1"] = "ORACLE UNIVERSAL SOCCER FORECASTS — FULL VISUAL INTELLIGENCE AUDIT TEMPLATE"
    ws["A1"].font = f_title
    ws["A2"] = (
        f"Total Upcoming Fixtures: {len(df_all)} | ⭐ EPL Crown Jewel (Option B-2.1): {n_epl} | "
        f"🟢 Other Trained Oracle Leagues ({n_bundles - 1} bundles): {n_ora} | "
        f"⚪ Vanilla Dixon-Coles (Global Universe): {n_van}"
    )
    ws["A2"].font = f_sub

    headers = [
        "Confidence Tier", "Date", "Time", "Country", "Competition",
        "Home Team", "Away Team",
        "Exp Goals H (λH)", "Exp Goals A (λA)", "Attack Threat Balance Bar",
        "Shock Alert", "Winner Shock (0-10)", "Most Likely Score",
        "Flip Risk %", "Flip Risk Flag",
        "Tempo Shock (-10..+10)", "Tempo Bar",
        "Over 2.5 Prob %", "Under 2.5 Prob %",
        "BTTS Shock (-10..+10)", "BTTS Yes Prob %", "BTTS No Prob %",
        "P(DC 1X)", "P(DC X2)", "Odds 1X", "Odds X2",
        "Home Win %", "Draw %", "Away Win %",
        "Mkt 1", "Mkt X", "Mkt 2", "Mkt O2.5", "Mkt BTTS Y",
        "Totals Bet (O/U 2.5)", "BTTS Bet (Yes/No)", "Engine / Decision Note",
    ]
    for ci, h in enumerate(headers, 1):
        c = ws.cell(4, ci, h)
        c.fill = navy
        c.font = f_hdr
        c.alignment = center
        c.border = border
    ws.row_dimensions[4].height = 24

    cols_order = [
        "Confidence_Tier", "Date", "Time", "Country", "Competition",
        "HomeTeam", "AwayTeam",
        "Exp_H", "Exp_A", "Threat_Bar",
        "Shock_Alert", "Winner_Shock", "Most_Likely_Score",
        "Flip_Risk_Pct", "Flip_Risk_Flag",
        "Tempo_Shock", "Tempo_Bar",
        "Over_25_Pct", "Under_25_Pct",
        "BTTS_Shock", "BTTS_Yes_Pct", "BTTS_No_Pct",
        "P_DC_1X", "P_DC_X2", "Odds_1X", "Odds_X2",
        "Home_Win_Pct", "Draw_Pct", "Away_Win_Pct",
        "FT_HomeOdds", "FT_DrawOdds", "FT_AwayOdds", "OU25_Over", "BTTS_Yes_Odds",
        "Totals_Bet", "BTTS_Bet", "Engine_Note",
    ]

    for idx, (_, r) in enumerate(df_all.iterrows(), 1):
        row_num = idx + 4
        tr = int(r["Tier_Rank"])
        if tr == 1:
            rfill = epl_fill
            rfont = f_epl
        elif tr == 2:
            rfill = oracle_fill
            rfont = f_ora
        else:
            rfill = zebra_fill if idx % 2 == 0 else white_fill
            rfont = f_reg

        for ci, col_key in enumerate(cols_order, 1):
            val = r[col_key]
            if pd.isna(val):
                val = None
            c = ws.cell(row_num, ci, val)
            c.fill = rfill
            c.border = border

            if col_key == "Most_Likely_Score":
                c.font = f_mls if tr == 3 else rfont
                c.alignment = center
            elif col_key in ("Threat_Bar", "Tempo_Bar"):
                c.font = f_bar
                c.alignment = center
            elif col_key == "Shock_Alert":
                s_val = str(val or "")
                c.alignment = center
                if any(k in s_val for k in ("Flipped", "Upset", "Blowout")):
                    c.fill = alert_red
                    c.font = f_warn
                elif "Goal-Fest" in s_val:
                    c.fill = alert_amber
                    c.font = f_amber
                elif "Grind" in s_val:
                    c.fill = alert_blue
                    c.font = f_blue
                else:
                    c.font = rfont
            elif col_key == "Flip_Risk_Flag":
                c.alignment = center
                if str(val) == "High Flip Risk":
                    c.fill = alert_red
                    c.font = f_warn
                elif str(val) == "Moderate":
                    c.fill = alert_amber
                    c.font = f_amber
                else:
                    c.font = rfont
            elif col_key in ("Confidence_Tier", "Country", "Competition", "HomeTeam", "AwayTeam", "Totals_Bet", "BTTS_Bet", "Engine_Note"):
                c.font = rfont
                c.alignment = left
            else:
                c.font = rfont
                c.alignment = center

            if col_key in ("Over_25_Pct", "Under_25_Pct", "BTTS_Yes_Pct", "BTTS_No_Pct", "Home_Win_Pct", "Draw_Pct", "Away_Win_Pct", "Flip_Risk_Pct", "Winner_Shock", "Tempo_Shock", "BTTS_Shock") and val is not None:
                c.number_format = "0.0"
            elif col_key in ("P_DC_1X", "P_DC_X2") and val is not None:
                c.number_format = "0.000"
            elif col_key in ("Exp_H", "Exp_A", "Odds_1X", "Odds_X2", "FT_HomeOdds", "FT_DrawOdds", "FT_AwayOdds", "OU25_Over", "BTTS_Yes_Odds") and val is not None:
                c.number_format = "0.00"

    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:{get_column_letter(len(headers))}{len(df_all) + 4}"

    # Tab 2: Dixon Coles Matrix (All Tier 1 High-Confidence Matches — FT & HT 6x6 Heatmaps)
    ws_dc = wb.create_sheet(title="Dixon Coles Matrix (Tier 1)")
    cur_r = 1
    goal_cols = ["0 Gls", "1 Gls", "2 Gls", "3 Gls", "4 Gls", "5+ Gls", "Row Sum"]
    for m_idx, item in enumerate(tier1_matrices, 1):
        title_txt = (
            f"⚽ Tier 1 Match #{m_idx} | {item['Competition']} — {item['HomeTeam']} vs {item['AwayTeam']} "
            f"({item['Date']} {item['Time']}) | MLS: {item['MLS']} | {item['Shock_Alert']}"
        )
        ws_dc.cell(cur_r, 1, title_txt).font = Font(name="Segoe UI", size=11, bold=True, color="1B365D")
        cur_r += 1

        ft_6 = _collapse_6x6(item["ft_mat"])
        ht_6 = _collapse_6x6(item["ht_mat"])
        ft_peak = np.unravel_index(np.argmax(ft_6), ft_6.shape)
        ht_peak = np.unravel_index(np.argmax(ht_6), ht_6.shape)

        ws_dc.cell(cur_r, 1, f"FULL-TIME MATRIX (Exp: {item['Exp_H']:.2f} - {item['Exp_A']:.2f})").font = f_epl
        ws_dc.cell(cur_r, 10, f"HALF-TIME MATRIX (Exp: {item['Exp_H']*0.44:.2f} - {item['Exp_A']*0.44:.2f})").font = f_epl
        cur_r += 1

        # Headers
        for offset, label in [(0, f"{item['HomeTeam']} / {item['AwayTeam']}"), (9, f"{item['HomeTeam']} / {item['AwayTeam']}")]:
            c = ws_dc.cell(cur_r, offset + 1, label)
            c.fill = navy
            c.font = f_hdr
            c.alignment = left
            for gi, gl in enumerate(goal_cols, 2):
                ch = ws_dc.cell(cur_r, offset + gi, gl)
                ch.fill = navy
                ch.font = f_hdr
                ch.alignment = center
        cur_r += 1

        for r_g in range(6):
            r_lbl = f"{r_g} Goals" if r_g < 5 else "5+ Goals"
            for offset, mat6, pk in [(0, ft_6, ft_peak), (9, ht_6, ht_peak)]:
                c0 = ws_dc.cell(cur_r, offset + 1, r_lbl)
                c0.fill = slate
                c0.font = f_hdr
                c0.alignment = center
                for c_g in range(6):
                    v = float(mat6[r_g, c_g])
                    cell = ws_dc.cell(cur_r, offset + 2 + c_g, v)
                    cell.number_format = "0.0%"
                    cell.alignment = center
                    cell.border = border
                    if (r_g, c_g) == pk:
                        cell.fill = peak_fill
                        cell.font = f_epl
                    else:
                        cell.font = f_reg
                rs = ws_dc.cell(cur_r, offset + 8, float(mat6[r_g, :].sum()))
                rs.number_format = "0.0%"
                rs.alignment = center
                rs.font = Font(name="Segoe UI", size=9, bold=True, color="1B365D")
                rs.border = border
            cur_r += 1

        # Col sums row
        for offset, mat6 in [(0, ft_6), (9, ht_6)]:
            c0 = ws_dc.cell(cur_r, offset + 1, "Col Sum")
            c0.fill = zebra_fill
            c0.font = Font(name="Segoe UI", size=9, bold=True, color="1B365D")
            c0.alignment = center
            c0.border = border
            for c_g in range(6):
                cs = ws_dc.cell(cur_r, offset + 2 + c_g, float(mat6[:, c_g].sum()))
                cs.number_format = "0.0%"
                cs.alignment = center
                cs.font = Font(name="Segoe UI", size=9, bold=True, color="1B365D")
                cs.border = border
            tot_c = ws_dc.cell(cur_r, offset + 8, float(mat6.sum()))
            tot_c.number_format = "0.0%"
            tot_c.alignment = center
            tot_c.font = Font(name="Segoe UI", size=9, bold=True, color="1B365D")
            tot_c.border = border
        cur_r += 2

    # Tab 3: Competition Summary
    ws2 = wb.create_sheet(title="Competition Summary")
    ws2["A1"] = "UPCOMING UNIVERSE BREAKDOWN BY COMPETITION & ENGINE TIER"
    ws2["A1"].font = f_title
    ws2["A2"] = f"Total Competitions: {df_all.groupby(['Country', 'Competition']).ngroups} | Total Matches: {len(df_all)}"
    ws2["A2"].font = f_sub

    hdr2 = [
        "Confidence Tier", "Country", "Competition", "Matches",
        "Avg Exp λH", "Avg Exp λA", "Avg Over 2.5 %", "Avg BTTS Yes %", "Avg Home Win %", "Avg Flip Risk %",
    ]
    for ci, h in enumerate(hdr2, 1):
        c = ws2.cell(4, ci, h)
        c.fill = slate
        c.font = f_hdr
        c.alignment = center
        c.border = border
    ws2.row_dimensions[4].height = 22

    summary = (
        df_all.groupby(["Tier_Rank", "Confidence_Tier", "Country", "Competition"], as_index=False)
        .agg(
            Matches=("HomeTeam", "count"),
            Avg_H=("Exp_H", "mean"),
            Avg_A=("Exp_A", "mean"),
            Avg_O25=("Over_25_Pct", "mean"),
            Avg_BTTS=("BTTS_Yes_Pct", "mean"),
            Avg_HW=("Home_Win_Pct", "mean"),
            Avg_Flip=("Flip_Risk_Pct", "mean"),
        )
        .sort_values(["Tier_Rank", "Matches", "Country", "Competition"], ascending=[True, False, True, True])
    )
    for idx, (_, s) in enumerate(summary.iterrows(), 1):
        row_num = idx + 4
        tr = int(s["Tier_Rank"])
        rfill = epl_fill if tr == 1 else (oracle_fill if tr == 2 else (zebra_fill if idx % 2 == 0 else white_fill))
        rfont = f_epl if tr == 1 else (f_ora if tr == 2 else f_reg)
        vals = [
            s["Confidence_Tier"], s["Country"], s["Competition"], int(s["Matches"]),
            round(float(s["Avg_H"]), 2), round(float(s["Avg_A"]), 2),
            round(float(s["Avg_O25"]), 1), round(float(s["Avg_BTTS"]), 1),
            round(float(s["Avg_HW"]), 1), round(float(s["Avg_Flip"]), 1),
        ]
        for ci, v in enumerate(vals, 1):
            c = ws2.cell(row_num, ci, v)
            c.fill = rfill
            c.font = rfont
            c.border = border
            c.alignment = left if ci in (1, 2, 3) else center

    ws2.freeze_panes = "A5"
    ws2.auto_filter.ref = f"A4:{get_column_letter(len(hdr2))}{len(summary) + 4}"

    # Auto-fit column widths cleanly
    for sheet in wb.worksheets:
        if sheet.title == "Dixon Coles Matrix (Tier 1)":
            for ci in range(1, 18):
                sheet.column_dimensions[get_column_letter(ci)].width = 24 if ci in (1, 10) else (3 if ci == 9 else 10)
            continue
        for col in sheet.columns:
            col_idx = col[0].column
            max_len = 0
            for cell in col:
                if cell.row <= 2:
                    continue
                v = str(cell.value or "")
                if len(v) > max_len:
                    max_len = len(v)
            sheet.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 3, 10), 42)

    out_excel.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(out_excel))


def main() -> None:
    t0 = time.time()
    parser = argparse.ArgumentParser(description="Universal Upcoming Soccer Forecaster (Full Audit Template)")
    parser.add_argument("--input", type=str, default=str(DEFAULT_UPCOMING_CSV), help="Path to upcoming fixtures CSV")
    parser.add_argument("--out-excel", type=str, default=str(DEFAULT_OUT_EXCEL), help="Output Excel workbook path")
    args = parser.parse_args()

    in_path = Path(args.input)
    if not in_path.exists():
        print(f"[ERROR] Upcoming CSV not found: {in_path}")
        sys.exit(1)

    bundles = load_all_champion_bundles()
    print("=" * 96)
    print(f"UNIVERSAL SOCCER UPCOMING FORECASTER | Loaded {len(bundles)} Trained Oracle Bundles + Vanilla Dixon-Coles")
    print("=" * 96)

    raw_df = pd.read_csv(in_path, low_memory=False)
    if "URL" in raw_df.columns:
        raw_df = raw_df.drop_duplicates(subset=["URL"]).copy()
    clean_df, _ = sanitize_odds_dataframe(raw_df)
    # Upcoming OddsPortal O/U summary rows report cross-book best prices (sharp -1.5%..+2.0% overround),
    # which single-bookmaker [2%, 18%] historical vig checks null out. Restore mathematically valid
    # sharp cross-book pairs (-1.5%..+18.0% overround) for upcoming display & Tempo/BTTS Shock math.
    for c_over, c_under in [("OU25_Over", "OU25_Under"), ("BTTS_Yes", "BTTS_No")]:
        if c_over in raw_df.columns and c_under in raw_df.columns:
            ro = pd.to_numeric(raw_df[c_over], errors="coerce")
            ru = pd.to_numeric(raw_df[c_under], errors="coerce")
            overround = (1.0 / ro) + (1.0 / ru)
            valid_sharp = (ro > 1.01) & (ru > 1.01) & (overround >= 0.985) & (overround <= 1.18)
            restore_mask = valid_sharp & (clean_df[c_over].isna() | clean_df[c_under].isna())
            if restore_mask.any():
                clean_df.loc[restore_mask, c_over] = ro.loc[restore_mask]
                clean_df.loc[restore_mask, c_under] = ru.loc[restore_mask]
    clean_df["HomeTeam"] = clean_df["HomeTeam"].map(canonicalize_team_name)
    clean_df["AwayTeam"] = clean_df["AwayTeam"].map(canonicalize_team_name)
    clean_df["Date_Clean"] = pd.to_datetime(clean_df["Date"], format="mixed", errors="coerce")

    lkeys = []
    for _, r in clean_df.iterrows():
        sp = resolve_competition(str(r.get("Country", "")), str(r.get("Competition", "")))
        lkeys.append(sp.league_key if sp is not None else "")
    clean_df["_lkey"] = lkeys

    rows_out: List[Dict[str, Any]] = []
    tier1_matrices: List[Dict[str, Any]] = []

    # 1. Score Tier 1 Trained Oracle Leagues with their exact ChampionBundles
    trained_mask = clean_df["_lkey"].isin(bundles.keys())
    trained_df = clean_df[trained_mask].copy()

    for lk, grp in trained_df.groupby("_lkey", sort=False):
        b = bundles[lk]
        preds = b.predict_upcoming(grp)
        is_epl = (lk == "premier_league")
        tier_rank = 1 if is_epl else 2
        tier_label = "⭐ EPL ORACLE (Tier 1)" if is_epl else "🟢 TRAINED ORACLE (Tier 1)"

        # Compute exact 3D shocks for this Tier 1 group using bundle's own predictions
        p1x_arr = np.array([float(p["Prob_1X"]) for p in preds], dtype=float)
        px2_arr = np.array([float(p["Prob_X2"]) for p in preds], dtype=float)
        pov_arr = np.array([float(p["Prob_Over_2.5_%"]) / 100.0 for p in preds], dtype=float)
        pbt_arr = np.array([float(p["Prob_BTTS_Yes_%"]) / 100.0 for p in preds], dtype=float)
        shocks = compute_3d_market_shocks(grp.reset_index(drop=True), p1x_arr, px2_arr, pov_arr, pbt_arr)

        for idx_i, (pred, (_, orig)) in enumerate(zip(preds, grp.iterrows())):
            lh = float(pred["Exp_Goals_Home"])
            la = float(pred["Exp_Goals_Away"])
            rho_v = float(b.forward_dc_cfg.get("rho", -0.06)) if b.forward_dc_cfg else -0.06
            dd_v = float(b.forward_dc_cfg.get("delta_diag", 0.008)) if b.forward_dc_cfg else 0.008
            mat = _build_upgraded_dibp_matrix(lh, la, rho=rho_v, delta_diag=dd_v)
            ht_mat = _build_upgraded_dibp_matrix(lh * 0.44, la * 0.44, rho=rho_v, delta_diag=dd_v * 0.5)
            _, _, p_h, p_d, p_a, _, _, _ = _extract_dibp_matrix_metrics(mat)

            mls = str(pred["Most_Likely_Score"])
            flip_pct, flip_flag = compute_flip_risk(mls, p_h, p_a)
            sh = shocks[idx_i]

            t_dec = str(pred.get("Totals_Decision", ""))
            b_dec = str(pred.get("BTTS_Decision", ""))
            if not t_dec.startswith("PASS") or not b_dec.startswith("PASS"):
                note = f"ACTIONABLE: {t_dec} | {b_dec}"
            elif is_epl:
                note = "EPL Option B-2.1 Forward-Coherent DIBP-MLE (Trained)"
            else:
                note = f"Trained Oracle Bundle ({getattr(b, 'display_name', b.league_key)})"

            tier1_matrices.append({
                "Tier_Rank": tier_rank,
                "Date": str(orig.get("Date", "")),
                "Time": str(orig.get("Time", "")),
                "Competition": str(orig.get("Competition", "")),
                "HomeTeam": str(orig.get("HomeTeam", "")),
                "AwayTeam": str(orig.get("AwayTeam", "")),
                "Exp_H": lh,
                "Exp_A": la,
                "MLS": mls,
                "Shock_Alert": str(pred.get("Shock_Alert", "Routine Match")),
                "ft_mat": mat,
                "ht_mat": ht_mat,
            })

            rows_out.append({
                "Tier_Rank": tier_rank,
                "Confidence_Tier": tier_label,
                "Country": str(orig.get("Country", "")),
                "Competition": str(orig.get("Competition", "")),
                "Date": str(orig.get("Date", "")),
                "Time": str(orig.get("Time", "")),
                "HomeTeam": str(orig.get("HomeTeam", "")),
                "AwayTeam": str(orig.get("AwayTeam", "")),
                "Exp_H": round(lh, 2),
                "Exp_A": round(la, 2),
                "Threat_Bar": format_threat_bar(lh, la),
                "Shock_Alert": str(pred.get("Shock_Alert", "Routine Match")),
                "Winner_Shock": sh["winner_shock"],
                "Most_Likely_Score": mls,
                "Flip_Risk_Pct": flip_pct,
                "Flip_Risk_Flag": flip_flag,
                "Tempo_Shock": sh["tempo_shock"],
                "Tempo_Bar": format_tempo_bar(lh, la),
                "Over_25_Pct": round(float(pred["Prob_Over_2.5_%"]), 1),
                "Under_25_Pct": round(float(pred["Prob_Under_2.5_%"]), 1),
                "BTTS_Shock": sh["btts_shock"],
                "BTTS_Yes_Pct": round(float(pred["Prob_BTTS_Yes_%"]), 1),
                "BTTS_No_Pct": round(float(pred["Prob_BTTS_No_%"]), 1),
                "P_DC_1X": round(float(pred["Prob_1X"]), 3),
                "P_DC_X2": round(float(pred["Prob_X2"]), 3),
                "Odds_1X": pred.get("Best_Odds_1X"),
                "Odds_X2": pred.get("Best_Odds_X2"),
                "Home_Win_Pct": round(p_h * 100.0, 1),
                "Draw_Pct": round(p_d * 100.0, 1),
                "Away_Win_Pct": round(p_a * 100.0, 1),
                "FT_HomeOdds": round(float(orig["FT_HomeOdds"]), 2) if pd.notna(orig.get("FT_HomeOdds")) else None,
                "FT_DrawOdds": round(float(orig["FT_DrawOdds"]), 2) if pd.notna(orig.get("FT_DrawOdds")) else None,
                "FT_AwayOdds": round(float(orig["FT_AwayOdds"]), 2) if pd.notna(orig.get("FT_AwayOdds")) else None,
                "OU25_Over": round(float(orig["OU25_Over"]), 2) if pd.notna(orig.get("OU25_Over")) else None,
                "OU25_Under": round(float(orig["OU25_Under"]), 2) if pd.notna(orig.get("OU25_Under")) else None,
                "BTTS_Yes_Odds": round(float(orig["BTTS_Yes"]), 2) if pd.notna(orig.get("BTTS_Yes")) else None,
                "BTTS_No": round(float(orig["BTTS_No"]), 2) if pd.notna(orig.get("BTTS_No")) else None,
                "URL": str(orig.get("URL", "")),
                "Totals_Bet": t_dec,
                "BTTS_Bet": b_dec,
                "Engine_Note": note,
            })

    # 2. Score Tier 2 Vanilla Dixon-Coles for ALL remaining upcoming matches globally
    vanilla_df = clean_df[~trained_mask].copy()
    for _, r in vanilla_df.iterrows():
        rows_out.append(score_vanilla_dc_row(r))

    out_df = pd.DataFrame(rows_out)
    out_df["_dt_sort"] = pd.to_datetime(out_df["Date"] + " " + out_df["Time"].astype(str), format="mixed", errors="coerce")
    out_df = out_df.sort_values(
        ["Tier_Rank", "_dt_sort", "Country", "Competition", "HomeTeam"],
        ascending=[True, True, True, True, True],
    ).drop(columns=["_dt_sort"]).reset_index(drop=True)

    tier1_matrices.sort(key=lambda x: (x["Tier_Rank"], x["Date"], x["Time"], x["HomeTeam"]))

    out_excel = Path(args.out_excel)
    build_universe_workbook(out_df, tier1_matrices, out_excel, len(bundles))
    led_stats = append_predictions_to_master_ledger(out_df)

    n_epl = int((out_df["Tier_Rank"] == 1).sum())
    n_ora = int((out_df["Tier_Rank"] == 2).sum())
    n_van = int((out_df["Tier_Rank"] == 3).sum())
    print(f"DONE in {time.time() - t0:.2f}s -> Scored {len(out_df)} upcoming matches!")
    print(f"  ⭐ EPL Crown Jewel (Tier 1) : {n_epl}")
    print(f"  🟢 Trained Oracle (Tier 1)  : {n_ora}")
    print(f"  ⚪ Vanilla DC (Universe)    : {n_van}")
    print(f"  Workbook saved to           : {out_excel}")
    print(
        f"  Master Ledger Updated       : {MASTER_LEDGER_PATH} "
        f"(+{led_stats['added_new']} new, ~{led_stats['updated_same_day']} same-day refreshed, "
        f"total={led_stats['total_ledger_rows']:,})"
    )


if __name__ == "__main__":
    main()
