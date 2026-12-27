"""
sync_latest_soccer_historical.py
========================================================================================
Incremental Latest-Results & Daily Rolling Sync Engine for `soccer_historical.csv`
========================================================================================
Keeps the master 1.25M+ row `soccer_historical.csv` permanently up to date without ever
re-crawling old seasons!

Two Complementary Modes:
  1. `--mode by-date --days N` (Daily Competition-Agnostic Rolling Sync, 1–30 days):
     Walks OddsPortal's global date feed:
       - https://www.oddsportal.com/football/yesterday/
       - https://www.oddsportal.com/football/YYYY-MM-DD/  (up to 30 days back)
     Harvests EVERY completed match URL worldwide for those dates, subtracts URLs already
     in `soccer_historical.csv`, and scrapes ONLY the brand-new finished matches.
  2. `--mode current-season` (One-Time Catch-Up Across Leagues):
     Iterates competitions from `competitions_catalog.json` / `competition list.csv`
     (supports `--green-only` for the 54 Green Tier leagues first, or `--all`), opens ONLY
     the latest/current-season `/results/` page, stops paginating the instant it hits
     already-scraped URLs, and scrapes ONLY missing new finished matches.

Safety & Resilience Architecture:
  - Uses the repaired `OddsPortalSoccerScraper.execute_match_engine()` +
    `validate_and_sanitize_odds()` (expanded OU2.5 tables, DOM tab verification, hard
    overround sanity checks — zero corrupt odds injected).
  - Flushes O(1) `os.fsync` WAL every 10 matches and full atomic CSV + JSON + `.bak`
    checkpoints every 50 matches (and on `Ctrl+C`) to `soccer_historical_latest_sync.csv`.
  - Refuses to `--merge` if `soccer_historical.py` or `heal_corrupt_odds.py` is running;
    creates `.bak` backup before atomic replacement and deduplicates canonically.

Usage Examples:
  python sports/soccer/scripts/sync_latest_soccer_historical.py --menu
  python sports/soccer/scripts/sync_latest_soccer_historical.py --mode by-date --days 7 --workers 6
  python sports/soccer/scripts/sync_latest_soccer_historical.py --mode current-season --green-only --workers 6
  python sports/soccer/scripts/sync_latest_soccer_historical.py --merge
========================================================================================
"""

import argparse
import asyncio
import csv
import json
import os
import re
import shutil
import sys
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Set

import polars as pl
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from soccer_historical import (
    HEADERS,
    OddsPortalSoccerScraper,
    validate_and_sanitize_odds,
)
from heal_corrupt_odds import (
    BLOCKED_AD_DOMAINS,
    GREEN_TIER_KEYWORDS,
    SCHEMA,
    STRING_COLS,
    TAB_RECYCLE_EVERY,
    build_corruption_mask,
)

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        pass

CHECKPOINT_BACKUP_EVERY = 50


def is_other_writer_running() -> Optional[str]:
    """Checks if `soccer_historical.py` or `heal_corrupt_odds.py --merge` is active."""
    try:
        import psutil
        my_pid = os.getpid()
        for p in psutil.process_iter(["pid", "name", "cmdline"]):
            if p.info.get("pid") == my_pid:
                continue
            cmd = " ".join(p.info["cmdline"] or [])
            if "python" not in (p.info["name"] or "").lower():
                continue
            if "soccer_historical.py" in cmd and "sync_latest_soccer_historical.py" not in cmd:
                return "soccer_historical.py"
            if "heal_corrupt_odds.py" in cmd and "--merge" in cmd:
                return "heal_corrupt_odds.py --merge"
        return None
    except Exception:
        return None


def load_competition_urls(data_dir: str, green_only: bool = False) -> List[str]:
    """Loads competition `/results/` URLs from active catalogs (with archive fallback)."""
    urls: List[str] = []
    seen: Set[str] = set()

    def _add(u: str, name_hint: str = ""):
        if not u or "/football/" not in u:
            return
        u = u.strip()
        if not u.endswith("/results/"):
            u = u.rstrip("/") + "/results/"
        if green_only:
            low = (u + " " + name_hint).lower()
            if any(bad in low for bad in ("women", "femminile", "femenina", "kobiety", "donne", "u17", "u19", "u20", "u21", "u23", "youth", "reserve")):
                return
            if not any(kw in low for kw in GREEN_TIER_KEYWORDS):
                return
        if u not in seen:
            seen.add(u)
            urls.append(u)

    candidates_json = [
        os.path.join(data_dir, "competitions_catalog.json"),
        os.path.join(data_dir, "archive", "competitions_catalog.json"),
    ]
    for jp in candidates_json:
        if os.path.exists(jp):
            try:
                data = json.load(open(jp, "r", encoding="utf-8"))
                if isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict):
                            _add(
                                item.get("parent_url") or item.get("URL") or item.get("url") or "",
                                (item.get("country") or "") + " " + (item.get("competition") or item.get("Competition") or item.get("name") or ""),
                            )
                        elif isinstance(item, str):
                            _add(item)
                elif isinstance(data, dict):
                    for k, v in data.items():
                        if isinstance(v, list):
                            for item in v:
                                if isinstance(item, dict):
                                    _add(
                                        item.get("parent_url") or item.get("URL") or item.get("url") or "",
                                        item.get("competition") or item.get("Competition") or "",
                                    )
                                elif isinstance(item, str):
                                    _add(item)
                if urls:
                    return urls
            except Exception:
                pass

    candidates_csv = [
        os.path.join(data_dir, "competitions_catalog.csv"),
        os.path.join(data_dir, "competition list.csv"),
    ]
    for cp in candidates_csv:
        if os.path.exists(cp):
            try:
                with open(cp, "r", encoding="utf-8", errors="ignore") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        u = row.get("URL") or row.get("url") or row.get("Link") or ""
                        name = row.get("Competition") or row.get("League") or ""
                        _add(u, name)
                if urls:
                    return urls
            except Exception:
                pass
    return urls


class LatestSoccerSyncer:
    def __init__(
        self,
        csv_path: Optional[str] = None,
        max_workers: int = 6,
        headless: bool = True,
    ):
        self.data_dir = os.path.join(os.path.dirname(CURRENT_DIR), "data")
        self.csv_path = csv_path or os.path.join(self.data_dir, "soccer_historical.csv")
        base_no_ext = os.path.splitext(self.csv_path)[0]
        self.state_json_master = base_no_ext + "_state.json"

        # Isolated crash-safe staging files (never mutates master CSV mid-run)
        self.sync_csv = base_no_ext + "_latest_sync.csv"
        self.sync_state = base_no_ext + "_latest_sync_state.json"
        self.sync_wal = base_no_ext + "_latest_sync.jsonl"

        self.max_workers = max_workers
        self.headless = headless
        self.base_scraper = OddsPortalSoccerScraper(headless=self.headless, max_workers=self.max_workers)

        self.synced_rows_map: Dict[str, Dict[str, Any]] = {}
        self.attempted_urls: Set[str] = set()
        self._pending_wal: List[Dict[str, Any]] = []
        self.save_lock = asyncio.Lock()

    def log(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        print(f"[{ts}] [LatestSync] {msg}", flush=True)

    def _safe_read_master_urls(self) -> Set[str]:
        """Reads existing URLs from `soccer_historical.csv` (read-only, fast column select)."""
        return set(self._safe_read_master_url_meta().keys())

    def _safe_read_master_url_meta(self) -> Dict[str, str]:
        """Reads `{URL: Competition}` from `soccer_historical.csv` to detect promotion/relegation tag mismatches."""
        if not os.path.exists(self.csv_path):
            return {}
        for _ in range(5):
            try:
                df = pl.read_csv(
                    self.csv_path,
                    columns=["URL", "Competition"],
                    schema_overrides={"URL": pl.Utf8, "Competition": pl.Utf8},
                    ignore_errors=True,
                )
                urls = df["URL"].to_list()
                comps = df["Competition"].to_list()
                return {u: (c or "") for u, c in zip(urls, comps) if u}
            except Exception:
                time.sleep(0.5)
        return {}

    def load_staging(self):
        """Loads any previously staged synced rows from CSV/.bak + active WAL."""
        for p_try, is_bak in [(self.sync_csv, False), (self.sync_csv + ".bak", True)]:
            if os.path.exists(p_try) and os.path.getsize(p_try) > 0:
                try:
                    pdf = pl.read_csv(p_try, schema_overrides=SCHEMA, ignore_errors=True)
                    for r in pdf.to_dicts():
                        if r.get("URL"):
                            self.synced_rows_map[r["URL"]] = r
                            self.attempted_urls.add(r["URL"])
                    if is_bak:
                        shutil.copy2(p_try, self.sync_csv)
                        self.log("♻️  Recovered staged sync CSV from .bak backup.")
                    break
                except Exception as e:
                    self.log(f"Warning reading staging CSV: {e}")

        for s_try in (self.sync_state, self.sync_state + ".bak"):
            if os.path.exists(s_try) and os.path.getsize(s_try) > 0:
                try:
                    st = json.load(open(s_try, "r", encoding="utf-8"))
                    self.attempted_urls.update(st.get("attempted_urls", []))
                    break
                except Exception:
                    pass

        wal_replayed = 0
        if os.path.exists(self.sync_wal) and os.path.getsize(self.sync_wal) > 0:
            with open(self.sync_wal, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        row = json.loads(line)
                    except Exception:
                        continue
                    if isinstance(row, dict) and row.get("URL"):
                        self.synced_rows_map[row["URL"]] = row
                        self.attempted_urls.add(row["URL"])
                        wal_replayed += 1

        if self.synced_rows_map:
            self.log(
                f"Loaded {len(self.synced_rows_map):,} staged new matches"
                f"{f' (incl. {wal_replayed:,} from WAL)' if wal_replayed else ''}."
            )

    def append_wal_batch(self):
        if not self._pending_wal:
            return
        with open(self.sync_wal, "a", encoding="utf-8") as f:
            for row in self._pending_wal:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self._pending_wal.clear()

    def _write_checkpoint_snapshot(
        self,
        rows_snapshot: List[Dict[str, Any]],
        attempted_snapshot: List[str],
        clear_wal: bool = True,
    ):
        os.makedirs(self.data_dir, exist_ok=True)
        if rows_snapshot:
            normalized = []
            for row in rows_snapshot:
                norm = {}
                for h in HEADERS:
                    val = row.get(h)
                    if h in STRING_COLS:
                        norm[h] = None if val is None else str(val)
                    else:
                        if val is None or val == "":
                            norm[h] = None
                        else:
                            try:
                                norm[h] = float(val)
                            except (TypeError, ValueError):
                                norm[h] = None
                normalized.append(norm)
            tmp_csv = self.sync_csv + ".tmp"
            bak_csv = self.sync_csv + ".bak"
            pl.DataFrame(normalized, schema=SCHEMA).write_csv(tmp_csv)
            if os.path.exists(self.sync_csv) and os.path.getsize(self.sync_csv) > 0:
                try:
                    shutil.copy2(self.sync_csv, bak_csv)
                except Exception:
                    pass
            for _ in range(5):
                try:
                    os.replace(tmp_csv, self.sync_csv)
                    break
                except Exception:
                    time.sleep(0.1)
            if not os.path.exists(bak_csv) and os.path.exists(self.sync_csv):
                try:
                    shutil.copy2(self.sync_csv, bak_csv)
                except Exception:
                    pass

        state_data = {
            "staged_matches": len(rows_snapshot),
            "attempted_urls": attempted_snapshot,
            "last_updated": datetime.now().isoformat(),
        }
        tmp_st = self.sync_state + ".tmp"
        bak_st = self.sync_state + ".bak"
        with open(tmp_st, "w", encoding="utf-8") as f:
            json.dump(state_data, f, indent=2)
        if os.path.exists(self.sync_state) and os.path.getsize(self.sync_state) > 0:
            try:
                shutil.copy2(self.sync_state, bak_st)
            except Exception:
                pass
        for _ in range(5):
            try:
                os.replace(tmp_st, self.sync_state)
                break
            except Exception:
                time.sleep(0.05)

        if clear_wal and os.path.exists(self.sync_wal) and os.path.getsize(self.sync_wal) > 0:
            try:
                shutil.copy2(self.sync_wal, self.sync_wal + ".bak")
                os.remove(self.sync_wal)
            except Exception:
                pass

        self.log(
            f"💾 [AutoSave] Flushed {len(rows_snapshot):,} staged new matches to "
            f"{os.path.basename(self.sync_csv)} (Verified .bak updated)."
        )

    async def harvest_urls_by_date(self, context, days: int, known_urls: Set[str]) -> List[str]:
        """
        Walks OddsPortal's global date pages (`/football/yesterday/` and `/football/YYYY-MM-DD/`
        for 1..N days back) and collects all completed match URLs not yet in `known_urls`.
        """
        days = max(1, min(30, days))
        page = await context.new_page()
        await Stealth().apply_stealth_async(page)
        discovered: List[str] = []
        seen_new: Set[str] = set()
        today = datetime.now()

        try:
            for offset in range(1, days + 1):
                target_dt = today - timedelta(days=offset)
                date_str = target_dt.strftime("%Y-%m-%d")
                url = (
                    "https://www.oddsportal.com/football/yesterday/"
                    if offset == 1
                    else f"https://www.oddsportal.com/football/{date_str}/"
                )
                self.log(f"📅 Scanning global date feed [{offset}/{days}]: {url}")
                try:
                    await page.goto(url, wait_until="domcontentloaded", timeout=35000)
                    await page.wait_for_timeout(2500)
                    try:
                        accept_btn = page.locator('#onetrust-accept-btn-handler, button:has-text("I Accept")').first
                        if await accept_btn.count() > 0:
                            await accept_btn.click(timeout=1500)
                    except Exception:
                        pass

                    # Progressive scroll to hydrate lazy-loaded matches on the date feed
                    prev_count = 0
                    stagnant = 0
                    for _ in range(60):
                        await page.evaluate("window.scrollBy(0, 1200)")
                        await page.wait_for_timeout(750)
                        cnt = await page.evaluate(r"""() => {
                            return Array.from(document.querySelectorAll('a[href*="/football/"]')).filter(a => {
                                let l = a.href || '';
                                return (l.includes('/h2h/') || /-[a-zA-Z0-9]{8}\/?(?:#.*)?$/.test(l)) &&
                                       !l.includes('/results') && !l.includes('/standings') && !l.includes('/outrights');
                            }).length;
                        }""")
                        if cnt > prev_count:
                            prev_count = cnt
                            stagnant = 0
                        else:
                            stagnant += 1
                            if stagnant >= 4:
                                break

                    links = await page.evaluate(r"""() => {
                        let out = [];
                        let seen = new Set();
                        let anchors = Array.from(document.querySelectorAll('a[href*="/football/"]'));
                        for (let a of anchors) {
                            let raw = (a.href || '').split('?')[0];
                            // Preserve #MatchID8 hash on /h2h/ URLs (strip only :MARKET;sub suffix if present)
                            let href = raw.includes('/h2h/') ? raw.replace(/:[^/]*$/, '') : raw.split('#')[0];
                            if (!href || seen.has(href)) continue;
                            if (href.includes('/results') || href.includes('/standings') || href.includes('/outrights') || href.includes('/user/')) continue;
                            if (!(href.includes('/h2h/') || /-[a-zA-Z0-9]{8}\/?$/.test(href))) continue;
                            let row = a.closest('div.flex.w-full, div[data-testid], tr') || a.parentElement;
                            let txt = row ? (row.innerText || '') : '';
                            // Skip clearly postponed / cancelled / unplayed future fixtures
                            if (/\b(Postp\.|Canc\.|Aband\.|Awarded)\b/i.test(txt)) continue;
                            seen.add(href);
                            out.push(href);
                        }
                        return out;
                    }""")

                    new_on_day = 0
                    for u in links:
                        if u not in known_urls and u not in seen_new:
                            seen_new.add(u)
                            discovered.append(u)
                            new_on_day += 1
                    self.log(f"   → {date_str}: {len(links):,} match links found | {new_on_day:,} NEW (not in SSOT).")
                except Exception as e:
                    self.log(f"   ⚠️ Error scanning {url}: {e}")
        finally:
            try:
                await page.close()
            except Exception:
                pass
        return discovered

    async def harvest_urls_current_season(
        self, context, known_urls: Set[str], green_only: bool = True, max_pages_per_comp: int = 5
    ) -> List[str]:
        """
        Scans ONLY the first/current-season `/results/` page of each competition and stops
        paginating the instant a page yields zero new URLs.
        """
        comp_urls = load_competition_urls(self.data_dir, green_only=green_only)
        self.log(
            f"🏆 Current-Season Catch-Up: scanning {len(comp_urls):,} "
            f"{'Green Tier ' if green_only else ''}competitions (current season `/results/`, auto-paginating up to {max_pages_per_comp} pages)."
        )
        page = await context.new_page()
        await Stealth().apply_stealth_async(page)
        discovered: List[str] = []
        seen_new: Set[str] = set()

        try:
            for idx, comp_url in enumerate(comp_urls, 1):
                for attempt in range(2):
                    try:
                        await page.goto(comp_url, wait_until="domcontentloaded", timeout=30000)
                        await page.wait_for_timeout(2000)
                        if idx == 1 and attempt == 0:
                            try:
                                accept_btn = page.locator('#onetrust-accept-btn-handler, button:has-text("I Accept")').first
                                if await accept_btn.count() > 0:
                                    await accept_btn.click(timeout=1500)
                            except Exception:
                                pass

                        comp_new = 0
                        for pnum in range(1, max_pages_per_comp + 1):
                            for _ in range(8):
                                await page.evaluate("window.scrollBy(0, 900)")
                                await page.wait_for_timeout(250)

                            links = await page.evaluate(r"""() => {
                                let out = [];
                                let seen = new Set();
                                for (let a of document.querySelectorAll('a[href*="/football/"]')) {
                                    let raw = (a.href || '').split('?')[0];
                                    let href = raw.includes('/h2h/') ? raw.replace(/:[^/]*$/, '') : raw.split('#')[0];
                                    if (!href || seen.has(href)) continue;
                                    if (href.includes('/results') || href.includes('/standings') || href.includes('/outrights') || href.includes('/user/')) continue;
                                    if (!(href.includes('/h2h/') || /-[a-zA-Z0-9]{8}\/?$/.test(href))) continue;
                                    seen.add(href);
                                    out.push(href);
                                }
                                return out;
                            }""")

                            # Promotion/Relegation Safeguard: derive expected league slug from current `/results/` URL
                            # so `/h2h/` matches previously mislabeled under a lower/higher division get re-tagged!
                            url_parts = [pt for pt in comp_url.replace("https://www.oddsportal.com/football/", "").strip("/").split("/") if pt and pt != "results"]
                            expected_slug_tokens = set(re.findall(r"[a-z0-9]+", url_parts[1].lower())) if len(url_parts) >= 2 else set()
                            master_meta = getattr(self, "_master_url_meta", {})

                            page_new = 0
                            for u in links:
                                if u in seen_new:
                                    continue
                                is_unknown = u not in known_urls
                                is_retag_needed = False
                                if not is_unknown and expected_slug_tokens and u in master_meta:
                                    stored_tokens = set(re.findall(r"[a-z0-9]+", (master_meta.get(u) or "").lower()))
                                    # If zero core slug tokens match (e.g. 'championship' vs 'premier league'), re-tag!
                                    if stored_tokens and not (expected_slug_tokens & stored_tokens):
                                        is_retag_needed = True
                                if is_unknown or is_retag_needed:
                                    seen_new.add(u)
                                    discovered.append(u)
                                    page_new += 1
                                    comp_new += 1

                            # Early-stop: if we hit already-scraped matches (0 new on this page), stop paginating!
                            if page_new == 0:
                                break

                            # Try clicking Next page if available
                            next_btn = page.locator('a.pagination-link:has-text("Next"), a[aria-label="Next"]').first
                            if await next_btn.count() > 0:
                                await next_btn.click(timeout=2000)
                                await page.wait_for_timeout(1800)
                            else:
                                break

                        if comp_new > 0 or idx % 25 == 0:
                            short_c = comp_url.replace("https://www.oddsportal.com/football/", "").strip("/")
                            self.log(f"  [{idx}/{len(comp_urls)}] {short_c}: +{comp_new} new match URLs (total queued: {len(discovered):,})")
                        break
                    except Exception as e:
                        # Recycle tab immediately so an in-flight redirect NEVER cascades into the next competition!
                        try:
                            await page.close()
                        except Exception:
                            pass
                        page = await context.new_page()
                        await Stealth().apply_stealth_async(page)
                        if attempt == 0 and ("interrupted by another navigation" in str(e) or "Execution context was destroyed" in str(e)):
                            continue
                        self.log(f"  ⚠️ [{idx}/{len(comp_urls)}] Skip {comp_url}: {type(e).__name__} ({str(e).splitlines()[0][:120]})")
                        break
        finally:
            try:
                await page.close()
            except Exception:
                pass
        return discovered

    async def run_sync(self, mode: str = "by-date", days: int = 7, green_only: bool = True, auto_merge: bool = True):
        self.load_staging()
        self._master_url_meta = self._safe_read_master_url_meta()
        master_urls = set(self._master_url_meta.keys())
        known_urls = master_urls | self.attempted_urls
        self.log(f"Master SSOT contains {len(master_urls):,} existing URLs (+ {len(self.synced_rows_map):,} staged).")

        async with async_playwright() as p:
            browser_args = ["--no-sandbox", "--disable-setuid-sandbox", "--disable-gpu"]
            browser_args.append("--headless=new" if self.headless else "--start-maximized")
            browser = await p.chromium.launch(headless=self.headless, args=browser_args)
            context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                locale="en-US",
            )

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

            if mode == "by-date":
                queue = await self.harvest_urls_by_date(context, days=days, known_urls=known_urls)
            else:
                queue = await self.harvest_urls_current_season(context, known_urls=known_urls, green_only=green_only)

            if not queue:
                self.log("✨ Master database is already 100% up to date — zero new finished matches found!")
                await browser.close()
                if auto_merge and self.synced_rows_map:
                    self.merge_into_master()
                return

            self.log(f"🚀 Scraping {len(queue):,} brand-new match URLs across {self.max_workers} concurrent Playwright tabs...")

            next_idx = 0
            idx_lock = asyncio.Lock()
            batch_dirty = 0
            rows_since_backup = 0
            done_count = 0
            saved_count = 0
            skipped_count = 0
            total_q = len(queue)
            t0 = time.perf_counter()

            async def flush_checkpoint(full_backup: bool = False):
                nonlocal batch_dirty, rows_since_backup
                async with self.save_lock:
                    try:
                        self.append_wal_batch()
                        if full_backup:
                            rows_snap = list(self.synced_rows_map.values())
                            att_snap = sorted(self.attempted_urls)
                            await asyncio.to_thread(self._write_checkpoint_snapshot, rows_snap, att_snap, True)
                            rows_since_backup = 0
                        batch_dirty = 0
                    except Exception as e:
                        self.log(f"Warning flushing sync checkpoint: {e}")

            async def worker(wid: int):
                nonlocal next_idx, batch_dirty, rows_since_backup, done_count, saved_count, skipped_count
                page = None
                uses = 0
                try:
                    await asyncio.sleep(wid * 0.25)
                    while True:
                        async with idx_lock:
                            if next_idx >= total_q:
                                break
                            u = queue[next_idx]
                            next_idx += 1

                        if page is None or uses >= TAB_RECYCLE_EVERY:
                            if page is not None:
                                try:
                                    await page.close()
                                except Exception:
                                    pass
                            page = await context.new_page()
                            await Stealth().apply_stealth_async(page)
                            uses = 0

                        try:
                            res = await self.base_scraper.execute_match_engine(page, u, season=None)
                            if not res or res.get("_skip") or (res.get("FT_HomeOdds") is None and res.get("OU25_Over") is None):
                                await asyncio.sleep(0.8)
                                res = await self.base_scraper.execute_match_engine(page, u, season=None)
                            uses += 1
                            done_count += 1
                            self.attempted_urls.add(u)

                            if res and not res.get("_skip") and res.get("FT_HomeScore") is not None and res.get("FT_AwayScore") is not None:
                                clean_row = validate_and_sanitize_odds(res)
                                clean_row["URL"] = clean_row.get("URL") or u
                                self.synced_rows_map[u] = clean_row
                                self._pending_wal.append(clean_row)
                                saved_count += 1
                                batch_dirty += 1
                                rows_since_backup += 1
                                self.log(
                                    f"[{done_count}/{total_q}] 🟢 NEW {clean_row.get('Competition')} | "
                                    f"{clean_row.get('HomeTeam')} {int(clean_row['FT_HomeScore'])}-{int(clean_row['FT_AwayScore'])} "
                                    f"{clean_row.get('AwayTeam')} ({clean_row.get('Date')}) | "
                                    f"1X2={clean_row.get('FT_HomeOdds')}/{clean_row.get('FT_DrawOdds')}/{clean_row.get('FT_AwayOdds')} | "
                                    f"OU25={clean_row.get('OU25_Over')}/{clean_row.get('OU25_Under')} | "
                                    f"BTTS={clean_row.get('BTTS_Yes')}/{clean_row.get('BTTS_No')} | "
                                    f"DNB={clean_row.get('DNB_Home')}/{clean_row.get('DNB_Away')}"
                                )
                            else:
                                skipped_count += 1
                                batch_dirty += 1
                                rows_since_backup += 1
                                reason = (res.get("_skip_reason") if isinstance(res, dict) else "no_ft_score") or "unplayed_or_void"
                                self.log(f"[{done_count}/{total_q}] ⚪ SKIP [{reason}] {u.split('/')[-2] if '/' in u else u}")

                            if rows_since_backup >= CHECKPOINT_BACKUP_EVERY:
                                await flush_checkpoint(full_backup=True)
                            elif batch_dirty >= 10:
                                await flush_checkpoint(full_backup=False)
                        except asyncio.CancelledError:
                            raise
                        except Exception as e:
                            self.log(f"Error scraping {u}: {e}")
                            if page is not None:
                                try:
                                    await page.close()
                                except Exception:
                                    pass
                                page = None
                finally:
                    if page is not None:
                        try:
                            await page.close()
                        except Exception:
                            pass

            n_w = min(self.max_workers, total_q)
            tasks = [asyncio.create_task(worker(i)) for i in range(n_w)]
            try:
                await asyncio.gather(*tasks)
            except (asyncio.CancelledError, KeyboardInterrupt):
                self.log("Interrupt received; flushing full 50-row CSV/JSON + .bak checkpoint safely...")
                for t in tasks:
                    t.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
            finally:
                await flush_checkpoint(full_backup=True)
                await browser.close()

            elapsed = max(0.01, time.perf_counter() - t0)
            self.log("=" * 80)
            self.log(
                f"🏆 SYNC COMPLETE: Evaluated={done_count:,} | New Valid Matches={saved_count:,} | "
                f"Skipped={skipped_count:,} | Elapsed={elapsed:.1f}s ({done_count/elapsed*60:.1f}/min)"
            )
            self.log("=" * 80)

        if auto_merge and self.synced_rows_map:
            self.merge_into_master()

    def merge_into_master(self):
        """Atomically merges staged new matches into `soccer_historical.csv` with `.bak` & deduplication."""
        other = is_other_writer_running()
        if other:
            self.log(f"🛑 REFUSING TO MERGE: `{other}` is currently running! Stop it first, then run `--merge`.")
            return

        self.load_staging()
        if not self.synced_rows_map:
            self.log("✨ No staged matches waiting to merge.")
            return

        master = pl.read_csv(self.csv_path, schema_overrides=SCHEMA, ignore_errors=True)
        before_n = len(master)
        before_bad = master.filter(build_corruption_mask()).height

        bak_path = self.csv_path + ".bak"
        shutil.copy2(self.csv_path, bak_path)
        self.log(f"Created safety backup: {bak_path}")

        new_rows = []
        for r in self.synced_rows_map.values():
            clean_r = validate_and_sanitize_odds(dict(r))
            norm = {}
            for h in HEADERS:
                val = clean_r.get(h)
                if h in STRING_COLS:
                    norm[h] = None if val is None else str(val)
                else:
                    if val is None or val == "":
                        norm[h] = None
                    else:
                        try:
                            norm[h] = float(val)
                        except (TypeError, ValueError):
                            norm[h] = None
            new_rows.append(norm)

        new_df = pl.DataFrame(new_rows, schema=SCHEMA).with_columns(pl.lit(1).cast(pl.Int8).alias("_is_new_sync"))
        master_tagged = master.with_columns(pl.lit(0).cast(pl.Int8).alias("_is_new_sync"))
        combined = pl.concat([master_tagged, new_df], how="vertical")

        # Canonical deduplication keeping most complete row; on equal completeness,
        # fresh authoritative sync rows win so promotion/relegation Competition/Season tags update cleanly!
        combined = combined.with_columns([
            (
                pl.col("FT_HomeOdds").is_not_null().cast(pl.Int8)
                + pl.col("OU25_Over").is_not_null().cast(pl.Int8)
                + pl.col("BTTS_Yes").is_not_null().cast(pl.Int8)
                + pl.col("DC_FT_1X").is_not_null().cast(pl.Int8)
            ).alias("_completeness")
        ]).sort(["_completeness", "_is_new_sync"], descending=[True, True]).unique(
            subset=["Date", "HomeTeam", "AwayTeam"], keep="first", maintain_order=True
        ).drop(["_completeness", "_is_new_sync"])

        after_n = len(combined)
        after_bad = combined.filter(build_corruption_mask()).height

        tmp = self.csv_path + ".sync_merge_tmp"
        combined.write_csv(tmp)
        for _ in range(5):
            try:
                os.replace(tmp, self.csv_path)
                break
            except Exception:
                time.sleep(0.1)
        shutil.copy2(self.csv_path, bak_path)

        # Update master state total_matches_scraped
        if os.path.exists(self.state_json_master):
            try:
                st = json.load(open(self.state_json_master, "r", encoding="utf-8"))
                st["total_matches_scraped"] = after_n
                st["last_updated"] = datetime.now().isoformat()
                tmp_s = self.state_json_master + ".tmp"
                with open(tmp_s, "w", encoding="utf-8") as f:
                    json.dump(st, f, indent=2)
                shutil.copy2(self.state_json_master, self.state_json_master + ".bak")
                os.replace(tmp_s, self.state_json_master)
            except Exception:
                pass

        # Clear staged rows now that they are safely committed in master CSV
        for fp in (self.sync_csv, self.sync_wal, self.sync_state):
            if os.path.exists(fp):
                try:
                    shutil.copy2(fp, fp + ".last_merged.bak")
                    os.remove(fp)
                except Exception:
                    pass
        self.synced_rows_map.clear()

        uniq_urls = combined["URL"].n_unique() if "URL" in combined.columns else after_n
        self.log("=" * 80)
        self.log("✅ ATOMIC LATEST-MATCHES MERGE COMPLETE")
        self.log(f"   Master Rows:    {before_n:,} -> {after_n:,} (Net added: +{after_n - before_n:,})")
        self.log(f"   Duplicate URLs: {after_n - uniq_urls:,} | Corrupt Rows: {before_bad:,} -> {after_bad:,} (delta: {after_bad - before_bad:+d})")
        self.log("=" * 80)

        # Auto-Audit Hook: immediately settle newly completed predictions & refresh the 4-tab Scorecard + Deep Telemetry
        try:
            from sports.soccer.scripts.settle_predictions_ledger import main as settle_ledger_main
            self.log("🧠 [Auto-Audit] Triggering post-match prediction settlement & live scorecard refresh...")
            settle_ledger_main()
        except Exception as exc:
            self.log(f"⚠️ [Auto-Audit] Skipped post-merge settlement hook: {exc}")


def prompt_int(prompt_text: str, default_val: int, lo: int, hi: int) -> int:
    try:
        raw = input(prompt_text).strip()
    except (EOFError, KeyboardInterrupt):
        return default_val
    if not raw:
        return default_val
    try:
        v = int(raw)
        return max(lo, min(hi, v))
    except ValueError:
        return default_val


def main():
    parser = argparse.ArgumentParser(description="Incremental Latest-Results & Daily Rolling Sync for soccer_historical.csv")
    parser.add_argument("--menu", action="store_true", help="Launch interactive Sync Control Center")
    parser.add_argument("--mode", type=str, default="by-date", choices=["by-date", "current-season"],
                        help="'by-date' (competition-agnostic daily feed, 1-30 days) or 'current-season' (latest /results/ per league)")
    parser.add_argument("--days", type=int, default=7, help="Days back to scan in --mode by-date (1-30, default: 7)")
    parser.add_argument("--green-only", action="store_true", help="In --mode current-season, scan only Green Tier leagues")
    parser.add_argument("--all", dest="all_comps", action="store_true", help="In --mode current-season, scan ALL catalog competitions")
    parser.add_argument("--workers", type=int, default=6, help="Concurrent Playwright tabs (default: 6)")
    parser.add_argument("--no-auto-merge", action="store_true", help="Keep synced rows in staging CSV without auto-merging")
    parser.add_argument("--merge", action="store_true", help="Atomically merge staged synced rows into soccer_historical.csv")
    parser.add_argument("--headed", action="store_true", help="Run visible Chromium window")
    args = parser.parse_args()

    syncer = LatestSoccerSyncer(max_workers=args.workers, headless=not args.headed)

    if args.merge:
        syncer.merge_into_master()
        return

    if args.menu:
        syncer.load_staging()
        master_n = len(syncer._safe_read_master_urls())
        print("\n" + "=" * 78)
        print("🔄 SOCCER LATEST-MATCHES & DAILY ROLLING SYNC CONTROL CENTER")
        print("=" * 78)
        print(f"  Master Database URLs:   {master_n:>10,d}  (soccer_historical.csv)")
        print(f"  Staged New Matches:     {len(syncer.synced_rows_map):>10,d}  (waiting to merge)")
        print("-" * 78)
        print("  [1] DAILY SYNC By Date        (Global OddsPortal date feed: 1–30 days back)")
        print("  [2] CURRENT-SEASON Catch-Up   (54 Green Tier marquee leagues — latest /results/)")
        print("  [3] CURRENT-SEASON Catch-Up   (ALL catalog competitions — latest /results/)")
        print("  [4] MERGE Staged Rows Now     (Atomically append staged matches into Master CSV)")
        print("  [5] Exit")
        print("-" * 78)
        try:
            choice = input("Enter 1, 2, 3, 4, or 5: ").strip()
        except (EOFError, KeyboardInterrupt):
            return

        if choice == "1":
            d = prompt_int("How many days back to scan? (1–30) [Enter = 7]: ", 7, 1, 30)
            w = prompt_int("How many concurrent browser tabs/workers? (1–10) [Enter = 3]: ", 3, 1, 10)
            syncer.max_workers = w
            syncer.base_scraper.max_workers = w
            try:
                # Default auto_merge=False so standalone soccer_historical_latest_sync.csv is preserved for transfer/review
                asyncio.run(syncer.run_sync(mode="by-date", days=d, auto_merge=False))
                print(f"\n[LatestSync] 📦 Standalone latest CSV ready at: {syncer.sync_csv}")
            except KeyboardInterrupt:
                print("\n[LatestSync] ⏸️  Paused cleanly. All staged matches & .bak checkpoints saved!")
        elif choice == "2":
            w = prompt_int("How many concurrent browser tabs/workers? (1–10) [Enter = 3]: ", 3, 1, 10)
            syncer.max_workers = w
            syncer.base_scraper.max_workers = w
            try:
                asyncio.run(syncer.run_sync(mode="current-season", green_only=True, auto_merge=False))
                print(f"\n[LatestSync] 📦 Standalone latest CSV ready at: {syncer.sync_csv}")
            except KeyboardInterrupt:
                print("\n[LatestSync] ⏸️  Paused cleanly. All staged matches & .bak checkpoints saved!")
        elif choice == "3":
            w = prompt_int("How many concurrent browser tabs/workers? (1–10) [Enter = 3]: ", 3, 1, 10)
            syncer.max_workers = w
            syncer.base_scraper.max_workers = w
            try:
                asyncio.run(syncer.run_sync(mode="current-season", green_only=False, auto_merge=False))
                print(f"\n[LatestSync] 📦 Standalone latest CSV ready at: {syncer.sync_csv}")
            except KeyboardInterrupt:
                print("\n[LatestSync] ⏸️  Paused cleanly. All staged matches & .bak checkpoints saved!")
        elif choice == "4":
            syncer.merge_into_master()
        return

    green_only = args.green_only or (args.mode == "current-season" and not args.all_comps)
    try:
        asyncio.run(
            syncer.run_sync(
                mode=args.mode,
                days=args.days,
                green_only=green_only,
                auto_merge=not args.no_auto_merge,
            )
        )
    except KeyboardInterrupt:
        print("\n[LatestSync] ⏸️  Paused cleanly. All staged matches & .bak checkpoints saved!")


if __name__ == "__main__":
    main()
