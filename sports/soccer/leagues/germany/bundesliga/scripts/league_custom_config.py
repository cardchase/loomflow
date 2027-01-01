"""
Per-League Custom Regime & Encyclopedia Model Plugin — GERMAN BUNDESLIGA
========================================================================
Physical DNA:
  - High-press Gegenpressing vertical transitions (~3.1g/match, elevated Over 2.5 & BTTS),
    Winterpause (Dec-Jan break) rust/reset, and strong Bayern/Dortmund/Leverkusen upper tails.
  - Upgraded to Oracle vNext.5 (3-Head + 5-Model Consensus + IPFP + L2 Coherent Bayes).
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="high_press_open",
    regime_description="German Bundesliga High-Press Vertical Transition & Winterpause Regime",
    dc_xi=0.0019,
    top_k_features=48,
    tot_model_specs=[
        ("ENetLogit-Slow", "enet", 3.2),
        ("HurdleGLM-Slow", "hurdle", 3.2),
        ("RFBin-Slow", "rf", 3.2),
        ("XGBPois-Slow", "xgbp", 3.0),
        ("LGBPois-Fast", "lgbp", 1.3),
        ("CatBin-Med", "catb", 2.4),
        ("ETBin-Slow", "et", 3.2),
        ("MLPNet-Med", "mlp_net", 2.2),
    ],
    bt_model_specs=[
        ("LGBFact-Slow", "lgbf", 3.2),
        ("XGBFact-Fast", "xgbf", 1.3),
        ("CatBin-Slow", "catb", 3.0),
        ("ETFact-Slow", "etf", 3.2),
        ("SVMFact-Med", "svmf", 2.4),
        ("MLPFact-Med", "mlpf", 2.2),
        ("LogFact-Slow", "logf", 3.0),
        ("ENetBin-Slow", "enet", 3.2),
    ],
    forward_coherent_dc=True,
    full_spectrum_tail_w_flip=0.0,
    coherent_bayes_decoder=True,
    coherent_bayes_alpha_flip=0.80,
    coherent_bayes_use_l2=True,
    coherent_bayes_w_l2=0.70,
    enable_vnext5=True,
    vnext5_swing_mult=0.56,
    notes="Oracle vNext.5 German Bundesliga: High-Press Open + 3-Head/5-Model Consensus + L2 Coherent Bayes.",
)
