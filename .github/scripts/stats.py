"""Draw a GitHub statistics card as an SVG, using only the GitHub API.

Usage: GITHUB_TOKEN=... python stats.py USERNAME OUTPUT.svg
"""

import json
import os
import sys
import urllib.request
from html import escape

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection { contributionCalendar { totalContributions } }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      totalCount
      nodes { languages(first: 20) { edges { size node { name } } } }
    }
  }
}
"""
COLORS = ["#3f8fd6", "#5fd0c5", "#8fb8e8", "#2f7f8c", "#6d86a8", "#c3d3e4"]
# Generated platform scaffolding (Flutter runners), not hand-written code.
SKIP = {"C++", "C", "CMake", "Swift", "Kotlin", "Objective-C"}


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise SystemExit(f"GitHub API error: {payload['errors']}")
    return payload["data"]["user"]


def language_shares(repos, limit=6):
    totals = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            if name not in SKIP:
                totals[name] = totals.get(name, 0) + edge["size"]
    whole = sum(totals.values()) or 1
    ranked = sorted(totals.items(), key=lambda item: -item[1])[:limit]
    shares = [(name, 100 * size / whole) for name, size in ranked]
    return [(name, share) for name, share in shares if share >= 1]


def render(user):
    contributions = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    repos = user["repositories"]
    shares = language_shares(repos["nodes"])
    shown = sum(share for _, share in shares) or 1

    bar, legend, x = [], [], 360.0
    for i, (name, share) in enumerate(shares):
        width = 400 * share / shown
        bar.append(f'<rect x="{x:.1f}" y="62" width="{width:.1f}" height="12" fill="{COLORS[i]}"/>')
        x += width
        col, row = i % 2, i // 2
        lx, ly = 360 + col * 205, 104 + row * 27
        legend.append(
            f'<circle cx="{lx + 5}" cy="{ly - 5}" r="5" fill="{COLORS[i]}"/>'
            f'<text x="{lx + 18}" y="{ly}" font-size="14" fill="#d5e1ec">{escape(name)} {share:.0f}%</text>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 180" role="img" aria-label="{contributions} contributions in the last year, {repos['totalCount']} public repositories">
<rect width="800" height="180" rx="12" fill="#0b1524"/>
<g font-family="'Segoe UI', Helvetica, Arial, sans-serif">
<text x="36" y="40" font-size="15" font-weight="600" fill="#a9bdd1">Last 12 months</text>
<text x="36" y="98" font-size="44" font-weight="700" fill="#f1f6fb">{contributions}</text>
<text x="36" y="124" font-size="14" fill="#a9bdd1">contributions</text>
<text x="186" y="98" font-size="44" font-weight="700" fill="#f1f6fb">{repos['totalCount']}</text>
<text x="186" y="124" font-size="14" fill="#a9bdd1">public repositories</text>
<text x="360" y="40" font-size="15" font-weight="600" fill="#a9bdd1">Most-used languages</text>
{''.join(bar)}{''.join(legend)}
</g>
</svg>
"""


if __name__ == "__main__":
    login, output = sys.argv[1:3]
    svg = render(fetch(login, os.environ["GITHUB_TOKEN"]))
    with open(output, "w", encoding="utf-8") as handle:
        handle.write(svg)
