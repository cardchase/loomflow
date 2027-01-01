"""
Per-League Custom Regime & Encyclopedia Model Plugin — GERMANY 2. BUNDESLIGA
============================================================================
Physical & Structural DNA (Verified Zero-FDUK, n=2,817, 2013–2026):
  - 18-team Aug–May European winter league with 34 matchdays and a full German
    Winterpause (mid-Dec to mid-Jan), high promotion/relegation parity, and
    intense vertical Gegenpress transitions.
  - Pure Poisson dispersion (overdispersion=1.000), avg_goals=2.753, over25=53.1%,
    btts=55.0%, elevated draw parity (29.0%), and moderate home advantage (H-A=+12.6%).
  - Full Oracle vNext.5: Forward-Coherent DIBP-MLE + Layer 0 Season-Phase & Table-Stakes +
    5-Model Min-Delta Error-Correction Consensus (w_dibp >= 0.65) + Goal Consensus % +
    Tightened 0-0 Grind Calibration + Minimum-KL IPFP Reconciler + Sharp L2 Coherent Bayes.
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="high_press_open",
    regime_description="German 2. Bundesliga Vertical Transition, High-Parity Draw & Winterpause Regime",
    dc_xi=0.0020,
    top_k_features=48,
    tot_model_specs=[
        ("ENetLogit-Slow", "enet", 3.2),
        ("HurdleGLM-Slow", "hurdle", 3.2),
        ("HurdleGLM-Fast", "hurdle", 1.3),
        ("LGBPois-Slow", "lgbp", 3.0),
        ("XGBPois-Slow", "xgbp", 3.0),
        ("CatBin-Med", "catb", 2.4),
        ("ETBin-Slow", "et", 3.0),
        ("RBFSVM-Med", "svm_rbf", 2.4),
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
    vnext5_min_w_dibp=1.0,
    notes="Oracle vNext.5 Germany 2. Bundesliga: High-Press Open Parity + Winterpause + 3-Head/5-Model Consensus (w_dibp>=0.65) + L2 Coherent Bayes.",
)
