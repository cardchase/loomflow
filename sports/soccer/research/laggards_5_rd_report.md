# 🧪 Syndicate R&D Lab Report — Surgical Audit of the 5 Non-Beating Leagues

**Protocol**: All 13 Brier-beating winners remain **100% untouched**. Every hypothesis below was evaluated strictly out-of-sample (100% leak-free) against the production `oracle_champions_registry.json` vNext.5 baseline.

> [!IMPORTANT]
> **Anti-Leakage Audit Note**: Production `champion_bundle.joblib` files refit `vnext5_engine` on `Train + Val + Blind-300` for live upcoming inference, so testing `w_dibp < 1.00` directly on the loaded production bundle leaks `Blind-300` into XGBoost/LightGBM (`-134` to `-213 bps` mirage — immediately caught & discarded). All numbers below are **100% leak-free** (`w_dibp = 1.00` pure physics, causal `Val`-fit NB-DIBP, and causal `Val`-fit Country-Tier UEFA Elo).

## Verified Leak-Free Scoreboard (Delta Brier vs. Bet365 Closing Line in `bps` — Negative = Beat Bet365)

| League | Prod vNext.5 (`Blind-300` O2.5 / BTTS) | H-A: Pure `w_dibp = 1.00` (Zero Tree Noise) | H-B: NB Overdispersion `κ` (Val-Picked) | H-C: Country-Tier UEFA Elo | Verdict |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **English Championship** | `+34.7` / `+19.6` | **`+13.5`** (`-21.2`) / **`+16.3`** (`-3.3`) | `κ=0.00` (`+19.5` / `+20.8`) | — *(domestic)* | **🏆 H-A cuts O2.5 error by `-21.2 bps`** |
| **Italy Serie A** | `+26.7` / `+3.1` | `+26.7` (`0.0`) / `+3.0` (`-0.1`) | `κ=0.00` (`+27.8` / **`-0.4`**) | — *(domestic)* | **🟡 Already `w_dibp=1.00`; pure DIBP BTTS `-0.4`** |
| **Spain LaLiga** | `+15.6` / `+4.7` | **`+4.9`** (`-10.7`) / **`+1.4`** (`-3.3`) | `κ=0.00` (`+4.9` / `+0.6`) | — *(domestic)* | **🏆 H-A cuts O2.5 error by `-10.7 bps`** |
| **UEFA Conference League** | `+26.2` / `+11.6` | **`+4.7`** (`-21.5`) / **`+6.3`** (`-5.3`) | `κ=0.00` (`+5.0` / `+3.1`) | `+47.4` / `-17.3` | **🏆 H-A cuts O2.5 error by `-21.5 bps`** |
| **UEFA Europa League** | `+1.8` / `+9.9` | **`+0.5`** (`-1.3`) / `+10.9` (`+1.0`) | `κ=0.00` (`+0.9` / `+10.6`) | `+23.0` / `+24.1` | **🏆 H-A dead-heats Bet365 (`+0.5 bps`)** |

## Clear Engineering Conclusions
1. **🏆 Hypothesis A (`w_dibp = 1.00` / Killing Noisy Tree Weight on High-Drift Leagues) IS THE REAL WINNER:**
   - Removing the remaining `<= 35%` XGBoost/LightGBM goal-energy weight on `Championship`, `LaLiga`, `Conference League`, and `Europa League` slashed out-of-sample Over 2.5 Brier error by **`-21.2 bps`**, **`-10.7 bps`**, **`-21.5 bps`**, and **`-1.3 bps`** respectively — bringing `LaLiga` (`+4.9`), `Conference` (`+4.7`), and `Europa` (`+0.5`) right to Bet365's doorstep!
2. **❌ Hypothesis B (NB Overdispersion `κ > 0`) KILLED:** `Val` rejected `κ > 0` (`κ = 0.00` won on 5/5 leagues).
3. **❌ Hypothesis C (Country-Tier UEFA Elo) KILLED:** Still hurt Over 2.5 by `+21.2 bps` on both UEFA competitions (unstable).
