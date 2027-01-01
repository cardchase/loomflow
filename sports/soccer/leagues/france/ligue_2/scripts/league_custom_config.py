"""
Per-League Custom Regime & Encyclopedia Model Plugin — FRANCE LIGUE 2
=====================================================================
Physical & Structural DNA (Verified Zero-FDUK, n=3,505, 2013–2026):
  - 18/20-team Aug–May French Tier-2 winter league with short Trêve Hivernale
    (late Dec to early Jan) and extreme low-block defensive attrition.
  - Ultra-tight scoring environment: avg_goals=2.356, over25=41.4% (58.6% Under 2.5),
    btts=48.1%, 0-1 goals=32.1%, 0-0=10.8%, draw_pct=30.4%, and strong home edge
    (Home Win 42.7% vs Away Win 26.9%, H-A = +15.9%).
  - Modeled on our proven Tier-2 low-block attrition blueprint (Italy Serie B:
    -13.5 / -15.9 bps) with full Oracle vNext.5: Forward-Coherent DIBP-MLE +
    Layer 0 Season-Phase & Table-Stakes + 5-Model Min-Delta Consensus (w_dibp>=0.65) +
    Tightened 0-0 Grind Calibration + Minimum-KL IPFP + Sharp L2 Coherent Bayes.
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="low_block_attrition",
    regime_description="French Ligue 2 Ultra-Low-Block Attrition, High-Draw (30.4%) & 0-0 Grind Regime",
    dc_xi=0.0017,
    top_k_features=50,
    tot_model_specs=[
        ("HurdleGLM-Slow", "hurdle", 3.4),
        ("LGBPois-Slow", "lgbp", 3.5),
        ("XGBPois-Slow", "xgbp", 3.4),
        ("RBFSVM-Slow", "svm_rbf", 3.2),
        ("CatBin-Slow", "catb", 3.0),
        ("ETBin-Slow", "et", 3.5),
        ("RFBin-Slow", "rf", 3.4),
        ("ENetLogit-Slow", "enet", 3.4),
    ],
    bt_model_specs=[
        ("SVMFact-Slow", "svmf", 3.2),
        ("LogFact-Slow", "logf", 3.2),
        ("XGBFact-Slow", "xgbf", 3.4),
        ("LGBFact-Fast", "lgbf", 1.5),
        ("CatBin-Slow", "catb", 3.2),
        ("ETFact-Slow", "etf", 3.5),
        ("MLPFact-Slow", "mlpf", 3.0),
        ("ENetBin-Slow", "enet", 3.4),
    ],
    min_w_sdc=0.65,
    forward_coherent_dc=True,
    full_spectrum_tail_w_flip=0.0,
    coherent_bayes_decoder=True,
    coherent_bayes_alpha_flip=0.65,
    coherent_bayes_use_l2=True,
    coherent_bayes_w_l2=0.70,
    enable_vnext5=True,
    vnext5_swing_mult=0.56,
    notes="Oracle vNext.5 France Ligue 2: Tier-2 Low-Block Attrition (avg 2.36g, 30.4% draws, 10.8% 0-0) + 3-Head/5-Model Consensus + L2 Coherent Bayes.",
)
