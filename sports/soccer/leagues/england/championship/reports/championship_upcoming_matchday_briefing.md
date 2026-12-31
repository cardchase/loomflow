# ⚽ English Championship — Upcoming Matchday Briefing (29 Dec 2026)
**Sources**: [`soccer_upcoming.csv`](file:///D:/Project/Desk/sports/soccer/data/soccer_upcoming.csv) + [`championship_clean.csv`](file:///D:/Project/Desk/sports/soccer/leagues/england/championship/data/championship_clean.csv) (`5,220` pure matches through `27 Dec 2026`)  
**Engine**: ⭐ Oracle vNext.4 — Forward-Coherent DIBP-MLE (`scale_h=0.981`, `scale_a=0.995`, `ρ=+0.008`, `δ_diag=+0.033`) + Marginal-Consistent L2 Bayes Decoding + **Live Elo & 5-Match Momentum Layer**  
**Capital Status**: `CAPITAL PROTECTED (0 Active Streams — Failed 3/3 Val Folds @ EV>=5%)` (Holdout Brier vs Closing Bet365: `OU2.5 +29.4 bps`, `BTTS +21.3 bps`) | **Fixtures**: `12`

---

## Executive Matchday Matrix (Elo + Momentum + Oracle Engine)

| Kickoff (UTC) | Match | Live Elo (`H vs A`) | 5g Elo Δ (`H / A`) | Last-5 Form (`H / A`) | Attack Threat | Tempo / O2.5 | BTTS Yes | Oracle Score & Read |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `29 Dec 19:00` | **Wrexham vs Blackburn** | `1525 vs 1432` | `+16.1 / -38.3` ⚠️ | `DWLWW / LDLLL` | `◄ 64% – 36% ►` | `2.52g` (`44.9%`) | `48.3%` | **`2-0`** / **Directional Edge (`2-0`)** |
| `29 Dec 20:45` | **Bristol City vs Stoke** | `1449 vs 1492` | `-45.0 / +1.7` ⚠️ | `LLLLD / WLWDL` | `◄ 45% – 55% ►` | `2.35g` (`39.4%`) | `47.6%` | **`0-0`** / **Tight Grind — Under Lean (`0-0`)** |
| `29 Dec 20:45` | **Burnley vs Lincoln** | `1598 vs 1473` | `-40.4 / +2.8` ⚠️ | `DDLDL / LWDDD` | `◄ 55% – 45% ►` | `2.73g` (`52.3%`) | `55.6%` | **`2-1`** / **Coin-Flip — BTTS Watch (`2-1`)** |
| `29 Dec 20:45` | **Derby vs Sheffield Utd** | `1463 vs 1553` | `+28.8 / +18.8` 🔥 | `DWWDD / DDWLW` | `◄ 43% – 57% ►` | `2.54g` (`45.9%`) | `51.4%` | **`1-1`** / **Home Momentum Surge (`1-1`)** |
| `29 Dec 20:45` | **Middlesbrough vs Bolton** | `1629 vs 1412` | `+3.9 / +46.5` 🔥 | `DWWWL / WWWLW` | `◄ 72% – 28% ►` | `3.41g` (`62.9%`) | `56.9%` | **`2-1`** / **Heavy Home Edge (`2-1`)** |
| `29 Dec 20:45` | **Millwall vs Portsmouth** | `1562 vs 1487` | `+13.4 / -22.7` ⚠️ | `WDDDW / LWLLD` | `◄ 61% – 39% ►` | `2.47g` (`43.9%`) | `48.8%` | **`1-0`** / **Tight Grind — Under Lean (`1-0`)** |
| `29 Dec 20:45` | **Norwich vs Charlton** | `1547 vs 1433` | `+11.6 / +26.8` 🔥 | `DDDWD / WLDDW` | `◄ 70% – 30% ►` | `2.60g` (`48.5%`) | `46.5%` | **`2-0`** / **Directional Edge (`2-0`)** |
| `29 Dec 20:45` | **Watford vs Wolves** | `1423 vs 1613` | `+1.6 / +0.5` ⚖️ | `LDLWD / WWDLD` | `◄ 34% – 66% ►` | `3.02g` (`57.9%`) | `56.3%` | **`1-2`** / **Strong Away Edge (`1-2`)** |
| `29 Dec 20:45` | **West Brom vs Preston** | `1549 vs 1376` | `+5.6 / +0.4` ⚖️ | `WDLWD / DLLDD` | `◄ 77% – 23% ►` | `2.24g` (`38.9%`) | `33.5%` | **`2-0`** / **Heavy Home Edge (`2-0`)** |
| `29 Dec 20:45` | **Swansea vs QPR** | `1541 vs 1475` | `-9.3 / -19.8` ⚖️ | `WLDDD / LLWLD` | `◄ 57% – 43% ►` | `2.68g` (`51.2%`) | `54.0%` | **`2-1`** / **Directional Edge (`2-1`)** |
| `29 Dec 21:00` | **Birmingham vs Cardiff** | `1538 vs 1461` | `-8.0 / +40.6` 🔥 | `LDWLW / WDWWL` | `◄ 60% – 40% ►` | `2.85g` (`53.5%`) | `56.4%` | **`2-1`** / **Hot Road Dog (`2-1`)** |
| `29 Dec 21:15` | **Southampton vs West Ham** | `1592 vs 1574` | `-41.6 / +5.7` ⚠️ | `LDLWL / DLWWD` | `◄ 50% – 50% ►` | `3.66g` (`66.3%`) | `71.0%` | **`2-2`** / **Fireworks — O2.5 + BTTS (`2-2`)** |

---

## Match-by-Match Institutional Deep Read

### 1. Wrexham vs Blackburn (`29 Dec 2026, 19:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Wrexham `1524.8` (`+16.1` over 5g)** vs **Blackburn `1431.8` (`-38.3` over 5g)** (`+93.1` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Wrexham**: `DWLWW` (`10/15` pts, **`7 GF / 4 GA`**, `O2.5` in `2/5`, `BTTS` in `3/5`) — *L 0-1 @ Bolton (12 Dec) | W 2-1 vs QPR (20 Dec) | W 2-1 @ Stoke (27 Dec)*.
  * **Blackburn**: `LDLLL` (`1/15` pts, **`5 GF / 11 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *L 0-1 vs Derby (13 Dec) | L 2-3 @ Southampton (20 Dec) | L 0-2 vs Birmingham (27 Dec)*.
* **Model Profile**: Threat `◄ 64% – 36% ►` | `λH 1.62 – λA 0.90` (`2.52g`) | `1X2: 52.6% / 27.1% / 20.3%` (`1.82 / 3.63 / 4.85`) | `O2.5: 44.9%` | `BTTS: 48.3%` | `DC 1X: 79.6% (@1.21)` / `X2: 47.5% (@2.08)` | Top 5: `1-1` (12.8%), `1-0` (12.7%), `2-0` (10.2%), `2-1` (9.2%), `0-0` (8.8%).
* **Oracle vNext.5 3-Head Read**: Direction `H 52 [████████|▒▒▒▒|▓▓▓] A 20 (X 27)` (Winner Confidence: **🟢 55 · Clear Fav**) | Pure Goal Outlook: **Likely `2g`** (🟢 80% (4/5) | Target `2.01`, `±0.86`, Range `1-3g`) | Goal Matrix: `0g:8.4%` `1g:20.9%` `2g:25.8%` `3g:21.3%` `4g:13.1%` `5+g:10.5%` | Top-3 Consensus: `1-0 (13.4%) | 1-1 (13.1%) | 2-0 (9.7%)` (Agreement `99/100`).
* **Full Institutional Read**: Balanced tactical profile (`64%–36%` threat, `2.52g` expected). Coherent projection lands on **`2-0`** (`1X 79.6%`, `X2 47.5%`).

---

### 2. Bristol City vs Stoke (`29 Dec 2026, 20:45 UTC`) — *Routine Match*
* **Elo & Momentum**: **Bristol City `1448.9` (`-45.0` over 5g)** vs **Stoke `1491.5` (`+1.7` over 5g)** (`-42.6` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Bristol City**: `LLLLD` (`1/15` pts, **`4 GF / 14 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *L 0-2 @ West Ham (13 Dec) | L 1-4 vs Cardiff (19 Dec) | D 1-1 @ QPR (27 Dec)*.
  * **Stoke**: `WLWDL` (`7/15` pts, **`6 GF / 7 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *W 1-0 vs West Brom (12 Dec) | D 3-3 @ Burnley (20 Dec) | L 1-2 vs Wrexham (27 Dec)*.
* **Model Profile**: Threat `◄ 45% – 55% ►` | `λH 1.05 – λA 1.30` (`2.35g`) | `1X2: 29.1% / 29.9% / 40.9%` (`3.23 / 3.45 / 2.36`) | `O2.5: 39.4%` | `BTTS: 47.6%` | `DC 1X: 59.1% (@1.67)` / `X2: 70.9% (@1.4)` | Top 5: `1-1` (14.0%), `0-1` (12.1%), `0-0` (10.3%), `1-0` (9.8%), `1-2` (8.2%).
* **Oracle vNext.5 3-Head Read**: Direction `H 29 [████|▒▒▒▒▒|▓▓▓▓▓▓] A 41 (X 30)` (Winner Confidence: **🔴 24 · Coin-Flip**) | Pure Goal Outlook: **Likely `2g`** (🟢 100% (5/5) | Target `2.02`, `±0.83`, Range `1-3g`) | Goal Matrix: `0g:10.5%` `1g:23.6%` `2g:26.7%` `3g:20.1%` `4g:11.3%` `5+g:7.9%` | Top-3 Consensus: `1-1 (14.5%) | 0-1 (13.1%) | 1-0 (10.5%)` (Agreement `98/100`).
* **Full Institutional Read**: Low-tempo grind (`2.35g`, `Under 2.5 60.6%`). Coherent projection lands on **`0-0`** (`1X 59.1%`, `X2 70.9%`).

---

### 3. Burnley vs Lincoln (`29 Dec 2026, 20:45 UTC`) — *Line Move (Draw Risk)*
* **Elo & Momentum**: **Burnley `1598.1` (`-40.4` over 5g)** vs **Lincoln `1473.0` (`+2.8` over 5g)** (`+125.1` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Burnley**: `DDLDL` (`3/15` pts, **`6 GF / 10 GA`**, `O2.5` in `3/5`, `BTTS` in `4/5`) — *L 0-3 @ Sheffield Utd (13 Dec) | D 3-3 vs Stoke (20 Dec) | L 1-2 @ Bolton (26 Dec)*.
  * **Lincoln**: `LWDDD` (`6/15` pts, **`7 GF / 6 GA`**, `O2.5` in `2/5`, `BTTS` in `3/5`) — *D 2-2 vs Norwich (14 Dec) | D 1-1 @ Derby (20 Dec) | D 0-0 vs West Brom (27 Dec)*.
* **Model Profile**: Threat `◄ 55% – 45% ►` | `λH 1.51 – λA 1.22` (`2.73g`) | `1X2: 42.6% / 27.6% / 29.8%` (`2.29 / 3.42 / 3.44`) | `O2.5: 52.3%` | `BTTS: 55.6%` | `DC 1X: 70.3% (@1.37)` / `X2: 57.3% (@1.72)` | Top 5: `1-1` (13.1%), `1-0` (9.6%), `2-1` (8.8%), `0-1` (7.8%), `2-0` (7.2%).
* **Oracle vNext.5 3-Head Read**: Direction `H 43 [██████|▒▒▒▒|▓▓▓▓▓] A 30 (X 28)` (Winner Confidence: **🟡 28 · Slight Lean**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.58`, `±0.89`, Range `2-4g`) | Goal Matrix: `0g:6.2%` `1g:17.3%` `2g:24.0%` `3g:22.2%` `4g:15.4%` `5+g:14.8%` | Top-3 Consensus: `1-1 (12.8%) | 1-0 (9.6%) | 2-1 (8.6%)` (Agreement `98/100`).
* **Full Institutional Read**: Balanced tactical profile (`55%–45%` threat, `2.73g` expected). Coherent projection lands on **`2-1`** (`1X 70.3%`, `X2 57.3%`).

---

### 4. Derby vs Sheffield Utd (`29 Dec 2026, 20:45 UTC`) — *Routine Match*
* **Elo & Momentum**: **Derby `1462.7` (`+28.8` over 5g)** vs **Sheffield Utd `1552.5` (`+18.8` over 5g)** (`-89.8` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Derby**: `DWWDD` (`9/15` pts, **`7 GF / 3 GA`**, `O2.5` in `1/5`, `BTTS` in `3/5`) — *W 1-0 @ Blackburn (13 Dec) | D 1-1 vs Lincoln (20 Dec) | D 1-1 @ Preston (27 Dec)*.
  * **Sheffield Utd**: `DDWLW` (`8/15` pts, **`7 GF / 5 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *W 3-0 vs Burnley (13 Dec) | L 0-2 @ West Brom (19 Dec) | W 1-0 vs Middlesbrough (26 Dec)*.
* **Model Profile**: Threat `◄ 43% – 57% ►` | `λH 1.09 – λA 1.45` (`2.54g`) | `1X2: 27.6% / 28.5% / 44.0%` (`3.52 / 3.4 / 2.24`) | `O2.5: 45.9%` | `BTTS: 51.4%` | `DC 1X: 56.1% (@1.73)` / `X2: 72.3% (@1.35)` | Top 5: `1-1` (13.5%), `0-1` (11.2%), `1-2` (8.7%), `0-0` (8.5%), `1-0` (8.4%).
* **Oracle vNext.5 3-Head Read**: Direction `H 28 [████|▒▒▒▒|▓▓▓▓▓▓▓] A 44 (X 28)` (Winner Confidence: **🟡 34 · Slight Lean**) | Pure Goal Outlook: **Likely `2g`** (🟢 100% (5/5) | Target `2.35`, `±0.86`, Range `1-3g`) | Goal Matrix: `0g:8.1%` `1g:20.4%` `2g:25.6%` `3g:21.4%` `4g:13.5%` `5+g:11.1%` | Top-3 Consensus: `1-1 (13.7%) | 0-1 (11.6%) | 1-2 (8.9%)` (Agreement `99/100`).
* **Full Institutional Read**: Balanced tactical profile (`43%–57%` threat, `2.54g` expected). Coherent projection lands on **`1-1`** (`1X 56.1%`, `X2 72.3%`).

---

### 5. Middlesbrough vs Bolton (`29 Dec 2026, 20:45 UTC`) — *Heavy Favorite*
* **Elo & Momentum**: **Middlesbrough `1629.1` (`+3.9` over 5g)** vs **Bolton `1411.6` (`+46.5` over 5g)** (`+217.4` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Middlesbrough**: `DWWWL` (`10/15` pts, **`7 GF / 3 GA`**, `O2.5` in `1/5`, `BTTS` in `2/5`) — *W 3-1 @ Preston (12 Dec) | W 1-0 vs Portsmouth (20 Dec) | L 0-1 @ Sheffield Utd (26 Dec)*.
  * **Bolton**: `WWWLW` (`12/15` pts, **`10 GF / 6 GA`**, `O2.5` in `4/5`, `BTTS` in `4/5`) — *W 1-0 vs Wrexham (12 Dec) | L 2-3 @ Watford (19 Dec) | W 2-1 vs Burnley (26 Dec)*.
* **Model Profile**: Threat `◄ 72% – 28% ►` | `λH 2.46 – λA 0.95` (`3.41g`) | `1X2: 68.2% / 19.5% / 12.3%` (`1.4 / 5.53 / 7.71`) | `O2.5: 62.9%` | `BTTS: 56.9%` | `DC 1X: 87.7% (@1.12)` / `X2: 31.9% (@3.22)` | Top 5: `2-0` (9.7%), `2-1` (9.2%), `1-1` (8.9%), `3-0` (7.9%), `1-0` (7.9%).
* **Oracle vNext.5 3-Head Read**: Direction `H 68 [██████████|▒▒▒|▓▓] A 12 (X 20)` (Winner Confidence: **🔥 100 · Strong Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 80% (4/5) | Target `3.31`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:3.9%` `1g:12.7%` `2g:20.6%` `3g:22.2%` `4g:18.0%` `5+g:22.7%` | Top-3 Consensus: `2-1 (10.4%) | 2-0 (9.7%) | 1-1 (9.5%)` (Agreement `96/100`).
* **Full Institutional Read**: **Major Elo chasm (`217` pts to Middlesbrough)**. High-tempo profile (`3.41g`, `O2.5 62.9%`, `BTTS 56.9%`). Coherent projection lands on **`2-1`** (`1X 87.7%`, `X2 31.9%`).

---

### 6. Millwall vs Portsmouth (`29 Dec 2026, 20:45 UTC`) — *Routine Match*
* **Elo & Momentum**: **Millwall `1561.9` (`+13.4` over 5g)** vs **Portsmouth `1486.7` (`-22.7` over 5g)** (`+75.2` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Millwall**: `WDDDW` (`9/15` pts, **`7 GF / 5 GA`**, `O2.5` in `2/5`, `BTTS` in `4/5`) — *D 1-1 @ Wolves (13 Dec) | D 1-1 vs Charlton (19 Dec) | W 1-0 @ Cardiff (27 Dec)*.
  * **Portsmouth**: `LWLLD` (`4/15` pts, **`5 GF / 8 GA`**, `O2.5` in `1/5`, `BTTS` in `1/5`) — *L 0-1 vs Birmingham (13 Dec) | L 0-1 @ Middlesbrough (20 Dec) | D 4-4 vs Watford (27 Dec)*.
* **Model Profile**: Threat `◄ 61% – 39% ►` | `λH 1.50 – λA 0.97` (`2.47g`) | `1X2: 48.0% / 28.3% / 23.7%` (`2.0 / 3.52 / 4.2`) | `O2.5: 43.9%` | `BTTS: 48.8%` | `DC 1X: 76.3% (@1.27)` / `X2: 52.0% (@1.92)` | Top 5: `1-1` (13.4%), `1-0` (12.4%), `2-0` (9.2%), `0-0` (9.2%), `2-1` (8.9%).
* **Oracle vNext.5 3-Head Read**: Direction `H 48 [███████|▒▒▒▒|▓▓▓▓] A 24 (X 28)` (Winner Confidence: **🟡 43 · Slight Lean**) | Pure Goal Outlook: **Likely `2g`** (🟢 100% (5/5) | Target `2.08`, `±0.86`, Range `1-3g`) | Goal Matrix: `0g:8.7%` `1g:21.3%` `2g:26.0%` `3g:21.1%` `4g:12.8%` `5+g:10.1%` | Top-3 Consensus: `1-1 (13.6%) | 1-0 (13.0%) | 2-1 (9.2%)` (Agreement `99/100`).
* **Full Institutional Read**: Low-tempo grind (`2.47g`, `Under 2.5 56.1%`). Coherent projection lands on **`1-0`** (`1X 76.3%`, `X2 52.0%`).

---

### 7. Norwich vs Charlton (`29 Dec 2026, 20:45 UTC`) — *Routine Match*
* **Elo & Momentum**: **Norwich `1547.1` (`+11.6` over 5g)** vs **Charlton `1432.6` (`+26.8` over 5g)** (`+114.5` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Norwich**: `DDDWD` (`7/15` pts, **`9 GF / 7 GA`**, `O2.5` in `3/5`, `BTTS` in `5/5`) — *D 2-2 @ Lincoln (14 Dec) | W 3-1 vs Wolves (20 Dec) | D 1-1 @ West Ham (27 Dec)*.
  * **Charlton**: `WLDDW` (`8/15` pts, **`6 GF / 6 GA`**, `O2.5` in `2/5`, `BTTS` in `4/5`) — *D 1-1 vs Swansea (13 Dec) | D 1-1 @ Millwall (19 Dec) | W 2-1 vs Southampton (27 Dec)*.
* **Model Profile**: Threat `◄ 70% – 30% ►` | `λH 1.81 – λA 0.79` (`2.60g`) | `1X2: 59.7% / 24.9% / 15.4%` (`1.58 / 4.54 / 5.66`) | `O2.5: 48.5%` | `BTTS: 46.5%` | `DC 1X: 84.5% (@1.17)` / `X2: 40.3% (@2.52)` | Top 5: `1-0` (13.1%), `2-0` (11.8%), `1-1` (11.7%), `2-1` (9.3%), `0-0` (8.2%).
* **Oracle vNext.5 3-Head Read**: Direction `H 60 [█████████|▒▒▒▒|▓▓] A 16 (X 25)` (Winner Confidence: **🔥 76 · Strong Fav**) | Pure Goal Outlook: **Likely `2g`** (🟡 60% (3/5) | Target `2.70`, `±0.88`, Range `2-4g`) | Goal Matrix: `0g:7.3%` `1g:19.1%` `2g:25.0%` `3g:21.8%` `4g:14.3%` `5+g:12.5%` | Top-3 Consensus: `1-0 (13.2%) | 1-1 (11.9%) | 2-0 (11.0%)` (Agreement `98/100`).
* **Full Institutional Read**: Balanced tactical profile (`70%–30%` threat, `2.60g` expected). Coherent projection lands on **`2-0`** (`1X 84.5%`, `X2 40.3%`).

---

### 8. Watford vs Wolves (`29 Dec 2026, 20:45 UTC`) — *Routine Match*
* **Elo & Momentum**: **Watford `1423.2` (`+1.6` over 5g)** vs **Wolves `1612.9` (`+0.5` over 5g)** (`-189.7` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Watford**: `LDLWD` (`5/15` pts, **`13 GF / 14 GA`**, `O2.5` in `5/5`, `BTTS` in `5/5`) — *L 2-3 @ QPR (12 Dec) | W 3-2 vs Bolton (19 Dec) | D 4-4 @ Portsmouth (27 Dec)*.
  * **Wolves**: `WWDLD` (`8/15` pts, **`9 GF / 7 GA`**, `O2.5` in `3/5`, `BTTS` in `4/5`) — *D 1-1 vs Millwall (13 Dec) | L 1-3 @ Norwich (20 Dec) | D 2-2 vs Swansea (27 Dec)*.
* **Model Profile**: Threat `◄ 34% – 66% ►` | `λH 1.03 – λA 1.99` (`3.02g`) | `1X2: 18.5% / 23.8% / 57.7%` (`5.04 / 4.27 / 1.68`) | `O2.5: 57.9%` | `BTTS: 56.3%` | `DC 1X: 42.4% (@2.31)` / `X2: 81.4% (@1.21)` | Top 5: `1-1` (11.1%), `1-2` (9.6%), `0-1` (9.5%), `0-2` (9.3%), `1-3` (6.4%).
* **Oracle vNext.5 3-Head Read**: Direction `H 19 [███|▒▒▒▒|▓▓▓▓▓▓▓▓] A 58 (X 24)` (Winner Confidence: **🟢 73 · Clear Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `3.04`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:4.9%` `1g:14.8%` `2g:22.3%` `3g:22.4%` `4g:16.9%` `5+g:18.7%` | Top-3 Consensus: `1-1 (11.1%) | 1-2 (9.7%) | 0-1 (9.7%)` (Agreement `99/100`).
* **Full Institutional Read**: **Major Elo chasm (`190` pts to Wolves)**. Coherent projection lands on **`1-2`** (`1X 42.4%`, `X2 81.4%`).

---

### 9. West Brom vs Preston (`29 Dec 2026, 20:45 UTC`) — *Heavy Favorite*
* **Elo & Momentum**: **West Brom `1549.0` (`+5.6` over 5g)** vs **Preston `1376.0` (`+0.4` over 5g)** (`+173.0` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **West Brom**: `WDLWD` (`8/15` pts, **`5 GF / 2 GA`**, `O2.5` in `0/5`, `BTTS` in `1/5`) — *L 0-1 @ Stoke (12 Dec) | W 2-0 vs Sheffield Utd (19 Dec) | D 0-0 @ Lincoln (27 Dec)*.
  * **Preston**: `DLLDD` (`3/15` pts, **`4 GF / 7 GA`**, `O2.5` in `1/5`, `BTTS` in `4/5`) — *L 1-3 vs Middlesbrough (12 Dec) | D 1-1 @ Swansea (19 Dec) | D 1-1 vs Derby (27 Dec)*.
* **Model Profile**: Threat `◄ 77% – 23% ►` | `λH 1.73 – λA 0.51` (`2.24g`) | `1X2: 65.2% / 24.7% / 10.1%` (`1.45 / 4.78 / 7.81`) | `O2.5: 38.9%` | `BTTS: 33.5%` | `DC 1X: 89.9% (@1.11)` / `X2: 34.7% (@2.96)` | Top 5: `1-0` (17.9%), `2-0` (15.4%), `0-0` (11.8%), `1-1` (10.4%), `3-0` (8.9%).
* **Oracle vNext.5 3-Head Read**: Direction `H 65 [██████████|▒▒▒▒|▓] A 10 (X 25)` (Winner Confidence: **🔥 88 · Strong Fav**) | Pure Goal Outlook: **Likely `2g`** (🟢 100% (5/5) | Target `2.09`, `±0.83`, Range `1-3g`) | Goal Matrix: `0g:10.5%` `1g:23.7%` `2g:26.7%` `3g:20.0%` `4g:11.3%` `5+g:7.8%` | Top-3 Consensus: `1-0 (18.2%) | 2-0 (14.5%) | 1-1 (10.9%)` (Agreement `98/100`).
* **Full Institutional Read**: **Major Elo chasm (`173` pts to West Brom)**. Low-tempo grind (`2.24g`, `Under 2.5 61.1%`). Coherent projection lands on **`2-0`** (`1X 89.9%`, `X2 34.7%`).

---

### 10. Swansea vs QPR (`29 Dec 2026, 20:45 UTC`) — *Routine Match*
* **Elo & Momentum**: **Swansea `1540.9` (`-9.3` over 5g)** vs **QPR `1475.5` (`-19.8` over 5g)** (`+65.4` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Swansea**: `WLDDD` (`6/15` pts, **`9 GF / 8 GA`**, `O2.5` in `3/5`, `BTTS` in `5/5`) — *D 1-1 @ Charlton (13 Dec) | D 1-1 vs Preston (19 Dec) | D 2-2 @ Wolves (27 Dec)*.
  * **QPR**: `LLWLD` (`4/15` pts, **`5 GF / 7 GA`**, `O2.5` in `2/5`, `BTTS` in `3/5`) — *W 3-2 vs Watford (12 Dec) | L 1-2 @ Wrexham (20 Dec) | D 1-1 vs Bristol City (27 Dec)*.
* **Model Profile**: Threat `◄ 57% – 43% ►` | `λH 1.54 – λA 1.14` (`2.68g`) | `1X2: 45.1% / 27.6% / 27.3%` (`2.1 / 3.78 / 3.53`) | `O2.5: 51.2%` | `BTTS: 54.0%` | `DC 1X: 72.7% (@1.35)` / `X2: 54.8% (@1.82)` | Top 5: `1-1` (13.1%), `1-0` (10.3%), `2-1` (9.0%), `2-0` (7.9%), `0-1` (7.7%).
* **Oracle vNext.5 3-Head Read**: Direction `H 45 [███████|▒▒▒▒|▓▓▓▓] A 27 (X 28)` (Winner Confidence: **🟡 38 · Slight Lean**) | Pure Goal Outlook: **Likely `3g`** (🟢 80% (4/5) | Target `2.95`, `±0.89`, Range `2-4g`) | Goal Matrix: `0g:6.5%` `1g:17.8%` `2g:24.3%` `3g:22.1%` `4g:15.1%` `5+g:14.2%` | Top-3 Consensus: `1-1 (12.8%) | 1-0 (10.2%) | 2-1 (8.7%)` (Agreement `97/100`).
* **Full Institutional Read**: Balanced tactical profile (`57%–43%` threat, `2.68g` expected). Coherent projection lands on **`2-1`** (`1X 72.7%`, `X2 54.8%`).

---

### 11. Birmingham vs Cardiff (`29 Dec 2026, 21:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Birmingham `1537.6` (`-8.0` over 5g)** vs **Cardiff `1461.2` (`+40.6` over 5g)** (`+76.4` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Birmingham**: `LDWLW` (`7/15` pts, **`7 GF / 7 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *W 1-0 @ Portsmouth (13 Dec) | L 0-2 vs West Ham (19 Dec) | W 2-0 @ Blackburn (27 Dec)*.
  * **Cardiff**: `WDWWL` (`10/15` pts, **`12 GF / 6 GA`**, `O2.5` in `3/5`, `BTTS` in `4/5`) — *W 4-1 vs Southampton (13 Dec) | W 4-1 @ Bristol City (19 Dec) | L 0-1 vs Millwall (27 Dec)*.
* **Model Profile**: Threat `◄ 60% – 40% ►` | `λH 1.70 – λA 1.15` (`2.85g`) | `1X2: 48.7% / 26.3% / 25.0%` (`1.92 / 4.34 / 3.66`) | `O2.5: 53.5%` | `BTTS: 56.4%` | `DC 1X: 74.9% (@1.33)` / `X2: 51.4% (@1.99)` | Top 5: `1-1` (12.4%), `1-0` (9.6%), `2-1` (9.3%), `2-0` (8.1%), `0-1` (6.5%).
* **Oracle vNext.5 3-Head Read**: Direction `H 49 [███████|▒▒▒▒|▓▓▓▓] A 25 (X 26)` (Winner Confidence: **🟡 48 · Slight Lean**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.99`, `±0.89`, Range `2-4g`) | Goal Matrix: `0g:6.0%` `1g:16.8%` `2g:23.7%` `3g:22.3%` `4g:15.7%` `5+g:15.5%` | Top-3 Consensus: `1-1 (12.5%) | 1-0 (10.0%) | 2-1 (9.5%)` (Agreement `99/100`).
* **Full Institutional Read**: Balanced tactical profile (`60%–40%` threat, `2.85g` expected). Coherent projection lands on **`2-1`** (`1X 74.9%`, `X2 51.4%`).

---

### 12. Southampton vs West Ham (`29 Dec 2026, 21:15 UTC`) — *Routine Match*
* **Elo & Momentum**: **Southampton `1591.8` (`-41.6` over 5g)** vs **West Ham `1573.5` (`+5.7` over 5g)** (`+18.3` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Southampton**: `LDLWL` (`4/15` pts, **`7 GF / 13 GA`**, `O2.5` in `4/5`, `BTTS` in `5/5`) — *L 1-4 @ Cardiff (13 Dec) | W 3-2 vs Blackburn (20 Dec) | L 1-2 @ Charlton (27 Dec)*.
  * **West Ham**: `DLWWD` (`8/15` pts, **`6 GF / 4 GA`**, `O2.5` in `0/5`, `BTTS` in `2/5`) — *W 2-0 vs Bristol City (13 Dec) | W 2-0 @ Birmingham (19 Dec) | D 1-1 vs Norwich (27 Dec)*.
* **Model Profile**: Threat `◄ 50% – 50% ►` | `λH 1.82 – λA 1.84` (`3.66g`) | `1X2: 37.5% / 24.2% / 38.3%` (`2.62 / 3.82 / 2.61`) | `O2.5: 66.3%` | `BTTS: 71.0%` | `DC 1X: 61.6% (@1.55)` / `X2: 62.7% (@1.55)` | Top 5: `1-1` (9.6%), `2-2` (8.1%), `1-2` (7.7%), `2-1` (7.6%), `1-3` (4.7%).
* **Oracle vNext.5 3-Head Read**: Direction `H 37 [██████|▒▒▒▒|▓▓▓▓▓] A 38 (X 24)` (Winner Confidence: **🔴 2 · Coin-Flip**) | Pure Goal Outlook: **Likely `4g`** (🟡 60% (3/5) | Target `3.24`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:3.3%` `1g:11.3%` `2g:19.2%` `3g:21.8%` `4g:18.6%` `5+g:25.7%` | Top-3 Consensus: `1-1 (11.1%) | 1-2 (9.0%) | 2-1 (8.8%)` (Agreement `90/100`).
* **Full Institutional Read**: High-tempo profile (`3.66g`, `O2.5 66.3%`, `BTTS 71.0%`). Coherent projection lands on **`2-2`** (`1X 61.6%`, `X2 62.7%`).

---

## Director's Final Matchday Takeaways
1. **Fastest Tempo / Fireworks Watch**: **Southampton vs West Ham** (`3.66g`, `O2.5 66.3%`, Score **`2-2`**).
2. **Tightest / Lowest-Scoring Grind**: **West Brom vs Preston** (`2.24g`, `Under 2.5 61.1%`, Score **`2-0`**).
3. **Top BTTS Yes Read**: **Southampton vs West Ham** (`BTTS 71.0%`, Score **`2-2`**).
