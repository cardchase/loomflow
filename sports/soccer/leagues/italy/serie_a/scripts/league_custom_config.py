"""
Per-League Custom Regime & Encyclopedia Model Plugin — ITALY SERIE A
====================================================================
Physical DNA:
  - Tactical Italian defensive spacing, disciplined low-block mid-table duels,
    sharp top-6 vs bottom-half disparity, and elevated 1-0 / 2-0 / 1-1 frequency.
  - Upgraded to Oracle vNext.5 (Forward-Coherent DIBP-MLE + Layer 0 Season-Phase &
    Table-Stakes + 5-Model Min-Delta Error-Correction Consensus + Goal Consensus % +
    Minimum-KL IPFP Reconciler + L2 Coherent Bayes).
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="low_block_attrition",
    regime_description="Italian Tactical Spacing & Low-Block Attrition Regime",
    dc_xi=0.0018,
    top_k_features=48,
    tot_model_specs=[
        ("ENetLogit-Slow", "enet", 3.4),
        ("LGBPois-Slow", "lgbp", 3.4),
        ("XGBPois-Slow", "xgbp", 3.2),
        ("HurdleGLM-Slow", "hurdle", 3.4),
        ("HurdleGLM-Fast", "hurdle", 1.4),
        ("CatBin-Med", "catb", 2.4),
        ("ETBin-Slow", "et", 3.2),
        ("RBFSVM-Med", "svm_rbf", 2.4),
    ],
    bt_model_specs=[
        ("LGBFact-Slow", "lgbf", 3.4),
        ("XGBFact-Fast", "xgbf", 1.4),
        ("ETFact-Slow", "etf", 3.2),
        ("MLPFact-Slow", "mlpf", 3.0),
        ("ENetBin-Slow", "enet", 3.4),
        ("CatBin-Slow", "catb", 3.2),
        ("SVMFact-Med", "svmf", 2.4),
        ("LogFact-Slow", "logf", 3.0),
    ],
    forward_coherent_dc=True,
    full_spectrum_tail_w_flip=0.0,
    coherent_bayes_decoder=True,
    coherent_bayes_alpha_flip=0.75,
    coherent_bayes_use_l2=True,
    coherent_bayes_w_l2=0.70,
    enable_vnext5=True,
    vnext5_swing_mult=0.56,
    notes="Oracle vNext.5 Italy Serie A: Tactical Low-Block + 3-Head/5-Model Consensus + L2 Coherent Bayes.",
)
