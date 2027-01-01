# ⚽ Italy Serie A — Upcoming Matchday Briefing (02 Jan 2027 – 03 Jan 2027)
**Sources**: [`soccer_upcoming.csv`](file:///D:/Project/Desk/sports/soccer/data/soccer_upcoming.csv) + [`serie_a_clean.csv`](file:///D:/Project/Desk/sports/soccer/leagues/italy/serie_a/data/serie_a_clean.csv) (`4,308` pure matches through `23 Dec 2026`)  
**Engine**: ⭐ Oracle vNext.4 — Forward-Coherent DIBP-MLE (`scale_h=0.974`, `scale_a=1.019`, `ρ=+0.093`, `δ_diag=+0.077`) + Marginal-Consistent L2 Bayes Decoding + **Live Elo & 5-Match Momentum Layer**  
**Capital Status**: `CAPITAL PROTECTED (0 Active Streams — Failed 3/3 Val Folds @ EV>=5%)` (Holdout Brier vs Closing Bet365: `OU2.5 +26.7 bps`, `BTTS +3.1 bps`) | **Fixtures**: `10`

---

## Executive Matchday Matrix (Elo + Momentum + Oracle Engine)

| Kickoff (UTC) | Match | Live Elo (`H vs A`) | 5g Elo Δ (`H / A`) | Last-5 Form (`H / A`) | Attack Threat | Tempo / O2.5 | BTTS Yes | Oracle Score & Read |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `02 Jan 2027 12:30` | **Cagliari vs Genoa** | `1497 vs 1506` | `-30.6 / -15.0` ⚠️ | `LLLDL / WLDLL` | `◄ 50% – 50% ►` | `2.20g` (`36.5%`) | `44.8%` | **`0-0`** / **Tight Grind — Under Lean (`0-0`)** |
| `02 Jan 2027 15:00` | **Fiorentina vs Lazio** | `1516 vs 1719` | `-40.2 / +39.4` 🔥 | `LLWLL / WDWWW` | `◄ 40% – 60% ►` | `3.13g` (`59.6%`) | `61.3%` | **`1-2`** / **Hot Road Dog (`1-2`)** |
| `02 Jan 2027 15:00` | **Torino vs Venezia** | `1544 vs 1423` | `+4.8 / +1.3` ⚖️ | `LLDDW / LDWDL` | `◄ 55% – 45% ►` | `2.54g` (`45.5%`) | `51.8%` | **`1-1`** / **Coin-Flip — BTTS Watch (`1-1`)** |
| `02 Jan 2027 18:00` | **AS Roma vs Frosinone** | `1715 vs 1483` | `-30.1 / +17.1` ⚠️ | `WWLLL / LWDWL` | `◄ 66% – 34% ►` | `4.25g` (`78.8%`) | `73.1%` | **`3-1`** / **🚨 Cold Fav Trap (`3-1`)** |
| `02 Jan 2027 20:45` | **Monza vs AC Milan** | `1436 vs 1729` | `+64.0 / +11.5` 🔥 | `WLWWW / WWWDD` | `◄ 35% – 65% ►` | `2.83g` (`52.6%`) | `53.8%` | **`1-2`** / **Home Momentum Surge (`1-2`)** |
| `03 Jan 2027 12:30` | **Inter vs Sassuolo** | `1816 vs 1487` | `-21.9 / +14.3` ⚠️ | `WDDWL / DLLWW` | `◄ 78% – 22% ►` | `3.79g` (`71.3%`) | `57.2%` | **`3-1`** / **Heavy Home Edge (`3-1`)** |
| `03 Jan 2027 15:00` | **Udinese vs Atalanta** | `1490 vs 1656` | `-4.5 / +19.1` ⚖️ | `LWLLW / DWDWD` | `◄ 42% – 58% ►` | `3.03g` (`57.5%`) | `60.5%` | **`1-2`** / **Directional Edge (`1-2`)** |
| `03 Jan 2027 15:00` | **Como vs Lecce** | `1715 vs 1438` | `+5.6 / -8.9` ⚖️ | `WWLWD / LLWLL` | `◄ 78% – 22% ►` | `3.29g` (`62.1%`) | `49.9%` | **`3-0`** / **Heavy Home Edge (`3-0`)** |
| `03 Jan 2027 18:00` | **Parma vs Napoli** | `1468 vs 1676` | `-24.8 / -15.9` ⚠️ | `LLLWL / WDLDD` | `◄ 25% – 75% ►` | `3.04g` (`57.0%`) | `50.0%` | **`0-3`** / **Strong Away Edge (`0-3`)** |
| `03 Jan 2027 20:45` | **Bologna vs Juventus** | `1619 vs 1706` | `+22.0 / -2.2` ⚖️ | `WDWLW / LWWLW` | `◄ 37% – 63% ►` | `2.46g` (`43.1%`) | `47.9%` | **`0-1`** / **Tight Grind — Under Lean (`0-1`)** |

---

## Match-by-Match Institutional Deep Read

### 1. Cagliari vs Genoa (`02 Jan 2027, 12:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **Cagliari `1496.5` (`-30.6` over 5g)** vs **Genoa `1505.9` (`-15.0` over 5g)** (`-9.4` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Cagliari**: `LLLDL` (`1/15` pts, **`1 GF / 7 GA`**, `O2.5` in `1/5`, `BTTS` in `1/5`) — *L 1-3 @ Fiorentina (08 Dec) | D 0-0 vs Venezia (13 Dec) | L 0-1 @ Torino (21 Dec)*.
  * **Genoa**: `WLDLL` (`4/15` pts, **`4 GF / 11 GA`**, `O2.5` in `3/5`, `BTTS` in `1/5`) — *D 2-2 vs Torino (06 Dec) | L 0-3 @ Atalanta (15 Dec) | L 0-2 vs Udinese (21 Dec)*.
* **Model Profile**: Threat `◄ 50% – 50% ►` | `λH 1.10 – λA 1.10` (`2.20g`) | `1X2: 33.8% / 32.3% / 33.8%` (`2.7 / 2.9 / 2.9`) | `O2.5: 36.5%` | `BTTS: 44.8%` | `DC 1X: 66.1% (@1.4)` / `X2: 66.1% (@1.45)` | Top 5: `1-1` (14.7%), `1-0` (12.4%), `0-1` (12.4%), `0-0` (11.9%), `2-1` (6.8%).
* **Oracle vNext.5 3-Head Read**: Direction `H 34 [█████|▒▒▒▒▒|▓▓▓▓▓] A 34 (X 32)` (Winner Confidence: **🔴 0 · Coin-Flip**) | Pure Goal Outlook: **Likely `2g`** (🟢 100% (5/5) | Target `2.07`, `±0.82`, Range `1-3g`) | Goal Matrix: `0g:11.6%` `1g:25.0%` `2g:26.9%` `3g:19.3%` `4g:10.4%` `5+g:6.8%` | Top-3 Consensus: `1-1 (15.0%) | 0-1 (12.5%) | 1-0 (12.5%)` (Agreement `99/100`).
* **Full Institutional Read**: Low-tempo grind (`2.20g`, `Under 2.5 63.5%`). Coherent projection lands on **`0-0`** (`1X 66.1%`, `X2 66.1%`).

---

### 2. Fiorentina vs Lazio (`02 Jan 2027, 15:00 UTC`) — *Goal-Fest Alert*
* **Elo & Momentum**: **Fiorentina `1515.7` (`-40.2` over 5g)** vs **Lazio `1718.8` (`+39.4` over 5g)** (`-203.2` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Fiorentina**: `LLWLL` (`3/15` pts, **`4 GF / 9 GA`**, `O2.5` in `3/5`, `BTTS` in `2/5`) — *W 3-1 vs Cagliari (08 Dec) | L 0-1 @ Parma (14 Dec) | L 1-3 vs Bologna (20 Dec)*.
  * **Lazio**: `WDWWW` (`13/15` pts, **`14 GF / 7 GA`**, `O2.5` in `5/5`, `BTTS` in `5/5`) — *W 2-1 vs AS Roma (13 Dec) | W 6-2 @ Frosinone (19 Dec) | W 2-1 @ Inter (23 Dec)*.
* **Model Profile**: Threat `◄ 40% – 60% ►` | `λH 1.24 – λA 1.89` (`3.13g`) | `1X2: 23.9% / 26.7% / 49.4%` (`3.6 / 3.9 / 1.91`) | `O2.5: 59.6%` | `BTTS: 61.3%` | `DC 1X: 51.0% (@1.87)` / `X2: 75.7% (@1.29)` | Top 5: `1-1` (12.1%), `1-2` (8.9%), `0-1` (8.5%), `2-2` (7.8%), `0-2` (7.2%).
* **Oracle vNext.5 3-Head Read**: Direction `H 24 [████|▒▒▒▒|▓▓▓▓▓▓▓] A 49 (X 27)` (Winner Confidence: **🟡 48 · Slight Lean**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.99`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:4.6%` `1g:14.1%` `2g:21.7%` `3g:22.4%` `4g:17.3%` `5+g:20.0%` | Top-3 Consensus: `1-1 (11.9%) | 1-2 (9.5%) | 0-1 (8.3%)` (Agreement `99/100`).
* **Full Institutional Read**: **Major Elo chasm (`203` pts to Lazio)**. **Hot away momentum for Lazio** (`+39.4` vs `-40.2` Elo). Coherent projection lands on **`1-2`** (`1X 51.0%`, `X2 75.7%`).

---

### 3. Torino vs Venezia (`02 Jan 2027, 15:00 UTC`) — *Line Move (Draw Risk)*
* **Elo & Momentum**: **Torino `1543.8` (`+4.8` over 5g)** vs **Venezia `1422.9` (`+1.3` over 5g)** (`+120.9` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Torino**: `LLDDW` (`5/15` pts, **`7 GF / 8 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *D 2-2 @ Genoa (06 Dec) | D 3-3 @ Inter (14 Dec) | W 1-0 vs Cagliari (21 Dec)*.
  * **Venezia**: `LDWDL` (`5/15` pts, **`3 GF / 7 GA`**, `O2.5` in `3/5`, `BTTS` in `2/5`) — *W 2-1 vs Sassuolo (08 Dec) | D 0-0 @ Cagliari (13 Dec) | L 1-2 vs Monza (21 Dec)*.
* **Model Profile**: Threat `◄ 55% – 45% ►` | `λH 1.39 – λA 1.15` (`2.54g`) | `1X2: 40.2% / 30.0% / 29.8%` (`2.25 / 3.25 / 3.3`) | `O2.5: 45.5%` | `BTTS: 51.8%` | `DC 1X: 70.1% (@1.33)` / `X2: 60.0% (@1.64)` | Top 5: `1-1` (14.2%), `1-0` (11.2%), `0-1` (9.4%), `0-0` (8.3%), `2-1` (8.1%).
* **Oracle vNext.5 3-Head Read**: Direction `H 40 [██████|▒▒▒▒▒|▓▓▓▓] A 30 (X 30)` (Winner Confidence: **🔴 22 · Coin-Flip**) | Pure Goal Outlook: **Likely `2g`** (🟢 80% (4/5) | Target `2.40`, `±0.86`, Range `1-3g`) | Goal Matrix: `0g:8.2%` `1g:20.6%` `2g:25.7%` `3g:21.4%` `4g:13.3%` `5+g:10.8%` | Top-3 Consensus: `1-1 (14.3%) | 1-0 (11.1%) | 0-1 (9.4%)` (Agreement `99/100`).
* **Full Institutional Read**: Balanced tactical profile (`55%–45%` threat, `2.54g` expected). Coherent projection lands on **`1-1`** (`1X 70.1%`, `X2 60.0%`).

---

### 4. AS Roma vs Frosinone (`02 Jan 2027, 18:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **AS Roma `1715.3` (`-30.1` over 5g)** vs **Frosinone `1483.4` (`+17.1` over 5g)** (`+231.9` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **AS Roma**: `WWLLL` (`6/15` pts, **`10 GF / 7 GA`**, `O2.5` in `4/5`, `BTTS` in `2/5`) — *L 0-1 @ Bologna (05 Dec) | L 1-2 @ Lazio (13 Dec) | L 0-3 vs Juventus (20 Dec)*.
  * **Frosinone**: `LWDWL` (`7/15` pts, **`13 GF / 17 GA`**, `O2.5` in `5/5`, `BTTS` in `4/5`) — *D 4-4 vs Inter (06 Dec) | W 3-2 @ Udinese (12 Dec) | L 2-6 vs Lazio (19 Dec)*.
* **Model Profile**: Threat `◄ 66% – 34% ►` | `λH 2.82 – λA 1.43` (`4.25g`) | `1X2: 61.7% / 21.9% / 16.4%` (`1.45 / 5.0 / 6.0`) | `O2.5: 78.8%` | `BTTS: 73.1%` | `DC 1X: 83.1% (@1.13)` / `X2: 39.0% (@2.73)` | Top 5: `2-2` (8.3%), `2-1` (7.5%), `1-1` (7.5%), `3-1` (7.1%), `2-0` (5.2%).
* **Oracle vNext.5 3-Head Read**: Direction `H 61 [█████████|▒▒▒|▓▓▓] A 17 (X 22)` (Winner Confidence: **🔥 85 · Strong Fav**) | Pure Goal Outlook: **Likely `4g`** (🟢 100% (5/5) | Target `4.09`, `±0.88`, Range `3-5g`) | Goal Matrix: `0g:1.5%` `1g:6.4%` `2g:13.3%` `3g:18.6%` `4g:19.5%` `5+g:40.8%` | Top-3 Consensus: `2-1 (8.2%) | 2-2 (8.1%) | 1-1 (7.2%)` (Agreement `98/100`).
* **Full Institutional Read**: **Major Elo chasm (`232` pts to AS Roma)**. **Cold Favorite Trap warning**: AS Roma are priced as favorites (`1.45`), but arrive on a `-30.1` Elo slide (`WWLLL`). High-tempo profile (`4.25g`, `O2.5 78.8%`, `BTTS 73.1%`). Coherent projection lands on **`3-1`** (`1X 83.1%`, `X2 39.0%`).

---

### 5. Monza vs AC Milan (`02 Jan 2027, 20:45 UTC`) — *Routine Match*
* **Elo & Momentum**: **Monza `1436.3` (`+64.0` over 5g)** vs **AC Milan `1729.0` (`+11.5` over 5g)** (`-292.6` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Monza**: `WLWWW` (`12/15` pts, **`9 GF / 6 GA`**, `O2.5` in `4/5`, `BTTS` in `2/5`) — *W 2-0 vs Como (06 Dec) | W 2-1 @ Juventus (15 Dec) | W 2-1 @ Venezia (21 Dec)*.
  * **AC Milan**: `WWWDD` (`11/15` pts, **`9 GF / 3 GA`**, `O2.5` in `1/5`, `BTTS` in `3/5`) — *W 1-0 vs Parma (07 Dec) | D 1-1 @ Napoli (14 Dec) | D 1-1 vs Como (20 Dec)*.
* **Model Profile**: Threat `◄ 35% – 65% ►` | `λH 0.98 – λA 1.85` (`2.83g`) | `1X2: 19.1% / 26.7% / 54.2%` (`4.75 / 3.7 / 1.75`) | `O2.5: 52.6%` | `BTTS: 53.8%` | `DC 1X: 46.2% (@2.08)` / `X2: 80.6% (@1.19)` | Top 5: `1-1` (12.6%), `0-1` (11.0%), `0-2` (9.3%), `1-2` (9.1%), `0-0` (6.4%).
* **Oracle vNext.5 3-Head Read**: Direction `H 19 [███|▒▒▒▒|▓▓▓▓▓▓▓▓] A 54 (X 27)` (Winner Confidence: **🟢 59 · Clear Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.73`, `±0.89`, Range `2-4g`) | Goal Matrix: `0g:6.2%` `1g:17.2%` `2g:24.0%` `3g:22.2%` `4g:15.5%` `5+g:15.0%` | Top-3 Consensus: `1-1 (12.7%) | 0-1 (10.9%) | 1-2 (9.7%)` (Agreement `99/100`).
* **Full Institutional Read**: **Major Elo chasm (`293` pts to AC Milan)**. Coherent projection lands on **`1-2`** (`1X 46.2%`, `X2 80.6%`).

---

### 6. Inter vs Sassuolo (`03 Jan 2027, 12:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **Inter `1815.8` (`-21.9` over 5g)** vs **Sassuolo `1487.0` (`+14.3` over 5g)** (`+328.7` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Inter**: `WDDWL` (`8/15` pts, **`17 GF / 10 GA`**, `O2.5` in `5/5`, `BTTS` in `4/5`) — *D 3-3 vs Torino (14 Dec) | W 5-1 @ Lecce (19 Dec) | L 1-2 vs Lazio (23 Dec)*.
  * **Sassuolo**: `DLLWW` (`7/15` pts, **`7 GF / 5 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *L 1-2 @ Venezia (08 Dec) | W 1-0 @ Lecce (13 Dec) | W 4-1 vs Parma (20 Dec)*.
* **Model Profile**: Threat `◄ 78% – 22% ►` | `λH 2.94 – λA 0.85` (`3.79g`) | `1X2: 73.9% / 18.4% / 7.7%` (`1.22 / 7.0 / 11.0`) | `O2.5: 71.3%` | `BTTS: 57.2%` | `DC 1X: 91.7% (@1.05)` / `X2: 27.0% (@4.28)` | Top 5: `2-0` (9.0%), `3-0` (8.9%), `1-1` (8.2%), `2-1` (7.7%), `3-1` (7.5%).
* **Oracle vNext.5 3-Head Read**: Direction `H 73 [███████████|▒▒▒|▓] A  8 (X 19)` (Winner Confidence: **🔥 100 · Strong Fav**) | Pure Goal Outlook: **Likely `4g`** (🟢 80% (4/5) | Target `3.57`, `±0.91`, Range `3-5g`) | Goal Matrix: `0g:2.5%` `1g:9.2%` `2g:17.0%` `3g:20.9%` `4g:19.3%` `5+g:31.1%` | Top-3 Consensus: `3-0 (9.6%) | 2-1 (8.5%) | 1-1 (8.2%)` (Agreement `98/100`).
* **Full Institutional Read**: **Major Elo chasm (`329` pts to Inter)**. **Cold Favorite Trap warning**: Inter are priced as favorites (`1.22`), but arrive on a `-21.9` Elo slide (`WDDWL`). High-tempo profile (`3.79g`, `O2.5 71.3%`, `BTTS 57.2%`). Coherent projection lands on **`3-1`** (`1X 91.7%`, `X2 27.0%`).

---

### 7. Udinese vs Atalanta (`03 Jan 2027, 15:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Udinese `1490.5` (`-4.5` over 5g)** vs **Atalanta `1656.0` (`+19.1` over 5g)** (`-165.5` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Udinese**: `LWLLW` (`6/15` pts, **`6 GF / 9 GA`**, `O2.5` in `3/5`, `BTTS` in `2/5`) — *L 0-4 @ Juventus (07 Dec) | L 2-3 vs Frosinone (12 Dec) | W 2-0 @ Genoa (21 Dec)*.
  * **Atalanta**: `DWDWD` (`9/15` pts, **`13 GF / 9 GA`**, `O2.5` in `5/5`, `BTTS` in `4/5`) — *D 2-2 @ Lazio (07 Dec) | W 3-0 vs Genoa (15 Dec) | D 2-2 vs Napoli (21 Dec)*.
* **Model Profile**: Threat `◄ 42% – 58% ►` | `λH 1.27 – λA 1.76` (`3.03g`) | `1X2: 26.5% / 27.5% / 46.1%` (`3.4 / 3.6 / 2.1`) | `O2.5: 57.5%` | `BTTS: 60.5%` | `DC 1X: 54.4% (@1.75)` / `X2: 73.1% (@1.33)` | Top 5: `1-1` (12.6%), `0-1` (8.8%), `1-2` (8.8%), `2-2` (7.7%), `0-2` (6.9%).
* **Oracle vNext.5 3-Head Read**: Direction `H 27 [████|▒▒▒▒|▓▓▓▓▓▓▓] A 46 (X 28)` (Winner Confidence: **🟡 39 · Slight Lean**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.94`, `±0.90`, Range `2-4g`) | Goal Matrix: `0g:5.0%` `1g:15.0%` `2g:22.5%` `3g:22.4%` `4g:16.8%` `5+g:18.3%` | Top-3 Consensus: `1-1 (12.4%) | 1-2 (9.3%) | 0-1 (8.5%)` (Agreement `99/100`).
* **Full Institutional Read**: **Major Elo chasm (`166` pts to Atalanta)**. Coherent projection lands on **`1-2`** (`1X 54.4%`, `X2 73.1%`).

---

### 8. Como vs Lecce (`03 Jan 2027, 15:00 UTC`) — *Goal-Fest Alert*
* **Elo & Momentum**: **Como `1715.3` (`+5.6` over 5g)** vs **Lecce `1437.6` (`-8.9` over 5g)** (`+277.7` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Como**: `WWLWD` (`10/15` pts, **`8 GF / 4 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *L 0-2 @ Monza (06 Dec) | W 2-1 vs Bologna (13 Dec) | D 1-1 @ AC Milan (20 Dec)*.
  * **Lecce**: `LLWLL` (`3/15` pts, **`3 GF / 11 GA`**, `O2.5` in `3/5`, `BTTS` in `2/5`) — *W 1-0 @ Napoli (06 Dec) | L 0-1 vs Sassuolo (13 Dec) | L 1-5 vs Inter (19 Dec)*.
* **Model Profile**: Threat `◄ 78% – 22% ►` | `λH 2.58 – λA 0.71` (`3.29g`) | `1X2: 72.2% / 19.8% / 8.0%` (`1.25 / 6.0 / 11.0`) | `O2.5: 62.1%` | `BTTS: 49.9%` | `DC 1X: 91.4% (@1.05)` / `X2: 28.8% (@3.88)` | Top 5: `2-0` (11.5%), `3-0` (9.9%), `1-0` (9.5%), `1-1` (9.4%), `2-1` (8.1%).
* **Oracle vNext.5 3-Head Read**: Direction `H 71 [███████████|▒▒▒|▓] A  9 (X 20)` (Winner Confidence: **🔥 100 · Strong Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `3.10`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:4.1%` `1g:13.0%` `2g:20.8%` `3g:22.3%` `4g:17.8%` `5+g:22.0%` | Top-3 Consensus: `3-0 (10.7%) | 2-0 (10.3%) | 1-0 (9.8%)` (Agreement `98/100`).
* **Full Institutional Read**: **Major Elo chasm (`278` pts to Como)**. High-tempo profile (`3.29g`, `O2.5 62.1%`, `BTTS 49.9%`). Coherent projection lands on **`3-0`** (`1X 91.4%`, `X2 28.8%`).

---

### 9. Parma vs Napoli (`03 Jan 2027, 18:00 UTC`) — *Heavy Favorite*
* **Elo & Momentum**: **Parma `1468.0` (`-24.8` over 5g)** vs **Napoli `1676.0` (`-15.9` over 5g)** (`-208.0` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Parma**: `LLLWL` (`3/15` pts, **`3 GF / 13 GA`**, `O2.5` in `3/5`, `BTTS` in `2/5`) — *L 0-1 @ AC Milan (07 Dec) | W 1-0 vs Fiorentina (14 Dec) | L 1-4 @ Sassuolo (20 Dec)*.
  * **Napoli**: `WDLDD` (`6/15` pts, **`4 GF / 4 GA`**, `O2.5` in `1/5`, `BTTS` in `2/5`) — *L 0-1 vs Lecce (06 Dec) | D 1-1 vs AC Milan (14 Dec) | D 2-2 @ Atalanta (21 Dec)*.
* **Model Profile**: Threat `◄ 25% – 75% ►` | `λH 0.76 – λA 2.28` (`3.04g`) | `1X2: 10.7% / 22.4% / 66.9%` (`8.0 / 4.75 / 1.4`) | `O2.5: 57.0%` | `BTTS: 50.0%` | `DC 1X: 33.9% (@2.98)` / `X2: 88.7% (@1.08)` | Top 5: `0-2` (11.5%), `0-1` (10.8%), `1-1` (10.6%), `1-2` (8.7%), `0-3` (8.7%).
* **Oracle vNext.5 3-Head Read**: Direction `H 11 [██|▒▒▒|▓▓▓▓▓▓▓▓▓▓] A 66 (X 23)` (Winner Confidence: **🔥 94 · Strong Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.91`, `±0.90`, Range `2-4g`) | Goal Matrix: `0g:5.1%` `1g:15.2%` `2g:22.6%` `3g:22.4%` `4g:16.6%` `5+g:18.0%` | Top-3 Consensus: `0-1 (11.0%) | 1-1 (10.9%) | 0-2 (10.5%)` (Agreement `98/100`).
* **Full Institutional Read**: **Major Elo chasm (`208` pts to Napoli)**. Coherent projection lands on **`0-3`** (`1X 33.9%`, `X2 88.7%`).

---

### 10. Bologna vs Juventus (`03 Jan 2027, 20:45 UTC`) — *Routine Match*
* **Elo & Momentum**: **Bologna `1619.3` (`+22.0` over 5g)** vs **Juventus `1706.2` (`-2.2` over 5g)** (`-86.9` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Bologna**: `WDWLW` (`10/15` pts, **`7 GF / 4 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *W 1-0 vs AS Roma (05 Dec) | L 1-2 @ Como (13 Dec) | W 3-1 @ Fiorentina (20 Dec)*.
  * **Juventus**: `LWWLW` (`9/15` pts, **`10 GF / 6 GA`**, `O2.5` in `5/5`, `BTTS` in `2/5`) — *W 4-0 vs Udinese (07 Dec) | L 1-2 vs Monza (15 Dec) | W 3-0 @ AS Roma (20 Dec)*.
* **Model Profile**: Threat `◄ 37% – 63% ►` | `λH 0.92 – λA 1.54` (`2.46g`) | `1X2: 21.8% / 29.3% / 48.8%` (`4.1 / 3.4 / 1.95`) | `O2.5: 43.1%` | `BTTS: 47.9%` | `DC 1X: 51.6% (@1.86)` / `X2: 77.8% (@1.24)` | Top 5: `1-1` (13.8%), `0-1` (13.2%), `0-2` (9.3%), `0-0` (9.3%), `1-2` (8.6%).
* **Oracle vNext.5 3-Head Read**: Direction `H 22 [███|▒▒▒▒|▓▓▓▓▓▓▓▓] A 48 (X 29)` (Winner Confidence: **🟡 41 · Slight Lean**) | Pure Goal Outlook: **Likely `2g`** (🟢 100% (5/5) | Target `2.26`, `±0.86`, Range `1-3g`) | Goal Matrix: `0g:9.0%` `1g:21.7%` `2g:26.1%` `3g:20.9%` `4g:12.6%` `5+g:9.7%` | Top-3 Consensus: `1-1 (14.0%) | 0-1 (13.3%) | 0-0 (9.1%)` (Agreement `99/100`).
* **Full Institutional Read**: Low-tempo grind (`2.46g`, `Under 2.5 56.9%`). Coherent projection lands on **`0-1`** (`1X 51.6%`, `X2 77.8%`).

---

## Director's Final Matchday Takeaways
1. **Fastest Tempo / Fireworks Watch**: **AS Roma vs Frosinone** (`4.25g`, `O2.5 78.8%`, Score **`3-1`**).
2. **Tightest / Lowest-Scoring Grind**: **Cagliari vs Genoa** (`2.20g`, `Under 2.5 63.5%`, Score **`0-0`**).
3. **Top BTTS Yes Read**: **AS Roma vs Frosinone** (`BTTS 73.1%`, Score **`3-1`**).
