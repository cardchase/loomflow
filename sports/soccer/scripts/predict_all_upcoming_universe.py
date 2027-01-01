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
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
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
    _project_coherent_bayes_scoreline,
    _solve_match_display_xgs,
)
from sports.soccer.engine.vnext5_consensus import compute_vnext5_universe_intel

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
    st_v = _extract_dibp_matrix_metrics(mat)
    _, _, p_h, p_d, p_a, p_o25, p_btts, _ = st_v
    p_1x = p_h + p_d
    p_x2 = p_d + p_a
    bh_v, ba_v = _project_coherent_bayes_scoreline(
        mat, st_v, {"cb_alpha_flip": 0.90, "cb_use_l2": 1.0, "cb_w_l2": 0.70}
    )
    mls = f"{bh_v}-{ba_v}"
    v5_u = compute_vnext5_universe_intel(mat, swing_mult=0.56, consensus_label="⚪ Matrix Median", agreement=95)
    chaos_lbl, chaos_tone = compute_chaos_tail_watch(mat)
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
        "Direction_Bar_3Way": v5_u["dir_bar_3way"],
        "Winner_Confidence": v5_u["winner_confidence"],
        "Likely_Total_Int": v5_u["likely_total_int"],
        "Goal_Consensus": v5_u["goal_consensus"],
        "Target_Goals_5M": v5_u["target_goals_5m"],
        "Goal_Swing": f"±{v5_u['goal_swing']:.2f}",
        "Goal_Range": v5_u["goal_range"],
        "Goal_0g_Pct": v5_u["goal_bins"][0],
        "Goal_1g_Pct": v5_u["goal_bins"][1],
        "Goal_2g_Pct": v5_u["goal_bins"][2],
        "Goal_3g_Pct": v5_u["goal_bins"][3],
        "Goal_4g_Pct": v5_u["goal_bins"][4],
        "Goal_5p_Pct": v5_u["goal_bins"][5],
        "Top3_Consensus_Scores": v5_u["top3_scores"],
        "Chaos_Tail_Watch": chaos_lbl,
        "Chaos_Tail_Tone": chaos_tone,
        "Model_Agreement": v5_u["agreement"],
        "Is_VNext5": False,
        "Model_Diag": {
            "engine_type": "Vanilla Market-Implied Dixon-Coles",
            "dibp_tot": round(lh + la, 2),
            "dibp_ov25_pct": round(p_o25 * 100.0, 1),
            "rec_ov25_pct": round(p_o25 * 100.0, 1),
            "dibp_btts_pct": round(p_btts * 100.0, 1),
            "rec_btts_pct": round(p_btts * 100.0, 1),
            "spec_totals": "Vanilla Market-Implied DIBP (No ML Specialists)",
            "spec_btts": "Vanilla Market-Implied DIBP (No ML Specialists)",
        },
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
        "Model_Version": "Vanilla DC (Market-Implied)",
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


def build_threat_bar_richtext(lh: float, la: float) -> CellRichText:
    """High-contrast 2-way Attack Threat bar: Dark Navy Home vs Visible Slate Grey Away."""
    tot = max(lh + la, 0.01)
    h_pct = int(round(100.0 * lh / tot))
    a_pct = 100 - h_pct
    nh = max(0, min(10, int(round(h_pct / 10.0))))
    na = 10 - nh
    f_home = InlineFont(rFont="Consolas", sz=9, b=True, color="1B365D")
    f_away = InlineFont(rFont="Consolas", sz=9, b=True, color="64748B")
    f_sep = InlineFont(rFont="Consolas", sz=9, b=True, color="94A3B8")
    blocks: List[TextBlock] = [TextBlock(f_home, f"{h_pct:2d}% ")]
    if nh > 0:
        blocks.append(TextBlock(f_home, "█" * nh))
    blocks.append(TextBlock(f_sep, "│"))
    if na > 0:
        blocks.append(TextBlock(f_away, "█" * na))
    blocks.append(TextBlock(f_away, f" {a_pct:2d}%"))
    return CellRichText(*blocks)


def build_direction_bar_richtext(ph_pct: float, pd_pct: float, pa_pct: float) -> CellRichText:
    """High-contrast 3-way Direction Balance bar with H/X/A numbers inside colored zones."""
    ih = int(round(ph_pct))
    ix = int(round(pd_pct))
    ia = max(0, 100 - ih - ix)
    width = 12
    nh = max(1 if ih >= 5 else 0, int(round(ih / 100.0 * width)))
    nx = max(1 if ix >= 5 else 0, int(round(ix / 100.0 * width)))
    na = max(1 if ia >= 5 else 0, width - nh - nx)
    f_home = InlineFont(rFont="Consolas", sz=9, b=True, color="1B365D")
    f_draw = InlineFont(rFont="Consolas", sz=9, b=True, color="B45309")
    f_away = InlineFont(rFont="Consolas", sz=9, b=True, color="475569")
    f_sep = InlineFont(rFont="Consolas", sz=9, b=True, color="94A3B8")
    return CellRichText(
        TextBlock(f_home, f"{'█' * nh} H{ih:2d}"),
        TextBlock(f_sep, " │ "),
        TextBlock(f_draw, f"{'█' * nx} X{ix:2d}"),
        TextBlock(f_sep, " │ "),
        TextBlock(f_away, f"{'█' * na} A{ia:2d}"),
    )


def build_tempo_bar_richtext(lh: float, la: float) -> CellRichText:
    """High-contrast Tempo Bar: color-coded solid fill + visible silver-grey track."""
    tot = lh + la
    norm = max(0.0, min(1.0, (tot - 1.50) / 2.50))
    filled = max(0, min(10, int(round(norm * 10.0))))
    empty = 10 - filled
    if tot < 2.25:
        lbl, hex_c = "Grind", "1D4ED8"
    elif tot >= 3.05:
        lbl, hex_c = "Fast", "B91C1C"
    else:
        lbl, hex_c = "Mid", "0F766E"
    f_fill = InlineFont(rFont="Consolas", sz=9, b=True, color=hex_c)
    f_track = InlineFont(rFont="Consolas", sz=9, b=False, color="94A3B8")
    blocks: List[TextBlock] = []
    if filled > 0:
        blocks.append(TextBlock(f_fill, "█" * filled))
    if empty > 0:
        blocks.append(TextBlock(f_track, "█" * empty))
    blocks.append(TextBlock(f_fill, f" {tot:.2f}g ({lbl})"))
    return CellRichText(*blocks)


def _compute_pillar_statuses(agr: Any, is_v5: bool, diag: Optional[Dict[str, Any]]) -> Tuple[str, str, str, str, int, str]:
    """
    Returns (dot, w_tag, g_tag, b_tag, score_int, narrative) for Option 2 W·G·B badge
    and the Deep Dive Model Consensus tab.
    """
    if not is_v5:
        d = diag or {}
        eng = str(d.get("engine_type", "Vanilla Market-Implied Dixon-Coles"))
        return "⚪", "—", "—", "—", -1, f"Single-matrix model ({eng}) — not yet upgraded to 3-Head + 5-Model Consensus."

    v = int(round(float(agr or 0)))
    d = diag or {}
    d_win = float(d.get("delta_win_pct", 0.0) or 0.0)
    d_gls = float(d.get("delta_gls", 0.0) or 0.0)
    d_btts = float(d.get("delta_btts_pct", 0.0) or 0.0)

    w_tag = "W!" if abs(d_win) >= 4.0 else "W✓"
    if d_gls >= 0.20:
        g_tag = "G↑"
    elif d_gls <= -0.20:
        g_tag = "G↓"
    else:
        g_tag = "G✓"
    if d_btts >= 4.0:
        b_tag = "B↑"
    elif d_btts <= -4.0:
        b_tag = "B↓"
    else:
        b_tag = "B✓"

    if v >= 96 and w_tag == "W✓" and g_tag == "G✓" and b_tag == "B✓":
        dot = "🟢"
    elif v >= 90:
        dot = "🟡"
    else:
        dot = "🔴"

    pulls: List[str] = []
    if w_tag != "W✓":
        pulls.append(f"Winner shifted {d_win:+.1f}%")
    if g_tag == "G↑":
        pulls.append(f"ML Goals pulling HIGHER ({d_gls:+.2f}g vs DIBP)")
    elif g_tag == "G↓":
        pulls.append(f"ML Goals pulling LOWER ({d_gls:+.2f}g vs DIBP)")
    if b_tag == "B↑":
        pulls.append(f"BTTS pulling HIGHER ({d_btts:+.1f}%)")
    elif b_tag == "B↓":
        pulls.append(f"BTTS pulling LOWER ({d_btts:+.1f}%)")

    votes = d.get("m5_votes") or []
    spread = d.get("m5_spread")
    v_str = ""
    if votes:
        from collections import Counter
        top_g, top_n = Counter(votes).most_common(1)[0]
        v_str = f" | 5-Model Goal Vote: {top_n}/5 on {top_g}g (spread {spread:.2f}g)" if spread is not None else f" | 5-Model Goal Vote: {top_n}/5 on {top_g}g"

    if not pulls:
        if v >= 96:
            narr = f"All 3 Heads Aligned (Score {v}/100): Winner, Goals & BTTS fit cleanly into one scoreline grid{v_str}."
        else:
            narr = f"Mild grid stretch (Score {v}/100, ML Goals {d_gls:+.2f}g vs DIBP){v_str}."
    else:
        narr = f"Split (Score {v}/100) — {'; '.join(pulls)}{v_str}."
    return dot, w_tag, g_tag, b_tag, v, narr


def build_agreement_richtext(agr: Any, is_v5: bool, diag: Optional[Dict[str, Any]]) -> Tuple[CellRichText, str]:
    """Option 2 colored badge: '🟢 97 │ W✓ G✓ B✓' / '🟡 92 │ W✓ G↓ B✓' / '⚪ — │ Single Model'."""
    dot, w_tag, g_tag, b_tag, v, _ = _compute_pillar_statuses(agr, is_v5, diag)
    f_ok = InlineFont(rFont="Segoe UI", sz=9, b=True, color="155724")
    f_warn = InlineFont(rFont="Segoe UI", sz=9, b=True, color="B45309")
    f_bad = InlineFont(rFont="Segoe UI", sz=9, b=True, color="991B1B")
    f_muted = InlineFont(rFont="Segoe UI", sz=9, b=False, color="475569")
    f_sep = InlineFont(rFont="Segoe UI", sz=9, b=False, color="94A3B8")

    if not is_v5:
        return CellRichText(TextBlock(f_muted, "⚪ — │ Single Model")), "neutral"

    f_head = f_ok if dot == "🟢" else (f_warn if dot == "🟡" else f_bad)
    fw = f_ok if w_tag == "W✓" else (f_bad if dot == "🔴" else f_warn)
    fg = f_ok if g_tag == "G✓" else (f_bad if dot == "🔴" else f_warn)
    fb = f_ok if b_tag == "B✓" else (f_bad if dot == "🔴" else f_warn)

    rt = CellRichText(
        TextBlock(f_head, f"{dot} {v:2d}"),
        TextBlock(f_sep, " │ "),
        TextBlock(fw, f"{w_tag} "),
        TextBlock(fg, f"{g_tag} "),
        TextBlock(fb, b_tag),
    )
    tone = "green" if dot == "🟢" else ("amber" if dot == "🟡" else "red")
    return rt, tone


def compute_highest_conviction_goal(r: pd.Series) -> str:
    """Collapses 0g..5+g into single peak bucket + probability string, e.g. '3g (22.3%)'."""
    labels = ["0g", "1g", "2g", "3g", "4g", "5+g"]
    keys = ["Goal_0g_Pct", "Goal_1g_Pct", "Goal_2g_Pct", "Goal_3g_Pct", "Goal_4g_Pct", "Goal_5p_Pct"]
    vals = [float(r.get(k, 0.0) or 0.0) for k in keys]
    best_i = int(np.argmax(vals))
    return f"{labels[best_i]} ({vals[best_i]:.1f}%)"


def compute_chaos_tail_watch(
    mat: np.ndarray,
    p_4plus_override: Any = None,
    league_avg_goals: float = 2.75,
) -> Tuple[str, str]:
    """
    Val-verified Chaos / Tail Watch badge (3/3 Val Folds: -12.6 bps EPL, -20.5 bps Championship):
      - Uses reconciled vNext.5 P(4+g) = Goal_4g_% + Goal_5p_% when available (slashing ECE in half).
      - Applies empirical 0.85x game-state damping on 3+ margin blowouts (teams ease off at 3-0).
      - Uses league-relative thresholds anchored to each league's real Poisson 4+g base rate
        so Powder Keg / Tail Watch / Low Chaos reflect actual league-native tail percentiles.
    """
    n = mat.shape[0]
    g = np.arange(n)
    H, A = np.meshgrid(g, g, indexing="ij")
    if p_4plus_override is not None and math.isfinite(float(p_4plus_override)):
        p_4plus = float(p_4plus_override)
    else:
        p_4plus = float(mat[(H + A) >= 4].sum()) * 100.0
    # Empirical game-state damping (0.85x): real teams rotate/coast at 3-0
    p_blow = float(mat[np.abs(H - A) >= 3].sum()) * 100.0 * 0.85

    # League-native 4+g base rate from league's true avg_goals (e.g. EPL ~35%, Championship ~23%)
    lam_lg = float(np.clip(league_avg_goals, 2.0, 3.6))
    base_4p = (1.0 - sum(math.exp(-lam_lg) * (lam_lg ** k) / math.factorial(k) for k in range(4))) * 100.0
    hi_cut = min(48.0, max(30.0, base_4p + 8.0))     # ~Top 15% of league (EPL ~44%, Champ ~31%)
    mid_cut = min(40.0, max(25.5, base_4p + 2.0))    # ~Top 35% of league (EPL ~38%, Champ ~26%)
    low_cut = max(16.0, min(28.0, base_4p - 6.0))    # ~Bot 20% of league (EPL ~28%, Champ ~19%)

    tail_4p = sorted(
        [(f"{h}-{a}", float(mat[h, a])) for h in range(min(n, 7)) for a in range(min(n, 7)) if (h + a) >= 4],
        key=lambda x: x[1],
        reverse=True,
    )
    tail_blow = sorted(
        [(f"{h}-{a}", float(mat[h, a])) for h in range(min(n, 7)) for a in range(min(n, 7)) if abs(h - a) >= 3],
        key=lambda x: x[1],
        reverse=True,
    )
    top2_4p = " / ".join(sc for sc, _ in tail_4p[:2])
    top2_bl = " / ".join(sc for sc, _ in tail_blow[:2])

    if p_4plus >= hi_cut:
        return f"🔥 Powder Keg: {top2_4p} ({p_4plus:.0f}% 4+g)", "red"
    if p_4plus >= mid_cut:
        return f"⚡ Tail Watch: {top2_4p} ({p_4plus:.0f}% 4+g)", "amber"
    if p_blow >= 18.0:
        return f"💥 Blowout Tail: {top2_bl} ({p_blow:.0f}% 3+m)", "amber"
    if p_4plus <= low_cut and p_blow < 12.0:
        return f"🧊 Low Chaos ({p_4plus:.0f}% 4+g)", "blue"
    return f"⚪ Standard ({p_4plus:.0f}% 4+g)", "neutral"


def format_market_conviction(prob_pct: Any, side1: str, side2: str) -> Tuple[str, str]:
    """
    Val-verified 5-tier conviction badge for O2.5 & BTTS (verified across 1,800 Val matches):
      >=60%: 🔥 Strong side1 | 55-60%: 🟢 Lean side1 | 45-55%: ⚪ Toss-Up
      40-45%: 🔵 Lean side2  | <=40%:  ❄️ Strong side2
    """
    try:
        p = float(prob_pct)
    except (TypeError, ValueError):
        return "⚪ —", "neutral"
    if p >= 60.0:
        return f"🔥 Strong {side1} ({p:.0f}%)", "green"
    if p >= 55.0:
        return f"🟢 Lean {side1} ({p:.0f}%)", "green"
    if p <= 40.0:
        return f"❄️ Strong {side2} ({100.0 - p:.0f}%)", "blue"
    if p <= 45.0:
        return f"🔵 Lean {side2} ({100.0 - p:.0f}%)", "blue"
    return f"⚪ Toss-Up ({p:.0f}%)", "neutral"


def compute_conviction_grade(r: pd.Series) -> Tuple[str, str]:
    """
    1-Click Master Conviction Filter (Val-verified across 1,800 matches: EPL + Championship):
      - 🏆 A+ Lock:     Tier 1 + Agreement>=95 + Goal Consensus>=4/5 (or non-v5) + >=2 Strong pillars
                        (Val proven: EPL 60.1% Dir / 64.7% O2.5 / 60.8% BTTS / 10.1% Flip;
                         Champ 58.8% Dir / 64.7% O2.5 / 70.6% BTTS / 5.9% Flip)
      - ⭐ A Strong:    Tier 1 + Agreement>=94 + >=2 Clear/Lean pillars (with at least 1 strong/clear)
      - 🟡 B Lean:      Tier 1 + Agreement>=90 + >=1 Clear/Lean pillar
      - ⚪ C Pass:      Tier 1 Coin-flips / toss-ups / split heads
      - ⚪ Vanilla:     Global Vanilla DC Universe (Forecast Only)
    """
    tr = int(r.get("Tier_Rank", 3))
    if tr == 3:
        return "⚪ Vanilla (Forecast)", "neutral"

    is_v5 = bool(r.get("Is_VNext5", False))
    agr = float(r.get("Model_Agreement", 95) or 95) if is_v5 else 95.0
    gc = str(r.get("Goal_Consensus", ""))
    gc_ok = (not is_v5) or ("100%" in gc) or ("80%" in gc)

    wc_str = str(r.get("Winner_Confidence", ""))
    win_strong = "🔥" in wc_str
    win_clear = win_strong or ("Clear Fav" in wc_str)

    pov = float(r.get("Over_25_Pct", 50.0) or 50.0)
    pbt = float(r.get("BTTS_Yes_Pct", 50.0) or 50.0)
    ov_strong = (pov >= 60.0) or (pov <= 40.0)
    ov_lean = (pov >= 55.0) or (pov <= 45.0)
    bt_strong = (pbt >= 60.0) or (pbt <= 40.0)
    bt_lean = (pbt >= 55.0) or (pbt <= 45.0)

    strong_cnt = int(win_strong) + int(ov_strong) + int(bt_strong)
    clear_cnt = int(win_clear) + int(ov_lean) + int(bt_lean)

    if agr >= 95.0 and gc_ok and ((win_strong and (ov_strong or bt_strong)) or strong_cnt >= 2):
        return "🏆 A+ Lock", "gold"
    if agr >= 94.0 and clear_cnt >= 2 and (win_clear or ov_strong or bt_strong):
        return "⭐ A Strong", "green"
    if agr >= 90.0 and clear_cnt >= 1:
        return "🟡 B Lean", "amber"
    return "⚪ C Pass / Noise", "neutral"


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
    center_wrap = Alignment(horizontal="center", vertical="center", wrap_text=True)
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
        f"Total Upcoming Fixtures: {len(df_all)} | ⭐ EPL Crown Jewel (Oracle vNext.5): {n_epl} | "
        f"🟢 Other Trained Oracle Leagues ({n_bundles - 1} bundles): {n_ora} | "
        f"⚪ Vanilla Dixon-Coles (Global Universe): {n_van} | Full 0g–5+g Matrix on Tab 2"
    )
    ws["A2"].font = f_sub

    # Exact Director-approved column order from example.xlsx (with 1-Click Conviction Grade in Col H)
    headers = [
        "Confidence Tier", "Date", "Time", "Country", "Competition",
        "Home Team", "Away Team",
        "Conviction Grade\n(1-Click Filter)", "Model Agreement\n(W·G·B)", "Winner Confidence", "Goal Consensus %",
        "Attack Threat (2-Way)", "Direction Balance (3-Way H|X|A)", "Tempo Bar",
        "Most Likely Score", "Exp Goals H (λH)", "Exp Goals A (λA)",
        "Likely Total (Int)", "Total Goals\n(5-Model Exp)", "⚽ ±Δ\nSwing", "Goal Range",
        "Highest Conviction Goals",
        "Chaos / Tail Watch",
        "Top-3 Consensus Scores",
        "Over 2.5 Prob %", "Under 2.5 Prob %", "O2.5 Conviction",
        "BTTS Yes Prob %", "BTTS No Prob %", "BTTS Conviction",
        "Shock Alert",
        "Home Win %", "Draw %", "Away Win %",
        "Winner Shock (0-10)", "Flip Risk %", "Flip Risk Flag",
        "Tempo Shock (-10..+10)", "BTTS Shock (-10..+10)",
        "P(DC 1X)", "P(DC X2)", "Odds 1X", "Odds X2",
        "Mkt 1", "Mkt X", "Mkt 2", "Mkt O2.5", "Mkt BTTS Y",
        "Totals Bet (O/U 2.5)", "BTTS Bet (Yes/No)", "Engine / Decision Note",
    ]
    for ci, h in enumerate(headers, 1):
        c = ws.cell(4, ci, h)
        c.fill = navy
        c.font = f_hdr
        c.alignment = center_wrap
        c.border = border
    ws.row_dimensions[4].height = 46

    cols_order = [
        "Confidence_Tier", "Date", "Time", "Country", "Competition",
        "HomeTeam", "AwayTeam",
        "Conviction_Grade", "Model_Agreement", "Winner_Confidence", "Goal_Consensus",
        "Threat_Bar", "Direction_Bar_3Way", "Tempo_Bar",
        "Most_Likely_Score", "Exp_H", "Exp_A",
        "Likely_Total_Int", "Target_Goals_5M", "Goal_Swing", "Goal_Range",
        "Highest_Conviction_Goals",
        "Chaos_Tail_Watch",
        "Top3_Consensus_Scores",
        "Over_25_Pct", "Under_25_Pct", "O25_Conviction",
        "BTTS_Yes_Pct", "BTTS_No_Pct", "BTTS_Conviction",
        "Shock_Alert",
        "Home_Win_Pct", "Draw_Pct", "Away_Win_Pct",
        "Winner_Shock", "Flip_Risk_Pct", "Flip_Risk_Flag",
        "Tempo_Shock", "BTTS_Shock",
        "P_DC_1X", "P_DC_X2", "Odds_1X", "Odds_X2",
        "FT_HomeOdds", "FT_DrawOdds", "FT_AwayOdds", "OU25_Over", "BTTS_Yes_Odds",
        "Totals_Bet", "BTTS_Bet", "Engine_Note",
    ]

    heat_fills = [
        PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid"),  # < 10%
        PatternFill(start_color="E0F2FE", end_color="E0F2FE", fill_type="solid"),  # 10-16%
        PatternFill(start_color="BAE6FD", end_color="BAE6FD", fill_type="solid"),  # 16-22%
        PatternFill(start_color="86EFAC", end_color="86EFAC", fill_type="solid"),  # 22-26%
        PatternFill(start_color="22C55E", end_color="22C55E", fill_type="solid"),  # Peak
    ]
    f_peak_w = Font(name="Segoe UI", size=9, bold=True, color="FFFFFF")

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

        is_v5 = bool(r.get("Is_VNext5", False))
        lh_v = float(r.get("Exp_H", 1.35) or 1.35)
        la_v = float(r.get("Exp_A", 1.15) or 1.15)
        ph_v = float(r.get("Home_Win_Pct", 40.0) or 40.0)
        pd_v = float(r.get("Draw_Pct", 28.0) or 28.0)
        pa_v = float(r.get("Away_Win_Pct", 32.0) or 32.0)

        for ci, col_key in enumerate(cols_order, 1):
            agr_tone = None
            conv_tone = None
            grade_tone = None
            if col_key == "Conviction_Grade":
                val, grade_tone = compute_conviction_grade(r)
            elif col_key == "Highest_Conviction_Goals":
                val = compute_highest_conviction_goal(r)
            elif col_key == "O25_Conviction":
                val, conv_tone = format_market_conviction(r.get("Over_25_Pct"), "Over", "Under")
            elif col_key == "BTTS_Conviction":
                val, conv_tone = format_market_conviction(r.get("BTTS_Yes_Pct"), "Yes", "No")
            elif col_key == "Conviction_Grade":
                c.alignment = center
                if grade_tone == "gold":
                    c.fill = PatternFill(start_color="FDE047", end_color="FDE047", fill_type="solid")
                    c.font = Font(name="Segoe UI", size=9, bold=True, color="713F12")
                elif grade_tone == "green":
                    c.fill = peak_fill
                    c.font = f_ora
                elif grade_tone == "amber":
                    c.fill = alert_amber
                    c.font = f_amber
                else:
                    c.font = rfont
            elif col_key == "Model_Agreement":
                val, agr_tone = build_agreement_richtext(r.get("Model_Agreement"), is_v5, r.get("Model_Diag"))
            elif col_key == "Threat_Bar":
                val = build_threat_bar_richtext(lh_v, la_v)
            elif col_key == "Direction_Bar_3Way":
                val = build_direction_bar_richtext(ph_v, pd_v, pa_v)
            elif col_key == "Tempo_Bar":
                val = build_tempo_bar_richtext(lh_v, la_v)
            else:
                val = r[col_key]
                if pd.isna(val):
                    val = None

            c = ws.cell(row_num, ci, val)
            c.fill = rfill
            c.border = border

            if col_key in ("Most_Likely_Score", "Likely_Total_Int"):
                c.font = f_mls if tr == 3 else rfont
                c.alignment = center
            elif col_key in ("Threat_Bar", "Direction_Bar_3Way", "Tempo_Bar"):
                c.alignment = center
            elif col_key == "Conviction_Grade":
                c.alignment = center
                if grade_tone == "gold":
                    c.fill = PatternFill(start_color="FDE047", end_color="FDE047", fill_type="solid")
                    c.font = Font(name="Segoe UI", size=9, bold=True, color="713F12")
                elif grade_tone == "green":
                    c.fill = peak_fill
                    c.font = f_ora
                elif grade_tone == "amber":
                    c.fill = alert_amber
                    c.font = f_amber
                else:
                    c.font = rfont
            elif col_key == "Model_Agreement":
                c.alignment = center
                if agr_tone == "green":
                    c.fill = peak_fill
                elif agr_tone == "amber":
                    c.fill = alert_amber
                elif agr_tone == "red":
                    c.fill = alert_red
            elif col_key in ("O25_Conviction", "BTTS_Conviction"):
                c.alignment = center
                if conv_tone == "green":
                    c.fill = peak_fill
                    c.font = f_ora
                elif conv_tone == "blue":
                    c.fill = alert_blue
                    c.font = f_blue
                else:
                    c.font = rfont
            elif col_key == "Highest_Conviction_Goals":
                c.alignment = center
                c.fill = peak_fill
                c.font = f_ora
            elif col_key == "Chaos_Tail_Watch":
                c.alignment = center
                ct = str(r.get("Chaos_Tail_Tone", "neutral"))
                if ct == "red":
                    c.fill = alert_red
                    c.font = f_warn
                elif ct == "amber":
                    c.fill = alert_amber
                    c.font = f_amber
                elif ct == "blue":
                    c.fill = alert_blue
                    c.font = f_blue
                else:
                    c.font = rfont
            elif col_key in ("Winner_Confidence", "Goal_Consensus"):
                s_v = str(val or "")
                c.alignment = center
                if "🔥" in s_v or "100%" in s_v or "80%" in s_v or "Clear Fav" in s_v:
                    c.fill = peak_fill
                    c.font = f_ora
                elif "🟡" in s_v:
                    c.fill = alert_amber
                    c.font = f_amber
                elif "🔴" in s_v:
                    c.fill = alert_red
                    c.font = f_warn
                else:
                    c.font = rfont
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
            elif col_key in ("Confidence_Tier", "Country", "Competition", "HomeTeam", "AwayTeam", "Top3_Consensus_Scores", "Totals_Bet", "BTTS_Bet", "Engine_Note"):
                c.font = rfont
                c.alignment = left
            else:
                c.font = rfont
                c.alignment = center

            if col_key in ("Over_25_Pct", "Under_25_Pct", "BTTS_Yes_Pct", "BTTS_No_Pct", "Home_Win_Pct", "Draw_Pct", "Away_Win_Pct", "Flip_Risk_Pct", "Winner_Shock", "Tempo_Shock", "BTTS_Shock") and val is not None:
                c.number_format = "0.0"
            elif col_key in ("P_DC_1X", "P_DC_X2") and val is not None:
                c.number_format = "0.000"
            elif col_key in ("Exp_H", "Exp_A", "Target_Goals_5M", "Odds_1X", "Odds_X2", "FT_HomeOdds", "FT_DrawOdds", "FT_AwayOdds", "OU25_Over", "BTTS_Yes_Odds") and val is not None:
                c.number_format = "0.00"

    ws.freeze_panes = "H5"
    ws.auto_filter.ref = f"A4:{get_column_letter(len(headers))}{len(df_all) + 4}"

    # Tab 2: Full Goal Distribution (0g..5+g Heatmap for Every Match)
    ws_gd = wb.create_sheet(title="Goal Distribution (0g-5+g)")
    ws_gd["A1"] = "FULL MATCH GOAL DISTRIBUTION MATRIX (0g – 5+g PROBABILITIES)"
    ws_gd["A1"].font = f_title
    ws_gd["A2"] = f"Total Matches: {len(df_all)} | Green Peak Cell = Highest Conviction Goal Count shown on Sheet 1"
    ws_gd["A2"].font = f_sub

    gd_headers = [
        "Confidence Tier", "Date", "Time", "Country", "Competition",
        "Home Team", "Away Team",
        "Most Likely Score", "Likely Total (Int)", "Total Goals\n(5-Model Exp)",
        "Goal Range", "Highest Conviction Goals",
        "0g", "1g", "2g", "3g", "4g", "5+g",
    ]
    for ci, h in enumerate(gd_headers, 1):
        c = ws_gd.cell(4, ci, h)
        c.fill = navy
        c.font = f_hdr
        c.alignment = center_wrap
        c.border = border
    ws_gd.row_dimensions[4].height = 38

    gd_keys = [
        "Confidence_Tier", "Date", "Time", "Country", "Competition",
        "HomeTeam", "AwayTeam",
        "Most_Likely_Score", "Likely_Total_Int", "Target_Goals_5M",
        "Goal_Range", "Highest_Conviction_Goals",
        "Goal_0g_Pct", "Goal_1g_Pct", "Goal_2g_Pct", "Goal_3g_Pct", "Goal_4g_Pct", "Goal_5p_Pct",
    ]
    for idx, (_, r) in enumerate(df_all.iterrows(), 1):
        row_num = idx + 4
        tr = int(r["Tier_Rank"])
        rfill = epl_fill if tr == 1 else (oracle_fill if tr == 2 else (zebra_fill if idx % 2 == 0 else white_fill))
        rfont = f_epl if tr == 1 else (f_ora if tr == 2 else f_reg)
        g_vals = [float(r.get(k, 0.0) or 0.0) for k in ("Goal_0g_Pct", "Goal_1g_Pct", "Goal_2g_Pct", "Goal_3g_Pct", "Goal_4g_Pct", "Goal_5p_Pct")]
        max_gv = max(g_vals) if g_vals else 0.0

        for ci, col_key in enumerate(gd_keys, 1):
            val = compute_highest_conviction_goal(r) if col_key == "Highest_Conviction_Goals" else r[col_key]
            if pd.isna(val):
                val = None
            c = ws_gd.cell(row_num, ci, val)
            c.fill = rfill
            c.border = border
            if col_key in ("Goal_0g_Pct", "Goal_1g_Pct", "Goal_2g_Pct", "Goal_3g_Pct", "Goal_4g_Pct", "Goal_5p_Pct"):
                c.alignment = center
                c.number_format = '0.0"%"'
                fv = float(val or 0.0)
                if fv >= max_gv - 0.01 and max_gv > 0:
                    c.fill = heat_fills[4]
                    c.font = f_peak_w
                elif fv >= 22.0:
                    c.fill = heat_fills[3]
                    c.font = f_ora
                elif fv >= 16.0:
                    c.fill = heat_fills[2]
                    c.font = f_reg
                elif fv >= 10.0:
                    c.fill = heat_fills[1]
                    c.font = f_reg
                else:
                    c.fill = heat_fills[0]
                    c.font = f_reg
            elif col_key in ("O25_Conviction", "BTTS_Conviction"):
                c.alignment = center
                if conv_tone == "green":
                    c.fill = peak_fill
                    c.font = f_ora
                elif conv_tone == "blue":
                    c.fill = alert_blue
                    c.font = f_blue
                else:
                    c.font = rfont
            elif col_key == "Highest_Conviction_Goals":
                c.alignment = center
                c.fill = peak_fill
                c.font = f_ora
            elif col_key == "Chaos_Tail_Watch":
                c.alignment = center
                ct = str(r.get("Chaos_Tail_Tone", "neutral"))
                if ct == "red":
                    c.fill = alert_red
                    c.font = f_warn
                elif ct == "amber":
                    c.fill = alert_amber
                    c.font = f_amber
                elif ct == "blue":
                    c.fill = alert_blue
                    c.font = f_blue
                else:
                    c.font = rfont
            elif col_key in ("Confidence_Tier", "Country", "Competition", "HomeTeam", "AwayTeam"):
                c.font = rfont
                c.alignment = left
            else:
                c.font = rfont
                c.alignment = center
                if col_key == "Target_Goals_5M" and val is not None:
                    c.number_format = "0.00"
    ws_gd.freeze_panes = "H5"
    ws_gd.auto_filter.ref = f"A4:{get_column_letter(len(gd_headers))}{len(df_all) + 4}"

    # Tab 3: Model Consensus (Deep Dive — Individual Models & Plain-English Agreement Diagnostics)
    ws_mc = wb.create_sheet(title="Model Consensus (Deep Dive)")
    ws_mc["A1"] = "MODEL CONSENSUS DEEP DIVE — INDIVIDUAL MODEL PREDICTIONS & AGREEMENT DIAGNOSTICS"
    ws_mc["A1"].font = f_title
    ws_mc["A2"] = (
        "Full per-model transparency: Head 2A (DIBP-MLE + XGB-Poisson + LGBM-Poisson) | "
        "Head 2B 5-Model Min-Delta Ensemble (LightGBM-L1, CatBoost-MAE, XGB-PseudoHuber, Huber Linear, Quantile-0.50) | "
        "Active League Specialists (Totals & BTTS)"
    )
    ws_mc["A2"].font = f_sub

    mc_headers = [
        "Confidence Tier", "Date", "Time", "Competition", "Home Team", "Away Team",
        "Model Agreement\n(W·G·B)", "Plain-English Consensus Breakdown",
        "Engine Type",
        "DIBP-MLE\nTotal", "XGBoost\nPoisson", "LightGBM\nPoisson", "Head 2A\nBlended Exp", "ML Goal Pull\n(Δ vs DIBP)",
        "M1: LightGBM\n(L1 MAE)", "M2: CatBoost\n(MAE)", "M3: XGBoost\n(PseudoHuber)", "M4: Huber\n(Linear)", "M5: Quantile\n(0.50 Med)",
        "5M Spread\n(Max-Min)", "5M Vote Tally\n(Rounded Int)",
        "DIBP\nO2.5 %", "Final\nO2.5 %", "DIBP\nBTTS %", "Final\nBTTS %",
        "Active League Specialists — Totals (O2.5 %)", "Active League Specialists — BTTS (Yes %)",
    ]
    for ci, h in enumerate(mc_headers, 1):
        c = ws_mc.cell(4, ci, h)
        c.fill = navy
        c.font = f_hdr
        c.alignment = center_wrap
        c.border = border
    ws_mc.row_dimensions[4].height = 46

    for idx, (_, r) in enumerate(df_all.iterrows(), 1):
        row_num = idx + 4
        tr = int(r["Tier_Rank"])
        rfill = epl_fill if tr == 1 else (oracle_fill if tr == 2 else (zebra_fill if idx % 2 == 0 else white_fill))
        rfont = f_epl if tr == 1 else (f_ora if tr == 2 else f_reg)
        is_v5 = bool(r.get("Is_VNext5", False))
        d = r.get("Model_Diag") if isinstance(r.get("Model_Diag"), dict) else {}
        rt_agr, agr_tone = build_agreement_richtext(r.get("Model_Agreement"), is_v5, d)
        _, _, _, _, _, narr = _compute_pillar_statuses(r.get("Model_Agreement"), is_v5, d)

        votes = d.get("m5_votes") or []
        vote_tally = ""
        if votes:
            from collections import Counter
            vote_tally = " | ".join(f"{cnt}/5 → {g}g" for g, cnt in Counter(votes).most_common())
        else:
            vote_tally = "—"

        mc_vals = [
            r["Confidence_Tier"], r["Date"], r["Time"], r["Competition"], r["HomeTeam"], r["AwayTeam"],
            rt_agr, narr,
            d.get("engine_type", "Vanilla Market-Implied Dixon-Coles"),
            d.get("dibp_tot"), d.get("xgb_pois"), d.get("lgb_pois"), d.get("exp_tot_h2a"), d.get("delta_gls"),
            d.get("m5_lgb"), d.get("m5_cat"), d.get("m5_xgb"), d.get("m5_hub"), d.get("m5_q50"),
            d.get("m5_spread"), vote_tally,
            d.get("dibp_ov25_pct"), d.get("rec_ov25_pct"), d.get("dibp_btts_pct"), d.get("rec_btts_pct"),
            d.get("spec_totals", "Head 2A (XGB-Pois + LGB-Pois + DIBP) + Head 2B (5M)"),
            d.get("spec_btts", "Head 3 (DIBP-MLE + IPFP Reconciled)"),
        ]
        for ci, v in enumerate(mc_vals, 1):
            c = ws_mc.cell(row_num, ci, v)
            c.fill = rfill
            c.border = border
            if ci == 7:
                c.alignment = center
                if agr_tone == "green":
                    c.fill = peak_fill
                elif agr_tone == "amber":
                    c.fill = alert_amber
                elif agr_tone == "red":
                    c.fill = alert_red
            elif ci in (1, 4, 5, 6, 8, 9, 26, 27):
                c.font = rfont
                c.alignment = left
            else:
                c.font = rfont
                c.alignment = center
                if ci in (10, 11, 12, 13, 15, 16, 17, 18, 19, 20) and v is not None:
                    c.number_format = "0.00"
                elif ci == 14 and v is not None:
                    c.number_format = "+0.00;-0.00;0.00"
                    if abs(float(v)) >= 0.20:
                        c.fill = alert_amber
                        c.font = f_amber
                elif ci in (22, 23, 24, 25) and v is not None:
                    c.number_format = '0.0"%"'
    ws_mc.freeze_panes = "G5"
    ws_mc.auto_filter.ref = f"A4:{get_column_letter(len(mc_headers))}{len(df_all) + 4}"

    mc_widths = [
        18.0, 12.0, 7.5, 16.5, 18.0, 18.0,
        20.5, 54.0, 30.0,
        10.5, 10.5, 10.5, 11.5, 11.5,
        11.5, 11.5, 12.0, 10.5, 11.5,
        10.5, 18.0,
        9.5, 9.5, 9.5, 9.5,
        42.0, 38.0,
    ]
    for ci, w in enumerate(mc_widths, 1):
        ws_mc.column_dimensions[get_column_letter(ci)].width = w

    # Tab 4: Dixon Coles Matrix (All Tier 1 High-Confidence Matches — Filterable FT & HT 6x6 Heatmaps)
    ws_dc = wb.create_sheet(title="Dixon Coles Matrix (Tier 1)")
    dc_blue_fills = [
        PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid"),  # < 2%
        PatternFill(start_color="EFF6FF", end_color="EFF6FF", fill_type="solid"),  # 2-5%
        PatternFill(start_color="DBEAFE", end_color="DBEAFE", fill_type="solid"),  # 5-8%
        PatternFill(start_color="93C5FD", end_color="93C5FD", fill_type="solid"),  # 8-12%
        PatternFill(start_color="3B82F6", end_color="3B82F6", fill_type="solid"),  # >= 12%
    ]
    gold_fill = PatternFill(start_color="FDE047", end_color="FDE047", fill_type="solid")
    f_gold = Font(name="Segoe UI", size=9, bold=True, color="713F12")
    f_blue_hi = Font(name="Segoe UI", size=9, bold=True, color="FFFFFF")
    f_filter_dim = Font(name="Segoe UI", size=8, color="94A3B8")
    f_footer = Font(name="Segoe UI", size=9, bold=True, color="1B365D")
    footer_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")

    # Row 1: Filterable Master Header (Cols A-D carry Country/Competition/Date/Match on EVERY row of each
    # 12-row block so Excel AutoFilter keeps the entire 6x6 matrix intact when filtering!)
    ws_dc.cell(1, 1, "Country").fill = navy
    ws_dc.cell(1, 2, "Competition").fill = navy
    ws_dc.cell(1, 3, "Kickoff").fill = navy
    ws_dc.cell(1, 4, "Match").fill = navy
    for ci in range(1, 5):
        c = ws_dc.cell(1, ci)
        c.font = f_hdr
        c.alignment = center
        c.border = border
    c_banner = ws_dc.cell(1, 5, "DIXON-COLES FULL-TIME & HALF-TIME SCORELINE MATRICES (Filter Cols A–D to isolate any League or Match!)")
    c_banner.fill = navy
    c_banner.font = f_hdr
    c_banner.alignment = left
    for ci in range(6, 22):
        ws_dc.cell(1, ci).fill = navy
    ws_dc.row_dimensions[1].height = 24

    cur_r = 2
    goal_cols = ["0 Gls", "1 Gls", "2 Gls", "3 Gls", "4 Gls", "5+ Gls", "Row Sum"]
    # Matrix starts at Column E (offset 4 -> Col 5) for FT, and Column N (offset 13 -> Col 14) for HT
    FT_OFF = 4
    HT_OFF = 13

    for m_idx, item in enumerate(tier1_matrices, 1):
        block_start = cur_r
        kickoff_str = f"{item['Date']} {item['Time']}".strip()
        match_lbl = f"{item['HomeTeam']} vs {item['AwayTeam']}"
        country_str = str(item.get("Country", ""))
        comp_str = str(item.get("Competition", ""))

        def _stamp_filter_cols(r_idx: int, is_header_row: bool = False) -> None:
            vals = (country_str, comp_str, kickoff_str, match_lbl)
            for ci, v in enumerate(vals, 1):
                cell = ws_dc.cell(r_idx, ci, v)
                cell.font = f_epl if is_header_row else f_filter_dim
                cell.alignment = left if ci in (1, 2, 4) else center
                cell.fill = epl_fill if is_header_row else white_fill
                cell.border = border

        # Row 1 of block: Match Title Banner
        _stamp_filter_cols(cur_r, is_header_row=True)
        title_txt = (
            f"⚽ Match #{m_idx} | {comp_str} — {match_lbl} ({kickoff_str}) | "
            f"Predicted MLS: {item['MLS']} | {item['Shock_Alert']}"
        )
        c_t = ws_dc.cell(cur_r, FT_OFF + 1, title_txt)
        c_t.font = Font(name="Segoe UI", size=11, bold=True, color="1B365D")
        cur_r += 1

        ft_6 = _collapse_6x6(item["ft_mat"])
        ht_6 = _collapse_6x6(item["ht_mat"])
        try:
            mls_h, mls_a = [min(int(x), 5) for x in str(item["MLS"]).split("-")]
        except Exception:
            mls_h, mls_a = -1, -1
        ht_peak = np.unravel_index(np.argmax(ht_6), ht_6.shape)

        # Row 2 of block: FT / HT Subheaders
        _stamp_filter_cols(cur_r)
        ws_dc.cell(cur_r, FT_OFF + 1, f"FULL-TIME MATRIX (Exp: {item['Exp_H']:.2f} - {item['Exp_A']:.2f})  |  Predicted MLS: {item['MLS']}").font = f_epl
        ws_dc.cell(cur_r, HT_OFF + 1, f"HALF-TIME MATRIX (Exp: {item['Exp_H']*0.44:.2f} - {item['Exp_A']*0.44:.2f})").font = f_epl
        cur_r += 1

        # Row 3 of block: Column Headers
        _stamp_filter_cols(cur_r)
        for offset in (FT_OFF, HT_OFF):
            c = ws_dc.cell(cur_r, offset + 1, f"{item['HomeTeam']} / {item['AwayTeam']}")
            c.fill = navy
            c.font = f_hdr
            c.alignment = left
            for gi, gl in enumerate(goal_cols, 2):
                ch = ws_dc.cell(cur_r, offset + gi, gl)
                ch.fill = navy
                ch.font = f_hdr
                ch.alignment = center
        cur_r += 1

        # Rows 4-9 of block: 0..5+ Goals rows with Blue Probability Heatmap + Gold MLS cell
        for r_g in range(6):
            _stamp_filter_cols(cur_r)
            r_lbl = f"{r_g} Goals" if r_g < 5 else "5+ Goals"
            for offset, mat6, is_ft in [(FT_OFF, ft_6, True), (HT_OFF, ht_6, False)]:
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
                    if is_ft and (r_g, c_g) == (mls_h, mls_a):
                        cell.fill = gold_fill
                        cell.font = f_gold
                    elif (not is_ft) and (r_g, c_g) == ht_peak:
                        cell.fill = gold_fill
                        cell.font = f_gold
                    elif v >= 0.12:
                        cell.fill = dc_blue_fills[4]
                        cell.font = f_blue_hi
                    elif v >= 0.08:
                        cell.fill = dc_blue_fills[3]
                        cell.font = f_reg
                    elif v >= 0.05:
                        cell.fill = dc_blue_fills[2]
                        cell.font = f_reg
                    elif v >= 0.02:
                        cell.fill = dc_blue_fills[1]
                        cell.font = f_reg
                    else:
                        cell.fill = dc_blue_fills[0]
                        cell.font = f_reg
                rs = ws_dc.cell(cur_r, offset + 8, float(mat6[r_g, :].sum()))
                rs.number_format = "0.0%"
                rs.alignment = center
                rs.font = Font(name="Segoe UI", size=9, bold=True, color="1B365D")
                rs.border = border
            cur_r += 1

        # Row 10 of block: Col Sum
        _stamp_filter_cols(cur_r)
        for offset, mat6 in [(FT_OFF, ft_6), (HT_OFF, ht_6)]:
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
        cur_r += 1

        # Row 11 of block: Institutional Summary Footer (Matrix Implied 1X2 / O2.5 / BTTS + Predicted MLS & Top-3)
        _stamp_filter_cols(cur_r)
        _, _, ph_m, pd_m, pa_m, po_m, pb_m, _ = _extract_dibp_matrix_metrics(item["ft_mat"])
        flat_top3 = sorted(
            [(f"{h}-{a}", float(ft_6[h, a]) * 100.0) for h in range(6) for a in range(6)],
            key=lambda x: x[1],
            reverse=True,
        )[:3]
        top3_lbl = " · ".join(f"{sc} ({pr:.1f}%)" for sc, pr in flat_top3)
        left_foot = (
            f"Matrix Implied: Home {ph_m*100:.1f}% | Draw {pd_m*100:.1f}% | Away {pa_m*100:.1f}%  •  "
            f"O2.5 {po_m*100:.1f}% | BTTS {pb_m*100:.1f}%"
        )
        right_foot = f"Predicted MLS: {item['MLS']} (Gold)  |  Top 3: {top3_lbl}"
        c_lf = ws_dc.cell(cur_r, FT_OFF + 1, left_foot)
        c_lf.font = f_footer
        c_lf.fill = footer_fill
        for ci in range(FT_OFF + 2, FT_OFF + 9):
            ws_dc.cell(cur_r, ci).fill = footer_fill
        c_rf = ws_dc.cell(cur_r, HT_OFF + 1, right_foot)
        c_rf.font = f_footer
        c_rf.fill = footer_fill
        for ci in range(HT_OFF + 2, HT_OFF + 9):
            ws_dc.cell(cur_r, ci).fill = footer_fill
        cur_r += 1

        # Row 12 of block: Clean spacer row (still stamped in Cols A-D so filter preserves visual separation!)
        _stamp_filter_cols(cur_r)
        ws_dc.row_dimensions[cur_r].height = 10
        cur_r += 1

    ws_dc.freeze_panes = "E2"
    ws_dc.auto_filter.ref = f"A1:U{max(2, cur_r - 1)}"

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

    # Tab 6: Ground Glossary & Visual Legend (Extensive, Human-First, Exact Column Letters, 1 Row Per Value!)
    ws_gl = wb.create_sheet(title="Glossary & Legend")
    ws_gl["A1"] = "ORACLE GROUND GLOSSARY — EVERY SHEET, COLUMN LETTER, VALUE & SYMBOL EXPLAINED IN PLAIN ENGLISH"
    ws_gl["A1"].font = f_title
    ws_gl["A2"] = (
        "Tip: Filter Col B (Col Letter) or Col C (Column Name) to look up ANY cell on the board instantly! "
        "Full deep-math & code bible: sports/soccer/research/GROUND_GLOSSARY.md"
    )
    ws_gl["A2"].font = f_sub

    gl_headers = [
        "Sheet / Tab",
        "Col Letter",
        "Column Name",
        "Value / Symbol / Icon",
        "What This Means (Simple Plain English)",
        "When It Triggers & How to Use It",
        "Math / Code Reference",
    ]
    for ci, h in enumerate(gl_headers, 1):
        c = ws_gl.cell(4, ci, h)
        c.fill = navy
        c.font = f_hdr
        c.alignment = center_wrap
        c.border = border
    ws_gl.row_dimensions[4].height = 30

    # Dynamically look up exact Sheet 1 column letters so this Glossary can NEVER drift out of sync!
    s1_col = {k: f"Col {get_column_letter(i + 1)}" for i, k in enumerate(cols_order)}
    S1 = "Sheet 1: Scoreline Matrix"
    S2 = "Tab 2: Goal Distribution"
    S3 = "Tab 3: Model Consensus"
    S4 = "Tab 4: Dixon Coles Matrix"
    S5 = "Tab 5: Competition Summary"

    # Each tuple: (sheet, col_letter, col_name, value_badge, plain_english, trigger_and_action, math_ref, badge_tone)
    gl_rows = [
        # --- COL A: CONFIDENCE TIER ---
        (S1, s1_col["Confidence_Tier"], "Confidence Tier", "⭐ EPL ORACLE (Tier 1)",
         "Our Crown-Jewel English Premier League model (full Oracle vNext.5 engine trained on 5,100+ EPL matches).",
         "Highest data quality & live calibration (beats Bet365 closing lines on BOTH O2.5 & BTTS). Emerald green row.",
         "EPL ChampionBundle (vNext.5)", "green"),
        (S1, s1_col["Confidence_Tier"], "Confidence Tier", "🟢 TRAINED ORACLE (Tier 1)",
         "A dedicated league-trained Oracle model built specifically for that competition's DNA (14 trained bundles: Championship, Serie A, Ligue 1, A-League, Bundesliga, etc.).",
         "Mint green row. Trusted league-specific forecasts; vNext.5 leagues include full 3-Head + 5-Model consensus.",
         "League ChampionBundle (.joblib)", "green"),
        (S1, s1_col["Confidence_Tier"], "Confidence Tier", "⚪ VANILLA DC (Universe)",
         "A global match from a league we have NOT trained a custom ML model for yet — scored using Bet365 market-implied Dixon-Coles math.",
         "White/grey row. Forecast-only reference (NEVER bets). Filter out via Col A or Col H when building your Tier 1 shortlist.",
         "score_vanilla_dc_row()", "neutral"),

        # --- COLS B-G: MATCH IDENTITY ---
        (S1, "Cols B–G", "Date / Time / Country / Competition / Home / Away", "(Pinned Match Info)",
         "Kickoff date, kickoff time, country, league, and standardized Home vs Away club names.",
         "Frozen on the left (H5 freeze pane) so you always see which match you are reading as you scroll right.",
         "data_sanitizer.py", "neutral"),

        # --- COL H: CONVICTION GRADE (1-CLICK MASTER FILTER) ---
        (S1, s1_col["Conviction_Grade"], "Conviction Grade (1-Click Filter)", "🏆 A+ Lock",
         "Our absolute highest-conviction Tier 1 games where the whole engine agrees cleanly across Winner, Goals, and BTTS.",
         "Triggers when: Tier 1 + Agreement ≥ 95 + Goal Consensus ≥ 4/5 + at least 2 Strong pillars (e.g. Strong Fav + Strong O2.5/BTTS). Proven on 1,800 Val matches: EPL 60.1% Dir / 64.7% O2.5 / 60.8% BTTS (10% Flip); Champ 58.8% Dir / 64.7% O2.5 / 70.6% BTTS (5.9% Flip). ACTION: Primary 1-click shortlist!",
         "compute_conviction_grade()", "gold"),
        (S1, s1_col["Conviction_Grade"], "Conviction Grade (1-Click Filter)", "⭐ A Strong",
         "Strong, clean Tier 1 play with solid alignment across multiple pillars — one step below A+ Lock.",
         "Triggers when: Tier 1 + Agreement ≥ 94 + at least 2 Clear/Lean pillars (including at least 1 Clear Fav or Strong O2.5/BTTS). Proven Val: EPL 53.1% Dir / 57.0% O2.5; Champ 51.6% Dir / 59.1% O2.5. ACTION: Secondary shortlist.",
         "compute_conviction_grade()", "green"),
        (S1, s1_col["Conviction_Grade"], "Conviction Grade (1-Click Filter)", "🟡 B Lean",
         "Mild directional or goal lean on a Tier 1 game, but missing multi-pillar backing.",
         "Triggers when: Tier 1 + Agreement ≥ 90 + at least 1 Lean pillar. Higher variance — only use if you have a specific matchday angle.",
         "compute_conviction_grade()", "amber"),
        (S1, s1_col["Conviction_Grade"], "Conviction Grade (1-Click Filter)", "⚪ C Pass / Noise",
         "Coin-flip or conflicted Tier 1 match with no strong edge on Winner, O2.5, or BTTS.",
         "Triggers when: coin-flip winner + 45–55% toss-up O2.5/BTTS or split heads. Proven Val: EPL only 32.2% Dir / 40.0% O2.5. ACTION: Skip / Pass.",
         "compute_conviction_grade()", "neutral"),
        (S1, s1_col["Conviction_Grade"], "Conviction Grade (1-Click Filter)", "⚪ Vanilla (Forecast)",
         "Global non-trained fixture (Vanilla Dixon-Coles universe).",
         "Automatically separated from A+/A/B/C so filtering to 🏆 A+ Lock or ⭐ A Strong gives 100% pure Trained Tier 1 matches in one click.",
         "compute_conviction_grade()", "neutral"),

        # --- COL I: MODEL AGREEMENT (W·G·B) ---
        (S1, s1_col["Model_Agreement"], "Model Agreement (W·G·B)", "🟢 96–100 │ W✓ G✓ B✓",
         "All 3 specialist heads — Winner (W), Goals (G), and BTTS (B) — tell the exact same match story with zero contradiction.",
         "Number (0–100) measures how little the 9×9 scoreline grid had to bend to satisfy all 3 heads. Green ≥ 96 = smooth, high-trust fit.",
         "100 * exp(-8 * KL(P||P0)) — reconcile_3heads_ipfp()", "green"),
        (S1, s1_col["Model_Agreement"], "Model Agreement (W·G·B)", "🟡 90–95 │ W✓ G↓ B✓ (or G↑ / B↓ / W!)",
         "Mild tug-of-war between our specialist heads — the colored arrow tells you EXACTLY which head is pulling!",
         "G↓ = ML Goal models pulling LOWER than Dixon-Coles (≥ -0.20g) | G↑ = pulling HIGHER (≥ +0.20g) | B↓/B↑ = BTTS shifting ≥ 4% | W! = Winner shifting ≥ 4%. Check Tab 3 for exact numbers.",
         "reconcile_3heads_ipfp() + _compute_pillar_statuses()", "amber"),
        (S1, s1_col["Model_Agreement"], "Model Agreement (W·G·B)", "🔴 <90 │ Clash",
         "Noticeable disagreement between the ML goal models and the Dixon-Coles scoreline grid.",
         "Score < 90 means the math had to stretch hard to reconcile the heads. ACTION: Warning light — inspect Tab 3 before trusting the scoreline.",
         "reconcile_3heads_ipfp()", "red"),
        (S1, s1_col["Model_Agreement"], "Model Agreement (W·G·B)", "⚪ — │ Single Model",
         "This league has not been upgraded to the 3-Head Oracle vNext.5 engine yet (runs on a single matrix).",
         "No 3-head cross-check exists yet for this league (currently EPL, Championship, Serie A, Ligue 1 & A-League are on vNext.5).",
         "Non-vNext.5 / Vanilla DC", "neutral"),

        # --- COL J: WINNER CONFIDENCE ---
        (S1, s1_col["Winner_Confidence"], "Winner Confidence", "🔥 76–100 · Strong Fav",
         "Clear, lopsided favorite — the #1 most likely 1X2 outcome leads #2 by a huge margin.",
         "Score 76–100 (e.g. Arsenal 82% vs Draw 13%). Best anchor for straight wins or low-flip direction calls.",
         "clip((p1 - p2) / 0.46 * 100) — dir_clarity_0_100()", "green"),
        (S1, s1_col["Winner_Confidence"], "Winner Confidence", "🟢 51–75 · Clear Fav",
         "Solid, trustworthy favorite with a meaningful edge over the draw/underdog.",
         "Score 51–75. Reliable favorite lean (still check Flip Risk % in Col AH).",
         "dir_clarity_0_100()", "green"),
        (S1, s1_col["Winner_Confidence"], "Winner Confidence", "🟡 26–50 · Slight Lean",
         "Modest edge toward one side, but draw or upset is very live.",
         "Score 26–50. Better suited for Double Chance (1X / X2) or goal markets than straight 1X2.",
         "dir_clarity_0_100()", "amber"),
        (S1, s1_col["Winner_Confidence"], "Winner Confidence", "🔴 0–25 · Coin-Flip",
         "Dead-even matchup where Home, Draw, and Away are bunched tightly together.",
         "Score 0–25. Do NOT force a winner call here — look at Totals / BTTS or skip.",
         "dir_clarity_0_100()", "red"),

        # --- COL K: GOAL CONSENSUS % ---
        (S1, s1_col["Goal_Consensus"], "Goal Consensus %", "🟢 100% (5/5)",
         "All 5 of our independent ML goal models (LightGBM, CatBoost, XGBoost, Huber, Quantile) voted for the EXACT same rounded total goals!",
         "Unanimous 5-model agreement. Highest confidence in Likely Total (Int) and Goal Range. See all 5 individual numbers on Tab 3.",
         "format_goal_consensus() — Head 2B", "green"),
        (S1, s1_col["Goal_Consensus"], "Goal Consensus %", "🟢 80% (4/5)",
         "4 out of 5 diverse ML goal models agree on the same integer goal count (1 slight outlier).",
         "Strong consensus across model families.",
         "format_goal_consensus() — Head 2B", "green"),
        (S1, s1_col["Goal_Consensus"], "Goal Consensus %", "🟡 60% (3/5)",
         "3 models vote one goal count, 2 models vote the neighboring count (borderline e.g. 2.48g vs 2.55g).",
         "Match sits right on a boundary (e.g. 2g vs 3g). Check Total Goals (5-Model Exp) in Col S.",
         "format_goal_consensus() — Head 2B", "amber"),
        (S1, s1_col["Goal_Consensus"], "Goal Consensus %", "⚪ Matrix Median",
         "Fallback label for leagues not yet upgraded to the 5-Model vNext.5 ensemble.",
         "Uses the 50th-percentile median of the Dixon-Coles matrix instead of 5 separate ML models.",
         "compute_vnext5_universe_intel()", "neutral"),

        # --- COLS L, M, N: VISUAL BARS ---
        (S1, s1_col["Threat_Bar"], "Attack Threat (2-Way)", "Navy █ │ Grey █  (e.g. 68% ███████│███ 32%)",
         "Visual tug-of-war showing each team's share of expected goals: Home % (Dark Navy) vs Away % (Slate Grey).",
         "Pure attacking share = λH / (λH + λA). 75%+ Navy = dominant Home attack; 50/50 = evenly matched attacks.",
         "build_threat_bar_richtext()", "neutral"),
        (S1, s1_col["Direction_Bar_3Way"], "Direction Balance (3-Way H|X|A)", "Navy H │ Amber X │ Grey A",
         "Full 3-way match probability bar with exact Home (H), Draw (X), and Away (A) percentages printed right inside each colored segment.",
         "Dark Navy = Home Win % | Warm Amber = Draw % | Slate Grey = Away Win %. Sums to 100%.",
         "build_direction_bar_richtext()", "neutral"),
        (S1, s1_col["Tempo_Bar"], "Tempo Bar", "Blue (Grind) / Teal (Mid) / Crimson (Fast)",
         "Expected total goals (λH + λA) plotted on a 1.5g to 4.0g speed gauge against a visible silver-grey track.",
         "Blue < 2.25g (Grind) | Teal 2.25–3.04g (Mid) | Crimson ≥ 3.05g (Fast). Instant pace check!",
         "build_tempo_bar_richtext()", "neutral"),

        # --- COLS O–U: SCORELINE & GOALS BLOCK ---
        (S1, s1_col["Most_Likely_Score"], "Most Likely Score", "e.g. 2-1, 1-0, 0-0, 3-0",
         "Our single sharpest predicted exact scoreline — 100% consistent with Over 2.5 %, BTTS %, and Double Chance.",
         "Guaranteed 0 contradictions (never predicts 2-1 when Under 2.5 is favored). Includes fair 0-0 grind logic on true coin-flip deadlocks.",
         "_project_coherent_bayes_scoreline() (L2 Coherent Bayes)", "neutral"),
        (S1, f"{s1_col['Exp_H']} / {s1_col['Exp_A']}", "Exp Goals H (λH) / Exp Goals A (λA)", "Decimal (e.g. 1.95 / 1.13)",
         "Expected goals for the Home team (λH) and Away team (λA) from our Dixon-Coles engine.",
         "λH + λA is the Poisson mean total goals. Higher λH vs λA = stronger Home attacking edge.",
         "_solve_forward_dc_base_xgs()", "neutral"),
        (S1, s1_col["Likely_Total_Int"], "Likely Total (Int)", "Integer: 2, 3, or 4",
         "The single integer goal count that minimizes average prediction error (|Actual Goals - Predicted|).",
         "Naturally lives in {2, 3, 4} because soccer medians almost never drop below 1.5 (even on a 0-0 grind, 63%+ of games still see 2+ goals). Do NOT confuse with sum of Most Likely Score!",
         "5-Model MAE-optimal rounded vote", "neutral"),
        (S1, s1_col["Target_Goals_5M"], "Total Goals (5-Model Exp)", "Decimal (e.g. 2.98)",
         "The unrounded continuous total goals forecast from our 5-Model Min-Delta Residual Ensemble (zero O/U odds used).",
         "Decimal sibling of Likely Total (Int) and center anchor of Goal Range. Compare against λH + λA to see if ML models are pulling tempo up or down.",
         "OracleVNext5Engine (Head 2B)", "neutral"),
        (S1, s1_col["Goal_Swing"], "⚽ ±Δ Swing", "e.g. ±0.86, ±0.91",
         "Expected goal volatility (± goals) around the 5-Model target, combining match randomness + model disagreement.",
         "Lower number (±0.82) = tighter, more predictable match; higher (±0.91) = wider scoring variance.",
         "0.56 * sqrt(Var_bins + std_5M^2)", "neutral"),
        (S1, s1_col["Goal_Range"], "Goal Range", "e.g. 1-3g, 2-4g, 2-5g",
         "Core expected total-goals window for the match.",
         "Built from Total Goals (5-Model Exp) ± ⚽ ±Δ Swing. Quick sanity check for goal spread.",
         "vnext5_consensus.py", "neutral"),
        (S1, s1_col["Highest_Conviction_Goals"], "Highest Conviction Goals", "e.g. 2g (25.8%), 5+g (27.7%)",
         "The single most probable total-goal bucket (0g through 5+g) and its exact probability.",
         "Replaces the 6 separate 0g..5+g columns on Sheet 1 so the screen stays compact. Full 6-column heatmap lives on Tab 2!",
         "compute_highest_conviction_goal()", "green"),

        # --- COL W: CHAOS / TAIL WATCH ---
        (S1, s1_col["Chaos_Tail_Watch"], "Chaos / Tail Watch", "🔥 Powder Keg: 3-1 / 4-0 (49% 4+g)",
         "Top ~15% highest-chaos shootout risk in that league — genuine 4+ / 5+ goal explosion territory!",
         "Uses reconciled vNext.5 P(4+g) (proven -12.6 bps EPL / -20.5 bps Champ across 3/3 Val folds). EPL Powder Kegs averaged 3.47 goals & 48.1% 4+g on Val! Shows top-2 heavy-tail scores.",
         "compute_chaos_tail_watch()", "red"),
        (S1, s1_col["Chaos_Tail_Watch"], "Chaos / Tail Watch", "⚡ Tail Watch: 3-1 / 2-2 (37% 4+g)",
         "Elevated upper-tail shootout risk (top ~35% of league) — watch out for late goals or 3-1 / 2-2 swings.",
         "League-calibrated threshold above average league tempo. Shows top-2 heavy-tail scores + exact P(4+g).",
         "compute_chaos_tail_watch()", "amber"),
        (S1, s1_col["Chaos_Tail_Watch"], "Chaos / Tail Watch", "💥 Blowout Tail: 3-0 / 4-0 (21% 3+m)",
         "One-sided mismatch where a 3+ goal margin blowout (3-0, 0-3, 4-0) is unusually live.",
         "Fires when 0.85x game-state-damped P(|H - A| ≥ 3) ≥ 18%. Damping accounts for real teams easing off at 3-0.",
         "compute_chaos_tail_watch()", "amber"),
        (S1, s1_col["Chaos_Tail_Watch"], "Chaos / Tail Watch", "⚪ Standard (28% 4+g)",
         "Normal league-average goal variance — neither a shootout powder keg nor a locked-down grind.",
         "Middle ~45% of league fixtures.",
         "compute_chaos_tail_watch()", "neutral"),
        (S1, s1_col["Chaos_Tail_Watch"], "Chaos / Tail Watch", "🧊 Low Chaos (18% 4+g)",
         "Bottom ~20% lowest-chaos grind in that league — very low 4+ / 5+ goal shootout risk.",
         "Proven on Championship Val: 238 Low Chaos games averaged just 2.26 goals and only 5.5% hit 5+g!",
         "compute_chaos_tail_watch()", "blue"),

        # --- COL X: TOP-3 CONSENSUS SCORES ---
        (S1, s1_col["Top3_Consensus_Scores"], "Top-3 Consensus Scores", "e.g. 1-1 (11.8%) | 2-1 (10.0%) | 1-0 (8.4%)",
         "The 3 highest-probability individual exact scorelines from the reconciled 9×9 matrix.",
         "Shows the scoreline neighborhood around Most Likely Score so you see how spread out or concentrated the outcome is.",
         "top3_scores_from_matrix()", "neutral"),

        # --- COLS Y–AD: O2.5 & BTTS PROBS + CONVICTION BADGES ---
        (S1, f"{s1_col['Over_25_Pct']} / {s1_col['Under_25_Pct']}", "Over 2.5 Prob % / Under 2.5 Prob %", "Percentage (sums to 100%)",
         "Model's calibrated probability of 3+ goals (Over 2.5) vs 0–2 goals (Under 2.5) — trained with ZERO O/U odds!",
         "Audited under Law 11 against Bet365 closing lines. 11 of 15 Green Tier leagues beat Bet365 out-of-sample.",
         "vnext2_pipeline.py + vnext5_consensus.py", "neutral"),
        (S1, s1_col["O25_Conviction"], "O2.5 Conviction", "🔥 Strong Over (≥60%)",
         "High-conviction Over 2.5 call — strongest tempo signal on the board.",
         "Val-verified across 1,800 matches: hit 65.1% in EPL (N=335) and 75.0% in Championship! Best paired with 🔥 Strong BTTS Yes (Twin-Fire).",
         "format_market_conviction()", "green"),
        (S1, s1_col["O25_Conviction"], "O2.5 Conviction", "🟢 Lean Over (55–60%)",
         "Moderate Over 2.5 lean above the coin-flip noise band.",
         "Val-verified: hit 57.5% in EPL (vs 57.3% pred) and 55.7% in Championship.",
         "format_market_conviction()", "green"),
        (S1, s1_col["O25_Conviction"], "O2.5 Conviction", "⚪ Toss-Up (45–55%)",
         "No-man's-land coin-flip band on Over/Under 2.5 — no strong directional edge on total goals.",
         "ACTION: Ignore O/U 2.5 on this match and look at Winner or BTTS instead.",
         "format_market_conviction()", "neutral"),
        (S1, s1_col["O25_Conviction"], "O2.5 Conviction", "🔵 Lean Under (40–45%) / ❄️ Strong Under (≤40%)",
         "Under 2.5 lean (🔵) or strong low-tempo grind call (❄️).",
         "Val-verified: hit 58.3–59.5% across 463 Championship Val games and 64.7% in EPL! Shines brightest in low-block leagues (Championship, Serie A, Ligue 1).",
         "format_market_conviction()", "blue"),
        (S1, f"{s1_col['BTTS_Yes_Pct']} / {s1_col['BTTS_No_Pct']}", "BTTS Yes Prob % / BTTS No Prob %", "Percentage (sums to 100%)",
         "Model's calibrated probability that BOTH teams score at least 1 goal — trained with ZERO BTTS odds!",
         "Audited under Law 11 against Bet365 closing lines (EPL -9.0 bps, Ligue 1 -8.5 bps, A-League -2.7 bps).",
         "vnext2_pipeline.py + vnext5_consensus.py", "neutral"),
        (S1, s1_col["BTTS_Conviction"], "BTTS Conviction", "🔥 Strong Yes (≥60%) / 🟢 Lean Yes (55–60%)",
         "High-conviction Both Teams to Score Yes call (🔥) or moderate lean (🟢).",
         "Val-verified: 🔥 Strong Yes hit 68.2% in EPL (N=242) and 63.6% in Championship! Best in open, high-tempo leagues (EPL, A-League, Bundesliga).",
         "format_market_conviction()", "green"),
        (S1, s1_col["BTTS_Conviction"], "BTTS Conviction", "⚪ Toss-Up (45–55%)",
         "Coin-flip noise band on BTTS — no clear edge.",
         "ACTION: Skip BTTS on this fixture.",
         "format_market_conviction()", "neutral"),
        (S1, s1_col["BTTS_Conviction"], "BTTS Conviction", "🔵 Lean No (40–45%) / ❄️ Strong No (≤40%)",
         "Clean-sheet / one-sided shutout lean (🔵) or strong BTTS No call (❄️).",
         "Strongest in low-block leagues (Championship 58.8% Val, Serie A, Ligue 1). Caution in EPL where underdogs frequently grab late consolation goals!",
         "format_market_conviction()", "blue"),

        # --- COLS AE–AV: SHOCKS, FLIP RISK, DC, ODDS & DECISIONS ---
        (S1, s1_col["Shock_Alert"], "Shock Alert", "Heavy Favorite / Goal-Fest / Tight Grind / Bookie Flip / Line Move / Routine",
         "Plain-English alert comparing live Bet365 odds against our pure historical form/Elo model.",
         "Bookie Flip (Red) = market moved sharply vs form (check injury/lineup news!). Goal-Fest (Amber) = market expects goals. Tight Grind (Blue) = low-scoring battle.",
         "compute_3d_market_shocks()", "amber"),
        (S1, f"{s1_col['Flip_Risk_Pct']} / {s1_col['Flip_Risk_Flag']}", "Flip Risk % / Flip Risk Flag", "Safe (Draw) / Low Risk / Moderate / High Flip Risk",
         "Exact probability that the OPPOSITE team wins against our predicted Most Likely Score.",
         "0.0% Safe (Draw) if MLS is a draw | <20% Low Risk | 20–35% Moderate (Amber) | >35% High Flip Risk (Red).",
         "compute_flip_risk()", "amber"),
        (S1, f"{s1_col['P_DC_1X']}–{s1_col['Odds_X2']}", "P(DC 1X/X2) & Odds 1X/X2", "Probability (0–1) & Decimal Odds",
         "Model Double Chance probabilities (Home or Draw = 1X; Away or Draw = X2) + best executable retail or dutched 1X2 odds.",
         "Used to enforce 0 Double-Chance contradictions and evaluate safer 2-outcome plays.",
         "compute_executable_dc_odds()", "neutral"),
        (S1, f"{s1_col['FT_HomeOdds']}–{s1_col['BTTS_Yes_Odds']}", "Mkt 1 / X / 2 / O2.5 / BTTS Y", "Decimal Odds (e.g. 1.73)",
         "Live Bet365 decimal odds scraped from OddsPortal.",
         "Reference prices for EV & Law 11 auditing only — NEVER leaked into model predictions.",
         "soccer_upcoming.csv", "neutral"),
        (S1, f"{s1_col['Totals_Bet']}–{s1_col['Engine_Note']}", "Totals Bet / BTTS Bet", "PASS (Stream Gated OFF (<3/3 Pos Val Folds))",
         "Why a 🏆 A+ Lock can still say PASS: Before ANY league is allowed to bet automatically, we test it across 3 consecutive 300-match historical Validation eras (Fold 1: 1–300, Fold 2: 301–600, Fold 3: 601–900). It MUST make profit (≥ +0.20u) in ALL 3 eras (3/3) AND stay calibrated vs Bet365. Failing even 1 era locks the stream OFF so a 1-year fluke can never drain your bankroll.",
         "Also check EV = Model_Prob × Odds! If Oracle says 64% Over 2.5 (fair odds 1.56) and Bet365 only pays 1.55, EV = 0.64×1.55 = 0.99 (-1% EV — Bet365's 5% vig eats the profit!). Pro tip: on tight-priced 🏆 A+ Locks, wait 15–20 goalless mins in-play for odds to drift to 1.80+ or shop early opening lines.",
         "probability_gates.py + Law 11 3-Fold Gate", "neutral"),
        (S1, f"{s1_col['Totals_Bet']}–{s1_col['Engine_Note']}", "Totals Bet / BTTS Bet", "ACTIONABLE (+5%+ EV Approved Bet)",
         "When a bet IS approved: (1) League passed 3/3 positive Val folds (Stream ON), (2) Odds ≥ 1.50, AND (3) Our model disagrees with Bet365 enough to beat their ~5% vig AND clear EV ≥ 1.05 (+5% net edge).",
         "IDEAL APPROVED EXAMPLE: League passed 3/3 Val folds (e.g. Serie B / Conference League) + Bet365 offers BTTS No @ 1.91 (implying ~50%) + Oracle calculates 56.7% (fair 1.76) -> EV = 0.567 × 1.91 = 1.083 (+8.3% EV ≥ +5% floor!) -> APPROVED Flat 1.0u bet!",
         "probability_gates.py (EV >= 1.05, Odds >= 1.50)", "green"),
        ("Law 11 Audit", "Audit Workbooks", "Brier Score & Negative bps", "Negative bps = GOOD | Positive bps = BAD",
         "Brier Score is a 'golf score' for probability error (0.0000 = perfect, 0.2500 = coin flip; LOWER IS BETTER). 1 bp = 0.0001. Delta bps = (Oracle Brier − Bet365 Closing Brier) × 10,000.",
         "NEGATIVE bps (e.g. Serie B -13.5/-15.9, J1 -11.9/-10.6, EPL -2.9/-9.6) means Oracle beat Bet365's closing accuracy with ZERO target-market odds! POSITIVE bps means Bet365 was sharper. Note: beating closing Brier proves skill, while automated bets still require beating ~5% vig + 5% EV floor across 3/3 Val folds.",
         "vnext2_pipeline.py (Law 11 Paired DM Test)", "green"),

        # --- TABS 2, 3, 4, 5 ---
        (S2, "Cols M–R", "0g | 1g | 2g | 3g | 4g | 5+g", "Full 6-Bucket Goal Probability Heatmap",
         "Shows the exact probability of 0, 1, 2, 3, 4, and 5+ total goals for every match.",
         "Bright green peak cell matches 'Highest Conviction Goals' on Sheet 1. Sum of 4g + 5+g = P(4+g) powering Chaos / Tail Watch.",
         "Reconciled 9×9 Poisson/IPFP marginals", "green"),
        (S3, "Cols G–AA", "Model Consensus (Deep Dive)", "Every Individual ML Model By Name",
         "Zero-black-box audit showing DIBP-MLE, XGBoost-Poisson, LightGBM-Poisson, ML Goal Pull (Δ), all 5 Min-Delta models (LightGBM-L1, CatBoost-MAE, XGB-PseudoHuber, Huber, Quantile-0.50), 5M Spread, Vote Tally & Plain-English Consensus Breakdown.",
         "Check this tab whenever Col I (Model Agreement) flashes 🟡 or 🔴 to see the exact model pulling against the crowd.",
         "vnext5_consensus.py & vnext2_pipeline.py", "neutral"),
        (S4, "Cols A–D + E–U", "Dixon Coles Matrix (Tier 1)", "Gold Cell / Blue Heatmap / Smart Filter Cols A–D",
         "Full-Time & Half-Time 6×6 exact scoreline probability grids sorted chronologically by kickoff, with bottom Matrix Implied & Top-3 footer.",
         "Filter Cols A–D (Country / Competition / Kickoff / Match) — stamped on all 12 rows of each block so matrices stay 100% intact! Gold = Predicted MLS; darker Blue = higher probability.",
         "dixon_coles_mle.py & _build_upgraded_dibp_matrix()", "gold"),
        (S5, "Cols A–J", "Competition Summary", "League-Level Averages Rollup",
         "Summary table grouped by league & engine tier: match count, average λH, λA, Over 2.5 %, BTTS %, Home Win %, and Flip Risk %.",
         "Quick macro scan to spot which leagues are running high-scoring vs tight across the upcoming slate.",
         "predict_all_upcoming_universe.py", "neutral"),
    ]

    sec_fill = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")
    gold_badge_fill = PatternFill(start_color="FDE047", end_color="FDE047", fill_type="solid")
    f_gold_b = Font(name="Segoe UI", size=9, bold=True, color="713F12")
    left_wrap = Alignment(horizontal="left", vertical="center", wrap_text=True)
    center_wrap_sm = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for idx, (sec, col_ltr, col_n, badge_v, plain, how, math_src, tone) in enumerate(gl_rows, 1):
        r_num = idx + 4
        rfill = zebra_fill if idx % 2 == 0 else white_fill
        vals = [sec, col_ltr, col_n, badge_v, plain, how, math_src]
        for ci, v in enumerate(vals, 1):
            c = ws_gl.cell(r_num, ci, v)
            c.border = border
            if ci == 1:
                c.fill = sec_fill
                c.font = Font(name="Segoe UI", size=9, bold=True, color="1B365D")
                c.alignment = left_wrap
            elif ci == 2:
                c.fill = sec_fill
                c.font = Font(name="Segoe UI", size=9, bold=True, color="0F172A")
                c.alignment = center_wrap_sm
            elif ci == 3:
                c.fill = rfill
                c.font = Font(name="Segoe UI", size=9, bold=True, color="1B365D")
                c.alignment = left_wrap
            elif ci == 4:
                c.alignment = left_wrap
                if tone == "gold":
                    c.fill = gold_badge_fill
                    c.font = f_gold_b
                elif tone == "green":
                    c.fill = peak_fill
                    c.font = f_ora
                elif tone == "amber":
                    c.fill = alert_amber
                    c.font = f_amber
                elif tone == "red":
                    c.fill = alert_red
                    c.font = f_warn
                elif tone == "blue":
                    c.fill = alert_blue
                    c.font = f_blue
                else:
                    c.fill = rfill
                    c.font = Font(name="Segoe UI", size=9, bold=True, color="334155")
            else:
                c.fill = rfill
                c.font = Font(name="Segoe UI", size=9, color="1E293B")
                c.alignment = left_wrap

        # Dynamic generous row height so zero text is ever clipped!
        max_lines = max(
            math.ceil(len(plain) / 44.0),
            math.ceil(len(how) / 56.0),
            math.ceil(len(badge_v) / 28.0),
            2,
        )
        ws_gl.row_dimensions[r_num].height = max(34, min(88, max_lines * 15 + 10))

    ws_gl.freeze_panes = "E5"
    ws_gl.auto_filter.ref = f"A4:G{len(gl_rows) + 4}"
    for ci, w in enumerate([23.0, 12.5, 26.0, 32.0, 48.0, 62.0, 36.0], 1):
        ws_gl.column_dimensions[get_column_letter(ci)].width = w

    # Compact, screen-friendly column widths matching Director's example.xlsx (with wrap_text headers)
    sheet1_widths = {
        "Confidence_Tier": 17.5, "Date": 12.5, "Time": 7.5, "Country": 11.0, "Competition": 16.5,
        "HomeTeam": 18.0, "AwayTeam": 18.0,
        "Conviction_Grade": 18.0, "Model_Agreement": 20.5, "Winner_Confidence": 19.0, "Goal_Consensus": 16.5,
        "Threat_Bar": 22.0, "Direction_Bar_3Way": 31.0, "Tempo_Bar": 24.5,
        "Most_Likely_Score": 10.5, "Exp_H": 10.0, "Exp_A": 10.0,
        "Likely_Total_Int": 9.5, "Target_Goals_5M": 12.0, "Goal_Swing": 9.0, "Goal_Range": 10.5,
        "Highest_Conviction_Goals": 14.5, "Chaos_Tail_Watch": 29.0, "Top3_Consensus_Scores": 30.0,
        "Over_25_Pct": 9.5, "Under_25_Pct": 9.5, "O25_Conviction": 20.5,
        "BTTS_Yes_Pct": 9.5, "BTTS_No_Pct": 9.5, "BTTS_Conviction": 20.5,
        "Shock_Alert": 18.5, "Home_Win_Pct": 9.0, "Draw_Pct": 8.5, "Away_Win_Pct": 9.0,
        "Winner_Shock": 9.5, "Flip_Risk_Pct": 9.0, "Flip_Risk_Flag": 12.5,
        "Tempo_Shock": 9.5, "BTTS_Shock": 9.5,
        "P_DC_1X": 9.0, "P_DC_X2": 9.0, "Odds_1X": 8.5, "Odds_X2": 8.5,
        "FT_HomeOdds": 8.0, "FT_DrawOdds": 8.0, "FT_AwayOdds": 8.0, "OU25_Over": 9.0, "BTTS_Yes_Odds": 9.5,
        "Totals_Bet": 28.0, "BTTS_Bet": 28.0, "Engine_Note": 38.0,
    }
    for ci, col_key in enumerate(cols_order, 1):
        ws.column_dimensions[get_column_letter(ci)].width = sheet1_widths.get(col_key, 12.0)

    gd_widths = {
        "Confidence_Tier": 18.5, "Date": 12.5, "Time": 7.5, "Country": 11.5, "Competition": 17.5,
        "HomeTeam": 18.5, "AwayTeam": 18.5, "Most_Likely_Score": 10.5, "Likely_Total_Int": 10.0,
        "Target_Goals_5M": 12.5, "Goal_Range": 10.5, "Highest_Conviction_Goals": 15.0,
        "Goal_0g_Pct": 8.5, "Goal_1g_Pct": 8.5, "Goal_2g_Pct": 8.5, "Goal_3g_Pct": 8.5,
        "Goal_4g_Pct": 8.5, "Goal_5p_Pct": 8.5,
    }
    for ci, col_key in enumerate(gd_keys, 1):
        ws_gd.column_dimensions[get_column_letter(ci)].width = gd_widths.get(col_key, 12.0)

    for sheet in wb.worksheets:
        if sheet.title in ("Scoreline Matrix & Totals", "Goal Distribution (0g-5+g)", "Model Consensus (Deep Dive)", "Glossary & Legend"):
            continue
        if sheet.title == "Dixon Coles Matrix (Tier 1)":
            dc_w = {1: 12.0, 2: 17.0, 3: 16.5, 4: 24.0, 5: 22.0, 13: 3.0, 14: 22.0}
            for ci in range(1, 22):
                sheet.column_dimensions[get_column_letter(ci)].width = dc_w.get(ci, 9.5)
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
                "Country": str(orig.get("Country", "")),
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

            v5_fb = compute_vnext5_universe_intel(mat, swing_mult=0.56, consensus_label="⚪ Matrix Median", agreement=95)
            p4_rec = (
                float(pred["Goal_4g_%"]) + float(pred["Goal_5p_%"])
                if ("Goal_4g_%" in pred and "Goal_5p_%" in pred)
                else None
            )
            lg_avg_g = float((getattr(b, "league_dna", None) or {}).get("avg_goals", 2.75))
            chaos_lbl, chaos_tone = compute_chaos_tail_watch(mat, p_4plus_override=p4_rec, league_avg_goals=lg_avg_g)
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
                "Direction_Bar_3Way": pred.get("Direction_Bar_3Way", v5_fb["dir_bar_3way"]),
                "Winner_Confidence": pred.get("Winner_Confidence", v5_fb["winner_confidence"]),
                "Likely_Total_Int": pred.get("Likely_Total_Int", v5_fb["likely_total_int"]),
                "Goal_Consensus": pred.get("Goal_Consensus", v5_fb["goal_consensus"]),
                "Target_Goals_5M": pred.get("Target_Goals_5M", v5_fb["target_goals_5m"]),
                "Goal_Swing": pred.get("Goal_Swing", f"±{v5_fb['goal_swing']:.2f}"),
                "Goal_Range": pred.get("Goal_Range", v5_fb["goal_range"]),
                "Goal_0g_Pct": pred.get("Goal_0g_%", v5_fb["goal_bins"][0]),
                "Goal_1g_Pct": pred.get("Goal_1g_%", v5_fb["goal_bins"][1]),
                "Goal_2g_Pct": pred.get("Goal_2g_%", v5_fb["goal_bins"][2]),
                "Goal_3g_Pct": pred.get("Goal_3g_%", v5_fb["goal_bins"][3]),
                "Goal_4g_Pct": pred.get("Goal_4g_%", v5_fb["goal_bins"][4]),
                "Goal_5p_Pct": pred.get("Goal_5p_%", v5_fb["goal_bins"][5]),
                "Top3_Consensus_Scores": pred.get("Top3_Consensus_Scores", v5_fb["top3_scores"]),
                "Chaos_Tail_Watch": chaos_lbl,
                "Chaos_Tail_Tone": chaos_tone,
                "Model_Agreement": pred.get("Model_Agreement", v5_fb["agreement"]),
                "Is_VNext5": ("Model_Agreement" in pred),
                "Model_Diag": pred.get("Model_Diag", {}),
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
                "Model_Version": (
                    f"Oracle vNext.5 (w_dibp={float(b.vnext5_engine.w_h2_[2]):.2f} | thru={str(getattr(b, 'trained_through_date', ''))[:10]})"
                    if getattr(b, "vnext5_engine", None) is not None
                    else f"Oracle vNext.4 (thru={str(getattr(b, 'trained_through_date', ''))[:10]})"
                ),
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

    def _dc_sort_key(x: Dict[str, Any]) -> Tuple[Any, ...]:
        dt = pd.to_datetime(f"{x['Date']} {x['Time']}", format="mixed", errors="coerce")
        ts = dt.value if pd.notna(dt) else 0
        return (x["Tier_Rank"], ts, x.get("Country", ""), x["Competition"], x["HomeTeam"])

    tier1_matrices.sort(key=_dc_sort_key)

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
