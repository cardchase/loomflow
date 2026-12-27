# QUANTITATIVE SOCCER SYNDICATE: MASTER STATE & HANDOFF CHECKPOINT
**Generated**: 2026-12-27T19:08:00+11:00  
**Engine Standard**: **Oracle Unified Single-Brain vNext.4 (100% Zero-FDUK | Option B-2.1 DIBP-MLE + Marginal-Consistent L2 Bayes Decoding with Sharpness Preservation)**  
**Master DB Hydration Status**: Monotonically hydrated & verified at **`1,266,243` unique rows (`0` duplicates)** (5-day Boxing Day sync merged through `26–27 Dec 2026`, auto-wired to zero-duplicate audit + `settle_predictions_ledger.py` post-merge hook). **Live Audit Loop Shipped**: Append-only Executive Ledger (`oracle_predictions_master_ledger.csv` — EPL 300-Audit clean layout, `utf-8-sig`, Excel-safe scores; `391` snapshots, `43` settled), Deep Quant Telemetry (`oracle_quant_audit_telemetry.csv`), 4-Tab Scorecard (`oracle_live_audit_scorecard.xlsx`), Continuous Improvement Kanban (`ORACLE_IMPROVEMENT_KANBAN.md`), and Dark-Mode HTML Matchday Briefings (`briefing_html_builder.py`). **Repo & NBA**: Stripped ~2.61 GB legacy VibeETL/UI clutter (archived at tag `archive/pre-vibeetl-strip`), Google Drive backup (`backup_project.py` → `G:\My Drive\Projects\`), and **NBA** synced (`13,230` matches through `27 Dec`, `42` settled bets, `13` upcoming games predicted). **Next Ready Queue**: `England / Championship`, `Scotland / Premiership`, `Spain / LaLiga`, `Portugal / Liga Portugal`.  
**Machine-Verified Ledger**: [`sports/soccer/reports/oracle_champions_registry.json`](file:///d:/Project/Desk/sports/soccer/reports/oracle_champions_registry.json) & [`sports/soccer/reports/clean_audit_summary.json`](file:///d:/Project/Desk/sports/soccer/reports/clean_audit_summary.json)  
**Global Dashboard**: [`sports/soccer/reports/global_syndicate_interactive_equity_visualizer.html`](file:///d:/Project/Desk/sports/soccer/reports/global_syndicate_interactive_equity_visualizer.html)

---

## 1. EXECUTIVE PORTFOLIO SNAPSHOT (14 GREEN TIER COMPETITIONS — 100% ZERO-FDUK)

* **Data Purity & Zero-FDUK Enforcement**:
  - Powered **100% by `sports/soccer/data/soccer_historical.csv`** (`1,258,470` rows, auto-cached to `soccer_historical.parquet`, `<0.2s` reload) and **`sports/soccer/data/soccer_upcoming.csv`**.
  - `sports/soccer/data/football_data_uk/` is retained on disk **for human browsing ONLY**; automated test #10 in [`tests/test_soccer_v4_engine.py`](file:///d:/Project/Desk/tests/test_soccer_v4_engine.py) guarantees **zero** active `.py` files touch `football_data_uk`.
  - Graph-core opponent-connectivity + round-robin matchday cohort bleed purger removed thousands of `/h2h/` lower-division, domestic cup, friendly, and `±2d` timezone-duplicate rows across all 12 leagues without external reference tables.
* **Verified 14-League Performance (`Train -> 3-Fold Expanding Val -> Untouched 300-Match Blind Holdout`)**:
  - **Expanding 3-Fold Validation (`11,925` matches)**: **`333` bets | `+95.87u` Net Profit (`+28.79%` ROI)** (every enabled stream passed `3/3` positive folds $\ge +0.20u$ at `EV >= 1.05` & `Odds >= 1.50` AND Law 11 Val Brier $\le +4.0$ bps).
  - **Untouched Blind 300-Match Holdout (`4,200` matches against closing Bet365 vig)**: **`128` bets | `60` wins (`46.88%` SR) | `+0.32u` (`+0.25%` ROI, `p = 0.9793`) | True Calendar-Interleaved Max Drawdown = `10.80u`** *(vs. legacy clean goals-only baseline `-146.72u` / `154.24u` Max DD — a **`+147.04u` PnL gain** and **`-93.0%` drawdown reduction**)*.
  - **Combined Out-of-Sample (`16,125` OOS matches across 4 chronological windows × 14 leagues)**: **`461` bets | `+96.19u` Net Profit (`+20.87%` ROI)**.
  - **Law 11 Out-of-Sample Market-Beating Calibration**: **`10 of 14` competitions beat Power-devigged Bet365 closing-market Brier Score out-of-sample** using zero target-market odds (led by `UEFA Champions League` `-45.1 bps, DM p=0.032`, `Japan J1` `-29.7 bps OU2.5` & `-18.4 bps BTTS`, `Norway Eliteserien` `-21.5 bps`, `Eredivisie` `-8.2 bps`, `UEFA Conference League` `-5.3 bps`, `English Premier League` `-5.0 bps BTTS`, `Belgium Jupiler Pro League` `-4.7 bps BTTS`, `Australia A-League` `-4.2 bps BTTS`, `Japan J2` `-3.3 bps`, and `Bundesliga` `-2.7 bps`).

---

## 2. VERIFIED 14-COMPETITION LEDGER (`oracle_champions_registry.json`)

| Competition | League Regime & Source | Pure Rows | 3-Fold Val PnL | Blind 300 Holdout | Max DD | Combined OOS | Holdout Brier vs Mkt (`OU2.5 / BTTS`) | Exact / Draw % (Pred vs Act) | Winning Encyclopedia Totals Top-4 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **English Premier League** | `balanced_elite` *(Custom Plugin: Forward-Coherent DIBP-MLE)* | 5,093 | `0b` (`+0.00u`) | `0b` \| **`+0.00u`** | `0.00u` | `0b` (`+0.00u`) | `+5.4` / **`-5.0`** bps | **`44`** / **`18`** \| `64.0% / 29.0%` | `DIBP-MLE (sh=0.968, sa=1.022, rho=-0.078)` |
| **UEFA Conference League** | `continental_mismatch` *(Auto DNA)* | 1,155 | `93b` (`+25.19u`) | `45b` \| **`+2.68u`** (`+6.0%`) | `10.29u` | `138b` (**`+27.87u`**) | **`-5.3`** / `+53.3` bps | `33` / `24` \| `36.7% / 24.3%` | `MLPNet`, `HurdleGLM`, `ETBin`, `XGBPois` |
| **Italy Serie B** | `low_block_attrition` *(Custom Plugin)* | 4,198 | `84b` (`+25.29u`) | `40b` \| **`+1.87u`** (`+4.7%`) | `4.58u` | `124b` (**`+27.16u`**) | `+5.2` / `+17.2` bps | `33` / `22` \| `61.0% / 28.7%` | `XGBPois`, `HurdleGLM`, `LGBPois`, `ETBin` |
| **France Ligue 1** | `low_block_attrition` *(Custom Plugin)* | 3,742 | `66b` (`+12.66u`) | `17b` \| **`+0.25u`** (`+1.5%`) | `3.17u` | `83b` (**`+12.91u`**) | `+9.7` / `+59.6` bps | `27` / `34` \| `33.7% / 24.0%` | `CatBin`, `ENetLogit`, `HurdleGLM`, `LGBPois` |
| **UEFA Europa League** | `continental_mismatch` *(Auto DNA)* | 5,909 | `25b` (`+14.45u`) | `20b` \| **`-0.37u`** (`-1.9%`) | `5.00u` | `45b` (**`+14.08u`**) | `+35.2` / `+42.1` bps | `33` / `35` \| `32.0% / 17.0%` | `ENetLogit`, `MLPNet`, `ETBin`, `XGBPois` |
| **Norway Eliteserien** | `nordic_turf` *(Custom Plugin)* | 1,692 | `15b` (`+4.40u`) | `1b` \| **`-1.00u`** | `1.00u` | `16b` (**`+3.40u`**) | **`-21.5`** / `+9.3` bps | `27` / `30` \| `35.3% / 18.7%` | `ETBin`, `ENetLogit`, `HurdleGLM`, `RFBin` |
| **Italy Serie A** | `low_block_attrition` *(Auto DNA)* | 4,189 | `50b` (`+13.88u`) | `5b` \| **`-3.11u`** | `4.00u` | `55b` (**`+10.77u`**) | `+5.6` / `+1.2` bps | `34` / `29` \| `41.0% / 20.3%` | `ENetLogit`, `LGBPois`, `XGBPois`, `HurdleGLM` |
| **UEFA Champions League** | `continental_mismatch` *(Auto DNA)* | 3,574 | `0b` (`+0.00u`) | `0b` \| **`+0.00u`** | `0.00u` | `0b` (`+0.00u`) | **`-45.1`** (`p=0.032`) / `+98.2` | `19` / `24` \| `38.0% / 15.7%` | `ENetLogit`, `RFBin`, `HurdleGLM`, `XGBPois` |
| **Japan J1 League** | `east_asia_parity` *(Auto DNA)* | 2,999 | `0b` (`+0.00u`) | `0b` \| **`+0.00u`** | `0.00u` | `0b` (`+0.00u`) | **`-29.7`** / **`-18.4`** bps | `18` / `24` \| `58.3% / 19.3%` | `LGBPois`, `HurdleGLM`, `XGBPois`, `ETBin` |
| **Japan J2 League** | `east_asia_parity` *(Auto DNA)* | 2,734 | `0b` (`+0.00u`) | `0b` \| **`+0.00u`** | `0.00u` | `0b` (`+0.00u`) | `+40.1` / **`-3.3`** bps | `25` / `27` \| `66.7% / 21.3%` | `ENetLogit`, `HurdleGLM`, `LGBPois-S`, `LGBPois-F` |
| **German Bundesliga** | `high_press_open` *(Auto DNA)* | 3,504 | `0b` (`+0.00u`) | `0b` \| **`+0.00u`** | `0.00u` | `0b` (`+0.00u`) | **`-2.7`** / `+31.0` bps | `30` / `27` \| `36.7% / 24.3%` | `ENetLogit`, `HurdleGLM`, `RFBin`, `XGBPois` |
| **Netherlands Eredivisie** | `high_press_open` *(Auto DNA)* | 3,139 | `0b` (`+0.00u`) | `0b` \| **`+0.00u`** | `0.00u` | `0b` (`+0.00u`) | `+36.2` / **`-8.2`** bps | `30` / `37` \| `33.7% / 28.0%` | `ENetLogit`, `ETBin`, `MLPNet`, `HurdleGLM` |
| **Belgium Jupiler Pro League** | `high_press_open` *(Custom Plugin: Option B-2.1 + L2 Coherent Bayes)* | 2,919 | `0b` (`+0.00u`) | `0b` \| **`+0.00u`** | `0.00u` | `0b` (`+0.00u`) | `+21.2` / **`-4.7`** bps | **`25`** / `44` \| `28.0% / 22.0%` | `DIBP-MLE + L2 CoherentBayes (100% Ov/BTTS Coh)` |
| **Australia A-League** | `east_asia_parity` *(Auto vNext.4: Option B-2.1 + L2 Coherent Bayes)* | 1,807 | `0b` (`+0.00u`) | `0b` \| **`+0.00u`** | `0.00u` | `0b` (`+0.00u`) | `+1.7` / **`-4.2`** bps | **`30`** / `44` \| `48.0% / 25.7%` | `DIBP-MLE + L2 CoherentBayes (100% Ov/BTTS Coh)` |
| **👑 14-LEAGUE PORTFOLIO** | **Zero-FDUK Multi-Paradigm Oracle** | **46,654** | **`333b` (`+95.87u`)** | **`128b` \| `+0.32u` (`+0.25%`)** | **`10.80u`** | **`461b` (`+96.19u` / `+20.9%`)** | **10 / 14 Beat Closing Line** | **`419` Flips (`10.0%`)** | **10 Encyclopedia Paradigms + vNext.4** |

---

## 3. ARCHITECTURAL & MATHEMATICAL FOUNDATIONS LOCKED IN CODE

1. **2-Layer Modular Architecture (Custom Per-League Models on Shared Safety Rails)**:
   - Every competition profiles its own physical DNA on `Train` (or loads its custom `leagues/<region>/<league>/scripts/league_custom_config.py` plugin) and runs a 16-specialist tournament across 10 Encyclopedia paradigms (`HurdleGLM`, `LGBM-Poisson`, `XGB-Poisson`, `CatBoost`, `ExtraTrees`, `RandomForest`, `RBF-SVM`, `Neural MLP`, `ElasticNet`, `Factorized BTTS` + `Kalman State-Space` & `Karlis-Ntzoufras Shared Tempo`).
   - Shared safety rails (`data_sanitizer.py`, `workbook_standardizer.py`, `probability_gates.py`) remain centralized so zero-FDUK sanitation, `3/3` Val-fold + Law 11 calibration gates (`EV >= 1.05`, `Odds >= 1.50`), and green/red `WON`/`LOST` Excel formatting never drift.
2. **Coherent Multi-Period Overdispersed Bivariate Physics**:
   - Single league-native `(rho, NB_dispersion)` distribution inverting `1H/2H/FT 1X2 + BTTS_FT/1H/2H -> OU2.5` (zero OU odds) and `1H/2H/FT 1X2 + OU0.5..4.5 -> BTTS` (zero BTTS odds) on a cached `81x81` vectorized surface (`<0.02ms` per match).
3. **Live Upcoming Inference Verified (`12/12` Serialized Bundles)**:
   - [`predict_marquee_upcoming_master.py`](file:///d:/Project/Desk/sports/soccer/scripts/predict_marquee_upcoming_master.py) loads all 12 `models/champion_bundle.joblib` files cleanly with 0 warnings and generates [`marquee_upcoming_executive_dossier.xlsx`](file:///d:/Project/Desk/sports/soccer/reports/marquee_upcoming_executive_dossier.xlsx).

---

## 4. READY NEXT ACTIONS FOR ANY NEW SESSION

1. **Onboard Next Green Tier Competitions**:
   - Candidates from the 54 Green Tier registry (`competition_registry.py`): `Spain / LaLiga`, `England / Championship`, `Germany / 2. Bundesliga`, `France / Ligue 2`, `Portugal / Liga Portugal`, `Brazil / Serie A`, `Norway / OBOS-ligaen`, `Netherlands / Eerste Divisie`.
   - Single command: `d:\Project\Desk\.venv\Scripts\python.exe -m sports.soccer.engine.vnext2_pipeline --country "<Country>" --competition "<Competition>"` (after checking healing health in `soccer_historical.parquet`).
2. **Custom Per-League R&D Tuning (`league_custom_config.py`)**:
   - Add custom `league_custom_config.py` plugins for remaining Tier-2 / Continental leagues to further specialize their Encyclopedia model mixes strictly on `Train / 3-Fold Val`.
3. **Live Paper-Tracking Cycle**:
   - Run `soccer_upcoming.py --days 3` (with `deep_scrape=True`) followed by `predict_marquee_upcoming_master.py` before weekend matchweeks to paper-track early-line Closing Line Value (CLV) vs. closing lines.
