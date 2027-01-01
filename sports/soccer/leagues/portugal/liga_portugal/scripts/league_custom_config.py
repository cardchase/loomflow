"""
Per-League Custom Regime & Encyclopedia Model Plugin — PORTUGAL LIGA PORTUGAL
=============================================================================
Physical & Structural DNA (Verified Zero-FDUK, n=1,428, 2014–2026):
  - 18-team Aug–May European winter league with 34 matchdays and extreme bimodal
    top-3 asymmetry (Benfica / FC Porto / Sporting CP + Braga) creating heavy-tail
    3-0 / 4-0 / 3-1 wins against bottom-half clubs, contrasted with compact,
    low-scoring mid/bottom-table defensive grinds under Atlantic winter rain/wind.
  - Strong home-field advantage (Home Win 52.2% vs Away Win 29.4%, H-A = +22.8%),
    overdispersion=0.994, avg_goals=2.750, over25=52.2%, btts=49.6%, 0-1 goals=25.4%.
  - Full Oracle vNext.5: Forward-Coherent DIBP-MLE + Layer 0 Season-Phase & Table-Stakes +
    5-Model Min-Delta Error-Correction Consensus (w_dibp >= 0.65) + Goal Consensus % +
    Tightened 0-0 Grind Calibration + Minimum-KL IPFP Reconciler + Sharp L2 Coherent Bayes.
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="balanced_elite",
    regime_description="Portuguese Liga Portugal Bimodal Big-3 Dominance, Strong Home Advantage & Atlantic Winter Regime",
    dc_xi=0.0020,
    top_k_features=46,
    tot_model_specs=[
        ("HurdleGLM-Slow", "hurdle", 3.2),
        ("HurdleGLM-Fast", "hurdle", 1.3),
        ("LGBPois-Slow", "lgbp", 3.2),
        ("XGBPois-Slow", "xgbp", 3.0),
        ("CatBin-Med", "catb", 2.4),
        ("ETBin-Slow", "et", 3.0),
        ("RBFSVM-Med", "svm_rbf", 2.4),
        ("ENetLogit-Slow", "enet", 3.2),
    ],
    bt_model_specs=[
        ("LGBFact-Slow", "lgbf", 3.2),
        ("XGBFact-Fast", "xgbf", 1.3),
        ("SVMFact-Med", "svmf", 2.4),
        ("CatBin-Slow", "catb", 3.0),
        ("ETFact-Slow", "etf", 3.0),
        ("LogFact-Slow", "logf", 3.0),
        ("MLPFact-Med", "mlpf", 2.2),
        ("ENetBin-Slow", "enet", 3.2),
    ],
    min_w_sdc=0.65,
    forward_coherent_dc=True,
    full_spectrum_tail_w_flip=0.0,
    coherent_bayes_decoder=True,
    coherent_bayes_alpha_flip=0.75,
    coherent_bayes_use_l2=True,
    coherent_bayes_w_l2=0.70,
    enable_vnext5=True,
    vnext5_swing_mult=0.56,
    notes="Oracle vNext.5 Portugal Liga Portugal: Bimodal Big-3 Dominance + Strong Home Edge (+22.8% H-A) + 3-Head/5-Model Consensus (w_dibp>=0.65) + L2 Coherent Bayes.",
)
