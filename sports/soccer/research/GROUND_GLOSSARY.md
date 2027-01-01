# 📘 Oracle Ground Glossary — Plain-English & Mathematical Master Reference
**Location**: [`sports/soccer/research/GROUND_GLOSSARY.md`](file:///d:/Project/Desk/sports/soccer/research/GROUND_GLOSSARY.md)  
**Mirrored Live Inside Excel**: Tab 6 **`Glossary & Legend`** of [`sports/soccer/reports/soccer_upcoming_predictions.xlsx`](file:///d:/Project/Desk/sports/soccer/reports/soccer_upcoming_predictions.xlsx)  
**Engine Standard**: Oracle Unified Single-Brain **vNext.5** (100% Zero-FDUK, Law 1 & Law 11 Compliant)

---

## 1. Quick Visual Legend (Icons, Colors & Symbols at a Glance)

| Symbol / Color | Plain-English Meaning | Where You See It |
| :--- | :--- | :--- |
| **`🏆 A+ Lock` / `⭐ A Strong` / `🟡 B Lean` / `⚪ C Pass` / `⚪ Vanilla`** | **1-Click Master Conviction Grade** *(Val-verified across 1,800 matches)*: Rolls Tier 1 + `Model Agreement` + `Goal Consensus` + Strong Pillars into **one** shortlist dropdown. | Col `H` (Sheet 1) |
| **`⭐ EPL ORACLE (Tier 1)`** *(Emerald Row)* | Crown-Jewel Premier League model (`Oracle vNext.5`: 3-Head + 5-Model Consensus + IPFP + L2 Coherent Bayes). | Col `A` (all tabs) |
| **`🟢 TRAINED ORACLE (Tier 1)`** *(Mint Row)* | Dedicated league-trained Oracle vNext.5 bundle (all Green Tier leagues run custom league-native vNext.5 plugins). | Col `A` (all tabs) |
| **`⚪ VANILLA DC (Universe)`** *(White/Grey Row)* | Global non-trained match scored via Market-Implied Dixon-Coles (forecast-only, never bets). | Col `A` (all tabs) |
| **`🟢 96 │ W✓ G✓ B✓`** | **Model Agreement**: All 3 Heads (**W**inner, **G**oals, **B**TTS) fit cleanly into one scoreline grid with zero friction (`Score ≥ 96`). | Col `H` (Sheet 1) & Tab 3 |
| **`🟡 92 │ W✓ G↓ B✓`** | Mild tug-of-war (`Score 90–95`). Arrow pinpoints the exact pulling head (`G↓` = ML Goals pulling lower than Dixon-Coles, `G↑` = higher, `B↓/B↑` = BTTS pull, `W!` = Winner shift). | Col `H` (Sheet 1) & Tab 3 |
| **`🔴 86 │ W! G↑ B↓`** | Strong disagreement (`Score < 90`) between heads — handle with extra caution. | Col `H` (Sheet 1) & Tab 3 |
| **`⚪ — │ Single Model`** | League not yet upgraded to 3-Head vNext.5 (single Dixon-Coles matrix). | Col `H` (Sheet 1) & Tab 3 |
| **`🔥 Strong Fav` / `🟢 Clear Fav` / `🟡 Slight Lean` / `🔴 Coin-Flip`** | **Winner Confidence (0–100)**: Gap between #1 and #2 most likely 1X2 outcome (`🔥 ≥76`, `🟢 51–75`, `🟡 26–50`, `🔴 0–25`). | Col `I` (Sheet 1) |
| **`🟢 100% (5/5)` / `🟢 80% (4/5)` / `🟡 60% (3/5)` / `🔴 Split`** | **Goal Consensus %**: How many of our **5 diverse ML goal models** vote for the exact same rounded integer total goals. | Col `J` (Sheet 1) |
| **Dark Navy `█` / Warm Amber `█` / Slate Grey `█`** | Solid-block Rich-Text bars: **Navy** = Home, **Amber** = Draw (`X`), **Slate Grey** = Away. Numbers (`H52`, `X24`, `A24`) sit inside their own colored zone. | Cols `K`, `L` (Sheet 1) |
| **Blue / Teal / Crimson `█` + Silver-Grey Track** | **Tempo Bar**: Expected total goals (`λH + λA`) — **Blue** = Grind (`<2.25g`), **Teal** = Mid (`2.25–3.04g`), **Crimson** = Fast (`≥3.05g`). | Col `M` (Sheet 1) |
| **`🔥 Powder Keg` / `⚡ Tail Watch` / `💥 Blowout Tail` / `🧊 Low Chaos`** | **Chaos / Tail Watch** *(Val-verified)*: League-calibrated heavy-tail risk (`4+` goals shootout or `3+` margin blowout) from the reconciled vNext.5 matrix. | Col `V` (Sheet 1) |
| **`🔥 Strong Over / Yes (≥60%)` · `🟢 Lean (55–60%)` · `⚪ Toss-Up (45–55%)` · `🔵 Lean Under / No (40–45%)` · `❄️ Strong (≤40%)`** | **O2.5 & BTTS Conviction** *(Val-verified across 1,800 matches)*: Separates real high-conviction calls (`🔥` / `❄️`) from the `45–55%` coin-flip noise band (`⚪`). | Cols `Z`, `AC` (Sheet 1) |
| **Gold Cell** *(Tab 4)* | The exact **Predicted Most Likely Score (MLS)** highlighted inside the 6×6 Full-Time / Half-Time Dixon-Coles matrix. | Tab 4 (`Dixon Coles Matrix`) |
| **Blue Heatmap** *(Tab 4)* | Cell probability density inside the 6×6 scoreline matrix (darker blue = higher probability; white `<2%`, deepest blue `≥12%`). | Tab 4 (`Dixon Coles Matrix`) |

---

## 2. Sheet-by-Sheet & Column-by-Column Plain-English Dictionary

### Sheet 1 — `Scoreline Matrix & Totals` (The Executive Cockpit)

| Column | Plain-English Meaning (Zero Jargon) | How to Read It | Engine / Code Source |
| :--- | :--- | :--- | :--- |
| **`Confidence Tier`** | Which engine scored this match. | `⭐ EPL` and `🟢 TRAINED ORACLE` use custom league-trained ML + DIBP bundles; `⚪ VANILLA DC` is global forecast-only. | `predict_all_upcoming_universe.py` |
| **`Date` / `Time` / `Country` / `Competition` / `Home Team` / `Away Team`** | Match identity & kickoff time (canonicalized team names). | Pinned on the left (`H5` freeze panes) so you never lose track of the teams while scrolling right. | `data_sanitizer.py::canonicalize_team_name` |
| **`Conviction Grade (1-Click Filter)`** | Single 1-click shortlist filter for our highest-conviction Tier 1 plays. | Filter to **`🏆 A+ Lock`** + **`⭐ A Strong`** to instantly isolate top Tier 1 games (Val-proven: EPL `A+` = `60.1%` Dir / `64.7%` O2.5 / `60.8%` BTTS / `10.1%` Flip; Champ `A+` = `58.8%` Dir / `64.7%` O2.5 / `70.6%` BTTS / `5.9%` Flip). | `predict_all_upcoming_universe.py::compute_conviction_grade` |
| **`Model Agreement (W·G·B)`** | Do **Winner**, **Goals**, and **BTTS** all agree on one consistent match script without contradicting each other? | `0–100` frictionless-fit score + per-pillar check (`✓` = aligned, `↑/↓/!` = exact pulling pillar). Full breakdown on Tab 3. | `vnext5_consensus.py::reconcile_3heads_ipfp` |
| **`Winner Confidence`** | How clear-cut the match favorite is (`0–100`). | `🔥 76–100 Strong Fav` (clear edge), `🟢 51–75 Clear Fav`, `🟡 26–50 Slight Lean`, `🔴 0–25 Coin-Flip`. | `vnext5_consensus.py::dir_clarity_0_100` |
| **`Goal Consensus %`** | How many of our **5 independent ML goal models** agree on the exact same integer goal count. | `🟢 100% (5/5)` = unanimous; `🟢 80% (4/5)` = strong; `🟡 60% (3/5)` = moderate; `⚪ Matrix Median` = non-v5 league. | `vnext5_consensus.py::format_goal_consensus` |
| **`Attack Threat (2-Way)`** | Pure attacking share between Home vs Away (`λH / (λH + λA)`). | Navy blocks = Home share %, Slate Grey blocks = Away share %. Shows who dominates expected chances. | `predict_all_upcoming_universe.py::build_threat_bar_richtext` |
| **`Direction Balance (3-Way H\|X\|A)`** | Visual 3-way match outcome probabilities (Home Win / Draw / Away Win). | Navy = Home (`H`), Warm Amber = Draw (`X`), Slate Grey = Away (`A`) with exact `%` embedded inside each zone. | `predict_all_upcoming_universe.py::build_direction_bar_richtext` |
| **`Tempo Bar`** | Expected match pace (`λH + λA`) anchored on `1.5–4.0` goals. | **Blue** `<2.25g (Grind)`, **Teal** `2.25–3.04g (Mid)`, **Crimson** `≥3.05g (Fast)`. | `predict_all_upcoming_universe.py::build_tempo_bar_richtext` |
| **`Most Likely Score`** | Our single sharpest, 100% probability-coherent predicted scoreline. | Guaranteed **100% consistent** with `Over 2.5 Prob %`, `BTTS Yes Prob %`, and Double Chance direction (`0` contradictions). | `vnext2_pipeline.py::_project_coherent_bayes_scoreline` |
| **`Exp Goals H (λH)` / `Exp Goals A (λA)`** | Expected goals for Home and Away teams from our Forward-Coherent DIBP-MLE engine. | Sum `λH + λA` is the Poisson-mean goal expectation driving the 9×9 matrix. | `vnext2_pipeline.py::_solve_forward_dc_base_xgs` |
| **`Likely Total (Int)`** | The **minimum-error (MAE-optimal) integer total goals** (`2`, `3`, or `4`). | Minimizes average `|Actual Goals - Predicted|`. Naturally lives in `{2, 3, 4}` because soccer medians almost never drop below `1.5`. | `vnext5_consensus.py::OracleVNext5Engine` |
| **`Total Goals (5-Model Exp)`** | Exact unrounded continuous goal target from our **5-Model Min-Delta Residual Ensemble**. | The decimal anchor behind `Likely Total (Int)` and the center of `Goal Range`. | `vnext5_consensus.py::OracleVNext5Engine` |
| **`⚽ ±Δ Swing`** | Match-specific expected goal swing (`±` goals) combining Poisson variance + disagreement across the 5 models. | Smaller `±Δ` (e.g. `±0.82`) = tighter, more predictable match; larger (`±0.91`) = wider variance. | `vnext5_consensus.py` (`swing_mult = 0.56`) |
| **`Goal Range`** | Expected core goal window (`Low–High`, e.g. `1-3g`, `2-4g`, `2-5g`). | Built around `Total Goals (5-Model Exp) ± Swing`. | `vnext5_consensus.py` |
| **`Highest Conviction Goals`** | Single most probable exact total-goal bucket (`0g` through `5+g`) and its probability. | E.g. `2g (25.8%)` or `5+g (27.7%)`. Full 6-bucket heatmap lives on **Tab 2**. | `predict_all_upcoming_universe.py::compute_highest_conviction_goal` |
| **`Chaos / Tail Watch`** | Val-verified heavy-tail shootout (`4+` goals) or blowout (`3+` margin) risk alert. | Uses **reconciled vNext.5 `P(4+g)`** (`-12.6` to `-20.5 bps` better Brier on `3/3` Val folds) + league-native percentiles + `0.85×` blowout damping. | `predict_all_upcoming_universe.py::compute_chaos_tail_watch` |
| **`Top-3 Consensus Scores`** | Top 3 highest-probability exact scorelines straight from the reconciled 9×9 matrix. | E.g. `1-1 (11.8%) \| 2-1 (10.0%) \| 1-0 (8.4%)`. Shows the full scoreline neighborhood around `Most Likely Score`. | `vnext5_consensus.py::top3_scores_from_matrix` |
| **`Over 2.5 Prob %` / `Under 2.5 Prob %`** | Model's calibrated probability of `3+` goals vs `0–2` goals (**Zero O/U odds used in training!**). | Sum to `100.0%`. Audited under Law 11 against Bet365 closing lines. | `vnext2_pipeline.py` & `vnext5_consensus.py` |
| **`O2.5 Conviction`** | 5-tier conviction badge separating real Over/Under edges from the `45–55%` noise band. | Verified across `1,800` Val matches (`🔥 Strong Over ≥60%` hit `65–75%`; `❄️ Strong Under ≤40%` hit `59.5%`). | `predict_all_upcoming_universe.py::format_market_conviction` |
| **`BTTS Yes Prob %` / `BTTS No Prob %`** | Model's calibrated probability that both teams score at least 1 goal (**Zero BTTS odds used in training!**). | Sum to `100.0%`. Audited under Law 11 against Bet365 closing lines. | `vnext2_pipeline.py` & `vnext5_consensus.py` |
| **`BTTS Conviction`** | 5-tier conviction badge for Both Teams to Score. | `🔥 Strong Yes ≥60%` hit `68.2%` in EPL Val; `❄️ Strong No ≤40%` is best in low-block leagues (`Serie A`, `Ligue 1`, `Championship`). | `predict_all_upcoming_universe.py::format_market_conviction` |
| **`Shock Alert`** | Plain-English flag when Bet365 odds strongly disagree with our pure form/Elo baseline. | `Heavy Favorite`, `Goal-Fest Alert`, `Tight Grind Alert`, `Bookie Flip (News/Injury)`, `Line Move (Draw Risk)`, or `Routine Match`. | `scoreline_harmonizer.py::compute_3d_market_shocks` |
| **`Home Win %` / `Draw %` / `Away Win %`** | Model's 1X2 outcome probabilities from the scoreline matrix. | Sum to `100.0%`. | `vnext2_pipeline.py::_extract_dibp_matrix_metrics` |
| **`Winner Shock` / `Tempo Shock` / `BTTS Shock`** | Numeric magnitude of market-vs-model divergence across Winner (`0–10`), Tempo (`-10..+10`), and BTTS (`-10..+10`). | Large values flag breaking injury/lineup news or sharp money movement. | `scoreline_harmonizer.py::compute_3d_market_shocks` |
| **`Flip Risk %` / `Flip Risk Flag`** | Exact probability that the **opposite** team wins against our predicted `Most Likely Score`. | `0.0% Safe (Draw)` if MLS is a draw; `<20% Low Risk`; `20–35% Moderate`; `>35% High Flip Risk`. | `predict_all_upcoming_universe.py::compute_flip_risk` |
| **`P(DC 1X)` / `P(DC X2)` / `Odds 1X` / `Odds X2`** | Double Chance model probabilities (`Home or Draw`, `Away or Draw`) + best executable retail or dutched 1X2 odds. | Used to verify `0` Double-Chance directional contradictions. | `scoreline_harmonizer.py::compute_executable_dc_odds` |
| **`Mkt 1 / X / 2 / O2.5 / BTTS Y`** | Live Bet365 market decimal odds scraped from OddsPortal. | Reference market prices for EV & Law 11 auditing (never leaked into target-market model inputs!). | `soccer_upcoming.csv` |
| **`Totals Bet` / `BTTS Bet` / `Engine Note`** | Strict Law 11 automated betting gate decision (`Odds ≥ 1.50`, `EV ≥ 1.05`, `3/3` positive Val folds, Val Brier `≤ +4.0 bps`). | Prints `PASS (...)` with the exact safety reason whenever a stream is capital-protected, or exact `ACTIONABLE` stake & EV when all gates pass. | `probability_gates.py` & `vnext2_pipeline.py` |

### Other Tabs in `soccer_upcoming_predictions.xlsx`
* **Tab 2 — `Goal Distribution (0g-5+g)`**: Full 6-bucket probability heatmap (`0g`, `1g`, `2g`, `3g`, `4g`, `5+g`) for every match; the bright green peak cell matches `Highest Conviction Goals` on Sheet 1.
* **Tab 3 — `Model Consensus (Deep Dive)`**: Zero-black-box breakdown of every individual model by name (`DIBP-MLE`, `XGBoost-Poisson`, `LightGBM-Poisson`, all 5 Min-Delta residual models `LightGBM-L1`, `CatBoost-MAE`, `XGBoost-PseudoHuber`, `Huber Linear`, `Quantile-0.50`, `5M Spread`, `5M Vote Tally`, plus plain-English Encyclopedia specialists on non-v5 leagues) and a **Plain-English Consensus Breakdown** sentence.
* **Tab 4 — `Dixon Coles Matrix (Tier 1)`**: Full-Time & Half-Time 6×6 scoreline probability heatmaps sorted chronologically by kickoff, with **Gold MLS highlight**, **Bottom Summary Footer** (`Matrix Implied 1X2 • O2.5 | BTTS` + `Top 3`), and **Smart Filter Columns `A–D`** (`Country`, `Competition`, `Kickoff`, `Match`) stamped on every row of each 12-row block so Excel AutoFilter keeps every matrix 100% intact.
* **Tab 5 — `Competition Summary`**: Rollup table by league & tier (match count, average `λH`, `λA`, `O2.5 %`, `BTTS %`, `Home Win %`, `Flip Risk %`).
* **Tab 6 — `Glossary & Legend`**: In-workbook mirror of this Ground Glossary.

---

## 3. High-Level & Low-Level Mathematics + Exact Code Map

### A. Diagonal-Inflated Bivariate Poisson (`DIBP-MLE`) Scoreline Matrix
* **Plain English**: Models Home goals ($H$) and Away goals ($A$) as Poisson scoring processes, then applies two real-world football corrections: **Dixon-Coles low-score correlation ($\rho$)** for `0-0, 1-0, 0-1, 1-1` tactical tension, and **Diagonal Inflation ($\delta_{\text{diag}}$)** to match real draw rates (`0-0, 1-1, 2-2`).
* **Equation**:
$$P(H=h, A=a) \propto \tau_{\rho}(h, a)\,\frac{\lambda_H^h e^{-\lambda_H}}{h!}\,\frac{\lambda_A^a e^{-\lambda_A}}{a!} + \delta_{\text{diag}}\,\mathbf{1}_{h=a}$$
* **Where Used**: [`dixon_coles_mle.py`](file:///d:/Project/Desk/sports/soccer/engine/dixon_coles_mle.py) (L-BFGS-B time-decayed MLE with decay `dc_xi`) & [`vnext2_pipeline.py::_build_upgraded_dibp_matrix`](file:///d:/Project/Desk/sports/soccer/engine/vnext2_pipeline.py) (9×9 normalized grid).

### B. Oracle vNext.5 — 3-Head Orthogonal Consensus & 5-Model Min-Delta Ensemble
* **Plain English**: Instead of asking one model to do everything, we split the match into **3 specialized heads** trained strictly on `Train → Val` with **zero target-market odds**:
  1. **Head 1 (Direction)**: Anchored to DIBP-MLE + Train-fit Festive/Jan parity prior → $[P(H), P(X), P(A)]$.
  2. **Head 2A (Probability Goal Energy — Poisson Mean)**: Blends `XGBoost-Poisson` + `LightGBM-Poisson` + `DIBP Total` with a structural floor $w_{\text{DIBP}} \ge 0.65$:
$$\mu_{\text{H2A}} = w_1 \hat{\mu}_{\text{XGB}} + w_2 \hat{\mu}_{\text{LGB}} + w_{\text{DIBP}} (\lambda_H + \lambda_A), \quad w_{\text{DIBP}} \ge 0.65$$
     This drives the `0g..5+g` bins and `Over 2.5 Prob %`.
  3. **Head 2B (5-Model Min-Delta Residual Consensus)**: Five diverse MAE-minimizing model families (`LightGBM-L1`, `CatBoost-MAE`, `XGBoost-PseudoHuber`, `Huber Linear`, `Quantile-0.50`) each predict the residual error $r_m = \text{Actual Total} - (\lambda_H + \lambda_A)$ from 32 pre-match form/fatigue/table-stakes clues:
$$\hat{T}_{5M} = (1 - \alpha)(\lambda_H + \lambda_A) + \alpha \sum_{m=1}^{5} w_m \big(\lambda_H + \lambda_A + \hat{r}_m\big)$$
     Each model casts an integer vote $\text{round}(\hat{T}_m)$, producing **`Likely Total (Int)`** and **`Goal Consensus %`** (`5/5`..`Split`).
  4. **Head 3 (BTTS)**: Calibrated DIBP / IPFP BTTS probability (zero BTTS odds).
* **Where Used**: [`vnext5_consensus.py::OracleVNext5Engine`](file:///d:/Project/Desk/sports/soccer/engine/vnext5_consensus.py).

### C. Damped Minimum-KL IPFP Reconciler & `Model Agreement (0–100)`
* **Plain English**: Iteratively adjusts the baseline 9×9 scoreline grid $P_0$ into a reconciled grid $P$ so that its row/column sums match Head 1 (1X2), Head 2A (`0g..5+g`), and Head 3 (`BTTS`) simultaneously with the **smallest possible distortion** (Minimum KL Divergence).
* **Equation**:
$$D_{\text{KL}}(P \,\|\, P_0) = \sum_{h,a} P(h,a)\,\ln\frac{P(h,a)}{P_0(h,a)}, \qquad \text{Agreement} = \text{clip}\!\left(100 \cdot e^{-8 \cdot D_{\text{KL}}(P \,\|\, P_0)},\; 0,\; 100\right)$$
* **Where Used**: [`vnext5_consensus.py::reconcile_3heads_ipfp`](file:///d:/Project/Desk/sports/soccer/engine/vnext5_consensus.py).

### D. Marginal-Consistent L2 Coherent Bayes Scoreline Decoder (`Most Likely Score`)
* **Plain English**: Searches all valid scorelines $(h, a)$ that are **100% coherent** with `Over 2.5` ($h+a \ge 3 \iff P(\text{O2.5}) \ge 0.50$), `BTTS` ($h \ge 1 \land a \ge 1 \iff P(\text{BTTS}) \ge 0.50$), and Double-Chance direction (`0` contradictions), minimizing expected risk:
$$(h^*, a^*) = \arg\min_{(h,a)\in\mathcal{C}} \Big[ -w_p P(h,a) + w_{L2}\big((h - \tilde{\lambda}_H)^2 + (a - \tilde{\lambda}_A)^2\big) + \alpha_{\text{flip}}\,P_{\text{opposite}} \Big]$$
  * **Fair `0–0` Grind Calibration**: When `Under 2.5` + `BTTS No` + true coin-flip (`|P(H) - P(A)| < 0.10` & `P(0-0) ≥ 9.5%`) all fire together, `(0,0)` receives `0.42×` distance damping so genuine `0–0` deadlocks aren't unfairly killed by quadratic L2 distance.
* **Where Used**: [`vnext2_pipeline.py::_project_coherent_bayes_scoreline`](file:///d:/Project/Desk/sports/soccer/engine/vnext2_pipeline.py).

### E. `Winner Confidence`, `⚽ ±Δ Swing`, and `Chaos / Tail Watch`
* **Winner Confidence (0–100)**: Scaled margin between the #1 and #2 most likely 1X2 outcome:
$$\text{WinnerConf} = \text{clip}\!\left(\frac{p_{(1)} - p_{(2)}}{0.46} \times 100,\; 0,\; 100\right)$$
* **`⚽ ±Δ Swing`**: Combines inherent Poisson goal variance with epistemic disagreement ($\sigma_{5M}$) across the 5 ML models:
$$\Delta_{\text{swing}} = 0.56 \sqrt{\text{Var}_{\text{bins}}(G) + \sigma_{5M}^2}$$
* **`Chaos / Tail Watch`**: Uses the **reconciled vNext.5** tail probability $P(G \ge 4) = P(4g) + P(5\text{+g})$ (proven `-12.6 bps` EPL / `-20.5 bps` Championship across `3/3` Val folds), damped `3+` margin blowout risk $P_{\text{blow}} = 0.85 \cdot P(|H-A| \ge 3)$, and league-native Poisson percentiles anchored to each league's real historical `avg_goals`.
* **Where Used**: [`vnext5_consensus.py`](file:///d:/Project/Desk/sports/soccer/engine/vnext5_consensus.py) & [`predict_all_upcoming_universe.py`](file:///d:/Project/Desk/sports/soccer/scripts/predict_all_upcoming_universe.py).

### F. Law 11 Calibration, EV vs. Vig & "When Does a Bet Get Approved?"
* **Why a `🏆 A+ Lock` (`64%` Over 2.5) Can Still Be `PASS` (EV vs. Bookmaker Vig)**:
  * Every bookmaker builds a **`~5%` vig (house fee)** into its odds (like paying `1.90` instead of `2.00` on a fair 50/50 coin flip).
  * **Expected Value Formula**: $\text{EV} = p_{\text{model}} \times \text{Odds}$. You only make money long-term when $\text{EV} > 1.00$ — and we enforce a hard **margin-of-safety floor of $\text{EV} \ge 1.05$ (`+5.0%` edge)** and **`Odds ≥ 1.50`**.
  * **Example of a `PASS` (Agreement = Vig Eats You)**: Oracle says `Over 2.5 = 63.6%` (fair break-even odds = $1/0.636 = 1.572$). Bet365 agrees and only pays `1.55`. $\text{EV} = 0.636 \times 1.55 = 0.986$ (`-1.4%` EV). Even though the bet wins `63.6%` of the time, taking `1.55` loses `-1.4u` per `100u` long-term → **`PASS`**.
  * **Example of an `APPROVED` Bet (Disagreement Beats Vig)**:
    1. **3-Era Stress Test (`3/3` Positive Val Folds)**: Before *any* league can bet automatically, its `900`-match Validation history is split into **3 consecutive 300-match eras** (`Fold 1: 1–300`, `Fold 2: 301–600`, `Fold 3: 601–900`). The league must finish profitable ($\ge +0.20u$) in **ALL 3 eras (`3/3`)** AND keep Val Brier within `≤ +4.0 bps` of Bet365. Failing even 1 fold locks the stream **`OFF (CAPITAL PROTECTED)`**.
    2. **Odds Floor**: Bet365 offers `BTTS No @ 1.91` (`≥ 1.50` ✅ — Bet365 implies `~50%`).
    3. **Model Disagreement**: Our Oracle (using zero BTTS odds) calculates `BTTS No = 56.7%` (fair odds = `1.76`).
    4. **EV Clears `+5%` Floor**: $\text{EV} = 0.567 \times 1.91 = \mathbf{1.083}$ (**`+8.3%` EV** ✅) → **`APPROVED (ACTIONABLE | Flat 1.0u)`**!
  * **How Sharp Desks Use `🏆 A+ Lock` When Pre-Match Odds Are Too Tight (`1.48`)**: Wait `15–20` goalless minutes in-play until Over 2.5 drifts from `1.48 → 1.85+` ($0.666 \times 1.85 = +23\%$ EV), or grab softer opening lines `48h` before kickoff.
* **Where Used**: [`probability_gates.py`](file:///d:/Project/Desk/sports/soccer/engine/probability_gates.py), [`scoreline_harmonizer.py`](file:///d:/Project/Desk/sports/soccer/engine/scoreline_harmonizer.py), and [`vnext2_pipeline.py`](file:///d:/Project/Desk/sports/soccer/engine/vnext2_pipeline.py).

### G. Brier Score & Negative `bps` (Law 11 Accuracy vs. Bet365 Closing Line)
* **Plain English**: **Brier Score** is the probability-forecasting equivalent of a **golf score** — it measures average squared prediction error, so **lower is better** (`0.0000` = perfect crystal ball; `0.2500` = 50/50 coin flip).
* **What `bps` Means**: **`1 bp` (basis point) = `0.0001`**. We compare our out-of-sample Brier Score directly against Bet365's Power-devigged closing line:
$$\Delta\text{Brier (bps)} = \big(\text{Brier}_{\text{Oracle}} - \text{Brier}_{\text{Bet365 Closing}}\big) \times 10{,}000$$
* **Negative `bps` = GOOD | Positive `bps` = BAD**:
  * **Negative (e.g., `-13.5 bps`)**: Our error is **smaller** than Bet365's closing line — Oracle out-predicted the closing market *without even seeing that market's odds* (e.g., `Italy Serie B -13.5 / -15.9 bps`, `Japan J1 -11.9 / -10.6 bps`, `EPL -2.9 / -9.6 bps`).
  * **`0.0 bps`**: Dead heat with Bet365's closing line.
  * **Positive (e.g., `+26.7 bps`)**: Bet365's closing line was sharper than our model on that market.
* **Brier vs. Closing-Line PnL**: Beating Bet365's closing Brier proves genuine forecasting skill, but does **not** automatically trigger bets — a live bet must *also* overcome Bet365's `~5%` closing vig **and** clear our `+5%` EV safety floor (`EV ≥ 1.05`) across `3/3` positive Validation folds.
* **Where Used**: [`vnext2_pipeline.py`](file:///d:/Project/Desk/sports/soccer/engine/vnext2_pipeline.py) (`Paired Diebold-Mariano` Law 11 audit on Sheet 3 of every league workbook) & [`oracle_champions_registry.json`](file:///d:/Project/Desk/sports/soccer/reports/oracle_champions_registry.json).
