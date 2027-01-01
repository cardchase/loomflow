# ⚽ Scotland Premiership — Upcoming Matchday Briefing (02 Jan 2027 – 03 Jan 2027)
**Sources**: [`soccer_upcoming.csv`](file:///D:/Project/Desk/sports/soccer/data/soccer_upcoming.csv) + [`premiership_clean.csv`](file:///D:/Project/Desk/sports/soccer/leagues/scotland/premiership/data/premiership_clean.csv) (`2,153` pure matches through `31 Dec 2026`)  
**Engine**: ⭐ Oracle vNext.4 — Forward-Coherent DIBP-MLE (`scale_h=1.029`, `scale_a=0.979`, `ρ=+0.079`, `δ_diag=+0.030`) + Marginal-Consistent L2 Bayes Decoding + **Live Elo & 5-Match Momentum Layer**  
**Capital Status**: `CAPITAL PROTECTED (0 Active Streams — Failed 3/3 Val Folds @ EV>=5%)` (Holdout Brier vs Closing Bet365: `OU2.5 -0.5 bps`, `BTTS +1.4 bps`) | **Fixtures**: `6`

---

## Executive Matchday Matrix (Elo + Momentum + Oracle Engine)

| Kickoff (UTC) | Match | Live Elo (`H vs A`) | 5g Elo Δ (`H / A`) | Last-5 Form (`H / A`) | Attack Threat | Tempo / O2.5 | BTTS Yes | Oracle Score & Read |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `02 Jan 2027 13:30` | **Dundee FC vs Dundee Utd** | `1420 vs 1472` | `+13.0 / -4.8` ⚖️ | `WWLLL / LWLWL` | `◄ 48% – 52% ►` | `3.01g` (`57.3%`) | `60.2%` | **`2-2`** / **Coin-Flip — BTTS Watch (`2-2`)** |
| `02 Jan 2027 16:00` | **Falkirk vs Hibernian** | `1510 vs 1525` | `-29.2 / -1.4` ⚠️ | `DLDDL / WLLDW` | `◄ 46% – 54% ►` | `2.82g` (`51.4%`) | `56.6%` | **`1-2`** / **Coin-Flip — BTTS Watch (`1-2`)** |
| `02 Jan 2027 16:00` | **Hearts vs Kilmarnock** | `1650 vs 1464` | `+8.5 / +15.4` ⚖️ | `WWWLD / LWWLW` | `◄ 75% – 25% ►` | `3.73g` (`68.3%`) | `57.0%` | **`3-1`** / **Heavy Home Edge (`3-1`)** |
| `02 Jan 2027 16:00` | **Motherwell vs St Johnstone** | `1515 vs 1443` | `-12.4 / +45.5` 🔥 | `DLLWD / WWLDD` | `◄ 60% – 40% ►` | `2.77g` (`50.9%`) | `54.0%` | **`2-1`** / **Hot Road Dog (`2-1`)** |
| `03 Jan 2027 13:00` | **Rangers vs Celtic** | `1759 vs 1737` | `+27.6 / -18.1` 🔥 | `WWWWW / LLWWW` | `◄ 64% – 36% ►` | `3.24g` (`61.7%`) | `60.6%` | **`2-1`** / **Fireworks — O2.5 + BTTS (`2-1`)** |
| `03 Jan 2027 15:30` | **St. Mirren vs Aberdeen** | `1401 vs 1445` | `-12.8 / -18.9` ⚖️ | `LLWDL / LLDLD` | `◄ 53% – 47% ►` | `2.84g` (`53.5%`) | `57.2%` | **`2-1`** / **Coin-Flip — BTTS Watch (`2-1`)** |

---

## Match-by-Match Institutional Deep Read

### 1. Dundee FC vs Dundee Utd (`02 Jan 2027, 13:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **Dundee FC `1420.3` (`+13.0` over 5g)** vs **Dundee Utd `1471.8` (`-4.8` over 5g)** (`-51.5` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Dundee FC**: `WWLLL` (`6/15` pts, **`5 GF / 9 GA`**, `O2.5` in `3/5`, `BTTS` in `2/5`) — *L 1-3 @ Kilmarnock (13 Dec) | L 0-2 @ Motherwell (20 Dec) | L 0-3 @ Rangers (31 Dec)*.
  * **Dundee Utd**: `LWLWL` (`6/15` pts, **`4 GF / 8 GA`**, `O2.5` in `3/5`, `BTTS` in `2/5`) — *L 0-2 vs St. Mirren (13 Dec) | W 1-0 vs Kilmarnock (20 Dec) | L 1-2 vs Celtic (31 Dec)*.
* **Model Profile**: Threat `◄ 48% – 52% ►` | `λH 1.43 – λA 1.58` (`3.01g`) | `1X2: 34.4% / 24.8% / 40.8%` (`2.9 / 3.6 / 2.25`) | `O2.5: 57.3%` | `BTTS: 60.2%` | `DC 1X: 59.1% (@1.62)` / `X2: 65.7% (@1.4)` | Top 5: `1-1` (11.3%), `1-2` (8.5%), `0-1` (8.4%), `2-1` (7.7%), `1-0` (7.7%).
* **Oracle vNext.5 3-Head Read**: Direction `H 34 [█████|▒▒▒▒|▓▓▓▓▓▓] A 41 (X 25)` (Winner Confidence: **🔴 14 · Coin-Flip**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.97`, `±0.90`, Range `2-4g`) | Goal Matrix: `0g:5.1%` `1g:15.1%` `2g:22.5%` `3g:22.4%` `4g:16.7%` `5+g:18.2%` | Top-3 Consensus: `1-1 (11.3%) | 1-2 (8.8%) | 2-1 (8.0%)` (Agreement `99/100`).
* **Full Institutional Read**: Balanced tactical profile (`48%–52%` threat, `3.01g` expected). Coherent projection lands on **`2-2`** (`1X 59.1%`, `X2 65.7%`).

---

### 2. Falkirk vs Hibernian (`02 Jan 2027, 16:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Falkirk `1509.7` (`-29.2` over 5g)** vs **Hibernian `1524.6` (`-1.4` over 5g)** (`-14.9` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Falkirk**: `DLDDL` (`3/15` pts, **`4 GF / 6 GA`**, `O2.5` in `2/5`, `BTTS` in `3/5`) — *D 0-0 vs Aberdeen (13 Dec) | D 2-2 @ St. Mirren (20 Dec) | L 1-2 @ Kilmarnock (31 Dec)*.
  * **Hibernian**: `WLLDW` (`7/15` pts, **`7 GF / 8 GA`**, `O2.5` in `4/5`, `BTTS` in `4/5`) — *L 1-3 vs Rangers (14 Dec) | D 2-2 vs St Johnstone (20 Dec) | W 1-0 vs St. Mirren (31 Dec)*.
* **Model Profile**: Threat `◄ 46% – 54% ►` | `λH 1.31 – λA 1.51` (`2.82g`) | `1X2: 32.9% / 25.5% / 41.6%` (`3.0 / 3.45 / 2.2`) | `O2.5: 51.4%` | `BTTS: 56.6%` | `DC 1X: 58.4% (@1.62)` / `X2: 67.2% (@1.34)` | Top 5: `1-1` (12.0%), `0-1` (9.6%), `1-2` (8.6%), `1-0` (8.5%), `2-1` (7.5%).
* **Oracle vNext.5 3-Head Read**: Direction `H 33 [█████|▒▒▒▒|▓▓▓▓▓▓] A 42 (X 26)` (Winner Confidence: **🔴 19 · Coin-Flip**) | Pure Goal Outlook: **Likely `3g`** (🟢 80% (4/5) | Target `2.78`, `±0.89`, Range `2-4g`) | Goal Matrix: `0g:6.6%` `1g:17.9%` `2g:24.3%` `3g:22.1%` `4g:15.1%` `5+g:14.1%` | Top-3 Consensus: `1-1 (12.3%) | 0-1 (9.5%) | 1-2 (9.3%)` (Agreement `97/100`).
* **Full Institutional Read**: Balanced tactical profile (`46%–54%` threat, `2.82g` expected). Coherent projection lands on **`1-2`** (`1X 58.4%`, `X2 67.2%`).

---

### 3. Hearts vs Kilmarnock (`02 Jan 2027, 16:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Hearts `1650.1` (`+8.5` over 5g)** vs **Kilmarnock `1464.5` (`+15.4` over 5g)** (`+185.6` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Hearts**: `WWWLD` (`10/15` pts, **`13 GF / 5 GA`**, `O2.5` in `4/5`, `BTTS` in `2/5`) — *W 3-0 vs Motherwell (14 Dec) | L 1-4 @ Rangers (21 Dec) | D 0-0 @ St Johnstone (31 Dec)*.
  * **Kilmarnock**: `LWWLW` (`9/15` pts, **`7 GF / 5 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *W 3-1 vs Dundee FC (13 Dec) | L 0-1 @ Dundee Utd (20 Dec) | W 2-1 vs Falkirk (31 Dec)*.
* **Model Profile**: Threat `◄ 75% – 25% ►` | `λH 2.81 – λA 0.92` (`3.73g`) | `1X2: 74.6% / 15.7% / 9.7%` (`1.3 / 5.55 / 7.55`) | `O2.5: 68.3%` | `BTTS: 57.0%` | `DC 1X: 90.2% (@1.07)` / `X2: 25.4% (@3.3)` | Top 5: `2-0` (9.2%), `3-0` (8.6%), `2-1` (8.5%), `3-1` (7.9%), `1-0` (7.0%).
* **Oracle vNext.5 3-Head Read**: Direction `H 75 [███████████|▒▒|▓▓] A 10 (X 16)` (Winner Confidence: **🔥 100 · Strong Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 80% (4/5) | Target `3.55`, `±0.92`, Range `2-5g`) | Goal Matrix: `0g:3.0%` `1g:10.4%` `2g:18.3%` `3g:21.5%` `4g:18.9%` `5+g:27.8%` | Top-3 Consensus: `2-0 (10.0%) | 2-1 (9.9%) | 3-1 (8.5%)` (Agreement `95/100`).
* **Full Institutional Read**: **Major Elo chasm (`186` pts to Hearts)**. High-tempo profile (`3.73g`, `O2.5 68.3%`, `BTTS 57.0%`). Coherent projection lands on **`3-1`** (`1X 90.2%`, `X2 25.4%`).

---

### 4. Motherwell vs St Johnstone (`02 Jan 2027, 16:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Motherwell `1515.2` (`-12.4` over 5g)** vs **St Johnstone `1442.9` (`+45.5` over 5g)** (`+72.3` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Motherwell**: `DLLWD` (`5/15` pts, **`4 GF / 6 GA`**, `O2.5` in `1/5`, `BTTS` in `2/5`) — *L 0-3 @ Hearts (14 Dec) | W 2-0 vs Dundee FC (20 Dec) | D 1-1 @ Aberdeen (31 Dec)*.
  * **St Johnstone**: `WWLDD` (`8/15` pts, **`14 GF / 10 GA`**, `O2.5` in `4/5`, `BTTS` in `4/5`) — *L 1-5 @ Celtic (06 Dec) | D 2-2 @ Hibernian (20 Dec) | D 0-0 vs Hearts (31 Dec)*.
* **Model Profile**: Threat `◄ 60% – 40% ►` | `λH 1.67 – λA 1.10` (`2.77g`) | `1X2: 50.0% / 24.8% / 25.2%` (`1.97 / 3.6 / 3.5`) | `O2.5: 50.9%` | `BTTS: 54.0%` | `DC 1X: 74.7% (@1.27)` / `X2: 50.1% (@1.79)` | Top 5: `1-1` (11.7%), `1-0` (11.0%), `2-1` (9.3%), `2-0` (8.5%), `0-1` (7.6%).
* **Oracle vNext.5 3-Head Read**: Direction `H 50 [███████|▒▒▒▒|▓▓▓▓] A 25 (X 25)` (Winner Confidence: **🟢 53 · Clear Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.80`, `±0.88`, Range `2-4g`) | Goal Matrix: `0g:6.7%` `1g:18.1%` `2g:24.5%` `3g:22.1%` `4g:14.9%` `5+g:13.8%` | Top-3 Consensus: `1-1 (11.9%) | 1-0 (10.7%) | 2-1 (9.9%)` (Agreement `99/100`).
* **Full Institutional Read**: **Hot away momentum for St Johnstone** (`+45.5` vs `-12.4` Elo). Coherent projection lands on **`2-1`** (`1X 74.7%`, `X2 50.1%`).

---

### 5. Rangers vs Celtic (`03 Jan 2027, 13:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Rangers `1759.4` (`+27.6` over 5g)** vs **Celtic `1736.6` (`-18.1` over 5g)** (`+22.8` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Rangers**: `WWWWW` (`15/15` pts, **`15 GF / 3 GA`**, `O2.5` in `5/5`, `BTTS` in `3/5`) — *W 3-1 @ Hibernian (14 Dec) | W 4-1 vs Hearts (21 Dec) | W 3-0 vs Dundee FC (31 Dec)*.
  * **Celtic**: `LLWWW` (`9/15` pts, **`12 GF / 8 GA`**, `O2.5` in `5/5`, `BTTS` in `4/5`) — *W 5-1 vs St Johnstone (06 Dec) | W 3-0 @ Aberdeen (20 Dec) | W 2-1 @ Dundee Utd (31 Dec)*.
* **Model Profile**: Threat `◄ 64% – 36% ►` | `λH 2.06 – λA 1.18` (`3.24g`) | `1X2: 56.6% / 22.0% / 21.4%` (`1.74 / 3.85 / 4.1`) | `O2.5: 61.7%` | `BTTS: 60.6%` | `DC 1X: 78.5% (@1.21)` / `X2: 43.5% (@2.01)` | Top 5: `1-1` (9.9%), `2-1` (9.5%), `1-0` (8.6%), `2-0` (8.1%), `3-1` (6.5%).
* **Oracle vNext.5 3-Head Read**: Direction `H 57 [████████|▒▒▒|▓▓▓▓] A 21 (X 22)` (Winner Confidence: **🟢 75 · Clear Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `3.29`, `±0.92`, Range `2-4g`) | Goal Matrix: `0g:4.2%` `1g:13.2%` `2g:21.0%` `3g:22.3%` `4g:17.7%` `5+g:21.6%` | Top-3 Consensus: `2-1 (10.1%) | 1-1 (10.0%) | 2-0 (8.3%)` (Agreement `99/100`).
* **Full Institutional Read**: **Strong momentum swing to Rangers** (`+27.6` vs `-18.1` Elo). High-tempo profile (`3.24g`, `O2.5 61.7%`, `BTTS 60.6%`). Coherent projection lands on **`2-1`** (`1X 78.5%`, `X2 43.5%`).

---

### 6. St. Mirren vs Aberdeen (`03 Jan 2027, 15:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **St. Mirren `1401.0` (`-12.8` over 5g)** vs **Aberdeen `1445.1` (`-18.9` over 5g)** (`-44.1` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **St. Mirren**: `LLWDL` (`4/15` pts, **`5 GF / 12 GA`**, `O2.5` in `3/5`, `BTTS` in `2/5`) — *W 2-0 @ Dundee Utd (13 Dec) | D 2-2 vs Falkirk (20 Dec) | L 0-1 @ Hibernian (31 Dec)*.
  * **Aberdeen**: `LLDLD` (`2/15` pts, **`3 GF / 10 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *D 0-0 @ Falkirk (13 Dec) | L 0-3 vs Celtic (20 Dec) | D 1-1 vs Motherwell (31 Dec)*.
* **Model Profile**: Threat `◄ 53% – 47% ►` | `λH 1.50 – λA 1.34` (`2.84g`) | `1X2: 40.8% / 25.5% / 33.8%` (`2.45 / 3.5 / 2.7`) | `O2.5: 53.5%` | `BTTS: 57.2%` | `DC 1X: 66.1% (@1.44)` / `X2: 59.3% (@1.53)` | Top 5: `1-1` (11.9%), `1-0` (9.4%), `2-1` (8.5%), `0-1` (8.5%), `1-2` (7.6%).
* **Oracle vNext.5 3-Head Read**: Direction `H 41 [██████|▒▒▒▒|▓▓▓▓▓] A 34 (X 25)` (Winner Confidence: **🔴 15 · Coin-Flip**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.78`, `±0.89`, Range `2-4g`) | Goal Matrix: `0g:6.0%` `1g:16.8%` `2g:23.7%` `3g:22.3%` `4g:15.7%` `5+g:15.5%` | Top-3 Consensus: `1-1 (11.8%) | 2-1 (8.8%) | 1-0 (8.8%)` (Agreement `99/100`).
* **Full Institutional Read**: Balanced tactical profile (`53%–47%` threat, `2.84g` expected). Coherent projection lands on **`2-1`** (`1X 66.1%`, `X2 59.3%`).

---

## Director's Final Matchday Takeaways
1. **Fastest Tempo / Fireworks Watch**: **Hearts vs Kilmarnock** (`3.73g`, `O2.5 68.3%`, Score **`3-1`**).
2. **Tightest / Lowest-Scoring Grind**: **Motherwell vs St Johnstone** (`2.77g`, `Under 2.5 49.1%`, Score **`2-1`**).
3. **Top BTTS Yes Read**: **Rangers vs Celtic** (`BTTS 60.6%`, Score **`2-1`**).
