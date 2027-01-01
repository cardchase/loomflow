"""
Per-League Custom Regime & Encyclopedia Model Plugin — ENGLISH CHAMPIONSHIP
===========================================================================
Physical DNA:
  - 46-match marathon schedule (highest Tue/Wed/Sat fixture density in world football),
    6-club annual promotion/relegation churn (3 EPL parachute clubs + 3 League One),
    extreme squad parity, physical set-piece duels, and high scoreline volatility.
  - Uses faster Dixon-Coles decay (`dc_xi=0.0022`) to track volatile form regimes,
    full 16-model Encyclopedia tournament, and Oracle vNext.5 (Layer 0 Season-Phase &
    Table-Stakes + 5-Model Min-Delta Error-Correction Consensus + Goal Consensus % +
    Festive Prior + Minimum-KL Reconciler + vNext.4 L2 Coherent Bayes).
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="low_block_attrition",
    regime_description="English Championship 46-Game High-Volatility Parity & Congestion Marathon",
    dc_xi=0.0038,
    top_k_features=48,
    tot_model_specs=[
        ("LGBPois-Slow", "lgbp", 3.0),
        ("LGBPois-Fast", "lgbp", 1.1),
        ("XGBPois-Slow", "xgbp", 2.8),
        ("HurdleGLM-Slow", "hurdle", 2.8),
        ("RBFSVM-Med", "svm_rbf", 2.4),
        ("MLPNet-Med", "mlp_net", 2.2),
        ("CatBin-Med", "catb", 2.2),
        ("ENetLogit-Slow", "enet", 3.0),
    ],
    bt_model_specs=[
        ("LGBFact-Slow", "lgbf", 3.0),
        ("XGBFact-Fast", "xgbf", 1.2),
        ("SVMFact-Med", "svmf", 2.4),
        ("MLPFact-Med", "mlpf", 2.4),
        ("CatBin-Slow", "catb", 2.8),
        ("ETFact-Slow", "etf", 3.0),
        ("LogFact-Slow", "logf", 2.6),
        ("ENetBin-Slow", "enet", 3.0),
    ],
    forward_coherent_dc=True,
    full_spectrum_tail_w_flip=0.0,
    coherent_bayes_decoder=True,
    coherent_bayes_alpha_flip=0.55,
    coherent_bayes_use_l2=True,
    coherent_bayes_w_l2=0.70,
    enable_vnext5=True,
    vnext5_swing_mult=0.56,
    vnext5_min_w_dibp=1.0,
    notes="Oracle vNext.5 English Championship: 46-Game Marathon Parity Regime + 5-Model Min-Delta Consensus + Goal Consensus % + Minimum-KL Reconciler + L2 Coherent Bayes.",
)
