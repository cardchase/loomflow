# ⚽ Australia A-League — Upcoming Matchday Briefing (01 Jan 2027 – 03 Jan 2027)
**Sources**: [`soccer_upcoming.csv`](file:///D:/Project/Desk/sports/soccer/data/soccer_upcoming.csv) + [`a_league_clean.csv`](file:///D:/Project/Desk/sports/soccer/leagues/australia/a_league/data/a_league_clean.csv) (`1,814` pure matches through `31 Dec 2026`)  
**Engine**: ⭐ Oracle vNext.4 — Forward-Coherent DIBP-MLE (`scale_h=0.998`, `scale_a=0.995`, `ρ=+0.022`, `δ_diag=-0.003`) + Marginal-Consistent L2 Bayes Decoding + **Live Elo & 5-Match Momentum Layer**  
**Capital Status**: `CAPITAL PROTECTED (0 Active Streams — Failed 3/3 Val Folds @ EV>=5%)` (Holdout Brier vs Closing Bet365: `OU2.5 -4.9 bps`, `BTTS -2.7 bps`) | **Fixtures**: `5`

---

## Executive Matchday Matrix (Elo + Momentum + Oracle Engine)

| Kickoff (UTC) | Match | Live Elo (`H vs A`) | 5g Elo Δ (`H / A`) | Last-5 Form (`H / A`) | Attack Threat | Tempo / O2.5 | BTTS Yes | Oracle Score & Read |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `01 Jan 2027 05:00` | **Auckland FC vs Adelaide United** | `1569 vs 1482` | `-8.8 / -23.1` ⚠️ | `DWLWL / LLLDW` | `◄ 54% – 46% ►` | `3.29g` (`63.6%`) | `65.2%` | **`2-2`** / **Fireworks — O2.5 + BTTS (`2-2`)** |
| `01 Jan 2027 09:00` | **WS Wanderers vs Macarthur FC** | `1479 vs 1487` | `+24.1 / +27.0` 🔥 | `WWLWW / WWWLD` | `◄ 65% – 35% ►` | `3.41g` (`66.6%`) | `63.2%` | **`2-1`** / **Fireworks — O2.5 + BTTS (`2-1`)** |
| `02 Jan 2027 05:00` | **Wellington Phoenix vs Newcastle Jets** | `1508 vs 1500` | `+19.7 / -48.9` ⚠️ | `LWWLW / LLLDL` | `◄ 58% – 42% ►` | `3.42g` (`65.8%`) | `66.4%` | **`2-2`** / **Fireworks — O2.5 + BTTS (`2-2`)** |
| `02 Jan 2027 09:40` | **Sydney FC vs Brisbane Roar** | `1548 vs 1406` | `+11.1 / +0.1` ⚖️ | `DDWWD / DWWLL` | `◄ 65% – 35% ►` | `2.76g` (`51.5%`) | `52.2%` | **`2-1`** / **Directional Edge (`2-1`)** |
| `03 Jan 2027 07:00` | **Melbourne Victory vs Perth Glory** | `1543 vs 1413` | `-0.3 / -3.0` ⚖️ | `DDWDL / DLLLW` | `◄ 65% – 35% ►` | `2.90g` (`53.0%`) | `55.0%` | **`2-1`** / **Directional Edge (`2-1`)** |

---

## Match-by-Match Institutional Deep Read

### 1. Auckland FC vs Adelaide United (`01 Jan 2027, 05:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Auckland FC `1569.4` (`-8.8` over 5g)** vs **Adelaide United `1481.8` (`-23.1` over 5g)** (`+87.6` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Auckland FC**: `DWLWL` (`7/15` pts, **`7 GF / 8 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *L 0-1 vs Sydney FC (12 Dec) | W 3-1 @ Wellington Phoenix (19 Dec) | L 0-3 @ Melbourne City (27 Dec)*.
  * **Adelaide United**: `LLLDW` (`4/15` pts, **`5 GF / 5 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *L 0-1 vs Brisbane Roar (15 Dec) | D 1-1 vs Newcastle Jets (20 Dec) | W 3-0 vs Central Coast Mariners (27 Dec)*.
* **Model Profile**: Threat `◄ 54% – 46% ►` | `λH 1.78 – λA 1.51` (`3.29g`) | `1X2: 44.6% / 22.2% / 33.2%` (`2.19 / 3.9 / 2.9`) | `O2.5: 63.6%` | `BTTS: 65.2%` | `DC 1X: 68.0% (@1.4)` / `X2: 57.3% (@1.67)` | Top 5: `1-1` (9.7%), `2-1` (8.9%), `1-2` (7.6%), `1-0` (6.9%), `2-2` (6.7%).
* **Oracle vNext.5 3-Head Read**: Direction `H 43 [██████|▒▒▒▒|▓▓▓▓▓] A 32 (X 25)` (Winner Confidence: **🔴 23 · Coin-Flip**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `3.20`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:3.8%` `1g:12.3%` `2g:20.2%` `3g:22.1%` `4g:18.1%` `5+g:23.4%` | Top-3 Consensus: `1-1 (10.9%) | 2-1 (8.7%) | 2-2 (7.7%)` (Agreement `99/100`).
* **Full Institutional Read**: High-tempo profile (`3.29g`, `O2.5 63.6%`, `BTTS 65.2%`). Coherent projection lands on **`2-2`** (`1X 68.0%`, `X2 57.3%`).

---

### 2. WS Wanderers vs Macarthur FC (`01 Jan 2027, 09:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **WS Wanderers `1478.5` (`+24.1` over 5g)** vs **Macarthur FC `1487.1` (`+27.0` over 5g)** (`-8.6` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **WS Wanderers**: `WWLWW` (`12/15` pts, **`13 GF / 10 GA`**, `O2.5` in `4/5`, `BTTS` in `3/5`) — *L 1-6 vs Wellington Phoenix (13 Dec) | W 3-0 @ Brisbane Roar (19 Dec) | W 4-2 vs Newcastle Jets (26 Dec)*.
  * **Macarthur FC**: `WWWLD` (`10/15` pts, **`8 GF / 5 GA`**, `O2.5` in `2/5`, `BTTS` in `3/5`) — *W 1-0 @ Adelaide United (11 Dec) | L 2-3 vs Central Coast Mariners (21 Dec) | D 1-1 @ Sydney FC (28 Dec)*.
* **Model Profile**: Threat `◄ 65% – 35% ►` | `λH 2.21 – λA 1.20` (`3.41g`) | `1X2: 60.6% / 19.3% / 20.1%` (`1.61 / 4.5 / 4.5`) | `O2.5: 66.6%` | `BTTS: 63.2%` | `DC 1X: 80.2% (@1.19)` / `X2: 42.4% (@2.25)` | Top 5: `2-1` (9.7%), `1-1` (8.5%), `2-0` (8.1%), `1-0` (7.5%), `3-1` (7.2%).
* **Oracle vNext.5 3-Head Read**: Direction `H 58 [█████████|▒▒▒|▓▓▓] A 20 (X 23)` (Winner Confidence: **🔥 76 · Strong Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `3.23`, `±0.92`, Range `2-4g`) | Goal Matrix: `0g:3.2%` `1g:11.1%` `2g:19.0%` `3g:21.8%` `4g:18.7%` `5+g:26.2%` | Top-3 Consensus: `1-1 (9.6%) | 2-1 (9.3%) | 2-0 (7.2%)` (Agreement `99/100`).
* **Full Institutional Read**: High-tempo profile (`3.41g`, `O2.5 66.6%`, `BTTS 63.2%`). Coherent projection lands on **`2-1`** (`1X 80.2%`, `X2 42.4%`).

---

### 3. Wellington Phoenix vs Newcastle Jets (`02 Jan 2027, 05:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Wellington Phoenix `1507.5` (`+19.7` over 5g)** vs **Newcastle Jets `1499.6` (`-48.9` over 5g)** (`+8.0` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Wellington Phoenix**: `LWWLW` (`9/15` pts, **`12 GF / 8 GA`**, `O2.5` in `5/5`, `BTTS` in `5/5`) — *W 6-1 @ WS Wanderers (13 Dec) | L 1-3 vs Auckland FC (19 Dec) | W 2-1 @ Melbourne Victory (29 Dec)*.
  * **Newcastle Jets**: `LLLDL` (`1/15` pts, **`5 GF / 12 GA`**, `O2.5` in `4/5`, `BTTS` in `4/5`) — *L 1-2 @ Melbourne Victory (12 Dec) | D 1-1 @ Adelaide United (20 Dec) | L 2-4 @ WS Wanderers (26 Dec)*.
* **Model Profile**: Threat `◄ 58% – 42% ►` | `λH 1.97 – λA 1.45` (`3.42g`) | `1X2: 50.1% / 21.2% / 28.7%` (`1.93 / 4.05 / 3.25`) | `O2.5: 65.8%` | `BTTS: 66.4%` | `DC 1X: 72.2% (@1.31)` / `X2: 52.2% (@1.82)` | Top 5: `2-1` (9.2%), `1-1` (9.0%), `1-2` (6.8%), `1-0` (6.7%), `2-2` (6.6%).
* **Oracle vNext.5 3-Head Read**: Direction `H 48 [███████|▒▒▒▒|▓▓▓▓] A 28 (X 24)` (Winner Confidence: **🟡 43 · Slight Lean**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `3.32`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:3.4%` `1g:11.4%` `2g:19.4%` `3g:21.9%` `4g:18.5%` `5+g:25.4%` | Top-3 Consensus: `1-1 (10.3%) | 2-1 (9.1%) | 2-2 (7.6%)` (Agreement `100/100`).
* **Full Institutional Read**: High-tempo profile (`3.42g`, `O2.5 65.8%`, `BTTS 66.4%`). Coherent projection lands on **`2-2`** (`1X 72.2%`, `X2 52.2%`).

---

### 4. Sydney FC vs Brisbane Roar (`02 Jan 2027, 09:40 UTC`) — *Routine Match*
* **Elo & Momentum**: **Sydney FC `1547.6` (`+11.1` over 5g)** vs **Brisbane Roar `1405.7` (`+0.1` over 5g)** (`+141.9` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Sydney FC**: `DDWWD` (`9/15` pts, **`6 GF / 4 GA`**, `O2.5` in `2/5`, `BTTS` in `3/5`) — *W 1-0 @ Auckland FC (12 Dec) | W 2-1 vs Perth Glory (18 Dec) | D 1-1 vs Macarthur FC (28 Dec)*.
  * **Brisbane Roar**: `DWWLL` (`7/15` pts, **`3 GF / 6 GA`**, `O2.5` in `2/5`, `BTTS` in `1/5`) — *W 1-0 @ Adelaide United (15 Dec) | L 0-3 vs WS Wanderers (19 Dec) | L 1-3 vs Perth Glory (30 Dec)*.
* **Model Profile**: Threat `◄ 65% – 35% ►` | `λH 1.80 – λA 0.96` (`2.76g`) | `1X2: 57.5% / 22.3% / 20.2%` (`1.69 / 3.8 / 4.5`) | `O2.5: 51.5%` | `BTTS: 52.2%` | `DC 1X: 80.2% (@1.18)` / `X2: 45.3% (@2.09)` | Top 5: `1-0` (11.7%), `1-1` (10.6%), `2-0` (10.3%), `2-1` (9.9%), `0-1` (6.3%).
* **Oracle vNext.5 3-Head Read**: Direction `H 55 [████████|▒▒▒▒|▓▓▓] A 20 (X 26)` (Winner Confidence: **🟢 63 · Clear Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.73`, `±0.89`, Range `2-4g`) | Goal Matrix: `0g:6.5%` `1g:17.7%` `2g:24.3%` `3g:22.1%` `4g:15.1%` `5+g:14.3%` | Top-3 Consensus: `1-1 (12.2%) | 1-0 (11.4%) | 2-1 (9.6%)` (Agreement `99/100`).
* **Full Institutional Read**: Balanced tactical profile (`65%–35%` threat, `2.76g` expected). Coherent projection lands on **`2-1`** (`1X 80.2%`, `X2 45.3%`).

---

### 5. Melbourne Victory vs Perth Glory (`03 Jan 2027, 07:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Melbourne Victory `1543.5` (`-0.3` over 5g)** vs **Perth Glory `1412.7` (`-3.0` over 5g)** (`+130.8` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Melbourne Victory**: `DDWDL` (`6/15` pts, **`6 GF / 6 GA`**, `O2.5` in `3/5`, `BTTS` in `4/5`) — *W 2-1 vs Newcastle Jets (12 Dec) | D 0-0 @ Melbourne City (19 Dec) | L 1-2 vs Wellington Phoenix (29 Dec)*.
  * **Perth Glory**: `DLLLW` (`4/15` pts, **`4 GF / 5 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *L 0-1 vs Melbourne City (11 Dec) | L 1-2 @ Sydney FC (18 Dec) | W 3-1 @ Brisbane Roar (30 Dec)*.
* **Model Profile**: Threat `◄ 65% – 35% ►` | `λH 1.88 – λA 1.02` (`2.90g`) | `1X2: 57.9% / 21.6% / 20.5%` (`1.69 / 3.8 / 4.5`) | `O2.5: 53.0%` | `BTTS: 55.0%` | `DC 1X: 79.8% (@1.18)` / `X2: 45.1% (@2.06)` | Top 5: `1-0` (10.6%), `1-1` (10.2%), `2-1` (9.9%), `2-0` (9.8%), `3-1` (6.2%).
* **Oracle vNext.5 3-Head Read**: Direction `H 55 [████████|▒▒▒▒|▓▓▓] A 20 (X 25)` (Winner Confidence: **🟢 65 · Clear Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.92`, `±0.89`, Range `2-4g`) | Goal Matrix: `0g:6.1%` `1g:17.1%` `2g:23.9%` `3g:22.2%` `4g:15.5%` `5+g:15.2%` | Top-3 Consensus: `1-1 (12.2%) | 1-0 (11.0%) | 2-1 (10.3%)` (Agreement `98/100`).
* **Full Institutional Read**: Balanced tactical profile (`65%–35%` threat, `2.90g` expected). Coherent projection lands on **`2-1`** (`1X 79.8%`, `X2 45.1%`).

---

## Director's Final Matchday Takeaways
1. **Fastest Tempo / Fireworks Watch**: **Wellington Phoenix vs Newcastle Jets** (`3.42g`, `O2.5 65.8%`, Score **`2-2`**).
2. **Tightest / Lowest-Scoring Grind**: **Sydney FC vs Brisbane Roar** (`2.76g`, `Under 2.5 48.5%`, Score **`2-1`**).
3. **Top BTTS Yes Read**: **Wellington Phoenix vs Newcastle Jets** (`BTTS 66.4%`, Score **`2-2`**).
