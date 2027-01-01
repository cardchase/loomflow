"""
Per-League Custom Regime & Encyclopedia Model Plugin — UEFA CONFERENCE LEAGUE
=============================================================================
Physical DNA:
  - Extreme cross-border skill disparity across 50+ UEFA associations, softer retail
    market efficiency, heavy-tail blowouts, and high scoring variance.
  - Upgraded to Oracle vNext.5 (3-Head + 5-Model Consensus + IPFP + L2 Coherent Bayes).
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="continental_mismatch",
    regime_description="UEFA Conference League Extreme Cross-Border Disparity & Soft-Market Regime",
    dc_xi=0.0024,
    top_k_features=46,
    tot_model_specs=[
        ("MLPNet-Med", "mlp_net", 2.4),
        ("HurdleGLM-Slow", "hurdle", 3.0),
        ("ETBin-Slow", "et", 3.0),
        ("XGBPois-Slow", "xgbp", 2.8),
        ("ENetLogit-Slow", "enet", 3.0),
        ("LGBPois-Fast", "lgbp", 1.3),
        ("CatBin-Med", "catb", 2.2),
        ("RFBin-Slow", "rf", 3.0),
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
    vnext5_min_w_dibp=1.0,
    notes="Oracle vNext.5 UEFA Conference League: Cross-Border Disparity + 3-Head/5-Model Consensus + L2 Coherent Bayes.",
)
