# 📋 Oracle Quantitative Soccer Syndicate — Continuous Improvement Kanban (Kaizen Board)
**Owner**: Director & Antigravity | **Engine Standard**: Oracle vNext.4 (Option B-2.1 DIBP-MLE + Marginal-Consistent L2 Bayes Decoding)  
**Audit Source**: [`sports/soccer/data/oracle_predictions_master_ledger.csv`](file:///d:/Project/Desk/sports/soccer/data/oracle_predictions_master_ledger.csv) & [`sports/soccer/reports/oracle_live_audit_scorecard.xlsx`](file:///d:/Project/Desk/sports/soccer/reports/oracle_live_audit_scorecard.xlsx)

> **Operating Rule**: Every live audit finding enters `🔍 Backlog`, is tested strictly on `Train + 3-Fold Val` inside `🧪 In R&D` (never peeking at `test_slate_300.csv`), and moves either to `✅ Verified & Shipped` (if it passes Law 11 + Improve-or-Keep) or `🪦 Killed (Failed Math)` with zero ego.

---

## 🔍 Backlog (Live Audit & Expansion Queue)
- [ ] **Onboard High-Priority Green Tier Leagues on vNext.4**: `England / Championship`, `Scotland / Premiership`, `Spain / LaLiga`, `Portugal / Liga Portugal`, `Germany / 2. Bundesliga`.
- [ ] **Early-Line vs. Closing-Line Value (CLV) Study**: Accumulate `>= 200` multi-day snapshots (`Snapshot_Date` 24–72h before kickoff vs closing odds in `soccer_historical.csv`) to test whether early-week edges outperform closing-vig edges on `CAPITAL PROTECTED` leagues (EPL, Belgium, A-League).
- [ ] **Belgium Away-Goal Drift Check**: Monitor live settled Belgium Jupiler Pro League matches to see if 2025–26 away-scoring strength (`scale_a=0.933` fitted on 2022–25 Val) persists into 2027.
- [ ] **Upgrade Legacy vNext.3 Leagues to vNext.4**: Evaluate `Italy Serie B`, `France Ligue 1`, `Norway Eliteserien`, and `UEFA Conference League` on Val-only L2 Coherent Bayes decoding (keeping only if Improve-or-Keep passes!).

---

## 🧪 In R&D (Strictly Train + 3-Fold Val)
- [ ] **Live Post-Match Settlement & Miss Autopsy Loop**: Initial Boxing Day 2026 (`391`-match snapshot) seeded into `oracle_predictions_master_ledger.csv` and auto-settled against `soccer_historical.csv` — tracking rolling live Brier vs closing Bet365 and Miss Autopsy patterns.

---

## ✅ Verified & Shipped
- [x] **Append-Only Date-Stamped Master Prediction Ledger + Settlement Scorecard (`27 Dec 2026`)**: `prediction_ledger.py` + `settle_predictions_ledger.py` + 3-tab `oracle_live_audit_scorecard.xlsx`.
- [x] **Institutional Dark-Mode HTML Matchday Briefings (`26 Dec 2026`)**: `briefing_html_builder.py` + permanent `reports/<league>_upcoming_matchday_briefing.{md,html}` standard across EPL, Belgium, Serie B, and A-League.
- [x] **Oracle vNext.4 Institutional Scoreline Standard (`26 Dec 2026`)**: Forward-Coherent DIBP-MLE + Marginal-Consistent L2 Bayes Decoding (`100.0%` Over 2.5 & BTTS coherence, `0` DC contradictions, anti-mode-collapse sharpness). Validated on Belgium Jupiler Pro League (`BTTS -4.7 bps`, `25` exact hits, `28.0%` draws) and Australia A-League (`BTTS -4.2 bps`, `OU2.5 +1.7 bps`).
- [x] **Zero-FDUK Multi-Paradigm Encyclopedia Engine (`vNext.3`)**: `10/14` Green Tier leagues beating closing Bet365 Brier out-of-sample, `+147.04u` PnL gain & `-93.0%` drawdown reduction vs legacy goals-only baseline.

---

## 🪦 Killed (Failed Math — Do Not Repeat)
- [x] **Split-Brain Tree Betting When `p_display` Disagrees (`disp_ev < 1.00`)**: Rejected across `3,600` blind matches (`+0.32u -> -13.87u`, Max DD `10.80u -> 21.80u`) due to systematic adverse selection against sharp closing lines.
- [x] **Quantile Step Scoreline Thresholds (`q_dr_00 / q_dr_22`) on High-Scoring Leagues**: Caused `72.9%` Over 2.5 coherence and `0-0` / `1-1` spam on `3.0`-xG Belgian matches — permanently superseded by Marginal-Consistent L2 Bayes Decoding (`100.0%` coherence).
- [x] **L1-MAE Coherent Decoding on Right-Skewed Football Counts**: Shrank upper-tail mismatches (`5-1`, `6-1`) into `2-1` / `2-2` draw-hiding (`73` predicted `2-2`s vs `18` actual) — permanently upgraded to L2 Mean-Matching (`2-2` cut to `33`, exact hits `+56%`).
