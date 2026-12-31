# ⚽ English Premier League — Upcoming Matchday Briefing (29 Dec 2026 – 30 Dec 2026)
**Sources**: [`soccer_upcoming.csv`](file:///D:/Project/Desk/sports/soccer/data/soccer_upcoming.csv) + [`premier_league_clean.csv`](file:///D:/Project/Desk/sports/soccer/leagues/england/premier_league/data/premier_league_clean.csv) (`5,101` pure matches through `28 Dec 2026`)  
**Engine**: ⭐ Oracle vNext.4 — Forward-Coherent DIBP-MLE (`scale_h=0.965`, `scale_a=1.023`, `ρ=-0.086`, `δ_diag=+0.009`) + Marginal-Consistent L2 Bayes Decoding + **Live Elo & 5-Match Momentum Layer**  
**Capital Status**: `CAPITAL PROTECTED (0 Active Streams — Failed 3/3 Val Folds @ EV>=5%)` (Holdout Brier vs Closing Bet365: `OU2.5 -0.5 bps`, `BTTS -9.0 bps`) | **Fixtures**: `10`

---

## Executive Matchday Matrix (Elo + Momentum + Oracle Engine)

| Kickoff (UTC) | Match | Live Elo (`H vs A`) | 5g Elo Δ (`H / A`) | Last-5 Form (`H / A`) | Attack Threat | Tempo / O2.5 | BTTS Yes | Oracle Score & Read |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `29 Dec 20:30` | **Tottenham vs Brighton** | `1532 vs 1680` | `-0.3 / -4.4` ⚖️ | `DDLLW / LDDWW` | `◄ 44% – 56% ►` | `2.72g` (`48.9%`) | `55.9%` | **`1-1`** / **Coin-Flip — BTTS Watch (`1-1`)** |
| `29 Dec 20:30` | **Hull vs Leeds** | `1468 vs 1569` | `+34.6 / +9.5` 🔥 | `DWWLD / LWDWL` | `◄ 33% – 67% ►` | `2.14g` (`38.4%`) | `40.4%` | **`0-1`** / **Tight Grind — Under Lean (`0-1`)** |
| `29 Dec 21:15` | **Everton vs Manchester City** | `1551 vs 1782` | `-39.4 / +4.2` ⚠️ | `LDLLL / WDDWW` | `◄ 31% – 69% ►` | `2.65g` (`50.3%`) | `48.8%` | **`0-3`** / **Strong Away Edge (`0-3`)** |
| `30 Dec 20:30` | **Fulham vs Arsenal** | `1526 vs 1819` | `-25.6 / -7.5` ⚠️ | `LDDLL / DDWWD` | `◄ 26% – 74% ►` | `2.47g` (`46.1%`) | `41.8%` | **`0-2`** / **Strong Away Edge (`0-2`)** |
| `30 Dec 20:30` | **Crystal Palace vs Bournemouth** | `1523 vs 1616` | `+31.9 / -50.1` 🔥 | `DWWDD / LLLDL` | `◄ 40% – 60% ►` | `2.78g` (`52.7%`) | `56.1%` | **`1-2`** / **🚨 Cold Away Fav (`1-2`)** |
| `30 Dec 20:30` | **Coventry vs Brentford** | `1458 vs 1610` | `-14.8 / -4.7` ⚖️ | `WLLDL / DDWLD` | `◄ 37% – 63% ►` | `3.20g` (`62.2%`) | `61.3%` | **`1-2`** / **Fireworks — O2.5 + BTTS (`1-2`)** |
| `30 Dec 20:30` | **Manchester Utd vs Sunderland** | `1572 vs 1516` | `-5.8 / +18.7` ⚖️ | `LWLLW / WDLDW` | `◄ 68% – 32% ►` | `2.62g` (`49.8%`) | `49.1%` | **`2-0`** / **Directional Edge (`2-0`)** |
| `30 Dec 20:30` | **Newcastle vs Nottingham** | `1591 vs 1564` | `+16.2 / -1.5` ⚖️ | `WLWWL / DDDWL` | `◄ 56% – 44% ►` | `2.76g` (`50.7%`) | `56.7%` | **`2-1`** / **Coin-Flip — BTTS Watch (`2-1`)** |
| `30 Dec 21:15` | **Aston Villa vs Liverpool** | `1664 vs 1677` | `+35.2 / -10.5` 🔥 | `WDWWW / LDWWD` | `◄ 48% – 52% ►` | `3.13g` (`58.2%`) | `63.6%` | **`2-2`** / **Home Momentum Surge (`2-2`)** |
| `30 Dec 21:15` | **Ipswich vs Chelsea** | `1406 vs 1627` | `-23.1 / +21.4` ⚠️ | `LLLLD / WWDLW` | `◄ 34% – 66% ►` | `3.56g` (`66.6%`) | `65.3%` | **`1-2`** / **Strong Away Edge (`1-2`)** |

---

## Match-by-Match Institutional Deep Read

### 1. Tottenham vs Brighton (`29 Dec 2026, 20:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **Tottenham `1531.7` (`-0.3` over 5g)** vs **Brighton `1680.1` (`-4.4` over 5g)** (`-148.5` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Tottenham**: `DDLLW` (`5/15` pts, **`4 GF / 6 GA`**, `O2.5` in `1/5`, `BTTS` in `3/5`) — *L 0-2 @ Hull (15 Dec) | L 1-2 @ Liverpool (20 Dec) | W 1-0 vs Bournemouth (27 Dec)*.
  * **Brighton**: `LDDWW` (`8/15` pts, **`6 GF / 2 GA`**, `O2.5` in `2/5`, `BTTS` in `1/5`) — *D 0-0 @ Nottingham (06 Dec) | W 2-1 vs Everton (14 Dec) | W 4-0 vs Ipswich (21 Dec)*.
* **Model Profile**: Threat `◄ 44% – 56% ►` | `λH 1.19 – λA 1.53` (`2.72g`) | `1X2: 28.3% / 28.0% / 43.7%` (`3.35 / 3.5 / 2.38`) | `O2.5: 48.9%` | `BTTS: 55.9%` | `DC 1X: 56.8% (@1.71)` / `X2: 71.3% (@1.42)` | Top 5: `1-1` (13.3%), `1-2` (9.1%), `0-1` (9.0%), `0-0` (7.8%), `0-2` (7.6%).
* **Oracle vNext.5 3-Head Read**: Direction `H 29 [████|▒▒▒▒|▓▓▓▓▓▓▓] A 43 (X 28)` (Winner Confidence: **🟡 32 · Slight Lean**) | Pure Goal Outlook: **Likely `3g`** (🟢 80% (4/5) | Target `2.75`, `±0.88`, Range `2-4g`) | Goal Matrix: `0g:7.2%` `1g:19.0%` `2g:24.9%` `3g:21.8%` `4g:14.3%` `5+g:12.6%` | Top-3 Consensus: `1-1 (14.2%) | 0-1 (10.8%) | 1-2 (9.5%)` (Agreement `95/100`).
* **Full Institutional Read**: Balanced tactical profile (`44%–56%` threat, `2.72g` expected). Coherent projection lands on **`1-1`** (`1X 56.8%`, `X2 71.3%`).

---

### 2. Hull vs Leeds (`29 Dec 2026, 20:30 UTC`) — *Bookie Flip (News/Injury)*
* **Elo & Momentum**: **Hull `1468.3` (`+34.6` over 5g)** vs **Leeds `1568.8` (`+9.5` over 5g)** (`-100.5` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Hull**: `DWWLD` (`8/15` pts, **`7 GF / 4 GA`**, `O2.5` in `1/5`, `BTTS` in `3/5`) — *W 2-0 vs Tottenham (15 Dec) | L 1-2 @ Manchester City (20 Dec) | D 1-1 vs Liverpool (27 Dec)*.
  * **Leeds**: `LWDWL` (`7/15` pts, **`5 GF / 5 GA`**, `O2.5` in `2/5`, `BTTS` in `1/5`) — *D 0-0 @ Liverpool (13 Dec) | W 3-0 vs Fulham (20 Dec) | L 0-2 @ Aston Villa (26 Dec)*.
* **Model Profile**: Threat `◄ 33% – 67% ►` | `λH 0.70 – λA 1.44` (`2.14g`) | `1X2: 17.0% / 29.6% / 53.4%` (`4.88 / 3.72 / 1.86`) | `O2.5: 38.4%` | `BTTS: 40.4%` | `DC 1X: 47.8% (@2.11)` / `X2: 82.1% (@1.24)` | Top 5: `0-1` (15.8%), `1-1` (13.2%), `0-0` (13.1%), `0-2` (12.1%), `1-2` (8.5%).
* **Oracle vNext.5 3-Head Read**: Direction `H 18 [███|▒▒▒▒|▓▓▓▓▓▓▓▓] A 52 (X 30)` (Winner Confidence: **🟡 49 · Slight Lean**) | Pure Goal Outlook: **Likely `2g`** (🟢 100% (5/5) | Target `2.03`, `±0.83`, Range `1-3g`) | Goal Matrix: `0g:10.7%` `1g:23.9%` `2g:26.7%` `3g:19.9%` `4g:11.2%` `5+g:7.7%` | Top-3 Consensus: `0-1 (16.0%) | 1-1 (13.8%) | 0-0 (10.9%)` (Agreement `91/100`).
* **Full Institutional Read**: Low-tempo grind (`2.14g`, `Under 2.5 61.6%`). Coherent projection lands on **`0-1`** (`1X 47.8%`, `X2 82.1%`).

---

### 3. Everton vs Manchester City (`29 Dec 2026, 21:15 UTC`) — *Routine Match*
* **Elo & Momentum**: **Everton `1551.1` (`-39.4` over 5g)** vs **Manchester City `1782.4` (`+4.2` over 5g)** (`-231.3` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Everton**: `LDLLL` (`1/15` pts, **`5 GF / 10 GA`**, `O2.5` in `4/5`, `BTTS` in `4/5`) — *L 1-2 @ Brighton (14 Dec) | L 1-2 @ Nottingham (21 Dec) | L 0-2 vs Sunderland (27 Dec)*.
  * **Manchester City**: `WDDWW` (`11/15` pts, **`10 GF / 6 GA`**, `O2.5` in `3/5`, `BTTS` in `4/5`) — *D 3-3 vs Chelsea (13 Dec) | W 2-1 vs Hull (20 Dec) | W 2-1 @ Newcastle (27 Dec)*.
* **Model Profile**: Threat `◄ 31% – 69% ►` | `λH 0.82 – λA 1.83` (`2.65g`) | `1X2: 15.3% / 24.9% / 59.9%` (`5.4 / 4.47 / 1.66`) | `O2.5: 50.3%` | `BTTS: 48.8%` | `DC 1X: 41.5% (@2.45)` / `X2: 83.9% (@1.21)` | Top 5: `0-1` (11.9%), `1-1` (11.8%), `0-2` (11.7%), `1-2` (9.6%), `0-0` (8.2%).
* **Oracle vNext.5 3-Head Read**: Direction `H 16 [██|▒▒▒▒|▓▓▓▓▓▓▓▓▓] A 59 (X 25)` (Winner Confidence: **🟢 72 · Clear Fav**) | Pure Goal Outlook: **Likely `2g`** (🟢 80% (4/5) | Target `2.54`, `±0.88`, Range `2-4g`) | Goal Matrix: `0g:6.8%` `1g:18.2%` `2g:24.5%` `3g:22.0%` `4g:14.8%` `5+g:13.6%` | Top-3 Consensus: `0-1 (12.8%) | 1-1 (12.3%) | 0-2 (10.1%)` (Agreement `95/100`).
* **Full Institutional Read**: **Major Elo chasm (`231` pts to Manchester City)**. Coherent projection lands on **`0-3`** (`1X 41.5%`, `X2 83.9%`).

---

### 4. Fulham vs Arsenal (`30 Dec 2026, 20:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **Fulham `1526.2` (`-25.6` over 5g)** vs **Arsenal `1818.8` (`-7.5` over 5g)** (`-292.6` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Fulham**: `LDDLL` (`2/15` pts, **`4 GF / 10 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *D 2-2 @ Everton (07 Dec) | L 0-2 vs Brentford (13 Dec) | L 0-3 @ Leeds (20 Dec)*.
  * **Arsenal**: `DDWWD` (`9/15` pts, **`10 GF / 6 GA`**, `O2.5` in `2/5`, `BTTS` in `5/5`) — *W 4-1 vs Bournemouth (14 Dec) | W 3-2 vs Manchester Utd (21 Dec) | D 1-1 @ Crystal Palace (28 Dec)*.
* **Model Profile**: Threat `◄ 26% – 74% ►` | `λH 0.63 – λA 1.84` (`2.47g`) | `1X2: 11.1% / 23.9% / 65.0%` (`6.84 / 4.65 / 1.53`) | `O2.5: 46.1%` | `BTTS: 41.8%` | `DC 1X: 36.9% (@2.77)` / `X2: 87.8% (@1.15)` | Top 5: `0-1` (14.6%), `0-2` (14.2%), `1-1` (11.0%), `0-0` (9.6%), `1-2` (8.9%).
* **Oracle vNext.5 3-Head Read**: Direction `H 12 [██|▒▒▒▒|▓▓▓▓▓▓▓▓▓] A 63 (X 25)` (Winner Confidence: **🔥 84 · Strong Fav**) | Pure Goal Outlook: **Likely `2g`** (🟢 100% (5/5) | Target `2.26`, `±0.87`, Range `1-3g`) | Goal Matrix: `0g:8.0%` `1g:20.2%` `2g:25.5%` `3g:21.5%` `4g:13.6%` `5+g:11.2%` | Top-3 Consensus: `0-1 (15.1%) | 0-2 (12.0%) | 1-1 (11.9%)` (Agreement `95/100`).
* **Full Institutional Read**: **Major Elo chasm (`293` pts to Arsenal)**. Coherent projection lands on **`0-2`** (`1X 36.9%`, `X2 87.8%`).

---

### 5. Crystal Palace vs Bournemouth (`30 Dec 2026, 20:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **Crystal Palace `1522.9` (`+31.9` over 5g)** vs **Bournemouth `1616.0` (`-50.1` over 5g)** (`-93.2` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Crystal Palace**: `DWWDD` (`9/15` pts, **`9 GF / 7 GA`**, `O2.5` in `3/5`, `BTTS` in `4/5`) — *W 1-0 vs Sunderland (17 Dec) | D 2-2 @ Sunderland (21 Dec) | D 1-1 vs Arsenal (28 Dec)*.
  * **Bournemouth**: `LLLDL` (`1/15` pts, **`4 GF / 12 GA`**, `O2.5` in `2/5`, `BTTS` in `3/5`) — *L 2-4 @ Liverpool (17 Dec) | D 1-1 vs Coventry (20 Dec) | L 0-1 @ Tottenham (27 Dec)*.
* **Model Profile**: Threat `◄ 40% – 60% ►` | `λH 1.12 – λA 1.66` (`2.78g`) | `1X2: 24.5% / 27.0% / 48.5%` (`3.74 / 3.87 / 2.1`) | `O2.5: 52.7%` | `BTTS: 56.1%` | `DC 1X: 52.2% (@1.9)` / `X2: 74.9% (@1.36)` | Top 5: `1-1` (12.8%), `1-2` (9.5%), `0-1` (9.2%), `0-2` (8.5%), `0-0` (7.4%).
* **Oracle vNext.5 3-Head Read**: Direction `H 25 [████|▒▒▒▒|▓▓▓▓▓▓▓] A 48 (X 27)` (Winner Confidence: **🟡 45 · Slight Lean**) | Pure Goal Outlook: **Likely `3g`** (🟡 60% (3/5) | Target `2.59`, `±0.89`, Range `2-4g`) | Goal Matrix: `0g:6.1%` `1g:17.1%` `2g:23.9%` `3g:22.2%` `4g:15.5%` `5+g:15.1%` | Top-3 Consensus: `1-1 (13.1%) | 0-1 (10.4%) | 1-2 (9.3%)` (Agreement `96/100`).
* **Full Institutional Read**: **Strong momentum swing to Crystal Palace** (`+31.9` vs `-50.1` Elo). Coherent projection lands on **`1-2`** (`1X 52.2%`, `X2 74.9%`).

---

### 6. Coventry vs Brentford (`30 Dec 2026, 20:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **Coventry `1457.6` (`-14.8` over 5g)** vs **Brentford `1610.3` (`-4.7` over 5g)** (`-152.8` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Coventry**: `WLLDL` (`4/15` pts, **`5 GF / 13 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *L 0-6 vs Aston Villa (14 Dec) | D 1-1 @ Bournemouth (20 Dec) | L 1-3 vs Chelsea (28 Dec)*.
  * **Brentford**: `DDWLD` (`6/15` pts, **`5 GF / 6 GA`**, `O2.5` in `1/5`, `BTTS` in `3/5`) — *W 2-0 @ Fulham (13 Dec) | L 1-4 vs Newcastle (19 Dec) | D 0-0 @ Ipswich (27 Dec)*.
* **Model Profile**: Threat `◄ 37% – 63% ►` | `λH 1.17 – λA 2.03` (`3.20g`) | `1X2: 20.5% / 23.6% / 55.9%` (`4.62 / 4.26 / 1.85`) | `O2.5: 62.2%` | `BTTS: 61.3%` | `DC 1X: 45.2% (@2.22)` / `X2: 78.8% (@1.29)` | Top 5: `1-1` (10.8%), `1-2` (9.7%), `0-2` (8.3%), `0-1` (7.4%), `1-3` (6.6%).
* **Oracle vNext.5 3-Head Read**: Direction `H 21 [███|▒▒▒▒|▓▓▓▓▓▓▓▓] A 55 (X 24)` (Winner Confidence: **🟢 67 · Clear Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `3.05`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:4.0%` `1g:13.0%` `2g:20.8%` `3g:22.2%` `4g:17.9%` `5+g:22.1%` | Top-3 Consensus: `1-1 (11.0%) | 1-2 (9.6%) | 0-1 (8.4%)` (Agreement `97/100`).
* **Full Institutional Read**: **Major Elo chasm (`153` pts to Brentford)**. High-tempo profile (`3.20g`, `O2.5 62.2%`, `BTTS 61.3%`). Coherent projection lands on **`1-2`** (`1X 45.2%`, `X2 78.8%`).

---

### 7. Manchester Utd vs Sunderland (`30 Dec 2026, 20:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **Manchester Utd `1571.8` (`-5.8` over 5g)** vs **Sunderland `1515.6` (`+18.7` over 5g)** (`+56.2` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Manchester Utd**: `LWLLW` (`6/15` pts, **`9 GF / 8 GA`**, `O2.5` in `4/5`, `BTTS` in `4/5`) — *L 1-2 @ Crystal Palace (14 Dec) | L 2-3 @ Arsenal (21 Dec) | W 2-0 vs Nottingham (28 Dec)*.
  * **Sunderland**: `WDLDW` (`8/15` pts, **`7 GF / 5 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *L 0-1 @ Crystal Palace (17 Dec) | D 2-2 vs Crystal Palace (21 Dec) | W 2-0 @ Everton (27 Dec)*.
* **Model Profile**: Threat `◄ 68% – 32% ►` | `λH 1.79 – λA 0.83` (`2.62g`) | `1X2: 58.7% / 25.4% / 15.9%` (`1.6 / 4.57 / 5.89`) | `O2.5: 49.8%` | `BTTS: 49.1%` | `DC 1X: 83.1% (@1.19)` / `X2: 42.8% (@2.57)` | Top 5: `1-1` (12.1%), `1-0` (12.0%), `2-0` (11.6%), `2-1` (9.6%), `0-0` (8.4%).
* **Oracle vNext.5 3-Head Read**: Direction `H 57 [█████████|▒▒▒▒|▓▓] A 17 (X 26)` (Winner Confidence: **🟢 68 · Clear Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 80% (4/5) | Target `2.70`, `±0.88`, Range `2-4g`) | Goal Matrix: `0g:6.9%` `1g:18.5%` `2g:24.7%` `3g:22.0%` `4g:14.7%` `5+g:13.3%` | Top-3 Consensus: `1-0 (12.7%) | 1-1 (12.5%) | 2-0 (9.9%)` (Agreement `95/100`).
* **Full Institutional Read**: Balanced tactical profile (`68%–32%` threat, `2.62g` expected). Coherent projection lands on **`2-0`** (`1X 83.1%`, `X2 42.8%`).

---

### 8. Newcastle vs Nottingham (`30 Dec 2026, 20:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **Newcastle `1590.6` (`+16.2` over 5g)** vs **Nottingham `1563.7` (`-1.5` over 5g)** (`+27.0` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Newcastle**: `WLWWL` (`9/15` pts, **`10 GF / 5 GA`**, `O2.5` in `4/5`, `BTTS` in `3/5`) — *W 3-0 @ Ipswich (13 Dec) | W 4-1 @ Brentford (19 Dec) | L 1-2 vs Manchester City (27 Dec)*.
  * **Nottingham**: `DDDWL` (`6/15` pts, **`5 GF / 6 GA`**, `O2.5` in `2/5`, `BTTS` in `3/5`) — *D 2-2 @ Sunderland (14 Dec) | W 2-1 vs Everton (21 Dec) | L 0-2 @ Manchester Utd (28 Dec)*.
* **Model Profile**: Threat `◄ 56% – 44% ►` | `λH 1.54 – λA 1.22` (`2.76g`) | `1X2: 43.3% / 27.8% / 28.9%` (`2.17 / 3.64 / 3.58`) | `O2.5: 50.7%` | `BTTS: 56.7%` | `DC 1X: 70.7% (@1.36)` / `X2: 57.3% (@1.8)` | Top 5: `1-1` (13.2%), `2-1` (9.1%), `1-0` (8.6%), `0-0` (7.5%), `2-0` (7.4%).
* **Oracle vNext.5 3-Head Read**: Direction `H 43 [██████|▒▒▒▒|▓▓▓▓▓] A 29 (X 28)` (Winner Confidence: **🟡 29 · Slight Lean**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.74`, `±0.88`, Range `2-4g`) | Goal Matrix: `0g:6.7%` `1g:18.1%` `2g:24.5%` `3g:22.1%` `4g:14.9%` `5+g:13.8%` | Top-3 Consensus: `1-1 (13.9%) | 1-0 (10.2%) | 2-1 (9.2%)` (Agreement `96/100`).
* **Full Institutional Read**: Balanced tactical profile (`56%–44%` threat, `2.76g` expected). Coherent projection lands on **`2-1`** (`1X 70.7%`, `X2 57.3%`).

---

### 9. Aston Villa vs Liverpool (`30 Dec 2026, 21:15 UTC`) — *Routine Match*
* **Elo & Momentum**: **Aston Villa `1664.0` (`+35.2` over 5g)** vs **Liverpool `1677.4` (`-10.5` over 5g)** (`-13.4` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Aston Villa**: `WDWWW` (`13/15` pts, **`15 GF / 4 GA`**, `O2.5` in `3/5`, `BTTS` in `2/5`) — *W 6-0 @ Coventry (14 Dec) | W 2-0 @ Chelsea (22 Dec) | W 2-0 vs Leeds (26 Dec)*.
  * **Liverpool**: `LDWWD` (`8/15` pts, **`7 GF / 7 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *W 4-2 vs Bournemouth (17 Dec) | W 2-1 vs Tottenham (20 Dec) | D 1-1 @ Hull (27 Dec)*.
* **Model Profile**: Threat `◄ 48% – 52% ►` | `λH 1.51 – λA 1.62` (`3.13g`) | `1X2: 34.6% / 26.2% / 39.3%` (`2.64 / 4.06 / 2.57`) | `O2.5: 58.2%` | `BTTS: 63.6%` | `DC 1X: 60.8% (@1.6)` / `X2: 65.5% (@1.57)` | Top 5: `1-1` (11.9%), `1-2` (8.6%), `2-1` (8.0%), `2-2` (6.7%), `0-1` (6.1%).
* **Oracle vNext.5 3-Head Read**: Direction `H 35 [█████|▒▒▒▒|▓▓▓▓▓▓] A 39 (X 26)` (Winner Confidence: **🔴 10 · Coin-Flip**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.90`, `±0.90`, Range `2-4g`) | Goal Matrix: `0g:4.9%` `1g:14.7%` `2g:22.2%` `3g:22.4%` `4g:16.9%` `5+g:18.8%` | Top-3 Consensus: `1-1 (12.8%) | 1-2 (9.1%) | 2-1 (8.4%)` (Agreement `95/100`).
* **Full Institutional Read**: **Strong momentum swing to Aston Villa** (`+35.2` vs `-10.5` Elo). Coherent projection lands on **`2-2`** (`1X 60.8%`, `X2 65.5%`).

---

### 10. Ipswich vs Chelsea (`30 Dec 2026, 21:15 UTC`) — *Routine Match*
* **Elo & Momentum**: **Ipswich `1406.2` (`-23.1` over 5g)** vs **Chelsea `1626.9` (`+21.4` over 5g)** (`-220.7` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Ipswich**: `LLLLD` (`1/15` pts, **`1 GF / 11 GA`**, `O2.5` in `3/5`, `BTTS` in `1/5`) — *L 0-3 vs Newcastle (13 Dec) | L 0-4 @ Brighton (21 Dec) | D 0-0 vs Brentford (27 Dec)*.
  * **Chelsea**: `WWDLW` (`10/15` pts, **`11 GF / 7 GA`**, `O2.5` in `4/5`, `BTTS` in `3/5`) — *D 3-3 @ Manchester City (13 Dec) | L 0-2 vs Aston Villa (22 Dec) | W 3-1 @ Coventry (28 Dec)*.
* **Model Profile**: Threat `◄ 34% – 66% ►` | `λH 1.22 – λA 2.34` (`3.56g`) | `1X2: 17.8% / 21.1% / 61.1%` (`5.39 / 4.52 / 1.69`) | `O2.5: 66.6%` | `BTTS: 65.3%` | `DC 1X: 40.4% (@2.46)` / `X2: 81.2% (@1.23)` | Top 5: `1-2` (9.4%), `1-1` (9.1%), `0-2` (7.7%), `1-3` (7.4%), `0-3` (6.0%).
* **Oracle vNext.5 3-Head Read**: Direction `H 19 [███|▒▒▒|▓▓▓▓▓▓▓▓▓] A 60 (X 22)` (Winner Confidence: **🔥 83 · Strong Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `3.15`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:3.2%` `1g:11.1%` `2g:19.1%` `3g:21.8%` `4g:18.7%` `5+g:26.1%` | Top-3 Consensus: `1-2 (10.3%) | 1-1 (10.0%) | 0-1 (7.6%)` (Agreement `95/100`).
* **Full Institutional Read**: **Major Elo chasm (`221` pts to Chelsea)**. **Hot away momentum for Chelsea** (`+21.4` vs `-23.1` Elo). High-tempo profile (`3.56g`, `O2.5 66.6%`, `BTTS 65.3%`). Coherent projection lands on **`1-2`** (`1X 40.4%`, `X2 81.2%`).

---

## Director's Final Matchday Takeaways
1. **Fastest Tempo / Fireworks Watch**: **Ipswich vs Chelsea** (`3.56g`, `O2.5 66.6%`, Score **`1-2`**).
2. **Tightest / Lowest-Scoring Grind**: **Hull vs Leeds** (`2.14g`, `Under 2.5 61.6%`, Score **`0-1`**).
3. **Top BTTS Yes Read**: **Ipswich vs Chelsea** (`BTTS 65.3%`, Score **`1-2`**).
