"""hearthstone_deck_helper.services.scraper

HSReplay scraper for public meta deck data.

Important notes:
- HSReplay is protected by Cloudflare and may return 403 to non-browser clients.
  This scraper therefore tries a normal HTTP request first and can optionally
  fall back to Playwright (if installed) to render JavaScript and obtain the
  post-render HTML.
- This module respects robots.txt (via urllib.robotparser), rate limits all
  requests to >= 1 request / 2 seconds, and caches results to avoid excessive
  traffic.
"""

from __future__ import annotations

import hashlib
import json
import logging
import random
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup


logger = logging.getLogger(__name__)


_DEFAULT_BASE_URL = "https://hsreplay.net"


_CLASS_ALIASES: Dict[str, str] = {
    "death_knight": "Death Knight",
    "demon_hunter": "Demon Hunter",
    "druid": "Druid",
    "hunter": "Hunter",
    "mage": "Mage",
    "paladin": "Paladin",
    "priest": "Priest",
    "rogue": "Rogue",
    "shaman": "Shaman",
    "warlock": "Warlock",
    "warrior": "Warrior",
}

_RANK_ALIASES: Dict[str, str] = {
    "bronze_through_gold": "Bronze through Gold",
    "platinum": "Platinum",
    "diamond": "Diamond",
    "diamond_through_legend": "Diamond through Legend",
    "legend": "Legend",
}


@dataclass(frozen=True)
class _RateLimiter:
    min_interval_seconds: float = 2.0
    _last_request_ts: float = 0.0

    def sleep_if_needed(self) -> None:
        now = time.time()
        delta = now - self._last_request_ts
        if delta < self.min_interval_seconds:
            time.sleep(self.min_interval_seconds - delta)

        # dataclass is frozen; use object.__setattr__
        object.__setattr__(self, "_last_request_ts", time.time())


class HSReplayScraper:
    """Scrape HSReplay meta decks (public data only).

    The main entry point is :meth:`get_meta_decks`.
    """

    def __init__(self, cache_dir: str, cache_duration: int = 3600):
        """Initialize scraper.

        Args:
            cache_dir: Directory where cache files are stored.
            cache_duration: Cache TTL in seconds.
        """

        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache_duration = int(cache_duration)

        self.base_url = _DEFAULT_BASE_URL
        try:
            # Optional: use config if project provides it.
            from config import HSREPLAY_BASE_URL  # type: ignore

            if isinstance(HSREPLAY_BASE_URL, str) and HSREPLAY_BASE_URL.strip():
                self.base_url = HSREPLAY_BASE_URL.rstrip("/")
        except Exception:
            pass

        self._session = requests.Session()
        self._session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
                ),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9,ko;q=0.8",
                "Accept-Encoding": "gzip, deflate, br",
                "Cache-Control": "no-cache",
                "Pragma": "no-cache",
                "Sec-Ch-Ua": '"Chromium";v="122", "Not(A:Brand";v="24", "Google Chrome";v="122"',
                "Sec-Ch-Ua-Mobile": "?0",
                "Sec-Ch-Ua-Platform": '"Windows"',
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "none",
                "Sec-Fetch-User": "?1",
                "Upgrade-Insecure-Requests": "1",
            }
        )

        self._rate_limiter = _RateLimiter(min_interval_seconds=2.0)
        self._robots: Optional[RobotFileParser] = None

    def get_meta_decks(
        self,
        class_filter: Optional[str] = None,
        format: str = "standard",
        rank: str = "diamond_through_legend",
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Fetch meta decks and return a list of dicts.

        Args:
            class_filter: Optional class filter (e.g. "warrior" or "Warrior").
            format: "standard" or "wild".
            rank: Rank bracket identifier (e.g. "diamond_through_legend").
            limit: Max number of decks to return.

        Returns:
            List of deck dictionaries.
        """

        format_norm = (format or "standard").strip().lower()
        if format_norm not in {"standard", "wild"}:
            raise ValueError("format must be 'standard' or 'wild'")

        rank_norm = (rank or "diamond_through_legend").strip().lower()
        if rank_norm not in _RANK_ALIASES:
            raise ValueError(f"Unsupported rank bracket: {rank}")

        class_norm: Optional[str] = None
        if class_filter:
            cf = class_filter.strip().lower().replace(" ", "_")
            # accept user passing "Warrior" -> "warrior"
            if cf in _CLASS_ALIASES:
                class_norm = cf
            else:
                # try to match on display name
                rev = {v.lower(): k for k, v in _CLASS_ALIASES.items()}
                class_norm = rev.get(class_filter.strip().lower())
            if not class_norm:
                raise ValueError(f"Unsupported class filter: {class_filter}")

        limit = max(1, int(limit))

        cache_key = f"meta:{format_norm}:{rank_norm}:{class_norm or 'all'}:{limit}"
        cached = self._load_from_cache(cache_key)
        if cached is not None:
            return cached[:limit]

        url = self._build_meta_url(format_norm, rank_norm, class_norm)
        try:
            html = self._fetch_page(url)
            decks = self._parse_deck_list(html)
        except Exception as e:
            logger.error(f"Failed to fetch meta decks: {e}")
            expired_cache = self._load_from_cache_ignore_expiry(cache_key)
            if expired_cache:
                logger.info("Using expired cache data as fallback")
                return expired_cache[:limit]
            raise

        # Normalize/enrich output with required fields.
        out: List[Dict[str, Any]] = []
        for d in decks:
            if len(out) >= limit:
                break

            name = (d.get("name") or "").strip()
            if not name:
                continue

            deck_url = d.get("url")
            deck_code = (d.get("deck_code") or "").strip() or None
            if not deck_code and deck_url:
                try:
                    deck_html = self._fetch_page(urljoin(self.base_url, deck_url))
                    deck_code = self._extract_deck_code(deck_html)
                except Exception as e:
                    logger.warning("Failed fetching deck page for code (%s): %s", deck_url, e)

            parsed_class, parsed_archetype = self._infer_class_archetype(
                name, fallback_class=_CLASS_ALIASES.get(class_norm) if class_norm else None
            )

            out.append(
                {
                    "name": name,
                    "deck_code": deck_code or "",
                    "class": parsed_class,
                    "archetype": d.get("archetype") or parsed_archetype,
                    "win_rate": float(d.get("win_rate") or 0.0),
                    "play_rate": float(d.get("play_rate") or 0.0),
                    "format": "Standard" if format_norm == "standard" else "Wild",
                    "rank_bracket": _RANK_ALIASES[rank_norm],
                }
            )

        self._save_to_cache(cache_key, out)
        return out

    def _fetch_page(self, url: str) -> str:
        """Fetch HTML with retries, rate limiting, and optional Playwright fallback."""

        self._assert_allowed_by_robots(url)

        last_exc: Optional[Exception] = None
        for attempt in range(1, 4):
            self._rate_limiter.sleep_if_needed()

            try:
                resp = self._session.get(url, timeout=30)
                status = resp.status_code
                if status == 429:
                    # Exponential backoff with jitter.
                    backoff = min(60.0, (2 ** (attempt - 1)) * 3.0) + random.random()
                    logger.warning("429 from HSReplay; backing off %.1fs (attempt %s)", backoff, attempt)
                    time.sleep(backoff)
                    continue

                if 200 <= status < 300:
                    logger.info("Fetched %s (%s bytes)", url, len(resp.text))
                    return resp.text

                # Cloudflare blocks frequently show up as 403/503
                if status in {403, 503}:
                    logger.warning(
                        "HTTP %s from %s (attempt %s). Will try Playwright fallback if available.",
                        status,
                        url,
                        attempt,
                    )
                    html = self._fetch_with_playwright_if_available(url)
                    if html:
                        return html

                resp.raise_for_status()

            except Exception as e:
                last_exc = e
                backoff = min(30.0, (2 ** (attempt - 1)) * 1.5) + random.random() * 0.25
                logger.warning("Request failed (attempt %s): %s; retrying in %.1fs", attempt, e, backoff)
                time.sleep(backoff)

        raise RuntimeError(f"Failed to fetch {url}: {last_exc}")

    def _parse_deck_list(self, html: str) -> List[Dict[str, Any]]:
        """Parse rendered HTML for deck list entries.

        This parser is intentionally heuristic-based to tolerate HSReplay UI
        changes. It attempts, in order:
        1) Embedded JSON (Next.js style __NEXT_DATA__)
        2) Embedded JSON in window.__INITIAL_STATE__
        3) DOM parsing for deck rows containing /decks/ links and % values
        """

        decks = []
        try:
            decks = self._parse_from_embedded_json(html)
            if decks:
                return decks
        except Exception as e:
            logger.warning("Embedded JSON parse failed: %s", e)

        try:
            soup = BeautifulSoup(html, "html.parser")
            return self._parse_from_dom(soup)
        except Exception as e:
            logger.warning("DOM parse failed: %s", e)
            return []

    def _get_cache_path(self, key: str) -> Path:
        safe = re.sub(r"[^a-zA-Z0-9_.-]+", "_", key)[:80]
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]
        return self.cache_dir / f"hsreplay_{safe}_{digest}.json"

    def _load_from_cache(self, key: str) -> Optional[List[Dict]]:
        path = self._get_cache_path(key)
        if not path.exists():
            return None

        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            ts = float(payload.get("timestamp") or 0)
            if time.time() - ts > self.cache_duration:
                return None
            data = payload.get("data")
            if isinstance(data, list):
                logger.info("Cache hit: %s", path.name)
                return data
        except Exception as e:
            logger.warning("Failed to load cache %s: %s", path, e)
        return None

    def _load_from_cache_ignore_expiry(self, key: str) -> Optional[List[Dict]]:
        path = self._get_cache_path(key)
        if not path.exists():
            return None

        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            data = payload.get("data")
            if isinstance(data, list):
                logger.info("Cache hit (expired, fallback): %s", path.name)
                return data
        except Exception as e:
            logger.warning("Failed to load expired cache %s: %s", path, e)
        return None

    def _save_to_cache(self, key: str, data: List[Dict]) -> None:
        path = self._get_cache_path(key)
        try:
            payload = {"timestamp": time.time(), "data": data}
            path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
            logger.info("Saved cache: %s", path.name)
        except Exception as e:
            logger.warning("Failed to save cache %s: %s", path, e)

    # -----------------
    # URL construction
    # -----------------

    def _build_meta_url(self, format_norm: str, rank_norm: str, class_norm: Optional[str]) -> str:
        """Build a HSReplay meta URL.

        HSReplay meta filters are commonly controlled by the URL fragment (the
        portion after #). That fragment is only meaningful in a real browser.
        """

        base = urljoin(self.base_url + "/", "meta/")

        # Best-effort mapping based on observed HSReplay conventions.
        frag: Dict[str, str] = {
            "tab": "archetypes",
            "format": "STANDARD" if format_norm == "standard" else "WILD",
            "rankRange": rank_norm.upper(),
            "region": "ALL",
        }
        if class_norm:
            frag["playerClass"] = class_norm.upper()

        frag_str = "&".join(f"{k}={v}" for k, v in frag.items())
        return f"{base}#{frag_str}"

    # -----------------
    # Robots.txt
    # -----------------

    def _assert_allowed_by_robots(self, url: str) -> None:
        if self._robots is None:
            rp = RobotFileParser()
            robots_url = urljoin(self.base_url + "/", "robots.txt")
            try:
                self._rate_limiter.sleep_if_needed()
                txt = self._session.get(robots_url, timeout=15).text
                rp.parse(txt.splitlines())
            except Exception as e:
                # If robots fetch fails, be conservative but do not hard fail.
                logger.warning("Failed to fetch/parse robots.txt (%s): %s", robots_url, e)
                rp = None  # type: ignore[assignment]
            self._robots = rp

        if not self._robots:
            return

        ua = self._session.headers.get("User-Agent", "*")
        if not self._robots.can_fetch(ua, url):
            raise PermissionError(f"robots.txt disallows fetching: {url}")

    # -----------------
    # Parsing helpers
    # -----------------

    def _parse_from_embedded_json(self, html: str) -> List[Dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")

        # Next.js convention
        next_data = soup.find("script", attrs={"id": "__NEXT_DATA__"})
        if next_data and next_data.string:
            try:
                obj = json.loads(next_data.string)
                return self._extract_decks_from_unknown_json(obj)
            except Exception:
                pass

        # window.__INITIAL_STATE__=<json>;
        m = re.search(r"window\.__INITIAL_STATE__\s*=\s*(\{.*?\})\s*;", html, re.DOTALL)
        if m:
            try:
                obj = json.loads(m.group(1))
                return self._extract_decks_from_unknown_json(obj)
            except Exception:
                pass

        return []

    def _extract_decks_from_unknown_json(self, obj: Any) -> List[Dict[str, Any]]:
        """Walk arbitrary JSON and look for deck-like objects."""

        found: List[Dict[str, Any]] = []

        def walk(node: Any) -> None:
            if isinstance(node, dict):
                # Heuristic: deck objects often contain a name/archetype and winrate.
                keys = {k.lower() for k in node.keys()}
                if ("winrate" in keys or "win_rate" in keys) and ("archetype" in keys or "name" in keys):
                    name = node.get("name") or node.get("archetype")
                    win = node.get("winrate") or node.get("win_rate")
                    play = node.get("popularity") or node.get("playrate") or node.get("play_rate")
                    deck_code = node.get("deck_code") or node.get("deckCode") or node.get("deckstring")
                    url = node.get("url")

                    if isinstance(name, str) and name.strip():
                        found.append(
                            {
                                "name": name.strip(),
                                "archetype": node.get("archetype"),
                                "win_rate": self._coerce_percent(win),
                                "play_rate": self._coerce_percent(play),
                                "deck_code": deck_code if isinstance(deck_code, str) else "",
                                "url": url if isinstance(url, str) else "",
                            }
                        )

                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)

        walk(obj)

        # De-dup by name/url
        seen = set()
        out = []
        for d in found:
            key = (d.get("url") or "") + "|" + (d.get("name") or "")
            if key in seen:
                continue
            seen.add(key)
            out.append(d)
        return out

    def _parse_from_dom(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        decks: List[Dict[str, Any]] = []

        # Find candidate deck links.
        links = soup.find_all("a", href=True)
        deck_links = [a for a in links if "/decks/" in (a.get("href") or "")]

        for a in deck_links:
            href = a.get("href") or ""
            # Name can be within link text or nearby heading.
            name = " ".join(a.get_text(" ", strip=True).split())
            if not name:
                # try parent container
                parent = a.find_parent(["li", "tr", "div"])
                if parent:
                    name = " ".join(parent.get_text(" ", strip=True).split())

            if not name:
                continue

            container = a.find_parent(["li", "tr", "div"]) or a
            text = " ".join(container.get_text(" ", strip=True).split())
            percents = self._extract_percents(text)
            win_rate = percents[0] if percents else 0.0
            play_rate = percents[1] if len(percents) > 1 else 0.0

            decks.append(
                {
                    "name": name,
                    "url": href,
                    "win_rate": win_rate,
                    "play_rate": play_rate,
                    "deck_code": "",
                }
            )

        # Try to avoid returning hundreds of duplicates.
        seen = set()
        out = []
        for d in decks:
            key = (d.get("url") or "")
            if key in seen:
                continue
            seen.add(key)
            out.append(d)

        return out

    def _extract_percents(self, text: str) -> List[float]:
        # Collect all occurrences of N.N% / N%
        vals = []
        for m in re.finditer(r"(\d{1,3}(?:\.\d+)?)%", text):
            try:
                vals.append(float(m.group(1)))
            except Exception:
                continue
        return vals

    def _extract_deck_code(self, html: str) -> str:
        # A deckstring is a base64-ish string that often starts with AAE
        # (though not guaranteed). Keep it reasonably strict to avoid false hits.
        m = re.search(r"\b(AAE[A-Za-z0-9+/=]{20,})\b", html)
        if m:
            return m.group(1)

        # Some pages embed it under a JSON key.
        m = re.search(r"\bdeck(?:string|_code|Code)\b\s*[:=]\s*\"(AAE[^\"]+)\"", html)
        if m:
            return m.group(1)

        logger.warning("No deck code found in deck page HTML")
        return ""

    def _coerce_percent(self, v: Any) -> float:
        if v is None:
            return 0.0
        if isinstance(v, (int, float)):
            # Some sources use 0..1, others 0..100
            return float(v * 100.0) if 0 < v <= 1 else float(v)
        if isinstance(v, str):
            m = re.search(r"(\d{1,3}(?:\.\d+)?)", v)
            return float(m.group(1)) if m else 0.0
        return 0.0

    def _infer_class_archetype(self, name: str, fallback_class: Optional[str]) -> tuple[str, str]:
        # If the deck name ends in a known class, split it.
        for cls in sorted(_CLASS_ALIASES.values(), key=len, reverse=True):
            if name.lower().endswith(cls.lower()):
                archetype = name[: -len(cls)].strip()
                return cls, archetype or name
        return fallback_class or "Unknown", name

    # -----------------
    # Playwright fallback
    # -----------------

    def _fetch_with_playwright_if_available(self, url: str) -> str:
        """Attempt to fetch page with Playwright if the package is installed.

        This is a best-effort mechanism intended for pages that require
        JavaScript to render (or are blocked for non-browser clients).
        """

        try:
            from playwright.sync_api import sync_playwright  # type: ignore
        except Exception:
            return ""

        self._rate_limiter.sleep_if_needed()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(
                    user_agent=self._session.headers.get("User-Agent"),
                    locale="en-US",
                    viewport={"width": 1280, "height": 720},
                )
                page = context.new_page()
                page.goto(url, wait_until="networkidle", timeout=60000)
                page.wait_for_timeout(5000)
                content = page.content()
                context.close()
                browser.close()

            logger.info("Fetched via Playwright: %s (%s bytes)", url, len(content))
            return content
        except Exception as e:
            logger.warning("Playwright fetch failed: %s", e)
            return ""
