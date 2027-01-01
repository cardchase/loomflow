# ⚽ English Premier League — Upcoming Matchday Briefing (01 Jan 2027 – 03 Jan 2027)
**Sources**: [`soccer_upcoming.csv`](file:///D:/Project/Desk/sports/soccer/data/soccer_upcoming.csv) + [`premier_league_clean.csv`](file:///D:/Project/Desk/sports/soccer/leagues/england/premier_league/data/premier_league_clean.csv) (`5,110` pure matches through `31 Dec 2026`)  
**Engine**: ⭐ Oracle vNext.4 — Forward-Coherent DIBP-MLE (`scale_h=0.961`, `scale_a=1.028`, `ρ=-0.080`, `δ_diag=+0.009`) + Marginal-Consistent L2 Bayes Decoding + **Live Elo & 5-Match Momentum Layer**  
**Capital Status**: `CAPITAL PROTECTED (0 Active Streams — Failed 3/3 Val Folds @ EV>=5%)` (Holdout Brier vs Closing Bet365: `OU2.5 -2.9 bps`, `BTTS -9.6 bps`) | **Fixtures**: `10`

---

## Executive Matchday Matrix (Elo + Momentum + Oracle Engine)

| Kickoff (UTC) | Match | Live Elo (`H vs A`) | 5g Elo Δ (`H / A`) | Last-5 Form (`H / A`) | Attack Threat | Tempo / O2.5 | BTTS Yes | Oracle Score & Read |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `01 Jan 2027 21:00` | **Leeds vs Everton** | `1584 vs 1551` | `+28.8 / -39.4` 🔥 | `WDWLW / LDLLL` | `◄ 63% – 37% ►` | `2.47g` (`44.0%`) | `48.9%` | **`1-0`** / **Tight Grind — Under Lean (`1-0`)** |
| `02 Jan 2027 13:30` | **Brighton vs Manchester Utd** | `1678 vs 1579` | `+7.7 / +10.4` ⚖️ | `DDWWD / WLLWW` | `◄ 60% – 40% ►` | `3.24g` (`62.9%`) | `63.4%` | **`2-1`** / **Fireworks — O2.5 + BTTS (`2-1`)** |
| `02 Jan 2027 16:00` | **Arsenal vs Ipswich** | `1823 vs 1397` | `+0.8 / -24.1` ⚠️ | `DWWDW / LLLDL` | `◄ 82% – 18% ►` | `3.42g` (`63.7%`) | `46.3%` | **`3-0`** / **Heavy Home Edge (`3-0`)** |
| `02 Jan 2027 16:00` | **Brentford vs Crystal Palace** | `1618 vs 1513` | `-1.0 / +16.9` ⚖️ | `DWLDW / WWDDL` | `◄ 66% – 34% ►` | `3.08g` (`59.3%`) | `58.2%` | **`2-1`** / **Directional Edge (`2-1`)** |
| `02 Jan 2027 16:00` | **Liverpool vs Coventry** | `1693 vs 1450` | `+19.8 / -30.7` ⚠️ | `DWWDW / LLDLL` | `◄ 77% – 23% ►` | `3.59g` (`67.2%`) | `55.8%` | **`3-1`** / **Heavy Home Edge (`3-1`)** |
| `02 Jan 2027 16:00` | **Nottingham vs Fulham** | `1566 vs 1522` | `+3.0 / -21.1` ⚠️ | `DDWLD / DDLLL` | `◄ 60% – 40% ►` | `2.55g` (`46.4%`) | `51.5%` | **`1-1`** / **Directional Edge (`1-1`)** |
| `02 Jan 2027 16:00` | **Sunderland vs Hull** | `1508 vs 1453` | `-2.7 / +16.8` ⚖️ | `DLDWL / WWLDL` | `◄ 59% – 41% ►` | `2.33g` (`42.0%`) | `47.4%` | **`1-0`** / **Tight Grind — Under Lean (`1-0`)** |
| `02 Jan 2027 18:30` | **Bournemouth vs Aston Villa** | `1626 vs 1649` | `-21.9 / +12.3` ⚠️ | `LLDLW / DWWWL` | `◄ 52% – 48% ►` | `3.04g` (`58.5%`) | `62.1%` | **`2-2`** / **Coin-Flip — BTTS Watch (`2-2`)** |
| `03 Jan 2027 15:00` | **Chelsea vs Newcastle** | `1636 vs 1588` | `+24.7 / +5.4` ⚖️ | `WDLWW / LWWLD` | `◄ 61% – 39% ►` | `3.12g` (`59.6%`) | `61.1%` | **`2-1`** / **Directional Edge (`2-1`)** |
| `03 Jan 2027 17:30` | **Manchester City vs Tottenham** | `1782 vs 1534` | `+4.2 / +3.5` ⚖️ | `WDDWW / DLLWD` | `◄ 63% – 37% ►` | `3.08g` (`59.3%`) | `59.7%` | **`2-1`** / **Directional Edge (`2-1`)** |

---

## Match-by-Match Institutional Deep Read

### 1. Leeds vs Everton (`01 Jan 2027, 21:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Leeds `1584.4` (`+28.8` over 5g)** vs **Everton `1551.1` (`-39.4` over 5g)** (`+33.3` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Leeds**: `WDWLW` (`10/15` pts, **`10 GF / 3 GA`**, `O2.5` in `3/5`, `BTTS` in `1/5`) — *W 3-0 vs Fulham (20 Dec) | L 0-2 @ Aston Villa (26 Dec) | W 5-0 @ Hull (30 Dec)*.
  * **Everton**: `LDLLL` (`1/15` pts, **`5 GF / 10 GA`**, `O2.5` in `4/5`, `BTTS` in `4/5`) — *L 1-2 @ Brighton (14 Dec) | L 1-2 @ Nottingham (21 Dec) | L 0-2 vs Sunderland (27 Dec)*.
* **Model Profile**: Threat `◄ 63% – 37% ►` | `λH 1.56 – λA 0.91` (`2.47g`) | `1X2: 51.2% / 28.0% / 20.8%` (`1.8 / 3.6 / 4.7`) | `O2.5: 44.0%` | `BTTS: 48.9%` | `DC 1X: 78.4% (@1.2)` / `X2: 50.0% (@2.04)` | Top 5: `1-1` (13.3%), `1-0` (12.1%), `2-0` (10.2%), `0-0` (9.6%), `2-1` (9.3%).
* **Oracle vNext.5 3-Head Read**: Direction `H 50 [████████|▒▒▒▒|▓▓▓] A 22 (X 28)` (Winner Confidence: **🟡 47 · Slight Lean**) | Pure Goal Outlook: **Likely `2g`** (🟢 100% (5/5) | Target `2.20`, `±0.86`, Range `1-3g`) | Goal Matrix: `0g:8.7%` `1g:21.3%` `2g:26.0%` `3g:21.1%` `4g:12.9%` `5+g:10.1%` | Top-3 Consensus: `1-1 (14.0%) | 1-0 (13.6%) | 2-1 (9.3%)` (Agreement `97/100`).
* **Full Institutional Read**: **Strong momentum swing to Leeds** (`+28.8` vs `-39.4` Elo). Low-tempo grind (`2.47g`, `Under 2.5 56.0%`). Coherent projection lands on **`1-0`** (`1X 78.4%`, `X2 50.0%`).

---

### 2. Brighton vs Manchester Utd (`02 Jan 2027, 13:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **Brighton `1677.5` (`+7.7` over 5g)** vs **Manchester Utd `1579.0` (`+10.4` over 5g)** (`+98.5` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Brighton**: `DDWWD` (`9/15` pts, **`7 GF / 2 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *W 2-1 vs Everton (14 Dec) | W 4-0 vs Ipswich (21 Dec) | D 1-1 @ Tottenham (30 Dec)*.
  * **Manchester Utd**: `WLLWW` (`9/15` pts, **`10 GF / 6 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *L 2-3 @ Arsenal (21 Dec) | W 2-0 vs Nottingham (28 Dec) | W 2-0 vs Sunderland (31 Dec)*.
* **Model Profile**: Threat `◄ 60% – 40% ►` | `λH 1.94 – λA 1.30` (`3.24g`) | `1X2: 51.1% / 24.3% / 24.6%` (`1.78 / 4.2 / 4.0`) | `O2.5: 62.9%` | `BTTS: 63.4%` | `DC 1X: 74.9% (@1.25)` / `X2: 49.8% (@2.05)` | Top 5: `1-1` (11.0%), `2-1` (9.5%), `2-0` (7.3%), `1-0` (6.8%), `2-2` (6.4%).
* **Oracle vNext.5 3-Head Read**: Direction `H 50 [████████|▒▒▒▒|▓▓▓] A 25 (X 25)` (Winner Confidence: **🟢 55 · Clear Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `3.06`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:3.9%` `1g:12.6%` `2g:20.5%` `3g:22.2%` `4g:18.0%` `5+g:22.8%` | Top-3 Consensus: `1-1 (11.1%) | 2-1 (9.3%) | 1-0 (7.7%)` (Agreement `97/100`).
* **Full Institutional Read**: High-tempo profile (`3.24g`, `O2.5 62.9%`, `BTTS 63.4%`). Coherent projection lands on **`2-1`** (`1X 74.9%`, `X2 49.8%`).

---

### 3. Arsenal vs Ipswich (`02 Jan 2027, 16:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Arsenal `1822.8` (`+0.8` over 5g)** vs **Ipswich `1397.2` (`-24.1` over 5g)** (`+425.6` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Arsenal**: `DWWDW` (`11/15` pts, **`11 GF / 6 GA`**, `O2.5` in `3/5`, `BTTS` in `5/5`) — *W 3-2 vs Manchester Utd (21 Dec) | D 1-1 @ Crystal Palace (28 Dec) | W 2-1 @ Fulham (31 Dec)*.
  * **Ipswich**: `LLLDL` (`1/15` pts, **`1 GF / 13 GA`**, `O2.5` in `4/5`, `BTTS` in `1/5`) — *L 0-4 @ Brighton (21 Dec) | D 0-0 vs Brentford (27 Dec) | L 0-4 vs Chelsea (31 Dec)*.
* **Model Profile**: Threat `◄ 82% – 18% ►` | `λH 2.82 – λA 0.60` (`3.42g`) | `1X2: 81.8% / 13.3% / 4.9%` (`1.17 / 8.0 / 15.0`) | `O2.5: 63.7%` | `BTTS: 46.3%` | `DC 1X: 94.1% (@1.03)` / `X2: 20.7% (@5.22)` | Top 5: `2-0` (12.9%), `3-0` (12.2%), `1-0` (8.7%), `4-0` (8.6%), `2-1` (7.8%).
* **Oracle vNext.5 3-Head Read**: Direction `H 79 [████████████|▒▒|▓] A  6 (X 15)` (Winner Confidence: **🔥 100 · Strong Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `3.03`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:3.8%` `1g:12.3%` `2g:20.2%` `3g:22.1%` `4g:18.1%` `5+g:23.4%` | Top-3 Consensus: `2-0 (12.2%) | 3-0 (11.2%) | 1-0 (10.4%)` (Agreement `97/100`).
* **Full Institutional Read**: **Major Elo chasm (`426` pts to Arsenal)**. High-tempo profile (`3.42g`, `O2.5 63.7%`, `BTTS 46.3%`). Coherent projection lands on **`3-0`** (`1X 94.1%`, `X2 20.7%`).

---

### 4. Brentford vs Crystal Palace (`02 Jan 2027, 16:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Brentford `1618.3` (`-1.0` over 5g)** vs **Crystal Palace `1513.1` (`+16.9` over 5g)** (`+105.2` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Brentford**: `DWLDW` (`8/15` pts, **`7 GF / 6 GA`**, `O2.5` in `2/5`, `BTTS` in `3/5`) — *L 1-4 vs Newcastle (19 Dec) | D 0-0 @ Ipswich (27 Dec) | W 3-1 @ Coventry (31 Dec)*.
  * **Crystal Palace**: `WWDDL` (`8/15` pts, **`6 GF / 6 GA`**, `O2.5` in `2/5`, `BTTS` in `3/5`) — *D 2-2 @ Sunderland (21 Dec) | D 1-1 vs Arsenal (28 Dec) | L 0-2 vs Bournemouth (31 Dec)*.
* **Model Profile**: Threat `◄ 66% – 34% ►` | `λH 2.02 – λA 1.06` (`3.08g`) | `1X2: 58.3% / 23.4% / 18.3%` (`1.6 / 4.2 / 5.5`) | `O2.5: 59.3%` | `BTTS: 58.2%` | `DC 1X: 80.8% (@1.16)` / `X2: 43.2% (@2.38)` | Top 5: `1-1` (10.9%), `2-1` (9.9%), `2-0` (9.3%), `1-0` (8.4%), `3-1` (6.6%).
* **Oracle vNext.5 3-Head Read**: Direction `H 57 [█████████|▒▒▒▒|▓▓] A 19 (X 24)` (Winner Confidence: **🟢 71 · Clear Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `3.07`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:4.6%` `1g:14.2%` `2g:21.8%` `3g:22.4%` `4g:17.2%` `5+g:19.7%` | Top-3 Consensus: `1-1 (11.3%) | 2-1 (9.7%) | 1-0 (9.5%)` (Agreement `97/100`).
* **Full Institutional Read**: Balanced tactical profile (`66%–34%` threat, `3.08g` expected). Coherent projection lands on **`2-1`** (`1X 80.8%`, `X2 43.2%`).

---

### 5. Liverpool vs Coventry (`02 Jan 2027, 16:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Liverpool `1692.9` (`+19.8` over 5g)** vs **Coventry `1449.6` (`-30.7` over 5g)** (`+243.3` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Liverpool**: `DWWDW` (`11/15` pts, **`12 GF / 6 GA`**, `O2.5` in `3/5`, `BTTS` in `4/5`) — *W 2-1 vs Tottenham (20 Dec) | D 1-1 @ Hull (27 Dec) | W 5-2 @ Aston Villa (31 Dec)*.
  * **Coventry**: `LLDLL` (`1/15` pts, **`4 GF / 16 GA`**, `O2.5` in `4/5`, `BTTS` in `4/5`) — *D 1-1 @ Bournemouth (20 Dec) | L 1-3 vs Chelsea (28 Dec) | L 1-3 vs Brentford (31 Dec)*.
* **Model Profile**: Threat `◄ 77% – 23% ►` | `λH 2.75 – λA 0.84` (`3.59g`) | `1X2: 76.1% / 15.7% / 8.2%` (`1.25 / 6.25 / 12.0`) | `O2.5: 67.2%` | `BTTS: 55.8%` | `DC 1X: 90.7% (@1.05)` / `X2: 26.1% (@4.11)` | Top 5: `2-0` (10.4%), `3-0` (9.5%), `2-1` (8.7%), `3-1` (8.0%), `1-1` (7.2%).
* **Oracle vNext.5 3-Head Read**: Direction `H 74 [███████████|▒▒▒|▓] A  9 (X 17)` (Winner Confidence: **🔥 100 · Strong Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `3.00`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:3.1%` `1g:10.9%` `2g:18.8%` `3g:21.7%` `4g:18.8%` `5+g:26.7%` | Top-3 Consensus: `2-0 (9.7%) | 2-1 (9.6%) | 3-0 (8.9%)` (Agreement `97/100`).
* **Full Institutional Read**: **Major Elo chasm (`243` pts to Liverpool)**. High-tempo profile (`3.59g`, `O2.5 67.2%`, `BTTS 55.8%`). Coherent projection lands on **`3-1`** (`1X 90.7%`, `X2 26.1%`).

---

### 6. Nottingham vs Fulham (`02 Jan 2027, 16:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Nottingham `1566.0` (`+3.0` over 5g)** vs **Fulham `1522.1` (`-21.1` over 5g)** (`+43.9` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Nottingham**: `DDWLD` (`6/15` pts, **`6 GF / 7 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *W 2-1 vs Everton (21 Dec) | L 0-2 @ Manchester Utd (28 Dec) | D 2-2 @ Newcastle (31 Dec)*.
  * **Fulham**: `DDLLL` (`2/15` pts, **`4 GF / 10 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *L 0-2 vs Brentford (13 Dec) | L 0-3 @ Leeds (20 Dec) | L 1-2 vs Arsenal (31 Dec)*.
* **Model Profile**: Threat `◄ 60% – 40% ►` | `λH 1.54 – λA 1.01` (`2.55g`) | `1X2: 48.2% / 28.1% / 23.7%` (`1.9 / 3.5 / 4.1`) | `O2.5: 46.4%` | `BTTS: 51.5%` | `DC 1X: 75.6% (@1.23)` / `X2: 53.0% (@1.91)` | Top 5: `1-1` (13.4%), `1-0` (11.0%), `2-1` (9.3%), `2-0` (9.2%), `0-0` (9.0%).
* **Oracle vNext.5 3-Head Read**: Direction `H 47 [███████|▒▒▒▒|▓▓▓▓] A 24 (X 29)` (Winner Confidence: **🟡 40 · Slight Lean**) | Pure Goal Outlook: **Likely `2g`** (🟢 80% (4/5) | Target `2.51`, `±0.87`, Range `1-4g`) | Goal Matrix: `0g:7.9%` `1g:20.1%` `2g:25.5%` `3g:21.5%` `4g:13.6%` `5+g:11.3%` | Top-3 Consensus: `1-1 (14.0%) | 1-0 (12.3%) | 2-1 (9.2%)` (Agreement `97/100`).
* **Full Institutional Read**: Balanced tactical profile (`60%–40%` threat, `2.55g` expected). Coherent projection lands on **`1-1`** (`1X 75.6%`, `X2 53.0%`).

---

### 7. Sunderland vs Hull (`02 Jan 2027, 16:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Sunderland `1508.0` (`-2.7` over 5g)** vs **Hull `1452.7` (`+16.8` over 5g)** (`+55.3` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Sunderland**: `DLDWL` (`5/15` pts, **`6 GF / 7 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *D 2-2 vs Crystal Palace (21 Dec) | W 2-0 @ Everton (27 Dec) | L 0-2 @ Manchester Utd (31 Dec)*.
  * **Hull**: `WWLDL` (`7/15` pts, **`6 GF / 8 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *L 1-2 @ Manchester City (20 Dec) | D 1-1 vs Liverpool (27 Dec) | L 0-5 vs Leeds (30 Dec)*.
* **Model Profile**: Threat `◄ 59% – 41% ►` | `λH 1.38 – λA 0.95` (`2.33g`) | `1X2: 45.4% / 30.0% / 24.6%` (`2.0 / 3.3 / 4.0`) | `O2.5: 42.0%` | `BTTS: 47.4%` | `DC 1X: 75.0% (@1.25)` / `X2: 55.2% (@1.81)` | Top 5: `1-1` (14.1%), `1-0` (12.3%), `0-0` (11.0%), `2-0` (9.2%), `2-1` (8.7%).
* **Oracle vNext.5 3-Head Read**: Direction `H 45 [███████|▒▒▒▒▒|▓▓▓] A 25 (X 30)` (Winner Confidence: **🟡 32 · Slight Lean**) | Pure Goal Outlook: **Likely `2g`** (🟢 100% (5/5) | Target `2.07`, `±0.85`, Range `1-3g`) | Goal Matrix: `0g:9.4%` `1g:22.2%` `2g:26.3%` `3g:20.7%` `4g:12.3%` `5+g:9.2%` | Top-3 Consensus: `1-1 (14.4%) | 1-0 (13.2%) | 0-0 (9.5%)` (Agreement `95/100`).
* **Full Institutional Read**: Low-tempo grind (`2.33g`, `Under 2.5 58.0%`). Coherent projection lands on **`1-0`** (`1X 75.0%`, `X2 55.2%`).

---

### 8. Bournemouth vs Aston Villa (`02 Jan 2027, 18:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **Bournemouth `1625.8` (`-21.9` over 5g)** vs **Aston Villa `1648.8` (`+12.3` over 5g)** (`-23.0` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Bournemouth**: `LLDLW` (`4/15` pts, **`6 GF / 10 GA`**, `O2.5` in `2/5`, `BTTS` in `3/5`) — *D 1-1 vs Coventry (20 Dec) | L 0-1 @ Tottenham (27 Dec) | W 2-0 @ Crystal Palace (31 Dec)*.
  * **Aston Villa**: `DWWWL` (`10/15` pts, **`15 GF / 8 GA`**, `O2.5` in `3/5`, `BTTS` in `2/5`) — *W 2-0 @ Chelsea (22 Dec) | W 2-0 vs Leeds (26 Dec) | L 2-5 vs Liverpool (31 Dec)*.
* **Model Profile**: Threat `◄ 52% – 48% ►` | `λH 1.58 – λA 1.46` (`3.04g`) | `1X2: 39.4% / 26.5% / 34.2%` (`2.25 / 3.7 / 2.9`) | `O2.5: 58.5%` | `BTTS: 62.1%` | `DC 1X: 65.9% (@1.4)` / `X2: 60.8% (@1.63)` | Top 5: `1-1` (12.2%), `2-1` (8.6%), `1-2` (8.0%), `1-0` (6.6%), `2-2` (6.5%).
* **Oracle vNext.5 3-Head Read**: Direction `H 39 [██████|▒▒▒▒|▓▓▓▓▓] A 34 (X 27)` (Winner Confidence: **🔴 11 · Coin-Flip**) | Pure Goal Outlook: **Likely `3g`** (🟢 80% (4/5) | Target `2.81`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:4.8%` `1g:14.5%` `2g:22.1%` `3g:22.4%` `4g:17.0%` `5+g:19.2%` | Top-3 Consensus: `1-1 (12.4%) | 2-1 (8.6%) | 1-2 (7.9%)` (Agreement `97/100`).
* **Full Institutional Read**: Balanced tactical profile (`52%–48%` threat, `3.04g` expected). Coherent projection lands on **`2-2`** (`1X 65.9%`, `X2 60.8%`).

---

### 9. Chelsea vs Newcastle (`03 Jan 2027, 15:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Chelsea `1635.9` (`+24.7` over 5g)** vs **Newcastle `1588.3` (`+5.4` over 5g)** (`+47.6` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Chelsea**: `WDLWW` (`10/15` pts, **`13 GF / 6 GA`**, `O2.5` in `4/5`, `BTTS` in `2/5`) — *L 0-2 vs Aston Villa (22 Dec) | W 3-1 @ Coventry (28 Dec) | W 4-0 @ Ipswich (31 Dec)*.
  * **Newcastle**: `LWWLD` (`7/15` pts, **`10 GF / 6 GA`**, `O2.5` in `4/5`, `BTTS` in `3/5`) — *W 4-1 @ Brentford (19 Dec) | L 1-2 vs Manchester City (27 Dec) | D 2-2 vs Nottingham (31 Dec)*.
* **Model Profile**: Threat `◄ 61% – 39% ►` | `λH 1.90 – λA 1.22` (`3.12g`) | `1X2: 52.0% / 24.6% / 23.4%` (`1.76 / 4.15 / 4.2`) | `O2.5: 59.6%` | `BTTS: 61.1%` | `DC 1X: 76.0% (@1.24)` / `X2: 49.1% (@2.09)` | Top 5: `1-1` (11.4%), `2-1` (9.6%), `2-0` (7.9%), `1-0` (7.5%), `1-2` (6.2%).
* **Oracle vNext.5 3-Head Read**: Direction `H 51 [████████|▒▒▒▒|▓▓▓] A 24 (X 25)` (Winner Confidence: **🟢 56 · Clear Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `3.03`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:4.6%` `1g:14.1%` `2g:21.7%` `3g:22.4%` `4g:17.3%` `5+g:20.0%` | Top-3 Consensus: `1-1 (11.8%) | 2-1 (9.7%) | 1-0 (8.7%)` (Agreement `97/100`).
* **Full Institutional Read**: Balanced tactical profile (`61%–39%` threat, `3.12g` expected). Coherent projection lands on **`2-1`** (`1X 76.0%`, `X2 49.1%`).

---

### 10. Manchester City vs Tottenham (`03 Jan 2027, 17:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **Manchester City `1782.5` (`+4.2` over 5g)** vs **Tottenham `1534.3` (`+3.5` over 5g)** (`+248.2` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Manchester City**: `WDDWW` (`11/15` pts, **`10 GF / 6 GA`**, `O2.5` in `3/5`, `BTTS` in `4/5`) — *D 3-3 vs Chelsea (13 Dec) | W 2-1 vs Hull (20 Dec) | W 2-1 @ Newcastle (27 Dec)*.
  * **Tottenham**: `DLLWD` (`5/15` pts, **`4 GF / 6 GA`**, `O2.5` in `1/5`, `BTTS` in `3/5`) — *L 1-2 @ Liverpool (20 Dec) | W 1-0 vs Bournemouth (27 Dec) | D 1-1 vs Brighton (30 Dec)*.
* **Model Profile**: Threat `◄ 63% – 37% ►` | `λH 1.94 – λA 1.14` (`3.08g`) | `1X2: 54.7% / 24.2% / 21.1%` (`1.67 / 4.3 / 4.55`) | `O2.5: 59.3%` | `BTTS: 59.7%` | `DC 1X: 78.3% (@1.2)` / `X2: 46.4% (@2.21)` | Top 5: `1-1` (11.3%), `2-1` (9.8%), `2-0` (8.6%), `1-0` (8.0%), `3-1` (6.3%).
* **Oracle vNext.5 3-Head Read**: Direction `H 54 [████████|▒▒▒▒|▓▓▓] A 22 (X 25)` (Winner Confidence: **🟢 63 · Clear Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `3.01`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:4.6%` `1g:14.2%` `2g:21.8%` `3g:22.4%` `4g:17.2%` `5+g:19.7%` | Top-3 Consensus: `1-1 (11.6%) | 2-1 (9.7%) | 1-0 (9.1%)` (Agreement `97/100`).
* **Full Institutional Read**: **Major Elo chasm (`248` pts to Manchester City)**. Coherent projection lands on **`2-1`** (`1X 78.3%`, `X2 46.4%`).

---

## Director's Final Matchday Takeaways
1. **Fastest Tempo / Fireworks Watch**: **Liverpool vs Coventry** (`3.59g`, `O2.5 67.2%`, Score **`3-1`**).
2. **Tightest / Lowest-Scoring Grind**: **Sunderland vs Hull** (`2.33g`, `Under 2.5 58.0%`, Score **`1-0`**).
3. **Top BTTS Yes Read**: **Brighton vs Manchester Utd** (`BTTS 63.4%`, Score **`2-1`**).
