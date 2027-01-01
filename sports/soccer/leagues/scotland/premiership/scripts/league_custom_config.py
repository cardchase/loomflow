"""
Per-League Custom Regime & Encyclopedia Model Plugin — SCOTLAND PREMIERSHIP
===========================================================================
Physical & Structural DNA:
  - 12-team Aug–May European winter league with 38 matches (3-round regular season
    of 33 matches + Top-6 / Bottom-6 Post-Split 5-match run-in -> high repeat-opponent
    familiarity and stark late-season stakes).
  - Extreme bimodal asymmetry: Old Firm giants (Celtic & Rangers) create heavy-tail
    3-0 / 4-0 / 4-1 mismatches against bottom-half clubs, while mid/bottom-table duels
    feature physical, cold/windy Scottish winter attrition and synthetic-turf variance
    (Kilmarnock / Livingston).
  - Upgraded to full Oracle vNext.5 (Forward-Coherent DIBP-MLE + Layer 0 Season-Phase &
    Table-Stakes + 5-Model Min-Delta Error-Correction Consensus + Goal Consensus % +
    Minimum-KL IPFP Reconciler + Sharp L2 Coherent Bayes `alpha_flip=0.75`).
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="balanced_elite",
    regime_description="Scottish Premiership Bimodal Old-Firm Asymmetry, Winter Weather & Top-6/Bottom-6 Split Regime",
    dc_xi=0.0020,
    top_k_features=48,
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
    forward_coherent_dc=True,
    full_spectrum_tail_w_flip=0.0,
    coherent_bayes_decoder=True,
    coherent_bayes_alpha_flip=0.75,
    coherent_bayes_use_l2=True,
    coherent_bayes_w_l2=0.70,
    enable_vnext5=True,
    vnext5_swing_mult=0.56,
    notes="Oracle vNext.5 Scotland Premiership: Bimodal Old-Firm Asymmetry + Winter/Split Seasonality + 3-Head/5-Model Consensus + L2 Coherent Bayes.",
)
