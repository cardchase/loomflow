"""
sports/soccer/engine/vnext5_consensus.py
========================================================================================
Oracle vNext.5 — 3-Head Orthogonal Consensus + 5-Model Min-Delta Error-Correction + IPFP
========================================================================================
100% Zero-FDUK, Law 1 & Law 11 Compliant:
  - Layer 0 (Background): Chronological (t-1) Season-Phase & Live Table-Stakes Physics
    (Early MW1-6, Mid-Season, Festive/Jan Crunch, Title/Top-4, Relegation 6-Ptr,
    Mid-Table Dead Rubber, and 14-day cross-comp cumulative congestion).
  - Head 1 (3-Way Match Direction): Anchored to DIBP-MLE + Train-fit Festive/Jan Prior
    (zero year-round bleed) -> [P(H), P(X), P(A)], Horizontal 3-Part Direction Bar (0-100),
    and Soccer-Calibrated Winner Confidence (🔥 Strong Fav / 🟢 Clear Fav / 🟡 Slight Lean / 🔴 Coin-Flip).
  - Head 2A (Probability Goal Energy — Poisson Mean): XGB-Poisson + LGBM-Poisson + DIBP
    on `X_totals + Layer 0` (ZERO OU odds) -> calibrated `O2.5 %`, `0g..5+g` Matrix, and
    reconciled 9x9 scorelines (preserves `-0.5 bps` O2.5 & `-9.0 bps` BTTS edge!).
  - Head 2B (5-Model Min-Delta Error-Correction Consensus): 5 diverse model families
    (`LGBM-L1`, `CatBoost-MAE`, `XGB-PseudoHuber`, `Huber Linear`, `Quantile-0.50`) trained
    on 32 nuanced residual clues (`Actual_Total - Base_DIBP_Total`, ZERO OU odds) ->
    `Likely Total (Int)`, `Target Goals (5M)`, `Goal Consensus %` (`🟢 100% (5/5)`..`🔴 Split`),
    and match-specific `±Δ Swing` & `Goal Range`.
  - Head 3 (Binary BTTS): Preserves calibrated DIBP / Factorized BTTS consensus (ZERO BTTS odds).
  - Reconciler: Damped Minimum-KL (IPFP) projection onto 9x9 matrix -> `Top-3 Consensus Scores`
    (100% coherent with O2.5, BTTS, Direction) + `Model Agreement (0-100)`.
========================================================================================
"""

from __future__ import annotations

import math
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from catboost import CatBoostRegressor
from lightgbm import LGBMRegressor
from scipy.optimize import minimize
from sklearn.linear_model import HuberRegressor, QuantileRegressor
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from sports.soccer.engine.data_sanitizer import canonicalize_team_name


def _sf(v: Any, default: float = float("nan")) -> float:
    try:
        x = float(v)
        return x if math.isfinite(x) else default
    except Exception:
        return default


def compute_festive_flag(df: pd.DataFrame) -> np.ndarray:
    """Strict calendar festive indicator: 1.0 in Dec 20-Jan 15, 0.5 in Jan 16-31, else 0.0."""
    dts = pd.to_datetime(df.get("Date_Clean", df.get("Date")), errors="coerce")
    out = np.zeros(len(df), dtype=float)
    for i, dt in enumerate(dts):
        if pd.isna(dt):
            continue
        m, d = int(dt.month), int(dt.day)
        if (m == 12 and d >= 20) or (m == 1 and d <= 15):
            out[i] = 1.0
        elif m == 1 and d >= 16:
            out[i] = 0.5
    return out


def build_layer0_season_phase_features(
    hist_df: pd.DataFrame,
    metabolic_cal: Optional[Dict[str, List[pd.Timestamp]]] = None,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    Replays historical matches strictly pre-match (t-1) to build 12 Season-Phase &
    Live Table-Stakes features, returning terminal state for live upcoming serving.
    """
    cal = metabolic_cal or {}
    pts: Dict[str, int] = {}
    gp: Dict[str, int] = {}
    cur_season: Optional[int] = None

    feats: List[List[float]] = []
    for _, r in hist_df.iterrows():
        dt = pd.Timestamp(pd.to_datetime(r.get("Date_Clean", r.get("Date")), errors="coerce"))
        if pd.isna(dt):
            dt = pd.Timestamp("2026-01-01")
        season = dt.year if dt.month >= 7 else dt.year - 1
        if cur_season != season:
            pts, gp, cur_season = {}, {}, season

        ht = canonicalize_team_name(r["HomeTeam"])
        at = canonicalize_team_name(r["AwayTeam"])
        feats.append(_extract_layer0_row(dt, ht, at, pts, gp, cal))

        hg, ag = int(r["FT_HomeScore"]), int(r["FT_AwayScore"])
        gp[ht] = gp.get(ht, 0) + 1
        gp[at] = gp.get(at, 0) + 1
        if hg > ag:
            pts[ht] = pts.get(ht, 0) + 3
            pts[at] = pts.get(at, 0)
        elif ag > hg:
            pts[at] = pts.get(at, 0) + 3
            pts[ht] = pts.get(ht, 0)
        else:
            pts[ht] = pts.get(ht, 0) + 1
            pts[at] = pts.get(at, 0) + 1

    state = {"pts": dict(pts), "gp": dict(gp), "cur_season": cur_season}
    return np.asarray(feats, dtype=np.float32), state


def transform_layer0_upcoming(
    upcoming_df: pd.DataFrame,
    state: Dict[str, Any],
    metabolic_cal: Optional[Dict[str, List[pd.Timestamp]]] = None,
) -> np.ndarray:
    cal = metabolic_cal or {}
    pts = state.get("pts", {})
    gp = state.get("gp", {})
    feats: List[List[float]] = []
    for _, r in upcoming_df.iterrows():
        dt = pd.Timestamp(pd.to_datetime(r.get("Date_Clean", r.get("Date")), errors="coerce"))
        if pd.isna(dt):
            dt = pd.Timestamp("2026-12-30")
        ht = canonicalize_team_name(r["HomeTeam"])
        at = canonicalize_team_name(r["AwayTeam"])
        feats.append(_extract_layer0_row(dt, ht, at, pts, gp, cal))
    return np.asarray(feats, dtype=np.float32)


def _extract_layer0_row(
    dt: pd.Timestamp,
    ht: str,
    at: str,
    pts: Dict[str, int],
    gp: Dict[str, int],
    cal: Dict[str, List[pd.Timestamp]],
) -> List[float]:
    gh, ga = gp.get(ht, 0), gp.get(at, 0)
    mw = 0.5 * (gh + ga) + 1.0
    mw_norm = min(1.0, mw / 38.0)
    m, d = int(dt.month), int(dt.day)

    is_early = 1.0 if mw <= 6.0 else 0.0
    if (m == 12 and d >= 20) or (m == 1 and d <= 15):
        is_festive = 1.0
    elif m == 1 and d >= 16:
        is_festive = 0.5
    else:
        is_festive = 0.0
    is_runin = 1.0 if mw >= 29.0 else 0.0

    if len(pts) >= 16 and mw >= 8.0:
        sp = sorted(pts.values(), reverse=True)
        p_top4 = sp[3]
        p_rel = sp[17] if len(sp) > 17 else sp[-3]
        ph, pa = pts.get(ht, 0), pts.get(at, 0)
        h_g4 = float(np.clip((ph - p_top4) / 15.0, -2.0, 2.0))
        a_g4 = float(np.clip((pa - p_top4) / 15.0, -2.0, 2.0))
        h_gr = float(np.clip((ph - p_rel) / 15.0, -2.0, 2.0))
        a_gr = float(np.clip((pa - p_rel) / 15.0, -2.0, 2.0))
        h_top = ph >= p_top4 - 6
        a_top = pa >= p_top4 - 6
        h_rel = ph <= p_rel + 6
        a_rel = pa <= p_rel + 6
    else:
        h_g4 = a_g4 = h_gr = a_gr = 0.0
        h_top = a_top = h_rel = a_rel = False

    is_title = 1.0 if (is_runin > 0.5 and (h_top or a_top)) else 0.0
    is_rel6 = 1.0 if (is_runin > 0.5 and h_rel and a_rel) else 0.0
    is_dead = 1.0 if (is_runin > 0.5 and not h_top and not a_top and not h_rel and not a_rel) else 0.0

    h_14 = sum(1 for x in cal.get(ht, []) if 0 < (dt - x).days <= 14)
    a_14 = sum(1 for x in cal.get(at, []) if 0 < (dt - x).days <= 14)
    cong_sum = float(np.clip((h_14 + a_14 - 4.0) / 4.0, -1.0, 2.0))

    return [
        mw_norm, is_early, is_festive, is_runin,
        h_g4, a_g4, h_gr, a_gr,
        is_title, is_rel6, is_dead, cong_sum,
    ]


def build_nuanced_residual_features(
    hist_df: pd.DataFrame,
    base_tot: np.ndarray,
    base_p_dir: np.ndarray,
    base_p_bt: np.ndarray,
    L0: np.ndarray,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    Replays historical matches strictly pre-match (t-1) to build 32 nuanced clues for
    the 5-Model Min-Delta Error-Correction Residual Consensus (ZERO OU odds!).
    """
    gf: Dict[str, List[int]] = {}
    ga: Dict[str, List[int]] = {}
    pts: Dict[str, List[int]] = {}
    elo: Dict[str, float] = {}
    elo_h: Dict[str, List[float]] = {}
    home_ga: Dict[str, List[int]] = {}
    away_gf: Dict[str, List[int]] = {}
    feats: List[List[float]] = []

    for i, (_, r) in enumerate(hist_df.iterrows()):
        h = canonicalize_team_name(r["HomeTeam"])
        a = canonicalize_team_name(r["AwayTeam"])
        feats.append(_extract_res_row(r, h, a, float(base_tot[i]), base_p_dir[i], float(base_p_bt[i]), L0[i], gf, ga, pts, elo_h, home_ga, away_gf))

        hg, ag = int(r["FT_HomeScore"]), int(r["FT_AwayScore"])
        gf.setdefault(h, []).append(hg); gf.setdefault(a, []).append(ag)
        ga.setdefault(h, []).append(ag); ga.setdefault(a, []).append(hg)
        home_ga.setdefault(h, []).append(ag); away_gf.setdefault(a, []).append(ag)
        pts.setdefault(h, []).append(3 if hg > ag else (1 if hg == ag else 0))
        pts.setdefault(a, []).append(3 if ag > hg else (1 if hg == ag else 0))

        eh_cur, ea_cur = elo.get(h, 1500.0), elo.get(a, 1500.0)
        exp_h = 1.0 / (1.0 + 10.0 ** ((ea_cur - (eh_cur + 55.0)) / 400.0))
        res_h = 1.0 if hg > ag else (0.5 if hg == ag else 0.0)
        mov = max(1.0, math.log(abs(hg - ag) + 1.0))
        dl = 20.0 * mov * (res_h - exp_h)
        elo[h] = eh_cur + dl; elo[a] = ea_cur - dl
        elo_h.setdefault(h, []).append(elo[h]); elo_h.setdefault(a, []).append(elo[a])

    # Keep only last 15 entries per team for lightweight serialization
    state = {
        "gf": {k: v[-15:] for k, v in gf.items()},
        "ga": {k: v[-15:] for k, v in ga.items()},
        "pts": {k: v[-5:] for k, v in pts.items()},
        "elo_h": {k: v[-6:] for k, v in elo_h.items()},
        "home_ga": {k: v[-5:] for k, v in home_ga.items()},
        "away_gf": {k: v[-5:] for k, v in away_gf.items()},
    }
    return np.asarray(feats, dtype=np.float32), state


def transform_nuanced_residual_upcoming(
    upcoming_df: pd.DataFrame,
    base_tot: np.ndarray,
    base_p_dir: np.ndarray,
    base_p_bt: np.ndarray,
    L0: np.ndarray,
    state: Dict[str, Any],
) -> np.ndarray:
    gf = state.get("gf", {})
    ga = state.get("ga", {})
    pts = state.get("pts", {})
    elo_h = state.get("elo_h", {})
    home_ga = state.get("home_ga", {})
    away_gf = state.get("away_gf", {})
    feats: List[List[float]] = []
    for i, (_, r) in enumerate(upcoming_df.iterrows()):
        h = canonicalize_team_name(r["HomeTeam"])
        a = canonicalize_team_name(r["AwayTeam"])
        feats.append(_extract_res_row(r, h, a, float(base_tot[i]), base_p_dir[i], float(base_p_bt[i]), L0[i], gf, ga, pts, elo_h, home_ga, away_gf))
    return np.asarray(feats, dtype=np.float32)


def _extract_res_row(
    r: pd.Series,
    h: str,
    a: str,
    btot: float,
    p_dir: np.ndarray,
    p_bt: float,
    l0_row: np.ndarray,
    gf: Dict[str, List[int]],
    ga: Dict[str, List[int]],
    pts: Dict[str, List[int]],
    elo_h: Dict[str, List[float]],
    home_ga: Dict[str, List[int]],
    away_gf: Dict[str, List[int]],
) -> List[float]:
    h_gf5 = float(np.mean(gf.get(h, [1.35])[-5:]))
    a_gf5 = float(np.mean(gf.get(a, [1.35])[-5:]))
    h_ga5 = float(np.mean(ga.get(h, [1.35])[-5:]))
    a_ga5 = float(np.mean(ga.get(a, [1.35])[-5:]))
    h_gf15 = float(np.mean(gf.get(h, [1.35])[-15:]))
    a_gf15 = float(np.mean(gf.get(a, [1.35])[-15:]))
    h_ga15 = float(np.mean(ga.get(h, [1.35])[-15:]))
    a_ga15 = float(np.mean(ga.get(a, [1.35])[-15:]))

    h_p5 = float(np.mean(pts.get(h, [1.3])[-5:]))
    a_p5 = float(np.mean(pts.get(a, [1.3])[-5:]))
    h_hga5 = float(np.mean(home_ga.get(h, [1.2])[-5:]))
    a_agf5 = float(np.mean(away_gf.get(a, [1.2])[-5:]))

    eh_list = elo_h.get(h, [1500.0])
    ea_list = elo_h.get(a, [1500.0])
    eh_d5 = float(eh_list[-1] - (eh_list[-6] if len(eh_list) >= 6 else eh_list[0])) / 50.0
    ea_d5 = float(ea_list[-1] - (ea_list[-6] if len(ea_list) >= 6 else ea_list[0])) / 50.0

    accel_gf = (h_gf5 + a_gf5) - (h_gf15 + a_gf15)
    accel_ga = (h_ga5 + a_ga5) - (h_ga15 + a_ga15)
    dual_hot = min(h_p5, a_p5)
    pts_gap = abs(h_p5 - a_p5)

    pH, pD, pA = float(p_dir[0]), float(p_dir[1]), float(p_dir[2])
    p_fav = max(pH, pA)
    sup_abs = abs(pH - pA)
    away_heavy = 1.0 if pA >= 0.55 else 0.0
    btts_no_lock = (1.0 - p_bt) * p_fav

    ox1, ox2 = _sf(r.get("1H_DrawOdds")), _sf(r.get("SH_DrawOdds"))
    ht_sh_gap = ((1.0 / ox1) - (1.0 / ox2)) if (math.isfinite(ox1) and math.isfinite(ox2) and ox1 > 1.01 and ox2 > 1.01) else 0.0

    return [
        btot, btot * btot, p_fav, pD, sup_abs, away_heavy, p_bt, btts_no_lock, ht_sh_gap,
        h_gf5 + a_gf5, h_ga5 + a_ga5, accel_gf, accel_ga,
        h_hga5, a_agf5, h_p5 + a_p5, dual_hot, pts_gap, eh_d5 + ea_d5, abs(eh_d5 - ea_d5),
    ] + [float(x) for x in l0_row]


def _clean_matrix(X: np.ndarray, med: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
    Xc = np.where(np.isfinite(X), X, np.nan)
    if med is None:
        med = np.nanmedian(Xc, axis=0)
        med = np.where(np.isfinite(med), med, 0.0)
    inds = np.where(np.isnan(Xc))
    if len(inds[0]) > 0:
        Xc[inds] = np.take(med, inds[1])
    return Xc.astype(np.float32), med.astype(np.float32)


def dir_clarity_0_100(p_hda: np.ndarray) -> int:
    """Soccer-calibrated Winner Confidence (0-100) from the top outcome's margin over 2nd place."""
    p = np.sort(np.clip(np.asarray(p_hda, dtype=float), 1e-6, 1.0))
    p = p / p.sum()
    margin = float(p[-1] - p[-2])
    return int(round(float(np.clip(margin / 0.46 * 100.0, 0.0, 100.0))))


def format_winner_confidence(score: int) -> str:
    if score >= 76:
        return f"🔥 {score} · Strong Fav"
    if score >= 51:
        return f"🟢 {score} · Clear Fav"
    if score >= 26:
        return f"🟡 {score} · Slight Lean"
    return f"🔴 {score} · Coin-Flip"


def format_goal_consensus(votes_5: List[int]) -> Tuple[int, int, str]:
    cnt = Counter(votes_5)
    top_g, top_n = cnt.most_common(1)[0]
    pct = int(round(top_n / len(votes_5) * 100))
    if top_n == 5:
        lbl = "🟢 100% (5/5)"
    elif top_n == 4:
        lbl = "🟢 80% (4/5)"
    elif top_n == 3:
        lbl = "🟡 60% (3/5)"
    else:
        lbl = f"🔴 {pct}% (Split)"
    return top_g, pct, lbl


def goal_clarity_0_100(p_bins: np.ndarray) -> int:
    p = np.clip(p_bins, 1e-6, 1.0)
    p = p / p.sum()
    ent = -float(np.sum(p * np.log(p)))
    raw = 1.0 - ent / math.log(len(p))
    return int(round(float(np.clip(raw / 0.28 * 100.0, 0.0, 100.0))))


def format_3way_horizontal_bar(ph: float, pd_: float, pa: float, width: int = 15) -> str:
    nh = int(round(ph * width))
    nx = int(round(pd_ * width))
    na = max(0, width - nh - nx)
    return f"H {int(round(ph * 100)):2d} [{'█' * nh}|{'▒' * nx}|{'▓' * na}] A {int(round(pa * 100)):2d} (X {int(round(pd_ * 100)):2d})"


def top3_scores_from_matrix(mat: np.ndarray) -> List[Tuple[str, float]]:
    flat = [(f"{h}-{a}", float(mat[h, a]) * 100.0) for h in range(6) for a in range(6)]
    flat.sort(key=lambda x: x[1], reverse=True)
    return flat[:3]


def compute_vnext5_universe_intel(
    mat: np.ndarray,
    swing_mult: float = 0.56,
    consensus_label: str = "⚪ Matrix Median",
    agreement: int = 95,
) -> Dict[str, Any]:
    """
    Universal Oracle vNext.5 visual intelligence extractor from ANY 9x9 scoreline matrix
    (used seamlessly for all 13 non-v5 Trained Oracle leagues & all Vanilla DC Universe rows).
    """
    g = np.arange(mat.shape[0], dtype=float)
    ex_h = float((mat.sum(axis=1) * g).sum())
    ex_a = float((mat.sum(axis=0) * g).sum())
    exp_t = ex_h + ex_a
    pm_h = float(np.tril(mat, k=-1).sum())
    pm_d = float(np.trace(mat))
    pm_a = float(np.triu(mat, k=1).sum())

    H, A = np.meshgrid(np.arange(mat.shape[0]), np.arange(mat.shape[1]), indexing="ij")
    p_bins = np.array([float(mat[(H + A) == k].sum()) for k in range(5)] + [float(mat[(H + A) >= 5].sum())], dtype=float)
    p_bins = np.clip(p_bins, 1e-6, 1.0)
    p_bins /= p_bins.sum()

    cdf = np.cumsum(p_bins)
    int_t = int(np.searchsorted(cdf, 0.50))
    bins_k = np.array([0.0, 1.0, 2.0, 3.0, 4.0, 5.5])
    mu_b = float(np.sum(p_bins * bins_k))
    var_int = float(np.sum(p_bins * (bins_k - mu_b) ** 2))
    swing = swing_mult * math.sqrt(max(0.1, var_int))
    lo_g = max(0, int(math.floor(exp_t - swing + 0.35)))
    hi_g = max(lo_g + 1, int(math.ceil(exp_t + swing - 0.35)))

    dc_score = dir_clarity_0_100(np.array([pm_h, pm_d, pm_a]))
    t3 = top3_scores_from_matrix(mat)
    return {
        "p_dir": [pm_h, pm_d, pm_a],
        "dir_bar_3way": format_3way_horizontal_bar(pm_h, pm_d, pm_a, width=15),
        "dir_clarity": dc_score,
        "winner_confidence": format_winner_confidence(dc_score),
        "likely_total_int": int_t,
        "target_goals_5m": round(exp_t, 2),
        "goal_consensus": consensus_label,
        "exp_total": round(exp_t, 2),
        "goal_swing": round(swing, 2),
        "goal_range": f"{lo_g}-{hi_g}g",
        "goal_bins": [round(float(x) * 100.0, 1) for x in p_bins],
        "goal_clarity": goal_clarity_0_100(p_bins),
        "top3_scores": " | ".join([f"{sc} ({pr:.1f}%)" for sc, pr in t3]),
        "agreement": int(agreement),
    }


def reconcile_3heads_ipfp(
    prior_mat: np.ndarray,
    p_dir: np.ndarray,
    p_bins: np.ndarray,
    p_btts: float,
    w_dir: float = 0.75,
    w_tot: float = 0.75,
    w_bt: float = 0.75,
    n_iter: int = 12,
) -> Tuple[np.ndarray, float, int]:
    """Damped Minimum-KL (IPFP) projection reconciling DIBP 9x9 prior with all 3 Heads."""
    P0 = np.clip(prior_mat.copy(), 1e-12, 1.0)
    P0 /= P0.sum()
    P = P0.copy()

    g = np.arange(P.shape[0])
    H, A = np.meshgrid(g, g, indexing="ij")
    mask_H, mask_D, mask_A = (H > A), (H == A), (H < A)
    mask_bt = (H >= 1) & (A >= 1)
    mask_nb = ~mask_bt
    tot_masks = [(H + A) == k for k in range(5)] + [(H + A) >= 5]

    p_dir = np.clip(p_dir, 0.02, 0.96)
    p_dir /= p_dir.sum()
    p_bins = np.clip(p_bins, 0.005, 0.95)
    p_bins /= p_bins.sum()
    p_btts = float(np.clip(p_btts, 0.05, 0.95))

    for _ in range(n_iter):
        for k, mk in enumerate(tot_masks):
            cur = float(P[mk].sum())
            if cur > 1e-12:
                tgt = (1.0 - w_tot) * cur + w_tot * float(p_bins[k])
                P[mk] *= tgt / cur
        P /= P.sum()

        for mk, tp in [(mask_H, p_dir[0]), (mask_D, p_dir[1]), (mask_A, p_dir[2])]:
            cur = float(P[mk].sum())
            if cur > 1e-12:
                tgt = (1.0 - w_dir) * cur + w_dir * float(tp)
                P[mk] *= tgt / cur
        P /= P.sum()

        cur_bt = float(P[mask_bt].sum())
        cur_nb = float(P[mask_nb].sum())
        if cur_bt > 1e-12 and cur_nb > 1e-12:
            tgt_bt = (1.0 - w_bt) * cur_bt + w_bt * p_btts
            P[mask_bt] *= tgt_bt / cur_bt
            P[mask_nb] *= (1.0 - tgt_bt) / cur_nb
        P /= P.sum()

    P = np.clip(P, 1e-12, 1.0)
    P /= P.sum()
    kl = float(np.sum(P * np.log(P / P0)))
    agr = int(round(float(np.clip(100.0 * math.exp(-8.0 * max(0.0, kl)), 0.0, 100.0))))
    return P, kl, agr


class OracleVNext5Engine:
    """
    Serializable Oracle vNext.5 3-Head Consensus + 5-Model Min-Delta Error-Correction + IPFP.
    """

    def __init__(self, swing_mult: float = 0.56, min_w_dibp: float = 0.65):
        self.swing_mult = float(swing_mult)
        self.min_w_dibp = float(np.clip(min_w_dibp, 0.0, 1.0))
        self.med_tot_: Optional[np.ndarray] = None
        self.xgb_pois_: Optional[XGBRegressor] = None
        self.lgb_pois_: Optional[LGBMRegressor] = None
        self.w_h2_: np.ndarray = np.array([0.25, 0.05, 0.70], dtype=float)
        self.beta_parity_: float = 0.0
        self.beta_diag_: float = 0.0
        self.layer0_state_: Dict[str, Any] = {}

        # Head 2B: 5-Model Min-Delta Error-Correction Residual Consensus
        self.res_scaler_: Optional[StandardScaler] = None
        self.res_models_: Optional[Dict[str, Any]] = None
        self.w_res5_: np.ndarray = np.array([0.2, 0.2, 0.2, 0.2, 0.2], dtype=float)
        self.alpha_res5_: float = 0.75
        self.res_state_: Dict[str, Any] = {}

    def _compute_base_dibp_arrays(
        self,
        base_xgs: np.ndarray,
        forward_dc_cfg: Dict[str, float],
        build_dibp_fn,
        extract_metrics_fn,
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        sh, sa = float(forward_dc_cfg["scale_h"]), float(forward_dc_cfg["scale_a"])
        rho, d0 = float(forward_dc_cfg["rho"]), float(forward_dc_cfg["delta_diag"])
        n = len(base_xgs)
        btot = np.zeros(n, dtype=float)
        pdir = np.zeros((n, 3), dtype=float)
        pbt = np.zeros(n, dtype=float)
        for i in range(n):
            m = build_dibp_fn(sh * base_xgs[i, 0], sa * base_xgs[i, 1], rho=rho, delta_diag=d0)
            st = extract_metrics_fn(m)
            btot[i] = float(st[0] + st[1])
            pdir[i] = [float(st[2]), float(st[3]), float(st[4])]
            pbt[i] = float(st[6])
        return btot, pdir, pbt

    def fit(
        self,
        train_df: pd.DataFrame,
        val_df: pd.DataFrame,
        X_tot_tr: np.ndarray,
        X_tot_va: np.ndarray,
        L0_tr: np.ndarray,
        L0_va: np.ndarray,
        base_tr: np.ndarray,
        base_va: np.ndarray,
        forward_dc_cfg: Dict[str, float],
        build_dibp_fn,
        extract_metrics_fn,
    ) -> "OracleVNext5Engine":
        # 1. Fit Head 2A (Poisson-Mean Probability Engine: XGB-Pois + LGB-Pois + DIBP)
        Xt_tr, self.med_tot_ = _clean_matrix(np.hstack([X_tot_tr, L0_tr]))
        Xt_va, _ = _clean_matrix(np.hstack([X_tot_va, L0_va]), self.med_tot_)
        yt_tr = (train_df["FT_HomeScore"].values + train_df["FT_AwayScore"].values).astype(float)
        yt_va = (val_df["FT_HomeScore"].values + val_df["FT_AwayScore"].values).astype(float)

        idx = np.arange(len(train_df))
        w_tr = np.exp(-math.log(2.0) * (len(train_df) - 1 - idx) / max(400.0, len(train_df) * 0.30))
        w_tr /= w_tr.mean()

        self.xgb_pois_ = XGBRegressor(
            objective="count:poisson", n_estimators=220, learning_rate=0.03,
            max_depth=3, min_child_weight=25, subsample=0.8, colsample_bytree=0.7,
            random_state=42, verbosity=0,
        )
        self.lgb_pois_ = LGBMRegressor(
            objective="poisson", n_estimators=220, learning_rate=0.03,
            num_leaves=15, min_child_samples=40, subsample=0.8, colsample_bytree=0.7,
            random_state=42, verbose=-1,
        )
        self.xgb_pois_.fit(Xt_tr, yt_tr, sample_weight=w_tr)
        self.lgb_pois_.fit(Xt_tr, yt_tr, sample_weight=w_tr)

        btot_tr, pdir_tr, pbt_tr = self._compute_base_dibp_arrays(base_tr, forward_dc_cfg, build_dibp_fn, extract_metrics_fn)
        btot_va, pdir_va, pbt_va = self._compute_base_dibp_arrays(base_va, forward_dc_cfg, build_dibp_fn, extract_metrics_fn)

        p_mat_va = np.column_stack([self.xgb_pois_.predict(Xt_va), self.lgb_pois_.predict(Xt_va), btot_va])

        floor = float(np.clip(getattr(self, "min_w_dibp", 0.65), 0.0, 1.0))
        if floor >= 0.999:
            self.w_h2_ = np.array([0.0, 0.0, 1.0], dtype=float)
        else:
            def _h2_obj(w_raw: np.ndarray) -> float:
                # Constrain DIBP structural anchor >= floor (default 0.65; prevents high-churn tree drift)
                w_dibp = floor + (1.0 - floor) / (1.0 + math.exp(-float(w_raw[2])))
                rem = 1.0 - w_dibp
                e0, e1 = math.exp(float(np.clip(w_raw[0], -8, 8))), math.exp(float(np.clip(w_raw[1], -8, 8)))
                w = np.array([rem * e0 / (e0 + e1), rem * e1 / (e0 + e1), w_dibp], dtype=float)
                mu = np.clip(p_mat_va @ w, 0.5, 6.0)
                return float(np.mean(mu - yt_va * np.log(mu))) + 0.15 * float(np.mean(np.abs(yt_va - mu)))

            res_w = minimize(_h2_obj, x0=np.array([0.5, -0.5, 0.0]), method="BFGS")
            w_dibp = floor + (1.0 - floor) / (1.0 + math.exp(-float(res_w.x[2])))
            rem = 1.0 - w_dibp
            e0, e1 = math.exp(float(np.clip(res_w.x[0], -8, 8))), math.exp(float(np.clip(res_w.x[1], -8, 8)))
            self.w_h2_ = np.array([rem * e0 / (e0 + e1), rem * e1 / (e0 + e1), w_dibp], dtype=float)

        # 2. Fit Head 2B (5-Model Min-Delta Error-Correction Residual Consensus) strictly on Train -> Val
        tr_va_df = pd.concat([train_df, val_df], ignore_index=True)
        X_res_tv, _ = build_nuanced_residual_features(
            tr_va_df,
            np.concatenate([btot_tr, btot_va]),
            np.vstack([pdir_tr, pdir_va]),
            np.concatenate([pbt_tr, pbt_va]),
            np.vstack([L0_tr, L0_va]),
        )
        n_tr = len(train_df)
        Xr_tr, Xr_va = X_res_tv[:n_tr], X_res_tv[n_tr:]
        yr_tr = yt_tr - btot_tr

        self.res_scaler_ = StandardScaler()
        Xr_tr_s = self.res_scaler_.fit_transform(Xr_tr)
        Xr_va_s = self.res_scaler_.transform(Xr_va)

        m_lgb = LGBMRegressor(objective="regression_l1", n_estimators=180, learning_rate=0.025, num_leaves=10, min_child_samples=50, subsample=0.8, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=5.0, random_state=42, verbose=-1)
        m_cat = CatBoostRegressor(loss_function="MAE", iterations=300, learning_rate=0.025, depth=4, l2_leaf_reg=10.0, random_seed=42, verbose=0)
        m_xgb = XGBRegressor(objective="reg:pseudohubererror", n_estimators=180, learning_rate=0.025, max_depth=3, min_child_weight=30, subsample=0.8, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=5.0, random_state=42, verbosity=0)
        m_hub = HuberRegressor(alpha=80.0, max_iter=400)
        m_q50 = QuantileRegressor(quantile=0.50, alpha=0.08, solver="highs")

        m_lgb.fit(Xr_tr, yr_tr, sample_weight=w_tr)
        m_cat.fit(Xr_tr, yr_tr, sample_weight=w_tr)
        m_xgb.fit(Xr_tr, yr_tr, sample_weight=w_tr)
        m_hub.fit(Xr_tr_s, yr_tr, sample_weight=w_tr)
        m_q50.fit(Xr_tr_s, yr_tr, sample_weight=w_tr)
        self.res_models_ = {"lgb": m_lgb, "cat": m_cat, "xgb": m_xgb, "hub": m_hub, "q50": m_q50}

        M_va = np.column_stack([
            btot_va + m_lgb.predict(Xr_va),
            btot_va + m_cat.predict(Xr_va),
            btot_va + m_xgb.predict(Xr_va),
            btot_va + m_hub.predict(Xr_va_s),
            btot_va + m_q50.predict(Xr_va_s),
        ])

        def _r5_obj(x: np.ndarray) -> float:
            w = np.exp(x[:5]) / np.sum(np.exp(x[:5]))
            al = 1.0 / (1.0 + math.exp(-float(x[5])))
            pr = np.clip((1.0 - al) * btot_va + al * (M_va @ w), 0.8, 5.5)
            return float(np.mean(np.abs(yt_va - pr)))

        res5 = minimize(_r5_obj, x0=np.zeros(6), method="BFGS")
        self.w_res5_ = np.exp(res5.x[:5]) / np.sum(np.exp(res5.x[:5]))
        self.alpha_res5_ = 1.0 / (1.0 + math.exp(-float(res5.x[5])))

        # 3. Fit Gentle Festive-Only Prior (Dec 20-Jan 31) strictly on Train (zero year-round bleed)
        sh, sa = float(forward_dc_cfg["scale_h"]), float(forward_dc_cfg["scale_a"])
        rho, d0 = float(forward_dc_cfg["rho"]), float(forward_dc_cfg["delta_diag"])
        fest_tr = compute_festive_flag(train_df)
        f_idx = np.where(fest_tr > 0.0)[0]
        if len(f_idx) >= 50:
            yh_f = train_df["FT_HomeScore"].values.astype(int)[f_idx]
            ya_f = train_df["FT_AwayScore"].values.astype(int)[f_idx]
            bx_f = base_tr[f_idx]
            ff = fest_tr[f_idx]

            def _f_obj(x: np.ndarray) -> float:
                bp, bd = float(x[0]), float(x[1])
                nll = 0.0
                for j in range(len(f_idx)):
                    lh = max(0.08, sh * bx_f[j, 0])
                    la = max(0.08, sa * bx_f[j, 1])
                    tot = lh + la
                    shrink = float(np.clip(bp * ff[j], 0.0, 0.10))
                    sh_n = (1.0 - shrink) * (lh / tot) + shrink * 0.50
                    mat = build_dibp_fn(tot * sh_n, tot * (1.0 - sh_n), rho=rho, delta_diag=d0 + bd * ff[j])
                    nll -= math.log(max(1e-9, float(mat[min(yh_f[j], 8), min(ya_f[j], 8)])))
                return nll / len(f_idx) + 0.005 * (bp * bp + bd * bd)

            res_f = minimize(_f_obj, x0=[0.04, 0.01], bounds=[(0.0, 0.10), (0.0, 0.04)], method="L-BFGS-B", options={"maxiter": 50})
            self.beta_parity_ = round(float(res_f.x[0]), 4)
            self.beta_diag_ = round(float(res_f.x[1]), 4)

        return self

    def refit_full_for_serving(
        self,
        full_df: pd.DataFrame,
        X_tot_full: np.ndarray,
        L0_full: np.ndarray,
        layer0_state: Dict[str, Any],
        base_full: Optional[np.ndarray] = None,
        forward_dc_cfg: Optional[Dict[str, float]] = None,
        build_dibp_fn=None,
        extract_metrics_fn=None,
    ) -> "OracleVNext5Engine":
        """Refits Head 2A & Head 2B base models on full history for live serving (Val weights locked)."""
        Xt_f, self.med_tot_ = _clean_matrix(np.hstack([X_tot_full, L0_full]))
        yt_f = (full_df["FT_HomeScore"].values + full_df["FT_AwayScore"].values).astype(float)
        idx = np.arange(len(full_df))
        w_f = np.exp(-math.log(2.0) * (len(full_df) - 1 - idx) / max(400.0, len(full_df) * 0.30))
        w_f /= w_f.mean()
        self.xgb_pois_.fit(Xt_f, yt_f, sample_weight=w_f)
        self.lgb_pois_.fit(Xt_f, yt_f, sample_weight=w_f)
        self.layer0_state_ = layer0_state

        if base_full is not None and forward_dc_cfg is not None and build_dibp_fn is not None and extract_metrics_fn is not None and self.res_models_ is not None:
            btot_f, pdir_f, pbt_f = self._compute_base_dibp_arrays(base_full, forward_dc_cfg, build_dibp_fn, extract_metrics_fn)
            Xr_f, self.res_state_ = build_nuanced_residual_features(full_df, btot_f, pdir_f, pbt_f, L0_full)
            yr_f = yt_f - btot_f
            self.res_scaler_ = StandardScaler()
            Xr_f_s = self.res_scaler_.fit_transform(Xr_f)
            self.res_models_["lgb"].fit(Xr_f, yr_f, sample_weight=w_f)
            self.res_models_["cat"].fit(Xr_f, yr_f, sample_weight=w_f)
            self.res_models_["xgb"].fit(Xr_f, yr_f, sample_weight=w_f)
            self.res_models_["hub"].fit(Xr_f_s, yr_f, sample_weight=w_f)
            self.res_models_["q50"].fit(Xr_f_s, yr_f, sample_weight=w_f)
        return self

    def predict_matrices_and_intel(
        self,
        df: pd.DataFrame,
        X_tot: np.ndarray,
        L0: np.ndarray,
        base_xgs: np.ndarray,
        forward_dc_cfg: Dict[str, float],
        build_dibp_fn,
        extract_metrics_fn,
        is_upcoming: bool = False,
    ) -> Tuple[List[np.ndarray], List[Dict[str, Any]]]:
        """Produces reconciled 9x9 matrices + complete vNext.5 3-Head + 5-Model Min-Delta intelligence."""
        Xt, _ = _clean_matrix(np.hstack([X_tot, L0]), self.med_tot_)
        sh, sa = float(forward_dc_cfg["scale_h"]), float(forward_dc_cfg["scale_a"])
        rho, d0 = float(forward_dc_cfg["rho"]), float(forward_dc_cfg["delta_diag"])
        fest = compute_festive_flag(df)

        p_xgb = self.xgb_pois_.predict(Xt)
        p_lgb = self.lgb_pois_.predict(Xt)

        # Precompute 5-Model Min-Delta Error-Correction Residual Consensus if available
        btot_arr, pdir_arr, pbt_arr = self._compute_base_dibp_arrays(base_xgs, forward_dc_cfg, build_dibp_fn, extract_metrics_fn)
        M5_preds: Optional[np.ndarray] = None
        if self.res_models_ is not None and self.res_scaler_ is not None:
            if is_upcoming:
                Xr = transform_nuanced_residual_upcoming(df, btot_arr, pdir_arr, pbt_arr, L0, self.res_state_)
            else:
                Xr, _ = build_nuanced_residual_features(df, btot_arr, pdir_arr, pbt_arr, L0)
            Xr_s = self.res_scaler_.transform(Xr)
            M5_preds = np.column_stack([
                btot_arr + self.res_models_["lgb"].predict(Xr),
                btot_arr + self.res_models_["cat"].predict(Xr),
                btot_arr + self.res_models_["xgb"].predict(Xr),
                btot_arr + self.res_models_["hub"].predict(Xr_s),
                btot_arr + self.res_models_["q50"].predict(Xr_s),
            ])

        mats_out: List[np.ndarray] = []
        intel_out: List[Dict[str, Any]] = []

        for i in range(len(df)):
            lh = max(0.08, sh * base_xgs[i, 0])
            la = max(0.08, sa * base_xgs[i, 1])
            d_eff = d0
            if fest[i] > 0.0:
                tot0 = lh + la
                shrink = float(np.clip(self.beta_parity_ * fest[i], 0.0, 0.10))
                sh_n = (1.0 - shrink) * (lh / tot0) + shrink * 0.50
                lh, la = tot0 * sh_n, tot0 * (1.0 - sh_n)
                d_eff = float(np.clip(d0 + self.beta_diag_ * fest[i], -0.04, 0.08))

            prior_mat = build_dibp_fn(lh, la, rho=rho, delta_diag=d_eff)
            st0 = extract_metrics_fn(prior_mat)
            dibp_tot = float(st0[0] + st0[1])

            p_dir = np.array([st0[2], st0[3], st0[4]], dtype=float)
            p_bt = float(st0[6])

            # Head 2A: Poisson-Mean probability energy (keeps O2.5 & BTTS Brier razor-sharp!)
            exp_t = float(np.clip(
                self.w_h2_[0] * p_xgb[i] + self.w_h2_[1] * p_lgb[i] + self.w_h2_[2] * dibp_tot,
                0.6, 5.5,
            ))
            p_bins = np.array([math.exp(-exp_t) * (exp_t ** k) / math.factorial(k) for k in range(5)] + [0.0])
            p_bins[5] = max(1e-4, 1.0 - p_bins[:5].sum())
            p_bins /= p_bins.sum()

            # Head 2B: 5-Model Min-Delta Error-Correction Consensus + Goal Consensus %
            if M5_preds is not None:
                m5_row = M5_preds[i]
                target_5m = float(np.clip((1.0 - self.alpha_res5_) * dibp_tot + self.alpha_res5_ * float(m5_row @ self.w_res5_), 0.8, 5.5))
                votes = [int(round(float(np.clip(v, 0.0, 6.0)))) for v in m5_row]
                int_t, _, g_cons_lbl = format_goal_consensus(votes)
                ep_std = float(np.std(m5_row))
            else:
                target_5m = exp_t
                cdf = np.cumsum(p_bins)
                int_t = int(np.searchsorted(cdf, 0.50))
                g_cons_lbl = "⚪ Matrix Median"
                ep_std = float(np.std([p_xgb[i], p_lgb[i], dibp_tot]))

            bins_k = np.array([0.0, 1.0, 2.0, 3.0, 4.0, 5.5])
            mu_b = float(np.sum(p_bins * bins_k))
            var_int = float(np.sum(p_bins * (bins_k - mu_b) ** 2))
            swing = self.swing_mult * math.sqrt(var_int + ep_std * ep_std)
            lo_g = max(0, int(math.floor(target_5m - swing + 0.35)))
            hi_g = max(lo_g + 1, int(math.ceil(target_5m + swing - 0.35)))

            rec_mat, kl, agr = reconcile_3heads_ipfp(prior_mat, p_dir, p_bins, p_bt)
            st_r = extract_metrics_fn(rec_mat)
            t3 = top3_scores_from_matrix(rec_mat)
            dc_score = dir_clarity_0_100(np.array([st_r[2], st_r[3], st_r[4]]))

            delta_gls = float(exp_t - dibp_tot)
            delta_win_pct = float(max(abs(st_r[2] - st0[2]), abs(st_r[3] - st0[3]), abs(st_r[4] - st0[4])) * 100.0)
            delta_btts_pct = float((st_r[6] - st0[6]) * 100.0)
            if M5_preds is not None:
                m5_vals = [round(float(v), 2) for v in M5_preds[i]]
                m5_votes = [int(round(float(np.clip(v, 0.0, 6.0)))) for v in M5_preds[i]]
                m5_spread = round(float(np.max(M5_preds[i]) - np.min(M5_preds[i])), 2)
            else:
                m5_vals = [None, None, None, None, None]
                m5_votes = []
                m5_spread = None

            model_diag = {
                "engine_type": "Oracle vNext.5 (3-Head + 5-Model Consensus)",
                "dibp_tot": round(dibp_tot, 2),
                "xgb_pois": round(float(p_xgb[i]), 2),
                "lgb_pois": round(float(p_lgb[i]), 2),
                "exp_tot_h2a": round(exp_t, 2),
                "delta_gls": round(delta_gls, 2),
                "delta_win_pct": round(delta_win_pct, 1),
                "delta_btts_pct": round(delta_btts_pct, 1),
                "m5_lgb": m5_vals[0],
                "m5_cat": m5_vals[1],
                "m5_xgb": m5_vals[2],
                "m5_hub": m5_vals[3],
                "m5_q50": m5_vals[4],
                "m5_votes": m5_votes,
                "m5_spread": m5_spread,
                "dibp_ov25_pct": round(float(st0[5]) * 100.0, 1),
                "rec_ov25_pct": round(float(st_r[5]) * 100.0, 1),
                "dibp_btts_pct": round(float(st0[6]) * 100.0, 1),
                "rec_btts_pct": round(float(st_r[6]) * 100.0, 1),
            }

            mats_out.append(rec_mat)
            intel_out.append({
                "p_dir": [float(st_r[2]), float(st_r[3]), float(st_r[4])],
                "dir_bar_3way": format_3way_horizontal_bar(st_r[2], st_r[3], st_r[4], width=15),
                "dir_clarity": dc_score,
                "winner_confidence": format_winner_confidence(dc_score),
                "likely_total_int": int_t,
                "target_goals_5m": round(target_5m, 2),
                "goal_consensus": g_cons_lbl,
                "exp_total": round(exp_t, 2),
                "goal_swing": round(swing, 2),
                "goal_range": f"{lo_g}-{hi_g}g",
                "goal_bins": [round(float(x) * 100.0, 1) for x in p_bins],
                "goal_clarity": goal_clarity_0_100(p_bins),
                "top3_scores": " | ".join([f"{sc} ({pr:.1f}%)" for sc, pr in t3]),
                "agreement": agr,
                "model_diag": model_diag,
            })

        return mats_out, intel_out
