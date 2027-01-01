"""
Per-League Custom Regime & Encyclopedia Model Plugin — JAPAN J1 LEAGUE
======================================================================
Physical DNA:
  - Calendar-year Feb–Dec seasonality, high squad parity, intense July–Aug summer
    humidity fatigue, disciplined tactical spacing, and low-margin outcomes.
  - Upgraded to Oracle vNext.5 (3-Head + 5-Model Consensus + IPFP + L2 Coherent Bayes).
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="east_asia_parity",
    regime_description="Japan J1 Calendar-Year High-Parity & Summer Humidity Regime",
    dc_xi=0.0020,
    top_k_features=46,
    tot_model_specs=[
        ("LGBPois-Slow", "lgbp", 3.0),
        ("HurdleGLM-Slow", "hurdle", 3.0),
        ("XGBPois-Slow", "xgbp", 3.0),
        ("ETBin-Slow", "et", 3.0),
        ("ENetLogit-Slow", "enet", 3.0),
        ("CatBin-Med", "catb", 2.2),
        ("RBFSVM-Med", "svm_rbf", 2.4),
        ("MLPNet-Med", "mlp_net", 2.2),
    ],
    bt_model_specs=[
        ("LGBFact-Slow", "lgbf", 3.0),
        ("XGBFact-Med", "xgbf", 2.2),
        ("ETFact-Slow", "etf", 3.0),
        ("CatBin-Slow", "catb", 3.0),
        ("SVMFact-Med", "svmf", 2.4),
        ("LogFact-Slow", "logf", 2.8),
        ("MLPFact-Med", "mlpf", 2.2),
        ("ENetBin-Slow", "enet", 3.0),
    ],
    forward_coherent_dc=True,
    full_spectrum_tail_w_flip=0.0,
    coherent_bayes_decoder=True,
    coherent_bayes_alpha_flip=0.65,
    coherent_bayes_use_l2=True,
    coherent_bayes_w_l2=0.70,
    enable_vnext5=True,
    vnext5_swing_mult=0.56,
    notes="Oracle vNext.5 Japan J1 League: Calendar-Year Parity + 3-Head/5-Model Consensus + Sharp L2 Coherent Bayes.",
)
