"""
sports/soccer/scripts/generate_league_upcoming_briefings.py
========================================================================================
Automated Per-League Upcoming Predictions + Institutional MD & HTML Matchday Briefings
========================================================================================
For every built Green Tier competition with upcoming fixtures in `soccer_upcoming.csv`:
  1. Scores fixtures using that league's exact serialized `champion_bundle.joblib`.
  2. Saves `<league>_upcoming_predictions.csv` into `leagues/<region>/<league>/reports/`.
  3. Computes Live Elo, 5-Match Elo Δ, Last-5 Form & Last-3 Tape from `<league>_clean.csv`
     plus Top-5 Scoreline Matrix cells and active +5% EV tickets (if any).
  4. Writes canonical `<league>_upcoming_matchday_briefing.md` AND renders dark-mode
     `<league>_upcoming_matchday_briefing.html` via `briefing_html_builder.py`.
========================================================================================
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sports.soccer.engine.briefing_html_builder import convert_markdown_briefing_to_html
from sports.soccer.engine.competition_registry import GREEN_54_LIST, resolve_competition
from sports.soccer.engine.data_sanitizer import canonicalize_team_name
from sports.soccer.engine.scoreline_harmonizer import harmonize_scoreline_matrix
from sports.soccer.engine.vnext2_pipeline import (
    _build_upgraded_dibp_matrix,
    _extract_dibp_matrix_metrics,
)

UPCOMING_CSV = ROOT / "sports/soccer/data/soccer_upcoming.csv"
REGISTRY_JSON = ROOT / "sports/soccer/reports/oracle_champions_registry.json"


def _compute_live_elo(hist: pd.DataFrame) -> Tuple[Dict[str, float], Dict[str, List[float]]]:
    elo: Dict[str, float] = {}
    elo_hist: Dict[str, List[float]] = {}
    for _, r in hist.iterrows():
        h, a = str(r["HomeTeam"]), str(r["AwayTeam"])
        hg, ag = int(r["FT_HomeScore"]), int(r["FT_AwayScore"])
        eh, ea = elo.get(h, 1500.0), elo.get(a, 1500.0)
        exp_h = 1.0 / (1.0 + 10.0 ** ((ea - (eh + 55.0)) / 400.0))
        res_h = 1.0 if hg > ag else (0.5 if hg == ag else 0.0)
        mov = max(1.0, math.log(abs(hg - ag) + 1.0))
        delta = 20.0 * mov * (res_h - exp_h)
        elo[h] = eh + delta
        elo[a] = ea - delta
        elo_hist.setdefault(h, []).append(elo[h])
        elo_hist.setdefault(a, []).append(elo[a])
    return elo, elo_hist


def _team_tape(hist: pd.DataFrame, elo_hist: Dict[str, List[float]], team: str) -> Dict:
    sub = hist[(hist["HomeTeam"] == team) | (hist["AwayTeam"] == team)].tail(5)
    form, gf, ga, ov, bt, last3 = [], 0, 0, 0, 0, []
    for _, r in sub.iterrows():
        is_h = str(r["HomeTeam"]) == team
        sf = int(r["FT_HomeScore"]) if is_h else int(r["FT_AwayScore"])
        sa = int(r["FT_AwayScore"]) if is_h else int(r["FT_HomeScore"])
        opp = str(r["AwayTeam"]) if is_h else str(r["HomeTeam"])
        res = "W" if sf > sa else ("D" if sf == sa else "L")
        form.append(res)
        gf += sf
        ga += sa
        if sf + sa >= 3:
            ov += 1
        if sf >= 1 and sa >= 1:
            bt += 1
        loc = "vs" if is_h else "@"
        dt_s = pd.to_datetime(r["Date_Clean"]).strftime("%d %b")
        last3.append(f"{res} {sf}-{sa} {loc} {opp} ({dt_s})")
    el = elo_hist.get(team, [1500.0])
    cur_e = float(el[-1])
    prev_e = float(el[-6]) if len(el) >= 6 else float(el[0])
    pts = sum(3 if x == "W" else (1 if x == "D" else 0) for x in form)
    return {
        "elo": cur_e,
        "delta": cur_e - prev_e,
        "form": "".join(form) if form else "-----",
        "pts": pts,
        "n": len(form),
        "gf": gf,
        "ga": ga,
        "ov": ov,
        "bt": bt,
        "last3": last3[-3:],
    }


def _short_read(th_h: int, pm_h: float, pm_a: float, po: float, pb: float, th: Dict, ta: Dict, mls: str, active_pick: str) -> str:
    if active_pick:
        return f"🎯 {active_pick}"
    elo_diff = th["elo"] - ta["elo"]
    if pm_h >= 0.62:
        return f"Heavy Home Edge (`{mls}`)"
    if pm_a >= 0.56:
        return f"Strong Away Edge (`{mls}`)"
    if pm_h >= 0.48 and th["delta"] <= -18.0:
        return f"🚨 Cold Fav Trap (`{mls}`)"
    if pm_a >= 0.45 and ta["delta"] <= -18.0:
        return f"🚨 Cold Away Fav (`{mls}`)"
    if po >= 0.60 and pb >= 0.58:
        return f"Fireworks — O2.5 + BTTS (`{mls}`)"
    if po <= 0.44:
        return f"Tight Grind — Under Lean (`{mls}`)"
    if ta["delta"] >= 25.0 and elo_diff < 80:
        return f"Hot Road Dog (`{mls}`)"
    if th["delta"] >= 25.0:
        return f"Home Momentum Surge (`{mls}`)"
    if abs(th_h - 50) <= 6:
        return f"Coin-Flip — BTTS Watch (`{mls}`)"
    return f"Directional Edge (`{mls}`)"


def _momentum_emoji(dh: float, da: float) -> str:
    if max(dh, da) >= 25.0:
        return "🔥"
    if min(dh, da) <= -20.0:
        return "⚠️"
    if dh >= 12.0 and da <= -10.0:
        return "📈"
    if da >= 12.0 and dh <= -10.0:
        return "🚀"
    return "⚖️"


def generate_for_league(spec, up_df: pd.DataFrame, reg_entry: Dict) -> Tuple[Path, Path, Path]:
    league_dir = ROOT / "sports/soccer/leagues" / spec.region_folder / spec.league_folder
    bundle_path = league_dir / "models/champion_bundle.joblib"
    clean_path = league_dir / "data" / f"{spec.league_folder}_clean.csv"
    reports_dir = league_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    bundle = joblib.load(bundle_path)
    hist = pd.read_csv(clean_path)
    hist["Date_Clean"] = pd.to_datetime(hist["Date_Clean"])
    hist = hist.sort_values("Date_Clean").reset_index(drop=True)
    _, elo_hist = _compute_live_elo(hist)

    sub_up = up_df.copy().reset_index(drop=True)
    sub_up["HomeTeam"] = sub_up["HomeTeam"].astype(str).map(canonicalize_team_name)
    sub_up["AwayTeam"] = sub_up["AwayTeam"].astype(str).map(canonicalize_team_name)
    preds = pd.DataFrame(bundle.predict_upcoming(sub_up))

    # Save per-league upcoming predictions CSV
    csv_out = reports_dir / f"{spec.league_folder}_upcoming_predictions.csv"
    preds.to_csv(csv_out, index=False)

    fwd = getattr(bundle, "forward_dc_cfg", None)
    engine_label = (
        f"Oracle vNext.4 — Forward-Coherent DIBP-MLE (`scale_h={fwd['scale_h']:.3f}`, `scale_a={fwd['scale_a']:.3f}`, `ρ={fwd['rho']:+.3f}`, `δ_diag={fwd['delta_diag']:+.3f}`) + Marginal-Consistent L2 Bayes Decoding"
        if fwd
        else f"Oracle Unified Single-Brain vNext.3 (`ρ={bundle.rho:+.3f}`, `NB_disp={bundle.dispersion:.3f}`)"
    )
    dep_status = reg_entry.get("deployment_status", "CAPITAL PROTECTED")
    cal_ov = reg_entry.get("calibration", {}).get("Totals Over 2.5", {}).get("delta_bps", 0.0)
    cal_bt = reg_entry.get("calibration", {}).get("BTTS Yes", {}).get("delta_bps", 0.0)
    last_hist_dt = hist["Date_Clean"].max().strftime("%d %b %Y")
    date_span = sorted(sub_up["Date"].astype(str).unique().tolist())
    span_str = f"{date_span[0]} – {date_span[-1]}" if len(date_span) > 1 else date_span[0]

    matrix_rows: List[str] = []
    deep_cards: List[str] = []
    takeaway_items: List[Tuple[str, str]] = []
    active_tickets: List[str] = []

    for i, row in preds.iterrows():
        h, a = str(row["HomeTeam"]), str(row["AwayTeam"])
        dt, tm = str(row["Date"]), str(row["Time"])
        lh, la = float(row["Exp_Goals_Home"]), float(row["Exp_Goals_Away"])
        po_disp = float(row["Prob_Over_2.5_%"]) / 100.0
        pb_disp = float(row["Prob_BTTS_Yes_%"]) / 100.0
        mls = str(row["Most_Likely_Score"])
        alert = str(row["Shock_Alert"])

        if fwd:
            mat = _build_upgraded_dibp_matrix(lh, la, rho=float(fwd["rho"]), delta_diag=float(fwd["delta_diag"]))
            _, _, pm_h, pm_d, pm_a, _, _, _ = _extract_dibp_matrix_metrics(mat)
        else:
            mat, _, _ = harmonize_scoreline_matrix(
                lh, la, target_over_25=po_disp, target_btts_yes=pb_disp,
                max_goals=9, dixon_coles_rho=float(bundle.rho), dispersion=float(bundle.dispersion),
            )
            pm_h = float(np.tril(mat, k=-1).sum())
            pm_d = float(np.trace(mat))
            pm_a = float(np.triu(mat, k=1).sum())

        cells = sorted([(float(mat[r, c]), f"{r}-{c}") for r in range(6) for c in range(6)], reverse=True)[:5]
        top5_str = ", ".join(f"`{sc}` ({p*100:.1f}%)" for p, sc in cells)

        th = _team_tape(hist, elo_hist, h)
        ta = _team_tape(hist, elo_hist, a)
        th_h = int(round(lh / max(0.01, lh + la) * 100))
        th_a = 100 - th_h

        picks = []
        if bool(row.get("Totals_Exec")):
            picks.append(f"Totals: {row['Totals_Decision']}")
            active_tickets.append(f"**{h} vs {a}** (`{dt} {tm}`) — `{row['Totals_Decision']}`")
        if bool(row.get("BTTS_Exec")):
            picks.append(f"BTTS: {row['BTTS_Decision']}")
            active_tickets.append(f"**{h} vs {a}** (`{dt} {tm}`) — `{row['BTTS_Decision']}`")
        active_pick_short = " | ".join(p.split("[")[0].strip() for p in picks)

        em = _momentum_emoji(th["delta"], ta["delta"])
        read_lbl = _short_read(th_h, pm_h, pm_a, po_disp, pb_disp, th, ta, mls, active_pick_short)
        short_dt = dt.replace(" 2026", "")
        matrix_rows.append(
            f"| `{short_dt} {tm}` | **{h} vs {a}** | `{th['elo']:.0f} vs {ta['elo']:.0f}` | "
            f"`{th['delta']:+.1f} / {ta['delta']:+.1f}` {em} | `{th['form']} / {ta['form']}` | "
            f"`◄ {th_h}% – {th_a}% ►` | `{lh+la:.2f}g` (`{po_disp*100:.1f}%`) | `{pb_disp*100:.1f}%` | "
            f"**`{mls}`** / **{read_lbl}** |"
        )

        # Narrative synthesis
        o1, ox, o2 = sub_up.loc[i, "FT_HomeOdds"], sub_up.loc[i, "FT_DrawOdds"], sub_up.loc[i, "FT_AwayOdds"]
        p1x, px2 = float(row["Prob_1X"]) * 100.0, float(row["Prob_X2"]) * 100.0
        b1x, bx2 = row.get("Best_Odds_1X"), row.get("Best_Odds_X2")
        elo_diff = th["elo"] - ta["elo"]
        edge_side = h if elo_diff >= 0 else a
        l3h = " | ".join(th["last3"]) if th["last3"] else "No recent league tape"
        l3a = " | ".join(ta["last3"]) if ta["last3"] else "No recent league tape"

        read_bits = []
        if abs(elo_diff) >= 150:
            read_bits.append(f"**Major Elo chasm (`{abs(elo_diff):.0f}` pts to {edge_side})**.")
        if th["delta"] >= 20 and ta["delta"] <= -10:
            read_bits.append(f"**Strong momentum swing to {h}** (`{th['delta']:+.1f}` vs `{ta['delta']:+.1f}` Elo).")
        elif ta["delta"] >= 20 and th["delta"] <= -10:
            read_bits.append(f"**Hot away momentum for {a}** (`{ta['delta']:+.1f}` vs `{th['delta']:+.1f}` Elo).")
        elif pm_h >= 0.48 and th["delta"] <= -18:
            read_bits.append(f"**Cold Favorite Trap warning**: {h} are priced as favorites (`{o1}`), but arrive on a `{th['delta']:+.1f}` Elo slide (`{th['form']}`).")
        if po_disp >= 0.60:
            read_bits.append(f"High-tempo profile (`{lh+la:.2f}g`, `O2.5 {po_disp*100:.1f}%`, `BTTS {pb_disp*100:.1f}%`).")
        elif po_disp <= 0.44:
            read_bits.append(f"Low-tempo grind (`{lh+la:.2f}g`, `Under 2.5 {(1-po_disp)*100:.1f}%`).")
        if not read_bits:
            read_bits.append(f"Balanced tactical profile (`{th_h}%–{th_a}%` threat, `{lh+la:.2f}g` expected).")
        if picks:
            read_bits.append(f"**Active +5% EV Ticket**: `{' ; '.join(picks)}`.")
        read_bits.append(f"Coherent projection lands on **`{mls}`** (`1X {p1x:.1f}%`, `X2 {px2:.1f}%`).")

        v5_line = ""
        if "Direction_Bar_3Way" in row and pd.notna(row.get("Direction_Bar_3Way")):
            wc_str = str(row.get("Winner_Confidence") or f"{int(row['Dir_Clarity'])}/100")
            gc_str = str(row.get("Goal_Consensus") or "⚪ Matrix Median")
            tg_val = float(row.get("Target_Goals_5M") or row["Exp_Total_v5"])
            v5_line = (
                f"* **Oracle vNext.5 3-Head Read**: Direction `{row['Direction_Bar_3Way']}` (Winner Confidence: **{wc_str}**) | "
                f"Pure Goal Outlook: **Likely `{int(row['Likely_Total_Int'])}g`** ({gc_str} | Target `{tg_val:.2f}`, `{row['Goal_Swing']}`, Range `{row['Goal_Range']}`) | "
                f"Goal Matrix: `0g:{row['Goal_0g_%']:.1f}%` `1g:{row['Goal_1g_%']:.1f}%` `2g:{row['Goal_2g_%']:.1f}%` `3g:{row['Goal_3g_%']:.1f}%` `4g:{row['Goal_4g_%']:.1f}%` `5+g:{row['Goal_5p_%']:.1f}%` | "
                f"Top-3 Consensus: `{row['Top3_Consensus_Scores']}` (Agreement `{int(row['Model_Agreement'])}/100`).\n"
            )

        deep_cards.append(
            f"### {i+1}. {h} vs {a} (`{dt}, {tm} UTC`) — *{alert}*\n"
            f"* **Elo & Momentum**: **{h} `{th['elo']:.1f}` (`{th['delta']:+.1f}` over 5g)** vs **{a} `{ta['elo']:.1f}` (`{ta['delta']:+.1f}` over 5g)** (`{elo_diff:+.1f}` Elo diff).\n"
            f"* **Recent Form (Last 5 & Last 3)**:\n"
            f"  * **{h}**: `{th['form']}` (`{th['pts']}/{th['n']*3}` pts, **`{th['gf']} GF / {th['ga']} GA`**, `O2.5` in `{th['ov']}/{th['n']}`, `BTTS` in `{th['bt']}/{th['n']}`) — *{l3h}*.\n"
            f"  * **{a}**: `{ta['form']}` (`{ta['pts']}/{ta['n']*3}` pts, **`{ta['gf']} GF / {ta['ga']} GA`**, `O2.5` in `{ta['ov']}/{ta['n']}`, `BTTS` in `{ta['bt']}/{ta['n']}`) — *{l3a}*.\n"
            f"* **Model Profile**: Threat `◄ {th_h}% – {th_a}% ►` | `λH {lh:.2f} – λA {la:.2f}` (`{lh+la:.2f}g`) | `1X2: {pm_h*100:.1f}% / {pm_d*100:.1f}% / {pm_a*100:.1f}%` (`{o1} / {ox} / {o2}`) | `O2.5: {po_disp*100:.1f}%` | `BTTS: {pb_disp*100:.1f}%` | `DC 1X: {p1x:.1f}% (@{b1x})` / `X2: {px2:.1f}% (@{bx2})` | Top 5: {top5_str}.\n"
            f"{v5_line}"
            f"* **Full Institutional Read**: {' '.join(read_bits)}\n"
        )
        takeaway_items.append((f"{h} vs {a}", f"{lh+la:.2f}g, O2.5 {po_disp*100:.1f}%, BTTS {pb_disp*100:.1f}%, Score `{mls}`"))

    # Build top 4 automated takeaways
    fast_idx = int(np.argmax(preds["Exp_Goals_Home"].values + preds["Exp_Goals_Away"].values))
    slow_idx = int(np.argmin(preds["Exp_Goals_Home"].values + preds["Exp_Goals_Away"].values))
    btts_idx = int(np.argmax(preds["Prob_BTTS_Yes_%"].values))
    takeaways_md = []
    if active_tickets:
        takeaways_md.append("1. **Active +5% EV Automated Tickets**: " + " | ".join(active_tickets))
    takeaways_md.append(
        f"{len(takeaways_md)+1}. **Fastest Tempo / Fireworks Watch**: **{preds.loc[fast_idx, 'Match']}** "
        f"(`{preds.loc[fast_idx, 'Exp_Goals_Home'] + preds.loc[fast_idx, 'Exp_Goals_Away']:.2f}g`, "
        f"`O2.5 {preds.loc[fast_idx, 'Prob_Over_2.5_%']:.1f}%`, Score **`{preds.loc[fast_idx, 'Most_Likely_Score']}`**)."
    )
    takeaways_md.append(
        f"{len(takeaways_md)+1}. **Tightest / Lowest-Scoring Grind**: **{preds.loc[slow_idx, 'Match']}** "
        f"(`{preds.loc[slow_idx, 'Exp_Goals_Home'] + preds.loc[slow_idx, 'Exp_Goals_Away']:.2f}g`, "
        f"`Under 2.5 {preds.loc[slow_idx, 'Prob_Under_2.5_%']:.1f}%`, Score **`{preds.loc[slow_idx, 'Most_Likely_Score']}`**)."
    )
    takeaways_md.append(
        f"{len(takeaways_md)+1}. **Top BTTS Yes Read**: **{preds.loc[btts_idx, 'Match']}** "
        f"(`BTTS {preds.loc[btts_idx, 'Prob_BTTS_Yes_%']:.1f}%`, Score **`{preds.loc[btts_idx, 'Most_Likely_Score']}`**)."
    )

    md_content = (
        f"# ⚽ {spec.display_name} — Upcoming Matchday Briefing ({span_str})\n"
        f"**Sources**: [`soccer_upcoming.csv`](file:///{str(UPCOMING_CSV).replace(chr(92), '/')}) + "
        f"[`{spec.league_folder}_clean.csv`](file:///{str(clean_path).replace(chr(92), '/')}) (`{len(hist):,}` pure matches through `{last_hist_dt}`)  \n"
        f"**Engine**: ⭐ {engine_label} + **Live Elo & 5-Match Momentum Layer**  \n"
        f"**Capital Status**: `{dep_status}` (Holdout Brier vs Closing Bet365: `OU2.5 {cal_ov:+.1f} bps`, `BTTS {cal_bt:+.1f} bps`) | **Fixtures**: `{len(preds)}`\n\n"
        f"---\n\n"
        f"## Executive Matchday Matrix (Elo + Momentum + Oracle Engine)\n\n"
        f"| Kickoff (UTC) | Match | Live Elo (`H vs A`) | 5g Elo Δ (`H / A`) | Last-5 Form (`H / A`) | Attack Threat | Tempo / O2.5 | BTTS Yes | Oracle Score & Read |\n"
        f"| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |\n"
        + "\n".join(matrix_rows)
        + "\n\n---\n\n"
        f"## Match-by-Match Institutional Deep Read\n\n"
        + "\n---\n\n".join(deep_cards)
        + "\n---\n\n"
        f"## Director's Final Matchday Takeaways\n"
        + "\n".join(takeaways_md)
        + "\n"
    )

    md_out = reports_dir / f"{spec.league_folder}_upcoming_matchday_briefing.md"
    md_out.write_text(md_content, encoding="utf-8")
    html_out = convert_markdown_briefing_to_html(md_out)
    return csv_out, md_out, html_out


def main() -> int:
    up = pd.read_csv(UPCOMING_CSV)
    reg = json.loads(REGISTRY_JSON.read_text(encoding="utf-8")).get("leagues", {})
    grouped = {}
    for idx, r in up.iterrows():
        spec = resolve_competition(str(r.get("Country", "")), str(r.get("Competition", "")))
        if spec is None:
            continue
        bpath = ROOT / "sports/soccer/leagues" / spec.region_folder / spec.league_folder / "models/champion_bundle.joblib"
        if bpath.exists():
            grouped.setdefault(spec.league_key, (spec, []))[1].append(idx)

    print(f"Generating per-league upcoming CSVs, MD & HTML briefings for {len(grouped)} active built Green Tier leagues...")
    for key, (spec, idxs) in sorted(grouped.items()):
        sub = up.loc[idxs].copy().reset_index(drop=True)
        csv_p, md_p, html_p = generate_for_league(spec, sub, reg.get(key, {}))
        print(f"  ✅ {spec.display_name:28s} ({len(sub):2d} games) -> {csv_p.name} | {md_p.name} | {html_p.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
