"""Upcoming events and team results from ctftime.org."""
from datetime import UTC, datetime, timedelta

import aiohttp

API = "https://ctftime.org/api/v1"
# The site refuses requests that don't look like a browser.
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; HolyBot)"}


class CtftimeError(Exception):
    """ctftime.org didn't answer properly."""


async def _get(path, **params):
    timeout = aiohttp.ClientTimeout(total=10)
    try:
        async with (aiohttp.ClientSession(headers=HEADERS, timeout=timeout, trust_env=True)
                    as session, session.get(f"{API}/{path}/", params=params) as answer):
            answer.raise_for_status()
            return await answer.json()
    except (aiohttp.ClientError, TimeoutError, ValueError) as error:
        raise CtftimeError("CTFtime isn't answering. Try again later.") from error


async def upcoming(count=5, now=None):
    """The next events: [{title, url, start, finish, weight, format, online}]."""
    now = now or datetime.now(UTC)
    events = await _get("events", limit=50, start=int(now.timestamp()),
                        finish=int((now + timedelta(days=60)).timestamp()))
    return pick(events, count, now)


def pick(events, count, now):
    found = []
    for event in events:
        start = datetime.fromisoformat(event["start"])
        if start > now and not event.get("onsite"):
            found.append({
                "title": event["title"], "url": event["ctftime_url"], "start": start,
                "finish": datetime.fromisoformat(event["finish"]),
                "weight": float(event.get("weight") or 0), "format": event.get("format") or "",
            })
    return sorted(found, key=lambda e: e["start"])[:count]


async def team(team_id):
    return summary(await _get(f"teams/{team_id}"))


def summary(data):
    """The newest year in which the team has a place."""
    years = {year: r for year, r in (data.get("rating") or {}).items()
             if r.get("rating_place") or r.get("country_place")}
    year = max(years, default=None)
    rating = years.get(year, {})
    return {"name": data["name"], "country": data.get("country") or "", "year": year,
            "logo": data.get("logo") or None, "world": rating.get("rating_place"),
            "national": rating.get("country_place"), "points": rating.get("rating_points")}
