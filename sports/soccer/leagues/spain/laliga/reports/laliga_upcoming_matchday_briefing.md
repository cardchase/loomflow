# ⚽ Spain LaLiga — Upcoming Matchday Briefing (02 Jan 2027 – 03 Jan 2027)
**Sources**: [`soccer_upcoming.csv`](file:///D:/Project/Desk/sports/soccer/data/soccer_upcoming.csv) + [`laliga_clean.csv`](file:///D:/Project/Desk/sports/soccer/leagues/spain/laliga/data/laliga_clean.csv) (`3,651` pure matches through `22 Dec 2026`)  
**Engine**: ⭐ Oracle vNext.4 — Forward-Coherent DIBP-MLE (`scale_h=1.005`, `scale_a=1.049`, `ρ=+0.005`, `δ_diag=+0.021`) + Marginal-Consistent L2 Bayes Decoding + **Live Elo & 5-Match Momentum Layer**  
**Capital Status**: `CAPITAL PROTECTED (0 Active Streams — Failed 3/3 Val Folds @ EV>=5%)` (Holdout Brier vs Closing Bet365: `OU2.5 +15.6 bps`, `BTTS +4.7 bps`) | **Fixtures**: `9`

---

## Executive Matchday Matrix (Elo + Momentum + Oracle Engine)

| Kickoff (UTC) | Match | Live Elo (`H vs A`) | 5g Elo Δ (`H / A`) | Last-5 Form (`H / A`) | Attack Threat | Tempo / O2.5 | BTTS Yes | Oracle Score & Read |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `02 Jan 2027 14:00` | **Rayo Vallecano vs Atletico Madrid** | `1507 vs 1706` | `-1.1 / -0.8` ⚖️ | `WWLLW / WWLDW` | `◄ 33% – 67% ►` | `2.99g` (`55.6%`) | `55.7%` | **`1-2`** / **Strong Away Edge (`1-2`)** |
| `02 Jan 2027 16:15` | **Levante vs Valencia** | `1446 vs 1514` | `-29.8 / +15.3` ⚠️ | `DLLDL / WDWDL` | `◄ 50% – 50% ►` | `2.68g` (`48.3%`) | `55.6%` | **`1-1`** / **Coin-Flip — BTTS Watch (`1-1`)** |
| `02 Jan 2027 18:30` | **Real Sociedad vs Osasuna** | `1519 vs 1467` | `-7.4 / +5.3` ⚖️ | `WLLWL / WDWLL` | `◄ 66% – 34% ►` | `3.11g` (`59.3%`) | `58.4%` | **`2-1`** / **Directional Edge (`2-1`)** |
| `02 Jan 2027 21:00` | **Espanyol vs Barcelona** | `1491 vs 1840` | `+27.9 / +15.3` 🔥 | `WDDDW / WWWWW` | `◄ 19% – 81% ►` | `4.20g` (`75.1%`) | `54.6%` | **`1-3`** / **Strong Away Edge (`1-3`)** |
| `03 Jan 2027 14:00` | **Villarreal vs Sevilla** | `1636 vs 1534` | `+26.3 / +35.1` 🔥 | `LWWWW / DWWDW` | `◄ 59% – 41% ►` | `3.16g` (`62.1%`) | `62.7%` | **`2-1`** / **Fireworks — O2.5 + BTTS (`2-1`)** |
| `03 Jan 2027 16:15` | **Real Madrid vs Getafe** | `1793 vs 1451` | `+1.0 / -18.0` ⚖️ | `WLWWW / LDLLW` | `◄ 88% – 12% ►` | `3.87g` (`69.9%`) | `37.9%` | **`3-0`** / **Heavy Home Edge (`3-0`)** |
| `03 Jan 2027 18:30` | **Racing Santander vs Athletic Club** | `1477 vs 1562` | `-0.8 / +15.4` ⚖️ | `WWLDL / LWLWW` | `◄ 36% – 64% ►` | `3.53g` (`66.4%`) | `65.6%` | **`1-2`** / **Strong Away Edge (`1-2`)** |
| `03 Jan 2027 18:30` | **Malaga vs Elche** | `1317 vs 1447` | `-25.5 / -19.7` ⚠️ | `LLLLL / DLLDL` | `◄ 50% – 50% ►` | `2.95g` (`55.3%`) | `60.7%` | **`2-2`** / **Coin-Flip — BTTS Watch (`2-2`)** |
| `03 Jan 2027 21:00` | **Celta Vigo vs Dep. A Coruna** | `1507 vs 1406` | `-21.4 / +3.5` ⚠️ | `LLLDL / DLLWL` | `◄ 61% – 39% ►` | `2.59g` (`46.0%`) | `51.6%` | **`1-1`** / **🚨 Cold Fav Trap (`1-1`)** |

---

## Match-by-Match Institutional Deep Read

### 1. Rayo Vallecano vs Atletico Madrid (`02 Jan 2027, 14:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Rayo Vallecano `1507.3` (`-1.1` over 5g)** vs **Atletico Madrid `1705.5` (`-0.8` over 5g)** (`-198.2` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Rayo Vallecano**: `WWLLW` (`9/15` pts, **`6 GF / 10 GA`**, `O2.5` in `3/5`, `BTTS` in `2/5`) — *L 0-5 vs Athletic Club (10 Dec) | L 0-2 @ Villarreal (13 Dec) | W 3-2 vs Malaga (21 Dec)*.
  * **Atletico Madrid**: `WWLDW` (`10/15` pts, **`15 GF / 10 GA`**, `O2.5` in `4/5`, `BTTS` in `3/5`) — *L 5-6 vs Real Betis (07 Dec) | D 2-2 vs Valencia (14 Dec) | W 2-0 @ Celta Vigo (21 Dec)*.
* **Model Profile**: Threat `◄ 33% – 67% ►` | `λH 0.99 – λA 2.00` (`2.99g`) | `1X2: 17.7% / 22.7% / 59.6%` (`5.0 / 4.0 / 1.67`) | `O2.5: 55.6%` | `BTTS: 55.7%` | `DC 1X: 42.8% (@2.22)` / `X2: 83.0% (@1.18)` | Top 5: `1-1` (10.7%), `0-1` (9.9%), `0-2` (9.9%), `1-2` (9.8%), `0-3` (6.6%).
* **Oracle vNext.5 3-Head Read**: Direction `H 17 [███|▒▒▒▒|▓▓▓▓▓▓▓▓] A 57 (X 26)` (Winner Confidence: **🟢 68 · Clear Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 80% (4/5) | Target `2.69`, `±0.90`, Range `2-4g`) | Goal Matrix: `0g:5.4%` `1g:15.8%` `2g:23.1%` `3g:22.4%` `4g:16.3%` `5+g:17.0%` | Top-3 Consensus: `1-1 (12.5%) | 0-1 (10.7%) | 1-2 (10.0%)` (Agreement `98/100`).
* **Full Institutional Read**: **Major Elo chasm (`198` pts to Atletico Madrid)**. Coherent projection lands on **`1-2`** (`1X 42.8%`, `X2 83.0%`).

---

### 2. Levante vs Valencia (`02 Jan 2027, 16:15 UTC`) — *Routine Match*
* **Elo & Momentum**: **Levante `1445.6` (`-29.8` over 5g)** vs **Valencia `1514.4` (`+15.3` over 5g)** (`-68.8` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Levante**: `DLLDL` (`2/15` pts, **`6 GF / 10 GA`**, `O2.5` in `3/5`, `BTTS` in `4/5`) — *L 1-2 @ Rayo Vallecano (06 Dec) | D 3-3 vs Alaves (13 Dec) | L 0-1 @ Getafe (21 Dec)*.
  * **Valencia**: `WDWDL` (`8/15` pts, **`7 GF / 5 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *W 3-0 @ Getafe (07 Dec) | D 2-2 @ Atletico Madrid (14 Dec) | L 0-2 vs Espanyol (20 Dec)*.
* **Model Profile**: Threat `◄ 50% – 50% ►` | `λH 1.33 – λA 1.35` (`2.68g`) | `1X2: 35.9% / 27.3% / 36.8%` (`2.6 / 3.3 / 2.7`) | `O2.5: 48.3%` | `BTTS: 55.6%` | `DC 1X: 64.6% (@1.45)` / `X2: 65.7% (@1.5)` | Top 5: `1-1` (13.0%), `0-1` (9.1%), `1-0` (9.0%), `1-2` (8.1%), `2-1` (8.0%).
* **Oracle vNext.5 3-Head Read**: Direction `H 34 [█████|▒▒▒▒▒|▓▓▓▓▓] A 35 (X 30)` (Winner Confidence: **🔴 2 · Coin-Flip**) | Pure Goal Outlook: **Likely `2g`** (🟢 80% (4/5) | Target `2.35`, `±0.88`, Range `1-3g`) | Goal Matrix: `0g:7.4%` `1g:19.2%` `2g:25.1%` `3g:21.8%` `4g:14.2%` `5+g:12.4%` | Top-3 Consensus: `1-1 (14.7%) | 0-1 (9.7%) | 1-0 (9.5%)` (Agreement `98/100`).
* **Full Institutional Read**: Balanced tactical profile (`50%–50%` threat, `2.68g` expected). Coherent projection lands on **`1-1`** (`1X 64.6%`, `X2 65.7%`).

---

### 3. Real Sociedad vs Osasuna (`02 Jan 2027, 18:30 UTC`) — *Goal-Fest Alert*
* **Elo & Momentum**: **Real Sociedad `1519.4` (`-7.4` over 5g)** vs **Osasuna `1466.6` (`+5.3` over 5g)** (`+52.8` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Real Sociedad**: `WLLWL` (`6/15` pts, **`6 GF / 10 GA`**, `O2.5` in `3/5`, `BTTS` in `2/5`) — *L 1-3 @ Villarreal (06 Dec) | W 2-0 vs Getafe (14 Dec) | L 0-3 @ Barcelona (20 Dec)*.
  * **Osasuna**: `WDWLL` (`7/15` pts, **`5 GF / 9 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *W 2-0 vs Elche (07 Dec) | L 0-5 @ Real Madrid (14 Dec) | L 1-3 vs Villarreal (20 Dec)*.
* **Model Profile**: Threat `◄ 66% – 34% ►` | `λH 2.05 – λA 1.06` (`3.11g`) | `1X2: 59.0% / 22.4% / 18.6%` (`1.6 / 4.33 / 5.0`) | `O2.5: 59.3%` | `BTTS: 58.4%` | `DC 1X: 82.1% (@1.17)` / `X2: 43.5% (@2.32)` | Top 5: `1-1` (10.4%), `2-1` (9.7%), `2-0` (9.2%), `1-0` (9.0%), `3-1` (6.7%).
* **Oracle vNext.5 3-Head Read**: Direction `H 57 [████████|▒▒▒▒|▓▓▓] A 18 (X 26)` (Winner Confidence: **🟢 67 · Clear Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `3.00`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:4.6%` `1g:14.2%` `2g:21.8%` `3g:22.4%` `4g:17.2%` `5+g:19.8%` | Top-3 Consensus: `1-1 (11.9%) | 2-1 (9.7%) | 1-0 (9.4%)` (Agreement `97/100`).
* **Full Institutional Read**: Balanced tactical profile (`66%–34%` threat, `3.11g` expected). Coherent projection lands on **`2-1`** (`1X 82.1%`, `X2 43.5%`).

---

### 4. Espanyol vs Barcelona (`02 Jan 2027, 21:00 UTC`) — *Heavy Favorite*
* **Elo & Momentum**: **Espanyol `1491.1` (`+27.9` over 5g)** vs **Barcelona `1840.3` (`+15.3` over 5g)** (`-349.2` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Espanyol**: `WDDDW` (`9/15` pts, **`6 GF / 3 GA`**, `O2.5` in `1/5`, `BTTS` in `2/5`) — *D 2-2 @ Alaves (05 Dec) | D 1-1 vs Celta Vigo (15 Dec) | W 2-0 @ Valencia (20 Dec)*.
  * **Barcelona**: `WWWWW` (`15/15` pts, **`21 GF / 4 GA`**, `O2.5` in `5/5`, `BTTS` in `3/5`) — *W 4-1 vs Celta Vigo (06 Dec) | W 6-0 @ Malaga (13 Dec) | W 3-0 vs Real Sociedad (20 Dec)*.
* **Model Profile**: Threat `◄ 19% – 81% ►` | `λH 0.79 – λA 3.41` (`4.20g`) | `1X2: 5.0% / 11.1% / 83.9%` (`12.0 / 9.0 / 1.17`) | `O2.5: 75.1%` | `BTTS: 54.6%` | `DC 1X: 19.5% (@5.14)` / `X2: 95.2% (@1.05)` | Top 5: `0-3` (9.8%), `0-2` (8.6%), `0-4` (8.3%), `1-3` (7.7%), `1-2` (6.8%).
* **Oracle vNext.5 3-Head Read**: Direction `H  5 [█|▒▒|▓▓▓▓▓▓▓▓▓▓▓▓] A 81 (X 15)` (Winner Confidence: **🔥 100 · Strong Fav**) | Pure Goal Outlook: **Likely `4g`** (🟢 80% (4/5) | Target `3.70`, `±0.90`, Range `3-5g`) | Goal Matrix: `0g:2.0%` `1g:7.7%` `2g:15.2%` `3g:19.9%` `4g:19.5%` `5+g:35.7%` | Top-3 Consensus: `0-3 (10.4%) | 0-2 (8.0%) | 1-2 (7.8%)` (Agreement `95/100`).
* **Full Institutional Read**: **Major Elo chasm (`349` pts to Barcelona)**. High-tempo profile (`4.20g`, `O2.5 75.1%`, `BTTS 54.6%`). Coherent projection lands on **`1-3`** (`1X 19.5%`, `X2 95.2%`).

---

### 5. Villarreal vs Sevilla (`03 Jan 2027, 14:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Villarreal `1636.0` (`+26.3` over 5g)** vs **Sevilla `1533.8` (`+35.1` over 5g)** (`+102.2` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Villarreal**: `LWWWW` (`12/15` pts, **`12 GF / 6 GA`**, `O2.5` in `4/5`, `BTTS` in `4/5`) — *W 3-1 vs Real Sociedad (06 Dec) | W 2-0 vs Rayo Vallecano (13 Dec) | W 3-1 @ Osasuna (20 Dec)*.
  * **Sevilla**: `DWWDW` (`11/15` pts, **`15 GF / 4 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *W 6-1 vs Malaga (08 Dec) | D 0-0 @ Elche (12 Dec) | W 4-0 vs Racing Santander (20 Dec)*.
* **Model Profile**: Threat `◄ 59% – 41% ►` | `λH 1.86 – λA 1.30` (`3.16g`) | `1X2: 49.6% / 24.1% / 26.3%` (`1.9 / 3.9 / 3.75`) | `O2.5: 62.1%` | `BTTS: 62.7%` | `DC 1X: 74.7% (@1.28)` / `X2: 52.5% (@1.91)` | Top 5: `1-1` (10.9%), `2-1` (9.3%), `1-0` (7.8%), `2-0` (7.2%), `2-2` (6.6%).
* **Oracle vNext.5 3-Head Read**: Direction `H 48 [███████|▒▒▒▒|▓▓▓▓] A 25 (X 27)` (Winner Confidence: **🟡 44 · Slight Lean**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.94`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:4.0%` `1g:13.0%` `2g:20.8%` `3g:22.2%` `4g:17.9%` `5+g:22.1%` | Top-3 Consensus: `1-1 (11.7%) | 2-1 (8.9%) | 2-2 (8.3%)` (Agreement `95/100`).
* **Full Institutional Read**: High-tempo profile (`3.16g`, `O2.5 62.1%`, `BTTS 62.7%`). Coherent projection lands on **`2-1`** (`1X 74.7%`, `X2 52.5%`).

---

### 6. Real Madrid vs Getafe (`03 Jan 2027, 16:15 UTC`) — *Heavy Favorite*
* **Elo & Momentum**: **Real Madrid `1792.6` (`+1.0` over 5g)** vs **Getafe `1450.9` (`-18.0` over 5g)** (`+341.7` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Real Madrid**: `WLWWW` (`12/15` pts, **`15 GF / 3 GA`**, `O2.5` in `5/5`, `BTTS` in `2/5`) — *W 4-0 @ Athletic Club (07 Dec) | W 5-0 vs Osasuna (14 Dec) | W 3-0 @ Dep. A Coruna (21 Dec)*.
  * **Getafe**: `LDLLW` (`4/15` pts, **`1 GF / 8 GA`**, `O2.5` in `2/5`, `BTTS` in `0/5`) — *L 0-3 vs Valencia (07 Dec) | L 0-2 @ Real Sociedad (14 Dec) | W 1-0 vs Levante (21 Dec)*.
* **Model Profile**: Threat `◄ 88% – 12% ►` | `λH 3.41 – λA 0.46` (`3.87g`) | `1X2: 88.8% / 8.8% / 2.3%` (`1.09 / 11.0 / 23.0`) | `O2.5: 69.9%` | `BTTS: 37.9%` | `DC 1X: 97.7% (@1.01)` / `X2: 14.8% (@8.0)` | Top 5: `3-0` (13.6%), `2-0` (12.0%), `4-0` (11.6%), `5-0` (7.9%), `1-0` (7.0%).
* **Oracle vNext.5 3-Head Read**: Direction `H 85 [█████████████|▒▒|] A  2 (X 13)` (Winner Confidence: **🔥 100 · Strong Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 80% (4/5) | Target `3.34`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:2.7%` `1g:9.8%` `2g:17.6%` `3g:21.2%` `4g:19.1%` `5+g:29.5%` | Top-3 Consensus: `3-0 (14.5%) | 2-0 (10.8%) | 4-0 (10.6%)` (Agreement `94/100`).
* **Full Institutional Read**: **Major Elo chasm (`342` pts to Real Madrid)**. High-tempo profile (`3.87g`, `O2.5 69.9%`, `BTTS 37.9%`). Coherent projection lands on **`3-0`** (`1X 97.7%`, `X2 14.8%`).

---

### 7. Racing Santander vs Athletic Club (`03 Jan 2027, 18:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **Racing Santander `1477.4` (`-0.8` over 5g)** vs **Athletic Club `1562.0` (`+15.4` over 5g)** (`-84.6` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Racing Santander**: `WWLDL` (`7/15` pts, **`7 GF / 9 GA`**, `O2.5` in `4/5`, `BTTS` in `4/5`) — *L 1-2 vs Dep. A Coruna (06 Dec) | D 1-1 @ Real Betis (13 Dec) | L 0-4 @ Sevilla (20 Dec)*.
  * **Athletic Club**: `LWLWW` (`9/15` pts, **`11 GF / 9 GA`**, `O2.5` in `4/5`, `BTTS` in `2/5`) — *L 0-4 vs Real Madrid (07 Dec) | W 5-0 @ Rayo Vallecano (10 Dec) | W 2-1 vs Real Betis (22 Dec)*.
* **Model Profile**: Threat `◄ 36% – 64% ►` | `λH 1.26 – λA 2.27` (`3.53g`) | `1X2: 19.9% / 21.2% / 58.9%` (`4.5 / 4.1 / 1.7`) | `O2.5: 66.4%` | `BTTS: 65.6%` | `DC 1X: 43.6% (@2.15)` / `X2: 80.8% (@1.2)` | Top 5: `1-2` (9.3%), `1-1` (9.1%), `0-2` (7.4%), `1-3` (7.1%), `0-1` (6.6%).
* **Oracle vNext.5 3-Head Read**: Direction `H 19 [███|▒▒▒▒|▓▓▓▓▓▓▓▓] A 56 (X 24)` (Winner Confidence: **🟢 70 · Clear Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `3.33`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:3.3%` `1g:11.2%` `2g:19.1%` `3g:21.8%` `4g:18.6%` `5+g:25.9%` | Top-3 Consensus: `1-1 (10.7%) | 1-2 (9.9%) | 2-2 (7.5%)` (Agreement `98/100`).
* **Full Institutional Read**: High-tempo profile (`3.53g`, `O2.5 66.4%`, `BTTS 65.6%`). Coherent projection lands on **`1-2`** (`1X 43.6%`, `X2 80.8%`).

---

### 8. Malaga vs Elche (`03 Jan 2027, 18:30 UTC`) — *Bookie Flip (News/Injury)*
* **Elo & Momentum**: **Malaga `1317.4` (`-25.5` over 5g)** vs **Elche `1446.7` (`-19.7` over 5g)** (`-129.4` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Malaga**: `LLLLL` (`0/15` pts, **`6 GF / 20 GA`**, `O2.5` in `4/5`, `BTTS` in `3/5`) — *L 1-6 @ Sevilla (08 Dec) | L 0-6 vs Barcelona (13 Dec) | L 2-3 @ Rayo Vallecano (21 Dec)*.
  * **Elche**: `DLLDL` (`2/15` pts, **`3 GF / 8 GA`**, `O2.5` in `1/5`, `BTTS` in `2/5`) — *L 0-2 @ Osasuna (07 Dec) | D 0-0 vs Sevilla (12 Dec) | L 0-2 @ Alaves (21 Dec)*.
* **Model Profile**: Threat `◄ 50% – 50% ►` | `λH 1.47 – λA 1.48` (`2.95g`) | `1X2: 36.8% / 26.0% / 37.2%` (`2.55 / 3.4 / 2.7`) | `O2.5: 55.3%` | `BTTS: 60.7%` | `DC 1X: 64.2% (@1.46)` / `X2: 64.7% (@1.5)` | Top 5: `1-1` (12.0%), `1-2` (8.3%), `2-1` (8.2%), `0-1` (7.6%), `1-0` (7.6%).
* **Oracle vNext.5 3-Head Read**: Direction `H 35 [█████|▒▒▒▒|▓▓▓▓▓▓] A 36 (X 29)` (Winner Confidence: **🔴 1 · Coin-Flip**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.86`, `±0.90`, Range `2-4g`) | Goal Matrix: `0g:5.5%` `1g:16.0%` `2g:23.2%` `3g:22.4%` `4g:16.2%` `5+g:16.8%` | Top-3 Consensus: `1-1 (13.6%) | 1-2 (8.4%) | 2-1 (8.3%)` (Agreement `98/100`).
* **Full Institutional Read**: Balanced tactical profile (`50%–50%` threat, `2.95g` expected). Coherent projection lands on **`2-2`** (`1X 64.2%`, `X2 64.7%`).

---

### 9. Celta Vigo vs Dep. A Coruna (`03 Jan 2027, 21:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Celta Vigo `1506.6` (`-21.4` over 5g)** vs **Dep. A Coruna `1406.1` (`+3.5` over 5g)** (`+100.5` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Celta Vigo**: `LLLDL` (`1/15` pts, **`4 GF / 11 GA`**, `O2.5` in `3/5`, `BTTS` in `4/5`) — *L 1-4 @ Barcelona (06 Dec) | D 1-1 @ Espanyol (15 Dec) | L 0-2 vs Atletico Madrid (21 Dec)*.
  * **Dep. A Coruna**: `DLLWL` (`4/15` pts, **`4 GF / 12 GA`**, `O2.5` in `4/5`, `BTTS` in `3/5`) — *L 1-5 vs Barcelona (30 Nov) | W 2-1 @ Racing Santander (06 Dec) | L 0-3 vs Real Madrid (21 Dec)*.
* **Model Profile**: Threat `◄ 61% – 39% ►` | `λH 1.58 – λA 1.01` (`2.59g`) | `1X2: 49.6% / 26.6% / 23.8%` (`1.91 / 3.4 / 4.2`) | `O2.5: 46.0%` | `BTTS: 51.6%` | `DC 1X: 77.2% (@1.22)` / `X2: 52.4% (@1.88)` | Top 5: `1-1` (12.6%), `1-0` (11.7%), `2-1` (9.3%), `2-0` (9.2%), `0-0` (7.9%).
* **Oracle vNext.5 3-Head Read**: Direction `H 48 [███████|▒▒▒▒|▓▓▓▓] A 23 (X 30)` (Winner Confidence: **🟡 39 · Slight Lean**) | Pure Goal Outlook: **Likely `2g`** (🟢 100% (5/5) | Target `2.19`, `±0.87`, Range `1-3g`) | Goal Matrix: `0g:8.1%` `1g:20.3%` `2g:25.6%` `3g:21.5%` `4g:13.5%` `5+g:11.1%` | Top-3 Consensus: `1-1 (14.5%) | 1-0 (12.4%) | 2-1 (9.3%)` (Agreement `98/100`).
* **Full Institutional Read**: **Cold Favorite Trap warning**: Celta Vigo are priced as favorites (`1.91`), but arrive on a `-21.4` Elo slide (`LLLDL`). Coherent projection lands on **`1-1`** (`1X 77.2%`, `X2 52.4%`).

---

## Director's Final Matchday Takeaways
1. **Fastest Tempo / Fireworks Watch**: **Espanyol vs Barcelona** (`4.20g`, `O2.5 75.1%`, Score **`1-3`**).
2. **Tightest / Lowest-Scoring Grind**: **Celta Vigo vs Dep. A Coruna** (`2.59g`, `Under 2.5 54.0%`, Score **`1-1`**).
3. **Top BTTS Yes Read**: **Racing Santander vs Athletic Club** (`BTTS 65.6%`, Score **`1-2`**).
