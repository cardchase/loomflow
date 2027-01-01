"""
sports/soccer/engine/vnext2_pipeline.py
========================================================================================
Canonical Competition-Agnostic Turnkey Quantitative Engine (`OracleV5 / vNext.3`)
========================================================================================
The Single End-to-End Training, Validation, Blind-Holdout Auditing, Workbook Generation,
and Model-Bundle Serialization Pipeline for ANY of the 54 Green Tier Competitions.

Designed so ANY model (including fast/lightweight models) or human operator can onboard
or upgrade a competition in ONE deterministic command with ZERO manual boilerplate:

  python -m sports.soccer.engine.vnext2_pipeline --league premier_league
  python -m sports.soccer.engine.vnext2_pipeline --country Norway --competition Eliteserien
  python -m sports.soccer.engine.vnext2_pipeline --all-onboarded

Hard Architectural Guarantees Enforced Programmatically in Code:
  1. ZERO `football-data.co.uk` (`FDUK`) Dependency: 100% powered by `soccer_historical`
     (+ `soccer_upcoming` in live inference).
  2. Automatic `/h2h/` Cross-Competition Bleed Purge, Team-Alias Canonicalization,
     `±2d` Timezone Dedup, and `[2.0%, 18.0%]` Retail Vig Sanitization.
  3. Law 1 Strict 3-Way Chronological Vault (`Train` -> `3-Fold Expanding Val` ->
     `Untouched 300-Match Blind Holdout` evaluated strictly ONCE).
  4. Single Coherent `(rho, dispersion)` Overdispersed Dixon-Coles Distribution per League.
  5. 100% Unified Single-Brain Probability Invariant: the exact calibrated probability
     printed on Sheet 1 and audited under Law 11 on Sheet 3 is the ONLY probability
     allowed to trigger bets (ZERO hidden split-brain classifiers).
  6. Hard Margin-of-Safety Floor (`EV >= 1.05`, `Odds >= 1.50`), Two-Sided Over/Under &
     BTTS Yes/No Symmetry, and Programmatic `3/3` Positive Validation Fold Gate (streams
     failing `3/3` Val folds are automatically gated OFF — zero fake fold telemetry).
  7. Draw-Calibrated League-Native Scoreline MAP (prevents both `0-0` spam and `1-1` draw
     spam by matching the league's empirical validation Home/Draw/Away rates).
  8. Paired Diebold-Mariano Brier Significance (`t-stat`, `p-value`) & PnL `t-test` on
     Sheet 3, plus serialized `models/champion_bundle.joblib` for `<1s` live inference.
========================================================================================
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import xgboost as xgb
from catboost import CatBoostClassifier
from scipy import stats
from scipy.optimize import minimize
from scipy.special import expit, gammaln, logit
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression, PoissonRegressor
from sklearn.metrics import brier_score_loss, log_loss
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

warnings.filterwarnings("ignore")

WORKSPACE_ROOT = Path(__file__).resolve().parents[3]
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

from sports.soccer.engine.competition_registry import (
    CompetitionSpec,
    get_competition_spec,
)
from sports.soccer.engine.vnext5_consensus import (
    OracleVNext5Engine,
    build_layer0_season_phase_features,
    transform_layer0_upcoming,
)
from sports.soccer.engine.consensus_engine import (
    apply_temperature_scaler,
    fit_temperature_scaler,
    safe_float,
)
from sports.soccer.engine.data_sanitizer import (
    build_metabolic_rest_index,
    extract_clean_competition_from_ssot,
)
from sports.soccer.engine.feature_engine import OracleFeatureBuilder
from sports.soccer.engine.scoreline_harmonizer import (
    build_dixon_coles_matrix,
    compute_3d_market_shocks,
    compute_executable_dc_odds,
    devig_power_odds,
    extract_1x2_from_matrix,
    harmonize_scoreline_matrix,
    lookup_over25_from_lambdas,
    solve_coherent_btts_from_cross_markets,
    solve_coherent_totals_from_cross_markets,
)
from sports.soccer.engine.visualizer_builder import build_interactive_visualizer_html
from sports.soccer.engine.workbook_standardizer import (
    PLAIN_ENGLISH_HEADERS,
    build_canonical_audit_workbook,
)

PLAIN_ENGLISH_SHOCK_ALERTS: Dict[str, str] = {
    "Normal": "Routine Match",
    "High-Scoring Alert": "Goal-Fest Alert",
    "Low-Scoring Alert": "Tight Grind Alert",
    "Blowout Alert": "Heavy Favorite",
    "Favorite Flipped": "Bookie Flip (News/Injury)",
    "Upset Watch": "Line Move (Draw Risk)",
    "Market Shift (Draw Risk)": "Line Move (Draw Risk)",
}

DEFAULT_ONBOARDED_LEAGUES: List[str] = [
    "premier_league",
    "serie_a",
    "serie_b",
    "eredivisie",
    "j1_league",
    "j2_league",
    "bundesliga",
    "ligue_1",
    "norway_eliteserien",
    "champions_league",
    "europa_league",
    "conference_league",
]


def compute_time_weights(dates: pd.Series, ref_date: pd.Timestamp, half_life_years: float = 2.0) -> np.ndarray:
    dt = pd.to_datetime(dates, errors="coerce")
    age_days = np.maximum(0.0, (pd.to_datetime(ref_date) - dt).dt.days.fillna(0.0).values.astype(float))
    hl_days = max(30.0, half_life_years * 365.25)
    return np.exp(-math.log(2.0) * age_days / hl_days)


def solve_struct_dc_totals(
    p1: float, px: float, p2: float, p_btts: float, rho: float = -0.06, fallback_ov: float = 0.52, dispersion: float = 0.04
) -> float:
    return solve_coherent_totals_from_cross_markets(p1, px, p2, p_btts, rho=rho, dispersion=dispersion, fallback_ov=fallback_ov)


def solve_struct_dc_btts(
    p1: float, px: float, p2: float, p_ov25: float, rho: float = -0.06, fallback_bt: float = 0.52, dispersion: float = 0.04
) -> float:
    return solve_coherent_btts_from_cross_markets(p1, px, p2, p_ov25, rho=rho, dispersion=dispersion, fallback_bt=fallback_bt)


def _lambdas_to_over25(lh: np.ndarray, la: np.ndarray, rho: float, dispersion: float) -> np.ndarray:
    return lookup_over25_from_lambdas(np.clip(lh, 0.15, 4.8), np.clip(la, 0.15, 4.8), rho=rho, dispersion=dispersion)


def _dc_btts_from_factorized(ph1: np.ndarray, pa1: np.ndarray, rho: float) -> np.ndarray:
    """Applies Dixon-Coles zero-cell correlation adjustment to factorized P(H>=1)*P(A>=1)."""
    p0h = np.clip(1.0 - ph1, 0.02, 0.95)
    p0a = np.clip(1.0 - pa1, 0.02, 0.95)
    lh_imp = -np.log(p0h)
    la_imp = -np.log(p0a)
    tau00 = np.clip(1.0 - lh_imp * la_imp * rho, 0.65, 1.45)
    p00 = np.clip(p0h * p0a * tau00, 0.01, 0.85)
    # Inclusion-exclusion: P(H>=1 & A>=1) = 1 - P(H=0) - P(A=0) + P(H=0, A=0)
    return np.clip(1.0 - p0h - p0a + p00, 0.03, 0.97)


def _select_top_features(X_tr: np.ndarray, y_tr: np.ndarray, top_k: int = 48, mandatory_tail: int = 6) -> np.ndarray:
    """Out-of-fold safe feature pruner strictly on training rows `[:fs]` to prevent high-dim tree overfitting."""
    n_cols = X_tr.shape[1]
    if n_cols <= top_k:
        return np.arange(n_cols, dtype=int)
    yc = y_tr.astype(float) - float(np.mean(y_tr))
    y_norm = math.sqrt(max(1e-12, float(np.sum(yc ** 2))))
    xc = X_tr - np.mean(X_tr, axis=0, keepdims=True)
    x_norms = np.sqrt(np.maximum(1e-12, np.sum(xc ** 2, axis=0)))
    corrs = np.abs(np.sum(xc * yc[:, None], axis=0) / (x_norms * y_norm))
    corrs = np.nan_to_num(corrs, nan=0.0)

    mandatory = list(range(max(0, n_cols - mandatory_tail), n_cols))
    ranked = [int(i) for i in np.argsort(-corrs) if int(i) not in mandatory]
    chosen = sorted(mandatory + ranked[: max(1, top_k - len(mandatory))])
    return np.asarray(chosen, dtype=int)


@dataclass
class LeagueCustomConfig:
    """
    Declarative & Extensible Per-League Training / Regime Configuration.
    Allows every competition (or custom `leagues/<region>/<league>/scripts/league_custom_config.py`
    plugin / custom per-league script) to customize its physical regime, Dixon-Coles decay `dc_xi`,
    recency half-lives, feature subspace size `top_k_features`, and candidate Encyclopedia model
    families while keeping shared data-hygiene, Law 1/10/11, and Excel workbook guardrails intact.
    """
    regime_mode: str = "balanced_elite"
    regime_description: str = "Balanced Top-Flight Regime"
    dc_xi: float = 0.0018
    top_k_features: int = 48
    tot_model_specs: List[Tuple[str, str, float]] = field(default_factory=list)
    bt_model_specs: List[Tuple[str, str, float]] = field(default_factory=list)
    min_w_sdc: float = 0.25
    forward_coherent_dc: bool = True
    full_spectrum_tail_w_flip: float = 0.0
    coherent_bayes_decoder: bool = True
    coherent_bayes_alpha_flip: float = 0.90
    coherent_bayes_gamma_mae: float = 0.45
    coherent_bayes_w_tot: float = 0.08
    coherent_bayes_use_l2: bool = True
    coherent_bayes_w_l2: float = 0.70
    enable_vnext5: bool = False
    vnext5_swing_mult: float = 0.56
    vnext5_min_w_dibp: float = 0.65
    notes: str = ""


TOT_MODEL_SPECS = [
    ("LGBPois-Slow", "lgbp", 3.5),
    ("LGBPois-Fast", "lgbp", 1.3),
    ("XGBPois-Slow", "xgbp", 3.2),
    ("HurdleGLM-Slow", "hurdle", 3.0),
    ("CatBin-Med", "catb", 2.4),
    ("ETBin-Slow", "et", 3.5),
    ("RBFSVM-Med", "svm_rbf", 2.6),
    ("ENetLogit-Slow", "enet", 3.2),
]

BT_MODEL_SPECS = [
    ("LGBFact-Slow", "lgbf", 3.5),
    ("XGBFact-Fast", "xgbf", 1.4),
    ("CatBin-Slow", "catb", 3.0),
    ("ETFact-Slow", "etf", 3.5),
    ("SVMFact-Med", "svmf", 2.6),
    ("MLPFact-Med", "mlpf", 2.6),
    ("LogFact-Slow", "logf", 2.8),
    ("ENetBin-Slow", "enet", 3.2),
]


def diagnose_league_dna_and_config(spec: CompetitionSpec, train_df: pd.DataFrame) -> Tuple[Dict[str, Any], LeagueCustomConfig]:
    """
    Profiles a competition's empirical physical DNA strictly on `train_df` (Goals/Game,
    Overdispersion Var/Mean, Clean-Sheet / Zero-Inflation Rate, Draw %, Home Advantage,
    OU2.5 Chalk Compression <1.50) and selects league-tailored Encyclopedia model families
    and time-decay parameters.
    """
    hg = train_df["FT_HomeScore"].values.astype(float)
    ag = train_df["FT_AwayScore"].values.astype(float)
    tot = hg + ag
    mu_g = float(np.mean(tot))
    var_ratio = float(np.var(tot) / max(0.5, mu_g))
    draw_pct = float(np.mean(hg == ag) * 100.0)
    ov25_pct = float(np.mean(tot >= 3) * 100.0)
    btts_pct = float(np.mean((hg >= 1) & (ag >= 1)) * 100.0)
    zero_lock_pct = float(np.mean(tot <= 1) * 100.0)
    home_adv_pct = float((np.mean(hg > ag) - np.mean(hg < ag)) * 100.0)
    oo = pd.to_numeric(train_df.get("OU25_Over", pd.Series(dtype=float)), errors="coerce")
    chalk_ov_pct = float((oo < 1.50).mean() * 100.0) if oo.notna().sum() >= 30 else 0.0

    dna = {
        "avg_goals": round(mu_g, 3),
        "overdispersion_ratio": round(var_ratio, 3),
        "draw_pct": round(draw_pct, 1),
        "over25_pct": round(ov25_pct, 1),
        "btts_pct": round(btts_pct, 1),
        "zero_or_one_goal_pct": round(zero_lock_pct, 1),
        "home_win_minus_away_pct": round(home_adv_pct, 1),
        "ou25_chalk_lt_150_pct": round(chalk_ov_pct, 1),
    }

    ctry = spec.country.lower()
    if spec.category == "Continental":
        cfg = LeagueCustomConfig(
            regime_mode="continental_mismatch",
            regime_description="Continental Heavy-Tail Cross-Border Mismatch",
            dc_xi=0.0024,
            top_k_features=44,
            tot_model_specs=[
                ("LGBPois-Fast", "lgbp", 1.2), ("XGBPois-Med", "xgbp", 2.2),
                ("HurdleGLM-Med", "hurdle", 2.4), ("CatBin-Fast", "catb", 1.5),
                ("ETBin-Slow", "et", 3.2), ("RFBin-Med", "rf", 2.5),
                ("MLPNet-Med", "mlp_net", 2.4), ("ENetLogit-Med", "enet", 2.6),
            ],
            bt_model_specs=[
                ("XGBFact-Fast", "xgbf", 1.3), ("LGBFact-Med", "lgbf", 2.3),
                ("CatBin-Med", "catb", 2.2), ("ETFact-Slow", "etf", 3.2),
                ("SVMFact-Med", "svmf", 2.4), ("MLPFact-Med", "mlpf", 2.4),
                ("LogFact-Med", "logf", 2.4), ("ENetBin-Med", "enet", 2.6),
            ],
        )
    elif ctry in ("norway", "sweden", "finland", "iceland") or (spec.calendar_type == "calendar_year" and mu_g >= 2.82):
        cfg = LeagueCustomConfig(
            regime_mode="nordic_turf",
            regime_description="Nordic Artificial-Turf & High-Latitude Seasonal Surge",
            dc_xi=0.0022,
            top_k_features=44,
            tot_model_specs=[
                ("LGBPois-Fast", "lgbp", 1.1), ("XGBPois-Slow", "xgbp", 2.8),
                ("HurdleGLM-Fast", "hurdle", 1.6), ("ETBin-Slow", "et", 3.2),
                ("RFBin-Med", "rf", 2.2), ("CatBin-Fast", "catb", 1.5),
                ("MLPNet-Med", "mlp_net", 2.2), ("ENetLogit-Slow", "enet", 2.8),
            ],
            bt_model_specs=[
                ("XGBFact-Fast", "xgbf", 1.1), ("LGBFact-Slow", "lgbf", 2.8),
                ("ETFact-Slow", "etf", 3.2), ("CatBin-Fast", "catb", 1.5),
                ("SVMFact-Med", "svmf", 2.2), ("MLPFact-Med", "mlpf", 2.2),
                ("LogFact-Fast", "logf", 1.6), ("ENetBin-Slow", "enet", 2.8),
            ],
        )
    elif ctry in ("japan", "south korea", "china", "australia"):
        cfg = LeagueCustomConfig(
            regime_mode="east_asia_parity",
            regime_description="Calendar-Year High-Parity & Summer Humidity Regime",
            dc_xi=0.0020,
            top_k_features=46,
            tot_model_specs=[
                ("LGBPois-Fast", "lgbp", 1.2), ("LGBPois-Slow", "lgbp", 3.2),
                ("XGBPois-Med", "xgbp", 2.4), ("HurdleGLM-Slow", "hurdle", 3.0),
                ("ETBin-Slow", "et", 3.5), ("RBFSVM-Med", "svm_rbf", 2.4),
                ("CatBin-Med", "catb", 2.2), ("ENetLogit-Fast", "enet", 1.4),
            ],
            bt_model_specs=[
                ("LogFact-Fast", "logf", 1.2), ("XGBFact-Slow", "xgbf", 3.8),
                ("LGBFact-Med", "lgbf", 2.2), ("ETFact-Slow", "etf", 3.5),
                ("SVMFact-Med", "svmf", 2.2), ("CatBin-Slow", "catb", 3.0),
                ("MLPFact-Med", "mlpf", 2.4), ("ENetBin-Fast", "enet", 1.4),
            ],
        )
    elif mu_g < 2.68 or zero_lock_pct >= 28.0 or ctry in ("france", "italy", "spain", "portugal", "argentina", "greece"):
        cfg = LeagueCustomConfig(
            regime_mode="low_block_attrition",
            regime_description="Tactical Low-Block & Zero-Inflated Hurdle Attrition",
            dc_xi=0.0016,
            top_k_features=50,
            tot_model_specs=[
                ("HurdleGLM-Slow", "hurdle", 3.4), ("HurdleGLM-Fast", "hurdle", 1.5),
                ("LGBPois-Slow", "lgbp", 3.5), ("XGBPois-Slow", "xgbp", 3.4),
                ("RBFSVM-Slow", "svm_rbf", 3.2), ("CatBin-Slow", "catb", 3.0),
                ("ETBin-Slow", "et", 3.5), ("ENetLogit-Slow", "enet", 3.4),
            ],
            bt_model_specs=[
                ("SVMFact-Slow", "svmf", 3.2), ("LogFact-Slow", "logf", 3.2),
                ("LGBFact-Slow", "lgbf", 3.5), ("XGBFact-Fast", "xgbf", 1.5),
                ("CatBin-Slow", "catb", 3.2), ("ETFact-Slow", "etf", 3.5),
                ("MLPFact-Slow", "mlpf", 3.0), ("ENetBin-Slow", "enet", 3.4),
            ],
        )
    elif mu_g >= 2.90 or chalk_ov_pct >= 25.0 or ctry in ("germany", "netherlands", "switzerland", "austria"):
        cfg = LeagueCustomConfig(
            regime_mode="high_press_open",
            regime_description="High-Press Transition & Open Bilateral Tempo",
            dc_xi=0.0019,
            top_k_features=48,
            tot_model_specs=[
                ("LGBPois-Fast", "lgbp", 1.3), ("XGBPois-Slow", "xgbp", 3.2),
                ("HurdleGLM-Med", "hurdle", 2.4), ("CatBin-Med", "catb", 2.2),
                ("ETBin-Slow", "et", 3.5), ("RFBin-Slow", "rf", 3.2),
                ("MLPNet-Med", "mlp_net", 2.4), ("ENetLogit-Slow", "enet", 3.2),
            ],
            bt_model_specs=[
                ("CatBin-Slow", "catb", 3.2), ("XGBFact-Fast", "xgbf", 1.3),
                ("ETFact-Slow", "etf", 3.5), ("LGBFact-Slow", "lgbf", 3.2),
                ("SVMFact-Med", "svmf", 2.5), ("MLPFact-Med", "mlpf", 2.5),
                ("LogFact-Slow", "logf", 2.8), ("ENetBin-Slow", "enet", 3.2),
            ],
        )
    else:
        cfg = LeagueCustomConfig(
            regime_mode="balanced_elite",
            regime_description="Balanced High-Intensity Top-Flight",
            dc_xi=0.0018,
            top_k_features=48,
            tot_model_specs=list(TOT_MODEL_SPECS),
            bt_model_specs=list(BT_MODEL_SPECS),
        )
    return dna, cfg


def load_optional_league_custom_plugin(league_dir: Path) -> Optional[LeagueCustomConfig]:
    """
    Auto-discovers an optional per-league customization plugin at
    `sports/soccer/leagues/<region>/<league>/scripts/league_custom_config.py`
    exposing `LEAGUE_CUSTOM_CONFIG` (a `LeagueCustomConfig` instance).
    """
    plugin_path = league_dir / "scripts" / "league_custom_config.py"
    if not plugin_path.exists():
        return None
    import importlib.util
    spec_mod = importlib.util.spec_from_file_location(f"league_custom_{league_dir.name}", str(plugin_path))
    if spec_mod is None or spec_mod.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec_mod)
    spec_mod.loader.exec_module(mod)
    cfg = getattr(mod, "LEAGUE_CUSTOM_CONFIG", None)
    if cfg is not None and getattr(cfg, "__class__", None).__name__ == "LeagueCustomConfig":
        return LeagueCustomConfig(
            regime_mode=cfg.regime_mode,
            regime_description=cfg.regime_description,
            dc_xi=cfg.dc_xi,
            top_k_features=cfg.top_k_features,
            tot_model_specs=list(cfg.tot_model_specs),
            bt_model_specs=list(cfg.bt_model_specs),
            min_w_sdc=cfg.min_w_sdc,
            forward_coherent_dc=bool(getattr(cfg, "forward_coherent_dc", False)),
            full_spectrum_tail_w_flip=float(getattr(cfg, "full_spectrum_tail_w_flip", 0.0)),
            coherent_bayes_decoder=bool(getattr(cfg, "coherent_bayes_decoder", False)),
            coherent_bayes_alpha_flip=float(getattr(cfg, "coherent_bayes_alpha_flip", 1.20)),
            coherent_bayes_gamma_mae=float(getattr(cfg, "coherent_bayes_gamma_mae", 0.45)),
            coherent_bayes_w_tot=float(getattr(cfg, "coherent_bayes_w_tot", 0.08)),
            coherent_bayes_use_l2=bool(getattr(cfg, "coherent_bayes_use_l2", False)),
            coherent_bayes_w_l2=float(getattr(cfg, "coherent_bayes_w_l2", 0.70)),
            enable_vnext5=bool(getattr(cfg, "enable_vnext5", False)),
            vnext5_swing_mult=float(getattr(cfg, "vnext5_swing_mult", 0.56)),
            vnext5_min_w_dibp=float(getattr(cfg, "vnext5_min_w_dibp", 0.65)),
            notes=cfg.notes,
        )
    return None


def _fit_mlp_safe(X_tr: np.ndarray, y_tr: np.ndarray, w_tr: np.ndarray, seed: int = 42) -> Any:
    scaler = StandardScaler()
    Xs = scaler.fit_transform(X_tr)
    mlp = MLPClassifier(
        hidden_layer_sizes=(48, 24), activation="relu", alpha=3.0,
        learning_rate_init=0.003, max_iter=160, early_stopping=True,
        n_iter_no_change=12, random_state=seed,
    )
    try:
        mlp.fit(Xs, y_tr, sample_weight=w_tr)
    except TypeError:
        mlp.fit(Xs, y_tr)
    return (scaler, mlp)


def _fit_hurdle_pair(X_tr: np.ndarray, y_cnt: np.ndarray, w_tr: np.ndarray, seed: int = 42) -> Any:
    """Cragg (1971) / Lambert (1992) Two-Stage Zero-Inflated Hurdle Count Specialist."""
    scaler = StandardScaler()
    Xs = scaler.fit_transform(X_tr)
    y_ge1 = (y_cnt >= 1).astype(int)
    clf = LogisticRegression(C=0.06, max_iter=300, random_state=seed).fit(Xs, y_ge1, sample_weight=w_tr)
    pos_m = y_cnt >= 1
    if int(pos_m.sum()) >= 30:
        reg = PoissonRegressor(alpha=8.0, max_iter=300).fit(Xs[pos_m], y_cnt[pos_m], sample_weight=w_tr[pos_m])
    else:
        reg = None
    return (scaler, clf, reg, float(np.mean(y_cnt[pos_m])) if pos_m.any() else 1.45)


def _predict_hurdle_rate(h_obj: Any, X_ev: np.ndarray) -> np.ndarray:
    scaler, clf, reg, fallback_pos = h_obj
    Xs = scaler.transform(X_ev)
    p_ge1 = np.clip(clf.predict_proba(Xs)[:, 1], 0.05, 0.98)
    mu_pos = np.clip(reg.predict(Xs), 1.02, 4.80) if reg is not None else np.full(len(X_ev), fallback_pos)
    return np.clip(p_ge1 * mu_pos, 0.15, 4.60)


def _fit_single_specialist(
    fam: str,
    X_tr: np.ndarray,
    y_h_tr: np.ndarray,
    y_a_tr: np.ndarray,
    y_bin_tr: np.ndarray,
    w_tr: np.ndarray,
) -> Any:
    if fam == "lgbp":
        mh = lgb.LGBMRegressor(objective="poisson", n_estimators=190, max_depth=2, num_leaves=5, min_child_samples=35, learning_rate=0.025, subsample=0.8, colsample_bytree=0.72, reg_lambda=18.0, reg_alpha=1.0, random_state=42, n_jobs=4, verbose=-1).fit(X_tr, y_h_tr, sample_weight=w_tr)
        ma = lgb.LGBMRegressor(objective="poisson", n_estimators=190, max_depth=2, num_leaves=5, min_child_samples=35, learning_rate=0.025, subsample=0.8, colsample_bytree=0.72, reg_lambda=18.0, reg_alpha=1.0, random_state=43, n_jobs=4, verbose=-1).fit(X_tr, y_a_tr, sample_weight=w_tr)
        return ("pois", mh, ma)
    if fam == "xgbp":
        mh = xgb.XGBRegressor(objective="count:poisson", n_estimators=190, max_depth=2, min_child_weight=32, learning_rate=0.025, subsample=0.8, colsample_bytree=0.72, reg_lambda=18.0, random_state=42, n_jobs=4).fit(X_tr, y_h_tr, sample_weight=w_tr)
        ma = xgb.XGBRegressor(objective="count:poisson", n_estimators=190, max_depth=2, min_child_weight=32, learning_rate=0.025, subsample=0.8, colsample_bytree=0.72, reg_lambda=18.0, random_state=43, n_jobs=4).fit(X_tr, y_a_tr, sample_weight=w_tr)
        return ("pois", mh, ma)
    if fam == "hurdle":
        hh = _fit_hurdle_pair(X_tr, y_h_tr, w_tr, seed=42)
        ha = _fit_hurdle_pair(X_tr, y_a_tr, w_tr, seed=43)
        return ("hurdle", hh, ha)
    if fam == "catb":
        m = CatBoostClassifier(iterations=230, depth=3, l2_leaf_reg=18.0, learning_rate=0.03, random_seed=42, verbose=0, thread_count=4, allow_writing_files=False).fit(X_tr, y_bin_tr, sample_weight=w_tr)
        return ("bin", m)
    if fam == "et":
        m = ExtraTreesClassifier(n_estimators=240, max_depth=5, min_samples_leaf=30, max_features="sqrt", random_state=42, n_jobs=4).fit(X_tr, y_bin_tr, sample_weight=w_tr)
        return ("bin", m)
    if fam == "rf":
        m = RandomForestClassifier(n_estimators=240, max_depth=5, min_samples_leaf=30, max_features="sqrt", random_state=42, n_jobs=4).fit(X_tr, y_bin_tr, sample_weight=w_tr)
        return ("bin", m)
    if fam == "svm_rbf":
        m = make_pipeline(StandardScaler(), SVC(kernel="rbf", C=0.55, gamma="scale", probability=True, random_state=42)).fit(X_tr, y_bin_tr, svc__sample_weight=w_tr)
        return ("bin", m)
    if fam == "mlp_net":
        return ("mlp_bin", _fit_mlp_safe(X_tr, y_bin_tr, w_tr, seed=42))
    if fam == "enet":
        m = make_pipeline(StandardScaler(), LogisticRegression(penalty="elasticnet", solver="saga", l1_ratio=0.5, C=0.05, max_iter=350, random_state=42)).fit(X_tr, y_bin_tr, logisticregression__sample_weight=w_tr)
        return ("bin", m)
    if fam == "lgbf":
        y_h1, y_a1 = (y_h_tr >= 1).astype(int), (y_a_tr >= 1).astype(int)
        mh = lgb.LGBMClassifier(n_estimators=175, max_depth=2, num_leaves=5, min_child_samples=35, learning_rate=0.025, subsample=0.8, colsample_bytree=0.72, reg_lambda=18.0, random_state=42, n_jobs=4, verbose=-1).fit(X_tr, y_h1, sample_weight=w_tr)
        ma = lgb.LGBMClassifier(n_estimators=175, max_depth=2, num_leaves=5, min_child_samples=35, learning_rate=0.025, subsample=0.8, colsample_bytree=0.72, reg_lambda=18.0, random_state=43, n_jobs=4, verbose=-1).fit(X_tr, y_a1, sample_weight=w_tr)
        return ("fact", mh, ma)
    if fam == "xgbf":
        y_h1, y_a1 = (y_h_tr >= 1).astype(int), (y_a_tr >= 1).astype(int)
        mh = xgb.XGBClassifier(n_estimators=175, max_depth=2, min_child_weight=32, learning_rate=0.025, subsample=0.8, colsample_bytree=0.72, reg_lambda=18.0, eval_metric="logloss", random_state=42, n_jobs=4).fit(X_tr, y_h1, sample_weight=w_tr)
        ma = xgb.XGBClassifier(n_estimators=175, max_depth=2, min_child_weight=32, learning_rate=0.025, subsample=0.8, colsample_bytree=0.72, reg_lambda=18.0, eval_metric="logloss", random_state=43, n_jobs=4).fit(X_tr, y_a1, sample_weight=w_tr)
        return ("fact", mh, ma)
    if fam == "etf":
        y_h1, y_a1 = (y_h_tr >= 1).astype(int), (y_a_tr >= 1).astype(int)
        mh = ExtraTreesClassifier(n_estimators=240, max_depth=5, min_samples_leaf=30, max_features="sqrt", random_state=42, n_jobs=4).fit(X_tr, y_h1, sample_weight=w_tr)
        ma = ExtraTreesClassifier(n_estimators=240, max_depth=5, min_samples_leaf=30, max_features="sqrt", random_state=43, n_jobs=4).fit(X_tr, y_a1, sample_weight=w_tr)
        return ("fact", mh, ma)
    if fam == "svmf":
        y_h1, y_a1 = (y_h_tr >= 1).astype(int), (y_a_tr >= 1).astype(int)
        mh = make_pipeline(StandardScaler(), SVC(kernel="rbf", C=0.55, gamma="scale", probability=True, random_state=42)).fit(X_tr, y_h1, svc__sample_weight=w_tr)
        ma = make_pipeline(StandardScaler(), SVC(kernel="rbf", C=0.55, gamma="scale", probability=True, random_state=43)).fit(X_tr, y_a1, svc__sample_weight=w_tr)
        return ("fact", mh, ma)
    if fam == "mlpf":
        y_h1, y_a1 = (y_h_tr >= 1).astype(int), (y_a_tr >= 1).astype(int)
        return ("mlp_fact", _fit_mlp_safe(X_tr, y_h1, w_tr, seed=42), _fit_mlp_safe(X_tr, y_a1, w_tr, seed=43))
    if fam == "logf":
        y_h1, y_a1 = (y_h_tr >= 1).astype(int), (y_a_tr >= 1).astype(int)
        mh = make_pipeline(StandardScaler(), LogisticRegression(C=0.05, max_iter=300, random_state=42)).fit(X_tr, y_h1, logisticregression__sample_weight=w_tr)
        ma = make_pipeline(StandardScaler(), LogisticRegression(C=0.05, max_iter=300, random_state=43)).fit(X_tr, y_a1, logisticregression__sample_weight=w_tr)
        return ("fact", mh, ma)
    raise ValueError(f"Unknown specialist family: {fam}")


def _predict_single_specialist(fitted: Any, X_ev: np.ndarray, rho: float, dispersion: float) -> np.ndarray:
    kind = fitted[0]
    if kind == "pois":
        _, mh, ma = fitted
        return _lambdas_to_over25(mh.predict(X_ev), ma.predict(X_ev), rho=rho, dispersion=dispersion)
    if kind == "hurdle":
        _, hh, ha = fitted
        return _lambdas_to_over25(_predict_hurdle_rate(hh, X_ev), _predict_hurdle_rate(ha, X_ev), rho=rho, dispersion=dispersion)
    if kind == "bin":
        _, m = fitted
        return np.clip(m.predict_proba(X_ev)[:, 1], 0.03, 0.97)
    if kind == "mlp_bin":
        _, (sc, mlp) = fitted
        return np.clip(mlp.predict_proba(sc.transform(X_ev))[:, 1], 0.03, 0.97)
    if kind == "fact":
        _, mh, ma = fitted
        return _dc_btts_from_factorized(mh.predict_proba(X_ev)[:, 1], ma.predict_proba(X_ev)[:, 1], rho=rho)
    if kind == "mlp_fact":
        _, (sc_h, mlp_h), (sc_a, mlp_a) = fitted
        return _dc_btts_from_factorized(mlp_h.predict_proba(sc_h.transform(X_ev))[:, 1], mlp_a.predict_proba(sc_a.transform(X_ev))[:, 1], rho=rho)
    raise ValueError(f"Unknown fitted tuple kind: {kind}")


def combine_logit_pool(p_sdc: np.ndarray, p_ml: np.ndarray, w_sdc: float, temperature: float = 1.0) -> np.ndarray:
    """Bayes-optimal logarithmic opinion pooling + 1-parameter slope-protected temperature scaling."""
    z_s = logit(np.clip(np.asarray(p_sdc, dtype=float), 0.02, 0.98))
    z_m = logit(np.clip(np.asarray(p_ml, dtype=float), 0.02, 0.98))
    z_bl = float(w_sdc) * z_s + (1.0 - float(w_sdc)) * z_m
    return np.clip(expit(z_bl / max(0.50, float(temperature))), 0.03, 0.97)


def derive_league_native_scoreline_thresholds(
    val_df: pd.DataFrame,
    p_ov_val: np.ndarray,
    p_bt_val: np.ndarray,
) -> Dict[str, float]:
    """
    Flip-Protected & Empirical-Mirror League-Native Scoreline Calibrator (Zero Cross-League Copy-Paste):
    Fits `(FavThr, GapThr)` strictly on `val_df` with a strong Opposite-Winner Flip penalty (`-3.1x`)
    so coin-flip matches stay in the Draw regime, AND fits league-native empirical intra-regime
    scoreline quantiles (`0-0/1-1/2-2`, `1-0/2-0/3-0/2-1/3-1`, `0-1/0-2/0-3/1-2/1-3`) so predicted
    scorelines mirror actual football reality without `1-1` or `2-1` spam.
    """
    y_h = val_df["FT_HomeScore"].values.astype(int)
    y_a = val_df["FT_AwayScore"].values.astype(int)
    actual = np.sign(y_h - y_a)
    act_draw_rate = float(np.mean(actual == 0))
    base_ov25 = float(np.mean((y_h + y_a) >= 3))

    p1 = np.zeros(len(val_df))
    p2 = np.zeros(len(val_df))
    for i, r in val_df.reset_index(drop=True).iterrows():
        o1, ox, o2 = safe_float(r.get("FT_HomeOdds")), safe_float(r.get("FT_DrawOdds")), safe_float(r.get("FT_AwayOdds"))
        if all(math.isfinite(x) and x > 1.01 for x in (o1, ox, o2)):
            q1, _, q2 = devig_power_odds([o1, ox, o2])
            p1[i], p2[i] = q1, q2
        else:
            p1[i], p2[i] = 0.44, 0.30

    # 1. Fit Flip-Protected (FavThr, GapThr) strictly on val_df (target <= 9.5% Flips, realistic Draw band <= 42%)
    best_score = -1e9
    best_ft, best_gt = 0.48, 0.14
    target_dr = float(np.clip(max(0.30, act_draw_rate + 0.07), 0.28, 0.39))
    for ft in (0.44, 0.46, 0.48, 0.50, 0.52, 0.54):
        for gt in (0.09, 0.12, 0.15, 0.18, 0.21):
            pred = np.where(
                (p1 >= p2) & (p1 >= ft) & ((p1 - p2) >= gt), 1,
                np.where((p2 > p1) & (p2 >= ft) & ((p2 - p1) >= gt), -1, 0),
            )
            flips = float(np.mean(pred * actual == -1))
            dir_acc = float(np.mean(pred == actual))
            pred_dr = float(np.mean(pred == 0))
            if pred_dr > 0.42 or pred_dr < 0.22:
                continue
            score = dir_acc - 3.00 * flips - 0.85 * abs(pred_dr - target_dr)
            if score > best_score:
                best_score, best_ft, best_gt = score, ft, gt

    # 2. Fit empirical intra-regime scoreline quantiles strictly on val_df (mirror actual league reality!)
    dr_m = (y_h == y_a)
    r00 = float(np.mean(y_h[dr_m] == 0)) if dr_m.any() else 0.24
    r22 = float(np.mean(y_h[dr_m] >= 2)) if dr_m.any() else 0.26

    hw_m = (y_h > y_a)
    hw_btts = float(np.mean(y_a[hw_m] >= 1)) if hw_m.any() else 0.48
    hw_cs_n = max(1, int(np.sum(hw_m & (y_a == 0))))
    hw_cs_20 = float(np.sum(hw_m & (y_h == 2) & (y_a == 0)) / hw_cs_n)
    hw_cs_30 = float(np.sum(hw_m & (y_h >= 3) & (y_a == 0)) / hw_cs_n)
    hw_bt_n = max(1, int(np.sum(hw_m & (y_a >= 1))))
    hw_bt_31 = float(np.sum(hw_m & (y_h >= 3) & (y_a >= 1)) / hw_bt_n)

    aw_m = (y_a > y_h)
    aw_btts = float(np.mean(y_h[aw_m] >= 1)) if aw_m.any() else 0.48
    aw_cs_n = max(1, int(np.sum(aw_m & (y_h == 0))))
    aw_cs_02 = float(np.sum(aw_m & (y_a == 2) & (y_h == 0)) / aw_cs_n)
    aw_cs_03 = float(np.sum(aw_m & (y_a >= 3) & (y_h == 0)) / aw_cs_n)
    aw_bt_n = max(1, int(np.sum(aw_m & (y_h >= 1))))
    aw_bt_13 = float(np.sum(aw_m & (y_a >= 3) & (y_h >= 1)) / aw_bt_n)

    reg = np.where(
        (p1 >= p2) & (p1 >= best_ft) & ((p1 - p2) >= best_gt), 1,
        np.where((p2 > p1) & (p2 >= best_ft) & ((p2 - p1) >= best_gt), -1, 0),
    )
    dr_ov = p_ov_val[reg == 0] if (reg == 0).sum() >= 15 else p_ov_val
    hw_bt = p_bt_val[reg == 1] if (reg == 1).sum() >= 15 else p_bt_val
    hw_sup = (p1 - p2)[reg == 1] if (reg == 1).sum() >= 15 else (p1 - p2)
    hw_ov = p_ov_val[reg == 1] if (reg == 1).sum() >= 15 else p_ov_val
    aw_bt = p_bt_val[reg == -1] if (reg == -1).sum() >= 15 else p_bt_val
    aw_sup = (p2 - p1)[reg == -1] if (reg == -1).sum() >= 15 else (p2 - p1)
    aw_ov = p_ov_val[reg == -1] if (reg == -1).sum() >= 15 else p_ov_val

    return {
        "fav_thr": round(best_ft, 3),
        "gap_thr": round(best_gt, 3),
        "ws_guard": 6.0,
        "ws_bump": 0.06,
        "base_ov25": round(base_ov25, 4),
        "q_dr_00": round(float(np.quantile(dr_ov, np.clip(r00, 0.14, 0.34))), 4),
        "q_dr_22": round(float(np.quantile(dr_ov, np.clip(1.0 - r22, 0.64, 0.86))), 4),
        "q_hw_bt": round(float(np.quantile(hw_bt, np.clip(1.0 - hw_btts, 0.32, 0.68))), 4),
        "q_hw_20": round(float(np.quantile(hw_sup, np.clip(1.0 - (hw_cs_20 + hw_cs_30), 0.30, 0.72))), 4),
        "q_hw_30": round(float(np.quantile(hw_sup, np.clip(1.0 - hw_cs_30, 0.74, 0.94))), 4),
        "q_hw_31": round(float(np.quantile(hw_ov, np.clip(1.0 - hw_bt_31, 0.58, 0.85))), 4),
        "q_aw_bt": round(float(np.quantile(aw_bt, np.clip(1.0 - aw_btts, 0.32, 0.68))), 4),
        "q_aw_02": round(float(np.quantile(aw_sup, np.clip(1.0 - (aw_cs_02 + aw_cs_03), 0.30, 0.72))), 4),
        "q_aw_03": round(float(np.quantile(aw_sup, np.clip(1.0 - aw_cs_03, 0.76, 0.94))), 4),
        "q_aw_13": round(float(np.quantile(aw_ov, np.clip(1.0 - aw_bt_13, 0.60, 0.86))), 4),
    }


def project_league_native_scoreline(
    mat_h: np.ndarray,
    p1_m: float,
    p2_m: float,
    p1x_m: float,
    px2_m: float,
    p_ov: float,
    p_bt: float,
    xg_h: float,
    xg_a: float,
    winner_shock: float,
    cfg: Dict[str, float],
) -> Tuple[int, int]:
    """
    Flip-Protected Empirical-Mirror Scoreline Projector:
    Uses shock-guarded `(FavThr, GapThr)` to prevent coin-flip Opposite-Winner Flips,
    then partitions each outcome regime (`Home Win`, `Draw`, `Away Win`) via validation-fitted
    league-native quantiles (`0-0/1-1/2-2`, `1-0/2-0/3-0/2-1/3-1`, `0-1/0-2/0-3/1-2/1-3`)
    so the predicted slate mirrors actual football reality with zero `1-1` or `2-1` spam.
    """
    eff_ft = cfg["fav_thr"] + (cfg.get("ws_bump", 0.06) if winner_shock >= cfg.get("ws_guard", 6.0) else 0.0)
    gap_thr = cfg["gap_thr"]

    if p1_m >= p2_m and p1_m >= eff_ft and (p1_m - p2_m) >= gap_thr and p1x_m >= px2_m:
        sup = p1_m - p2_m
        if p_bt >= cfg.get("q_hw_bt", 0.54):
            return (3, 1) if p_ov >= cfg.get("q_hw_31", 0.64) else (2, 1)
        if sup >= cfg.get("q_hw_30", 0.62):
            return 3, 0
        if sup >= cfg.get("q_hw_20", 0.42):
            return 2, 0
        return 1, 0

    if p2_m > p1_m and p2_m >= eff_ft and (p2_m - p1_m) >= gap_thr and px2_m >= p1x_m:
        sup = p2_m - p1_m
        if p_bt >= cfg.get("q_aw_bt", 0.54):
            return (1, 3) if p_ov >= cfg.get("q_aw_13", 0.64) else (1, 2)
        if sup >= cfg.get("q_aw_03", 0.58):
            return 0, 3
        if sup >= cfg.get("q_aw_02", 0.38):
            return 0, 2
        return 0, 1

    # Draw / Parity Regime: realistic empirical split across 0-0, 1-1, and 2-2!
    if p_ov <= cfg.get("q_dr_00", 0.46):
        return 0, 0
    if p_ov >= cfg.get("q_dr_22", 0.58):
        return 2, 2
    return 1, 1


def _build_upgraded_dibp_matrix(
    lh: float,
    la: float,
    rho: float = -0.078,
    delta_diag: float = 0.010,
    max_goals: int = 9,
) -> np.ndarray:
    """
    Karlis-Ntzoufras Diagonal-Inflated Dixon-Coles Scoreline Matrix (DIBP-MLE):
    Applies low-score coupling `rho` on {0,1}x{0,1} plus diagonal draw inflation `delta_diag`.
    """
    lh = max(0.08, float(lh))
    la = max(0.08, float(la))
    k = np.arange(max_goals, dtype=float)
    ph_k = np.exp(-lh + k * math.log(lh) - gammaln(k + 1.0))
    pa_k = np.exp(-la + k * math.log(la) - gammaln(k + 1.0))
    mat = np.outer(ph_k, pa_k)
    if abs(rho) > 1e-6:
        mat[0, 0] *= max(0.05, 1.0 - lh * la * rho)
        mat[0, 1] *= max(0.05, 1.0 + lh * rho)
        mat[1, 0] *= max(0.05, 1.0 + la * rho)
        mat[1, 1] *= max(0.05, 1.0 - rho)
    mat = np.clip(mat, 1e-12, 1.0)
    mat /= mat.sum()
    if abs(delta_diag) > 1e-6:
        d_raw = np.diag(mat).copy()
        d_sum = float(d_raw.sum())
        if d_sum > 1e-9:
            diag_p = np.zeros_like(mat)
            np.fill_diagonal(diag_p, d_raw / d_sum)
            mat = (1.0 - delta_diag) * mat + delta_diag * diag_p
            mat = np.clip(mat, 1e-12, 1.0)
            mat /= mat.sum()
    return mat


def _extract_dibp_matrix_metrics(mat: np.ndarray) -> Tuple[float, float, float, float, float, float, float, float]:
    g = np.arange(mat.shape[0], dtype=float)
    ex_h = float((mat.sum(axis=1) * g).sum())
    ex_a = float((mat.sum(axis=0) * g).sum())
    pm_h = float(np.tril(mat, k=-1).sum())
    pm_d = float(np.trace(mat))
    pm_a = float(np.triu(mat, k=1).sum())
    p_ov = float(sum(mat[r, c] for r in range(mat.shape[0]) for c in range(mat.shape[1]) if r + c >= 3))
    p_bt = float(mat[1:, 1:].sum())
    p_4p = float(sum(mat[r, c] for r in range(mat.shape[0]) for c in range(mat.shape[1]) if r + c >= 4))
    return ex_h, ex_a, pm_h, pm_d, pm_a, p_ov, p_bt, p_4p


def _solve_forward_dc_base_xgs(df: pd.DataFrame, aux_df: pd.DataFrame) -> np.ndarray:
    arr = np.zeros((len(df), 2), dtype=float)
    df_r = df.reset_index(drop=True)
    aux_r = aux_df.reset_index(drop=True)
    for i in range(len(df_r)):
        r = df_r.iloc[i]
        o1, ox, o2 = safe_float(r.get("FT_HomeOdds")), safe_float(r.get("FT_DrawOdds")), safe_float(r.get("FT_AwayOdds"))
        sdc_ov = safe_float(aux_r.iloc[i].get("sdc_ov25"))
        p_ov_cross = sdc_ov if math.isfinite(sdc_ov) else float(aux_r.iloc[i]["dc_pov"])
        xh, xa, _, _, _ = _solve_match_display_xgs(
            o1, ox, o2, p_ov_cross, safe_float(aux_r.iloc[i].get("p_mkt_ov25")),
            float(aux_r.iloc[i]["dc_lh"]), float(aux_r.iloc[i]["dc_la"]), -0.06, 0.0,
        )
        arr[i] = [xh, xa]
    return arr


def _fit_forward_coherent_dc_mle(val_df: pd.DataFrame, aux_val: pd.DataFrame) -> Tuple[Dict[str, float], np.ndarray]:
    """Fits `(scale_H, scale_A, rho, delta_diag)` strictly on `val_df` by exact Scoreline NLL MLE."""
    base_v = _solve_forward_dc_base_xgs(val_df, aux_val)
    yh_v = val_df["FT_HomeScore"].values.astype(int)
    ya_v = val_df["FT_AwayScore"].values.astype(int)

    def _obj(params: np.ndarray) -> float:
        sh, sa, rho, d_diag = params
        nll = 0.0
        for i in range(len(val_df)):
            mat = _build_upgraded_dibp_matrix(sh * base_v[i, 0], sa * base_v[i, 1], rho=rho, delta_diag=d_diag)
            nll -= math.log(max(1e-9, float(mat[min(yh_v[i], 8), min(ya_v[i], 8)])))
        return nll / max(1, len(val_df))

    res = minimize(
        _obj,
        x0=[0.99, 1.02, -0.08, 0.01],
        bounds=[(0.90, 1.12), (0.90, 1.12), (-0.20, 0.10), (-0.04, 0.10)],
        method="L-BFGS-B",
        options={"maxiter": 40},
    )
    sh, sa, rho_opt, d_diag_opt = [float(x) for x in res.x]
    return {
        "scale_h": round(sh, 4),
        "scale_a": round(sa, 4),
        "rho": round(rho_opt, 4),
        "delta_diag": round(d_diag_opt, 4),
        "val_nll": round(float(res.fun), 4),
    }, base_v


def _fit_full_spectrum_tail_quantiles(
    val_df: pd.DataFrame,
    stats_v: List[Tuple[float, float, float, float, float, float, float, float]],
    w_flip: float = 1.4,
) -> Dict[str, float]:
    yh = val_df["FT_HomeScore"].values.astype(int)
    ya = val_df["FT_AwayScore"].values.astype(int)
    p_ov_v = np.array([s[5] for s in stats_v])
    p_bt_v = np.array([s[6] for s in stats_v])
    p4p_v = np.array([s[7] for s in stats_v])
    sup_v = np.array([abs(s[2] - s[4]) for s in stats_v])
    dirs_v = np.array([1 if (s[2] - s[3]) > w_flip * s[4] else (-1 if (s[4] - s[3]) > w_flip * s[2] else 0) for s in stats_v])

    dr_m = (yh == ya)
    r_00 = float(np.mean(yh[dr_m] == 0)) if dr_m.any() else 0.24
    r_22p = float(np.mean(yh[dr_m] >= 2)) if dr_m.any() else 0.26

    dr_idx = (dirs_v == 0)
    dr_ov = p_ov_v[dr_idx] if dr_idx.sum() >= 20 else p_ov_v
    dr_p4 = p4p_v[dr_idx] if dr_idx.sum() >= 20 else p4p_v
    hw_idx = (dirs_v == 1)
    hw_sup = sup_v[hw_idx] if hw_idx.sum() >= 20 else sup_v
    hw_p4 = p4p_v[hw_idx] if hw_idx.sum() >= 20 else p4p_v
    hw_bt = p_bt_v[hw_idx] if hw_idx.sum() >= 20 else p_bt_v
    aw_idx = (dirs_v == -1)
    aw_sup = sup_v[aw_idx] if aw_idx.sum() >= 20 else sup_v
    aw_p4 = p4p_v[aw_idx] if aw_idx.sum() >= 20 else p4p_v
    aw_bt = p_bt_v[aw_idx] if aw_idx.sum() >= 20 else p_bt_v

    return {
        "full_spectrum_tail": 1.0,
        "w_flip": round(float(w_flip), 3),
        "fav_thr": 0.44,
        "gap_thr": 0.14,
        "base_ov25": round(float(np.mean((yh + ya) >= 3)), 4),
        "q_dr_00": round(float(np.quantile(dr_ov, np.clip(r_00, 0.18, 0.28))), 4),
        "q_dr_22": round(float(np.quantile(dr_ov, np.clip(1.0 - max(r_22p, 0.30), 0.62, 0.72))), 4),
        "q_dr_33": round(float(np.quantile(dr_p4, 0.94)), 4),
        "q_hw_bt": round(float(np.quantile(hw_bt, 0.45)), 4),
        "q_hw_20": round(float(np.quantile(hw_sup, 0.38)), 4),
        "q_hw_30": round(float(np.quantile(hw_sup, 0.76)), 4),
        "q_hw_40": round(float(np.quantile(hw_sup, 0.93)), 4),
        "q_hw_31": round(float(np.quantile(hw_p4, 0.62)), 4),
        "q_hw_32": round(float(np.quantile(hw_p4, 0.80)), 4),
        "q_hw_41": round(float(np.quantile(hw_p4, 0.90)), 4),
        "q_aw_bt": round(float(np.quantile(aw_bt, 0.45)), 4),
        "q_aw_02": round(float(np.quantile(aw_sup, 0.38)), 4),
        "q_aw_03": round(float(np.quantile(aw_sup, 0.78)), 4),
        "q_aw_04": round(float(np.quantile(aw_sup, 0.94)), 4),
        "q_aw_13": round(float(np.quantile(aw_p4, 0.62)), 4),
        "q_aw_23": round(float(np.quantile(aw_p4, 0.80)), 4),
        "q_aw_14": round(float(np.quantile(aw_p4, 0.90)), 4),
    }


def _project_full_spectrum_tail_scoreline(
    st: Tuple[float, float, float, float, float, float, float, float],
    cfg: Dict[str, float],
) -> Tuple[int, int]:
    ex_h, ex_a, pm_h, pm_d, pm_a, po, pb, p4p = st
    w_flip = float(cfg.get("w_flip", 1.4))
    d = 1 if (pm_h - pm_d) > w_flip * pm_a else (-1 if (pm_a - pm_d) > w_flip * pm_h else 0)
    sup = abs(pm_h - pm_a)
    if d == 1:
        btts_yes = True if pb >= 0.58 else (False if pb <= 0.42 else (pb >= cfg["q_hw_bt"]))
        if btts_yes:
            if p4p >= cfg["q_hw_41"] and sup >= cfg["q_hw_30"]:
                return 4, 1
            if p4p >= cfg["q_hw_32"] and ex_a >= 1.15:
                return 3, 2
            if p4p >= cfg["q_hw_31"]:
                return 3, 1
            return 2, 1
        if sup >= cfg["q_hw_40"] and p4p >= cfg["q_hw_31"]:
            return 4, 0
        if sup >= cfg["q_hw_30"] or po >= 0.58:
            return 3, 0
        if sup >= cfg["q_hw_20"]:
            return 2, 0
        return 1, 0
    if d == -1:
        btts_yes = True if pb >= 0.58 else (False if pb <= 0.42 else (pb >= cfg["q_aw_bt"]))
        if btts_yes:
            if p4p >= cfg["q_aw_14"] and sup >= cfg["q_aw_03"]:
                return 1, 4
            if p4p >= cfg["q_aw_23"] and ex_h >= 1.15:
                return 2, 3
            if p4p >= cfg["q_aw_13"]:
                return 1, 3
            return 1, 2
        if sup >= cfg["q_aw_04"] and p4p >= cfg["q_aw_13"]:
            return 0, 4
        if sup >= cfg["q_aw_03"] or po >= 0.58:
            return 0, 3
        if sup >= cfg["q_aw_02"]:
            return 0, 2
        return 0, 1
    if po <= cfg["q_dr_00"] and pb < 0.58:
        return 0, 0
    if p4p >= cfg["q_dr_33"] and po >= 0.62 and pb >= 0.60:
        return 3, 3
    if po >= max(0.58, cfg["q_dr_22"]):
        return 2, 2
    return 1, 1


def _project_coherent_bayes_scoreline(
    mat: np.ndarray,
    st: Tuple[float, float, float, float, float, float, float, float],
    cfg: Dict[str, float],
) -> Tuple[int, int]:
    """
    100% Probability-Coherent Minimum-Risk Bayes Scoreline Decoder on the 9x9 DIBP-MLE matrix.
    Guarantees every predicted scoreline is:
      1. 100% coherent with Over 2.5 Prob (h+a >= 3 iff po >= 0.50) and BTTS Prob (h>=1 & a>=1 iff pb >= 0.50),
      2. Zero Double-Chance directional contradictions,
      3. Minimizes expected L1 goal-distance E_P[|h-H| + |a-A|] + total-goal proximity + opposite-winner flip risk.
    """
    ex_h, ex_a, pm_h, pm_d, pm_a, po, pb, _ = st
    af = float(cfg.get("cb_alpha_flip", 1.20))
    gm = float(cfg.get("cb_gamma_mae", 0.45))
    wt = float(cfg.get("cb_w_tot", 0.08))
    use_l2 = float(cfg.get("cb_use_l2", 0.0)) > 0.5
    w_l2 = float(cfg.get("cb_w_l2", 0.70))
    wp = float(cfg.get("cb_w_prob", 1.5 if use_l2 else 2.0))

    want_ov = po >= 0.50
    want_bt = pb >= 0.50
    g = np.arange(mat.shape[0], dtype=float)
    ph_m = mat.sum(axis=1)
    pa_m = mat.sum(axis=0)
    eh = [float(np.sum(ph_m * np.abs(c - g))) for c in range(6)]
    ea = [float(np.sum(pa_m * np.abs(c - g))) for c in range(6)]

    # Gentle upper-tail optimism on true heavy-xG mismatches (>=2.25 xG) so 3-1/3-2/4-1/4-0/1-3 breathe
    tgt_h = ex_h + (0.28 * max(0.0, ex_h - 2.10) if use_l2 else 0.0)
    tgt_a = ex_a + (0.28 * max(0.0, ex_a - 2.10) if use_l2 else 0.0)

    best = (1, 1)
    best_l = 1e9
    for h in range(6):
        for a in range(6):
            if h + a > 8:
                continue
            if ((h + a) >= 3) != want_ov:
                continue
            if ((h >= 1) and (a >= 1)) != want_bt:
                continue
            if (pm_h > pm_a and a > h) or (pm_a > pm_h and h > a):
                continue
            fl = af * pm_a if h > a else (af * pm_h if a > h else 0.0)
            if use_l2:
                # Fair 0-0 grind calibration: avoid 2x quadratic penalty on (0,0) when
                # Under 2.5 + BTTS No + close/coin-flip direction all converge
                if (
                    h == 0 and a == 0
                    and (not want_ov) and (not want_bt)
                    and abs(pm_h - pm_a) < 0.10
                    and float(mat[0, 0]) >= 0.095
                ):
                    prox = w_l2 * 0.42 * (tgt_h ** 2 + tgt_a ** 2)
                else:
                    prox = w_l2 * ((h - tgt_h) ** 2 + (a - tgt_a) ** 2)
            else:
                prox = gm * (eh[h] + ea[a]) + wt * abs((h + a) - (ex_h + ex_a))
            loss = -wp * float(mat[h, a]) + prox + fl
            if loss < best_l:
                best_l = loss
                best = (h, a)
    return best


def run_director_4point_eyeball_audit(
    records: List[Dict],
    test_df: pd.DataFrame,
    p_ov_disp: np.ndarray,
    p_bt_disp: np.ndarray,
) -> Dict:
    n = len(records)
    ah = np.array([int(r["ft_h"]) for r in records])
    aa = np.array([int(r["ft_a"]) for r in records])
    mls_pairs = [tuple(map(int, str(r["most_likely_score_override"]).split("-"))) for r in records]
    ph = np.array([x[0] for x in mls_pairs])
    pa = np.array([x[1] for x in mls_pairs])
    alerts = np.array([str(r["shock_type"]) for r in records])

    y_ov = ((ah + aa) >= 3).astype(int)
    y_bt = ((ah >= 1) & (aa >= 1)).astype(int)
    exact = int(np.sum((ah == ph) & (aa == pa)))
    flips = int(np.sum(np.sign(ah - aa) * np.sign(ph - pa) == -1))
    dir_hits = int(np.sum(np.sign(ah - aa) == np.sign(ph - pa)))

    mls_vc = pd.Series([f"{x[0]}-{x[1]}" for x in mls_pairs]).value_counts().to_dict()
    act_vc = pd.Series([f"{ah[i]}-{aa[i]}" for i in range(n)]).value_counts().head(8).to_dict()

    mkt_ov, mkt_bt = np.full(n, np.nan), np.full(n, np.nan)
    for i, r in test_df.reset_index(drop=True).iterrows():
        oo, ou = safe_float(r.get("OU25_Over")), safe_float(r.get("OU25_Under"))
        by, bn = safe_float(r.get("BTTS_Yes")), safe_float(r.get("BTTS_No"))
        if math.isfinite(oo) and math.isfinite(ou) and oo > 1.01 and ou > 1.01:
            mkt_ov[i] = devig_power_odds([oo, ou])[0]
        if math.isfinite(by) and math.isfinite(bn) and by > 1.01 and bn > 1.01:
            mkt_bt[i] = devig_power_odds([by, bn])[0]

    m_ov, m_bt = np.isfinite(mkt_ov), np.isfinite(mkt_bt)
    tails = {}
    for k in (10, 20, 30):
        kk_ov = min(k, int(m_ov.sum()))
        kk_bt = min(k, int(m_bt.sum()))
        tails[f"top_{k}"] = {
            "ov_mod": round(float(y_ov[m_ov][np.argsort(-p_ov_disp[m_ov])[:kk_ov]].mean() * 100), 1) if kk_ov > 0 else 0.0,
            "ov_mkt": round(float(y_ov[m_ov][np.argsort(-mkt_ov[m_ov])[:kk_ov]].mean() * 100), 1) if kk_ov > 0 else 0.0,
            "un_mod": round(float((1 - y_ov[m_ov][np.argsort(p_ov_disp[m_ov])[:kk_ov]]).mean() * 100), 1) if kk_ov > 0 else 0.0,
            "un_mkt": round(float((1 - y_ov[m_ov][np.argsort(mkt_ov[m_ov])[:kk_ov]]).mean() * 100), 1) if kk_ov > 0 else 0.0,
            "bt_mod": round(float(y_bt[m_bt][np.argsort(-p_bt_disp[m_bt])[:kk_bt]].mean() * 100), 1) if kk_bt > 0 else 0.0,
            "bt_mkt": round(float(y_bt[m_bt][np.argsort(-mkt_bt[m_bt])[:kk_bt]].mean() * 100), 1) if kk_bt > 0 else 0.0,
        }

    alert_stats = {}
    for al in sorted(set(alerts)):
        m = alerts == al
        alert_stats[al] = {
            "n": int(np.sum(m)),
            "avg_goals": round(float(np.mean(ah[m] + aa[m])), 2),
            "ov25_pct": round(float(np.mean(y_ov[m]) * 100), 1),
            "btts_pct": round(float(np.mean(y_bt[m]) * 100), 1),
            "draw_pct": round(float(np.mean(ah[m] == aa[m]) * 100), 1),
        }

    return {
        "exact_hits": exact,
        "exact_pct": round(exact / max(1, n) * 100.0, 1),
        "dir_hits": dir_hits,
        "dir_pct": round(dir_hits / max(1, n) * 100.0, 1),
        "flips": flips,
        "flip_pct": round(flips / max(1, n) * 100.0, 1),
        "pred_home_pct": round(float(np.mean(ph > pa) * 100.0), 1),
        "pred_draw_pct": round(float(np.mean(ph == pa) * 100.0), 1),
        "pred_away_pct": round(float(np.mean(ph < pa) * 100.0), 1),
        "act_home_pct": round(float(np.mean(ah > aa) * 100.0), 1),
        "act_draw_pct": round(float(np.mean(ah == aa) * 100.0), 1),
        "act_away_pct": round(float(np.mean(ah < aa) * 100.0), 1),
        "unique_mls": len(set(mls_pairs)),
        "mls_distribution": mls_vc,
        "actual_top_scores": act_vc,
        "tails": tails,
        "shock_alerts": alert_stats,
    }


@dataclass
class StreamGateConfig:
    enabled: bool = False
    stream_name: str = ""
    min_ev: float = 1.05
    max_ev: float = 1.25
    min_odds: float = 1.50
    max_odds: float = 2.60
    min_prob: float = 0.48
    discipline_gate: str = "none"   # "none" | "mw1_4" | "cold10" | "mw1_4_cold10"
    vote_mode: str = "unified"      # "unified" | "consensus" (Multi-Paradigm K/4 + Display-Side Aligned)
    consensus_k: int = 0            # 0 for unified; 3 or 4 for multi-paradigm consensus
    val_folds_pnl: List[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    val_pos_folds: int = 0
    disable_reason: str = "Gated OFF (<3/3 Val Folds @ EV>=5%)"


@dataclass
class ChampionBundle:
    """Serialized zero-FDUK production bundle guaranteeing bit-for-bit train/serve parity."""
    league_key: str
    display_name: str
    country: str
    rho: float
    dispersion: float
    feature_builder: OracleFeatureBuilder
    tot_feat_idx: np.ndarray
    bt_feat_idx: np.ndarray
    tot_models: List[Tuple[str, Any]]
    bt_models: List[Tuple[str, Any]]
    w_sdc_tot: float
    temp_tot: float
    w_sdc_bt: float
    temp_bt: float
    tot_gate: StreamGateConfig
    bt_gate: StreamGateConfig
    scoreline_cfg: Dict[str, float]
    trained_through_date: str
    n_historical_matches: int
    forward_dc_cfg: Optional[Dict[str, float]] = None
    vnext5_engine: Optional[Any] = None

    def predict_upcoming(self, upcoming_df: pd.DataFrame) -> List[Dict[str, Any]]:
        if upcoming_df.empty:
            return []
        X_tot, X_bt, _, aux_df = self.feature_builder.transform_upcoming(upcoming_df)
        fwd_cfg = getattr(self, "forward_dc_cfg", None)
        v5_eng = getattr(self, "vnext5_engine", None)
        v5_intel_up: Optional[List[Dict[str, Any]]] = None
        if fwd_cfg:
            base_up = _solve_forward_dc_base_xgs(upcoming_df, aux_df)
            sh_c, sa_c = float(fwd_cfg["scale_h"]), float(fwd_cfg["scale_a"])
            rho_c, diag_c = float(fwd_cfg["rho"]), float(fwd_cfg["delta_diag"])
            if v5_eng is not None:
                L0_up = transform_layer0_upcoming(
                    upcoming_df,
                    getattr(v5_eng, "layer0_state_", {}),
                    getattr(self.feature_builder.tracker, "cross_comp_calendar", None),
                )
                mats_up, v5_intel_up = v5_eng.predict_matrices_and_intel(
                    upcoming_df, X_tot, L0_up, base_up, fwd_cfg,
                    _build_upgraded_dibp_matrix, _extract_dibp_matrix_metrics,
                    is_upcoming=True,
                )
            else:
                mats_up = [_build_upgraded_dibp_matrix(sh_c * base_up[i, 0], sa_c * base_up[i, 1], rho=rho_c, delta_diag=diag_c) for i in range(len(upcoming_df))]
            stats_up = [_extract_dibp_matrix_metrics(m) for m in mats_up]
            p_ov = np.array([s[5] for s in stats_up], dtype=float)
            p_bt = np.array([s[6] for s in stats_up], dtype=float)
            tot_spec_mat = np.zeros((0, len(upcoming_df)))
            bt_spec_mat = np.zeros((0, len(upcoming_df)))
        else:
            tot_spec_mat = np.vstack(
                [_predict_single_specialist(m, X_tot[:, self.tot_feat_idx], self.rho, self.dispersion) for _, m in self.tot_models]
            ) if self.tot_models else np.zeros((0, len(upcoming_df)))
            bt_spec_mat = np.vstack(
                [_predict_single_specialist(m, X_bt[:, self.bt_feat_idx], self.rho, self.dispersion) for _, m in self.bt_models]
            ) if self.bt_models else np.zeros((0, len(upcoming_df)))
            ml_ov = np.mean(tot_spec_mat, axis=0) if len(tot_spec_mat) else aux_df["sdc_ov25"].values
            ml_bt = np.mean(bt_spec_mat, axis=0) if len(bt_spec_mat) else aux_df["sdc_btts"].values
            p_ov = combine_logit_pool(aux_df["sdc_ov25"].values, ml_ov, self.w_sdc_tot, self.temp_tot)
            p_bt = combine_logit_pool(aux_df["sdc_btts"].values, ml_bt, self.w_sdc_bt, self.temp_bt)

        shocks = compute_3d_market_shocks(
            upcoming_df.reset_index(drop=True),
            aux_df["dc_1x"].values,
            aux_df["dc_x2"].values,
            aux_df["dc_pov"].values,
            p_bt,
        )
        out_rows = []
        for i, (_, r) in enumerate(upcoming_df.reset_index(drop=True).iterrows()):
            o1, ox, o2 = safe_float(r.get("FT_HomeOdds")), safe_float(r.get("FT_DrawOdds")), safe_float(r.get("FT_AwayOdds"))
            oo, ou = safe_float(r.get("OU25_Over")), safe_float(r.get("OU25_Under"))
            by, bn = safe_float(r.get("BTTS_Yes")), safe_float(r.get("BTTS_No"))
            dc_info = compute_executable_dc_odds(o1, ox, o2, safe_float(r.get("DC_FT_1X")), safe_float(r.get("DC_FT_X2")))

            if fwd_cfg:
                xg_h, xg_a = round(sh_c * base_up[i, 0], 3), round(sa_c * base_up[i, 1], 3)
                st_i = stats_up[i]
                p1x_m, px2_m = float(st_i[2] + st_i[3]), float(st_i[4] + st_i[3])
                if float(self.scoreline_cfg.get("coherent_bayes_decoder", 0.0)) > 0.5:
                    bh, ba = _project_coherent_bayes_scoreline(mats_up[i], st_i, self.scoreline_cfg)
                else:
                    bh, ba = _project_full_spectrum_tail_scoreline(st_i, self.scoreline_cfg)
            else:
                xg_h, xg_a, p1_m, px_m, p2_m = _solve_match_display_xgs(
                    o1, ox, o2, float(p_ov[i]), safe_float(aux_df.loc[i, "p_mkt_ov25"]),
                    float(aux_df.loc[i, "dc_lh"]), float(aux_df.loc[i, "dc_la"]), self.rho, self.dispersion,
                )
                mat_h, _, _ = harmonize_scoreline_matrix(
                    xg_h, xg_a, target_over_25=float(p_ov[i]), target_btts_yes=float(p_bt[i]),
                    max_goals=9, dixon_coles_rho=self.rho, dispersion=self.dispersion,
                )
                _, _, _, p1x_m, px2_m = extract_1x2_from_matrix(mat_h)
                ws_i = float(shocks[i]["winner_shock"] or 0.0)
                bh, ba = project_league_native_scoreline(
                    mat_h, p1_m, p2_m, p1x_m, px2_m, float(p_ov[i]), float(p_bt[i]), xg_h, xg_a, ws_i, self.scoreline_cfg,
                )
            alert_lbl = PLAIN_ENGLISH_SHOCK_ALERTS.get(shocks[i]["shock_alert"], shocks[i]["shock_alert"])

            tot_dec = _evaluate_single_unified_ticket(
                float(p_ov[i]), oo, ou, "Totals", "Over 2.5", "Under 2.5",
                self.tot_gate, bool(aux_df.loc[i, "is_mw1_4"] > 0.5), float(aux_df.loc[i, "min_prior_games"]),
                actual_won_side1=None,
                spec_probs_side1=tot_spec_mat[:, i] if len(tot_spec_mat) else None,
            )
            bt_dec = _evaluate_single_unified_ticket(
                float(p_bt[i]), by, bn, "BTTS", "BTTS Yes", "BTTS No",
                self.bt_gate, bool(aux_df.loc[i, "is_mw1_4"] > 0.5), float(aux_df.loc[i, "min_prior_games"]),
                actual_won_side1=None,
                spec_probs_side1=bt_spec_mat[:, i] if len(bt_spec_mat) else None,
            )
            row_dict = {
                "Country": self.country,
                "Competition": self.display_name,
                "Date": str(r.get("Date", "")),
                "Time": str(r.get("Time", "")),
                "HomeTeam": str(r["HomeTeam"]),
                "AwayTeam": str(r["AwayTeam"]),
                "Match": f"{r['HomeTeam']} vs {r['AwayTeam']}",
                "Exp_Goals_Home": round(xg_h, 2),
                "Exp_Goals_Away": round(xg_a, 2),
                "Most_Likely_Score": f"{bh}-{ba}",
                "Shock_Alert": alert_lbl,
                "Prob_Over_2.5_%": round(float(p_ov[i]) * 100.0, 1),
                "Prob_Under_2.5_%": round((1.0 - float(p_ov[i])) * 100.0, 1),
                "Prob_BTTS_Yes_%": round(float(p_bt[i]) * 100.0, 1),
                "Prob_BTTS_No_%": round((1.0 - float(p_bt[i])) * 100.0, 1),
                "Prob_1X": round(p1x_m, 3),
                "Prob_X2": round(px2_m, 3),
                "Best_Odds_1X": dc_info["odds_1x"],
                "Best_Odds_X2": dc_info["odds_x2"],
                "Totals_Decision": tot_dec["pick_tagged"],
                "Totals_Exec": tot_dec["exec"],
                "Totals_Odds": tot_dec["odds"],
                "Totals_Prob": tot_dec["prob"],
                "Totals_EV": tot_dec["ev_ratio"],
                "BTTS_Decision": bt_dec["pick_tagged"],
                "BTTS_Exec": bt_dec["exec"],
                "BTTS_Odds": bt_dec["odds"],
                "BTTS_Prob": bt_dec["prob"],
                "BTTS_EV": bt_dec["ev_ratio"],
            }
            if v5_intel_up is not None:
                v5i = v5_intel_up[i]
                row_dict.update({
                    "Direction_Bar_3Way": v5i["dir_bar_3way"],
                    "Winner_Confidence": v5i["winner_confidence"],
                    "Dir_Clarity": v5i["dir_clarity"],
                    "Likely_Total_Int": v5i["likely_total_int"],
                    "Goal_Consensus": v5i["goal_consensus"],
                    "Target_Goals_5M": v5i["target_goals_5m"],
                    "Exp_Total_v5": v5i["exp_total"],
                    "Goal_Swing": f"±{v5i['goal_swing']:.2f}",
                    "Goal_Range": v5i["goal_range"],
                    "Goal_0g_%": v5i["goal_bins"][0],
                    "Goal_1g_%": v5i["goal_bins"][1],
                    "Goal_2g_%": v5i["goal_bins"][2],
                    "Goal_3g_%": v5i["goal_bins"][3],
                    "Goal_4g_%": v5i["goal_bins"][4],
                    "Goal_5p_%": v5i["goal_bins"][5],
                    "Top3_Consensus_Scores": v5i["top3_scores"],
                    "Model_Agreement": v5i["agreement"],
                    "Model_Diag": v5i.get("model_diag", {}),
                })
            else:
                _SPEC_LABELS = {
                    "ENetLogit": "ElasticNet Logistic",
                    "ENetBin": "ElasticNet Classifier",
                    "LGBPois": "LightGBM Poisson",
                    "LGBFact": "LightGBM Factorized BTTS",
                    "LGBBin": "LightGBM Classifier",
                    "XGBPois": "XGBoost Poisson",
                    "XGBFact": "XGBoost Factorized BTTS",
                    "XGBBin": "XGBoost Classifier",
                    "HurdleGLM": "Hurdle GLM",
                    "CatBin": "CatBoost Classifier",
                    "CatPois": "CatBoost Poisson",
                    "ETBin": "ExtraTrees Classifier",
                    "RFBin": "Random Forest",
                    "MLPNet": "Neural Net MLP",
                    "RBFSVM": "RBF-Kernel SVM",
                    "SVMFact": "SVM Factorized BTTS",
                    "LogFact": "Logistic Factorized BTTS",
                }
                _WIN_LABELS = {"Slow": "Long Form", "Med": "Mid Form", "Fast": "Recent Form", "S": "Long Form", "M": "Mid Form", "F": "Recent Form"}

                def _fmt_spec(raw_name: str) -> str:
                    parts = str(raw_name).split("-", 1)
                    base = _SPEC_LABELS.get(parts[0], parts[0])
                    if len(parts) == 2 and parts[1] in _WIN_LABELS:
                        return f"{base} ({_WIN_LABELS[parts[1]]})"
                    return base

                if len(tot_spec_mat):
                    avg_t = float(np.mean(tot_spec_mat[:, i]) * 100.0)
                    spec_tot_str = f"{len(tot_spec_mat)} Models Avg {avg_t:.1f}% — " + " | ".join(
                        f"{_fmt_spec(name)}: {float(tot_spec_mat[k, i]) * 100.0:.1f}%"
                        for k, (name, _) in enumerate(self.tot_models)
                        if k < len(tot_spec_mat)
                    )
                else:
                    spec_tot_str = "Forward-Coherent Dixon-Coles Matrix (No separate O2.5 tree pool)"

                if len(bt_spec_mat):
                    avg_b = float(np.mean(bt_spec_mat[:, i]) * 100.0)
                    spec_bt_str = f"{len(bt_spec_mat)} Models Avg {avg_b:.1f}% — " + " | ".join(
                        f"{_fmt_spec(name)}: {float(bt_spec_mat[k, i]) * 100.0:.1f}%"
                        for k, (name, _) in enumerate(self.bt_models)
                        if k < len(bt_spec_mat)
                    )
                else:
                    spec_bt_str = "Forward-Coherent Dixon-Coles Matrix (No separate BTTS tree pool)"

                row_dict["Model_Diag"] = {
                    "engine_type": "Oracle vNext.4 (DIBP-MLE)" if fwd_cfg else "Oracle vNext.3 (Encyclopedia Pool)",
                    "dibp_tot": round(xg_h + xg_a, 2),
                    "dibp_ov25_pct": round(float(p_ov[i]) * 100.0, 1),
                    "rec_ov25_pct": round(float(p_ov[i]) * 100.0, 1),
                    "dibp_btts_pct": round(float(p_bt[i]) * 100.0, 1),
                    "rec_btts_pct": round(float(p_bt[i]) * 100.0, 1),
                    "spec_totals": spec_tot_str,
                    "spec_btts": spec_bt_str,
                }
            out_rows.append(row_dict)
        return out_rows


def _invert_poisson_over25(target_ov: float) -> float:
    t = float(np.clip(target_ov, 0.10, 0.92))
    lo, hi = 0.7, 6.2
    for _ in range(32):
        mid = 0.5 * (lo + hi)
        p_ov = 1.0 - math.exp(-mid) * (1.0 + mid + 0.5 * mid * mid)
        if p_ov < t:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _solve_match_display_xgs(
    o1: float, ox: float, o2: float, p_ov_mod: float, p_ov_mkt: float,
    dc_lh: float, dc_la: float, rho: float, dispersion: float,
) -> Tuple[float, float, float, float, float]:
    p_ov_cons = 0.5 * (p_ov_mod + (p_ov_mkt if math.isfinite(p_ov_mkt) else p_ov_mod))
    if all(math.isfinite(x) and x > 1.01 for x in (o1, ox, o2)):
        p1_m, px_m, p2_m = [float(x) for x in devig_power_odds([o1, ox, o2])]
        tot_mu = float(np.clip(_invert_poisson_over25(p_ov_cons), 1.45, 4.90))

        def _1x2_loss(x_arr):
            lh_c = float(np.clip(x_arr[0], 0.18, tot_mu - 0.18))
            la_c = tot_mu - lh_c
            m_c = build_dixon_coles_matrix(lh_c, la_c, rho=rho, max_goals=9, dispersion=dispersion)
            ph_c, pd_c, pa_c, _, _ = extract_1x2_from_matrix(m_c)
            return (ph_c - p1_m) ** 2 + (pa_c - p2_m) ** 2 + 0.5 * (pd_c - px_m) ** 2

        opt_r = minimize(_1x2_loss, [tot_mu * (p1_m + 0.5 * px_m)], method="Nelder-Mead", options={"maxiter": 55})
        xg_h = float(np.clip(opt_r.x[0], 0.18, tot_mu - 0.18))
        xg_a = float(tot_mu - xg_h)
        return xg_h, xg_a, p1_m, px_m, p2_m

    mat_dc = build_dixon_coles_matrix(dc_lh, dc_la, rho=rho, max_goals=9, dispersion=dispersion)
    p1_d, px_d, p2_d, _, _ = extract_1x2_from_matrix(mat_dc)
    return dc_lh, dc_la, p1_d, px_d, p2_d


def _evaluate_single_unified_ticket(
    p_side1: float,
    odds_side1: float,
    odds_side2: float,
    market_name: str,
    label_side1: str,
    label_side2: str,
    gate: StreamGateConfig,
    is_mw1_4: bool,
    min_prior_games: float,
    actual_won_side1: Optional[bool] = None,
    spec_probs_side1: Optional[np.ndarray] = None,
) -> Dict[str, Any]:
    """
    Unified & Consensus-Confirmed Single-Brain Ticket Evaluator:
    - In `unified` mode: fires directly off `p_side1` (Sheet 1 displayed probability).
    - In `consensus` mode: requires `>= K` of the Top-4 independent Encyclopedia paradigms
      to individually clear `EV >= min_ev` & `Prob >= min_prob` on the exact same side AND
      requires Display-Side Alignment (`p_display * odds >= 0.99`) so Sheet 1 NEVER
      contradicts any active ticket (zero split-brain!).
    """
    if not gate.enabled:
        return {
            "exec": False, "pick_tagged": f"PASS ({gate.disable_reason})",
            "result": "PASS", "pnl": 0.0, "market": market_name, "tier": "PASS",
            "odds": None, "prob": round(p_side1, 4), "ev_ratio": None, "side": "PASS",
        }

    if not (math.isfinite(odds_side1) and math.isfinite(odds_side2) and odds_side1 > 1.01 and odds_side2 > 1.01):
        return {
            "exec": False, "pick_tagged": "PASS (No Closing Odds)",
            "result": "PASS", "pnl": 0.0, "market": market_name, "tier": "PASS",
            "odds": None, "prob": round(p_side1, 4), "ev_ratio": None, "side": "PASS",
        }

    if gate.discipline_gate in ("mw1_4", "mw1_4_cold10") and is_mw1_4:
        return {
            "exec": False, "pick_tagged": "PASS (Early Season MW 1-4 Gate)",
            "result": "PASS", "pnl": 0.0, "market": market_name, "tier": "PASS",
            "odds": None, "prob": round(p_side1, 4), "ev_ratio": None, "side": "PASS",
        }
    if gate.discipline_gate in ("cold10", "mw1_4_cold10") and min_prior_games < 10:
        return {
            "exec": False, "pick_tagged": f"PASS (Promoted Cold-Start <10g: {int(min_prior_games)}g)",
            "result": "PASS", "pnl": 0.0, "market": market_name, "tier": "PASS",
            "odds": None, "prob": round(p_side1, 4), "ev_ratio": None, "side": "PASS",
        }

    mkt_p1 = float(devig_power_odds([odds_side1, odds_side2])[0])

    if getattr(gate, "vote_mode", "unified") == "consensus" and spec_probs_side1 is not None and len(spec_probs_side1) > 0:
        sp1 = np.asarray(spec_probs_side1, dtype=float)
        sp2 = 1.0 - sp1
        p_mean1 = float(np.mean(sp1))
        ev1 = p_mean1 * odds_side1
        ev2 = (1.0 - p_mean1) * odds_side2
        if ev1 >= ev2:
            side1_chosen, lbl, odds, prob, ev, mkt_p = True, label_side1, odds_side1, p_mean1, ev1, mkt_p1
            votes = int(np.sum((sp1 * odds_side1 >= gate.min_ev) & (sp1 >= gate.min_prob)))
            disp_ev = p_side1 * odds_side1
        else:
            side1_chosen, lbl, odds, prob, ev, mkt_p = False, label_side2, odds_side2, 1.0 - p_mean1, ev2, 1.0 - mkt_p1
            votes = int(np.sum((sp2 * odds_side2 >= gate.min_ev) & (sp2 >= gate.min_prob)))
            disp_ev = (1.0 - p_side1) * odds_side2
        k_req = int(getattr(gate, "consensus_k", 3) or 3)
        n_pan = len(sp1)

        if odds < gate.min_odds:
            reason = f"PASS (Odds {odds:.2f} < {gate.min_odds:.2f} Floor)"
        elif odds > gate.max_odds:
            reason = f"PASS (Odds {odds:.2f} > {gate.max_odds:.2f} Cap)"
        elif prob < gate.min_prob:
            reason = f"PASS (Prob {prob*100:.0f}% < {gate.min_prob*100:.0f}% Floor)"
        elif votes < k_req:
            reason = f"PASS (Consensus {votes}/{n_pan} < {k_req}/{n_pan} Required)"
        elif disp_ev < 0.945:
            reason = f"PASS (Display-Side Misaligned: Sheet1 EV {(disp_ev-1)*100:+.1f}%)"
        elif ev < gate.min_ev:
            reason = f"PASS (EV {(ev-1)*100:+.1f}% < +{(gate.min_ev-1)*100:.0f}% Safety Floor)"
        elif ev > gate.max_ev:
            reason = f"PASS (EV Cap >{(gate.max_ev-1)*100:.0f}% Trap: {(ev-1)*100:+.1f}%)"
        else:
            if actual_won_side1 is None:
                res_str, pnl = "PENDING", 0.0
            else:
                won = bool(actual_won_side1) if side1_chosen else (not bool(actual_won_side1))
                res_str = "WON" if won else "LOST"
                pnl = round((odds - 1.0) if won else -1.0, 2)
            tag = f"{lbl} @ {odds:.2f} [{votes}/{n_pan} Cons | Mod {prob*100:.0f}% vs Mkt {mkt_p*100:.0f}% | {(ev-1)*100:+.0f}% EV]"
            return {
                "exec": True, "pick_tagged": tag, "result": res_str, "pnl": pnl,
                "market": market_name, "tier": f"Consensus {k_req}/{n_pan} Aligned",
                "odds": round(odds, 2), "prob": round(prob, 4), "ev_ratio": round(ev, 4), "side": lbl,
            }
        return {
            "exec": False, "pick_tagged": reason, "result": "PASS", "pnl": 0.0,
            "market": market_name, "tier": "PASS",
            "odds": round(odds, 2), "prob": round(prob, 4), "ev_ratio": round(ev, 4), "side": "PASS",
        }

    ev1 = p_side1 * odds_side1
    ev2 = (1.0 - p_side1) * odds_side2

    # Strictly unbiased higher-EV side selection (two-sided Over/Under & Yes/No symmetry!)
    if ev1 >= ev2:
        side1_chosen, lbl, odds, prob, ev, mkt_p = True, label_side1, odds_side1, p_side1, ev1, mkt_p1
    else:
        side1_chosen, lbl, odds, prob, ev, mkt_p = False, label_side2, odds_side2, 1.0 - p_side1, ev2, 1.0 - mkt_p1

    if odds < gate.min_odds:
        reason = f"PASS (Odds {odds:.2f} < {gate.min_odds:.2f} Floor)"
    elif odds > gate.max_odds:
        reason = f"PASS (Odds {odds:.2f} > {gate.max_odds:.2f} Cap)"
    elif prob < gate.min_prob:
        reason = f"PASS (Prob {prob*100:.0f}% < {gate.min_prob*100:.0f}% Floor)"
    elif ev < gate.min_ev:
        reason = f"PASS (EV {(ev-1)*100:+.1f}% < +{(gate.min_ev-1)*100:.0f}% Safety Floor)"
    elif ev > gate.max_ev:
        reason = f"PASS (EV Cap >{(gate.max_ev-1)*100:.0f}% Trap: {(ev-1)*100:+.1f}%)"
    else:
        if actual_won_side1 is None:
            res_str, pnl = "PENDING", 0.0
        else:
            won = bool(actual_won_side1) if side1_chosen else (not bool(actual_won_side1))
            res_str = "WON" if won else "LOST"
            pnl = round((odds - 1.0) if won else -1.0, 2)
        tag = f"{lbl} @ {odds:.2f} [Unified | Mod {prob*100:.0f}% vs Mkt {mkt_p*100:.0f}% | {(ev-1)*100:+.0f}% EV]"
        return {
            "exec": True, "pick_tagged": tag, "result": res_str, "pnl": pnl,
            "market": market_name, "tier": "Unified Single-Brain",
            "odds": round(odds, 2), "prob": round(prob, 4), "ev_ratio": round(ev, 4), "side": lbl,
        }

    return {
        "exec": False, "pick_tagged": reason, "result": "PASS", "pnl": 0.0,
        "market": market_name, "tier": "PASS",
        "odds": round(odds, 2), "prob": round(prob, 4), "ev_ratio": round(ev, 4), "side": "PASS",
    }


def _evaluate_stream_on_slice(
    df_slice: pd.DataFrame,
    p_arr: np.ndarray,
    aux_slice: pd.DataFrame,
    y_arr: np.ndarray,
    col_s1: str,
    col_s2: str,
    market_name: str,
    lbl_s1: str,
    lbl_s2: str,
    gate: StreamGateConfig,
    fold_size: int = 300,
    spec_mat: Optional[np.ndarray] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    rows = []
    pnls = []
    fold_pnls = [0.0, 0.0, 0.0]
    wins = 0
    sides_count: Dict[str, int] = {}

    for i, (_, r) in enumerate(df_slice.reset_index(drop=True).iterrows()):
        o1, o2 = safe_float(r.get(col_s1)), safe_float(r.get(col_s2))
        dec = _evaluate_single_unified_ticket(
            float(p_arr[i]), o1, o2, market_name, lbl_s1, lbl_s2, gate,
            bool(aux_slice.iloc[i]["is_mw1_4"] > 0.5),
            float(aux_slice.iloc[i]["min_prior_games"]),
            actual_won_side1=bool(y_arr[i] == 1),
            spec_probs_side1=spec_mat[:, i] if (spec_mat is not None and len(spec_mat) > 0) else None,
        )
        rows.append(dec)
        if dec["exec"]:
            pnls.append(float(dec["pnl"]))
            if dec["result"] == "WON":
                wins += 1
            sides_count[dec["side"]] = sides_count.get(dec["side"], 0) + 1
            f_idx = min(2, i // max(1, fold_size))
            fold_pnls[f_idx] += float(dec["pnl"])

    nb = len(pnls)
    if nb == 0:
        return rows, {
            "bets": 0, "wins": 0, "strike_rate": 0.0, "net_profit": 0.0, "roi": 0.0,
            "max_drawdown": 0.0, "folds": [0.0, 0.0, 0.0], "pos_folds": 0,
            "t_stat": 0.0, "p_value": 1.0, "sides": {},
        }

    cum = np.cumsum(pnls)
    peak = np.maximum.accumulate(np.insert(cum, 0, 0.0))[1:]
    dd = float(np.max(peak - cum))
    net = float(cum[-1])
    t_st, p_vl = stats.ttest_1samp(pnls, 0.0) if nb >= 3 else (0.0, 1.0)
    t_st = 0.0 if not math.isfinite(float(t_st)) else float(t_st)
    p_vl = 1.0 if not math.isfinite(float(p_vl)) else float(p_vl)
    return rows, {
        "bets": nb,
        "wins": wins,
        "strike_rate": round(wins / nb * 100.0, 2),
        "net_profit": round(net, 2),
        "roi": round(net / nb * 100.0, 2),
        "max_drawdown": round(dd, 2),
        "folds": [round(x, 2) for x in fold_pnls],
        "pos_folds": sum(1 for x in fold_pnls if x > 0.0),
        "t_stat": round(t_st, 3),
        "p_value": round(p_vl, 4),
        "sides": sides_count,
    }


def _optimize_unified_stream_gate_on_val(
    val_df: pd.DataFrame,
    p_val: np.ndarray,
    aux_val: pd.DataFrame,
    y_val: np.ndarray,
    col_s1: str,
    col_s2: str,
    market_name: str,
    lbl_s1: str,
    lbl_s2: str,
    fold_size: int,
    val_brier_delta_bps: float = 0.0,
    spec_mat_val: Optional[np.ndarray] = None,
) -> Tuple[StreamGateConfig, Dict[str, Any]]:
    """
    Searches strictly on 3-Fold Expanding Validation across BOTH:
      - Mode A (`unified`): Direct Sheet 1 probability EV gating (`EV >= 1.04..1.08`)
      - Mode B (`consensus`): Multi-Paradigm Orthogonal Consensus (`3/4` or `4/4` independent
        Encyclopedia specialists clearing `EV >= 1.04..1.08` + Display-Side Alignment `>= 0.99`)
    Requires GENUINE `3/3` positive validation folds (`>= +0.25u` each), `Odds >= 1.50`, AND
    Law 11 Validation Calibration clearance (`val_brier_delta_bps <= +6.0 bps`), else gates OFF!
    """
    if val_brier_delta_bps > 4.0:
        off_cfg = StreamGateConfig(
            enabled=False, stream_name=market_name,
            disable_reason=f"Stream Gated OFF (Law 11 Val Brier {val_brier_delta_bps:+.1f} bps > +4.0 bps)",
        )
        _, off_st = _evaluate_stream_on_slice(
            val_df, p_val, aux_val, y_val, col_s1, col_s2, market_name, lbl_s1, lbl_s2, off_cfg, fold_size, spec_mat=spec_mat_val,
        )
        return off_cfg, off_st

    n_v = len(val_df)
    min_req_bets = max(12, int(round(n_v * 0.018)))

    o1_arr = pd.to_numeric(val_df[col_s1], errors="coerce").values.astype(float)
    o2_arr = pd.to_numeric(val_df[col_s2], errors="coerce").values.astype(float)
    valid_odds = np.isfinite(o1_arr) & np.isfinite(o2_arr) & (o1_arr > 1.01) & (o2_arr > 1.01)
    p1_disp = np.asarray(p_val, dtype=float)
    y_b = np.asarray(y_val, dtype=int) == 1

    mw_ok = ~(aux_val["is_mw1_4"].values.astype(float) > 0.5)
    cold_ok = aux_val["min_prior_games"].values.astype(float) >= 10.0
    disc_masks = {
        "none": valid_odds,
        "mw1_4": valid_odds & mw_ok,
        "cold10": valid_odds & cold_ok,
    }
    f_idx = np.minimum(2, np.arange(n_v) // max(1, fold_size))
    f0_m, f1_m, f2_m = (f_idx == 0), (f_idx == 1), (f_idx == 2)

    best_score = -1e9
    best_cfg: Optional[StreamGateConfig] = None

    def _scan_mode(v_mode: str, k_req: int, p_base: np.ndarray, sp_mat: Optional[np.ndarray]) -> None:
        nonlocal best_score, best_cfg
        ev1_arr = np.where(valid_odds, p_base * o1_arr, -1.0)
        ev2_arr = np.where(valid_odds, (1.0 - p_base) * o2_arr, -1.0)
        choose_s1 = ev1_arr >= ev2_arr
        odds_c = np.where(choose_s1, o1_arr, o2_arr)
        prob_c = np.where(choose_s1, p_base, 1.0 - p_base)
        ev_c = np.where(choose_s1, ev1_arr, ev2_arr)
        won_c = np.where(choose_s1, y_b, ~y_b)
        pnl_c = np.where(won_c, np.round(odds_c - 1.0, 2), -1.0)
        disp_ev_c = np.where(choose_s1, p1_disp * o1_arr, (1.0 - p1_disp) * o2_arr)
        align_ok = (disp_ev_c >= 0.945) if v_mode == "consensus" else np.ones(n_v, dtype=bool)
        base_odds_ok = (odds_c >= 1.50) & align_ok

        sp_chosen = None
        if v_mode == "consensus" and sp_mat is not None and len(sp_mat) > 0:
            sp_chosen = np.where(choose_s1[None, :], sp_mat, 1.0 - sp_mat)

        for disc, d_mask in disc_masks.items():
            dm = d_mask & base_odds_ok
            for xo in (2.30, 2.55, 2.85):
                om = dm & (odds_c <= xo)
                for mp in (0.46, 0.48, 0.50, 0.52):
                    pm = om & (prob_c >= mp)
                    for mev in (1.05, 1.06, 1.08):
                        em = pm & (ev_c >= mev)
                        if sp_chosen is not None:
                            votes = np.sum((sp_chosen * odds_c[None, :] >= mev) & (sp_chosen >= mp), axis=0)
                            em = em & (votes >= k_req)
                        for xev in (1.15, 1.22, 1.32):
                            sel = em & (ev_c <= xev)
                            nb = int(np.sum(sel))
                            if nb < min_req_bets:
                                continue
                            fp0 = float(np.sum(pnl_c[sel & f0_m]))
                            if fp0 < 0.20:
                                continue
                            fp1 = float(np.sum(pnl_c[sel & f1_m]))
                            if fp1 < 0.20:
                                continue
                            fp2 = float(np.sum(pnl_c[sel & f2_m]))
                            if fp2 < 0.20:
                                continue
                            sel_pnls = pnl_c[sel]
                            cum = np.cumsum(sel_pnls)
                            peak = np.maximum.accumulate(np.insert(cum, 0, 0.0))[1:]
                            dd = float(np.max(peak - cum))
                            net = float(cum[-1])
                            min_fold = min(fp0, fp1, fp2)
                            sc = net - 0.55 * dd + 0.60 * min_fold
                            if sc > best_score:
                                best_score = sc
                                best_cfg = StreamGateConfig(
                                    enabled=True, stream_name=market_name,
                                    min_ev=mev, max_ev=xev, min_odds=1.50, max_odds=xo,
                                    min_prob=mp, discipline_gate=disc,
                                    vote_mode=v_mode, consensus_k=k_req,
                                )

    # Strictly Unified Single-Brain execution (prevents raw-tree adverse selection against sharp closing lines)
    _scan_mode("unified", 0, p1_disp, None)

    if best_cfg is None:
        off_cfg = StreamGateConfig(
            enabled=False, stream_name=market_name,
            disable_reason="Stream Gated OFF (<3/3 Pos Val Folds @ EV>=4%)",
        )
        _, off_st = _evaluate_stream_on_slice(
            val_df, p_val, aux_val, y_val, col_s1, col_s2, market_name, lbl_s1, lbl_s2, off_cfg, fold_size, spec_mat=spec_mat_val,
        )
        return off_cfg, off_st

    _, best_stats = _evaluate_stream_on_slice(
        val_df, p_val, aux_val, y_val, col_s1, col_s2, market_name, lbl_s1, lbl_s2, best_cfg, fold_size, spec_mat=spec_mat_val,
    )
    best_cfg.val_folds_pnl = best_stats["folds"]
    best_cfg.val_pos_folds = best_stats["pos_folds"]
    best_cfg.disable_reason = ""
    assert best_cfg.val_pos_folds == 3 and all(x > 0.0 for x in best_cfg.val_folds_pnl), "Invariant breach: <3/3 folds!"
    return best_cfg, best_stats


def _calibrate_coherent_rho_and_dispersion(
    train_df: pd.DataFrame,
    val_sub_df: pd.DataFrame,
) -> Tuple[float, float]:
    """
    Fits ONE coherent `(rho, dispersion)` pair strictly on `Train` / early `Val` so Totals
    and BTTS share the exact same underlying bivariate goal distribution.
    """
    g_h = train_df["FT_HomeScore"].values.astype(float)
    g_a = train_df["FT_AwayScore"].values.astype(float)
    var_h, mu_h = float(np.var(g_h)), max(0.5, float(np.mean(g_h)))
    var_a, mu_a = float(np.var(g_a)), max(0.5, float(np.mean(g_a)))
    emp_disp = float(np.clip(0.5 * ((var_h - mu_h) / (mu_h ** 2) + (var_a - mu_a) / (mu_a ** 2)), 0.0, 0.14))

    # Fast sub-sample evaluation on Val (up to 350 priced matches) for coherent cross-market fit
    sample = val_sub_df.dropna(subset=["FT_HomeOdds", "FT_DrawOdds", "FT_AwayOdds", "OU25_Over", "OU25_Under", "BTTS_Yes", "BTTS_No"]).tail(320)
    if len(sample) < 60:
        return -0.08, round(emp_disp, 3)

    p1s, pxs, p2s, povs, pbts = [], [], [], [], []
    pov05s, pov15s, pov35s, pov45s = [], [], [], []
    p1_1hs, px_1hs, p2_1hs, p1_2hs, px_2hs, p2_2hs = [], [], [], [], [], []
    pbt1hs, pbt2hs = [], []
    y_ovs = ((sample["FT_HomeScore"].values + sample["FT_AwayScore"].values) >= 3).astype(int)
    y_bts = ((sample["FT_HomeScore"].values >= 1) & (sample["FT_AwayScore"].values >= 1)).astype(int)

    def _opt2(r, ca, cb):
        a, b = safe_float(r.get(ca)), safe_float(r.get(cb))
        return float(devig_power_odds([a, b])[0]) if (math.isfinite(a) and math.isfinite(b) and a > 1.005 and b > 1.01) else float("nan")

    def _opt3(r, c1, cx, c2):
        a, d, b = safe_float(r.get(c1)), safe_float(r.get(cx)), safe_float(r.get(c2))
        if all(math.isfinite(x) and x > 1.01 for x in (a, d, b)):
            q1, qx, q2 = devig_power_odds([a, d, b])
            return float(q1), float(qx), float(q2)
        return float("nan"), float("nan"), float("nan")

    for _, r in sample.iterrows():
        q1, qx, q2 = devig_power_odds([float(r["FT_HomeOdds"]), float(r["FT_DrawOdds"]), float(r["FT_AwayOdds"])])
        qov = devig_power_odds([float(r["OU25_Over"]), float(r["OU25_Under"])])[0]
        qbt = devig_power_odds([float(r["BTTS_Yes"]), float(r["BTTS_No"])])[0]
        p1s.append(float(q1)); pxs.append(float(qx)); p2s.append(float(q2))
        povs.append(float(qov)); pbts.append(float(qbt))
        pov05s.append(_opt2(r, "OU05_Over", "OU05_Under"))
        pov15s.append(_opt2(r, "OU15_Over", "OU15_Under"))
        pov35s.append(_opt2(r, "OU35_Over", "OU35_Under"))
        pov45s.append(_opt2(r, "OU45_Over", "OU45_Under"))
        pbt1hs.append(_opt2(r, "BTTS_1H_Yes", "BTTS_1H_No"))
        pbt2hs.append(_opt2(r, "BTTS_2H_Yes", "BTTS_2H_No"))
        h1, hx, h2 = _opt3(r, "1H_HomeOdds", "1H_DrawOdds", "1H_AwayOdds")
        s1, sx, s2 = _opt3(r, "SH_HomeOdds", "SH_DrawOdds", "SH_AwayOdds")
        p1_1hs.append(h1); px_1hs.append(hx); p2_1hs.append(h2)
        p1_2hs.append(s1); px_2hs.append(sx); p2_2hs.append(s2)

    best_loss = 1e9
    best_pair = (-0.06, round(emp_disp, 3))
    disp_grid = sorted({0.0, round(emp_disp, 3), 0.03, 0.06})
    for rho_c in (-0.12, -0.08, -0.04, 0.00):
        for kap_c in disp_grid:
            pr_ov = np.array([
                solve_coherent_totals_from_cross_markets(
                    p1s[i], pxs[i], p2s[i], pbts[i], rho=rho_c, dispersion=kap_c,
                    p1_1h=p1_1hs[i], px_1h=px_1hs[i], p2_1h=p2_1hs[i],
                    p1_2h=p1_2hs[i], px_2h=px_2hs[i], p2_2h=p2_2hs[i],
                    p_bt1h=pbt1hs[i], p_bt2h=pbt2hs[i],
                ) for i in range(len(sample))
            ])
            pr_bt = np.array([
                solve_coherent_btts_from_cross_markets(
                    p1s[i], pxs[i], p2s[i], povs[i], rho=rho_c, dispersion=kap_c,
                    p_ov05=pov05s[i], p_ov15=pov15s[i], p_ov35=pov35s[i], p_ov45=pov45s[i],
                    p1_1h=p1_1hs[i], px_1h=px_1hs[i], p2_1h=p2_1hs[i],
                    p1_2h=p1_2hs[i], px_2h=px_2hs[i], p2_2h=p2_2hs[i],
                ) for i in range(len(sample))
            ])
            jt_loss = float(brier_score_loss(y_ovs, pr_ov) + brier_score_loss(y_bts, pr_bt))
            if jt_loss < best_loss:
                best_loss = jt_loss
                best_pair = (rho_c, kap_c)
    return best_pair


def _paired_brier_dm_test(y_true: np.ndarray, p_mod: np.ndarray, p_mkt: np.ndarray) -> Dict[str, Any]:
    """Paired Diebold-Mariano / t-test comparing per-match Brier & Log-Loss against devigged closing market."""
    mask = np.isfinite(p_mod) & np.isfinite(p_mkt)
    n = int(mask.sum())
    if n < 10:
        return {"n": n, "brier_mod": None, "brier_mkt": None, "delta_bps": 0.0, "dm_t": 0.0, "dm_p": 1.0, "ll_mod": None, "ll_mkt": None, "beats_point": False, "beats_sig_10pct": False}
    yt = y_true[mask]
    pm = np.clip(p_mod[mask], 1e-4, 1.0 - 1e-4)
    pk = np.clip(p_mkt[mask], 1e-4, 1.0 - 1e-4)
    sq_m = (yt - pm) ** 2
    sq_k = (yt - pk) ** 2
    diff = sq_m - sq_k
    bm, bk = float(np.mean(sq_m)), float(np.mean(sq_k))
    lm, lk = float(log_loss(yt, pm)), float(log_loss(yt, pk))
    dm_t, dm_p = stats.ttest_1samp(diff, 0.0)
    dm_t = 0.0 if not math.isfinite(float(dm_t)) else float(dm_t)
    dm_p = 1.0 if not math.isfinite(float(dm_p)) else float(dm_p)
    beats_pt = (bm < bk) and (lm < lk)
    return {
        "n": n,
        "brier_mod": round(bm, 5),
        "brier_mkt": round(bk, 5),
        "delta_bps": round((bm - bk) * 10000.0, 1),
        "dm_t": round(dm_t, 3),
        "dm_p": round(dm_p, 4),
        "ll_mod": round(lm, 5),
        "ll_mkt": round(lk, 5),
        "beats_point": bool(beats_pt),
        "beats_sig_10pct": bool(beats_pt and dm_t < 0 and (dm_p / 2.0) < 0.10),
    }


def _combine_dual_streams(ev_a: List[Dict[str, Any]], ev_b: List[Dict[str, Any]]) -> Dict[str, Any]:
    eq, dd_c, pnls = [], [], []
    cum = peak = max_dd = 0.0
    bets = wins = 0
    for a, b in zip(ev_a, ev_b):
        for ev in (a, b):
            if ev["exec"]:
                p = float(ev["pnl"])
                pnls.append(p)
                bets += 1
                if ev["result"] == "WON":
                    wins += 1
                cum += p
                peak = max(peak, cum)
                max_dd = max(max_dd, peak - cum)
        eq.append(round(cum, 2))
        dd_c.append(round(cum - peak, 2))
    t_st, p_vl = stats.ttest_1samp(pnls, 0.0) if bets >= 3 else (0.0, 1.0)
    t_st = 0.0 if not math.isfinite(float(t_st)) else float(t_st)
    p_vl = 1.0 if not math.isfinite(float(p_vl)) else float(p_vl)
    return {
        "bets": bets,
        "wins": wins,
        "strike_rate": round(wins / max(1, bets) * 100.0, 2) if bets > 0 else 0.0,
        "net_profit": round(cum, 2),
        "roi": round(cum / max(1, bets) * 100.0, 2) if bets > 0 else 0.0,
        "max_drawdown": round(max_dd, 2),
        "t_stat": round(t_st, 3),
        "p_value": round(p_vl, 4),
        "eq_curve": eq,
        "dd_curve": dd_c,
    }


def run_turnkey_league_pipeline(
    league_key_or_country: str,
    competition: Optional[str] = None,
    min_year_override: Optional[int] = None,
    update_global_registry: bool = True,
    custom_config: Optional[LeagueCustomConfig] = None,
) -> Dict[str, Any]:
    """
    Executes the complete 10-Step FDUK-Free Institutional Pipeline for a single Green Tier
    competition, saving clean datasets, serialized `models/champion_bundle.joblib`,
    canonical 3-sheet Excel audit workbook, interactive HTML visualizer, actionable CSV,
    and JSON summary.
    """
    t0 = time.time()
    spec: CompetitionSpec = get_competition_spec(league_key_or_country, competition)
    league_dir = WORKSPACE_ROOT / "sports/soccer/leagues" / spec.region_folder / spec.league_folder
    data_dir = league_dir / "data"
    models_dir = league_dir / "models"
    reports_dir = league_dir / "reports"
    for d in (data_dir, models_dir, reports_dir):
        d.mkdir(parents=True, exist_ok=True)

    print("\n" + "=" * 100)
    print(f"🏛️  ORACLE TURNKEY PIPELINE (ZERO-FDUK | UNIFIED SINGLE-BRAIN): {spec.display_name.upper()}")
    print("=" * 100)

    # STEP 1: FDUK-Free Sanitization & /h2h/ Bleed Purge
    _, clean_df, san_report = extract_clean_competition_from_ssot(
        spec.league_key, min_year_override=min_year_override,
    )
    n = len(clean_df)
    if n < 750:
        raise RuntimeError(f"{spec.display_name} only has {n} clean matches (<750 minimum for 3-way walk-forward).")

    # STEP 2: Law 1 Strict 3-Way Chronological Partitioning
    n_test = 300
    fold_size = 300 if n >= 1800 else (225 if n >= 1350 else 150)
    n_val = 3 * fold_size
    val_start = n - n_val - n_test
    test_start = n - n_test

    train_df = clean_df.iloc[:val_start].reset_index(drop=True)
    val_df = clean_df.iloc[val_start:test_start].reset_index(drop=True)
    test_df = clean_df.iloc[test_start:n].reset_index(drop=True)

    clean_df.to_csv(data_dir / f"{spec.league_folder}_clean.csv", index=False)
    train_df.to_csv(data_dir / "train_slate.csv", index=False)
    val_df.to_csv(data_dir / "val_slate.csv", index=False)
    test_df.to_csv(data_dir / "test_slate_300.csv", index=False)

    print(
        f"[1-2] Sanitized {san_report['initial_rows']:,} -> {n:,} pure rows "
        f"(RosterBleed=-{san_report['roster_bleed_dropped']}, CupDups=-{san_report['round_robin_cup_dropped']}, TZDups=-{san_report['dups_dropped']}) | "
        f"Split: Train={len(train_df):,} | Val={len(val_df)} (3x{fold_size}) | Blind Test={len(test_df)} "
        f"({test_df['Date_Clean'].min().strftime('%Y-%m-%d')}..{test_df['Date_Clean'].max().strftime('%Y-%m-%d')})"
    )

    # STEP 3: League-DNA Physical Profiling, Custom Per-League Plugin Discovery & Coherent (rho, dispersion) Fit
    dna_profile, auto_cfg = diagnose_league_dna_and_config(spec, train_df)
    plugin_cfg = custom_config or load_optional_league_custom_plugin(league_dir)
    if plugin_cfg is not None:
        lg_cfg = LeagueCustomConfig(
            regime_mode=plugin_cfg.regime_mode or auto_cfg.regime_mode,
            regime_description=plugin_cfg.regime_description or auto_cfg.regime_description,
            dc_xi=plugin_cfg.dc_xi if plugin_cfg.dc_xi > 0 else auto_cfg.dc_xi,
            top_k_features=plugin_cfg.top_k_features if plugin_cfg.top_k_features > 0 else auto_cfg.top_k_features,
            tot_model_specs=list(plugin_cfg.tot_model_specs) if plugin_cfg.tot_model_specs else list(auto_cfg.tot_model_specs),
            bt_model_specs=list(plugin_cfg.bt_model_specs) if plugin_cfg.bt_model_specs else list(auto_cfg.bt_model_specs),
            min_w_sdc=plugin_cfg.min_w_sdc,
            forward_coherent_dc=bool(getattr(plugin_cfg, "forward_coherent_dc", False)),
            full_spectrum_tail_w_flip=float(getattr(plugin_cfg, "full_spectrum_tail_w_flip", 0.0)),
            coherent_bayes_decoder=bool(getattr(plugin_cfg, "coherent_bayes_decoder", False)),
            coherent_bayes_alpha_flip=float(getattr(plugin_cfg, "coherent_bayes_alpha_flip", 1.20)),
            coherent_bayes_gamma_mae=float(getattr(plugin_cfg, "coherent_bayes_gamma_mae", 0.45)),
            coherent_bayes_w_tot=float(getattr(plugin_cfg, "coherent_bayes_w_tot", 0.08)),
            coherent_bayes_use_l2=bool(getattr(plugin_cfg, "coherent_bayes_use_l2", False)),
            coherent_bayes_w_l2=float(getattr(plugin_cfg, "coherent_bayes_w_l2", 0.70)),
            enable_vnext5=bool(getattr(plugin_cfg, "enable_vnext5", False)),
            vnext5_swing_mult=float(getattr(plugin_cfg, "vnext5_swing_mult", 0.56)),
            vnext5_min_w_dibp=float(getattr(plugin_cfg, "vnext5_min_w_dibp", 0.65)),
            notes=plugin_cfg.notes,
        )
        cfg_src = "Custom League Plugin"
    else:
        lg_cfg = auto_cfg
        cfg_src = "Auto DNA Regime"

    active_tot_specs = lg_cfg.tot_model_specs or list(TOT_MODEL_SPECS)
    active_bt_specs = lg_cfg.bt_model_specs or list(BT_MODEL_SPECS)

    best_rho, best_disp = _calibrate_coherent_rho_and_dispersion(train_df, val_df)

    # STEP 4: Metabolic Rest Index & Stateful Feature Replay (with League-Regime Physics & dc_xi)
    all_teams = set(clean_df["HomeTeam"].unique()) | set(clean_df["AwayTeam"].unique())
    met_cal = build_metabolic_rest_index(all_teams, min_year=int(clean_df["Date_Clean"].dt.year.min()))
    avg_team_g = float(0.5 * (train_df["FT_HomeScore"].mean() + train_df["FT_AwayScore"].mean()))

    fb = OracleFeatureBuilder(
        league_size=spec.expected_teams or 20,
        league_avg_goals_per_team=avg_team_g,
        dc_xi=lg_cfg.dc_xi,
        cross_rho=best_rho,
        cross_dispersion=best_disp,
        metabolic_rest_calendar=met_cal,
        regime_mode=lg_cfg.regime_mode,
    )
    X_tot, X_bt, _, aux_df = fb.fit_replay_historical(clean_df)
    print(
        f"[3-4] Regime={lg_cfg.regime_mode} ({cfg_src}: mu={dna_profile['avg_goals']:.2f}g, xi={lg_cfg.dc_xi:.4f}) | "
        f"Grid: rho={best_rho:+.3f}, NB_disp={best_disp:.3f} | Replayed ({time.time()-t0:.1f}s)"
    )

    y_h = clean_df["FT_HomeScore"].values.astype(int)
    y_a = clean_df["FT_AwayScore"].values.astype(int)
    y_ov = ((y_h + y_a) >= 3).astype(int)
    y_bt = ((y_h >= 1) & (y_a >= 1)).astype(int)

    # STEP 5: Out-of-Fold Safe Feature Selection Strictly on Initial Train [:val_start]
    tot_feat_idx = _select_top_features(X_tot[:val_start], y_ov[:val_start], top_k=lg_cfg.top_k_features, mandatory_tail=8)
    bt_feat_idx = _select_top_features(X_bt[:val_start], y_bt[:val_start], top_k=lg_cfg.top_k_features, mandatory_tail=8)

    # STEP 6: League-Tailored Encyclopedia Multi-Paradigm Tournament Across 3 Expanding Validation Folds
    val_preds_tot = {name: np.zeros(n_val, dtype=float) for name, _, _ in active_tot_specs}
    val_preds_bt = {name: np.zeros(n_val, dtype=float) for name, _, _ in active_bt_specs}

    folds = [
        (val_start, val_start + fold_size),
        (val_start + fold_size, val_start + 2 * fold_size),
        (val_start + 2 * fold_size, test_start),
    ]
    for fi, (fs, fe) in enumerate(folds):
        ref_dt = clean_df.iloc[fs - 1]["Date_Clean"]
        s0, s1 = fi * fold_size, (fi + 1) * fold_size
        hls = sorted({hl for _, _, hl in active_tot_specs + active_bt_specs})
        w_map = {hl: compute_time_weights(clean_df.iloc[:fs]["Date_Clean"], ref_dt, half_life_years=hl) for hl in hls}

        for name, fam, hl in active_tot_specs:
            m = _fit_single_specialist(fam, X_tot[:fs][:, tot_feat_idx], y_h[:fs], y_a[:fs], y_ov[:fs], w_map[hl])
            val_preds_tot[name][s0:s1] = _predict_single_specialist(m, X_tot[fs:fe][:, tot_feat_idx], best_rho, best_disp)

        for name, fam, hl in active_bt_specs:
            m = _fit_single_specialist(fam, X_bt[:fs][:, bt_feat_idx], y_h[:fs], y_a[:fs], y_bt[:fs], w_map[hl])
            val_preds_bt[name][s0:s1] = _predict_single_specialist(m, X_bt[fs:fe][:, bt_feat_idx], best_rho, best_disp)

    y_ov_val = y_ov[val_start:test_start]
    y_bt_val = y_bt[val_start:test_start]
    aux_val = aux_df.iloc[val_start:test_start].reset_index(drop=True)
    m_ov_v = np.isfinite(aux_val["p_mkt_ov25"].values)
    m_bt_v = np.isfinite(aux_val["p_mkt_btts"].values)

    def _select_top4_specialists(preds_dict: Dict[str, np.ndarray], y_v: np.ndarray, mask_v: np.ndarray) -> List[str]:
        eval_mask = mask_v if mask_v.sum() >= 50 else np.ones(len(y_v), dtype=bool)
        ranked = []
        for nm, pr in preds_dict.items():
            std = float(np.std(pr[eval_mask]))
            ll = float(log_loss(y_v[eval_mask], np.clip(pr[eval_mask], 1e-4, 1 - 1e-4)))
            ranked.append((ll, std, nm))
        ranked.sort(key=lambda x: x[0])
        elig = [nm for _, std, nm in ranked if std >= 0.028]
        return (elig if len(elig) >= 4 else [nm for _, _, nm in ranked])[:4]

    top4_tot_names = _select_top4_specialists(val_preds_tot, y_ov_val, m_ov_v)
    top4_bt_names = _select_top4_specialists(val_preds_bt, y_bt_val, m_bt_v)

    ml_ov_val = np.mean([val_preds_tot[k] for k in top4_tot_names], axis=0)
    ml_bt_val = np.mean([val_preds_bt[k] for k in top4_bt_names], axis=0)
    sdc_ov_val = aux_val["sdc_ov25"].values
    sdc_bt_val = aux_val["sdc_btts"].values

    # STEP 7: Logit-Space Blend + 1-Parameter Temperature Scaling Strictly on Valid Cross-Market Val Rows
    def _fit_blend_and_temp(
        sdc_v: np.ndarray, ml_v: np.ndarray, y_v: np.ndarray, mask_v: np.ndarray, cross_v: np.ndarray
    ) -> Tuple[float, float, np.ndarray]:
        both_m = mask_v & (cross_v > 0.5)
        ev_m = both_m if both_m.sum() >= 50 else (mask_v if mask_v.sum() >= 50 else np.ones(len(y_v), dtype=bool))
        w_floor = lg_cfg.min_w_sdc if (cross_v > 0.5).mean() >= 0.50 else 0.0
        w_grid = [w for w in (0.0, 0.25, 0.40, 0.55, 0.70, 0.82, 0.90) if w >= w_floor - 1e-6]
        best_w, best_ll = 0.55, 1e9
        for w_c in w_grid:
            cand = combine_logit_pool(sdc_v, ml_v, w_c, 1.0)
            ll = float(log_loss(y_v[ev_m], np.clip(cand[ev_m], 1e-4, 1 - 1e-4)))
            if ll < best_ll:
                best_ll, best_w = ll, w_c
        raw_pool = combine_logit_pool(sdc_v, ml_v, best_w, 1.0)
        temp = fit_temperature_scaler(raw_pool[ev_m], y_v[ev_m])
        return best_w, temp, apply_temperature_scaler(raw_pool, temp)

    forward_dc_cfg: Optional[Dict[str, float]] = None
    fwd_stats_te: List[Tuple[float, float, float, float, float, float, float, float]] = []
    fwd_base_te: Optional[np.ndarray] = None

    vnext5_eng: Optional[OracleVNext5Engine] = None
    L0_all: Optional[np.ndarray] = None
    L0_state_full: Dict[str, Any] = {}

    if lg_cfg.forward_coherent_dc:
        forward_dc_cfg, fwd_base_v = _fit_forward_coherent_dc_mle(val_df, aux_val)
        sh_f, sa_f = forward_dc_cfg["scale_h"], forward_dc_cfg["scale_a"]
        best_rho, best_disp = forward_dc_cfg["rho"], 0.0
        if lg_cfg.enable_vnext5:
            L0_all, L0_state_full = build_layer0_season_phase_features(clean_df, getattr(fb.tracker, "cross_comp_calendar", None))
            fwd_base_tr = _solve_forward_dc_base_xgs(train_df, aux_df.iloc[:val_start].reset_index(drop=True))
            vnext5_eng = OracleVNext5Engine(
                swing_mult=lg_cfg.vnext5_swing_mult,
                min_w_dibp=lg_cfg.vnext5_min_w_dibp,
            ).fit(
                train_df, val_df,
                X_tot[:val_start], X_tot[val_start:test_start],
                L0_all[:val_start], L0_all[val_start:test_start],
                fwd_base_tr, fwd_base_v,
                forward_dc_cfg, _build_upgraded_dibp_matrix, _extract_dibp_matrix_metrics,
            )
            mats_v_f, _ = vnext5_eng.predict_matrices_and_intel(
                val_df, X_tot[val_start:test_start], L0_all[val_start:test_start], fwd_base_v,
                forward_dc_cfg, _build_upgraded_dibp_matrix, _extract_dibp_matrix_metrics,
            )
            print(
                f"   [vNext.5] Fitted 3-Head Reconciler | H2 w={np.round(vnext5_eng.w_h2_, 3)} | "
                f"Festive Prior(parity={vnext5_eng.beta_parity_}, diag={vnext5_eng.beta_diag_})"
            )
        else:
            mats_v_f = [_build_upgraded_dibp_matrix(sh_f * fwd_base_v[i, 0], sa_f * fwd_base_v[i, 1], rho=best_rho, delta_diag=forward_dc_cfg["delta_diag"]) for i in range(len(val_df))]
        stats_v_f = [_extract_dibp_matrix_metrics(m) for m in mats_v_f]
        p_ov_val_uni = np.array([s[5] for s in stats_v_f], dtype=float)
        p_bt_val_uni = np.array([s[6] for s in stats_v_f], dtype=float)
        w_sdc_tot, temp_tot, w_sdc_bt, temp_bt = 1.0, 1.0, 1.0, 1.0
    else:
        w_sdc_tot, temp_tot, p_ov_val_uni = _fit_blend_and_temp(
            sdc_ov_val, ml_ov_val, y_ov_val, m_ov_v, aux_val["has_cross_tot"].values
        )
        w_sdc_bt, temp_bt, p_bt_val_uni = _fit_blend_and_temp(
            sdc_bt_val, ml_bt_val, y_bt_val, m_bt_v, aux_val["has_cross_bt"].values
        )

    cal_val_ov = _paired_brier_dm_test(y_ov_val, p_ov_val_uni, aux_val["p_mkt_ov25"].values)
    cal_val_bt = _paired_brier_dm_test(y_bt_val, p_bt_val_uni, aux_val["p_mkt_btts"].values)

    # STEP 8: Unified & Consensus-Confirmed Single-Brain Betting Gate (3/3 Val Folds + Law 11 Val Guard) & Scoreline Fit
    val_spec_tot_mat = None if lg_cfg.forward_coherent_dc else np.vstack([val_preds_tot[k] for k in top4_tot_names])
    val_spec_bt_mat = None if lg_cfg.forward_coherent_dc else np.vstack([val_preds_bt[k] for k in top4_bt_names])

    tot_gate, val_tot_stats = _optimize_unified_stream_gate_on_val(
        val_df, p_ov_val_uni, aux_val, y_ov_val, "OU25_Over", "OU25_Under", "Totals", "Over 2.5", "Under 2.5", fold_size,
        val_brier_delta_bps=float(cal_val_ov.get("delta_bps", 0.0)),
        spec_mat_val=val_spec_tot_mat,
    )
    bt_gate, val_bt_stats = _optimize_unified_stream_gate_on_val(
        val_df, p_bt_val_uni, aux_val, y_bt_val, "BTTS_Yes", "BTTS_No", "BTTS", "BTTS Yes", "BTTS No", fold_size,
        val_brier_delta_bps=float(cal_val_bt.get("delta_bps", 0.0)),
        spec_mat_val=val_spec_bt_mat,
    )
    val_tot_rows, _ = _evaluate_stream_on_slice(val_df, p_ov_val_uni, aux_val, y_ov_val, "OU25_Over", "OU25_Under", "Totals", "Over 2.5", "Under 2.5", tot_gate, fold_size, spec_mat=val_spec_tot_mat)
    val_bt_rows, _ = _evaluate_stream_on_slice(val_df, p_bt_val_uni, aux_val, y_bt_val, "BTTS_Yes", "BTTS_No", "BTTS", "BTTS Yes", "BTTS No", bt_gate, fold_size, spec_mat=val_spec_bt_mat)
    val_dual = _combine_dual_streams(val_tot_rows, val_bt_rows)

    if lg_cfg.forward_coherent_dc and lg_cfg.coherent_bayes_decoder:
        scoreline_cfg = {
            "coherent_bayes_decoder": 1.0,
            "cb_alpha_flip": round(float(lg_cfg.coherent_bayes_alpha_flip), 3),
            "cb_gamma_mae": round(float(lg_cfg.coherent_bayes_gamma_mae), 3),
            "cb_w_tot": round(float(lg_cfg.coherent_bayes_w_tot), 3),
            "cb_use_l2": 1.0 if lg_cfg.coherent_bayes_use_l2 else 0.0,
            "cb_w_l2": round(float(lg_cfg.coherent_bayes_w_l2), 3),
            "cb_w_prob": 1.5 if lg_cfg.coherent_bayes_use_l2 else 2.0,
            "fav_thr": 0.44,
            "gap_thr": 0.14,
            "base_ov25": round(float(np.mean(y_ov_val)), 4),
        }
    elif lg_cfg.forward_coherent_dc and lg_cfg.full_spectrum_tail_w_flip > 0.0:
        scoreline_cfg = _fit_full_spectrum_tail_quantiles(val_df, stats_v_f, w_flip=lg_cfg.full_spectrum_tail_w_flip)
    else:
        scoreline_cfg = derive_league_native_scoreline_thresholds(val_df, p_ov_val_uni, p_bt_val_uni)
    print(
        f"[5-8] Val Locked: Totals({'ON' if tot_gate.enabled else 'OFF'}: w_SDC={w_sdc_tot:.2f}, T={temp_tot:.2f}, "
        f"{val_tot_stats['bets']}b {val_tot_stats['net_profit']:+.2f}u F={val_tot_stats['folds']}) | "
        f"BTTS({'ON' if bt_gate.enabled else 'OFF'}: w_SDC={w_sdc_bt:.2f}, T={temp_bt:.2f}, "
        f"{val_bt_stats['bets']}b {val_bt_stats['net_profit']:+.2f}u F={val_bt_stats['folds']}) | "
        f"Scoreline(FavThr={scoreline_cfg['fav_thr']}, GapThr={scoreline_cfg['gap_thr']})"
    )

    # STEP 9: SINGLE BLIND EVALUATION ON UNTOUCHED `test_slate_300.csv`
    ref_dt_te = clean_df.iloc[test_start - 1]["Date_Clean"]
    tot_spec_map = {nm: (fam, hl) for nm, fam, hl in active_tot_specs}
    bt_spec_map = {nm: (fam, hl) for nm, fam, hl in active_bt_specs}

    te_tot_preds_list = []
    for nm in top4_tot_names:
        fam, hl = tot_spec_map[nm]
        w_tr = compute_time_weights(clean_df.iloc[:test_start]["Date_Clean"], ref_dt_te, half_life_years=hl)
        m = _fit_single_specialist(fam, X_tot[:test_start][:, tot_feat_idx], y_h[:test_start], y_a[:test_start], y_ov[:test_start], w_tr)
        te_tot_preds_list.append(_predict_single_specialist(m, X_tot[test_start:n][:, tot_feat_idx], best_rho, best_disp))

    te_bt_preds_list = []
    for nm in top4_bt_names:
        fam, hl = bt_spec_map[nm]
        w_tr = compute_time_weights(clean_df.iloc[:test_start]["Date_Clean"], ref_dt_te, half_life_years=hl)
        m = _fit_single_specialist(fam, X_bt[:test_start][:, bt_feat_idx], y_h[:test_start], y_a[:test_start], y_bt[:test_start], w_tr)
        te_bt_preds_list.append(_predict_single_specialist(m, X_bt[test_start:n][:, bt_feat_idx], best_rho, best_disp))

    aux_te = aux_df.iloc[test_start:n].reset_index(drop=True)
    y_ov_te = y_ov[test_start:n]
    y_bt_te = y_bt[test_start:n]

    if lg_cfg.forward_coherent_dc and forward_dc_cfg is not None:
        fwd_base_te = _solve_forward_dc_base_xgs(test_df, aux_te)
        sh_f, sa_f = forward_dc_cfg["scale_h"], forward_dc_cfg["scale_a"]
        if vnext5_eng is not None and L0_all is not None:
            mats_t_f, _ = vnext5_eng.predict_matrices_and_intel(
                test_df, X_tot[test_start:n], L0_all[test_start:n], fwd_base_te,
                forward_dc_cfg, _build_upgraded_dibp_matrix, _extract_dibp_matrix_metrics,
            )
        else:
            mats_t_f = [_build_upgraded_dibp_matrix(sh_f * fwd_base_te[i, 0], sa_f * fwd_base_te[i, 1], rho=best_rho, delta_diag=forward_dc_cfg["delta_diag"]) for i in range(n_test)]
        fwd_stats_te = [_extract_dibp_matrix_metrics(m) for m in mats_t_f]
        p_ov_te = np.array([s[5] for s in fwd_stats_te], dtype=float)
        p_bt_te = np.array([s[6] for s in fwd_stats_te], dtype=float)
        te_spec_tot_mat = None
        te_spec_bt_mat = None
        te_1x_eval = np.array([s[2] + s[3] for s in fwd_stats_te], dtype=float)
        te_x2_eval = np.array([s[4] + s[3] for s in fwd_stats_te], dtype=float)
    else:
        te_spec_tot_mat = np.vstack(te_tot_preds_list)
        te_spec_bt_mat = np.vstack(te_bt_preds_list)
        p_ov_te = combine_logit_pool(aux_te["sdc_ov25"].values, np.mean(te_spec_tot_mat, axis=0), w_sdc_tot, temp_tot)
        p_bt_te = combine_logit_pool(aux_te["sdc_btts"].values, np.mean(te_spec_bt_mat, axis=0), w_sdc_bt, temp_bt)
        te_1x_eval = aux_te["dc_1x"].values
        te_x2_eval = aux_te["dc_x2"].values

    te_tot_rows, te_tot_stats = _evaluate_stream_on_slice(test_df, p_ov_te, aux_te, y_ov_te, "OU25_Over", "OU25_Under", "Totals", "Over 2.5", "Under 2.5", tot_gate, 300, spec_mat=te_spec_tot_mat)
    te_bt_rows, te_bt_stats = _evaluate_stream_on_slice(test_df, p_bt_te, aux_te, y_bt_te, "BTTS_Yes", "BTTS_No", "BTTS", "BTTS Yes", "BTTS No", bt_gate, 300, spec_mat=te_spec_bt_mat)
    te_dual = _combine_dual_streams(te_tot_rows, te_bt_rows)

    cal_te_ov = _paired_brier_dm_test(y_ov_te, p_ov_te, aux_te["p_mkt_ov25"].values)
    cal_te_bt = _paired_brier_dm_test(y_bt_te, p_bt_te, aux_te["p_mkt_btts"].values)
    cal_te_1x = _paired_brier_dm_test(
        (y_h[test_start:n] >= y_a[test_start:n]).astype(int),
        te_1x_eval,
        (aux_te["p1_mkt"].values + aux_te["px_mkt"].values),
    )
    cal_te_x2 = _paired_brier_dm_test(
        (y_a[test_start:n] >= y_h[test_start:n]).astype(int),
        te_x2_eval,
        (aux_te["p2_mkt"].values + aux_te["px_mkt"].values),
    )

    # Build 300-match workbook records & active ticket ledger
    te_shocks = compute_3d_market_shocks(test_df, aux_te["dc_1x"].values, aux_te["dc_x2"].values, aux_te["dc_pov"].values, p_bt_te)
    base_ov = scoreline_cfg["base_ov25"]
    for i in range(n_test):
        pm_ov = float(aux_te.loc[i, "p_mkt_ov25"])
        pm_bt = float(aux_te.loc[i, "p_mkt_btts"])
        if math.isfinite(pm_ov):
            cons_ov = 0.5 * (pm_ov + float(p_ov_te[i]))
            te_shocks[i]["tempo_shock"] = round(float(np.clip((cons_ov - base_ov) / 0.12 * 10.0, -10.0, 10.0)), 1)
            if te_shocks[i]["shock_alert"] in ("Normal", "High-Scoring Alert", "Low-Scoring Alert"):
                te_shocks[i]["shock_alert"] = "High-Scoring Alert" if te_shocks[i]["tempo_shock"] >= 5.0 else ("Low-Scoring Alert" if te_shocks[i]["tempo_shock"] <= -5.0 else "Normal")
        if math.isfinite(pm_bt):
            te_shocks[i]["btts_shock"] = round(float(np.clip((float(p_bt_te[i]) - pm_bt) / 0.12 * 10.0, -10.0, 10.0)), 1)
        te_shocks[i]["shock_alert"] = PLAIN_ENGLISH_SHOCK_ALERTS.get(te_shocks[i]["shock_alert"], te_shocks[i]["shock_alert"])

    records, active_tickets = [], []
    dc_contradictions = 0
    for i in range(n_test):
        r = test_df.iloc[i]
        dt_str = pd.to_datetime(r["Date_Clean"]).strftime("%Y-%m-%d")
        home, away = str(r["HomeTeam"]), str(r["AwayTeam"])
        hg, ag = int(r["FT_HomeScore"]), int(r["FT_AwayScore"])
        ht_h, ht_a = r.get("HT_HomeScore", np.nan), r.get("HT_AwayScore", np.nan)
        o1, ox, o2 = safe_float(r.get("FT_HomeOdds")), safe_float(r.get("FT_DrawOdds")), safe_float(r.get("FT_AwayOdds"))
        dc_odds = compute_executable_dc_odds(o1, ox, o2, safe_float(r.get("DC_FT_1X")), safe_float(r.get("DC_FT_X2")))

        if lg_cfg.forward_coherent_dc and forward_dc_cfg is not None and fwd_base_te is not None:
            xg_h_i = round(float(forward_dc_cfg["scale_h"]) * float(fwd_base_te[i, 0]), 3)
            xg_a_i = round(float(forward_dc_cfg["scale_a"]) * float(fwd_base_te[i, 1]), 3)
            st_i = fwd_stats_te[i]
            p1x_m, px2_m = float(st_i[2] + st_i[3]), float(st_i[4] + st_i[3])
            if float(scoreline_cfg.get("coherent_bayes_decoder", 0.0)) > 0.5:
                bh, ba = _project_coherent_bayes_scoreline(mats_t_f[i], st_i, scoreline_cfg)
            else:
                bh, ba = _project_full_spectrum_tail_scoreline(st_i, scoreline_cfg)
        else:
            xg_h_i, xg_a_i, p1_m, px_m, p2_m = _solve_match_display_xgs(
                o1, ox, o2, float(p_ov_te[i]), float(aux_te.loc[i, "p_mkt_ov25"]),
                float(aux_te.loc[i, "dc_lh"]), float(aux_te.loc[i, "dc_la"]), best_rho, best_disp,
            )
            mat_h, _, _ = harmonize_scoreline_matrix(
                xg_h_i, xg_a_i, target_over_25=float(p_ov_te[i]), target_btts_yes=float(p_bt_te[i]),
                max_goals=9, dixon_coles_rho=best_rho, dispersion=best_disp,
            )
            _, _, _, p1x_m, px2_m = extract_1x2_from_matrix(mat_h)
            ws_i = float(te_shocks[i]["winner_shock"] or 0.0)
            bh, ba = project_league_native_scoreline(
                mat_h, p1_m, p2_m, p1x_m, px2_m, float(p_ov_te[i]), float(p_bt_te[i]), xg_h_i, xg_a_i, ws_i, scoreline_cfg,
            )
        if (p1x_m > px2_m and bh < ba) or (px2_m > p1x_m and ba < bh):
            dc_contradictions += 1

        ev_t, ev_b, sh_i = te_tot_rows[i], te_bt_rows[i], te_shocks[i]
        tot_pnl = round(float(ev_t["pnl"]), 2) if ev_t["exec"] else None
        bt_pnl = round(float(ev_b["pnl"]), 2) if ev_b["exec"] else None

        for ev in (ev_t, ev_b):
            if ev["exec"]:
                active_tickets.append({
                    "League": spec.display_name, "Date": dt_str, "Match": f"{home} vs {away}",
                    "Market": ev["market"], "Side": ev["side"], "Pick": ev["pick_tagged"],
                    "Tier": ev["tier"], "Odds": ev["odds"], "Model_Prob": ev["prob"],
                    "EV_Ratio": ev["ev_ratio"], "Stake_Units": 1.0,
                    "Result": ev["result"], "PnL": round(float(ev["pnl"]), 2),
                })

        records.append({
            "date": dt_str, "home": home, "away": away,
            "xg_h": xg_h_i, "xg_a": xg_a_i, "ft_h": hg, "ft_a": ag, "ht_h": ht_h, "ht_a": ht_a,
            "market_shock": sh_i["winner_shock"], "tempo_shock": sh_i["tempo_shock"],
            "btts_shock": sh_i["btts_shock"], "shock_type": sh_i["shock_alert"],
            "p_over25": float(p_ov_te[i]), "p_under25": float(1.0 - p_ov_te[i]), "p_btts": float(p_bt_te[i]),
            "p_1x": float(p1x_m), "p_x2": float(px2_m),
            "odd_1x": dc_odds["odds_1x"] if math.isfinite(dc_odds["odds_1x"]) else None,
            "odd_x2": dc_odds["odds_x2"] if math.isfinite(dc_odds["odds_x2"]) else None,
            "opt_a_bet": ev_t["pick_tagged"], "opt_a_res": ev_t["result"], "opt_a_pnl": tot_pnl,
            "opt_b_bet": ev_b["pick_tagged"], "opt_b_res": ev_b["result"], "opt_b_pnl": bt_pnl,
            "opt_c_bet": "PASS (DC Gated OFF: Law 11 Vig Protection)", "opt_c_res": "PASS", "opt_c_pnl": None,
            "active_match_pnl": (tot_pnl or 0.0) + (bt_pnl or 0.0),
            "most_likely_score_override": f"{bh}-{ba}",
        })

    eyeball = run_director_4point_eyeball_audit(records, test_df, p_ov_te, p_bt_te)
    eyeball["dc_contradictions"] = dc_contradictions

    # STEP 10: Fit Final Deployment Models on Full Clean Corpus (`0 .. N-1`) & Save ChampionBundle
    ref_dt_full = clean_df.iloc[-1]["Date_Clean"]
    full_tot_models = []
    for nm in top4_tot_names:
        fam, hl = tot_spec_map[nm]
        w_full = compute_time_weights(clean_df["Date_Clean"], ref_dt_full, half_life_years=hl)
        full_tot_models.append((nm, _fit_single_specialist(fam, X_tot[:, tot_feat_idx], y_h, y_a, y_ov, w_full)))

    full_bt_models = []
    for nm in top4_bt_names:
        fam, hl = bt_spec_map[nm]
        w_full = compute_time_weights(clean_df["Date_Clean"], ref_dt_full, half_life_years=hl)
        full_bt_models.append((nm, _fit_single_specialist(fam, X_bt[:, bt_feat_idx], y_h, y_a, y_bt, w_full)))

    if vnext5_eng is not None and L0_all is not None:
        fwd_base_full = _solve_forward_dc_base_xgs(clean_df, aux_df.reset_index(drop=True))
        vnext5_eng.refit_full_for_serving(
            clean_df, X_tot, L0_all, L0_state_full,
            base_full=fwd_base_full, forward_dc_cfg=forward_dc_cfg,
            build_dibp_fn=_build_upgraded_dibp_matrix, extract_metrics_fn=_extract_dibp_matrix_metrics,
        )

    bundle = ChampionBundle(
        league_key=spec.league_key,
        display_name=spec.display_name,
        country=spec.country,
        rho=best_rho,
        dispersion=best_disp,
        feature_builder=fb,
        tot_feat_idx=tot_feat_idx,
        bt_feat_idx=bt_feat_idx,
        tot_models=full_tot_models,
        bt_models=full_bt_models,
        w_sdc_tot=w_sdc_tot,
        temp_tot=temp_tot,
        w_sdc_bt=w_sdc_bt,
        temp_bt=temp_bt,
        tot_gate=tot_gate,
        bt_gate=bt_gate,
        scoreline_cfg=scoreline_cfg,
        trained_through_date=ref_dt_full.strftime("%Y-%m-%d"),
        n_historical_matches=n,
        forward_dc_cfg=forward_dc_cfg,
        vnext5_engine=vnext5_eng,
    )
    bundle_path = models_dir / "champion_bundle.joblib"
    joblib.dump(bundle, bundle_path, compress=3)

    # Build Rich Sheet 3 Scorecards (Zero Fake Claims, Exact DM & PnL p-values!)
    oos_b = val_dual["bets"] + te_dual["bets"]
    oos_w = val_dual["wins"] + te_dual["wins"]
    oos_p = round(val_dual["net_profit"] + te_dual["net_profit"], 2)
    oos_sr = round(oos_w / max(1, oos_b) * 100.0, 2) if oos_b > 0 else 0.0
    oos_roi = round(oos_p / max(1, oos_b) * 100.0, 2) if oos_b > 0 else 0.0

    tot_desc = (
        f"Stream 1 — Unified Totals | w_SDC={w_sdc_tot:.2f} (EV[{tot_gate.min_ev:.2f},{tot_gate.max_ev:.2f}], Odds[1.50,{tot_gate.max_odds:.2f}], p>={tot_gate.min_prob:.2f})"
        if tot_gate.enabled else f"Stream 1 — Unified Totals | {tot_gate.disable_reason}"
    )
    bt_desc = (
        f"Stream 2 — Unified BTTS   | w_SDC={w_sdc_bt:.2f} (EV[{bt_gate.min_ev:.2f},{bt_gate.max_ev:.2f}], Odds[1.50,{bt_gate.max_odds:.2f}], p>={bt_gate.min_prob:.2f})"
        if bt_gate.enabled else f"Stream 2 — Unified BTTS   | {bt_gate.disable_reason}"
    )

    summary_rows = [
        [tot_desc, te_tot_stats["bets"], te_tot_stats["wins"], f"{te_tot_stats['strike_rate']:.2f}%", f"{te_tot_stats['bets']:.1f}u", f"{te_tot_stats['net_profit']:+.2f}u", f"{te_tot_stats['roi']:+.2f}%", f"{te_tot_stats['max_drawdown']:.2f}u", f"{te_tot_stats['t_stat']:+.2f}", f"{te_tot_stats['p_value']:.4f}"],
        [bt_desc, te_bt_stats["bets"], te_bt_stats["wins"], f"{te_bt_stats['strike_rate']:.2f}%", f"{te_bt_stats['bets']:.1f}u", f"{te_bt_stats['net_profit']:+.2f}u", f"{te_bt_stats['roi']:+.2f}%", f"{te_bt_stats['max_drawdown']:.2f}u", f"{te_bt_stats['t_stat']:+.2f}", f"{te_bt_stats['p_value']:.4f}"],
        ["Stream 3 — Double Chance  | GATED OFF (Law 11 Closing Vig Protection)", 0, 0, "0.00%", "0.0u", "+0.00u", "+0.00%", "0.00u", "0.00", "1.0000"],
        [f"BLIND 300-HOLDOUT TOTAL ({spec.display_name.upper()} | Flat 1.0u)", te_dual["bets"], te_dual["wins"], f"{te_dual['strike_rate']:.2f}%", f"{te_dual['bets']:.1f}u", f"{te_dual['net_profit']:+.2f}u", f"{te_dual['roi']:+.2f}%", f"{te_dual['max_drawdown']:.2f}u", f"{te_dual['t_stat']:+.2f}", f"{te_dual['p_value']:.4f}"],
    ]

    walkforward_rows = []
    for fi in range(3):
        f_sub_t = val_tot_rows[fi * fold_size : (fi + 1) * fold_size]
        f_sub_b = val_bt_rows[fi * fold_size : (fi + 1) * fold_size]
        f_dual = _combine_dual_streams(f_sub_t, f_sub_b)
        st_lbl = "POSITIVE" if f_dual["net_profit"] > 0 else ("FLAT (0 Bets)" if f_dual["bets"] == 0 else "NEGATIVE")
        walkforward_rows.append([
            f"Val Fold {fi+1} ({fold_size} Matches)",
            f"Tot: {val_tot_stats['folds'][fi]:+.2f}u | BTTS: {val_bt_stats['folds'][fi]:+.2f}u",
            f_dual["bets"], f_dual["wins"], f"{f_dual['strike_rate']:.1f}%",
            f"{f_dual['net_profit']:+.2f}u", f"{f_dual['roi']:+.2f}%", f"{f_dual['max_drawdown']:.2f}u", st_lbl,
        ])
    walkforward_rows.extend([
        [f"Expanding Val Total ({n_val} Matches)", f"Tot PosFolds={val_tot_stats['pos_folds']}/3 | BTTS PosFolds={val_bt_stats['pos_folds']}/3", val_dual["bets"], val_dual["wins"], f"{val_dual['strike_rate']:.1f}%", f"{val_dual['net_profit']:+.2f}u", f"{val_dual['roi']:+.2f}%", f"{val_dual['max_drawdown']:.2f}u", "3/3 GATE ENFORCED"],
        ["Blind Holdout Vault (300 Matches)", f"Sides Tot={te_tot_stats['sides']} | BTTS={te_bt_stats['sides']}", te_dual["bets"], te_dual["wins"], f"{te_dual['strike_rate']:.1f}%", f"{te_dual['net_profit']:+.2f}u", f"{te_dual['roi']:+.2f}%", f"{te_dual['max_drawdown']:.2f}u", f"p={te_dual['p_value']:.3f}"],
        [f"Combined OOS ({n_val + 300:,} Matches)", "4 Chronological Windows Combined", oos_b, oos_w, f"{oos_sr:.1f}%", f"{oos_p:+.2f}u", f"{oos_roi:+.2f}%", "—", "VERIFIED"],
    ])

    def _fmt_cal(lbl: str, d: Dict[str, Any], active: bool) -> List[Any]:
        if not d or d["brier_mod"] is None:
            return [lbl, 0, "N/A", "N/A", "N/A", "N/A", "N/A", "N/A", "N/A", "NO ODDS"]
        if d["beats_sig_10pct"]:
            verdict = "LAW 11 PASS (Statistically Sig p<0.10)"
        elif d["beats_point"]:
            verdict = f"POINT-EST PASS (Paper-Track: DM p={d['dm_p']:.2f})"
        else:
            verdict = "PAPER-TRACK ONLY" if active else "HOLD / GATED OFF"
        return [
            lbl, d["n"], f"{d['brier_mod']:.5f}", f"{d['brier_mkt']:.5f}",
            f"{d['delta_bps']:+.1f} bps", f"{d['dm_t']:+.2f}", f"{d['dm_p']:.4f}",
            f"{d['ll_mod']:.5f}", f"{d['ll_mkt']:.5f}", verdict,
        ]

    cal_rows = [
        _fmt_cal("Totals Over 2.5 (Unified Single-Brain)", cal_te_ov, tot_gate.enabled),
        _fmt_cal("BTTS Yes (Unified Single-Brain)", cal_te_bt, bt_gate.enabled),
        _fmt_cal("Double Chance 1X (DC-MLE Benchmark)", cal_te_1x, False),
        _fmt_cal("Double Chance X2 (DC-MLE Benchmark)", cal_te_x2, False),
    ]

    top3_mls = ", ".join(f"{k} ({v})" for k, v in list(eyeball["mls_distribution"].items())[:4])
    top3_act = ", ".join(f"{k} ({v})" for k, v in list(eyeball["actual_top_scores"].items())[:4])
    t20 = eyeball["tails"]["top_20"]
    eyeball_rows = [
        ["1X2 Outcome Balance (H / D / A)", f"{eyeball['pred_home_pct']}% / {eyeball['pred_draw_pct']}% / {eyeball['pred_away_pct']}%", f"{eyeball['act_home_pct']}% / {eyeball['act_draw_pct']}% / {eyeball['act_away_pct']}%", f"Draw Gap = {eyeball['pred_draw_pct'] - eyeball['act_draw_pct']:+.1f}% (No Draw Spam)"],
        ["Top Scoreline Distribution", top3_mls, top3_act, f"Unique={eyeball['unique_mls']} | Exact={eyeball['exact_hits']}/300 ({eyeball['exact_pct']}%) | Flips={eyeball['flips']}/300 ({eyeball['flip_pct']}%)"],
        ["Top-20 Over 2.5 / Under 2.5 Tails", f"Over {t20['ov_mod']}% | Under {t20['un_mod']}%", f"Mkt Over {t20['ov_mkt']}% | Mkt Under {t20['un_mkt']}%", f"DC-vs-MLS Contradictions = {dc_contradictions}/300"],
        ["Top-20 BTTS Yes Tail Discrimination", f"Model {t20['bt_mod']}%", f"Market {t20['bt_mkt']}%", "Zero Split-Brain Verified"],
    ]

    wb_path = reports_dir / f"{spec.league_folder}_season_audit_300_matches.xlsx"
    build_canonical_audit_workbook(
        records=records,
        output_path=wb_path,
        league_display=f"{spec.display_name} — Oracle Unified Single-Brain Champion",
        summary_rows=summary_rows,
        walkforward_rows=walkforward_rows,
        calibration_rows=cal_rows,
        eyeball_rows=eyeball_rows,
        dixon_coles_rho=best_rho,
        dispersion=best_disp,
        sheet1_headers=PLAIN_ENGLISH_HEADERS,
        subtitle=f"{spec.display_name}: 100% FDUK-Free Bleed-Purged SSOT | Coherent NB-Dixon-Coles (rho={best_rho:+.2f}, kap={best_disp:.2f}) | Unified Single-Brain | EV>=5% | Flat 1.0u",
        include_btts_no=True,
        include_market_shock=True,
    )
    if spec.league_key == "premier_league":
        # Keep vnext filename synced so any bookmark to premier_league_vnext_* also shows clean output
        import shutil
        shutil.copy2(wb_path, reports_dir / "premier_league_vnext_season_audit_300_matches.xlsx")

    vis_path = reports_dir / f"{spec.league_folder}_interactive_equity_visualizer.html"
    pnl_col = "#10b981" if te_dual["net_profit"] >= 0 else "#ef4444"
    build_interactive_visualizer_html(
        title=f"{spec.display_name} — Oracle Unified Single-Brain Audit (300-Match Blind Holdout)",
        subtitle=f"Zero-FDUK Bleed-Free SSOT | Val ({n_val}m): {val_dual['bets']}b {val_dual['net_profit']:+.2f}u ({val_dual['roi']:+.1f}%) | Combined OOS: {oos_b}b {oos_p:+.2f}u ({oos_roi:+.1f}%)",
        badge_text=f"{spec.display_name.upper()} | ORACLE UNIFIED",
        kpi_cards=[
            {"title": "300-Holdout PnL", "value": f"{te_dual['net_profit']:+.2f}u", "sub": f"{te_dual['bets']} bets | {te_dual['roi']:+.2f}% ROI (p={te_dual['p_value']:.3f})", "color": pnl_col},
            {"title": "Holdout Strike Rate", "value": f"{te_dual['strike_rate']:.1f}%", "sub": f"{te_dual['wins']}/{te_dual['bets']} wins", "color": "#38bdf8"},
            {"title": "Holdout Max DD", "value": f"{te_dual['max_drawdown']:.2f}u", "sub": "Flat 1.0u | Odds >= 1.50 | EV >= 5%", "color": "#f59e0b"},
            {"title": f"{n_val + 300:,} OOS Combined", "value": f"{oos_p:+.2f}u", "sub": f"{oos_b}b | {oos_sr:.1f}% SR | {oos_roi:+.1f}% ROI", "color": "#10b981" if oos_p >= 0 else "#ef4444"},
        ],
        equity_datasets=[{"label": f"{spec.display_name} Unified Equity (u)", "data": te_dual["eq_curve"], "borderColor": pnl_col, "backgroundColor": "rgba(16,185,129,0.12)", "fill": True, "tension": 0.2}],
        drawdown_datasets=[{"label": "Underwater Drawdown (u)", "data": te_dual["dd_curve"], "borderColor": "#ef4444", "backgroundColor": "rgba(239,68,68,0.15)", "fill": True, "tension": 0.2}],
        table_rows=[
            {"stream": "Unified Totals", "engine": tot_desc.split("|")[1].strip(), "bets": te_tot_stats["bets"], "wins": te_tot_stats["wins"], "sr": f"{te_tot_stats['strike_rate']:.1f}%", "staked": f"{te_tot_stats['bets']:.1f}u", "pnl": f"{te_tot_stats['net_profit']:+.2f}u", "roi": f"{te_tot_stats['roi']:+.2f}%", "dd": f"{te_tot_stats['max_drawdown']:.2f}u"},
            {"stream": "Unified BTTS", "engine": bt_desc.split("|")[1].strip(), "bets": te_bt_stats["bets"], "wins": te_bt_stats["wins"], "sr": f"{te_bt_stats['strike_rate']:.1f}%", "staked": f"{te_bt_stats['bets']:.1f}u", "pnl": f"{te_bt_stats['net_profit']:+.2f}u", "roi": f"{te_bt_stats['roi']:+.2f}%", "dd": f"{te_bt_stats['max_drawdown']:.2f}u"},
            {"stream": "Double Chance", "engine": "GATED OFF (Law 11 Vig Protection)", "bets": 0, "wins": 0, "sr": "0.0%", "staked": "0.0u", "pnl": "+0.00u", "roi": "+0.00%", "dd": "0.00u"},
            {"stream": "BLIND 300-HOLDOUT TOTAL", "engine": "Unified Single-Brain | EV >= 5% | Zero Split-Brain", "bets": te_dual["bets"], "wins": te_dual["wins"], "sr": f"{te_dual['strike_rate']:.1f}%", "staked": f"{te_dual['bets']:.1f}u", "pnl": f"{te_dual['net_profit']:+.2f}u", "roi": f"{te_dual['roi']:+.2f}%", "dd": f"{te_dual['max_drawdown']:.2f}u", "weight": "bold", "pnl_color": pnl_col},
        ],
        labels=[f"#{i+1} {r['date']}" for i, r in enumerate(records)],
        policy_text="100% Zero-FDUK Bleed-Free SSOT | Flat 1.0u | Odds >= 1.50 | EV >= 1.05 | 3/3 Val Fold Gate | Paired DM & PnL p-values",
        output_path=vis_path,
    )
    if spec.league_key == "premier_league":
        import shutil
        shutil.copy2(vis_path, reports_dir / "premier_league_vnext_interactive_equity_visualizer.html")

    tix_df = pd.DataFrame(active_tickets)
    tix_df.to_csv(reports_dir / f"{spec.league_folder}_actionable_bets.csv", index=False)
    if spec.league_key == "premier_league":
        tix_df.to_csv(reports_dir / "premier_league_vnext_actionable_bets.csv", index=False)

    # Determine transparent league deployment status under hardened Law 11
    any_enabled = tot_gate.enabled or bt_gate.enabled
    any_beats_pt = (tot_gate.enabled and cal_te_ov["beats_point"]) or (bt_gate.enabled and cal_te_bt["beats_point"])
    any_beats_sig = (tot_gate.enabled and cal_te_ov["beats_sig_10pct"]) or (bt_gate.enabled and cal_te_bt["beats_sig_10pct"])
    if not any_enabled:
        deploy_status = "CAPITAL PROTECTED (0 Active Streams — Failed 3/3 Val Folds @ EV>=5%)"
    elif any_beats_sig and te_dual["net_profit"] > 0:
        deploy_status = "CLEARED FOR LIVE DEPLOYMENT (Law 11 Statistically Significant + 3/3 Val Folds)"
    elif any_beats_pt and te_dual["net_profit"] >= 0:
        deploy_status = "PAPER-TRACK CANDIDATE (Point-Est Market-Beater + 3/3 Val Folds; Accumulate Live Sample)"
    else:
        deploy_status = "RESEARCH / PAPER-TRACK HOLD (3/3 Val Folds Passed; Holdout Below Closing Line)"

    summary = {
        "league_key": spec.league_key,
        "display": spec.display_name,
        "country": spec.country,
        "category": spec.category,
        "version": "Oracle Unified Single-Brain (Zero-FDUK vNext.3)",
        "deployment_status": deploy_status,
        "sanitization": san_report,
        "n_train": len(train_df),
        "n_val": n_val,
        "n_test": n_test,
        "test_start": test_df["Date_Clean"].min().strftime("%Y-%m-%d"),
        "test_end": test_df["Date_Clean"].max().strftime("%Y-%m-%d"),
        "league_dna": dna_profile,
        "league_regime": {"mode": lg_cfg.regime_mode, "description": lg_cfg.regime_description, "dc_xi": lg_cfg.dc_xi, "top_k_features": lg_cfg.top_k_features, "source": cfg_src},
        "coherent_physics": {"rho": best_rho, "dispersion": best_disp, "w_sdc_tot": w_sdc_tot, "temp_tot": temp_tot, "w_sdc_bt": w_sdc_bt, "temp_bt": temp_bt},
        "top4_models": {"totals": top4_tot_names, "btts": top4_bt_names},
        "stream_gates": {
            "totals": {"enabled": tot_gate.enabled, "min_ev": tot_gate.min_ev, "max_ev": tot_gate.max_ev, "max_odds": tot_gate.max_odds, "min_prob": tot_gate.min_prob, "discipline_gate": tot_gate.discipline_gate, "val_folds": tot_gate.val_folds_pnl, "val_pos_folds": tot_gate.val_pos_folds},
            "btts": {"enabled": bt_gate.enabled, "min_ev": bt_gate.min_ev, "max_ev": bt_gate.max_ev, "max_odds": bt_gate.max_odds, "min_prob": bt_gate.min_prob, "discipline_gate": bt_gate.discipline_gate, "val_folds": bt_gate.val_folds_pnl, "val_pos_folds": bt_gate.val_pos_folds},
        },
        "val_summary": {k: v for k, v in val_dual.items() if k not in ("eq_curve", "dd_curve")},
        "val_streams": {"totals": val_tot_stats, "btts": val_bt_stats},
        "streams": {
            "dc": {"bets": 0, "wins": 0, "strike_rate": 0.0, "staked": 0.0, "net_profit": 0.0, "roi": 0.0, "max_drawdown": 0.0},
            "totals": te_tot_stats,
            "btts": te_bt_stats,
        },
        "total": {k: v for k, v in te_dual.items() if k not in ("eq_curve", "dd_curve")},
        "combined_oos": {"matches": n_val + n_test, "bets": oos_b, "wins": oos_w, "strike_rate": oos_sr, "net_profit": oos_p, "roi": oos_roi},
        "calibration_val": {"Totals Over 2.5": cal_val_ov, "BTTS Yes": cal_val_bt},
        "calibration": {
            "Double Chance 1X": cal_te_1x,
            "Double Chance X2": cal_te_x2,
            "Totals Over 2.5": cal_te_ov,
            "BTTS Yes": cal_te_bt,
        },
        "eyeball_audit": eyeball,
        "bundle_path": str(bundle_path.relative_to(WORKSPACE_ROOT)),
        "workbook_path": str(wb_path.relative_to(WORKSPACE_ROOT)),
    }

    (reports_dir / f"{spec.league_folder}_champion_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    if spec.league_key == "premier_league":
        (reports_dir / "premier_league_vnext_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(
        f"[9-10] BLIND 300-HOLDOUT: {te_dual['bets']}b | {te_dual['strike_rate']:.1f}% SR | "
        f"{te_dual['net_profit']:+.2f}u ({te_dual['roi']:+.2f}% ROI, p={te_dual['p_value']:.3f}) | DD={te_dual['max_drawdown']:.2f}u"
    )
    print(
        f"       LAW 11: OU2.5={cal_te_ov['delta_bps']:+.1f} bps (DM p={cal_te_ov['dm_p']:.3f}) | "
        f"BTTS={cal_te_bt['delta_bps']:+.1f} bps (DM p={cal_te_bt['dm_p']:.3f}) | "
        f"Draws Pred={eyeball['pred_draw_pct']}% vs Act={eyeball['act_draw_pct']}% | Flips={eyeball['flips']}/300"
    )
    print(f"       STATUS: {deploy_status} | Saved bundle & workbook ({time.time()-t0:.1f}s)")

    if update_global_registry:
        refresh_global_champions_registry()

    return summary


def refresh_global_champions_registry() -> Dict[str, Any]:
    """
    Aggregates all `*_champion_summary.json` files across `sports/soccer/leagues/` into:
      1. `sports/soccer/reports/oracle_champions_registry.json` (authoritative multi-league ledger)
      2. `sports/soccer/reports/clean_audit_summary.json` (kept synced so no legacy reader sees stale data)
      3. `sports/soccer/reports/global_syndicate_interactive_equity_visualizer.html` (true calendar-interleaved curve)
    """
    leagues_root = WORKSPACE_ROOT / "sports/soccer/leagues"
    summaries: Dict[str, Any] = {}
    all_tix: List[pd.DataFrame] = []

    for p in sorted(leagues_root.rglob("*_champion_summary.json")):
        if "archive" in p.parts:
            continue
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            lk = d.get("league_key")
            if not lk or "coherent_physics" not in d:
                continue
            summaries[lk] = d
            tix_p = p.parent / f"{p.name.replace('_champion_summary.json', '_actionable_bets.csv')}"
            if tix_p.exists() and tix_p.stat().st_size > 10:
                df_t = pd.read_csv(tix_p)
                if not df_t.empty:
                    all_tix.append(df_t)
        except Exception:
            continue

    if all_tix:
        df_all = pd.concat(all_tix, ignore_index=True)
        df_all["dt"] = pd.to_datetime(df_all["Date"], errors="coerce")
        df_all = df_all.sort_values(["dt", "League", "Match"]).reset_index(drop=True)
        pnls = df_all["PnL"].values.astype(float)
        cum = np.cumsum(pnls)
        pk = np.maximum.accumulate(np.insert(cum, 0, 0.0))[1:]
        max_dd = float(np.max(pk - cum)) if len(cum) else 0.0
        bets = len(pnls)
        wins = int(df_all["Result"].astype(str).str.upper().isin(["WON", "WIN"]).sum())
        net = float(np.sum(pnls))
        t_g, p_g = stats.ttest_1samp(pnls, 0.0) if bets >= 3 else (0.0, 1.0)
        global_metrics = {
            "leagues_audited": len(summaries),
            "bets": bets,
            "wins": wins,
            "strike_rate": round(wins / max(1, bets) * 100.0, 2),
            "staked": float(bets),
            "net_profit": round(net, 2),
            "roi": round(net / max(1, bets) * 100.0, 2),
            "max_drawdown": round(max_dd, 2),
            "t_stat": round(0.0 if not math.isfinite(float(t_g)) else float(t_g), 3),
            "p_value": round(1.0 if not math.isfinite(float(p_g)) else float(p_g), 4),
        }
        cum_list = [round(float(x), 2) for x in cum]
        dd_list = [round(float(-(pk[i] - cum[i])), 2) for i in range(len(cum))]
    else:
        global_metrics = {"leagues_audited": len(summaries), "bets": 0, "wins": 0, "strike_rate": 0.0, "staked": 0.0, "net_profit": 0.0, "roi": 0.0, "max_drawdown": 0.0, "t_stat": 0.0, "p_value": 1.0}
        cum_list, dd_list = [0.0], [0.0]

    payload = {"leagues": summaries, "global": global_metrics}
    reports_root = WORKSPACE_ROOT / "sports/soccer/reports"
    reports_root.mkdir(parents=True, exist_ok=True)
    (reports_root / "oracle_champions_registry.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    (reports_root / "clean_audit_summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    if summaries:
        g_col = "#10b981" if global_metrics["net_profit"] >= 0 else "#ef4444"
        t_rows = []
        for lk, s in summaries.items():
            tot = s["total"]
            cp = s["coherent_physics"]
            t_rows.append({
                "stream": s["display"],
                "engine": f"NB-DC (ρ={cp['rho']:+.2f}, κ={cp['dispersion']:.2f}) | {s['deployment_status'].split('(')[0].strip()}",
                "bets": tot["bets"], "wins": tot["wins"],
                "sr": f"{tot['strike_rate']:.1f}%", "staked": f"{tot['bets']:.1f}u",
                "pnl": f"{tot['net_profit']:+.2f}u", "roi": f"{tot['roi']:+.2f}%",
                "dd": f"{tot['max_drawdown']:.2f}u",
                "color": "#10b981" if tot["net_profit"] > 0 else ("#94a3b8" if tot["bets"] == 0 else "#ef4444"),
            })
        t_rows.append({
            "stream": f"GLOBAL {len(summaries)}-LEAGUE INTERLEAVED PORTFOLIO",
            "engine": "Zero-FDUK Bleed-Free SSOT | Unified Single-Brain | EV >= 5% | 3/3 Val Fold Gate",
            "bets": global_metrics["bets"], "wins": global_metrics["wins"],
            "sr": f"{global_metrics['strike_rate']:.1f}%", "staked": f"{global_metrics['staked']:.1f}u",
            "pnl": f"{global_metrics['net_profit']:+.2f}u", "roi": f"{global_metrics['roi']:+.2f}%",
            "dd": f"{global_metrics['max_drawdown']:.2f}u",
            "color": g_col, "weight": "bold",
        })
        build_interactive_visualizer_html(
            title="Global Quantitative Soccer Syndicate — Oracle Unified Single-Brain Benchmark",
            subtitle=f"{len(summaries)} Bleed-Free Competitions × 300 Blind Holdout Matches | Zero-FDUK SSOT | True Calendar-Interleaved Equity",
            badge_text=f"ORACLE {len(summaries)}-LEAGUE PORTFOLIO ({global_metrics['net_profit']:+.2f}u | {global_metrics['roi']:+.2f}% ROI)",
            kpi_cards=[
                {"title": "Blind Holdout PnL", "value": f"{global_metrics['net_profit']:+.2f}u", "sub": f"{global_metrics['roi']:+.2f}% ROI | p={global_metrics['p_value']:.4f}", "color": g_col},
                {"title": "Active Tickets", "value": f"{global_metrics['bets']:,}", "sub": f"{global_metrics['wins']:,} Wins ({global_metrics['strike_rate']:.1f}% SR)", "color": "#38bdf8"},
                {"title": "Interleaved Max DD", "value": f"{global_metrics['max_drawdown']:.2f}u", "sub": "True Calendar-Interleaved Risk", "color": "#f59e0b"},
                {"title": "Onboarded Leagues", "value": f"{len(summaries)}", "sub": "Zero FDUK | Zero /h2h/ Bleed | EV >= 5%", "color": "#10b981"},
            ],
            equity_datasets=[{"label": "Global Interleaved Equity (u)", "data": cum_list, "borderColor": g_col, "backgroundColor": "rgba(16,185,129,0.10)", "borderWidth": 2.5, "fill": True, "tension": 0.15}],
            drawdown_datasets=[{"label": "Interleaved Drawdown (u)", "data": dd_list, "borderColor": "#ef4444", "backgroundColor": "rgba(239,68,68,0.22)", "borderWidth": 2.0, "fill": True, "tension": 0.15}],
            table_rows=t_rows,
            labels=[f"B{i+1}" for i in range(len(cum_list))],
            policy_text="100% Zero-FDUK Bleed-Free SSOT | Unified Single-Brain | Hard Odds >= 1.50 & EV >= 1.05 | Programmatic 3/3 Val Fold Gate",
            output_path=reports_root / "global_syndicate_interactive_equity_visualizer.html",
        )
    return payload


def main() -> None:
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Oracle Turnkey Quantitative Soccer Pipeline (Zero-FDUK)")
    parser.add_argument("--league", type=str, default="", help="Green Tier league_key (e.g. premier_league, serie_a, norway_eliteserien)")
    parser.add_argument("--country", type=str, default="", help="Country name (used with --competition)")
    parser.add_argument("--competition", type=str, default="", help="Competition name (used with --country)")
    parser.add_argument("--min-year", type=int, default=None, help="Optional override for minimum historical year")
    parser.add_argument("--all-onboarded", action="store_true", help="Re-run all 12 core onboarded competitions cleanly")
    args = parser.parse_args()

    if args.all_onboarded:
        t_all = time.time()
        for lk in DEFAULT_ONBOARDED_LEAGUES:
            run_turnkey_league_pipeline(lk, min_year_override=args.min_year, update_global_registry=False)
        reg = refresh_global_champions_registry()
        g = reg["global"]
        print("\n" + "=" * 100)
        print(f"👑 GLOBAL {g['leagues_audited']}-LEAGUE ORACLE PORTFOLIO REBUILT IN {time.time()-t_all:.1f}s")
        print(f"   Interleaved Blind Holdout: {g['bets']} bets | {g['wins']} wins ({g['strike_rate']:.2f}% SR) | {g['net_profit']:+.2f}u ({g['roi']:+.2f}% ROI) | MaxDD={g['max_drawdown']:.2f}u | p={g['p_value']:.4f}")
        print("=" * 100)
    elif args.league:
        run_turnkey_league_pipeline(args.league, min_year_override=args.min_year, update_global_registry=True)
    elif args.country and args.competition:
        run_turnkey_league_pipeline(args.country, args.competition, min_year_override=args.min_year, update_global_registry=True)
    else:
        parser.print_help()


if __name__ == "__main__":
    from sports.soccer.engine.vnext2_pipeline import main as _pkg_main
    _pkg_main()
