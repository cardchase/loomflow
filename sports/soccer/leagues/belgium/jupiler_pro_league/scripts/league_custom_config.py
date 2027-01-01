"""
Per-League Custom Regime & Encyclopedia Model Plugin — BELGIUM JUPILER PRO LEAGUE
=================================================================================
Physical DNA (Verified on Train 2014–2022, 1,719 matches):
  - High-tempo, open attacking transition football (`2.934` goals/game, `58.3%` Over 2.5,
    `56.2%` BTTS, `22.0%` draws, `+15.3%` home-minus-away edge, `0.930` Var/Mean).
  - Structural split Play-Offs (Championship / Europe / Relegation) with half-points reset
    and rapid summer youth-academy squad turnover justify a slightly faster Dixon-Coles
    time-decay (`dc_xi=0.0020`) than EPL (`0.0018`).
  - Val-only Option B-2.1 R&D (`900` matches, `2022–2025`) verified that Forward-Coherent
    Upgraded DIBP-MLE beats Power-devigged Bet365 closing lines on BOTH Val markets
    (`OU2.5 -1.6 bps`, `BTTS -6.2 bps`), and `full_spectrum_tail_w_flip=1.0` is the
    Pareto-optimal scoreline threshold (`13.1%` Exact peak, `48.6%` Dir, `8.00%` Flips,
    `20` unique scorelines — cleanly below the `10%` flip ceiling without over-predicting
    draws like EPL's `w_flip=1.4`).
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="high_press_open",
    regime_description="Belgium Jupiler Pro League High-Press Open & Split Play-Off Regime",
    dc_xi=0.0020,
    top_k_features=48,
    tot_model_specs=[
        ("LGBPois-Fast", "lgbp", 1.3),
        ("XGBPois-Slow", "xgbp", 3.2),
        ("HurdleGLM-Med", "hurdle", 2.4),
        ("CatBin-Med", "catb", 2.2),
        ("ETBin-Slow", "et", 3.5),
        ("RFBin-Slow", "rf", 3.2),
        ("MLPNet-Med", "mlp_net", 2.4),
        ("ENetLogit-Slow", "enet", 3.2),
    ],
    bt_model_specs=[
        ("CatBin-Slow", "catb", 3.2),
        ("XGBFact-Fast", "xgbf", 1.3),
        ("ETFact-Slow", "etf", 3.5),
        ("LGBFact-Slow", "lgbf", 3.2),
        ("SVMFact-Med", "svmf", 2.5),
        ("MLPFact-Med", "mlpf", 2.5),
        ("LogFact-Slow", "logf", 2.8),
        ("ENetBin-Slow", "enet", 3.2),
    ],
    forward_coherent_dc=True,
    full_spectrum_tail_w_flip=1.0,
    coherent_bayes_decoder=True,
    coherent_bayes_alpha_flip=0.80,
    coherent_bayes_use_l2=True,
    coherent_bayes_w_l2=0.70,
    enable_vnext5=True,
    vnext5_swing_mult=0.56,
    notes="Oracle vNext.5 Belgium Jupiler Pro League: High-Press Open & Split Play-Offs + 3-Head/5-Model Consensus + L2 Coherent Bayes.",
)
