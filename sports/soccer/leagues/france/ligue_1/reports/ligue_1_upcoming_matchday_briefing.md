# ⚽ France Ligue 1 — Upcoming Matchday Briefing (02 Jan 2027 – 03 Jan 2027)
**Sources**: [`soccer_upcoming.csv`](file:///D:/Project/Desk/sports/soccer/data/soccer_upcoming.csv) + [`ligue_1_clean.csv`](file:///D:/Project/Desk/sports/soccer/leagues/france/ligue_1/data/ligue_1_clean.csv) (`3,772` pure matches through `19 Dec 2026`)  
**Engine**: ⭐ Oracle vNext.4 — Forward-Coherent DIBP-MLE (`scale_h=0.980`, `scale_a=0.997`, `ρ=-0.055`, `δ_diag=-0.013`) + Marginal-Consistent L2 Bayes Decoding + **Live Elo & 5-Match Momentum Layer**  
**Capital Status**: `CAPITAL PROTECTED (0 Active Streams — Failed 3/3 Val Folds @ EV>=5%)` (Holdout Brier vs Closing Bet365: `OU2.5 +4.8 bps`, `BTTS -8.5 bps`) | **Fixtures**: `9`

---

## Executive Matchday Matrix (Elo + Momentum + Oracle Engine)

| Kickoff (UTC) | Match | Live Elo (`H vs A`) | 5g Elo Δ (`H / A`) | Last-5 Form (`H / A`) | Attack Threat | Tempo / O2.5 | BTTS Yes | Oracle Score & Read |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `02 Jan 2027 17:00` | **Brest vs Marseille** | `1539 vs 1659` | `+8.1 / +22.1` ⚖️ | `LWWWL / WLWWW` | `◄ 48% – 52% ►` | `2.91g` (`55.8%`) | `59.7%` | **`2-2`** / **Coin-Flip — BTTS Watch (`2-2`)** |
| `02 Jan 2027 21:00` | **Toulouse vs Angers** | `1550 vs 1417` | `+4.6 / -13.8` ⚖️ | `WWLDL / LLLLW` | `◄ 70% – 30% ►` | `3.00g` (`57.6%`) | `53.2%` | **`2-1`** / **Heavy Home Edge (`2-1`)** |
| `02 Jan 2027 21:00` | **Lorient vs Auxerre** | `1557 vs 1483` | `+35.3 / -4.8` 🔥 | `WDLWW / LDLDD` | `◄ 67% – 33% ►` | `2.49g` (`45.2%`) | `46.9%` | **`2-0`** / **Home Momentum Surge (`2-0`)** |
| `02 Jan 2027 21:00` | **Monaco vs Nice** | `1635 vs 1552` | `-3.0 / +10.2` ⚖️ | `DDWWL / WWLLW` | `◄ 60% – 40% ►` | `2.96g` (`56.3%`) | `58.9%` | **`2-1`** / **Directional Edge (`2-1`)** |
| `02 Jan 2027 21:00` | **Troyes vs Rennes** | `1395 vs 1610` | `+16.1 / -25.8` ⚠️ | `WLLLW / LLDLW` | `◄ 40% – 60% ►` | `3.03g` (`58.3%`) | `60.1%` | **`1-2`** / **🚨 Cold Away Fav (`1-2`)** |
| `03 Jan 2027 15:00` | **Le Mans vs Lyon** | `1502 vs 1620` | `+24.6 / -28.2` ⚠️ | `DWWDL / WLLWL` | `◄ 40% – 60% ►` | `2.62g` (`48.7%`) | `52.4%` | **`1-1`** / **🚨 Cold Away Fav (`1-1`)** |
| `03 Jan 2027 17:15` | **Paris FC vs Le Havre** | `1575 vs 1461` | `-0.3 / +8.8` ⚖️ | `WWLDL / LLLWW` | `◄ 76% – 24% ►` | `3.19g` (`61.4%`) | `50.4%` | **`2-1`** / **Heavy Home Edge (`2-1`)** |
| `03 Jan 2027 17:15` | **Lille vs Strasbourg** | `1655 vs 1547` | `-14.6 / -37.2` ⚠️ | `WWLDL / LWLLL` | `◄ 61% – 39% ►` | `2.63g` (`48.8%`) | `52.5%` | **`1-1`** / **Directional Edge (`1-1`)** |
| `03 Jan 2027 20:45` | **Lens vs PSG** | `1656 vs 1826` | `-22.0 / +17.4` ⚠️ | `LLWLW / WWWWW` | `◄ 34% – 66% ►` | `3.42g` (`65.3%`) | `62.4%` | **`1-2`** / **Strong Away Edge (`1-2`)** |

---

## Match-by-Match Institutional Deep Read

### 1. Brest vs Marseille (`02 Jan 2027, 17:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Brest `1539.0` (`+8.1` over 5g)** vs **Marseille `1658.9` (`+22.1` over 5g)** (`-119.9` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Brest**: `LWWWL` (`9/15` pts, **`6 GF / 3 GA`**, `O2.5` in `1/5`, `BTTS` in `1/5`) — *W 2-0 vs Lyon (09 Nov) | W 1-0 vs Paris FC (28 Nov) | L 0-1 vs Troyes (13 Dec)*.
  * **Marseille**: `WLWWW` (`12/15` pts, **`9 GF / 5 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *W 2-0 @ Auxerre (30 Nov) | W 1-0 vs Nice (07 Dec) | W 2-1 @ Lyon (14 Dec)*.
* **Model Profile**: Threat `◄ 48% – 52% ►` | `λH 1.40 – λA 1.51` (`2.91g`) | `1X2: 35.0% / 25.0% / 40.0%` (`2.7 / 3.6 / 2.45`) | `O2.5: 55.8%` | `BTTS: 59.7%` | `DC 1X: 61.6% (@1.54)` / `X2: 66.3% (@1.46)` | Top 5: `1-1` (11.7%), `1-2` (8.8%), `2-1` (8.2%), `0-1` (7.7%), `1-0` (7.1%).
* **Oracle vNext.5 3-Head Read**: Direction `H 34 [█████|▒▒▒▒|▓▓▓▓▓▓] A 38 (X 28)` (Winner Confidence: **🔴 10 · Coin-Flip**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.96`, `±0.90`, Range `2-4g`) | Goal Matrix: `0g:5.4%` `1g:15.7%` `2g:23.0%` `3g:22.4%` `4g:16.3%` `5+g:17.1%` | Top-3 Consensus: `1-1 (13.0%) | 1-2 (8.4%) | 0-1 (8.2%)` (Agreement `97/100`).
* **Full Institutional Read**: Balanced tactical profile (`48%–52%` threat, `2.91g` expected). Coherent projection lands on **`2-2`** (`1X 61.6%`, `X2 66.3%`).

---

### 2. Toulouse vs Angers (`02 Jan 2027, 21:00 UTC`) — *Goal-Fest Alert*
* **Elo & Momentum**: **Toulouse `1550.0` (`+4.6` over 5g)** vs **Angers `1417.1` (`-13.8` over 5g)** (`+132.9` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Toulouse**: `WWLDL` (`7/15` pts, **`8 GF / 9 GA`**, `O2.5` in `3/5`, `BTTS` in `4/5`) — *L 0-2 vs PSG (05 Dec) | D 1-1 @ Auxerre (12 Dec) | L 1-3 @ Nice (19 Dec)*.
  * **Angers**: `LLLLW` (`3/15` pts, **`4 GF / 13 GA`**, `O2.5` in `3/5`, `BTTS` in `2/5`) — *L 2-5 vs Lens (29 Nov) | L 1-2 @ Monaco (06 Dec) | W 1-0 vs Strasbourg (13 Dec)*.
* **Model Profile**: Threat `◄ 70% – 30% ►` | `λH 2.10 – λA 0.90` (`3.00g`) | `1X2: 65.3% / 19.9% / 14.8%` (`1.5 / 4.33 / 6.5`) | `O2.5: 57.6%` | `BTTS: 53.2%` | `DC 1X: 85.8% (@1.11)` / `X2: 37.1% (@2.6)` | Top 5: `2-0` (11.1%), `1-0` (10.1%), `2-1` (10.0%), `1-1` (9.5%), `3-0` (7.8%).
* **Oracle vNext.5 3-Head Read**: Direction `H 63 [█████████|▒▒▒|▓▓▓] A 14 (X 23)` (Winner Confidence: **🔥 87 · Strong Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.94`, `±0.90`, Range `2-4g`) | Goal Matrix: `0g:5.0%` `1g:14.9%` `2g:22.4%` `3g:22.4%` `4g:16.8%` `5+g:18.5%` | Top-3 Consensus: `1-1 (11.1%) | 1-0 (10.7%) | 2-0 (9.6%)` (Agreement `97/100`).
* **Full Institutional Read**: Balanced tactical profile (`70%–30%` threat, `3.00g` expected). Coherent projection lands on **`2-1`** (`1X 85.8%`, `X2 37.1%`).

---

### 3. Lorient vs Auxerre (`02 Jan 2027, 21:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Lorient `1556.9` (`+35.3` over 5g)** vs **Auxerre `1482.5` (`-4.8` over 5g)** (`+74.3` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Lorient**: `WDLWW` (`10/15` pts, **`7 GF / 3 GA`**, `O2.5` in `0/5`, `BTTS` in `1/5`) — *L 0-2 @ PSG (29 Nov) | W 2-0 @ Strasbourg (06 Dec) | W 2-0 vs Lille (14 Dec)*.
  * **Auxerre**: `LDLDD` (`3/15` pts, **`3 GF / 6 GA`**, `O2.5` in `0/5`, `BTTS` in `3/5`) — *L 0-2 vs Marseille (30 Nov) | D 1-1 @ Lille (06 Dec) | D 1-1 vs Toulouse (12 Dec)*.
* **Model Profile**: Threat `◄ 67% – 33% ►` | `λH 1.66 – λA 0.83` (`2.49g`) | `1X2: 57.2% / 24.6% / 18.2%` (`1.7 / 3.6 / 5.25`) | `O2.5: 45.2%` | `BTTS: 46.9%` | `DC 1X: 82.5% (@1.17)` / `X2: 44.9% (@2.14)` | Top 5: `1-0` (13.3%), `1-1` (11.6%), `2-0` (11.6%), `2-1` (9.6%), `0-0` (8.6%).
* **Oracle vNext.5 3-Head Read**: Direction `H 55 [████████|▒▒▒▒|▓▓▓] A 18 (X 27)` (Winner Confidence: **🟢 60 · Clear Fav**) | Pure Goal Outlook: **Likely `2g`** (🟢 100% (5/5) | Target `2.22`, `±0.87`, Range `1-3g`) | Goal Matrix: `0g:8.3%` `1g:20.6%` `2g:25.7%` `3g:21.3%` `4g:13.3%` `5+g:10.8%` | Top-3 Consensus: `1-0 (14.0%) | 1-1 (13.3%) | 2-0 (10.0%)` (Agreement `97/100`).
* **Full Institutional Read**: Balanced tactical profile (`67%–33%` threat, `2.49g` expected). Coherent projection lands on **`2-0`** (`1X 82.5%`, `X2 44.9%`).

---

### 4. Monaco vs Nice (`02 Jan 2027, 21:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Monaco `1635.3` (`-3.0` over 5g)** vs **Nice `1552.1` (`+10.2` over 5g)** (`+83.1` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Monaco**: `DDWWL` (`8/15` pts, **`9 GF / 8 GA`**, `O2.5` in `3/5`, `BTTS` in `5/5`) — *W 3-1 @ Lyon (30 Nov) | W 2-1 vs Angers (06 Dec) | L 2-4 @ Rennes (14 Dec)*.
  * **Nice**: `WWLLW` (`9/15` pts, **`10 GF / 5 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *L 0-1 @ Marseille (07 Dec) | L 1-2 vs Lens (13 Dec) | W 3-1 vs Toulouse (19 Dec)*.
* **Model Profile**: Threat `◄ 60% – 40% ►` | `λH 1.77 – λA 1.19` (`2.96g`) | `1X2: 51.0% / 23.6% / 25.4%` (`1.91 / 3.7 / 3.9`) | `O2.5: 56.3%` | `BTTS: 58.9%` | `DC 1X: 75.6% (@1.26)` / `X2: 50.9% (@1.9)` | Top 5: `1-1` (11.1%), `2-1` (9.8%), `1-0` (8.7%), `2-0` (8.2%), `1-2` (6.6%).
* **Oracle vNext.5 3-Head Read**: Direction `H 49 [███████|▒▒▒▒|▓▓▓▓] A 24 (X 27)` (Winner Confidence: **🟡 49 · Slight Lean**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.88`, `±0.90`, Range `2-4g`) | Goal Matrix: `0g:5.3%` `1g:15.5%` `2g:22.8%` `3g:22.4%` `4g:16.5%` `5+g:17.5%` | Top-3 Consensus: `1-1 (12.6%) | 2-1 (9.6%) | 1-0 (9.5%)` (Agreement `97/100`).
* **Full Institutional Read**: Balanced tactical profile (`60%–40%` threat, `2.96g` expected). Coherent projection lands on **`2-1`** (`1X 75.6%`, `X2 50.9%`).

---

### 5. Troyes vs Rennes (`02 Jan 2027, 21:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Troyes `1394.7` (`+16.1` over 5g)** vs **Rennes `1609.7` (`-25.8` over 5g)** (`-214.9` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Troyes**: `WLLLW` (`6/15` pts, **`5 GF / 7 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *L 1-4 @ Nice (29 Nov) | L 1-2 vs Lyon (07 Dec) | W 1-0 @ Brest (13 Dec)*.
  * **Rennes**: `LLDLW` (`4/15` pts, **`10 GF / 13 GA`**, `O2.5` in `4/5`, `BTTS` in `5/5`) — *D 1-1 @ Lorient (23 Nov) | L 2-3 @ Toulouse (30 Nov) | W 4-2 vs Monaco (14 Dec)*.
* **Model Profile**: Threat `◄ 40% – 60% ►` | `λH 1.22 – λA 1.81` (`3.03g`) | `1X2: 25.5% / 23.3% / 51.3%` (`3.75 / 3.6 / 1.95`) | `O2.5: 58.3%` | `BTTS: 60.1%` | `DC 1X: 50.8% (@1.84)` / `X2: 75.4% (@1.26)` | Top 5: `1-1` (10.8%), `1-2` (9.8%), `0-1` (8.3%), `0-2` (8.0%), `2-1` (6.6%).
* **Oracle vNext.5 3-Head Read**: Direction `H 25 [████|▒▒▒▒|▓▓▓▓▓▓▓] A 49 (X 26)` (Winner Confidence: **🟡 50 · Slight Lean**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.92`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:4.8%` `1g:14.6%` `2g:22.2%` `3g:22.4%` `4g:17.0%` `5+g:19.0%` | Top-3 Consensus: `1-1 (12.2%) | 1-2 (9.4%) | 0-1 (8.9%)` (Agreement `97/100`).
* **Full Institutional Read**: **Major Elo chasm (`215` pts to Rennes)**. Coherent projection lands on **`1-2`** (`1X 50.8%`, `X2 75.4%`).

---

### 6. Le Mans vs Lyon (`03 Jan 2027, 15:00 UTC`) — *Routine Match*
* **Elo & Momentum**: **Le Mans `1502.3` (`+24.6` over 5g)** vs **Lyon `1620.4` (`-28.2` over 5g)** (`-118.0` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Le Mans**: `DWWDL` (`8/15` pts, **`6 GF / 6 GA`**, `O2.5` in `2/5`, `BTTS` in `3/5`) — *W 2-1 vs Lille (29 Nov) | D 0-0 @ Paris FC (06 Dec) | L 0-2 @ Le Havre (13 Dec)*.
  * **Lyon**: `WLLWL` (`6/15` pts, **`6 GF / 8 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *L 1-3 vs Monaco (30 Nov) | W 2-1 @ Troyes (07 Dec) | L 1-2 vs Marseille (14 Dec)*.
* **Model Profile**: Threat `◄ 40% – 60% ►` | `λH 1.04 – λA 1.58` (`2.62g`) | `1X2: 24.6% / 25.5% / 49.8%` (`3.9 / 3.4 / 2.0`) | `O2.5: 48.7%` | `BTTS: 52.4%` | `DC 1X: 52.0% (@1.82)` / `X2: 76.3% (@1.26)` | Top 5: `1-1` (12.2%), `0-1` (11.0%), `1-2` (9.6%), `0-2` (9.2%), `0-0` (7.7%).
* **Oracle vNext.5 3-Head Read**: Direction `H 24 [████|▒▒▒▒|▓▓▓▓▓▓▓] A 48 (X 28)` (Winner Confidence: **🟡 43 · Slight Lean**) | Pure Goal Outlook: **Likely `2g`** (🟡 60% (3/5) | Target `2.56`, `±0.88`, Range `2-4g`) | Goal Matrix: `0g:7.2%` `1g:19.0%` `2g:24.9%` `3g:21.8%` `4g:14.4%` `5+g:12.7%` | Top-3 Consensus: `1-1 (13.7%) | 0-1 (11.6%) | 1-2 (9.1%)` (Agreement `96/100`).
* **Full Institutional Read**: **Strong momentum swing to Le Mans** (`+24.6` vs `-28.2` Elo). Coherent projection lands on **`1-1`** (`1X 52.0%`, `X2 76.3%`).

---

### 7. Paris FC vs Le Havre (`03 Jan 2027, 17:15 UTC`) — *Heavy Favorite*
* **Elo & Momentum**: **Paris FC `1574.7` (`-0.3` over 5g)** vs **Le Havre `1461.2` (`+8.8` over 5g)** (`+113.4` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Paris FC**: `WWLDL` (`7/15` pts, **`5 GF / 3 GA`**, `O2.5` in `1/5`, `BTTS` in `0/5`) — *L 0-1 @ Brest (28 Nov) | D 0-0 vs Le Mans (06 Dec) | L 0-2 @ PSG (13 Dec)*.
  * **Le Havre**: `LLLWW` (`6/15` pts, **`7 GF / 11 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *L 0-2 vs Lorient (09 Nov) | W 1-0 @ Lens (06 Dec) | W 2-0 vs Le Mans (13 Dec)*.
* **Model Profile**: Threat `◄ 76% – 24% ►` | `λH 2.41 – λA 0.78` (`3.19g`) | `1X2: 73.9% / 16.2% / 9.9%` (`1.33 / 5.25 / 9.0`) | `O2.5: 61.4%` | `BTTS: 50.4%` | `DC 1X: 90.4% (@1.07)` / `X2: 28.9% (@3.32)` | Top 5: `2-0` (12.1%), `3-0` (9.7%), `1-0` (9.6%), `2-1` (9.5%), `1-1` (7.7%).
* **Oracle vNext.5 3-Head Read**: Direction `H 71 [███████████|▒▒▒|▓] A 10 (X 19)` (Winner Confidence: **🔥 100 · Strong Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.99`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:4.2%` `1g:13.3%` `2g:21.1%` `3g:22.3%` `4g:17.7%` `5+g:21.5%` | Top-3 Consensus: `2-0 (10.6%) | 1-0 (10.3%) | 3-0 (9.9%)` (Agreement `98/100`).
* **Full Institutional Read**: High-tempo profile (`3.19g`, `O2.5 61.4%`, `BTTS 50.4%`). Coherent projection lands on **`2-1`** (`1X 90.4%`, `X2 28.9%`).

---

### 8. Lille vs Strasbourg (`03 Jan 2027, 17:15 UTC`) — *Routine Match*
* **Elo & Momentum**: **Lille `1655.3` (`-14.6` over 5g)** vs **Strasbourg `1546.9` (`-37.2` over 5g)** (`+108.4` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Lille**: `WWLDL` (`7/15` pts, **`5 GF / 6 GA`**, `O2.5` in `2/5`, `BTTS` in `3/5`) — *L 1-2 @ Le Mans (29 Nov) | D 1-1 vs Auxerre (06 Dec) | L 0-2 @ Lorient (14 Dec)*.
  * **Strasbourg**: `LWLLL` (`3/15` pts, **`6 GF / 10 GA`**, `O2.5` in `3/5`, `BTTS` in `2/5`) — *L 1-3 @ Toulouse (07 Nov) | L 0-2 vs Lorient (06 Dec) | L 0-1 @ Angers (13 Dec)*.
* **Model Profile**: Threat `◄ 61% – 39% ►` | `λH 1.60 – λA 1.03` (`2.63g`) | `1X2: 50.6% / 25.3% / 24.1%` (`1.92 / 3.6 / 4.0`) | `O2.5: 48.8%` | `BTTS: 52.5%` | `DC 1X: 76.7% (@1.25)` / `X2: 51.4% (@1.91)` | Top 5: `1-1` (12.1%), `1-0` (11.0%), `2-1` (9.6%), `2-0` (9.3%), `0-0` (7.6%).
* **Oracle vNext.5 3-Head Read**: Direction `H 49 [███████|▒▒▒▒|▓▓▓▓] A 23 (X 28)` (Winner Confidence: **🟡 44 · Slight Lean**) | Pure Goal Outlook: **Likely `3g`** (🟡 60% (3/5) | Target `2.56`, `±0.88`, Range `2-4g`) | Goal Matrix: `0g:7.2%` `1g:19.0%` `2g:24.9%` `3g:21.9%` `4g:14.4%` `5+g:12.7%` | Top-3 Consensus: `1-1 (13.6%) | 1-0 (11.7%) | 2-1 (9.2%)` (Agreement `97/100`).
* **Full Institutional Read**: Balanced tactical profile (`61%–39%` threat, `2.63g` expected). Coherent projection lands on **`1-1`** (`1X 76.7%`, `X2 51.4%`).

---

### 9. Lens vs PSG (`03 Jan 2027, 20:45 UTC`) — *Goal-Fest Alert*
* **Elo & Momentum**: **Lens `1655.6` (`-22.0` over 5g)** vs **PSG `1825.6` (`+17.4` over 5g)** (`-170.0` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Lens**: `LLWLW` (`6/15` pts, **`8 GF / 7 GA`**, `O2.5` in `3/5`, `BTTS` in `3/5`) — *W 5-2 @ Angers (29 Nov) | L 0-1 vs Le Havre (06 Dec) | W 2-1 @ Nice (13 Dec)*.
  * **PSG**: `WWWWW` (`15/15` pts, **`12 GF / 1 GA`**, `O2.5` in `1/5`, `BTTS` in `1/5`) — *W 2-0 vs Lorient (29 Nov) | W 2-0 @ Toulouse (05 Dec) | W 2-0 vs Paris FC (13 Dec)*.
* **Model Profile**: Threat `◄ 34% – 66% ►` | `λH 1.16 – λA 2.26` (`3.42g`) | `1X2: 18.2% / 19.3% / 62.4%` (`4.95 / 4.6 / 1.59`) | `O2.5: 65.3%` | `BTTS: 62.4%` | `DC 1X: 40.0% (@2.4)` / `X2: 82.5% (@1.18)` | Top 5: `1-2` (9.8%), `1-1` (8.6%), `0-2` (8.5%), `1-3` (7.4%), `0-1` (7.0%).
* **Oracle vNext.5 3-Head Read**: Direction `H 18 [███|▒▒▒|▓▓▓▓▓▓▓▓▓] A 60 (X 22)` (Winner Confidence: **🔥 82 · Strong Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 80% (4/5) | Target `3.31`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:3.5%` `1g:11.6%` `2g:19.6%` `3g:21.9%` `4g:18.5%` `5+g:24.9%` | Top-3 Consensus: `1-1 (10.2%) | 1-2 (9.8%) | 0-1 (7.9%)` (Agreement `98/100`).
* **Full Institutional Read**: **Major Elo chasm (`170` pts to PSG)**. High-tempo profile (`3.42g`, `O2.5 65.3%`, `BTTS 62.4%`). Coherent projection lands on **`1-2`** (`1X 40.0%`, `X2 82.5%`).

---

## Director's Final Matchday Takeaways
1. **Fastest Tempo / Fireworks Watch**: **Lens vs PSG** (`3.42g`, `O2.5 65.3%`, Score **`1-2`**).
2. **Tightest / Lowest-Scoring Grind**: **Lorient vs Auxerre** (`2.49g`, `Under 2.5 54.8%`, Score **`2-0`**).
3. **Top BTTS Yes Read**: **Lens vs PSG** (`BTTS 62.4%`, Score **`1-2`**).
