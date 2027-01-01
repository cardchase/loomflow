"""
Per-League Custom Regime & Encyclopedia Model Plugin — ITALY SERIE B
====================================================================
Physical DNA:
  - Tier-2 Italian tactical attrition, high draw density, balanced near-even-money
    two-sided Over/Under & BTTS pricing, and strong defensive club persistence.
  - Pairs Hurdle GLMs, RBF-Kernel SVMs, Factorized BTTS classifiers, and Poisson GBDTs.
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="low_block_attrition",
    regime_description="Italian Tier-2 Tactical Attrition & Balanced Two-Sided Regime",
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
    forward_coherent_dc=True,
    full_spectrum_tail_w_flip=0.0,
    coherent_bayes_decoder=True,
    coherent_bayes_alpha_flip=0.65,
    coherent_bayes_use_l2=True,
    coherent_bayes_w_l2=0.70,
    enable_vnext5=True,
    vnext5_swing_mult=0.56,
    notes="Oracle vNext.5 Italy Serie B: Tier-2 Tactical Attrition + 3-Head/5-Model Consensus + L2 Coherent Bayes.",
)
