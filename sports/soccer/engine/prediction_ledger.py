"""
sports/soccer/engine/prediction_ledger.py
========================================================================================
Append-Only Date-Stamped Master Prediction Ledger (EPL 300-Audit Canonical Layout)
========================================================================================
Stores every live prediction snapshot in:
    `sports/soccer/data/oracle_predictions_master_ledger.csv`

Mirrors the exact clean column layout of `premier_league_season_audit_300_matches.xlsx`
("what we thought it would be vs. what it turned out to be") plus `Snapshot Date`,
`Engine Tier`, `Country`, `Competition`, `Status`, and `Match_URL` for zero-overwrite
multi-day tracking and automatic post-match settlement.

Key Invariants:
  1. Composite Primary Key: `(Snapshot Date, Match_URL, Engine Tier)`.
     - Predicting the same match across multiple days preserves EVERY date-stamped row.
     - Re-running on the same day refreshes only `PENDING` rows (never overwrites
       already-settled rows).
  2. Writes UTF-8 with BOM (`utf-8-sig`) and Excel-safe spaced scores (`2 - 1`) so
     Windows Excel never corrupts accents or turns scores into dates (`2-Jan`).
========================================================================================
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
MASTER_LEDGER_PATH = ROOT / "sports/soccer/data/oracle_predictions_master_ledger.csv"

LEDGER_COLUMNS = [
    "Snapshot Date",
    "Engine Tier",
    "Model Version",
    "Country",
    "Competition",
    "Date",
    "Time",
    "Home Team",
    "Away Team",
    "Exp Goals H (λH)",
    "Exp Goals A (λA)",
    "Attack Threat Balance Bar",
    "Shock Alert",
    "Winner Shock (0-10)",
    "Most Likely Score",
    "Actual Score",
    "Tempo Shock (-10..+10)",
    "Over 2.5 Prob %",
    "Under 2.5 Prob %",
    "BTTS Shock (-10..+10)",
    "BTTS Yes Prob %",
    "BTTS No Prob %",
    "P(DC 1X)",
    "P(DC X2)",
    "Odds 1X",
    "Odds X2",
    "Mkt 1",
    "Mkt X",
    "Mkt 2",
    "Mkt O2.5",
    "Mkt BTTS Y",
    "Totals Bet (O/U 2.5)",
    "BTTS Bet (Yes/No)",
    "Totals Result",
    "BTTS Result",
    "Totals PnL",
    "BTTS PnL",
    "Status",
    "Match_URL",
]


def _normalize_url(u: object) -> str:
    s = str(u or "").strip()
    return s.rstrip("/") if s and s.lower() != "nan" else ""


def _clean_engine_tier(val: object) -> str:
    s = str(val or "").strip()
    s = "".join(ch for ch in s if ord(ch) < 128).strip()
    return s or "VANILLA DC (Universe)"


def _excel_safe_score(val: object) -> str:
    """Formats '2-1' as '2 - 1' so Excel NEVER auto-converts CSV scores into '2-Jan' / '1-Apr'."""
    s = str(val or "").strip()
    if not s or "-" not in s:
        return s
    parts = [p.strip() for p in s.split("-", 1)]
    if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
        return f"{parts[0]} - {parts[1]}"
    return s


def _atomic_write_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".csv.tmp")
    df.to_csv(tmp, index=False, encoding="utf-8-sig")
    os.replace(tmp, path)


def _clean_odds(val: object) -> object:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return ""
    s = str(val).strip()
    return "" if s.lower() in ("", "nan", "none") else val


def append_predictions_to_master_ledger(
    out_df: pd.DataFrame,
    ledger_path: Path = MASTER_LEDGER_PATH,
    snapshot_date: str | None = None,
) -> Dict[str, int]:
    """
    Appends a date-stamped prediction snapshot from `predict_all_upcoming_universe.py`
    into `oracle_predictions_master_ledger.csv` using the clean EPL 300-audit layout.
    """
    snap_dt = snapshot_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")

    new_rows = []
    for _, r in out_df.iterrows():
        url = _normalize_url(r.get("URL", r.get("Match_URL", "")))
        tier = _clean_engine_tier(r.get("Confidence_Tier", r.get("Engine_Tier", "VANILLA DC (Universe)")))
        mod_ver = str(r.get("Model_Version", r.get("Model Version", "")) or "").strip()
        if not mod_ver:
            mod_ver = "Vanilla DC (Market-Implied)" if "VANILLA" in tier.upper() else "Oracle vNext.5"
        row_dict = {c: "" for c in LEDGER_COLUMNS}
        row_dict.update({
            "Snapshot Date": snap_dt,
            "Engine Tier": tier,
            "Model Version": mod_ver,
            "Country": str(r.get("Country", "")).strip(),
            "Competition": str(r.get("Competition", "")).strip(),
            "Date": str(r.get("Date", "")).strip(),
            "Time": str(r.get("Time", "")).strip(),
            "Home Team": str(r.get("HomeTeam", r.get("Home Team", ""))).strip(),
            "Away Team": str(r.get("AwayTeam", r.get("Away Team", ""))).strip(),
            "Exp Goals H (λH)": r.get("Exp_H", ""),
            "Exp Goals A (λA)": r.get("Exp_A", ""),
            "Attack Threat Balance Bar": str(r.get("Threat_Bar", "")).strip(),
            "Shock Alert": str(r.get("Shock_Alert", "")).strip(),
            "Winner Shock (0-10)": r.get("Winner_Shock", ""),
            "Most Likely Score": _excel_safe_score(r.get("Most_Likely_Score", "")),
            "Actual Score": "",
            "Tempo Shock (-10..+10)": r.get("Tempo_Shock", ""),
            "Over 2.5 Prob %": r.get("Over_25_Pct", ""),
            "Under 2.5 Prob %": r.get("Under_25_Pct", ""),
            "BTTS Shock (-10..+10)": r.get("BTTS_Shock", ""),
            "BTTS Yes Prob %": r.get("BTTS_Yes_Pct", ""),
            "BTTS No Prob %": r.get("BTTS_No_Pct", ""),
            "P(DC 1X)": r.get("P_DC_1X", ""),
            "P(DC X2)": r.get("P_DC_X2", ""),
            "Odds 1X": _clean_odds(r.get("Odds_1X", "")),
            "Odds X2": _clean_odds(r.get("Odds_X2", "")),
            "Mkt 1": _clean_odds(r.get("FT_HomeOdds", "")),
            "Mkt X": _clean_odds(r.get("FT_DrawOdds", "")),
            "Mkt 2": _clean_odds(r.get("FT_AwayOdds", "")),
            "Mkt O2.5": _clean_odds(r.get("OU25_Over", "")),
            "Mkt BTTS Y": _clean_odds(r.get("BTTS_Yes_Odds", "")),
            "Totals Bet (O/U 2.5)": str(r.get("Totals_Bet", "")).strip(),
            "BTTS Bet (Yes/No)": str(r.get("BTTS_Bet", "")).strip(),
            "Totals Result": "",
            "BTTS Result": "",
            "Totals PnL": "",
            "BTTS PnL": "",
            "Status": "PENDING",
            "Match_URL": url,
        })
        new_rows.append(row_dict)

    new_df = pd.DataFrame(new_rows, columns=LEDGER_COLUMNS)

    if ledger_path.exists():
        existing = pd.read_csv(ledger_path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
        # Only retain prior rows if they already match the clean canonical schema
        if "Snapshot Date" in existing.columns and "Home Team" in existing.columns:
            for c in LEDGER_COLUMNS:
                if c not in existing.columns:
                    existing[c] = "Pre-Tag / Legacy" if c == "Model Version" else ""
            existing.loc[existing["Model Version"].astype(str).str.strip() == "", "Model Version"] = "Pre-Tag / Legacy"
            existing = existing[LEDGER_COLUMNS]
            existing["Engine Tier"] = existing["Engine Tier"].map(_clean_engine_tier)
            existing["Most Likely Score"] = existing["Most Likely Score"].map(_excel_safe_score)
            existing["Actual Score"] = existing["Actual Score"].map(_excel_safe_score)
        else:
            existing = pd.DataFrame(columns=LEDGER_COLUMNS)
    else:
        existing = pd.DataFrame(columns=LEDGER_COLUMNS)

    def _key(df_in: pd.DataFrame) -> pd.Series:
        return (
            df_in["Snapshot Date"].astype(str)
            + "||"
            + df_in["Match_URL"].astype(str)
            + "||"
            + df_in["Engine Tier"].astype(str)
        )

    existing_keys = set(_key(existing)) if len(existing) else set()
    settled_keys = set(_key(existing[existing["Status"] == "SETTLED"])) if len(existing) else set()
    new_keys = set(_key(new_df))

    keep_mask = ~((_key(existing).isin(new_keys)) & (existing["Status"] != "SETTLED")) if len(existing) else pd.Series(dtype=bool)
    kept_existing = existing[keep_mask].copy() if len(existing) else existing
    add_df = new_df[~_key(new_df).isin(settled_keys)].copy()

    added_new = int((~_key(add_df).isin(existing_keys)).sum())
    updated_same_day = int((_key(add_df).isin(existing_keys)).sum())

    combined = pd.concat([kept_existing, add_df], ignore_index=True)
    combined = combined.sort_values(
        ["Snapshot Date", "Date", "Time", "Country", "Competition", "Home Team"],
        ascending=True,
    ).reset_index(drop=True)
    _atomic_write_csv(combined, ledger_path)

    return {
        "total_ledger_rows": len(combined),
        "added_new": added_new,
        "updated_same_day": updated_same_day,
        "snapshot_date": snap_dt,
    }
