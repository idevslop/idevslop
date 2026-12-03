#!/usr/bin/env python3
"""Generate the monochrome SVG dashboard used by github.com/idevslop.

The script pulls live account data from the GitHub GraphQL API and rewrites
the graphs in assets/. Run it by hand, or let the scheduled workflow
(.github/workflows/refresh-profile-assets.yml) do it every six hours.

    GITHUB_TOKEN=$(gh auth token) PROFILE_LOGIN=idevslop python scripts/generate_profile_assets.py

Only the Python standard library is required.
"""
from __future__ import annotations

import base64
import datetime as dt
import json
import os
import pathlib
import re
import urllib.request
import xml.sax.saxutils as xml

LOGIN = os.environ.get("PROFILE_LOGIN", "idevslop")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

INK = "#f2f2f2"
MUTED = "#8a8a8a"
DIM = "#5c5c5c"
LINE = "#242424"
PANEL = "#101010"
BG = "#0b0b0b"
UI = "Segoe UI, Inter, -apple-system, Helvetica Neue, Arial, sans-serif"
MONO = "Cascadia Mono, SFMono-Regular, Consolas, monospace"

FEATURED = {
    "name": "SESHAT ARCHIVE",
    "tagline": "A native Rust/egui reader for exported Patreon channels.",
    "lines": 2618,
    "modules": 4,
    "players": 3,
    "webviews": 0,
    "commits": 1,
}


def esc(value: object) -> str:
    return xml.escape(str(value), {'"': "&quot;"})


def txt(x, y, value, size=15, fill=INK, weight=400, anchor="start", mono=False,
        tracking=None, opacity=None):
    attrs = [
        f'x="{x}"', f'y="{y}"', f'fill="{fill}"',
        f'font-family="{MONO if mono else UI}"', f'font-size="{size}"',
    ]
    if weight != 400:
        attrs.append(f'font-weight="{weight}"')
    if anchor != "start":
        attrs.append(f'text-anchor="{anchor}"')
    if tracking is not None:
        attrs.append(f'letter-spacing="{tracking}"')
    if opacity is not None:
        attrs.append(f'opacity="{opacity}"')
    return f'<text {" ".join(attrs)}>{esc(value)}</text>'


def star(cx, cy, scale=1.0, fill="none", stroke="#6d6d6d", width=1.5, opacity=1.0):
    path = (
        "M0 -96 L13.9 -30.5 L83.4 -46.4 L37.4 5.7 L84 56.4 "
        "L14.4 39.5 L0 105 L-14.4 39.5 L-84 56.4 L-37.4 5.7 "
        "L-83.4 -46.4 L-13.9 -30.5 Z"
    )
    return (
        f'<g transform="translate({cx} {cy}) scale({scale})" opacity="{opacity}">'
        f'<path d="{path}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" '
        f'stroke-linejoin="round"/></g>'
    )


def mark(cx, cy, scale=1.0, ring=True):
    s_path = ("M45 18C35 12 22 15 20 24C18 33 30 32 38 35C46 38 47 48 39 51"
              "C31 54 22 52 18 47")
    parts = []
    if ring:
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{82 * scale:.1f}" fill="none" stroke="#3a3a3a" stroke-width="1.4"/>')
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{72 * scale:.1f}" fill="#0f0f0f" stroke="#7a7a7a" stroke-width="1.4"/>')
    parts.append(
        f'<g transform="translate({cx - 32 * scale * 1.55:.2f} {cy - 32 * scale * 1.55:.2f}) '
        f'scale({scale * 1.55:.3f})">'
        f'<path d="{s_path}" fill="none" stroke="#ffffff" stroke-width="7" '
        f'stroke-linecap="round" stroke-linejoin="round"/></g>'
    )
    return "".join(parts)


def panel(x, y, w, h, r=12):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" '
            f'fill="{PANEL}" stroke="{LINE}"/>')


def fetch() -> dict:
    if not TOKEN:
        raise SystemExit("Set GITHUB_TOKEN or GH_TOKEN first (gh auth token).")
    query = """
    query($login: String!) {
      user(login: $login) {
        createdAt
        avatarUrl(size: 256)
        followers { totalCount }
        publicRepos: repositories(privacy: PUBLIC) { totalCount }
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks { contributionDays { date contributionCount } }
          }
        }
        repositories(first: 100, ownerAffiliations: OWNER) {
          totalCount
          nodes {
            name description isPrivate stargazerCount
            languages(first: 10) { edges { size node { name } } }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": LOGIN}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "seshat-profile-generator",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if "errors" in body:
        raise SystemExit(body["errors"])
    return body["data"]["user"]


def fetch_avatar(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "seshat-profile-generator"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return base64.b64encode(response.read()).decode("ascii")


def banner(data, today, day_number, total_contributions, avatar_b64) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="460" viewBox="0 0 1600 460" role="img" aria-labelledby="title desc">
  <title id="title">idevslop</title>
  <desc id="desc">Monochrome profile banner for idevslop, independent software for niche interests.</desc>
  <defs>
    <radialGradient id="glow" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#ffffff" stop-opacity="0.10"/>
      <stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="edge" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#ffffff" stop-opacity="0.55"/>
      <stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
    <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
      <path d="M40 0H0V40" fill="none" stroke="#191919" stroke-width="1"/>
    </pattern>
    <clipPath id="avatarClip"><circle cx="168" cy="230" r="72"/></clipPath>
  </defs>

  <rect width="1600" height="460" fill="{BG}"/>
  <rect width="1600" height="460" fill="url(#grid)"/>
  <ellipse cx="1290" cy="220" rx="380" ry="280" fill="url(#glow)"/>

  <g fill="none" stroke="#262626" stroke-width="1.25">
    <circle cx="1300" cy="230" r="76"/>
    <circle cx="1300" cy="230" r="132"/>
    <circle cx="1300" cy="230" r="188"/>
    <circle cx="1300" cy="230" r="244"/>
  </g>
  {star(1300, 230, 0.92, fill="none", stroke="#5a5a5a")}
  <g fill="#333333">
    <rect x="1170" y="402" width="260" height="6" rx="3"/>
    <rect x="1194" y="416" width="212" height="6" rx="3"/>
    <rect x="1220" y="430" width="160" height="6" rx="3"/>
  </g>

  <circle cx="168" cy="230" r="82" fill="none" stroke="#3a3a3a" stroke-width="1.4"/>
  <circle cx="168" cy="230" r="72" fill="#0f0f0f"/>
  <image href="data:image/png;base64,{avatar_b64}" x="96" y="158" width="144" height="144"
         clip-path="url(#avatarClip)" preserveAspectRatio="xMidYMid slice"/>
  <circle cx="168" cy="230" r="72" fill="none" stroke="#7a7a7a" stroke-width="1.4"/>

  {txt(292, 190, "IDEVSLOP", 98, INK, 600, tracking=12)}
  {txt(296, 236, "INDEPENDENT SOFTWARE · EST. 2026", 13, MUTED, mono=True, tracking=3)}
  {txt(296, 300, "clanker coded apps to serve my niche interests,", 18, "#c9c9c9")}
  {txt(296, 326, "and possibly yours too.", 18, "#c9c9c9")}
  {txt(296, 410, "GITHUB.COM/IDEVSLOP", 12, "#6f6f6f", mono=True, tracking=2)}
  {txt(292, 436, "THE ARCHIVE IS JUST BEGINNING", 11, "#3f3f3f", mono=True, tracking=2)}

  {txt(1524, 52, "PROFILE / 001", 12, "#6f6f6f", anchor="end", mono=True, tracking=2)}
  {txt(1524, 74, "MONOCHROME / BY DESIGN", 11, "#454545", anchor="end", mono=True, tracking=2)}
  <path d="M0 459H1600" stroke="#232323" stroke-width="1"/>
  <path d="M0 0H380" stroke="url(#edge)" stroke-width="2"/>
</svg>
'''


def dashboard(data, today, day_number, total_contributions, language_count, repo_count, private_count, stars) -> str:
    cells = [
        ("REPOSITORIES", str(repo_count), f"{private_count} private" if private_count else "all public"),
        ("LANGUAGES", str(language_count), "across all repos"),
        ("LINES OF RUST", f"{FEATURED['lines']:,}", "in Seshat Archive"),
        ("STARS", str(stars), "earned so far"),
    ]
    parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="300" viewBox="0 0 1200 300" role="img" aria-labelledby="title desc">
  <title id="title">Signal</title>
  <desc id="desc">{repo_count} repositories, {total_contributions} contributions, {language_count} languages and {stars} stars.</desc>
  <rect width="1200" height="300" rx="16" fill="{BG}" stroke="{LINE}"/>
  {txt(48, 62, "SIGNAL", 22, INK, 600, tracking=8)}
  {txt(1152, 62, f"SNAPSHOT · {today.isoformat()}", 11, DIM, anchor="end", mono=True, tracking=2)}
  <path d="M48 82H1152" stroke="{LINE}" stroke-width="1"/>''']
    for index, (label, value, note) in enumerate(cells):
        x = 48 + index * 288
        parts.append(panel(x, 108, 240, 148, 10))
        parts.append(f'<path d="M{x + 20} 128H{x + 56}" stroke="#4a4a4a" stroke-width="2"/>')
        parts.append(txt(x + 20, 196, value, 50, INK, 600))
        parts.append(txt(x + 20, 224, label, 10, MUTED, mono=True, tracking=2))
        parts.append(txt(x + 20, 242, note, 11, "#5f5f5f"))
    parts.append(txt(48, 282, "AUTHENTICATED SNAPSHOT · PRIVATE REPOSITORIES INCLUDED", 9, "#3f3f3f", mono=True, tracking=1.5))
    parts.append("</svg>\n")
    return "".join(parts)


def activity(data, today, total_contributions) -> str:
    weeks = data["contributionsCollection"]["contributionCalendar"]["weeks"]
    first_entry = None
    for week in weeks:
        for day in week["contributionDays"]:
            if day["contributionCount"] > 0 and dt.date.fromisoformat(day["date"]) <= today:
                first_entry = dt.date.fromisoformat(day["date"])
                break
        if first_entry:
            break

    cell, gap = 14, 3
    start_x, start_y = 70, 116
    colors = ["#161616", "#3b3b3b", "#666666", "#9a9a9a", "#ededed"]

    def level(count):
        if count == 0:
            return 0
        if count < 3:
            return 1
        if count < 6:
            return 2
        if count < 10:
            return 3
        return 4

    parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="300" viewBox="0 0 1200 300" role="img" aria-labelledby="title desc">
  <title id="title">Contribution activity</title>
  <desc id="desc">{total_contributions} contributions in the last twelve months.</desc>
  <rect width="1200" height="300" rx="16" fill="{BG}" stroke="{LINE}"/>
  {txt(48, 62, "ACTIVITY", 22, INK, 600, tracking=8)}
  {txt(1152, 62, f"SINCE {today.isoformat()}", 11, DIM, anchor="end", mono=True, tracking=2)}
  <path d="M48 82H1152" stroke="{LINE}" stroke-width="1"/>''']

    # Month labels at transitions, with at least three weeks between labels.
    labels = []
    previous_month = None
    last_index = -99
    for index, week in enumerate(weeks):
        current = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        if current.month != previous_month:
            if index - last_index >= 3:
                labels.append((index, current))
                last_index = index
            previous_month = current.month
    if last_index < len(weeks) - 2:
        current = dt.date.fromisoformat(weeks[-1]["contributionDays"][0]["date"])
        last_month = dt.date.fromisoformat(weeks[last_index]["contributionDays"][0]["date"]).month
        if current.month != last_month:
            labels.append((len(weeks) - 1, current))
    for index, moment in labels:
        suffix = f" '{str(moment.year)[2:]}" if index == 0 or index == len(weeks) - 1 else ""
        parts.append(txt(start_x + index * (cell + gap), 102,
                         moment.strftime("%b").upper() + suffix, 8, "#5a5a5a", mono=True, tracking=1))

    for index, week in enumerate(weeks):
        for row, day in enumerate(week["contributionDays"]):
            date = dt.date.fromisoformat(day["date"])
            count = day["contributionCount"]
            x = start_x + index * (cell + gap)
            y = start_y + row * (cell + gap)
            if date > today:
                parts.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="#0f0f0f" stroke="#181818"/>')
                continue
            color = colors[level(count)]
            halo = ""
            if count and total_contributions <= 5:
                color = "#dedede"
                halo = f'<rect x="{x - 4}" y="{y - 4}" width="{cell + 8}" height="{cell + 8}" rx="5" fill="none" stroke="#5f5f5f" stroke-width="1"/>'
            parts.append(f'{halo}<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{color}"><title>{date.isoformat()} · {count}</title></rect>')

    for row, label in ((1, "MON"), (3, "WED"), (5, "FRI")):
        parts.append(txt(start_x - 12, start_y + row * (cell + gap) + 10, label, 8, "#4f4f4f", anchor="end", mono=True))

    # First-entry callout in the space right of the calendar.
    parts.append(f'<path d="M1002 100V236" stroke="{LINE}" stroke-width="1"/>')
    parts.append(txt(1024, 124, "FIRST ENTRY", 9, MUTED, mono=True, tracking=2))
    parts.append(txt(1024, 182, "001", 46, INK, 600))
    parts.append(txt(1024, 206, (first_entry or today).isoformat(), 10, "#8a8a8a", mono=True, tracking=1))
    parts.append(txt(1024, 224, "SESHAT ARCHIVE", 9, "#5a5a5a", mono=True, tracking=1.5))

    legend_x = 80
    legend_y = 264
    parts.append(txt(legend_x, legend_y, "LESS", 8, "#4f4f4f", mono=True, tracking=1))
    for index, color in enumerate(colors):
        parts.append(f'<rect x="{legend_x + 40 + index * 19}" y="{legend_y - 9}" width="13" height="13" rx="3" fill="{color}"/>')
    parts.append(txt(legend_x + 40 + len(colors) * 19, legend_y, "MORE", 8, "#4f4f4f", mono=True, tracking=1))
    parts.append(txt(1152, legend_y, "THE ARCHIVE STARTS WITH ONE ENTRY", 9, "#4a4a4a", anchor="end", mono=True, tracking=1.5))
    parts.append("</svg>\n")
    return "".join(parts)


def languages(data) -> str:
    totals = {}
    private = False
    for repo in data["repositories"]["nodes"]:
        private = private or repo["isPrivate"]
        for edge in repo["languages"]["edges"]:
            totals[edge["node"]["name"]] = totals.get(edge["node"]["name"], 0) + edge["size"]
    ordered = sorted(totals.items(), key=lambda item: item[1], reverse=True)
    total = sum(totals.values()) or 1
    top = ordered[:3]
    used = sum(size for _, size in top)
    if len(ordered) > 3:
        top.append(("Other", total - used))

    parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="250" viewBox="0 0 1200 250" role="img" aria-labelledby="title desc">
  <title id="title">Languages</title>
  <desc id="desc">Language breakdown across all repositories.</desc>
  <rect width="1200" height="250" rx="16" fill="{BG}" stroke="{LINE}"/>
  {txt(48, 62, "LANGUAGES", 22, INK, 600, tracking=8)}
  {txt(1152, 62, f"{total:,} BYTES · {len(ordered)} LANGUAGE{'S' if len(ordered) != 1 else ''}", 11, DIM, anchor="end", mono=True, tracking=2)}
  <path d="M48 82H1152" stroke="{LINE}" stroke-width="1"/>''']

    x = 60
    bar_y, bar_h = 118, 30
    shades = ["#ededed", "#8f8f8f", "#4a4a4a", "#2e2e2e"]
    for index, (name, size) in enumerate(top):
        share = size / total
        width = max(2, round(share * 1080))
        if index == len(top) - 1:
            width = max(2, 1080 - (x - 60))
        parts.append(f'<rect x="{x}" y="{bar_y}" width="{width}" height="{bar_h}" rx="3" fill="{shades[index % len(shades)]}"><title>{name} · {size:,} bytes</title></rect>')
        x += width

    for index, (name, size) in enumerate(top[:3]):
        lx = 60 + index * 300
        parts.append(f'<rect x="{lx}" y="190" width="10" height="10" rx="2" fill="{shades[index]}"/>')
        parts.append(txt(lx + 18, 199, name, 13, "#d6d6d6"))
        parts.append(txt(lx + 18, 217, f"{size:,} B · {size / total * 100:.1f}%", 10, DIM, mono=True))

    note = "AUTHENTICATED SNAPSHOT"
    if private:
        note += " · PRIVATE INCLUDED"
    parts.append(txt(48, 236, note, 9, "#3f3f3f", mono=True, tracking=1.5))
    parts.append("</svg>\n")
    return "".join(parts)


def featured(today, day_number) -> str:
    f = FEATURED
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="380" viewBox="0 0 1200 380" role="img" aria-labelledby="title desc">
  <title id="title">Featured build: Seshat Archive</title>
  <desc id="desc">{esc(f["tagline"])} {f["lines"]:,} lines of Rust across {f["modules"]} modules.</desc>
  <defs>
    <linearGradient id="fg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#ffffff" stop-opacity="0.05"/>
      <stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="380" rx="16" fill="{BG}" stroke="{LINE}"/>
  <rect width="1200" height="380" rx="16" fill="url(#fg)"/>

  {txt(56, 62, "FEATURED / PRIVATE BUILD", 11, MUTED, mono=True, tracking=3)}
  {txt(56, 132, f["name"], 52, INK, 600, tracking=3)}
  {txt(56, 170, f["tagline"], 16, "#bdbdbd")}

  {panel(56, 208, 700, 64, 10)}
  {txt(76, 236, f"{f['lines']:,}", 24, INK, 600)}
  {txt(76, 258, "LINES OF RUST", 9, MUTED, mono=True, tracking=1.5)}
  {txt(236, 236, str(f["modules"]), 24, INK, 600)}
  {txt(236, 258, "MODULES", 9, MUTED, mono=True, tracking=1.5)}
  {txt(372, 236, str(f["players"]), 24, INK, 600)}
  {txt(372, 258, "PLAYERS", 9, MUTED, mono=True, tracking=1.5)}
  {txt(506, 236, str(f["webviews"]), 24, INK, 600)}
  {txt(506, 258, "WEBVIEWS", 9, MUTED, mono=True, tracking=1.5)}
  {txt(624, 236, str(f["commits"]), 24, INK, 600)}
  {txt(624, 258, "COMMITS", 9, MUTED, mono=True, tracking=1.5)}

  {txt(56, 322, "RUST · EGUI · EFRAME · WINDOWS", 10, "#6f6f6f", mono=True, tracking=2)}
  <g transform="translate(1012 334)">
    <rect x="-74" y="-13" width="148" height="26" rx="13" fill="none" stroke="#333333"/>
    <path d="M-58 -2v-6a7 7 0 0 1 14 0v6" fill="none" stroke="#9a9a9a" stroke-width="1.4"/>
    <rect x="-61" y="-3" width="20" height="13" rx="2" fill="none" stroke="#9a9a9a" stroke-width="1.4"/>
    {txt(-34, 4, "SOURCE PRIVATE", 9, "#8a8a8a", mono=True, tracking=1.5)}
  </g>

  <g transform="translate(1000 178)">
    <rect x="-86" y="-72" width="172" height="144" rx="10" fill="#0d0d0d" stroke="#333333"/>
    <rect x="-86" y="-72" width="172" height="24" rx="10" fill="#151515" stroke="#333333"/>
    <circle cx="-72" cy="-60" r="2.4" fill="#4a4a4a"/>
    <circle cx="-62" cy="-60" r="2.4" fill="#4a4a4a"/>
    <circle cx="-52" cy="-60" r="2.4" fill="#4a4a4a"/>
    {star(0, 6, 0.42, fill="#ffffff", stroke="#7a7a7a")}
    <rect x="-66" y="42" width="46" height="18" rx="3" fill="#1c1c1c" stroke="#2e2e2e"/>
    <rect x="-12" y="42" width="46" height="18" rx="3" fill="#1c1c1c" stroke="#2e2e2e"/>
    <rect x="42" y="42" width="30" height="18" rx="3" fill="#1c1c1c" stroke="#2e2e2e"/>
  </g>

  {txt(1152, 62, f"DAY {day_number:03d}", 10, "#4a4a4a", anchor="end", mono=True, tracking=2)}
</svg>
'''


def strip_shell(svg: str) -> str:
    body = re.sub(r"^\s*<svg[^>]*>", "", svg)
    body = re.sub(r"</svg>\s*$", "", body)
    body = re.sub(r"<title.*?</title>", "", body, flags=re.S)
    body = re.sub(r"<desc.*?</desc>", "", body, flags=re.S)
    body = re.sub(
        r'<rect width="1200" height="\d+" rx="16" fill="#0b0b0b" stroke="#242424"\s*/>',
        "",
        body,
        count=1,
    )
    return body.strip()


def stack(signal_svg: str, calendar_svg: str, language_svg: str) -> str:
    signal = strip_shell(signal_svg)
    calendar = strip_shell(calendar_svg)
    language = strip_shell(language_svg)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="850" viewBox="0 0 1200 850" role="img" aria-labelledby="title desc">
  <title id="title">Signal, activity and languages</title>
  <desc id="desc">A single panel with repository signal, contribution activity and language mix.</desc>
  <rect width="1200" height="850" rx="16" fill="{BG}" stroke="{LINE}"/>
  <g transform="translate(0 0)">{signal}</g>
  <g transform="translate(0 300)">{calendar}</g>
  <g transform="translate(0 600)">{language}</g>
  <path d="M48 300H1152" stroke="{LINE}" stroke-width="1"/>
  <path d="M48 600H1152" stroke="{LINE}" stroke-width="1"/>
</svg>
'''


def rule() -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="48" viewBox="0 0 1200 48" role="img" aria-label="Divider">
  <path d="M0 24H540" stroke="#3a3a3a" stroke-width="1"/>
  <path d="M660 24H1200" stroke="#3a3a3a" stroke-width="1"/>
  <rect x="586" y="10" width="28" height="28" rx="6" fill="none" stroke="#4a4a4a"/>
  <g transform="translate(592 16) scale(0.25)">
    <path d="M45 18C35 12 22 15 20 24C18 33 30 32 38 35C46 38 47 48 39 51C31 54 22 52 18 47"
          stroke="#d8d8d8" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
  </g>
</svg>
'''


def main():
    data = fetch()
    today = dt.date.today()
    created = dt.date.fromisoformat(data["createdAt"][:10])
    day_number = max(1, (today - created).days + 1)
    calendar = data["contributionsCollection"]["contributionCalendar"]
    total_contributions = calendar["totalContributions"]
    repos = data["repositories"]
    repo_count = repos["totalCount"]
    private_count = sum(1 for repo in repos["nodes"] if repo["isPrivate"])
    stars = sum(repo["stargazerCount"] for repo in repos["nodes"])
    langs = {edge["node"]["name"] for repo in repos["nodes"] for edge in repo["languages"]["edges"]}

    avatar_b64 = fetch_avatar(data["avatarUrl"])
    ASSETS.mkdir(parents=True, exist_ok=True)
    signal_svg = dashboard(data, today, day_number, total_contributions,
                           len(langs), repo_count, private_count, stars)
    calendar_svg = activity(data, today, total_contributions)
    language_svg = languages(data)
    outputs = {
        "hero-avatar.svg": banner(data, today, day_number, total_contributions, avatar_b64),
        "signal.svg": signal_svg,
        "calendar.svg": calendar_svg,
        "language-mix.svg": language_svg,
        "stack.svg": stack(signal_svg, calendar_svg, language_svg),
        "featured-build.svg": featured(today, day_number),
        "rule.svg": rule(),
    }
    for name, content in outputs.items():
        (ASSETS / name).write_text(content, encoding="utf-8", newline="\n")
        print(f"wrote assets/{name}")

    summary = {
        "day": day_number,
        "repositories": repo_count,
        "private": private_count,
        "stars": stars,
        "contributions": total_contributions,
        "languages": sorted(langs),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
