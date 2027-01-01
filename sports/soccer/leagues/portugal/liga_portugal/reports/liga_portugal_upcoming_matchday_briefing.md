# ⚽ Portugal Liga Portugal — Upcoming Matchday Briefing (02 Jan 2027 – 03 Jan 2027)
**Sources**: [`soccer_upcoming.csv`](file:///D:/Project/Desk/sports/soccer/data/soccer_upcoming.csv) + [`liga_portugal_clean.csv`](file:///D:/Project/Desk/sports/soccer/leagues/portugal/liga_portugal/data/liga_portugal_clean.csv) (`1,428` pure matches through `31 Dec 2026`)  
**Engine**: ⭐ Oracle vNext.4 — Forward-Coherent DIBP-MLE (`scale_h=1.017`, `scale_a=1.043`, `ρ=+0.100`, `δ_diag=+0.050`) + Marginal-Consistent L2 Bayes Decoding + **Live Elo & 5-Match Momentum Layer**  
**Capital Status**: `CAPITAL PROTECTED (0 Active Streams — Failed 3/3 Val Folds @ EV>=5%)` (Holdout Brier vs Closing Bet365: `OU2.5 -12.3 bps`, `BTTS +5.6 bps`) | **Fixtures**: `3`

---

## Executive Matchday Matrix (Elo + Momentum + Oracle Engine)

| Kickoff (UTC) | Match | Live Elo (`H vs A`) | 5g Elo Δ (`H / A`) | Last-5 Form (`H / A`) | Attack Threat | Tempo / O2.5 | BTTS Yes | Oracle Score & Read |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `02 Jan 2027 21:30` | **Sporting CP vs Santa Clara** | `1809 vs 1531` | `-7.4 / -7.9` ⚖️ | `WLWWL / LWLDW` | `◄ 78% – 22% ►` | `3.07g` (`59.0%`) | `49.1%` | **`3-0`** / **Heavy Home Edge (`3-0`)** |
| `03 Jan 2027 16:30` | **Moreirense vs Academico Viseu** | `1466 vs 1475` | `-20.3 / -35.2` ⚠️ | `LLLDD / LLLDL` | `◄ 50% – 50% ►` | `2.59g` (`47.7%`) | `52.5%` | **`1-1`** / **Coin-Flip — BTTS Watch (`1-1`)** |
| `03 Jan 2027 21:30` | **Vitoria Guimaraes vs Rio Ave** | `1498 vs 1426` | `-0.4 / +12.9` ⚖️ | `LDDWD / LLDWD` | `◄ 69% – 31% ►` | `2.97g` (`56.4%`) | `54.2%` | **`2-1`** / **Directional Edge (`2-1`)** |

---

## Match-by-Match Institutional Deep Read

### 1. Sporting CP vs Santa Clara (`02 Jan 2027, 21:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **Sporting CP `1808.6` (`-7.4` over 5g)** vs **Santa Clara `1531.2` (`-7.9` over 5g)** (`+277.4` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Sporting CP**: `WLWWL` (`9/15` pts, **`9 GF / 6 GA`**, `O2.5` in `3/5`, `BTTS` in `2/5`) — *W 4-0 @ Gil Vicente (13 Dec) | W 3-1 vs Estoril (23 Dec) | L 1-3 @ Benfica (30 Dec)*.
  * **Santa Clara**: `LWLDW` (`7/15` pts, **`8 GF / 5 GA`**, `O2.5` in `2/5`, `BTTS` in `2/5`) — *L 0-2 @ Estoril (13 Dec) | D 1-1 vs Vitoria Guimaraes (21 Dec) | W 4-0 vs Estrela (28 Dec)*.
* **Model Profile**: Threat `◄ 78% – 22% ►` | `λH 2.38 – λA 0.69` (`3.07g`) | `1X2: 72.0% / 18.8% / 9.2%` (`1.3 / 4.75 / 9.5`) | `O2.5: 59.0%` | `BTTS: 49.1%` | `DC 1X: 88.8% (@1.07)` / `X2: 31.1% (@3.25)` | Top 5: `2-0` (12.5%), `1-0` (11.2%), `3-0` (9.9%), `1-1` (8.9%), `2-1` (8.6%).
* **Oracle vNext.5 3-Head Read**: Direction `H 69 [██████████|▒▒▒|▓▓] A 11 (X 20)` (Winner Confidence: **🔥 100 · Strong Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.82`, `±0.91`, Range `2-4g`) | Goal Matrix: `0g:4.7%` `1g:14.3%` `2g:21.9%` `3g:22.4%` `4g:17.1%` `5+g:19.5%` | Top-3 Consensus: `2-0 (11.3%) | 1-0 (10.3%) | 3-0 (9.7%)` (Agreement `99/100`).
* **Full Institutional Read**: **Major Elo chasm (`277` pts to Sporting CP)**. Coherent projection lands on **`3-0`** (`1X 88.8%`, `X2 31.1%`).

---

### 2. Moreirense vs Academico Viseu (`03 Jan 2027, 16:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **Moreirense `1465.6` (`-20.3` over 5g)** vs **Academico Viseu `1474.7` (`-35.2` over 5g)** (`-9.1` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Moreirense**: `LLLDD` (`2/15` pts, **`5 GF / 10 GA`**, `O2.5` in `2/5`, `BTTS` in `3/5`) — *L 2-4 @ Alverca (08 Dec) | D 2-2 vs Famalicao (14 Dec) | D 1-1 @ Nacional (21 Dec)*.
  * **Academico Viseu**: `LLLDL` (`1/15` pts, **`5 GF / 10 GA`**, `O2.5` in `3/5`, `BTTS` in `4/5`) — *L 1-3 @ Famalicao (07 Dec) | D 1-1 vs Arouca (12 Dec) | L 2-3 @ Braga (23 Dec)*.
* **Model Profile**: Threat `◄ 50% – 50% ►` | `λH 1.30 – λA 1.29` (`2.59g`) | `1X2: 36.4% / 27.7% / 35.9%` (`2.55 / 3.2 / 2.7`) | `O2.5: 47.7%` | `BTTS: 52.5%` | `DC 1X: 64.1% (@1.43)` / `X2: 63.6% (@1.48)` | Top 5: `1-1` (13.1%), `1-0` (10.5%), `0-1` (10.4%), `2-1` (7.8%), `1-2` (7.7%).
* **Oracle vNext.5 3-Head Read**: Direction `H 36 [█████|▒▒▒▒|▓▓▓▓▓▓] A 36 (X 28)` (Winner Confidence: **🔴 1 · Coin-Flip**) | Pure Goal Outlook: **Likely `2g`** (🟢 80% (4/5) | Target `2.36`, `±0.88`, Range `1-3g`) | Goal Matrix: `0g:7.5%` `1g:19.5%` `2g:25.2%` `3g:21.7%` `4g:14.0%` `5+g:12.0%` | Top-3 Consensus: `1-1 (12.9%) | 1-0 (9.8%) | 0-1 (9.7%)` (Agreement `99/100`).
* **Full Institutional Read**: Balanced tactical profile (`50%–50%` threat, `2.59g` expected). Coherent projection lands on **`1-1`** (`1X 64.1%`, `X2 63.6%`).

---

### 3. Vitoria Guimaraes vs Rio Ave (`03 Jan 2027, 21:30 UTC`) — *Routine Match*
* **Elo & Momentum**: **Vitoria Guimaraes `1498.5` (`-0.4` over 5g)** vs **Rio Ave `1426.1` (`+12.9` over 5g)** (`+72.4` Elo diff).
* **Recent Form (Last 5 & Last 3)**:
  * **Vitoria Guimaraes**: `LDDWD` (`6/15` pts, **`4 GF / 5 GA`**, `O2.5` in `1/5`, `BTTS` in `3/5`) — *D 0-0 @ Estoril (07 Dec) | W 2-1 vs Alverca (14 Dec) | D 1-1 @ Santa Clara (21 Dec)*.
  * **Rio Ave**: `LLDWD` (`5/15` pts, **`4 GF / 5 GA`**, `O2.5` in `2/5`, `BTTS` in `3/5`) — *D 0-0 @ Arouca (29 Nov) | W 2-1 @ Maritimo (13 Dec) | D 1-1 vs Benfica (22 Dec)*.
* **Model Profile**: Threat `◄ 69% – 31% ►` | `λH 2.05 – λA 0.92` (`2.97g`) | `1X2: 61.3% / 22.6% / 16.2%` (`1.52 / 4.2 / 5.55`) | `O2.5: 56.4%` | `BTTS: 54.2%` | `DC 1X: 82.1% (@1.13)` / `X2: 41.1% (@2.45)` | Top 5: `1-0` (10.9%), `1-1` (10.6%), `2-0` (10.2%), `2-1` (9.4%), `3-0` (7.0%).
* **Oracle vNext.5 3-Head Read**: Direction `H 59 [█████████|▒▒▒|▓▓▓] A 18 (X 23)` (Winner Confidence: **🔥 78 · Strong Fav**) | Pure Goal Outlook: **Likely `3g`** (🟢 100% (5/5) | Target `2.74`, `±0.90`, Range `2-4g`) | Goal Matrix: `0g:5.3%` `1g:15.5%` `2g:22.8%` `3g:22.4%` `4g:16.5%` `5+g:17.6%` | Top-3 Consensus: `1-1 (10.7%) | 1-0 (10.1%) | 2-1 (9.8%)` (Agreement `99/100`).
* **Full Institutional Read**: Balanced tactical profile (`69%–31%` threat, `2.97g` expected). Coherent projection lands on **`2-1`** (`1X 82.1%`, `X2 41.1%`).

---

## Director's Final Matchday Takeaways
1. **Fastest Tempo / Fireworks Watch**: **Sporting CP vs Santa Clara** (`3.07g`, `O2.5 59.0%`, Score **`3-0`**).
2. **Tightest / Lowest-Scoring Grind**: **Moreirense vs Academico Viseu** (`2.59g`, `Under 2.5 52.3%`, Score **`1-1`**).
3. **Top BTTS Yes Read**: **Vitoria Guimaraes vs Rio Ave** (`BTTS 54.2%`, Score **`2-1`**).
