#!/usr/bin/env python3
"""Build the daily Mallorca newsroom edition from weather and RSS sources."""

from __future__ import annotations

import json
import logging
import os
import re
import sys
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen

import feedparser

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "edition.json"
USER_AGENT = "mallorca-newsroom/1.0 (+https://github.com/)"
MAX_HEADLINES = 10
MAX_STORIES_PER_PUBLISHER = 2
REQUEST_TIMEOUT = 30

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
LOGGER = logging.getLogger(__name__)

FEEDS = {
    "world": [
        ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
        ("The Guardian", "https://www.theguardian.com/world/rss"),
        ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
        ("Deutsche Welle", "https://rss.dw.com/xml/rss-en-all"),
        ("France 24", "https://www.france24.com/en/rss"),
        ("NPR", "https://feeds.npr.org/1001/rss.xml"),
        ("Sky News", "https://feeds.skynews.com/feeds/rss/world.xml"),
    ],
    "sport": [
        ("BBC Sport", "https://feeds.bbci.co.uk/sport/rss.xml"),
        ("Sky Sports", "https://www.skysports.com/rss/12040"),
        ("ESPN", "https://www.espn.com/espn/rss/news"),
        ("The Guardian Sport", "https://www.theguardian.com/uk/sport/rss"),
    ],
    "tech_science": [
        ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index"),
        ("The Verge", "https://www.theverge.com/rss/index.xml"),
        ("WIRED", "https://www.wired.com/feed/rss"),
        ("TechCrunch", "https://techcrunch.com/feed/"),
    ],
    "spanish_news": [
        ("BBC Mundo", "https://feeds.bbci.co.uk/mundo/rss.xml"),
        ("El País", "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada"),
        ("Última Hora", "https://www.ultimahora.es/feed.rss"),
    ],
}

FEED_RESULTS: list[dict[str, Any]] = []


def fetch(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
        return response.read()


def entry_date(entry: Any) -> str:
    raw = entry.get("published") or entry.get("updated")
    if not raw:
        return ""
    try:
        date = parsedate_to_datetime(raw)
    except (TypeError, ValueError, OverflowError):
        try:
            date = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        except (TypeError, ValueError, OverflowError):
            return ""
    if date.tzinfo is None:
        date = date.replace(tzinfo=timezone.utc)
    return date.astimezone(timezone.utc).isoformat()


def normalize_url(url: str) -> str:
    parts = urlsplit(url.strip())
    query = [(key, value) for key, value in parse_qsl(parts.query) if not key.lower().startswith("utm_")]
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, urlencode(query), ""))


def normalize_title(title: str) -> str:
    title = re.sub(r"[^\w\s]", " ", unescape(title).casefold())
    return re.sub(r"\s+", " ", title).strip()


def clean_entry(entry: Any, source: str) -> dict[str, str] | None:
    title = str(entry.get("title", "")).strip()
    link = str(entry.get("link", "")).strip()
    if not title or not link:
        return None
    return {
        "title": title,
        "source": source,
        "published": entry_date(entry),
        "url": link,
        "summary": str(entry.get("summary", "")).strip(),
    }


def remove_duplicates(stories: list[dict[str, str]]) -> list[dict[str, str]]:
    unique: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()
    for story in stories:
        url = normalize_url(story["url"])
        title = normalize_title(story["title"])
        if not url or url in seen_urls or not title or title in seen_titles:
            continue
        story["url"] = url
        seen_urls.add(url)
        seen_titles.add(title)
        unique.append(story)
    return unique


def publication_sort_key(story: dict[str, str]) -> datetime:
    if not story["published"]:
        return datetime.min.replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(story["published"])


def select_stories(candidates: list[dict[str, str]]) -> list[dict[str, str]]:
    ranked = sorted(remove_duplicates(candidates), key=publication_sort_key, reverse=True)
    selected: list[dict[str, str]] = []
    publisher_counts: dict[str, int] = {}
    for story in ranked:
        if publisher_counts.get(story["source"], 0) >= MAX_STORIES_PER_PUBLISHER:
            continue
        selected.append(story)
        publisher_counts[story["source"]] = publisher_counts.get(story["source"], 0) + 1
        if len(selected) == MAX_HEADLINES:
            break
    return selected


def collect_headlines(section: str) -> list[dict[str, str]]:
    candidates: list[dict[str, str]] = []
    for source, url in FEEDS[section]:
        try:
            parsed = feedparser.parse(fetch(url))
            if parsed.bozo and not parsed.entries:
                raise ValueError(f"malformed feed: {parsed.bozo_exception}")
            received = len(parsed.entries)
            FEED_RESULTS.append({"section": section, "publisher": source, "url": url, "status": "ok", "entries": received})
            LOGGER.info("%s: %d entries from %s", source, received, url)
            for entry in parsed.entries:
                item = clean_entry(entry, source)
                if item:
                    candidates.append(item)
        except Exception as exc:  # noqa: BLE001 - one bad feed must not stop edition creation
            FEED_RESULTS.append({"section": section, "publisher": source, "url": url, "status": "failed", "entries": 0, "reason": str(exc)})
            LOGGER.warning("%s: feed failed (%s): %s", source, url, exc)
    return select_stories(candidates)


def collect_weather() -> dict[str, Any]:
    url = (
        "https://api.open-meteo.com/v1/forecast?"
        "latitude=39.7211&longitude=2.9109&timezone=Europe%2FMadrid"
        "&current=temperature_2m,relative_humidity_2m,weather_code,"
        "wind_speed_10m&daily=weather_code,temperature_2m_max,"
        "temperature_2m_min,precipitation_probability_max&forecast_days=4"
    )
    data = json.loads(fetch(url))
    current = data["current"]
    daily = data["daily"]
    forecast = []
    for index, date in enumerate(daily["time"]):
        forecast.append(
            {
                "date": date,
                "weather_code": daily["weather_code"][index],
                "temperature_max_c": daily["temperature_2m_max"][index],
                "temperature_min_c": daily["temperature_2m_min"][index],
                "precipitation_probability": daily["precipitation_probability_max"][index],
            }
        )
    return {
        "location": "Inca, Mallorca",
        "provider": "Open-Meteo",
        "current": {
            "temperature_c": current["temperature_2m"],
            "humidity_percent": current["relative_humidity_2m"],
            "weather_code": current["weather_code"],
            "wind_speed_kmh": current["wind_speed_10m"],
        },
        "forecast": forecast,
    }


def build_edition() -> dict[str, Any]:
    generated_at = datetime.now(timezone.utc).isoformat()
    sections = {section: collect_headlines(section) for section in FEEDS}
    return {
        "edition_date": datetime.now().astimezone().date().isoformat(),
        "generated_at": generated_at,
        "timezone": "Europe/Madrid",
        "weather": collect_weather(),
        "sections": sections,
    }


def main() -> int:
    try:
        edition = build_edition()
    except Exception as exc:
        print(f"Failed to build edition: {exc}", file=sys.stderr)
        return 1
    OUTPUT.write_text(json.dumps(edition, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
