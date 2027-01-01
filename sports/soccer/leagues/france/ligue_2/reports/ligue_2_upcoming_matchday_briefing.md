# ⚽ France Ligue 2 — Upcoming Matchday Briefing (02 Jan 2027)
**Sources**: [`soccer_upcoming.csv`](file:///D:/Project/Desk/sports/soccer/data/soccer_upcoming.csv) + [`ligue_2_clean.csv`](file:///D:/Project/Desk/sports/soccer/leagues/france/ligue_2/data/ligue_2_clean.csv) (`3,505` pure matches through `13 Dec 2026`)  
**Engine**: ⭐ Oracle vNext.4 — Forward-Coherent DIBP-MLE (`scale_h=1.027`, `scale_a=1.016`, `ρ=+0.100`, `δ_diag=+0.035`) + Marginal-Consistent L2 Bayes Decoding + **Live Elo & 5-Match Momentum Layer**  
**Capital Status**: `CAPITAL PROTECTED (0 Active Streams — Failed 3/3 Val Folds @ EV>=5%)` (Holdout Brier vs Closing Bet365: `OU2.5 +17.2 bps`, `BTTS +2.0 bps`) | **Fixtures**: `6`

---

## Executive Matchday Matrix (Elo + Momentum + Oracle Engine)

| Kickoff (UTC) | Match | Live Elo (`H vs A`) | 5g Elo Δ (`H / A`) | Last-5 Form (`H / A`) | Attack Threat | Tempo / O2.5 | BTTS Yes | Oracle Score & Read |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `02 Jan 2027 19:00` | **Clermont vs Pau FC** | `1448 vs 1492` | `+3.1 / -9.9` ⚖️ | `DWLLD / WLLLD` | `◄ 44% – 56% ►` | `2.72g` (`47.0%`) | `55.0%` | **`1-1`** / **Coin-Flip — BTTS Watch (`1-1`)** |
| `02 Jan 2027 19:00` | **Dijon vs Nantes** | `1504 vs 1554` | `+23.1 / +15.0` ⚖️ | `WWLDW / DWWDD` | `◄ 48% – 52% ►` | `2.73g` (`49.2%`) | `55.8%` | **`1-1`** / **Coin-Flip — BTTS Watch (`1-1`)** |
| `02 Jan 2027 19:00` | **Dunkerque vs Boulogne** | `1537 vs 1480` | `+35.2 / +22.1` 🔥 | `LWWWW / LWLWW` | `◄ 51% – 49% ►` | `2.78g` (`49.7%`) | `56.8%` | **`1-1`** / **Home Momentum Surge (`1-1`)** |
| `02 Jan 2027 19:00` | **Grenoble vs Sochaux** | `1443 vs 1478` | `-22.2 / -34.6` ⚠️ | `LWLLL / LLLLD` | `◄ 53% – 47% ►` | `2.30g` (`41.6%`) | `46.9%` | **`0-0`** / **Tight Grind — Under Lean (`0-0`)** |
| `02 Jan 2027 19:00` | **Montpellier vs Guingamp** | `1602 vs 1476` | `-7.1 / -4.5` ⚖️ | `WWLLD / WLLWL` | `◄ 60% – 40% ►` | `2.85g` (`52.8%`) | `56.3%` | **`2-1`** / **Directional Edge (`2-1`)** |
| `02 Jan 2027 19:00` | **Rodez vs Red Star** | `1534 vs 1539` | `-13.8 / -24.2` ⚠️ | `WLWLL / LLWLW` | `◄ 50% – 50% ►` | `3.17g` (`57.2%`) | `63.8%` | **`2-2`** / **Coin-Flip — BTTS Watch (`2-2`)** |

---

## Match-by-Match Institutional Deep Read

### 1. Clermont vs Pau FC (`02 Jan 2027, 19:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Clermont `1448.1` (`+3.1` over 5g)** vs **Pau FC `1492.5` (`-9.9` over 5g)** (`-44.4` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Clermont**: `DWLLD` (`5/15` pts, **`5 GF / 9 GA`**, `O2.5` in `2/5`, `BTTS` in `3/5`) — *L 2-4 @ Annecy (21 Nov) | L 0-3 vs Metz (05 Dec) | D 1-1 @ Nancy (12 Dec)*.
  * **Pau FC**: `WLLLD` (`4/15` pts, **`10 GF / 12 GA`**, `O2.5` in `4/5`, `BTTS` in `4/5`) — *L 1-2 @ Red Star (21 Nov) | L 3-4 @ Boulogne (05 Dec) | D 3-3 vs Saint-Etienne (13 Dec)*.
* **Model Profile**: Threat `◄ 44% – 56% ►` | `λH 1.21 – λA 1.51` (`2.72g`) | `1X2: 30.6% / 25.6% / 43.8%` (`3.15 / 3.35 / 2.17`) | `O2.5: 47.0%` | `BTTS: 55.0%` | `DC 1X: 58.0% (@1.62)` / `X2: 70.8% (@1.32)` | Top 5: `1-1` (12.1%), `0-1` (10.8%), `1-0` (8.9%), `1-2` (8.8%), `0-2` (7.2%).
* **Oracle vNext.5 3-Head Read**: Direction `H 29 [████|▒▒▒▒|▓▓▓▓▓▓▓] A 42 (X 29)` (Winner Confidence: **🟡 28 · Slight Lean**) | Pure Goal Outlook: **Likely `2g`** (🟢 80% (4/5) | Target `1.85`, `±0.91`, Range `1-3g`) | Goal Matrix: `0g:7.9%` `1g:20.0%` `2g:25.4%` `3g:21.6%` `4g:13.7%` `5+g:11.5%` | Top-3 Consensus: `1-1 (14.4%) | 0-1 (11.0%) | 1-2 (9.6%)` (Agreement `95/100`).
* **Full Institutional Read**: Balanced tactical profile (`44%–56%` threat, `2.72g` expected). Coherent projection lands on **`1-1`** (`1X 58.0%`, `X2 70.8%`).

---

### 2. Dijon vs Nantes (`02 Jan 2027, 19:00 UTC`) — *Bookie Flip (News/Injury)*
* **Elo & Momentum**: **Dijon `1504.4` (`+23.1` over 5g)** vs **Nantes `1554.1` (`+15.0` over 5g)** (`-49.6` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Dijon**: `WWLDW` (`10/15` pts, **`5 GF / 2 GA`**, `O2.5` in `1/5`, `BTTS` in `1/5`) — *L 0-1 @ Nancy (21 Nov) | D 0-0 vs Sochaux (05 Dec) | W 1-0 @ Guingamp (12 Dec)*.
  * **Nantes**: `DWWDD` (`9/15` pts, **`7 GF / 4 GA`**, `O2.5` in `1/5`, `BTTS` in `3/5`) — *W 1-0 vs Grenoble (24 Nov) | D 1-1 @ Montpellier (05 Dec) | D 2-2 vs Annecy (12 Dec)*.
* **Model Profile**: Threat `◄ 48% – 52% ►` | `λH 1.31 – λA 1.42` (`2.73g`) | `1X2: 34.6% / 25.9% / 39.5%` (`2.8 / 3.25 / 2.4`) | `O2.5: 49.2%` | `BTTS: 55.8%` | `DC 1X: 62.0% (@1.51)` / `X2: 66.9% (@1.39)` | Top 5: `1-1` (12.2%), `0-1` (10.1%), `1-0` (9.4%), `1-2` (8.3%), `2-1` (7.7%).
* **Oracle vNext.5 3-Head Read**: Direction `H 33 [█████|▒▒▒▒|▓▓▓▓▓▓] A 38 (X 29)` (Winner Confidence: **🔴 11 · Coin-Flip**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.74`, `±0.88`, Range `2-4g`) | Goal Matrix: `0g:7.1%` `1g:18.9%` `2g:24.9%` `3g:21.9%` `4g:14.4%` `5+g:12.8%` | Top-3 Consensus: `1-1 (13.9%) | 0-1 (9.8%) | 1-0 (9.1%)` (Agreement `99/100`).
* **Full Institutional Read**: Balanced tactical profile (`48%–52%` threat, `2.73g` expected). Coherent projection lands on **`1-1`** (`1X 62.0%`, `X2 66.9%`).

---

### 3. Dunkerque vs Boulogne (`02 Jan 2027, 19:00 UTC`) — *Line Move (Draw Risk)*
* **Elo & Momentum**: **Dunkerque `1537.2` (`+35.2` over 5g)** vs **Boulogne `1480.1` (`+22.1` over 5g)** (`+57.2` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Dunkerque**: `LWWWW` (`12/15` pts, **`13 GF / 7 GA`**, `O2.5` in `4/5`, `BTTS` in `3/5`) — *W 3-2 @ Sochaux (24 Nov) | W 3-2 vs Red Star (06 Dec) | W 4-2 @ Laval (12 Dec)*.
  * **Boulogne**: `LWLWW` (`9/15` pts, **`11 GF / 8 GA`**, `O2.5` in `4/5`, `BTTS` in `3/5`) — *L 1-2 @ Metz (21 Nov) | W 4-3 vs Pau FC (05 Dec) | W 3-2 vs Rodez (12 Dec)*.
* **Model Profile**: Threat `◄ 51% – 49% ►` | `λH 1.43 – λA 1.35` (`2.78g`) | `1X2: 38.9% / 25.6% / 35.4%` (`2.45 / 3.35 / 2.65`) | `O2.5: 49.7%` | `BTTS: 56.8%` | `DC 1X: 66.1% (@1.43)` / `X2: 62.6% (@1.48)` | Top 5: `1-1` (12.0%), `1-0` (9.7%), `0-1` (9.2%), `2-1` (8.3%), `1-2` (7.8%).
* **Oracle vNext.5 3-Head Read**: Direction `H 37 [██████|▒▒▒▒|▓▓▓▓▓] A 34 (X 29)` (Winner Confidence: **🔴 8 · Coin-Flip**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.70`, `±0.88`, Range `2-4g`) | Goal Matrix: `0g:7.0%` `1g:18.7%` `2g:24.8%` `3g:21.9%` `4g:14.6%` `5+g:13.1%` | Top-3 Consensus: `1-1 (14.0%) | 1-0 (9.6%) | 0-1 (9.1%)` (Agreement `97/100`).
* **Full Institutional Read**: Balanced tactical profile (`51%–49%` threat, `2.78g` expected). Coherent projection lands on **`1-1`** (`1X 66.1%`, `X2 62.6%`).

---

### 4. Grenoble vs Sochaux (`02 Jan 2027, 19:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Grenoble `1442.6` (`-22.2` over 5g)** vs **Sochaux `1478.0` (`-34.6` over 5g)** (`-35.4` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Grenoble**: `LWLLL` (`3/15` pts, **`5 GF / 9 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *L 0-1 @ Nantes (24 Nov) | L 1-2 vs Guingamp (05 Dec) | L 0-1 @ Red Star (13 Dec)*.
  * **Sochaux**: `LLLLD` (`1/15` pts, **`3 GF / 9 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *L 0-1 @ Nancy (07 Nov) | L 2-3 vs Dunkerque (24 Nov) | D 0-0 @ Dijon (05 Dec)*.
* **Model Profile**: Threat `◄ 53% – 47% ►` | `λH 1.22 – λA 1.08` (`2.30g`) | `1X2: 39.2% / 28.2% / 32.6%` (`2.45 / 3.05 / 2.9`) | `O2.5: 41.6%` | `BTTS: 46.9%` | `DC 1X: 68.8% (@1.36)` / `X2: 62.3% (@1.5)` | Top 5: `1-1` (13.1%), `1-0` (13.1%), `0-1` (11.7%), `0-0` (9.6%), `2-1` (7.8%).
* **Oracle vNext.5 3-Head Read**: Direction `H 38 [██████|▒▒▒▒▒|▓▓▓▓] A 31 (X 31)` (Winner Confidence: **🔴 14 · Coin-Flip**) | Pure Goal Outlook: **Likely `2g`** (🟢 100% (5/5) | Target `2.08`, `±0.85`, Range `1-3g`) | Goal Matrix: `0g:9.5%` `1g:22.3%` `2g:26.3%` `3g:20.7%` `4g:12.2%` `5+g:9.1%` | Top-3 Consensus: `1-1 (14.1%) | 1-0 (11.7%) | 0-1 (10.6%)` (Agreement `94/100`).
* **Full Institutional Read**: Low-tempo grind (`2.30g`, `Under 2.5 58.4%`). Coherent projection lands on **`0-0`** (`1X 68.8%`, `X2 62.3%`).

---

### 5. Montpellier vs Guingamp (`02 Jan 2027, 19:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Montpellier `1601.8` (`-7.1` over 5g)** vs **Guingamp `1475.7` (`-4.5` over 5g)** (`+126.0` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Montpellier**: `WWLLD` (`7/15` pts, **`8 GF / 6 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *L 2-3 vs Metz (07 Nov) | L 0-1 @ Laval (22 Nov) | D 1-1 vs Nantes (05 Dec)*.
  * **Guingamp**: `WLLWL` (`6/15` pts, **`6 GF / 8 GA`**, `O2.5` in `4/5`, `BTTS` in `2/5`) — *L 1-3 vs Rodez (21 Nov) | W 2-1 @ Grenoble (05 Dec) | L 0-1 vs Dijon (12 Dec)*.
* **Model Profile**: Threat `◄ 60% – 40% ►` | `λH 1.71 – λA 1.14` (`2.85g`) | `1X2: 50.0% / 24.4% / 25.6%` (`1.92 / 3.5 / 3.65`) | `O2.5: 52.8%` | `BTTS: 56.3%` | `DC 1X: 75.6% (@1.25)` / `X2: 51.9% (@1.81)` | Top 5: `1-1` (11.4%), `1-0` (10.6%), `2-1` (9.3%), `2-0` (8.2%), `0-1` (7.5%).
* **Oracle vNext.5 3-Head Read**: Direction `H 48 [███████|▒▒▒▒|▓▓▓▓] A 24 (X 27)` (Winner Confidence: **🟡 45 · Slight Lean**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.94`, `±0.89`, Range `2-4g`) | Goal Matrix: `0g:6.1%` `1g:17.1%` `2g:23.9%` `3g:22.2%` `4g:15.5%` `5+g:15.1%` | Top-3 Consensus: `1-1 (12.9%) | 1-0 (10.1%) | 2-1 (9.6%)` (Agreement `99/100`).
* **Full Institutional Read**: Balanced tactical profile (`60%–40%` threat, `2.85g` expected). Coherent projection lands on **`2-1`** (`1X 75.6%`, `X2 51.9%`).

---

### 6. Rodez vs Red Star (`02 Jan 2027, 19:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Rodez `1534.5` (`-13.8` over 5g)** vs **Red Star `1538.9` (`-24.2` over 5g)** (`-4.5` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Rodez**: `WLWLL` (`6/15` pts, **`6 GF / 6 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *W 3-1 @ Guingamp (21 Nov) | L 0-1 vs Reims (08 Dec) | L 2-3 @ Boulogne (12 Dec)*.
  * **Red Star**: `LLWLW` (`6/15` pts, **`6 GF / 9 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *W 2-1 vs Pau FC (21 Nov) | L 2-3 @ Dunkerque (06 Dec) | W 1-0 vs Grenoble (13 Dec)*.
* **Model Profile**: Threat `◄ 50% – 50% ►` | `λH 1.57 – λA 1.60` (`3.17g`) | `1X2: 37.3% / 24.2% / 38.5%` (`2.7 / 3.15 / 2.55`) | `O2.5: 57.2%` | `BTTS: 63.8%` | `DC 1X: 63.0% (@1.46)` / `X2: 64.4% (@1.41)` | Top 5: `1-1` (10.7%), `1-2` (8.1%), `2-1` (8.0%), `0-1` (7.5%), `2-2` (7.5%).
* **Oracle vNext.5 3-Head Read**: Direction `H 36 [█████|▒▒▒▒|▓▓▓▓▓▓] A 37 (X 27)` (Winner Confidence: **🔴 3 · Coin-Flip**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.85`, `±0.90`, Range `2-4g`) | Goal Matrix: `0g:5.1%` `1g:15.3%` `2g:22.6%` `3g:22.4%` `4g:16.6%` `5+g:17.9%` | Top-3 Consensus: `1-1 (13.2%) | 1-2 (9.1%) | 2-1 (8.9%)` (Agreement `93/100`).
* **Full Institutional Read**: Balanced tactical profile (`50%–50%` threat, `3.17g` expected). Coherent projection lands on **`2-2`** (`1X 63.0%`, `X2 64.4%`).

---

## Director's Final Matchday Takeaways
1. **Fastest Tempo / Fireworks Watch**: **Rodez vs Red Star** (`3.17g`, `O2.5 57.2%`, Score **`2-2`**).
2. **Tightest / Lowest-Scoring Grind**: **Grenoble vs Sochaux** (`2.30g`, `Under 2.5 58.4%`, Score **`0-0`**).
3. **Top BTTS Yes Read**: **Rodez vs Red Star** (`BTTS 63.8%`, Score **`2-2`**).
