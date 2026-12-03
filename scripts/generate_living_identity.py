#!/usr/bin/env python3
"""Generate an animated 3D-styled Living Identity SVG with live GitHub stats."""

import json
import os
import re
import urllib.request
from datetime import datetime, timezone

USERNAME = os.environ.get("GITHUB_USERNAME", "DigontaDas")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOTS_PATH = os.path.join(ROOT, "scripts", "portrait_dots.json")
OUT_PATH = os.path.join(ROOT, "assets", "living-identity.svg")


def fetch_graphql_stats(username: str, token: str) -> dict | None:
    query = """
    query($login: String!) {
      user(login: $login) {
        followers { totalCount }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
          totalCount
          nodes {
            stargazerCount
            primaryLanguage { name }
          }
        }
        contributionsCollection {
          contributionCalendar {
            totalContributions
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "living-identity-svg",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        user = data["data"]["user"]
        nodes = user["repositories"]["nodes"]
        stars = sum(n.get("stargazerCount", 0) for n in nodes)
        lang_counts: dict[str, int] = {}
        for n in nodes:
            pl = n.get("primaryLanguage")
            if pl and pl.get("name"):
                name = pl["name"]
                lang_counts[name] = lang_counts.get(name, 0) + 1
        top_langs = [k for k, _ in sorted(lang_counts.items(), key=lambda kv: -kv[1])[:3]]
        return {
            "repos": user["repositories"]["totalCount"],
            "stars": stars,
            "contributions": user["contributionsCollection"]["contributionCalendar"]["totalContributions"],
            "followers": user["followers"]["totalCount"],
            "languages": top_langs or ["Python", "TypeScript", "JavaScript"],
        }
    except Exception as exc:
        print(f"GraphQL fetch skipped: {exc}")
        return None


def fetch_rest_stats(username: str) -> dict:
    headers = {"User-Agent": "living-identity-svg"}
    req_u = urllib.request.Request(f"https://api.github.com/users/{username}", headers=headers)
    with urllib.request.urlopen(req_u, timeout=15) as r:
        user = json.loads(r.read().decode("utf-8"))

    req_r = urllib.request.Request(
        f"https://api.github.com/users/{username}/repos?per_page=100&type=owner", headers=headers
    )
    with urllib.request.urlopen(req_r, timeout=15) as r:
        repos = json.loads(r.read().decode("utf-8"))

    stars = sum(repo.get("stargazers_count", 0) for repo in repos)
    lang_counts: dict[str, int] = {}
    for repo in repos:
        l = repo.get("language")
        if l:
            lang_counts[l] = lang_counts.get(l, 0) + 1
    top_langs = [k for k, _ in sorted(lang_counts.items(), key=lambda kv: -kv[1])[:3]]

    # Fall back to cached contribution count if REST API doesn't expose calendar totals
    contributions = 525
    contrib_svg = os.path.join(ROOT, "profile-3d-contrib", "profile-night-green.svg")
    if os.path.exists(contrib_svg):
        text = open(contrib_svg, encoding="utf-8", errors="ignore").read()
        m = re.search(r"(\d+)\s+contributions", text, re.I)
        if m:
            contributions = int(m.group(1))

    return {
        "repos": user.get("public_repos", 21),
        "stars": stars,
        "contributions": contributions,
        "followers": user.get("followers", 8),
        "languages": top_langs or ["Python", "TypeScript", "JavaScript"],
    }


def build_portrait_dots(cx: float, cy: float, size: float) -> str:
    if not os.path.exists(DOTS_PATH):
        return ""
    data = json.load(open(DOTS_PATH, encoding="utf-8"))
    grid = data["grid"]
    step = size / grid
    x0 = cx - size / 2.0
    y0 = cy - size / 2.0
    parts = []
    for gx, gy, r, col in data["dots"]:
        px = round(x0 + (gx + 0.5) * step, 1)
        py = round(y0 + (gy + 0.5) * step, 1)
        pr = round(r * (step / 6.5), 2)
        parts.append(f'<circle cx="{px}" cy="{py}" r="{pr}" fill="{col}"/>')
    return "\n      ".join(parts)


def render_svg(stats: dict) -> str:
    langs_str = " / ".join(stats["languages"][:3])
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d UTC")
    dots_markup = build_portrait_dots(cx=735, cy=188, size=196)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="430" viewBox="0 0 960 430" fill="none">
  <style>
    @keyframes spinCW {{
      from {{ transform: rotate(0deg); }}
      to {{ transform: rotate(360deg); }}
    }}
    @keyframes spinCCW {{
      from {{ transform: rotate(360deg); }}
      to {{ transform: rotate(0deg); }}
    }}
    @keyframes float3D {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-6px); }}
    }}
    @keyframes pulseDot {{
      0%, 100% {{ opacity: 1; transform: scale(1); }}
      50% {{ opacity: 0.45; transform: scale(1.28); }}
    }}
    @keyframes scanSweep {{
      0% {{ transform: translateY(-60px); opacity: 0; }}
      15% {{ opacity: 0.32; }}
      85% {{ opacity: 0.32; }}
      100% {{ transform: translateY(440px); opacity: 0; }}
    }}
    @keyframes blinkCursor {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    .ring-cw {{
      transform-box: fill-box;
      transform-origin: center;
      animation: spinCW 26s linear infinite;
    }}
    .ring-ccw {{
      transform-box: fill-box;
      transform-origin: center;
      animation: spinCCW 18s linear infinite;
    }}
    .orbit-3d-a {{
      transform-box: fill-box;
      transform-origin: center;
      animation: spinCW 14s linear infinite;
    }}
    .orbit-3d-b {{
      transform-box: fill-box;
      transform-origin: center;
      animation: spinCCW 20s linear infinite;
    }}
    .portrait-float {{
      animation: float3D 4.8s ease-in-out infinite;
    }}
    .pulse-beacon {{
      transform-box: fill-box;
      transform-origin: center;
      animation: pulseDot 2.2s ease-in-out infinite;
    }}
    .scan-line {{
      animation: scanSweep 7s linear infinite;
    }}
    .cursor-blink {{
      animation: blinkCursor 1.1s step-end infinite;
    }}
  </style>

  <defs>
    <clipPath id="cardClip">
      <rect width="960" height="430" rx="22"/>
    </clipPath>
    <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="#1e293b" stroke-width="0.65" stroke-opacity="0.45"/>
    </pattern>
    <radialGradient id="avatarGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#f97316" stop-opacity="0.22"/>
      <stop offset="55%" stop-color="#0ea5e9" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#050814" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="scanGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#00dcf0" stop-opacity="0"/>
      <stop offset="50%" stop-color="#00dcf0" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#00dcf0" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="ringGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#f97316" stop-opacity="0.85"/>
      <stop offset="50%" stop-color="#00dcf0" stop-opacity="0.6"/>
      <stop offset="100%" stop-color="#f97316" stop-opacity="0.1"/>
    </linearGradient>
  </defs>

  <g clip-path="url(#cardClip)">
    <!-- Deep space blueprint base -->
    <rect width="960" height="430" fill="#060914"/>
    <rect width="960" height="430" fill="url(#grid)"/>

    <!-- Subtle 3D perspective floor grid lines -->
    <g stroke="#00dcf0" stroke-opacity="0.06" stroke-width="1">
      <line x1="0" y1="350" x2="960" y2="350"/>
      <line x1="0" y1="382" x2="960" y2="382"/>
      <line x1="0" y1="418" x2="960" y2="418"/>
      <line x1="480" y1="335" x2="480" y2="430"/>
      <line x1="360" y1="335" x2="260" y2="430"/>
      <line x1="600" y1="335" x2="700" y2="430"/>
      <line x1="240" y1="335" x2="60" y2="430"/>
      <line x1="720" y1="335" x2="900" y2="430"/>
    </g>

    <!-- Animated radar scanline -->
    <rect class="scan-line" x="0" y="0" width="960" height="48" fill="url(#scanGrad)"/>

    <!-- Top header row -->
    <circle class="pulse-beacon" cx="48" cy="39" r="4" fill="#00dcf0"/>
    <text x="62" y="43" fill="#64748b" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" letter-spacing="2.8">LIVING IDENTITY · AUTO-SYNC</text>
    <text x="918" y="43" text-anchor="end" fill="#64748b" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11">@{USERNAME.lower()}</text>

    <!-- Left identity block -->
    <text x="44" y="106" fill="#ea580c" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" letter-spacing="3.2">HELLO, WORLD. I'M</text>
    <text x="42" y="174" fill="#f8fafc" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="60" font-weight="800" letter-spacing="-1">Digonta</text>
    <text x="42" y="236" fill="#e2e8f0" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="56" font-weight="800" letter-spacing="-1">Das</text>
    <rect class="cursor-blink" x="158" y="196" width="12" height="42" rx="2" fill="#00dcf0"/>

    <text x="44" y="276" fill="#f1f5f9" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="15" font-weight="600">{langs_str}</text>
    <circle class="pulse-beacon" cx="50" cy="300" r="4" fill="#ef4444"/>
    <text x="64" y="304" fill="#94a3b8" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="13">Dhaka, Bangladesh</text>

    <!-- Right 3D gyroscopic orbital avatar stage -->
    <circle cx="735" cy="188" r="144" fill="url(#avatarGlow)"/>

    <!-- Tilted 3D elliptical orbital rings -->
    <g transform="rotate(-24 735 188)">
      <ellipse class="orbit-3d-a" cx="735" cy="188" rx="140" ry="44" stroke="#00dcf0" stroke-opacity="0.35" stroke-width="1.2" stroke-dasharray="6 8"/>
    </g>
    <g transform="rotate(28 735 188)">
      <ellipse class="orbit-3d-b" cx="735" cy="188" rx="136" ry="38" stroke="#f97316" stroke-opacity="0.38" stroke-width="1.1" stroke-dasharray="10 12"/>
    </g>

    <!-- Outer rotating HUD rings -->
    <circle class="ring-cw" cx="735" cy="188" r="124" stroke="url(#ringGrad)" stroke-width="1.4" stroke-dasharray="48 16 14 22"/>
    <circle class="ring-ccw" cx="735" cy="188" r="109" stroke="#334155" stroke-width="1" stroke-dasharray="4 6"/>

    <!-- Floating vector dot-matrix portrait -->
    <g class="portrait-float">
      {dots_markup}
    </g>

    <!-- Bottom live stats bar -->
    <line x1="42" y1="338" x2="918" y2="338" stroke="#1e293b" stroke-width="1"/>

    <text x="44" y="366" fill="#64748b" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" letter-spacing="2.2">REPOSITORIES</text>
    <text x="44" y="398" fill="#f8fafc" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="26" font-weight="700">{stats["repos"]}</text>
    <circle class="pulse-beacon" cx="235" cy="363" r="3.2" fill="#ea580c"/>

    <text x="278" y="366" fill="#64748b" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" letter-spacing="2.2">STARS</text>
    <text x="278" y="398" fill="#f8fafc" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="26" font-weight="700">{stats["stars"]}</text>
    <circle class="pulse-beacon" cx="468" cy="363" r="3.2" fill="#ea580c"/>

    <text x="512" y="366" fill="#64748b" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" letter-spacing="2.2">CONTRIBUTIONS</text>
    <text x="512" y="398" fill="#f8fafc" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="26" font-weight="700">{stats["contributions"]}</text>
    <circle class="pulse-beacon" cx="722" cy="363" r="3.2" fill="#ea580c"/>

    <text x="766" y="366" fill="#64748b" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" letter-spacing="2.2">FOLLOWERS</text>
    <text x="766" y="398" fill="#f8fafc" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="26" font-weight="700">{stats["followers"]}</text>

    <text x="918" y="416" text-anchor="end" fill="#475569" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9">synced {updated}</text>
  </g>

  <!-- Crisp outer border -->
  <rect x="0.6" y="0.6" width="958.8" height="428.8" rx="22" stroke="#1e293b" stroke-width="1.2"/>
</svg>
"""


def main() -> None:
    stats = fetch_graphql_stats(USERNAME, TOKEN) if TOKEN else None
    if stats is None:
        stats = fetch_rest_stats(USERNAME)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    svg = render_svg(stats)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {OUT_PATH} with stats: {stats}")


if __name__ == "__main__":
    main()
