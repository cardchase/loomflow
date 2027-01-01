"""
sports/soccer/scripts/rolling_daily_sync.py
========================================================================================
Shadow-Block-Proof One-Go Rolling Daily Sync (`-back` History + `Today` Split + `+ahead` Upcoming)
========================================================================================
Single-session Playwright orchestrator that keeps BOTH `soccer_historical.csv` AND
`soccer_upcoming.csv` synchronized in ONE pass while minimizing OddsPortal page opens:

  1. Loads 3 In-Memory URL Skip Sets BEFORE opening a single match tab:
     - `seen_hist_urls`: all 1.26M+ URLs in `soccer_historical.csv` (+ staged sync rows)
     - `upcoming_cache`: existing rows in `soccer_upcoming.csv` + scrape timestamps
       (`soccer_upcoming_cache_meta.json`) -> reuses fresh deep odds (< `--refresh-hours`)
       without re-opening match pages!
     - `ignored_urls`: dead/postponed/unparseable URLs (`soccer_rolling_ignored_urls.json`,
       7-day TTL) so broken links are never revisited.
  2. Walks the rolling window in ONE browser session:
     - Past days (`-back`..-1): harvests finished URLs -> subtracts `seen_hist_urls` -> Historical Queue.
     - Today (`Day 0`): parses `/football/` ONCE and splits completed matches -> Historical Queue
       and unplayed fixtures -> Upcoming Queue.
     - Future days (`+1`..`+ahead`): harvests upcoming fixtures -> reuses fresh cached deep odds
       and queues ONLY brand-new or stale (`> --refresh-hours`) matches for deep scraping.
  3. Executes strictly sequentially (zero concurrent scrapers):
     - Stage A: Scrape Historical Queue -> atomic merge into `soccer_historical.csv` ->
       run `settle_predictions_ledger.py` (updates `oracle_live_audit_scorecard.xlsx`).
     - Stage B: Scrape ONLY new/stale Upcoming deep markets -> merge with fresh cached rows
       (pruning finished matches) -> save `soccer_upcoming.csv` -> run
       `predict_all_upcoming_universe.py` & `predict_marquee_upcoming_master.py`.
     - Stage C (optional `--with-nba`): runs `update_nba_history.py` after soccer finishes.

Usage:
  python sports/soccer/scripts/rolling_daily_sync.py --back 2 --ahead 3 --workers 5
  python sports/soccer/scripts/rolling_daily_sync.py --back 2 --ahead 3 --dry-run
  python sports/soccer/scripts/rolling_daily_sync.py --back 2 --ahead 3 --workers 5 --with-nba
========================================================================================
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

import polars as pl
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        pass

SCRIPT_DIR = Path(__file__).resolve().parent
SOCCER_DIR = SCRIPT_DIR.parent
ROOT_DIR = SOCCER_DIR.parent.parent
DATA_DIR = SOCCER_DIR / "data"

for p_str in (str(ROOT_DIR), str(SCRIPT_DIR)):
    if p_str not in sys.path:
        sys.path.insert(0, p_str)

from heal_corrupt_odds import BLOCKED_AD_DOMAINS, TAB_RECYCLE_EVERY
from soccer_historical import validate_and_sanitize_odds
from soccer_upcoming import (
    DEFAULT_OUTPUT_CSV as DEFAULT_UPCOMING_CSV,
    HEADERS as UPCOMING_HEADERS,
    SoccerUpcomingScraper,
)
from sync_latest_soccer_historical import LatestSoccerSyncer, is_other_writer_running
from sports.soccer.engine.competition_registry import resolve_competition

UPCOMING_CACHE_META = DATA_DIR / "soccer_upcoming_cache_meta.json"
IGNORED_URLS_CACHE = DATA_DIR / "soccer_rolling_ignored_urls.json"
IGNORED_TTL_SECONDS = 7 * 24 * 3600


def log(msg: str) -> None:
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] [RollingSync] {msg}", flush=True)


def _load_json_dict(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_json_dict(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def load_ignored_urls() -> Dict[str, float]:
    raw = _load_json_dict(IGNORED_URLS_CACHE)
    now = time.time()
    return {u: float(ts) for u, ts in raw.items() if isinstance(ts, (int, float)) and (now - float(ts)) < IGNORED_TTL_SECONDS}


def load_existing_upcoming_cache(upcoming_csv: Path, refresh_hours: float) -> Tuple[Dict[str, Dict[str, Any]], Set[str]]:
    """
    Loads existing rows from `soccer_upcoming.csv` and returns:
      - `existing_rows`: {URL: row_dict}
      - `fresh_urls`: URLs scraped within `refresh_hours` with valid deep odds (safe to reuse!)
    """
    existing_rows: Dict[str, Dict[str, Any]] = {}
    fresh_urls: Set[str] = set()
    if not upcoming_csv.exists() or upcoming_csv.stat().st_size == 0:
        return existing_rows, fresh_urls

    meta = _load_json_dict(UPCOMING_CACHE_META)
    file_mtime = upcoming_csv.stat().st_mtime
    now = time.time()
    max_age_s = max(0.0, refresh_hours) * 3600.0

    try:
        schema = {
            h: pl.Utf8 if h in [
                "Date", "Time", "Country", "Competition", "Season", "HomeTeam", "AwayTeam",
                "Match_Status", "URL", "Match_Winner_Final", "Is_Knockout", "Went_To_ET",
            ] else pl.Float64 for h in UPCOMING_HEADERS
        }
        df = pl.read_csv(upcoming_csv, schema_overrides=schema, ignore_errors=True)
        for row in df.to_dicts():
            u = row.get("URL")
            if not u:
                continue
            existing_rows[u] = row
            ts = float(meta.get(u, file_mtime))
            has_deep = (row.get("OU25_Over") is not None) or (row.get("BTTS_Yes") is not None) or (row.get("FT_HomeOdds") is not None)
            if has_deep and (now - ts) <= max_age_s:
                fresh_urls.add(u)
    except Exception as e:
        log(f"Notice reading existing upcoming CSV cache: {e}")
    return existing_rows, fresh_urls


async def harvest_today_finished_urls(page, known_urls: Set[str]) -> List[str]:
    """
    Extracts already-finished match URLs from OddsPortal's `/football/` Today page
    (matches that already have a final score displayed and are not yet in `soccer_historical.csv`).
    """
    links = await page.evaluate(r"""() => {
        let out = [];
        let seen = new Set();
        let anchors = Array.from(document.querySelectorAll('a[href*="/football/"]'));
        for (let a of anchors) {
            let raw = (a.href || '').split('?')[0];
            let href = raw.includes('/h2h/') ? raw.replace(/:[^/]*$/, '') : raw.split('#')[0];
            if (!href || seen.has(href)) continue;
            if (href.includes('/results') || href.includes('/standings') || href.includes('/outrights') || href.includes('/user/')) continue;
            if (!(href.includes('/h2h/') || /-[a-zA-Z0-9]{8}\/?$/.test(href))) continue;
            let row = a.closest('div.eventRow, div.flex.w-full, div[data-testid], tr') || a.parentElement;
            let txt = row ? (row.innerText || '') : '';
            if (/\b(Postp\.|Canc\.|Aband\.|Awarded)\b/i.test(txt)) continue;
            // Detect completed scorelines (e.g. "2\n–\n1" or "2 - 1" or "FT" without live minute tick)
            let isLive = /\b(\d{1,3}'|HT|Half Time|Live)\b/i.test(txt);
            let hasScore = /\b\d{1,2}\s*[-–:]\s*\d{1,2}\b/.test(txt) && !/^\d{2}:\d{2}$/.test(txt.trim());
            let hasFT = /\b(FT|Fin\.|After Pen\.|AET)\b/i.test(txt);
            if ((hasFT || (hasScore && !isLive)) && !/\b\d{2}:\d{2}\b/.test(txt.split('\n')[0] || '')) {
                seen.add(href);
                out.push(href);
            }
        }
        return out;
    }""")
    return [u for u in links if u not in known_urls]


async def run_rolling_sync(
    back_days: int = 2,
    ahead_days: int = 3,
    workers: int = 5,
    refresh_hours: float = 6.0,
    force_refresh: bool = False,
    dry_run: bool = False,
    skip_predict: bool = False,
    skip_retrain: bool = False,
    with_nba: bool = False,
    headless: bool = True,
) -> None:
    t0 = time.perf_counter()
    blocker = is_other_writer_running()
    if blocker and not dry_run:
        log(f"⛔ ABORTED: `{blocker}` is currently running! Never run concurrent OddsPortal scrapers.")
        sys.exit(1)

    log("=" * 88)
    log(f"🔄 ONE-GO ROLLING DAILY SYNC | Back: -{back_days}d | Today Split | Ahead: +{ahead_days}d")
    log(f"   Workers: {workers} | Refresh Cache TTL: {refresh_hours:.1f}h | Dry-Run: {dry_run} | With NBA: {with_nba}")
    log("=" * 88)

    # 1. Load all 3 URL Skip Sets in RAM before opening Playwright
    syncer = LatestSoccerSyncer(max_workers=workers, headless=headless)
    syncer.load_staging()
    master_meta = syncer._safe_read_master_url_meta()
    syncer._master_url_meta = master_meta
    master_urls = set(master_meta.keys())
    ignored_map = load_ignored_urls()
    known_hist_urls = master_urls | syncer.attempted_urls | set(ignored_map.keys())

    upcoming_csv = Path(DEFAULT_UPCOMING_CSV)
    existing_up_rows, fresh_up_urls = load_existing_upcoming_cache(
        upcoming_csv, refresh_hours=0.0 if force_refresh else refresh_hours
    )

    log(f"📚 Master Historical URLs  : {len(master_urls):,} (+ {len(syncer.synced_rows_map):,} staged)")
    log(f"🗂️  Upcoming Cache URLs    : {len(existing_up_rows):,} ({len(fresh_up_urls):,} fresh <= {refresh_hours:.1f}h — will skip re-opening!)")
    log(f"🚫 Ignored Dead-URL Cache  : {len(ignored_map):,} (7-day TTL)")

    upcoming_scraper = SoccerUpcomingScraper(
        days=ahead_days + 1,
        output_csv=str(upcoming_csv),
        deep_scrape=True,
        concurrency=workers,
        headless=headless,
    )

    hist_queue: List[str] = []
    hist_seen: Set[str] = set()
    upcoming_harvested: List[Dict[str, Any]] = []
    upcoming_seen: Set[str] = set()

    async with async_playwright() as p:
        browser_args = ["--no-sandbox", "--disable-setuid-sandbox", "--disable-gpu"]
        browser_args.append("--headless=new" if headless else "--start-maximized")
        browser = await p.chromium.launch(headless=headless, args=browser_args)
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="en-US",
            extra_http_headers={"Accept-Language": "en-US,en;q=0.9"},
        )
        upcoming_scraper.setup_popunder_killer(context)

        async def block_heavy(route):
            try:
                req = route.request
                if req.resource_type in ("image", "media", "font"):
                    await route.abort()
                    return
                if any(dom in req.url.lower() for dom in BLOCKED_AD_DOMAINS):
                    await route.abort()
                    return
                await route.continue_()
            except Exception:
                pass

        await context.route("**/*", block_heavy)

        # Phase 1A: Harvest Past Days (-back..-1) via LatestResultsSyncer
        if back_days > 0:
            past_urls = await syncer.harvest_urls_by_date(context, days=back_days, known_urls=known_hist_urls)
            for u in past_urls:
                if u not in hist_seen:
                    hist_seen.add(u)
                    hist_queue.append(u)

        # Phase 1B: Walk Today (Day 0 Split) + Future Days (+1..+ahead) in ONE single page tab
        page = await context.new_page()
        await Stealth().apply_stealth_async(page)
        await upcoming_scraper.setup_nextgames_429_guard(page)

        today = datetime.now()
        forward_targets: List[Tuple[int, datetime, str]] = [
            (0, today, "https://www.oddsportal.com/football/"),
        ]
        if ahead_days >= 1:
            forward_targets.append((1, today + timedelta(days=1), "https://www.oddsportal.com/football/tomorrow/"))
        for d in range(2, ahead_days + 1):
            d_obj = today + timedelta(days=d)
            forward_targets.append((d, d_obj, f"https://www.oddsportal.com/football/{d_obj.strftime('%Y-%m-%d')}/"))

        for day_offset, target_dt, target_url in forward_targets:
            tag = "TODAY (Split)" if day_offset == 0 else f"DAY +{day_offset}"
            log(f"📅 Scanning [{tag}]: {target_url} ({target_dt.strftime('%d %b %Y')})")
            try:
                await page.goto(target_url, wait_until="domcontentloaded", timeout=35000)
                await page.wait_for_timeout(2500)
                await upcoming_scraper.accept_cookies(page)
                day_res = await upcoming_scraper.extract_day_overview_matches(page, target_dt)

                # On Today, also capture already-completed matches into Historical Queue!
                if day_offset == 0:
                    today_fin = await harvest_today_finished_urls(page, known_hist_urls | hist_seen)
                    for u in today_fin:
                        hist_seen.add(u)
                        hist_queue.append(u)
                    log(f"   → Today Hybrid Split: +{len(today_fin)} newly completed -> Historical Queue")

                added_up = 0
                for row in day_res.get("rows", []):
                    u = row.get("URL")
                    if not u or u in upcoming_seen or u in known_hist_urls or u in hist_seen:
                        continue
                    upcoming_seen.add(u)
                    upcoming_harvested.append(row)
                    added_up += 1
                log(f"   → [{tag}]: +{added_up} upcoming fixtures harvested (Total upcoming: {len(upcoming_harvested)})")
            except Exception as e:
                log(f"   ⚠️ Error scanning {target_url}: {e}")

        await page.close()

        # Split Upcoming into: (1) Reuse Fresh Cached Odds vs (2) Deep-Scrape Only New/Stale URLs
        reused_upcoming: List[Dict[str, Any]] = []
        deep_queue: List[Dict[str, Any]] = []
        for row in upcoming_harvested:
            u = row["URL"]
            if u in fresh_up_urls and u in existing_up_rows:
                reused_upcoming.append(existing_up_rows[u])
            else:
                deep_queue.append(row)

        log("=" * 88)
        log("📋 ROLLING SYNC EXECUTION PLAN (SHADOW-BLOCK MINIMIZED)")
        log(f"   Historical Queue (Brand-New Finished) : {len(hist_queue):,} page opens")
        log(f"   Upcoming Total Fixtures               : {len(upcoming_harvested):,}")
        log(f"     ├─ Reused Fresh Cache (0 page opens): {len(reused_upcoming):,} ⚡")
        log(f"     └─ Deep-Scrape Needed (New/Stale)   : {len(deep_queue):,} page opens")
        log(f"   Total Page Opens Saved vs Full Crawl  : {len(reused_upcoming):,} upcoming + all known historical!")
        log("=" * 88)

        if dry_run:
            log("🧪 DRY-RUN COMPLETE — zero match pages opened, zero files modified.")
            await browser.close()
            return

        # STAGE A: Scrape Brand-New Finished Matches -> Historical Staging & Atomic Merge
        if hist_queue:
            log(f"🚀 [Stage A] Scraping {len(hist_queue):,} brand-new finished matches ({workers} workers)...")
            next_idx = 0
            idx_lock = asyncio.Lock()
            saved_h = 0
            skipped_h = 0

            async def hist_worker(wid: int):
                nonlocal next_idx, saved_h, skipped_h
                wpage = None
                uses = 0
                try:
                    await asyncio.sleep(wid * 0.25)
                    while True:
                        async with idx_lock:
                            if next_idx >= len(hist_queue):
                                break
                            u = hist_queue[next_idx]
                            next_idx += 1
                        if wpage is None or uses >= TAB_RECYCLE_EVERY:
                            if wpage is not None:
                                try:
                                    await wpage.close()
                                except Exception:
                                    pass
                            wpage = await context.new_page()
                            await Stealth().apply_stealth_async(wpage)
                            uses = 0
                        uses += 1
                        try:
                            res = await syncer.base_scraper.execute_match_engine(wpage, u)
                        except Exception:
                            res = None
                        async with syncer.save_lock:
                            syncer.attempted_urls.add(u)
                            if not res or res.get("_skip") or not res.get("HomeTeam") or not res.get("AwayTeam"):
                                skipped_h += 1
                                ignored_map[u] = time.time()
                            else:
                                cleaned = validate_and_sanitize_odds(res)
                                syncer.synced_rows_map[u] = cleaned
                                syncer._pending_wal.append(cleaned)
                                saved_h += 1
                                if len(syncer._pending_wal) >= 10:
                                    syncer.append_wal_batch()
                finally:
                    if wpage is not None:
                        try:
                            await wpage.close()
                        except Exception:
                            pass

            await asyncio.gather(*[asyncio.create_task(hist_worker(w)) for w in range(workers)])
            syncer.append_wal_batch()
            syncer._write_checkpoint_snapshot(list(syncer.synced_rows_map.values()), sorted(syncer.attempted_urls), clear_wal=True)
            _save_json_dict(IGNORED_URLS_CACHE, ignored_map)
            log(f"✅ [Stage A] Historical scrape done: +{saved_h} new valid | {skipped_h} skipped.")

        # STAGE B: Deep-Scrape ONLY New/Stale Upcoming Matches
        cache_meta = _load_json_dict(UPCOMING_CACHE_META)
        if deep_queue:
            log(f"🚀 [Stage B] Deep-scraping {len(deep_queue):,} new/stale upcoming fixtures ({workers} workers)...")
            sem = asyncio.Semaphore(workers)
            done_u = 0

            async def up_worker(m_row: Dict[str, Any]):
                nonlocal done_u
                async with sem:
                    await asyncio.sleep(0.2)
                    await upcoming_scraper.scrape_match_deep_markets(context, m_row)
                    cache_meta[m_row["URL"]] = time.time()
                    done_u += 1
                    if done_u % 15 == 0 or done_u == len(deep_queue):
                        log(f"   [{done_u}/{len(deep_queue)}] Upcoming deep market extraction progress...")

            await asyncio.gather(*[asyncio.create_task(up_worker(r)) for r in deep_queue], return_exceptions=True)

        await browser.close()

    # Merge Historical into Master SSOT, Settle Live Audit Scorecard & Auto-Retrain Affected Bundles
    affected_league_keys: Set[str] = set()
    if syncer.synced_rows_map:
        for row in syncer.synced_rows_map.values():
            sp = resolve_competition(str(row.get("Country", "")), str(row.get("Competition", "")))
            if sp is not None:
                affected_league_keys.add(sp.league_key)
        syncer.merge_into_master()
        log("📊 Running live audit ledger settlement (settle_predictions_ledger.py)...")
        subprocess.run([sys.executable, str(SCRIPT_DIR / "settle_predictions_ledger.py")], cwd=str(ROOT_DIR), check=False)

        if not skip_retrain and affected_league_keys:
            # Find which affected Green-Tier leagues already have an active serialized bundle
            leagues_dir = SOCCER_DIR / "leagues"
            active_bundles: Set[str] = set()
            for bp in leagues_dir.rglob("models/champion_bundle.joblib"):
                if "archive" in bp.parts:
                    continue
                # Map folder / bundle league_key via competition_registry or parent folder match
                folder_k = bp.parents[1].name
                active_bundles.add(folder_k)
                # Also match country_league keys (e.g. australia_a_league)
                active_bundles.add(f"{bp.parents[2].name}_{folder_k}")
            to_retrain = sorted(
                lk for lk in affected_league_keys
                if lk in active_bundles or any(lk.endswith(f"_{ab}") or ab == lk for ab in active_bundles)
            )
            if to_retrain:
                log(f"🧠 [Auto-Retrain] Refreshing {len(to_retrain)} affected Green-Tier bundle(s) with new results: {', '.join(to_retrain)}")
                for lk in to_retrain:
                    log(f"   🔄 Rebuilding `{lk}` champion_bundle.joblib...")
                    subprocess.run(
                        [sys.executable, "-m", "sports.soccer.engine.vnext2_pipeline", "--league", lk],
                        cwd=str(ROOT_DIR),
                        check=False,
                    )
            else:
                log("🧠 [Auto-Retrain] No onboarded Green-Tier leagues had new results — all bundles already fresh.")

    # Save Combined Upcoming CSV (Reused Fresh + Newly Deep-Scraped) & Run Predictions
    final_upcoming = reused_upcoming + deep_queue
    if final_upcoming:
        upcoming_scraper.save_to_csv(final_upcoming, preview=False)
        # Keep only active URLs in cache meta
        active_set = {r["URL"] for r in final_upcoming if r.get("URL")}
        trimmed_meta = {u: ts for u, ts in cache_meta.items() if u in active_set}
        _save_json_dict(UPCOMING_CACHE_META, trimmed_meta)
        log(f"💾 Saved {len(final_upcoming):,} upcoming fixtures -> {upcoming_csv}")

        if not skip_predict:
            log("⚡ Running Universal & Marquee Upcoming Predictors...")
            subprocess.run([sys.executable, str(SCRIPT_DIR / "predict_all_upcoming_universe.py")], cwd=str(ROOT_DIR), check=False)
            subprocess.run([sys.executable, str(SCRIPT_DIR / "predict_marquee_upcoming_master.py")], cwd=str(ROOT_DIR), check=False)

    # Optional Stage C: Sequential NBA History Sync (zero parallel OddsPortal hits!)
    if with_nba:
        nba_script = ROOT_DIR / "sports" / "basketball" / "nba" / "scripts" / "update_nba_history.py"
        if nba_script.exists():
            log("🏀 [Stage C] Running sequential NBA history updater...")
            subprocess.run([sys.executable, str(nba_script), "--max-workers", str(workers)], cwd=str(ROOT_DIR), check=False)

    log(f"🏁 ONE-GO ROLLING SYNC FINISHED in {time.perf_counter() - t0:.1f}s!")


def main() -> None:
    parser = argparse.ArgumentParser(description="Shadow-Block-Proof One-Go Rolling Daily Sync")
    parser.add_argument("--back", type=int, default=2, help="Past days to scan for finished matches (default: 2)")
    parser.add_argument("--ahead", type=int, default=3, help="Future days after today to scan for upcoming fixtures (default: 3)")
    parser.add_argument("--workers", type=int, default=5, help="Concurrent Playwright tabs (default: 5)")
    parser.add_argument("--refresh-hours", type=float, default=6.0, help="Reuse cached upcoming deep odds newer than N hours (default: 6.0)")
    parser.add_argument("--force-refresh", action="store_true", help="Ignore upcoming cache TTL and re-scrape all upcoming deep odds")
    parser.add_argument("--dry-run", action="store_true", help="Harvest date feeds & print exact queue savings without opening match pages")
    parser.add_argument("--skip-predict", action="store_true", help="Skip running prediction scripts after updating CSVs")
    parser.add_argument("--skip-retrain", action="store_true", help="Skip auto-retraining affected Green-Tier bundles after new historical results")
    parser.add_argument("--with-nba", action="store_true", help="Sequentially run NBA history updater after soccer finishes")
    parser.add_argument("--headed", action="store_true", help="Run visible browser")
    args = parser.parse_args()

    asyncio.run(
        run_rolling_sync(
            back_days=max(0, args.back),
            ahead_days=max(0, args.ahead),
            workers=max(1, args.workers),
            refresh_hours=args.refresh_hours,
            force_refresh=args.force_refresh,
            dry_run=args.dry_run,
            skip_predict=args.skip_predict,
            skip_retrain=args.skip_retrain,
            with_nba=args.with_nba,
            headless=not args.headed,
        )
    )


if __name__ == "__main__":
    main()
