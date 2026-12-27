# Desk — Quantitative Sports Syndicate

![Desk](desk_logo.jpg)

A focused, institutional quantitative sports research, forecasting, and live-audit repository covering **Soccer (Oracle vNext.4)** and **Basketball (NBA)**.

---

## Repository Layout

```text
Desk/
├── sports/
│   ├── soccer/          # Oracle Unified Single-Brain vNext.4 (Zero-FDUK)
│   │   ├── engine/      # 14 modular core engine modules (DIBP-MLE, L2 Bayes, sanitizer, ledger, HTML briefings)
│   │   ├── leagues/     # 14 trained Green Tier champions (data, bundles, 300-match audits, HTML briefings)
│   │   ├── scripts/     # Scrapers, daily sync, universal forecaster & automated post-match settlement
│   │   ├── data/        # Master SSOT historical DB, upcoming fixtures, master prediction ledger & quant telemetry
│   │   ├── reports/     # Global equity visualizer, champion registry, live 4-tab audit scorecard
│   │   └── research/    # Constitution, live state checkpoint, Continuous Improvement Kanban board
│   └── basketball/
│       └── nba/         # NBA predictive models, scripts & datasets
├── tests/               # 11-point automated engine & Zero-FDUK regression test suite
├── .agents/             # Always-on Syndicate startup rules
├── GEMINI.md            # Always-on workspace Constitution
└── requirements.txt     # Python dependencies
```

---

## Core Daily Syndicate Workflow (Soccer — Oracle vNext.4)

1. **Sync Latest Completed Results & Auto-Settle Live Predictions**:
   ```powershell
   d:\Project\Desk\.venv\Scripts\python.exe sports/soccer/scripts/sync_latest_soccer_historical.py --mode by-date --days 5
   ```
   *(Atomically merges into `soccer_historical.csv` with `0` duplicates, then automatically triggers `settle_predictions_ledger.py` to grade completed predictions in `oracle_predictions_master_ledger.csv`, log Law 11 Brier/Log-Loss/CLV into `oracle_quant_audit_telemetry.csv`, and rebuild the 4-tab `oracle_live_audit_scorecard.xlsx`.)*

2. **Scrape Next 3 Days Upcoming Fixtures**:
   ```powershell
   d:\Project\Desk\.venv\Scripts\python.exe sports/soccer/scripts/soccer_upcoming.py --days 3
   ```

3. **Score Entire Global Slate & Append Date-Stamped Snapshot to Master Ledger**:
   ```powershell
   d:\Project\Desk\.venv\Scripts\python.exe sports/soccer/scripts/predict_all_upcoming_universe.py
   ```

4. **Onboard Any of the 54 Green Tier Leagues on Oracle vNext.4**:
   ```powershell
   d:\Project\Desk\.venv\Scripts\python.exe -m sports.soccer.engine.vnext2_pipeline --country "<Country>" --competition "<Competition>"
   ```

5. **Run Full Codebase & Zero-FDUK Integrity Audit**:
   ```powershell
   d:\Project\Desk\.venv\Scripts\python.exe sports/soccer/engine/verify_codebase_integrity.py
   ```
