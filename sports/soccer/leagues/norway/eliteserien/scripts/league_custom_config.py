"""
Per-League Custom Regime & Encyclopedia Model Plugin — NORWAY ELITESERIEN
=========================================================================
Physical DNA:
  - Artificial turf pitches across high-latitude / Arctic Circle venues (fast ball skid,
    elevated shot velocity, ~3.0+ goals/match, high bilateral transition variance).
  - Strong Apr-May spring cold start vs. Aug-Oct late-summer scoring surge.
  - Fast recency decay (`dc_xi = 0.0023`, `hl_fast = 1.0y`) + Karlis-Ntzoufras shared
    tempo shock + Neural MLP / Hurdle / GBDT / ExtraTrees tournament.
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="nordic_turf",
    regime_description="Nordic Artificial-Turf Ball-Skid & High-Latitude Seasonal Surge",
    dc_xi=0.0023,
    top_k_features=44,
    tot_model_specs=[
        ("LGBPois-FastTurf", "lgbp", 1.0),
        ("XGBPois-MedTurf", "xgbp", 2.4),
        ("HurdleGLM-Fast", "hurdle", 1.5),
        ("ETBin-Slow", "et", 3.2),
        ("RFBin-Med", "rf", 2.2),
        ("CatBin-Fast", "catb", 1.4),
        ("MLPNet-Turf", "mlp_net", 2.2),
        ("ENetLogit-Slow", "enet", 2.8),
    ],
    bt_model_specs=[
        ("XGBFact-FastTurf", "xgbf", 1.1),
        ("LGBFact-Slow", "lgbf", 2.8),
        ("ETFact-Slow", "etf", 3.2),
        ("CatBin-Fast", "catb", 1.4),
        ("SVMFact-RBF", "svmf", 2.2),
        ("MLPFact-Turf", "mlpf", 2.2),
        ("LogFact-Fast", "logf", 1.5),
        ("ENetBin-Slow", "enet", 2.8),
    ],
    forward_coherent_dc=True,
    full_spectrum_tail_w_flip=0.0,
    coherent_bayes_decoder=True,
    coherent_bayes_alpha_flip=0.75,
    coherent_bayes_use_l2=True,
    coherent_bayes_w_l2=0.70,
    enable_vnext5=True,
    vnext5_swing_mult=0.56,
    notes="Oracle vNext.5 Norway Eliteserien: Nordic Artificial-Turf + Spring-Autumn Velocity + 3-Head/5-Model Consensus + L2 Coherent Bayes.",
)
