"""
Per-League Custom Regime & Encyclopedia Model Plugin — AUSTRALIA A-LEAGUE
=========================================================================
Physical DNA:
  - Southern-Hemisphere summer high-tempo open transitions, high Over 2.5 (~60%) &
    BTTS (~60%) rates, long interstate/trans-Tasman travel fatigue, and high parity.
  - Upgraded to Oracle vNext.5 (Forward-Coherent DIBP-MLE + Layer 0 Season-Phase &
    Table-Stakes + 5-Model Min-Delta Error-Correction Consensus + Goal Consensus % +
    Minimum-KL IPFP Reconciler + Sharp L2 Coherent Bayes `alpha_flip=0.70`).
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="east_asia_parity",
    regime_description="Australian Summer High-Tempo Parity & Trans-Tasman Travel Regime",
    dc_xi=0.0020,
    top_k_features=46,
    tot_model_specs=[
        ("RBFSVM-Med", "svm_rbf", 2.4),
        ("HurdleGLM-Slow", "hurdle", 3.0),
        ("ETBin-Slow", "et", 3.0),
        ("ENetLogit-Fast", "enet", 1.3),
        ("LGBPois-Slow", "lgbp", 3.0),
        ("XGBPois-Med", "xgbp", 2.2),
        ("CatBin-Med", "catb", 2.2),
        ("MLPNet-Med", "mlp_net", 2.2),
    ],
    bt_model_specs=[
        ("XGBFact-Slow", "xgbf", 3.0),
        ("SVMFact-Med", "svmf", 2.4),
        ("CatBin-Slow", "catb", 3.0),
        ("LGBFact-Med", "lgbf", 2.4),
        ("ETFact-Slow", "etf", 3.0),
        ("ENetBin-Slow", "enet", 3.0),
        ("LogFact-Slow", "logf", 2.8),
        ("MLPFact-Med", "mlpf", 2.2),
    ],
    forward_coherent_dc=True,
    full_spectrum_tail_w_flip=0.0,
    coherent_bayes_decoder=True,
    coherent_bayes_alpha_flip=0.70,
    coherent_bayes_use_l2=True,
    coherent_bayes_w_l2=0.70,
    enable_vnext5=True,
    vnext5_swing_mult=0.56,
    notes="Oracle vNext.5 Australia A-League: High-Tempo Parity + 3-Head/5-Model Consensus + Sharp L2 Coherent Bayes.",
)
