"""
sports/soccer/engine/prediction_ledger.py
========================================================================================
Append-Only Date-Stamped Master Prediction Ledger (Zero-Overwrite CLV & Audit SSOT)
========================================================================================
Stores every live prediction snapshot in:
    `sports/soccer/data/oracle_predictions_master_ledger.csv`

Key Invariants:
  1. Composite Primary Key: `(Snapshot_Date, Match_URL, Engine_Tier)`.
     - Predicting the same match on Friday (early odds) and Sunday (closing odds)
       preserves BOTH rows so we can track Early-vs-Closing Line Value (CLV) and
       model stability over time.
     - Re-running on the same `Snapshot_Date` upserts ONLY `PENDING` rows so we never
       create same-day junk duplicates or touch already-settled history.
  2. Atomic CSV write via temporary file + `os.replace()` (zero corruption risk).
========================================================================================
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Tuple

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
MASTER_LEDGER_PATH = ROOT / "sports/soccer/data/oracle_predictions_master_ledger.csv"

LEDGER_COLUMNS = [
    "Snapshot_Date",
    "Predicted_At_UTC",
    "Engine_Tier",
    "Country",
    "Competition",
    "Match_Date",
    "Kickoff_Time",
    "HomeTeam",
    "AwayTeam",
    "Match_URL",
    "Exp_Goals_H",
    "Exp_Goals_A",
    "Most_Likely_Score",
    "Prob_Over25",
    "Prob_BTTS",
    "Prob_1X",
    "Prob_X2",
    "Odds_1",
    "Odds_X",
    "Odds_2",
    "Odds_O25",
    "Odds_U25",
    "Odds_BTTS_Y",
    "Odds_BTTS_N",
    "Totals_Bet",
    "BTTS_Bet",
    "Shock_Alert",
    "Status",
    "Actual_Score",
    "Actual_H",
    "Actual_A",
    "Exact_Hit",
    "Dir_Hit",
    "Opposite_Flip",
    "Goal_MAE",
    "O25_Hit",
    "BTTS_Hit",
    "Brier_O25_Mod",
    "Brier_O25_Mkt",
    "Brier_BTTS_Mod",
    "Brier_BTTS_Mkt",
    "Closing_O25_Over",
    "Closing_BTTS_Yes",
    "Ticket_Market",
    "Ticket_Pick",
    "Ticket_Odds",
    "Ticket_Result",
    "Ticket_PnL",
    "Settled_At_UTC",
]


def _normalize_url(u: object) -> str:
    s = str(u or "").strip()
    return s.rstrip("/") if s and s.lower() != "nan" else ""


def _atomic_write_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".csv.tmp")
    df.to_csv(tmp, index=False, encoding="utf-8")
    os.replace(tmp, path)


def append_predictions_to_master_ledger(
    out_df: pd.DataFrame,
    ledger_path: Path = MASTER_LEDGER_PATH,
    snapshot_date: str | None = None,
) -> Dict[str, int]:
    """
    Appends a date-stamped prediction snapshot from `predict_all_upcoming_universe.py`
    into `oracle_predictions_master_ledger.csv` without ever overwriting prior days
    or already-settled rows.
    """
    now_utc = datetime.now(timezone.utc)
    snap_dt = snapshot_date or now_utc.strftime("%Y-%m-%d")
    ts_utc = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    new_rows = []
    for _, r in out_df.iterrows():
        url = _normalize_url(r.get("URL", r.get("Match_URL", "")))
        tier = str(r.get("Confidence_Tier", r.get("Engine_Tier", "Vanilla DC"))).strip()
        row_dict = {c: "" for c in LEDGER_COLUMNS}
        row_dict.update({
            "Snapshot_Date": snap_dt,
            "Predicted_At_UTC": ts_utc,
            "Engine_Tier": tier,
            "Country": str(r.get("Country", "")).strip(),
            "Competition": str(r.get("Competition", "")).strip(),
            "Match_Date": str(r.get("Date", r.get("Match_Date", ""))).strip(),
            "Kickoff_Time": str(r.get("Time", r.get("Kickoff_Time", ""))).strip(),
            "HomeTeam": str(r.get("HomeTeam", "")).strip(),
            "AwayTeam": str(r.get("AwayTeam", "")).strip(),
            "Match_URL": url,
            "Exp_Goals_H": r.get("Exp_H", r.get("Exp_Goals_H", "")),
            "Exp_Goals_A": r.get("Exp_A", r.get("Exp_Goals_A", "")),
            "Most_Likely_Score": str(r.get("Most_Likely_Score", "")).strip(),
            "Prob_Over25": round(float(r["Over_25_Pct"]) / 100.0, 4) if pd.notna(r.get("Over_25_Pct")) else "",
            "Prob_BTTS": round(float(r["BTTS_Yes_Pct"]) / 100.0, 4) if pd.notna(r.get("BTTS_Yes_Pct")) else "",
            "Prob_1X": r.get("P_DC_1X", ""),
            "Prob_X2": r.get("P_DC_X2", ""),
            "Odds_1": r.get("FT_HomeOdds", ""),
            "Odds_X": r.get("FT_DrawOdds", ""),
            "Odds_2": r.get("FT_AwayOdds", ""),
            "Odds_O25": r.get("OU25_Over", ""),
            "Odds_U25": r.get("OU25_Under", ""),
            "Odds_BTTS_Y": r.get("BTTS_Yes_Odds", r.get("BTTS_Yes", "")),
            "Odds_BTTS_N": r.get("BTTS_No", ""),
            "Totals_Bet": str(r.get("Totals_Bet", "")).strip(),
            "BTTS_Bet": str(r.get("BTTS_Bet", "")).strip(),
            "Shock_Alert": str(r.get("Shock_Alert", "")).strip(),
            "Status": "PENDING",
        })
        new_rows.append(row_dict)

    new_df = pd.DataFrame(new_rows, columns=LEDGER_COLUMNS)

    if ledger_path.exists():
        existing = pd.read_csv(ledger_path, dtype=str, keep_default_na=False)
        for c in LEDGER_COLUMNS:
            if c not in existing.columns:
                existing[c] = ""
        existing = existing[LEDGER_COLUMNS]
    else:
        existing = pd.DataFrame(columns=LEDGER_COLUMNS)

    def _key(df_in: pd.DataFrame) -> pd.Series:
        return (
            df_in["Snapshot_Date"].astype(str)
            + "||"
            + df_in["Match_URL"].astype(str)
            + "||"
            + df_in["Engine_Tier"].astype(str)
        )

    existing_keys = set(_key(existing)) if len(existing) else set()
    settled_keys = set(_key(existing[existing["Status"] == "SETTLED"])) if len(existing) else set()

    # Keep all existing rows except PENDING rows from the exact same (Snapshot_Date, URL, Tier)
    new_keys = set(_key(new_df))
    keep_mask = ~((_key(existing).isin(new_keys)) & (existing["Status"] != "SETTLED")) if len(existing) else pd.Series(dtype=bool)
    kept_existing = existing[keep_mask].copy() if len(existing) else existing

    # Never overwrite an already-settled snapshot
    add_df = new_df[~_key(new_df).isin(settled_keys)].copy()

    added_new = int((~_key(add_df).isin(existing_keys)).sum())
    updated_same_day = int((_key(add_df).isin(existing_keys)).sum())

    combined = pd.concat([kept_existing, add_df], ignore_index=True)
    combined = combined.sort_values(
        ["Snapshot_Date", "Match_Date", "Kickoff_Time", "Country", "Competition", "HomeTeam"],
        ascending=True,
    ).reset_index(drop=True)
    _atomic_write_csv(combined, ledger_path)

    return {
        "total_ledger_rows": len(combined),
        "added_new": added_new,
        "updated_same_day": updated_same_day,
        "snapshot_date": snap_dt,
    }
