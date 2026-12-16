#!/usr/bin/env python3
"""Regenerate assets/contribution-graph.svg (Cyber Neon) from live GitHub data.

Robust backend: retries with backoff, validates the payload before touching
the existing SVG, fills any missing dates, and writes atomically so a bad
fetch can never corrupt or blank the profile graph.
"""
import datetime
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request

USER = "tanjeem180hz"
URL = f"https://github.com/users/{USER}/contributions"
OUT = pathlib.Path(__file__).parent / "assets" / "contribution-graph.svg"
COLORS = ["#16102e", "#3b1d7a", "#6d28d9", "#8b5cf6", "#22d3ee"]


def fetch(attempts=4):
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(URL, headers={
                "User-Agent": "Mozilla/5.0 (contribution-graph updater)",
                "Accept": "text/html",
            })
            with urllib.request.urlopen(req, timeout=30) as r:
                if r.status != 200:
                    raise RuntimeError(f"HTTP {r.status}")
                return r.read().decode("utf-8", "replace")
        except (urllib.error.URLError, RuntimeError, TimeoutError) as e:
            last = e
            if i < attempts - 1:
                time.sleep(2 ** i * 2)
    raise RuntimeError(f"fetch failed after {attempts} attempts: {last}")


def parse(html):
    pairs = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*?data-level="(\d)"', html)
    if not pairs:
        pairs = [(d, l) for l, d in
                 re.findall(r'data-level="(\d)"[^>]*?data-date="(\d{4}-\d{2}-\d{2})"', html)]
    by_date = {}
    for d, l in pairs:
        try:
            day = datetime.date.fromisoformat(d)
        except ValueError:
            continue
        level = max(0, min(4, int(l)))
        by_date[day] = max(level, by_date.get(day, 0))
    if len(by_date) < 300:
        raise RuntimeError(f"only {len(by_date)} contribution cells parsed; refusing to overwrite")
    first, last = min(by_date), max(by_date)
    if (last - first).days < 300:
        raise RuntimeError(f"date range too short: {first}..{last}")
    days = []
    d = first
    while d <= last:
        days.append((d, by_date.get(d, 0)))
        d += datetime.timedelta(days=1)
    return days


def render(days):
    start = days[0][0] - datetime.timedelta(days=(days[0][0].weekday() + 1) % 7)
    weeks = ((days[-1][0] - start).days // 7) + 1
    cell, gap, pad = 15, 4, 26
    W = pad * 2 + weeks * (cell + gap)
    H = pad * 2 + 7 * (cell + gap)
    rects = []
    for d, l in days:
        x = pad + ((d - start).days // 7) * (cell + gap)
        y = pad + ((d.weekday() + 1) % 7) * (cell + gap)
        glow = ' filter="url(#glow)"' if l == 4 else ""
        rects.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="4" fill="{COLORS[l]}"{glow}/>')
    today = days[-1][0]
    tx = pad + ((today - start).days // 7) * (cell + gap) + cell / 2
    ty = pad + ((today.weekday() + 1) % 7) * (cell + gap) + cell / 2
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0a0618"/><stop offset="0.55" stop-color="#12082e"/><stop offset="1" stop-color="#04121f"/></linearGradient>
<linearGradient id="border" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7c3aed"/><stop offset="0.5" stop-color="#22d3ee"/><stop offset="1" stop-color="#7c3aed"/><animate attributeName="x1" values="-1;1" dur="5s" repeatCount="indefinite"/><animate attributeName="x2" values="0;2" dur="5s" repeatCount="indefinite"/></linearGradient>
<filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff" stop-opacity="0"/><stop offset="0.5" stop-color="#ffffff" stop-opacity="0.08"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>
</defs>
<rect width="{W}" height="{H}" rx="18" fill="url(#bg)" stroke="url(#border)" stroke-width="2"/>
{''.join(rects)}
<circle cx="{tx}" cy="{ty}" r="4" fill="none" stroke="#22d3ee" stroke-width="2"><animate attributeName="r" values="4;12" dur="1.6s" repeatCount="indefinite"/><animate attributeName="opacity" values="0.9;0" dur="1.6s" repeatCount="indefinite"/></circle>
<rect x="-220" y="0" width="220" height="{H}" fill="url(#sweep)"><animate attributeName="x" values="-220;{W}" dur="5s" repeatCount="indefinite"/></rect>
</svg>
'''


def main():
    days = parse(fetch())
    svg = render(days)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists() and OUT.read_text() == svg:
        print(f"unchanged: {len(days)} days, latest {days[-1][0]}")
        return 0
    tmp = OUT.with_suffix(".svg.tmp")
    tmp.write_text(svg)
    tmp.replace(OUT)  # atomic
    print(f"updated: {len(days)} days, latest {days[-1][0]}, level {days[-1][1]}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
