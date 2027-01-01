#!/usr/bin/env python3
"""Generate self-hosted static SVG cards & badges for the 77YoungK GitHub profile README.

Zero external dependencies (Python 3.9+ stdlib only).
Designed to run both in GitHub Actions (via GH_TOKEN / GITHUB_TOKEN / STATS_TOKEN)
and offline via --profile-json / --contrib-json.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import math
import os
import sys
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Profile & theme configuration
# ---------------------------------------------------------------------------
USERNAME = os.environ.get("PROFILE_USERNAME", "77YoungK")
FEATURED_REPOS = [
    "Clean-My-Photos",
    "HelloBoss",
    "BossHunter-YK",
    "EasySave",
]

THEME = {
    "bg": "#061124",
    "bg_dark": "#020814",
    "bg_mid": "#0D3B86",
    "border": "#11468F",
    "title": "#7CE8FF",
    "accent": "#00A8FF",
    "text": "#C9DDF5",
    "muted": "#5C88B8",
    "white": "#FFFFFF",
}

FONT_SANS = "'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', Ubuntu, sans-serif"
FONT_MONO = "'JetBrains Mono', 'SF Mono', Menlo, Consolas, 'PingFang SC', monospace"

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
BADGES_DIR = ASSETS_DIR / "badges"

# Simple crisp 24x24 (or 16x16) vector icons (inline paths, zero external requests)
ICON_STAR = (
    '<path d="M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 '
    '.416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 '
    '1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 '
    '.416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z"/>'
)
ICON_COMMIT = (
    '<path d="M10.5 7.75a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0Zm1.43.75a4.002 '
    '4.002 0 0 1-7.86 0H.75a.75.75 0 0 1 0-1.5h3.32a4.002 4.002 0 0 1 7.86 '
    '0h3.32a.75.75 0 0 1 0 1.5Z"/>'
)
ICON_PR = (
    '<path d="M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 '
    '0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 '
    '.854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 '
    '0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 '
    '2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 '
    '0 0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z"/>'
)
ICON_ISSUE = (
    '<path d="M8 9.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3Z"/>'
    '<path d="M8 0a8 8 0 1 1 0 16A8 8 0 0 1 8 0ZM1.5 8a6.5 6.5 0 1 0 13 0 6.5 '
    '6.5 0 0 0-13 0Z"/>'
)
ICON_REPO = (
    '<path d="M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 '
    '0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 '
    '0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 '
    '2.486 0 0 1 4.5 9h8Z"/>'
)
ICON_FORK = (
    '<path d="M5 5.372v.878c0 .414.336.75.75.75h4.5a.75.75 0 0 0 .75-.75v-.878a2.25 '
    '2.25 0 1 1 1.5 0v.878a2.25 2.25 0 0 1-2.25 2.25h-1.5v2.128a2.251 2.251 0 1 '
    '1-1.5 0V8.5h-1.5A2.25 2.25 0 0 1 3.5 6.25v-.878a2.25 2.25 0 1 1 1.5 '
    '0ZM5 3.25a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Zm6.75.75a.75.75 0 1 0 '
    '0-1.5.75.75 0 0 0 0 1.5Zm-3 8.75a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Z"/>'
)
ICON_FLAME = (
    '<path d="M12.5 2C11 5.2 8.5 7 8.5 10.6c0 1.2.4 2.3 1.1 3.1-1.8-.8-2.9-2.5-2.9-4.5 '
    '0-.8.2-1.6.5-2.3C4.8 8.4 3.5 11.1 3.5 14c0 4.6 3.7 8 8.5 8s8.5-3.4 8.5-8.1c0-4.9-3.6-8.4-8-11.9Z"/>'
)


# ---------------------------------------------------------------------------
# GitHub GraphQL client
# ---------------------------------------------------------------------------
def graphql_request(token: str, query: str, variables: dict[str, Any]) -> dict[str, Any]:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "77YoungK-profile-svg-generator",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_text = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL HTTP {exc.code}: {err_text}") from exc
    if "errors" in body and body["errors"]:
        raise RuntimeError(f"GitHub GraphQL errors: {body['errors']}")
    return body


def fetch_profile_data(token: str, username: str, include_private: bool) -> dict[str, Any]:
    if include_private:
        query = """
        query {
          viewer {
            login
            createdAt
            contributionsCollection {
              totalCommitContributions
              restrictedContributionsCount
              totalPullRequestContributions
              totalIssueContributions
              totalRepositoryContributions
            }
            repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
              totalCount
              nodes {
                name
                description
                isPrivate
                stargazerCount
                forkCount
                primaryLanguage { name color }
                languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
                  edges { size node { name color } }
                }
              }
            }
            repositoriesContributedTo(first: 1, contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]) {
              totalCount
            }
            pullRequests(first: 1) { totalCount }
            issues(first: 1) { totalCount }
          }
        }
        """
        raw = graphql_request(token, query, {})
        # Normalize shape to match user query output
        return {"data": {"user": raw["data"]["viewer"]}}

    query = """
    query($login: String!) {
      user(login: $login) {
        login
        createdAt
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          totalRepositoryContributions
        }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
          totalCount
          nodes {
            name
            description
            stargazerCount
            forkCount
            primaryLanguage { name color }
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges { size node { name color } }
            }
          }
        }
        repositoriesContributedTo(first: 1, contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]) {
          totalCount
        }
        pullRequests(first: 1) { totalCount }
        issues(first: 1) { totalCount }
      }
    }
    """
    return graphql_request(token, query, {"login": username})


def fetch_contrib_years(
    token: str, username: str, start_year: int, end_year: int, include_private: bool
) -> dict[str, Any]:
    parts = []
    for year in range(start_year, end_year + 1):
        parts.append(
            f'y{year}: contributionsCollection('
            f'from: "{year}-01-01T00:00:00Z", to: "{year}-12-31T23:59:59Z") '
            "{ contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } }"
        )
    fields = "\n".join(parts)
    if include_private:
        query = f"query {{ viewer {{ {fields} }} }}"
        raw = graphql_request(token, query, {})
        return {"data": {"user": raw["data"]["viewer"]}}
    query = f"query($login: String!) {{ user(login: $login) {{ {fields} }} }}"
    return graphql_request(token, query, {"login": username})


# ---------------------------------------------------------------------------
# Text & formatting helpers
# ---------------------------------------------------------------------------
def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def char_width(ch: str) -> float:
    eaw = unicodedata.east_asian_width(ch)
    if eaw in ("W", "F"):
        return 1.85
    if ch in "ilIjft.,:;!'|` ":
        return 0.55
    if ch in "MW@#%&":
        return 1.25
    return 1.0


def text_visual_width(text: str) -> float:
    return sum(char_width(ch) for ch in text)


def wrap_text_two_lines(text: str, max_units: float = 50.0) -> list[str]:
    if not text:
        return ["No description provided."]
    clean = " ".join(text.split())
    lines: list[str] = []
    cur = ""
    cur_w = 0.0
    i = 0
    while i < len(clean):
        ch = clean[i]
        cw = char_width(ch)
        if cur_w + cw > max_units and cur:
            # Prefer breaking at a space or CJK punctuation near the end of line
            break_idx = -1
            for sep in (" ", "：", "，", "、", "；", "。", ":", ",", ";"):
                pos = cur.rfind(sep)
                if pos > len(cur) * 0.55 and pos > break_idx:
                    break_idx = pos
            if break_idx > 0:
                lines.append(cur[: break_idx + (0 if cur[break_idx] == " " else 1)].rstrip())
                cur = (cur[break_idx + 1 :] + ch).lstrip()
                cur_w = text_visual_width(cur)
            else:
                lines.append(cur.rstrip())
                cur = ch.lstrip()
                cur_w = text_visual_width(cur)
            if len(lines) == 2:
                # Truncate second line with ellipsis
                last = lines[1]
                while text_visual_width(last) + 1.5 > max_units and last:
                    last = last[:-1]
                lines[1] = last.rstrip(" ,.;:，。；：、") + "…"
                return lines
        else:
            cur += ch
            cur_w += cw
        i += 1
    if cur:
        lines.append(cur.rstrip())
    if len(lines) > 2:
        last = lines[1]
        while text_visual_width(last) + 1.5 > max_units and last:
            last = last[:-1]
        lines[1] = last.rstrip(" ,.;:，。；：、") + "…"
        lines = lines[:2]
    return lines


def format_number(n: int) -> str:
    if n >= 1000:
        return f"{n / 1000:.1f}k".replace(".0k", "k")
    return str(n)


def format_date_short(iso_date: str, include_year: bool = True) -> str:
    d = dt.date.fromisoformat(iso_date)
    if include_year:
        return d.strftime("%b %d, %Y").replace(" 0", " ")
    return d.strftime("%b %d").replace(" 0", " ")


def calculate_rank(
    commits: int, prs: int, issues: int, stars: int, followers: int = 0
) -> tuple[str, float]:
    """Compute a clean rank letter & ring fill percentage (0-100)."""
    score = commits * 1.0 + prs * 2.5 + issues * 1.5 + stars * 4.0 + followers * 1.0
    # Smooth logarithmic progress curve so newer active accounts look encouraging yet honest
    pct = min(98.0, max(12.0, math.log1p(score) / math.log1p(500) * 100.0))
    if score >= 500:
        level = "S"
    elif score >= 250:
        level = "A+"
    elif score >= 120:
        level = "A"
    elif score >= 60:
        level = "B+"
    elif score >= 20:
        level = "B"
    else:
        level = "C"
    return level, pct


def compute_streaks(contrib_years: dict[str, Any], today: dt.date) -> dict[str, Any]:
    day_map: dict[str, int] = {}
    total = 0
    for key in sorted(contrib_years.keys()):
        cal = contrib_years[key]["contributionCalendar"]
        total += int(cal.get("totalContributions", 0))
        for week in cal.get("weeks", []):
            for day in week.get("contributionDays", []):
                date_str = day["date"]
                if date_str <= today.isoformat():
                    day_map[date_str] = max(
                        day_map.get(date_str, 0), int(day.get("contributionCount", 0))
                    )

    if not day_map:
        return {
            "total": 0,
            "first_date": today.isoformat(),
            "current": 0,
            "current_start": "",
            "current_end": "",
            "longest": 0,
            "longest_start": "",
            "longest_end": "",
        }

    sorted_dates = sorted(day_map.keys())
    first_active = next((d for d in sorted_dates if day_map[d] > 0), sorted_dates[0])

    # Longest streak
    longest = 0
    longest_start = ""
    longest_end = ""
    run = 0
    run_start = ""
    prev_date: dt.date | None = None
    for d_str in sorted_dates:
        cur_date = dt.date.fromisoformat(d_str)
        cnt = day_map[d_str]
        if cnt > 0 and prev_date is not None and (cur_date - prev_date).days == 1 and run > 0:
            run += 1
        elif cnt > 0:
            run = 1
            run_start = d_str
        else:
            run = 0
            run_start = ""
        if run > longest:
            longest = run
            longest_start = run_start
            longest_end = d_str
        prev_date = cur_date

    # Current streak (active if today or yesterday has contributions)
    today_str = today.isoformat()
    yesterday_str = (today - dt.timedelta(days=1)).isoformat()
    if day_map.get(today_str, 0) > 0:
        anchor = today
    elif day_map.get(yesterday_str, 0) > 0:
        anchor = today - dt.timedelta(days=1)
    else:
        anchor = None

    current = 0
    current_start = ""
    current_end = ""
    if anchor is not None:
        current_end = anchor.isoformat()
        cur = anchor
        while day_map.get(cur.isoformat(), 0) > 0:
            current += 1
            current_start = cur.isoformat()
            cur -= dt.timedelta(days=1)

    return {
        "total": total,
        "first_date": first_active,
        "current": current,
        "current_start": current_start,
        "current_end": current_end,
        "longest": longest,
        "longest_start": longest_start,
        "longest_end": longest_end,
    }


# ---------------------------------------------------------------------------
# SVG generators
# ---------------------------------------------------------------------------
def build_stats_svg(user: dict[str, Any], include_private: bool) -> str:
    repos = user.get("repositories", {}).get("nodes", [])
    total_stars = sum(int(r.get("stargazerCount", 0)) for r in repos)
    cc = user.get("contributionsCollection", {})
    commits = int(cc.get("totalCommitContributions", 0))
    if include_private:
        commits += int(cc.get("restrictedContributionsCount", 0))
    prs = int(user.get("pullRequests", {}).get("totalCount", 0))
    issues = int(user.get("issues", {}).get("totalCount", 0))
    contributed_to = int(user.get("repositoriesContributedTo", {}).get("totalCount", 0))
    repo_count = int(user.get("repositories", {}).get("totalCount", len(repos)))

    rank_letter, rank_pct = calculate_rank(commits, prs, issues, total_stars)
    radius = 37
    circumference = 2 * math.pi * radius
    dash_offset = circumference * (1.0 - rank_pct / 100.0)

    title_text = f"{user['login']}'s GitHub Stats"
    rows = [
        (ICON_STAR, "Total Stars Earned:", format_number(total_stars)),
        (ICON_COMMIT, "Total Commits (1y):", format_number(commits)),
        (ICON_PR, "Total PRs:", format_number(prs)),
        (ICON_ISSUE, "Total Issues:", format_number(issues)),
        (
            ICON_REPO,
            "Contributed to:" if contributed_to > 0 else "Public Repos:",
            format_number(contributed_to if contributed_to > 0 else repo_count),
        ),
    ]

    row_svgs = []
    for idx, (icon_path, label, value) in enumerate(rows):
        y = 58 + idx * 22
        row_svgs.append(
            f'<g transform="translate(24, {y})">'
            f'<svg x="0" y="-12" width="14" height="14" viewBox="0 0 16 16" fill="{THEME["accent"]}">'
            f"{icon_path}</svg>"
            f'<text x="23" y="0" class="stat-label">{esc(label)}</text>'
            f'<text x="215" y="0" class="stat-value" text-anchor="end">{esc(value)}</text>'
            "</g>"
        )

    return f'''<svg width="450" height="165" viewBox="0 0 450 165" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(title_text)}">
  <style>
    .title {{ font: 600 16px {FONT_SANS}; fill: {THEME["title"]}; }}
    .stat-label {{ font: 500 13px {FONT_SANS}; fill: {THEME["text"]}; }}
    .stat-value {{ font: 700 13px {FONT_SANS}; fill: {THEME["white"]}; }}
    .rank-text {{ font: 800 22px {FONT_SANS}; fill: {THEME["white"]}; }}
    .rank-sub {{ font: 500 10px {FONT_MONO}; fill: {THEME["muted"]}; letter-spacing: 0.6px; }}
  </style>
  <rect x="0.5" y="0.5" rx="6" width="449" height="164" fill="{THEME["bg"]}" stroke="{THEME["border"]}" stroke-width="1"/>
  <text x="24" y="30" class="title">{esc(title_text)}</text>
  <line x1="24" y1="39" x2="295" y2="39" stroke="{THEME["border"]}" stroke-width="0.6" opacity="0.65"/>
  {"".join(row_svgs)}
  <g transform="translate(368, 86)">
    <circle cx="0" cy="0" r="{radius}" stroke="{THEME["border"]}" stroke-width="6" fill="none" opacity="0.45"/>
    <circle cx="0" cy="0" r="{radius}" stroke="{THEME["accent"]}" stroke-width="6" fill="none"
            stroke-linecap="round" stroke-dasharray="{circumference:.2f}" stroke-dashoffset="{dash_offset:.2f}"
            transform="rotate(-90)"/>
    <text x="0" y="7" text-anchor="middle" class="rank-text">{esc(rank_letter)}</text>
    <text x="0" y="54" text-anchor="middle" class="rank-sub">RANK</text>
  </g>
</svg>
'''


def build_top_langs_svg(user: dict[str, Any], max_langs: int = 6) -> str:
    repos = user.get("repositories", {}).get("nodes", [])
    totals: dict[str, dict[str, Any]] = {}
    for repo in repos:
        for edge in repo.get("languages", {}).get("edges", []):
            size = int(edge.get("size", 0))
            node = edge.get("node", {})
            name = node.get("name")
            if not name or size <= 0:
                continue
            color = node.get("color") or THEME["accent"]
            if name not in totals:
                totals[name] = {"size": 0, "color": color}
            totals[name]["size"] += size

    sorted_langs = sorted(totals.items(), key=lambda kv: kv[1]["size"], reverse=True)[:max_langs]
    grand_total = sum(item[1]["size"] for item in sorted_langs) or 1

    bar_x, bar_y, bar_w, bar_h = 24, 52, 282, 10
    cursor_x = float(bar_x)
    bar_rects = []
    for name, info in sorted_langs:
        seg_w = max(2.0, bar_w * (info["size"] / grand_total))
        bar_rects.append(
            f'<rect x="{cursor_x:.2f}" y="{bar_y}" width="{seg_w:.2f}" height="{bar_h}" fill="{esc(info["color"])}"/>'
        )
        cursor_x += seg_w

    legend_items = []
    for idx, (name, info) in enumerate(sorted_langs):
        col = idx % 2
        row = idx // 2
        x = 24 + col * 150
        y = 84 + row * 24
        pct = info["size"] / grand_total * 100.0
        legend_items.append(
            f'<g transform="translate({x}, {y})">'
            f'<circle cx="5" cy="-4" r="4.5" fill="{esc(info["color"])}"/>'
            f'<text x="15" y="0" class="lang-name">{esc(name)}</text>'
            f'<text x="132" y="0" class="lang-pct" text-anchor="end">{pct:.1f}%</text>'
            "</g>"
        )

    return f'''<svg width="330" height="165" viewBox="0 0 330 165" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Most Used Languages">
  <defs>
    <clipPath id="lang-bar-clip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5"/>
    </clipPath>
  </defs>
  <style>
    .title {{ font: 600 16px {FONT_SANS}; fill: {THEME["title"]}; }}
    .lang-name {{ font: 500 12px {FONT_SANS}; fill: {THEME["text"]}; }}
    .lang-pct {{ font: 600 11.5px {FONT_MONO}; fill: {THEME["muted"]}; }}
  </style>
  <rect x="0.5" y="0.5" rx="6" width="329" height="164" fill="{THEME["bg"]}" stroke="{THEME["border"]}" stroke-width="1"/>
  <text x="24" y="30" class="title">Most Used Languages</text>
  <line x1="24" y1="39" x2="306" y2="39" stroke="{THEME["border"]}" stroke-width="0.6" opacity="0.65"/>
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5" fill="{THEME["border"]}" opacity="0.3"/>
  <g clip-path="url(#lang-bar-clip)">
    {"".join(bar_rects)}
  </g>
  {"".join(legend_items)}
</svg>
'''


def build_streak_svg(streaks: dict[str, Any]) -> str:
    total = streaks["total"]
    current = streaks["current"]
    longest = streaks["longest"]

    total_range = f"{format_date_short(streaks['first_date'])} - Present"
    if current > 0 and streaks["current_start"]:
        if streaks["current_start"] == streaks["current_end"]:
            curr_range = format_date_short(streaks["current_start"], include_year=False)
        else:
            curr_range = (
                f"{format_date_short(streaks['current_start'], include_year=False)}"
                f" - {format_date_short(streaks['current_end'], include_year=False)}"
            )
    else:
        curr_range = "No active streak"

    if longest > 0 and streaks["longest_start"]:
        if streaks["longest_start"] == streaks["longest_end"]:
            long_range = format_date_short(streaks["longest_start"])
        else:
            long_range = (
                f"{format_date_short(streaks['longest_start'])}"
                f" - {format_date_short(streaks['longest_end'])}"
            )
    else:
        long_range = "No data yet"

    return f'''<svg width="495" height="195" viewBox="0 0 495 195" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="GitHub Streak Stats">
  <style>
    .num {{ font: 700 28px {FONT_SANS}; fill: {THEME["white"]}; }}
    .label {{ font: 500 13px {FONT_SANS}; fill: {THEME["text"]}; }}
    .label-curr {{ font: 700 13px {FONT_SANS}; fill: {THEME["title"]}; }}
    .date {{ font: 400 11px {FONT_SANS}; fill: {THEME["muted"]}; }}
  </style>
  <rect x="0.5" y="0.5" rx="6" width="494" height="194" fill="{THEME["bg"]}" stroke="{THEME["border"]}" stroke-width="1"/>
  <!-- Dividers -->
  <line x1="165" y1="28" x2="165" y2="167" stroke="{THEME["border"]}" stroke-width="1"/>
  <line x1="330" y1="28" x2="330" y2="167" stroke="{THEME["border"]}" stroke-width="1"/>
  <!-- Total Contributions -->
  <g transform="translate(82.5, 0)">
    <text x="0" y="76" text-anchor="middle" class="num">{esc(format_number(total))}</text>
    <text x="0" y="108" text-anchor="middle" class="label">Total Contributions</text>
    <text x="0" y="132" text-anchor="middle" class="date">{esc(total_range)}</text>
  </g>
  <!-- Current Streak -->
  <g transform="translate(247.5, 0)">
    <circle cx="0" cy="70" r="38" fill="none" stroke="{THEME["accent"]}" stroke-width="5"/>
    <!-- Gap at top for flame icon -->
    <rect x="-15" y="21" width="30" height="22" fill="{THEME["bg"]}"/>
    <svg x="-12" y="19" width="24" height="24" viewBox="0 0 24 24" fill="{THEME["title"]}">
      {ICON_FLAME}
    </svg>
    <text x="0" y="80" text-anchor="middle" class="num">{esc(str(current))}</text>
    <text x="0" y="134" text-anchor="middle" class="label-curr">Current Streak</text>
    <text x="0" y="156" text-anchor="middle" class="date">{esc(curr_range)}</text>
  </g>
  <!-- Longest Streak -->
  <g transform="translate(412.5, 0)">
    <text x="0" y="76" text-anchor="middle" class="num">{esc(str(longest))}</text>
    <text x="0" y="108" text-anchor="middle" class="label">Longest Streak</text>
    <text x="0" y="132" text-anchor="middle" class="date">{esc(long_range)}</text>
  </g>
</svg>
'''


def build_project_svg(repo: dict[str, Any]) -> str:
    name = repo["name"]
    desc_lines = wrap_text_two_lines(repo.get("description") or "", max_units=50.0)
    stars = int(repo.get("stargazerCount", 0))
    forks = int(repo.get("forkCount", 0))
    lang = repo.get("primaryLanguage")

    desc_svg = []
    for idx, line in enumerate(desc_lines[:2]):
        y = 55 + idx * 18
        desc_svg.append(f'<text x="20" y="{y}" class="desc">{esc(line)}</text>')

    footer_x = 20
    footer_parts = []
    if lang and lang.get("name"):
        lang_name = lang["name"]
        lang_color = lang.get("color") or THEME["accent"]
        footer_parts.append(
            f'<circle cx="{footer_x + 5}" cy="100" r="4.8" fill="{esc(lang_color)}"/>'
            f'<text x="{footer_x + 15}" y="104" class="meta">{esc(lang_name)}</text>'
        )
        footer_x += int(15 + text_visual_width(lang_name) * 7.2 + 18)

    footer_parts.append(
        f'<svg x="{footer_x}" y="93" width="14" height="14" viewBox="0 0 16 16" fill="{THEME["accent"]}">{ICON_STAR}</svg>'
        f'<text x="{footer_x + 18}" y="104" class="meta">{esc(format_number(stars))}</text>'
    )
    footer_x += int(18 + len(format_number(stars)) * 7.5 + 18)

    footer_parts.append(
        f'<svg x="{footer_x}" y="93" width="14" height="14" viewBox="0 0 16 16" fill="{THEME["accent"]}">{ICON_FORK}</svg>'
        f'<text x="{footer_x + 18}" y="104" class="meta">{esc(format_number(forks))}</text>'
    )

    return f'''<svg width="400" height="122" viewBox="0 0 400 122" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(name)}">
  <style>
    .repo-title {{ font: 700 15px {FONT_SANS}; fill: {THEME["title"]}; }}
    .desc {{ font: 400 12px {FONT_SANS}; fill: {THEME["text"]}; }}
    .meta {{ font: 500 11.5px {FONT_SANS}; fill: {THEME["muted"]}; }}
  </style>
  <rect x="0.5" y="0.5" rx="6" width="399" height="121" fill="{THEME["bg"]}" stroke="{THEME["border"]}" stroke-width="1"/>
  <svg x="20" y="18" width="15" height="15" viewBox="0 0 16 16" fill="{THEME["accent"]}">{ICON_REPO}</svg>
  <text x="42" y="30" class="repo-title">{esc(name)}</text>
  {"".join(desc_svg)}
  {"".join(footer_parts)}
</svg>
'''


def build_typing_bio_svg() -> str:
    lines = [
        "Hi, I'm 77YoungK — AI & Security Builder",
        "AI 与安全 · 探索智能体与自动化工具",
        "01000001 01001001 · 01010011 01000101 01000011",
    ]
    # Pure SMIL opacity + clip reveal animations; Line 1 starts visible in static renderers
    # Total cycle: 12s (4s per line)
    return f'''<svg width="700" height="32" viewBox="0 0 700 32" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Typing Bio">
  <style>
    .bio {{ font: 500 15px {FONT_MONO}; fill: {THEME["title"]}; }}
  </style>
  <g>
    <text x="350" y="21" text-anchor="middle" class="bio" opacity="1">{esc(lines[0])}
      <animate attributeName="opacity" dur="12s" repeatCount="indefinite"
               values="1;1;0;0;0;0;0;0;1"
               keyTimes="0;0.28;0.33;0.34;0.66;0.67;0.96;0.99;1"/>
    </text>
    <text x="350" y="21" text-anchor="middle" class="bio" opacity="0">{esc(lines[1])}
      <animate attributeName="opacity" dur="12s" repeatCount="indefinite"
               values="0;0;1;1;0;0;0"
               keyTimes="0;0.33;0.37;0.61;0.66;0.99;1"/>
    </text>
    <text x="350" y="21" text-anchor="middle" class="bio" opacity="0">{esc(lines[2])}
      <animate attributeName="opacity" dur="12s" repeatCount="indefinite"
               values="0;0;1;1;0;0"
               keyTimes="0;0.66;0.70;0.94;0.99;1"/>
    </text>
  </g>
</svg>
'''


def build_footer_wave_svg() -> str:
    return f'''<svg width="854" height="85" viewBox="0 0 854 85" fill="none" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="none" role="img" aria-label="Footer Wave">
  <defs>
    <linearGradient id="wave-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{THEME["bg_dark"]}"/>
      <stop offset="45%" stop-color="{THEME["bg_mid"]}"/>
      <stop offset="100%" stop-color="{THEME["accent"]}"/>
    </linearGradient>
  </defs>
  <g transform="translate(0, 85) scale(1, -1)">
    <path d="M0,0 L854,0 L854,48 C710,82 560,22 427,48 C294,74 144,24 0,52 Z" fill="url(#wave-grad)" opacity="0.55"/>
    <path d="M0,0 L854,0 L854,36 C690,68 530,12 380,40 C230,68 110,16 0,40 Z" fill="url(#wave-grad)" opacity="0.9"/>
  </g>
</svg>
'''


# Clean local badges (for-the-badge style, matching deep-blue palette)
BADGE_SPECS: list[dict[str, str]] = [
    {
        "file": "github.svg",
        "label": "GITHUB",
        "message": "77YOUNGK",
        "label_bg": "#020814",
        "msg_bg": "#061124",
        "icon_color": "#7CE8FF",
        "text_color": "#C9DDF5",
        "icon": '<path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/>',
    },
    {
        "file": "email.svg",
        "label": "EMAIL",
        "message": "YOUNGK77@FOXMAIL.COM",
        "label_bg": "#020814",
        "msg_bg": "#0D3B86",
        "icon_color": "#FFFFFF",
        "text_color": "#FFFFFF",
        "icon": '<path d="M1.5 3h13a1.5 1.5 0 0 1 1.5 1.5v7A1.5 1.5 0 0 1 14.5 13h-13A1.5 1.5 0 0 1 0 11.5v-7A1.5 1.5 0 0 1 1.5 3Zm0 1.8V5l6.5 4 6.5-4v-.2a.3.3 0 0 0-.3-.3H1.8a.3.3 0 0 0-.3.3Zm13 6.7V6.6l-6.1 3.76a.75.75 0 0 1-.8 0L1.5 6.6v4.9c0 .17.13.3.3.3h12.4a.3.3 0 0 0 .3-.3Z"/>',
    },
    {
        "file": "focus.svg",
        "label": "FOCUS",
        "message": "AI & SECURITY",
        "label_bg": "#020814",
        "msg_bg": "#11468F",
        "icon_color": "#7CE8FF",
        "text_color": "#FFFFFF",
        "icon": '<path d="M8 .5 1.5 3v4.5c0 4.05 2.77 7.82 6.5 8.5 3.73-.68 6.5-4.45 6.5-8.5V3L8 .5Zm0 2.02 4.75 1.83v3.15c0 3.05-1.97 5.95-4.75 6.65-2.78-.7-4.75-3.6-4.75-6.65V4.35L8 2.52Z"/>',
    },
    {
        "file": "python.svg",
        "label": "",
        "message": "PYTHON",
        "label_bg": "#061124",
        "msg_bg": "#061124",
        "icon_color": "#7CE8FF",
        "text_color": "#FFFFFF",
        "icon": '<path d="M7.93 1C4.55 1 4.76 2.46 4.76 2.46l.01 1.52h3.23v.46H3.48S1 4.16 1 7.59c0 3.43 2.16 3.31 2.16 3.31h1.29V9.3s-.07-2.16 2.12-2.16h3.65s2.05.03 2.05-1.98V2.98S12.58 1 7.93 1ZM6.17 2.15a.67.67 0 1 1 0 1.34.67.67 0 0 1 0-1.34ZM8.07 15c3.38 0 3.17-1.46 3.17-1.46l-.01-1.52H8v-.46h4.52S15 11.84 15 8.41c0-3.43-2.16-3.31-2.16-3.31h-1.29v1.6s.07 2.16-2.12 2.16H5.78s-2.05-.03-2.05 1.98v2.18S3.42 15 8.07 15Zm1.76-1.15a.67.67 0 1 1 0-1.34.67.67 0 0 1 0 1.34Z"/>',
    },
    {
        "file": "ai-agent.svg",
        "label": "",
        "message": "AI AGENT",
        "label_bg": "#061124",
        "msg_bg": "#061124",
        "icon_color": "#7CE8FF",
        "text_color": "#FFFFFF",
        "icon": '<path d="M8 1a1 1 0 0 1 1 1v1.07A5.01 5.01 0 0 1 13 8v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a5.01 5.01 0 0 1 4-4.93V2a1 1 0 0 1 1-1Zm-2 7a1 1 0 1 0 0 2 1 1 0 0 0 0-2Zm4 0a1 1 0 1 0 0 2 1 1 0 0 0 0-2Zm-3 3.5a.5.5 0 0 0 0 1h2a.5.5 0 0 0 0-1H7Z"/>',
    },
    {
        "file": "security.svg",
        "label": "",
        "message": "SECURITY",
        "label_bg": "#061124",
        "msg_bg": "#061124",
        "icon_color": "#7CE8FF",
        "text_color": "#FFFFFF",
        "icon": '<path d="M8 1 2 3.2v4.3c0 3.7 2.55 7.1 6 7.8 3.45-.7 6-4.1 6-7.8V3.2L8 1Zm0 3.2a1.8 1.8 0 0 1 1.8 1.8v1h.7v4h-5V7h.7V6A1.8 1.8 0 0 1 8 4.2Zm-.8 1.8v1h1.6V6a.8.8 0 1 0-1.6 0Z"/>',
    },
    {
        "file": "automation.svg",
        "label": "",
        "message": "AUTOMATION",
        "label_bg": "#061124",
        "msg_bg": "#061124",
        "icon_color": "#7CE8FF",
        "text_color": "#FFFFFF",
        "icon": '<path d="M9.5 1.5 3.5 9h4l-1 5.5 6-7.5h-4l1-5.5Z"/>',
    },
    {
        "file": "git.svg",
        "label": "",
        "message": "GIT",
        "label_bg": "#061124",
        "msg_bg": "#061124",
        "icon_color": "#7CE8FF",
        "text_color": "#FFFFFF",
        "icon": '<path d="M14.7 7.3 8.7 1.3a1 1 0 0 0-1.4 0L5.9 2.7l1.7 1.7a1.2 1.2 0 0 1 1.5 1.5l1.6 1.6a1.2 1.2 0 1 1-.7.7L8.5 6.7v3.9a1.2 1.2 0 1 1-1 0V6.6a1.2 1.2 0 0 1-.65-1.58L5.2 3.4 1.3 7.3a1 1 0 0 0 0 1.4l6 6a1 1 0 0 0 1.4 0l6-6a1 1 0 0 0 0-1.4Z"/>',
    },
    {
        "file": "macos.svg",
        "label": "",
        "message": "MACOS",
        "label_bg": "#061124",
        "msg_bg": "#061124",
        "icon_color": "#7CE8FF",
        "text_color": "#FFFFFF",
        "icon": '<path d="M11.6 8.3c0-1.8 1.45-2.7 1.52-2.75-.83-1.22-2.12-1.38-2.58-1.4-1.1-.11-2.14.65-2.7.65-.56 0-1.41-.63-2.32-.61-1.2.02-2.3.7-2.92 1.77-1.24 2.15-.32 5.34.9 7.09.59.86 1.3 1.82 2.23 1.78.9-.03 1.23-.58 2.31-.58s1.38.58 2.33.56c.96-.02 1.57-.87 2.15-1.73.68-.99.96-1.95.98-2-.02-.01-1.9-.73-1.9-2.88ZM9.82 3.05c.49-.6.82-1.42.73-2.25-.71.03-1.57.47-2.08 1.07-.45.53-.85 1.37-.74 2.18.79.06 1.6-.4 2.09-1Z"/>',
    },
]


def build_badge_svg(spec: dict[str, str]) -> str:
    height = 28
    label = spec["label"]
    msg = spec["message"]
    icon = spec["icon"]
    icon_w = 14
    pad = 10

    msg_w = round(len(msg) * 8.4 + pad * 2)
    if label:
        label_w = round(icon_w + 6 + len(label) * 7.6 + pad * 2)
        total_w = label_w + msg_w
        label_block = (
            f'<rect width="{label_w}" height="{height}" fill="{spec["label_bg"]}"/>'
            f'<rect x="{label_w}" width="{msg_w}" height="{height}" fill="{spec["msg_bg"]}"/>'
            f'<svg x="{pad}" y="7" width="{icon_w}" height="{icon_w}" viewBox="0 0 16 16" fill="{spec["icon_color"]}">{icon}</svg>'
            f'<text x="{pad + icon_w + 6 + (label_w - pad * 2 - icon_w - 6) / 2:.1f}" y="18" '
            f'text-anchor="middle" class="lbl">{esc(label)}</text>'
            f'<text x="{label_w + msg_w / 2:.1f}" y="18" text-anchor="middle" class="msg">{esc(msg)}</text>'
        )
    else:
        total_w = round(icon_w + 7 + msg_w)
        label_block = (
            f'<rect width="{total_w}" height="{height}" fill="{spec["msg_bg"]}"/>'
            f'<rect x="0.5" y="0.5" rx="3" width="{total_w - 1}" height="{height - 1}" fill="none" stroke="{THEME["border"]}" stroke-width="0.9"/>'
            f'<svg x="{pad}" y="7" width="{icon_w}" height="{icon_w}" viewBox="0 0 16 16" fill="{spec["icon_color"]}">{icon}</svg>'
            f'<text x="{pad + icon_w + 7 + (total_w - pad * 2 - icon_w - 7) / 2:.1f}" y="18" '
            f'text-anchor="middle" class="msg">{esc(msg)}</text>'
        )

    aria = f"{label}: {msg}" if label else msg
    return f'''<svg width="{total_w}" height="{height}" viewBox="0 0 {total_w} {height}" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(aria)}">
  <defs>
    <clipPath id="badge-clip">
      <rect width="{total_w}" height="{height}" rx="3"/>
    </clipPath>
  </defs>
  <style>
    .lbl {{ font: 600 10.5px Verdana, Geneva, 'DejaVu Sans', sans-serif; fill: {spec["text_color"]}; letter-spacing: 0.9px; }}
    .msg {{ font: 700 10.5px Verdana, Geneva, 'DejaVu Sans', sans-serif; fill: {spec["text_color"]}; letter-spacing: 0.9px; }}
  </style>
  <g clip-path="url(#badge-clip)">
    {label_block}
  </g>
</svg>
'''


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(description="Generate local static SVG cards for GitHub profile README.")
    parser.add_argument("--profile-json", type=Path, help="Offline profile GraphQL JSON file.")
    parser.add_argument("--contrib-json", type=Path, help="Offline multi-year contribution JSON file.")
    parser.add_argument("--today", type=str, help="Override today's ISO date (YYYY-MM-DD) for testing.")
    args = parser.parse_args()

    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    include_private = os.environ.get("STATS_INCLUDE_PRIVATE", "").lower() in ("1", "true", "yes")

    if args.profile_json and args.contrib_json:
        profile_data = json.loads(args.profile_json.read_text(encoding="utf-8"))
        contrib_data = json.loads(args.contrib_json.read_text(encoding="utf-8"))
    else:
        token = os.environ.get("STATS_TOKEN") or os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if not token:
            print("Error: set STATS_TOKEN, GH_TOKEN, or GITHUB_TOKEN (or pass --profile-json/--contrib-json).", file=sys.stderr)
            return 1
        # Only query viewer/private stats if explicitly opted in with a personal token
        if include_private and not os.environ.get("STATS_TOKEN"):
            print("Warning: STATS_INCLUDE_PRIVATE requested without STATS_TOKEN; falling back to public data.", file=sys.stderr)
            include_private = False
        profile_data = fetch_profile_data(token, USERNAME, include_private)
        created_at = profile_data["data"]["user"]["createdAt"]
        start_year = max(2008, int(created_at[:4]))
        end_year = today.year
        contrib_data = fetch_contrib_years(token, USERNAME, start_year, end_year, include_private)

    user = profile_data["data"]["user"]
    contrib_years = contrib_data["data"]["user"]
    streaks = compute_streaks(contrib_years, today)

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    BADGES_DIR.mkdir(parents=True, exist_ok=True)

    # Telemetry cards
    (ASSETS_DIR / "stats.svg").write_text(build_stats_svg(user, include_private), encoding="utf-8")
    (ASSETS_DIR / "top-langs.svg").write_text(build_top_langs_svg(user), encoding="utf-8")
    (ASSETS_DIR / "streak.svg").write_text(build_streak_svg(streaks), encoding="utf-8")

    # Project cards
    repo_map = {r["name"]: r for r in user.get("repositories", {}).get("nodes", [])}
    for repo_name in FEATURED_REPOS:
        repo = repo_map.get(repo_name)
        if not repo:
            print(f"Warning: featured repo '{repo_name}' not found in API response; skipping.", file=sys.stderr)
            continue
        (ASSETS_DIR / f"project-{repo_name}.svg").write_text(build_project_svg(repo), encoding="utf-8")

    # Static decorative SVGs
    (ASSETS_DIR / "typing-bio.svg").write_text(build_typing_bio_svg(), encoding="utf-8")
    (ASSETS_DIR / "footer-wave.svg").write_text(build_footer_wave_svg(), encoding="utf-8")

    # Local badges
    for spec in BADGE_SPECS:
        (BADGES_DIR / spec["file"]).write_text(build_badge_svg(spec), encoding="utf-8")

    print(
        f"Generated SVGs for {user['login']} "
        f"(total_contrib={streaks['total']}, current_streak={streaks['current']}, longest_streak={streaks['longest']})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
