"""
Per-League Custom Regime & Encyclopedia Model Plugin — UEFA CHAMPIONS LEAGUE
============================================================================
Physical DNA:
  - Cross-border European elite competition with heavy-tail mismatches in league/group
    stage vs razor-tight tactical two-leg knockout ties (fast decay `dc_xi=0.0024`).
  - Upgraded to Oracle vNext.5 (3-Head + 5-Model Consensus + IPFP + L2 Coherent Bayes).
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="continental_mismatch",
    regime_description="UEFA Champions League Cross-Border Heavy-Tail Mismatch & Knockout Regime",
    dc_xi=0.0024,
    top_k_features=46,
    tot_model_specs=[
        ("ENetLogit-Slow", "enet", 3.0),
        ("RFBin-Slow", "rf", 3.0),
        ("HurdleGLM-Slow", "hurdle", 3.0),
        ("XGBPois-Slow", "xgbp", 2.8),
        ("LGBPois-Fast", "lgbp", 1.3),
        ("CatBin-Med", "catb", 2.2),
        ("ETBin-Slow", "et", 3.0),
        ("MLPNet-Med", "mlp_net", 2.2),
    ],
    bt_model_specs=[
        ("LGBFact-Slow", "lgbf", 3.0),
        ("XGBFact-Fast", "xgbf", 1.3),
        ("CatBin-Slow", "catb", 2.8),
        ("ETFact-Slow", "etf", 3.0),
        ("SVMFact-Med", "svmf", 2.4),
        ("MLPFact-Med", "mlpf", 2.2),
        ("LogFact-Slow", "logf", 2.8),
        ("ENetBin-Slow", "enet", 3.0),
    ],
    forward_coherent_dc=True,
    full_spectrum_tail_w_flip=0.0,
    coherent_bayes_decoder=True,
    coherent_bayes_alpha_flip=0.75,
    coherent_bayes_use_l2=True,
    coherent_bayes_w_l2=0.70,
    enable_vnext5=True,
    vnext5_swing_mult=0.56,
    notes="Oracle vNext.5 UEFA Champions League: Continental Mismatch + 3-Head/5-Model Consensus + L2 Coherent Bayes.",
)
