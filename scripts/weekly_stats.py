"""Build last week's GoatCounter stats as a Markdown report.

Reads GOATCOUNTER_TOKEN (and optionally GOATCOUNTER_SITE) from the environment,
covers the last full Monday-to-Sunday week, and prints the report title on the
first line followed by the Markdown body.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.error
import urllib.request
from datetime import date, timedelta

SITE = os.environ.get("GOATCOUNTER_SITE", "https://rachmurali02.goatcounter.com")
SECTION_PREFIX = "section-"


def api(path: str, **params) -> dict:
    url = f"{SITE}/api/v0{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {os.environ['GOATCOUNTER_TOKEN']}",
        "Content-Type": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", "replace")[:500]
        sys.exit(f"GoatCounter returned {err.code} for {path} {params}: {detail}")


def last_week(today: date) -> tuple[date, date]:
    """The most recent full Monday-to-Sunday week before today."""
    end = today - timedelta(days=today.weekday() + 1)  # last Sunday
    return end - timedelta(days=6), end


def page_name(hit: dict) -> str:
    """A short, table-safe name: 'One Indian Girl' rather than the full tab title."""
    if hit.get("path") == "/":
        return "Homepage"
    name = (hit.get("title") or hit.get("path", "")).split(" | ")[0]
    return name.replace("Section: ", "").replace("|", "\\|")


def count(entry: dict) -> int:
    return int(entry.get("count", entry.get("count_unique", 0)) or 0)


def fetch(start: date, end: date) -> dict:
    span = {"start": start.isoformat(), "end": end.isoformat()}
    prev = {"start": (start - timedelta(days=7)).isoformat(), "end": (end - timedelta(days=7)).isoformat()}
    total = api("/stats/total", **span)
    hits, offset = [], 0
    while True:
        page = api("/stats/hits", limit=100, offset=offset, **span)
        hits += page.get("hits", [])
        if not page.get("more"):
            break
        offset += 100
    return {
        "total": total,
        "prev_total": api("/stats/total", **prev),
        "hits": hits,
        "refs": api("/stats/toprefs", limit=10, **span).get("stats", []),
    }


def render(data: dict, start: date, end: date) -> tuple[str, str]:
    total = int(data["total"].get("total", 0))
    prev = int(data["prev_total"].get("total", 0))
    if prev:
        change = f"{(total - prev) / prev:+.0%} vs the week before ({prev})"
    else:
        change = "no visits the week before"

    pages = sorted((h for h in data["hits"] if not h.get("event")), key=count, reverse=True)
    sections = sorted((h for h in data["hits"] if h.get("event") and h.get("path", "").startswith(SECTION_PREFIX)),
                      key=count, reverse=True)

    week = f"{start:%b} {start.day} – {end:%b} {end.day}, {end.year}"
    lines = [f"**{total} visits** this week, {change}.", ""]

    lines += ["### Homepage sections", ""]
    if sections:
        lines += ["| Section | Views |", "|---|---:|"]
        lines += [f"| {page_name(h)} | {count(h)} |" for h in sections]
    else:
        lines.append("_No section views this week._")

    lines += ["", "### Top pages", ""]
    if pages:
        lines += ["| Page | Visits |", "|---|---:|"]
        lines += [f"| [{page_name(h)}](https://rachmurali02.github.io{h['path']}) | {count(h)} |"
                  for h in pages[:15]]
    else:
        lines.append("_No page visits this week._")

    refs = [r for r in data["refs"] if count(r)]
    lines += ["", "### Where visitors came from", ""]
    if refs:
        lines += ["| Source | Visits |", "|---|---:|"]
        for r in refs:
            source = (r.get("name") or "(direct or unknown)").replace("|", "\\|")
            lines.append(f"| {source} | {count(r)} |")
    else:
        lines.append("_No referrers recorded this week._")

    lines += ["", f"Full dashboard: {SITE}/"]
    return f"Site stats: {week}", "\n".join(lines)


def main() -> None:
    start, end = last_week(date.today())
    title, body = render(fetch(start, end), start, end)
    sys.stdout.write(title + "\n" + body + "\n")


if __name__ == "__main__":
    main()
