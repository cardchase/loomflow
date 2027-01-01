"""
Per-League Custom Regime & Encyclopedia Model Plugin — SPAIN LALIGA
===================================================================
Physical & Structural DNA (Verified on Train, n=2,451, Zero-FDUK):
  - 20-team Aug–May European winter league with 38 matchdays and a short late-Dec /
    early-Jan Navidad winter break, plus stark late-season European/relegation stakes.
  - Tactical possession & disciplined low-block attrition: avg_goals=2.631,
    over25=47.8%, btts=49.4%, 0-1 goals=27.0%, 0-0=7.4%, overdispersion=1.070.
  - One of Europe's strongest home-field advantages (Home Win 46.0% vs Away Win 29.3%,
    H-A = +16.7%) paired with bimodal top-tier firepower (Real Madrid / Barcelona /
    Atletico) vs. compact mid/bottom-table defensive blocks (Getafe / Osasuna / Alaves).
  - Full Oracle vNext.5: Forward-Coherent DIBP-MLE + Layer 0 Season-Phase & Table-Stakes +
    5-Model Min-Delta Error-Correction Consensus (w_dibp >= 0.65) + Goal Consensus % +
    Tightened 0-0 Grind Calibration + Minimum-KL IPFP Reconciler + Sharp L2 Coherent Bayes.
"""

from sports.soccer.engine.vnext2_pipeline import LeagueCustomConfig

LEAGUE_CUSTOM_CONFIG = LeagueCustomConfig(
    regime_mode="low_block_attrition",
    regime_description="Spanish LaLiga Tactical Low-Block, Strong Home Advantage & Navidad Winter-Break Regime",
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
    notes="Oracle vNext.5 Spain LaLiga: Tactical Low-Block + Strong Home Advantage (+16.7% H-A) + Navidad Winter Break + 3-Head/5-Model Consensus (w_dibp>=0.65) + L2 Coherent Bayes.",
)
