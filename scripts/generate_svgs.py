#!/usr/bin/env python3
"""Generate cosmic dreamy SVG assets for Ludvie's GitHub profile README.

Zero external dependencies (Python standard library only).
Usage:
    python3 scripts/generate_svgs.py          # Render SVGs from cached data/github_stats.json (or empty state)
    python3 scripts/generate_svgs.py --fetch  # Fetch live GitHub stats first, then render SVGs
"""

from __future__ import annotations

import argparse
import html
import json
import os
import random
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "data" / "config.json"
STATS_CACHE_PATH = ROOT / "data" / "github_stats.json"
ASSETS_DIR = ROOT / "assets"

WIDTH = 900
BG_COLOR = "#07060F"
FONT_FAMILY = "ui-sans-serif, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def load_json(path: Path, default):
    if path.exists():
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    return default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def fetch_github_stats(username: str) -> dict:
    """Fetch public repos, total commits (1y), and 53x7 contribution grid via GitHub API."""
    token = os.environ.get("GH_STATS_TOKEN") or os.environ.get("GITHUB_TOKEN")
    headers = {
        "User-Agent": f"{username}-profile-readme-generator",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    stats = {
        "username": username,
        "repos": None,
        "commits": None,
        "total_contributions": None,
        "weeks": [],
        "source": "unavailable",
    }

    # 1. REST API: public repository count
    rest_url = f"https://api.github.com/users/{username}"
    try:
        req = urllib.request.Request(rest_url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as resp:
            user_data = json.loads(resp.read().decode("utf-8"))
            stats["repos"] = user_data.get("public_repos")
            stats["source"] = "rest"
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"[warn] REST API fetch failed: {exc}", file=sys.stderr)

    # 2. GraphQL API (requires token): commits + exact 53x7 contribution calendar
    if token:
        query = """
        query($login: String!) {
          user(login: $login) {
            repositories(privacy: PUBLIC, ownerAffiliations: OWNER) {
              totalCount
            }
            contributionsCollection {
              totalCommitContributions
              restrictedContributionsCount
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays {
                    date
                    contributionCount
                    contributionLevel
                  }
                }
              }
            }
          }
        }
        """
        payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
        gql_req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={**headers, "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(gql_req, timeout=25) as resp:
                gql_data = json.loads(resp.read().decode("utf-8"))
            user_node = (gql_data.get("data") or {}).get("user")
            if user_node:
                if user_node.get("repositories"):
                    stats["repos"] = user_node["repositories"]["totalCount"]
                cc = user_node.get("contributionsCollection") or {}
                stats["commits"] = (cc.get("totalCommitContributions") or 0) + (
                    cc.get("restrictedContributionsCount") or 0
                )
                cal = cc.get("contributionCalendar") or {}
                stats["total_contributions"] = cal.get("totalContributions")
                stats["weeks"] = cal.get("weeks") or []
                stats["source"] = "graphql"
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            print(f"[warn] GraphQL API fetch failed: {exc}", file=sys.stderr)

    return stats


def make_twinkle_stars(rng: random.Random, width: int, height: int, count: int) -> str:
    colors = ["#FFFFFF", "#E9D5FF", "#F0ABFC", "#A5F3FC", "#C4B5FD"]
    lines = []
    for i in range(count):
        x = rng.uniform(16, width - 16)
        y = rng.uniform(10, height - 10)
        r = rng.choices([0.7, 1.0, 1.4, 1.9], weights=[48, 30, 16, 6])[0]
        color = rng.choice(colors)
        base_op = rng.uniform(0.18, 0.72)
        dur = rng.uniform(3.2, 7.2)
        delay = rng.uniform(0.0, 6.0)
        cls = "star-twinkle" if i % 3 != 0 else "star-twinkle-slow"
        lines.append(
            f'<circle class="{cls}" cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" '
            f'fill="{color}" opacity="{base_op:.2f}" '
            f'style="animation-duration:{dur:.2f}s;animation-delay:{delay:.2f}s"/>'
        )
    return "\n  ".join(lines)


def common_defs(prefix: str, include_grain: bool = True) -> str:
    grain = ""
    if include_grain:
        grain = f"""
    <filter id="{prefix}-grain" x="0%" y="0%" width="100%" height="100%">
      <feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves="3" stitchTiles="stitch" result="noise"/>
      <feColorMatrix type="matrix" values="0 0 0 0 0.9  0 0 0 0 0.86  0 0 0 0 1  0 0 0 0.045 0" in="noise" result="grain"/>
    </filter>"""
    return f"""
    <linearGradient id="{prefix}-border" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#8B5CF6" stop-opacity="0.55"/>
      <stop offset="50%" stop-color="#F0ABFC" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#22D3EE" stop-opacity="0.48"/>
    </linearGradient>
    <linearGradient id="{prefix}-card-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#141129" stop-opacity="0.72"/>
      <stop offset="55%" stop-color="#0D0B1C" stop-opacity="0.62"/>
      <stop offset="100%" stop-color="#0B1324" stop-opacity="0.68"/>
    </linearGradient>
    <filter id="{prefix}-soft-glow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>{grain}"""


def reduced_motion_css() -> str:
    return """
    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after {
        animation: none !important;
        transition: none !important;
      }
    }"""


def build_hero_svg(cfg: dict) -> str:
    h = 316
    rng = random.Random(101)
    stars = make_twinkle_stars(rng, WIDTH, h, 46)
    name = esc(cfg["name"])
    primary = esc(cfg["primary_role"].upper())
    secondary = esc(cfg["secondary_roles"].upper())
    subtitle = esc(cfg["subtitle"].upper())

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {h}" width="{WIDTH}" height="{h}" role="img" aria-label="{name} — {primary}">
  <defs>
    {common_defs("hero", include_grain=True)}
    <radialGradient id="hero-nebula-lav" cx="28%" cy="46%" r="48%">
      <stop offset="0%" stop-color="#8B5CF6" stop-opacity="0.46"/>
      <stop offset="45%" stop-color="#8B5CF6" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="{BG_COLOR}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hero-nebula-teal" cx="76%" cy="54%" r="42%">
      <stop offset="0%" stop-color="#22D3EE" stop-opacity="0.30"/>
      <stop offset="50%" stop-color="#22D3EE" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="{BG_COLOR}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hero-nebula-pink" cx="56%" cy="24%" r="36%">
      <stop offset="0%" stop-color="#F0ABFC" stop-opacity="0.22"/>
      <stop offset="55%" stop-color="#F0ABFC" stop-opacity="0.05"/>
      <stop offset="100%" stop-color="{BG_COLOR}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="hero-name-grad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="52%" stop-color="#F5F3FF"/>
      <stop offset="100%" stop-color="#C4B5FD"/>
    </linearGradient>
    <linearGradient id="hero-shoot" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="70%" stop-color="#F0ABFC" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0.95"/>
    </linearGradient>
    <filter id="hero-title-glow" x="-30%" y="-60%" width="160%" height="220%">
      <feGaussianBlur stdDeviation="11" result="b1"/>
      <feGaussianBlur stdDeviation="3.5" result="b2"/>
      <feMerge>
        <feMergeNode in="b1"/>
        <feMergeNode in="b2"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <clipPath id="hero-clip">
      <rect width="{WIDTH}" height="{h}" rx="20"/>
    </clipPath>
  </defs>
  <style>
    .hero-font {{ font-family: {FONT_FAMILY}; }}
    .star-twinkle {{ animation: twinkle 4.5s ease-in-out infinite; }}
    .star-twinkle-slow {{ animation: twinkleSlow 6.8s ease-in-out infinite; }}
    .shoot-1 {{ animation: shootA 9.5s ease-in-out infinite; opacity: 0; }}
    .shoot-2 {{ animation: shootB 13.5s ease-in-out 4.5s infinite; opacity: 0; }}
    .orbit-drift {{ animation: orbitFloat 14s ease-in-out infinite; transform-origin: 450px 158px; }}
    @keyframes twinkle {{
      0%, 100% {{ opacity: 0.22; }}
      50% {{ opacity: 0.92; }}
    }}
    @keyframes twinkleSlow {{
      0%, 100% {{ opacity: 0.14; }}
      48% {{ opacity: 0.68; }}
    }}
    @keyframes shootA {{
      0%, 74% {{ opacity: 0; transform: translate(-80px, -28px); }}
      78% {{ opacity: 0.9; }}
      88% {{ opacity: 0; transform: translate(230px, 78px); }}
      100% {{ opacity: 0; transform: translate(230px, 78px); }}
    }}
    @keyframes shootB {{
      0%, 78% {{ opacity: 0; transform: translate(-60px, -20px); }}
      82% {{ opacity: 0.75; }}
      92% {{ opacity: 0; transform: translate(190px, 64px); }}
      100% {{ opacity: 0; transform: translate(190px, 64px); }}
    }}
    @keyframes orbitFloat {{
      0%, 100% {{ opacity: 0.26; transform: rotate(0deg); }}
      50% {{ opacity: 0.42; transform: rotate(1.2deg); }}
    }}
    {reduced_motion_css()}
  </style>

  <g clip-path="url(#hero-clip)">
    <rect width="{WIDTH}" height="{h}" fill="{BG_COLOR}"/>
    <rect width="{WIDTH}" height="{h}" fill="url(#hero-nebula-lav)"/>
    <rect width="{WIDTH}" height="{h}" fill="url(#hero-nebula-teal)"/>
    <rect width="{WIDTH}" height="{h}" fill="url(#hero-nebula-pink)"/>

    <!-- Subtle orbital ellipses -->
    <g class="orbit-drift" fill="none">
      <ellipse cx="450" cy="158" rx="355" ry="96" stroke="#8B5CF6" stroke-opacity="0.22" stroke-width="0.9" transform="rotate(-5 450 158)"/>
      <ellipse cx="450" cy="160" rx="280" ry="72" stroke="#22D3EE" stroke-opacity="0.16" stroke-width="0.8" stroke-dasharray="3 8" transform="rotate(6 450 160)"/>
    </g>

    <!-- Twinkling starfield -->
    {stars}

    <!-- Subtle shooting stars -->
    <g class="shoot-1">
      <line x1="160" y1="42" x2="255" y2="74" stroke="url(#hero-shoot)" stroke-width="1.6" stroke-linecap="round"/>
      <circle cx="255" cy="74" r="2" fill="#FFFFFF"/>
    </g>
    <g class="shoot-2">
      <line x1="560" y1="36" x2="640" y2="63" stroke="url(#hero-shoot)" stroke-width="1.2" stroke-linecap="round"/>
      <circle cx="640" cy="63" r="1.5" fill="#F0ABFC"/>
    </g>

    <!-- Fine corner frame brackets -->
    <g stroke="url(#hero-border)" stroke-width="1.4" stroke-linecap="round" fill="none" opacity="0.85">
      <path d="M 28 46 L 28 28 L 46 28"/>
      <path d="M 854 28 L 872 28 L 872 46"/>
      <path d="M 28 270 L 28 288 L 46 288"/>
      <path d="M 854 288 L 872 288 L 872 270"/>
    </g>

    <!-- Four-point dreamy sparkle accents -->
    <g fill="#F0ABFC" opacity="0.72">
      <path d="M 218 88 L 220 96 L 228 98 L 220 100 L 218 108 L 216 100 L 208 98 L 216 96 Z" class="star-twinkle"/>
      <path d="M 692 204 L 693.5 210 L 699.5 211.5 L 693.5 213 L 692 219 L 690.5 213 L 684.5 211.5 L 690.5 210 Z" fill="#22D3EE" class="star-twinkle-slow"/>
    </g>

    <!-- Center typography -->
    <g text-anchor="middle" class="hero-font">
      <text x="450" y="138" font-size="68" font-weight="700" letter-spacing="18" fill="url(#hero-name-grad)" filter="url(#hero-title-glow)">{name}</text>
      <text x="450" y="184" font-size="16" font-weight="600" letter-spacing="7.5" fill="#DDD6FE">{primary}</text>
      <line x1="398" y1="204" x2="502" y2="204" stroke="url(#hero-border)" stroke-width="1" opacity="0.7"/>
      <text x="450" y="230" font-size="13.5" font-weight="500" letter-spacing="3.5" fill="#F0ABFC" opacity="0.88">{secondary}</text>
      <text x="450" y="256" font-size="12" font-weight="400" letter-spacing="3" fill="#94A3B8">{subtitle}</text>
    </g>

    <!-- Ultra-subtle cosmic grain overlay -->
    <rect width="{WIDTH}" height="{h}" filter="url(#hero-grain)" opacity="0.55" pointer-events="none"/>
  </g>
</svg>
"""


def build_tools_svg(cfg: dict) -> str:
    h = 84
    tools = cfg["tools"]
    pill_h = 38
    pill_y = (h - pill_h) / 2
    gap = 18

    # Estimate generous pill widths for crisp mobile readability
    widths = [max(114, len(t["name"]) * 10.5 + 48) for t in tools]
    total_w = sum(widths) + gap * (len(tools) - 1)
    start_x = (WIDTH - total_w) / 2

    pills = []
    cx = start_x
    for idx, (tool, pw) in enumerate(zip(tools, widths)):
        name = esc(tool["name"])
        accent = tool.get("accent", "#8B5CF6")
        mid_x = cx + pw / 2
        dot_x = cx + 22
        text_x = mid_x + 7
        pills.append(
            f"""
    <g class="pill-item" style="animation-delay:{idx * 0.12:.2f}s">
      <rect x="{cx:.1f}" y="{pill_y:.1f}" width="{pw:.1f}" height="{pill_h}" rx="19"
            fill="url(#tools-card-bg)" stroke="{accent}" stroke-opacity="0.45" stroke-width="1"/>
      <circle cx="{dot_x:.1f}" cy="{h / 2:.1f}" r="3.4" fill="{accent}" filter="url(#tools-soft-glow)"/>
      <text x="{text_x:.1f}" y="{h / 2 + 5:.1f}" text-anchor="middle" font-size="14" font-weight="500"
            letter-spacing="0.6" fill="#EDE9FE" class="tools-font">{name}</text>
    </g>"""
        )
        cx += pw + gap

    rng = random.Random(202)
    stars = make_twinkle_stars(rng, WIDTH, h, 14)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {h}" width="{WIDTH}" height="{h}" role="img" aria-label="Tools: {esc(', '.join(t['name'] for t in tools))}">
  <defs>
    {common_defs("tools", include_grain=False)}
    <radialGradient id="tools-glow" cx="50%" cy="50%" r="45%">
      <stop offset="0%" stop-color="#8B5CF6" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="{BG_COLOR}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <style>
    .tools-font {{ font-family: {FONT_FAMILY}; }}
    .star-twinkle {{ animation: twinkle 5s ease-in-out infinite; }}
    .star-twinkle-slow {{ animation: twinkleSlow 7s ease-in-out infinite; }}
    .pill-item {{ animation: fadeInUp 0.9s ease-out both; }}
    @keyframes twinkle {{
      0%, 100% {{ opacity: 0.16; }}
      50% {{ opacity: 0.65; }}
    }}
    @keyframes twinkleSlow {{
      0%, 100% {{ opacity: 0.12; }}
      50% {{ opacity: 0.45; }}
    }}
    @keyframes fadeInUp {{
      from {{ opacity: 0; transform: translateY(5px); }}
      to {{ opacity: 1; transform: translateY(0); }}
    }}
    {reduced_motion_css()}
  </style>
  <rect width="{WIDTH}" height="{h}" fill="{BG_COLOR}"/>
  <rect width="{WIDTH}" height="{h}" fill="url(#tools-glow)"/>
  {stars}
  <line x1="64" y1="82" x2="836" y2="82" stroke="url(#tools-border)" stroke-width="0.7" opacity="0.28"/>
  {''.join(pills)}
</svg>
"""


def fmt_stat(val) -> str:
    if val is None or val == "":
        return "—"
    if isinstance(val, int):
        return f"{val:,}"
    return str(val)


def build_stats_svg(cfg: dict, gh_stats: dict) -> str:
    h = 128
    user_stats = cfg.get("stats", {})
    items = [
        ("PROYEK", fmt_stat(user_stats.get("proyek")), "#F0ABFC"),
        ("DESAIN", fmt_stat(user_stats.get("desain")), "#C4B5FD"),
        ("REPOS", fmt_stat(gh_stats.get("repos")), "#A78BFA"),
        ("COMMITS", fmt_stat(gh_stats.get("commits")), "#22D3EE"),
    ]
    col_w = (WIDTH - 96) / 4
    cols = []
    for i, (label, val, color) in enumerate(items):
        cx = 48 + col_w * i + col_w / 2
        cols.append(
            f"""
    <g text-anchor="middle" class="stats-font">
      <text x="{cx:.1f}" y="62" font-size="38" font-weight="700" letter-spacing="1"
            fill="#FFFFFF" filter="url(#stats-num-glow)">{esc(val)}</text>
      <text x="{cx:.1f}" y="90" font-size="12" font-weight="600" letter-spacing="3"
            fill="{color}">{esc(label)}</text>
    </g>"""
        )

    rng = random.Random(303)
    stars = make_twinkle_stars(rng, WIDTH, h, 16)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {h}" width="{WIDTH}" height="{h}" role="img" aria-label="Statistics: Proyek, Desain, Repos, Commits">
  <defs>
    {common_defs("stats", include_grain=False)}
    <radialGradient id="stats-neb-l" cx="22%" cy="50%" r="34%">
      <stop offset="0%" stop-color="#8B5CF6" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="{BG_COLOR}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="stats-neb-r" cx="80%" cy="50%" r="32%">
      <stop offset="0%" stop-color="#22D3EE" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="{BG_COLOR}" stop-opacity="0"/>
    </radialGradient>
    <filter id="stats-num-glow" x="-30%" y="-40%" width="160%" height="180%">
      <feGaussianBlur stdDeviation="4.5" result="b"/>
      <feMerge>
        <feMergeNode in="b"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>
  <style>
    .stats-font {{ font-family: {FONT_FAMILY}; }}
    .star-twinkle {{ animation: twinkle 5.4s ease-in-out infinite; }}
    .star-twinkle-slow {{ animation: twinkleSlow 7.5s ease-in-out infinite; }}
    @keyframes twinkle {{
      0%, 100% {{ opacity: 0.14; }}
      50% {{ opacity: 0.58; }}
    }}
    @keyframes twinkleSlow {{
      0%, 100% {{ opacity: 0.10; }}
      50% {{ opacity: 0.42; }}
    }}
    {reduced_motion_css()}
  </style>
  <rect width="{WIDTH}" height="{h}" fill="{BG_COLOR}"/>
  <rect width="{WIDTH}" height="{h}" fill="url(#stats-neb-l)"/>
  <rect width="{WIDTH}" height="{h}" fill="url(#stats-neb-r)"/>
  {stars}
  {''.join(cols)}
  <line x1="64" y1="124" x2="836" y2="124" stroke="url(#stats-border)" stroke-width="0.7" opacity="0.22"/>
</svg>
"""


def build_skills_svg(cfg: dict) -> str:
    h = 194
    skills = cfg.get("skills", [])
    card_x, card_y, card_w, card_h = 34, 18, WIDTH - 68, h - 36
    bar_x = card_x + 32
    bar_y = card_y + 52
    bar_w = card_w - 64
    bar_h = 12

    total_weight = sum(max(1, float(s.get("value", 0))) for s in skills) or 1
    seg_gap = 4
    usable_w = bar_w - seg_gap * max(0, len(skills) - 1)

    segments = []
    cur_x = bar_x
    for i, s in enumerate(skills):
        w = usable_w * (max(1, float(s.get("value", 0))) / total_weight)
        color = s.get("color", "#8B5CF6")
        segments.append(
            f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{w:.2f}" height="{bar_h}" rx="5" fill="{color}" '
            f'class="seg-bar" style="animation-delay:{i * 0.08:.2f}s"/>'
        )
        cur_x += w + seg_gap

    # 4-column legend layout
    cols = 4
    col_w = bar_w / cols
    legend_start_y = bar_y + 42
    row_h = 34
    legend_items = []
    for i, s in enumerate(skills):
        col = i % cols
        row = i // cols
        lx = bar_x + col * col_w
        ly = legend_start_y + row * row_h
        name = esc(s["name"])
        val = s.get("value", 100)
        color = s.get("color", "#8B5CF6")
        legend_items.append(
            f"""
      <g class="skills-font">
        <circle cx="{lx + 5:.1f}" cy="{ly - 4:.1f}" r="4.2" fill="{color}"/>
        <text x="{lx + 17:.1f}" y="{ly:.1f}" font-size="13.5" font-weight="500" fill="#E2E8F0">{name}</text>
        <text x="{lx + col_w - 22:.1f}" y="{ly:.1f}" text-anchor="end" font-size="12.5" font-weight="500" fill="#94A3B8">{val}%</text>
      </g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {h}" width="{WIDTH}" height="{h}" role="img" aria-label="Skill Analytics">
  <defs>
    {common_defs("skills", include_grain=False)}
    <radialGradient id="skills-neb" cx="85%" cy="22%" r="45%">
      <stop offset="0%" stop-color="#8B5CF6" stop-opacity="0.22"/>
      <stop offset="60%" stop-color="#F0ABFC" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="{BG_COLOR}" stop-opacity="0"/>
    </radialGradient>
    <filter id="skills-bar-glow" x="-5%" y="-120%" width="110%" height="340%">
      <feGaussianBlur stdDeviation="4" result="b"/>
      <feMerge>
        <feMergeNode in="b"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>
  <style>
    .skills-font {{ font-family: {FONT_FAMILY}; }}
    .seg-bar {{ animation: barPulse 6s ease-in-out infinite; }}
    @keyframes barPulse {{
      0%, 100% {{ opacity: 0.88; }}
      50% {{ opacity: 1; }}
    }}
    {reduced_motion_css()}
  </style>
  <rect width="{WIDTH}" height="{h}" fill="{BG_COLOR}"/>
  <rect x="{card_x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="18"
        fill="url(#skills-card-bg)" stroke="url(#skills-border)" stroke-width="1"/>
  <rect x="{card_x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="18" fill="url(#skills-neb)"/>

  <text x="{bar_x}" y="{card_y + 32}" font-size="12.5" font-weight="600" letter-spacing="3.2" fill="#CBD5E1" class="skills-font">SKILL ANALYTICS</text>

  <!-- Track background -->
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6" fill="#1E1B36" opacity="0.7"/>
  <!-- Segmented colored bar -->
  <g filter="url(#skills-bar-glow)">
    {''.join(segments)}
  </g>

  <!-- Legend -->
  {''.join(legend_items)}
</svg>
"""


def level_from_day(day: dict) -> int:
    lvl = day.get("contributionLevel")
    if lvl == "FIRST_QUARTILE":
        return 1
    if lvl == "SECOND_QUARTILE":
        return 2
    if lvl == "THIRD_QUARTILE":
        return 3
    if lvl == "FOURTH_QUARTILE":
        return 4
    count = day.get("contributionCount") or 0
    if count <= 0:
        return 0
    if count <= 2:
        return 1
    if count <= 5:
        return 2
    if count <= 9:
        return 3
    return 4


def build_activity_svg(cfg: dict, gh_stats: dict) -> str:
    h = 224
    card_x, card_y, card_w, card_h = 34, 14, WIDTH - 68, h - 28
    cols, rows = 53, 7
    inner_pad_x = 32
    grid_w = card_w - inner_pad_x * 2
    grid_h = 104
    origin_x = card_x + inner_pad_x
    origin_y = card_y + 62
    step_x = grid_w / (cols - 1)
    step_y = grid_h / (rows - 1)

    weeks = gh_stats.get("weeks") or []
    total_contrib = gh_stats.get("total_contributions")
    if total_contrib is not None:
        right_label = f"{total_contrib:,} contributions"
    else:
        right_label = "live sync via GitHub Actions"

    # Build 53x7 matrix of levels (0..4)
    grid = [[0 for _ in range(rows)] for _ in range(cols)]
    has_live_calendar = len(weeks) > 0
    if has_live_calendar:
        # Align right-most weeks into the 53 columns
        trimmed = weeks[-cols:]
        col_offset = cols - len(trimmed)
        for wi, week in enumerate(trimmed):
            days = week.get("contributionDays") or []
            for di, day in enumerate(days[:rows]):
                grid[col_offset + wi][di] = level_from_day(day)

    palette = {
        1: ("#22D3EE", 2.0, 0.58),
        2: ("#A78BFA", 2.7, 0.78),
        3: ("#F0ABFC", 3.5, 0.92),
        4: ("#FFFFFF", 4.3, 1.00),
    }

    rng = random.Random(404)
    stars_svg = []
    for c in range(cols):
        for r in range(rows):
            x = origin_x + c * step_x
            y = origin_y + r * step_y
            lvl = grid[c][r]
            if lvl == 0:
                op = rng.uniform(0.18, 0.34)
                stars_svg.append(
                    f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.25" fill="#4C476D" opacity="{op:.2f}"/>'
                )
            else:
                color, rad, op = palette[lvl]
                delay = rng.uniform(0.0, 5.5)
                dur = rng.uniform(3.0, 6.2)
                if lvl >= 3:
                    # Glow halo + 4-point celestial sparkle
                    halo_color = "#F0ABFC" if lvl == 3 else "#C4B5FD"
                    stars_svg.append(
                        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad * 1.9:.2f}" fill="{halo_color}" opacity="{0.22 if lvl == 3 else 0.32}"/>'
                    )
                    s = rad * 1.35
                    stars_svg.append(
                        f'<path d="M {x:.1f} {y - s:.1f} L {x + rad * 0.32:.1f} {y - rad * 0.32:.1f} '
                        f'L {x + s:.1f} {y:.1f} L {x + rad * 0.32:.1f} {y + rad * 0.32:.1f} '
                        f'L {x:.1f} {y + s:.1f} L {x - rad * 0.32:.1f} {y + rad * 0.32:.1f} '
                        f'L {x - s:.1f} {y:.1f} L {x - rad * 0.32:.1f} {y - rad * 0.32:.1f} Z" '
                        f'fill="{color}" opacity="{op:.2f}" class="pulse-star" '
                        f'style="animation-duration:{dur:.2f}s;animation-delay:{delay:.2f}s"/>'
                    )
                else:
                    stars_svg.append(
                        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad:.2f}" fill="{color}" opacity="{op:.2f}" '
                        f'filter="url(#act-glow)" class="pulse-star" '
                        f'style="animation-duration:{dur:.2f}s;animation-delay:{delay:.2f}s"/>'
                    )

    # Subtle bottom-right legend (Less ... More)
    leg_y = card_y + card_h - 18
    leg_svg = f"""
    <g class="act-font" font-size="11" fill="#64748B">
      <text x="{card_x + card_w - 134}" y="{leg_y + 3}" text-anchor="end">Less</text>
      <circle cx="{card_x + card_w - 118}" cy="{leg_y}" r="1.4" fill="#4C476D" opacity="0.5"/>
      <circle cx="{card_x + card_w - 101}" cy="{leg_y}" r="2.1" fill="#22D3EE" opacity="0.72"/>
      <circle cx="{card_x + card_w - 83}" cy="{leg_y}" r="2.8" fill="#A78BFA" opacity="0.85"/>
      <circle cx="{card_x + card_w - 64}" cy="{leg_y}" r="3.4" fill="#F0ABFC" opacity="0.95"/>
      <circle cx="{card_x + card_w - 44}" cy="{leg_y}" r="3.9" fill="#FFFFFF" filter="url(#act-glow)"/>
      <text x="{card_x + card_w - 32}" y="{leg_y + 3}">More</text>
    </g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {h}" width="{WIDTH}" height="{h}" role="img" aria-label="Activity Pulse: {esc(right_label)}">
  <defs>
    {common_defs("act", include_grain=False)}
    <radialGradient id="act-neb-c" cx="50%" cy="55%" r="52%">
      <stop offset="0%" stop-color="#8B5CF6" stop-opacity="0.16"/>
      <stop offset="55%" stop-color="#22D3EE" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="{BG_COLOR}" stop-opacity="0"/>
    </radialGradient>
    <filter id="act-glow" x="-120%" y="-120%" width="340%" height="340%">
      <feGaussianBlur stdDeviation="2.6" result="b"/>
      <feMerge>
        <feMergeNode in="b"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>
  <style>
    .act-font {{ font-family: {FONT_FAMILY}; }}
    .pulse-star {{ animation: starBreath 4.6s ease-in-out infinite; }}
    @keyframes starBreath {{
      0%, 100% {{ opacity: 0.55; }}
      50% {{ opacity: 1; }}
    }}
    {reduced_motion_css()}
  </style>
  <rect width="{WIDTH}" height="{h}" fill="{BG_COLOR}"/>
  <rect x="{card_x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="18"
        fill="url(#act-card-bg)" stroke="url(#act-border)" stroke-width="1"/>
  <rect x="{card_x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="18" fill="url(#act-neb-c)"/>

  <text x="{origin_x}" y="{card_y + 32}" font-size="12.5" font-weight="600" letter-spacing="3.2" fill="#CBD5E1" class="act-font">ACTIVITY PULSE</text>
  <text x="{card_x + card_w - inner_pad_x}" y="{card_y + 32}" text-anchor="end" font-size="12.5" font-weight="500" fill="#A78BFA" class="act-font">{esc(right_label)}</text>

  <!-- 53 x 7 starry contribution map -->
  {''.join(stars_svg)}

  {leg_svg}
</svg>
"""


def build_footer_svg(cfg: dict) -> str:
    h = 104
    footer = cfg.get("footer", {})
    line = esc(footer.get("line", "Let's work together").upper())
    handle = esc(footer.get("handle", "@ludviepradya"))
    rng = random.Random(505)
    stars = make_twinkle_stars(rng, WIDTH, h, 20)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {h}" width="{WIDTH}" height="{h}" role="img" aria-label="{line} — {handle}">
  <defs>
    {common_defs("foot", include_grain=False)}
    <radialGradient id="foot-neb" cx="50%" cy="80%" r="48%">
      <stop offset="0%" stop-color="#F0ABFC" stop-opacity="0.16"/>
      <stop offset="50%" stop-color="#8B5CF6" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="{BG_COLOR}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="foot-line" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#8B5CF6" stop-opacity="0"/>
      <stop offset="30%" stop-color="#8B5CF6" stop-opacity="0.45"/>
      <stop offset="50%" stop-color="#F0ABFC" stop-opacity="0.72"/>
      <stop offset="70%" stop-color="#22D3EE" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#22D3EE" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="foot-text-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#C4B5FD"/>
      <stop offset="50%" stop-color="#FFFFFF"/>
      <stop offset="100%" stop-color="#F0ABFC"/>
    </linearGradient>
  </defs>
  <style>
    .foot-font {{ font-family: {FONT_FAMILY}; }}
    .star-twinkle {{ animation: twinkle 5.2s ease-in-out infinite; }}
    .star-twinkle-slow {{ animation: twinkleSlow 7.2s ease-in-out infinite; }}
    @keyframes twinkle {{
      0%, 100% {{ opacity: 0.14; }}
      50% {{ opacity: 0.62; }}
    }}
    @keyframes twinkleSlow {{
      0%, 100% {{ opacity: 0.10; }}
      50% {{ opacity: 0.45; }}
    }}
    {reduced_motion_css()}
  </style>
  <rect width="{WIDTH}" height="{h}" fill="{BG_COLOR}"/>
  <rect width="{WIDTH}" height="{h}" fill="url(#foot-neb)"/>
  {stars}
  <line x1="120" y1="16" x2="780" y2="16" stroke="url(#foot-line)" stroke-width="1"/>
  <g text-anchor="middle" class="foot-font">
    <text x="450" y="54" font-size="16" font-weight="500" letter-spacing="5" fill="url(#foot-text-grad)">{line}</text>
    <text x="450" y="80" font-size="13" font-weight="500" letter-spacing="2.2" fill="#94A3B8">{handle}</text>
  </g>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate cosmic SVG assets for GitHub profile README.")
    parser.add_argument("--fetch", action="store_true", help="Fetch fresh stats from GitHub API.")
    args = parser.parse_args()

    cfg = load_json(CONFIG_PATH, None)
    if not cfg:
        raise SystemExit(f"Missing config file: {CONFIG_PATH}")

    if args.fetch:
        gh_stats = fetch_github_stats(cfg["username"])
        save_json(STATS_CACHE_PATH, gh_stats)
        print(f"[info] Saved GitHub stats from source={gh_stats['source']}")
    else:
        gh_stats = load_json(
            STATS_CACHE_PATH,
            {
                "username": cfg["username"],
                "repos": None,
                "commits": None,
                "total_contributions": None,
                "weeks": [],
                "source": "pending",
            },
        )

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    outputs = {
        "hero.svg": build_hero_svg(cfg),
        "tools.svg": build_tools_svg(cfg),
        "stats.svg": build_stats_svg(cfg, gh_stats),
        "skills.svg": build_skills_svg(cfg),
        "activity.svg": build_activity_svg(cfg, gh_stats),
        "footer.svg": build_footer_svg(cfg),
    }

    for filename, content in outputs.items():
        target = ASSETS_DIR / filename
        target.write_text(content, encoding="utf-8")
        print(f"[ok] Wrote {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
