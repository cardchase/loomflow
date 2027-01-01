"""
Per-League Custom Regime & Encyclopedia Model Plugin — JAPAN J2 LEAGUE
======================================================================
Physical DNA:
  - Calendar-year 42-match Tier-2 parity marathon, summer humidity attrition,
    compact defensive blocks, and low-scoring variance.
  - Upgraded to Oracle vNext.5 (3-Head + 5-Model Consensus + IPFP + L2 Coherent Bayes).
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="east_asia_parity",
    regime_description="Japan J2 Calendar-Year Tier-2 Marathon Parity & Humidity Regime",
    dc_xi=0.0020,
    top_k_features=46,
    tot_model_specs=[
        ("ENetLogit-Slow", "enet", 3.0),
        ("HurdleGLM-Slow", "hurdle", 3.0),
        ("LGBPois-Slow", "lgbp", 3.0),
        ("LGBPois-Fast", "lgbp", 1.2),
        ("XGBPois-Slow", "xgbp", 3.0),
        ("ETBin-Slow", "et", 3.0),
        ("CatBin-Med", "catb", 2.2),
        ("RBFSVM-Med", "svm_rbf", 2.4),
    ],
    bt_model_specs=[
        ("LGBFact-Slow", "lgbf", 3.0),
        ("XGBFact-Fast", "xgbf", 1.2),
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
    coherent_bayes_alpha_flip=0.60,
    coherent_bayes_use_l2=True,
    coherent_bayes_w_l2=0.70,
    enable_vnext5=True,
    vnext5_swing_mult=0.56,
    notes="Oracle vNext.5 Japan J2 League: Calendar-Year Tier-2 Parity + 3-Head/5-Model Consensus + Sharp L2 Coherent Bayes.",
)
