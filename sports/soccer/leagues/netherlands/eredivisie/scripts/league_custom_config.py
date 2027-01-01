"""
Per-League Custom Regime & Encyclopedia Model Plugin — NETHERLANDS EREDIVISIE
=============================================================================
Physical DNA:
  - Attacking Dutch total-football tempo (~3.1g/match), youth-academy turnover,
    PSV/Ajax/Feyenoord upper-tail mismatches, and open bilateral transitions.
  - Upgraded to Oracle vNext.5 (3-Head + 5-Model Consensus + IPFP + L2 Coherent Bayes).
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="high_press_open",
    regime_description="Dutch Eredivisie High-Tempo Attacking & Academy-Turnover Regime",
    dc_xi=0.0019,
    top_k_features=48,
    tot_model_specs=[
        ("ENetLogit-Slow", "enet", 3.2),
        ("ETBin-Slow", "et", 3.2),
        ("MLPNet-Med", "mlp_net", 2.4),
        ("HurdleGLM-Slow", "hurdle", 3.2),
        ("LGBPois-Fast", "lgbp", 1.3),
        ("XGBPois-Slow", "xgbp", 3.0),
        ("CatBin-Med", "catb", 2.4),
        ("RFBin-Slow", "rf", 3.0),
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
    notes="Oracle vNext.5 Netherlands Eredivisie: High-Press Open + 3-Head/5-Model Consensus + L2 Coherent Bayes.",
)
