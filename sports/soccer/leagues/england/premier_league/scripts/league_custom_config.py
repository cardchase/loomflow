"""
Per-League Custom Regime & Encyclopedia Model Plugin — ENGLISH PREMIER LEAGUE
=============================================================================
Physical DNA:
  - Deepest global closing liquidity, intense 5-substitution physical pressing, weak
    modern home advantage, high mid-table squad parity, and distinct season-phase /
    live-table-stakes dynamics (Festive/Jan draw surge, Title/Top-4 run-in blowouts,
    Relegation 6-pointer lock-downs, Mid-Table dead-rubber BTTS).
  - Runs Oracle vNext.5: 3-Head Orthogonal Consensus (Direction + Pure Goal Energy/±Δ
    + Calibrated BTTS) + Minimum-KL Reconciler + vNext.4 L2 Coherent Bayes Decoder.
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="balanced_elite",
    regime_description="English Premier League High-Intensity Pressing & Parity Regime",
    dc_xi=0.0018,
    top_k_features=48,
    tot_model_specs=[
        ("LGBPois-Slow", "lgbp", 3.5),
        ("LGBPois-Fast", "lgbp", 1.3),
        ("XGBPois-Slow", "xgbp", 3.2),
        ("HurdleGLM-Slow", "hurdle", 3.0),
        ("RBFSVM-Med", "svm_rbf", 2.6),
        ("MLPNet-Med", "mlp_net", 2.5),
        ("CatBin-Med", "catb", 2.4),
        ("ENetLogit-Slow", "enet", 3.2),
    ],
    bt_model_specs=[
        ("LGBFact-Slow", "lgbf", 3.5),
        ("XGBFact-Fast", "xgbf", 1.4),
        ("SVMFact-Med", "svmf", 2.6),
        ("MLPFact-Med", "mlpf", 2.6),
        ("CatBin-Slow", "catb", 3.0),
        ("ETFact-Slow", "etf", 3.5),
        ("LogFact-Slow", "logf", 2.8),
        ("ENetBin-Slow", "enet", 3.2),
    ],
    forward_coherent_dc=True,
    full_spectrum_tail_w_flip=0.0,
    coherent_bayes_decoder=True,
    coherent_bayes_alpha_flip=0.90,
    coherent_bayes_use_l2=True,
    coherent_bayes_w_l2=0.70,
    enable_vnext5=True,
    vnext5_swing_mult=0.56,
    notes="Oracle vNext.5: 3-Head Orthogonal Consensus (Season-Phase/Stakes + Pure Goal Energy ±Δ + Festive Prior + Minimum-KL Reconciler) + vNext.4 L2 Coherent Bayes.",
)
