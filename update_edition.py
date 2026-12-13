#!/usr/bin/env python3
"""Build the daily Mallorca newsroom edition from weather and RSS sources."""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote
from urllib.request import Request, urlopen

import feedparser

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "edition.json"
USER_AGENT = "mallorca-newsroom/1.0 (+https://github.com/)"
MAX_HEADLINES = 10

FEEDS = {
    "world": [
        ("BBC News", "https://feeds.bbci.co.uk/news/world/rss.xml"),
        ("The Guardian", "https://www.theguardian.com/world/rss"),
    ],
    "sport": [
        ("BBC Sport", "https://feeds.bbci.co.uk/sport/rss.xml"),
        ("The Guardian Sport", "https://www.theguardian.com/sport/rss"),
    ],
    "tech_science": [
        ("BBC Technology", "https://feeds.bbci.co.uk/news/technology/rss.xml"),
        ("The Guardian Technology", "https://www.theguardian.com/technology/rss"),
        ("NASA", "https://www.nasa.gov/rss/dyn/breaking_news.rss"),
    ],
    "spanish_news": [
        ("Google News Spain", "https://news.google.com/rss/search?q="
         + quote("Spain news when:1d") + "&hl=en-US&gl=US&ceid=US:en"),
        ("The Guardian Spain", "https://www.theguardian.com/world/spain/rss"),
    ],
}


def fetch(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=30) as response:
        return response.read()


def entry_date(entry: Any) -> str | None:
    raw = entry.get("published") or entry.get("updated")
    if not raw:
        return None
    try:
        date = parsedate_to_datetime(raw)
    except (TypeError, ValueError, OverflowError):
        return None
    if date.tzinfo is None:
        date = date.replace(tzinfo=timezone.utc)
    return date.astimezone(timezone.utc).isoformat()


def clean_entry(entry: Any, source: str) -> dict[str, str] | None:
    title = str(entry.get("title", "")).strip()
    link = str(entry.get("link", "")).strip()
    if not title or not link:
        return None

    summary = str(entry.get("summary", "")).strip()
    return {
        "title": title,
        "source": source,
        "published": entry_date(entry) or "",
        "url": link,
        "summary": summary,
    }


def collect_headlines(section: str) -> list[dict[str, str]]:
    headlines: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    errors: list[str] = []

    for source, url in FEEDS[section]:
        try:
            parsed = feedparser.parse(fetch(url))
            if parsed.bozo and not parsed.entries:
                raise ValueError("feed could not be parsed")
            for entry in parsed.entries:
                item = clean_entry(entry, source)
                if item and item["url"] not in seen_urls:
                    headlines.append(item)
                    seen_urls.add(item["url"])
                if len(headlines) >= MAX_HEADLINES:
                    return headlines
        except Exception as exc:  # noqa: BLE001 - one bad feed must not stop edition creation
            errors.append(f"{source}: {exc}")

    if not headlines:
        raise RuntimeError(f"No headlines available for {section}: {'; '.join(errors)}")
    return headlines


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
