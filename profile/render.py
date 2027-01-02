"""Draw the animated profile cards as SVG files. Standard library only.

GITHUB_TOKEN=... python profile/render.py OUTPUT_DIR

Edit the text in the "Content" section below. Contribution and language numbers
come from the GitHub API every time this runs.
"""

import base64
import datetime as dt
import json
import math
import os
import sys
import urllib.request
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
FONTS = json.loads((HERE / "fonts.json").read_text())
ICONS = json.loads((HERE / "icons.json").read_text())

# --- Content ---------------------------------------------------------------

LOGIN = "girishbanjari-dev"
NAME = "Girish Banjari"
ROLES = ["Software Engineer", "AI/ML and computer vision", "Full-stack developer", "Flutter app developer"]
FACTS = [
    ("work", "Jigyasha Career Counselling"),
    ("study", "B.Tech CSE, Columbia Institute (CSVTU)"),
    ("focus", "Computer vision and full-stack products"),
]
CHAT = [
    ("Hey! Quick intro?", "I'm Girish, a Software Engineer at Jigyasha."),
    ("What do you build on your own?", "A cricket coach that reads body pose and a DJ for your music."),
    ("Anything fun?", "A mechanical watch in 3D that tells the real time."),
    ("Still studying?", "Yes, B.Tech Computer Science, 2023 to 2027."),
]
ORBIT = ["python", "pytorch", "react", "flutter", "fastapi", "typescript", "docker", "firebase"]
STACK = [
    ("Languages and web", ["python", "typescript", "javascript", "dart", "php", "react", "nextdotjs", "html5", "css", "bootstrap"]),
    ("AI and backend", ["pytorch", "mediapipe", "opencv", "scikitlearn", "fastapi", "nodedotjs", "express", "sqlite", "mysql"]),
    ("Mobile, 3D and tools", ["flutter", "firebase", "threedotjs", "docker", "git", "github", "linux", "vite", "erpnext"]),
]
# (number, what it is, project, share of the bar to fill)
RESULTS = [
    ("60.8%", "validation accuracy", "AI Cricket Coach", 0.608),
    ("10", "cricket shots recognised", "AI Cricket Coach", 1),
    ("190", "automated tests", "AutoMix AI", 1),
    ("5", "tests for one bug fix", "ShopLedger", 1),
]
PROJECTS = [
    ("cricket", "AI Cricket Coach", ["Finds the shot type, joint angles and a", "technique score in a batting video."], "Python", ["pytorch", "mediapipe", "react", "flutter"]),
    ("automix", "AutoMix AI", ["Mixes your own music library like a DJ,", "with the beats of both songs locked."], "TypeScript", ["python", "fastapi", "react", "sqlite"]),
    ("watch", "Mechanical Time", ["A scroll-driven 3D film of a watch whose", "gears turn from real tooth counts."], "TypeScript", ["nextdotjs", "threedotjs", "react", "tailwindcss"]),
    ("shopledger", "ShopLedger fix", ["Fixed wrong GST on invoices in a legacy", "billing app. A workshop exercise."], "JavaScript", ["nodedotjs", "express", "html5", "css"]),
]
# Values needed for each trophy level: bronze, silver, gold.
TROPHIES = [
    ("Commits", "commits", (10, 100, 500)), ("Repos", "repos", (3, 15, 40)), ("Stars", "stars", (5, 30, 100)),
    ("Pull requests", "prs", (2, 16, 64)), ("Issues", "issues", (2, 16, 64)), ("Best streak", "streak", (3, 14, 30)),
    ("Years here", "years", (1, 3, 5)),
]
BADGES = {
    "pull-shark": ("Pull Shark", "2 merged PRs"), "quickdraw": ("Quickdraw", "close in 5 min"), "yolo": ("YOLO", "merge unreviewed"),
    "pair-extraordinaire": ("Pair Extraordinaire", "co-author a PR"), "starstruck": ("Starstruck", "16 stars"), "galaxy-brain": ("Galaxy Brain", "2 answers"),
}
# Generated platform scaffolding (Flutter runners), not hand-written code.
SKIP_LANGUAGES = {"C++", "C", "CMake", "Swift", "Kotlin", "Objective-C"}

# --- Look ------------------------------------------------------------------

BG, PANEL, LINE = "#101113", "#1b1d21", "#2b2e34"
INK, MUTED, DARK = "#f5f0e8", "#aaa49b", "#17130e"
ORANGE, YELLOW, GREEN, PINK, VIOLET = "#ff8b42", "#ffd35e", "#8dd594", "#ff9db0", "#b7a6f5"
ACCENTS = [ORANGE, YELLOW, GREEN, PINK]
LEVELS = ["#1f2126", "#34502f", "#57884a", "#8dd594", "#ffd35e", "#ff8b42"]
LANG_COLORS = {"Python": "#4b8bbe", "TypeScript": "#3b82d6", "JavaScript": "#f2dc5d", "Dart": "#2fc0c9", "HTML": "#e8643c", "CSS": "#8a5cc2"}
W = 840


def width(text, size, font="text"):
    table = FONTS[font]["widths"]
    return sum(table.get(char, 0.6) for char in text) * size


def label(x, y, text, size=15, fill=INK, font="text", anchor="start", extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{escape(text)}</text>'


def card(body, height, title, w=W, css="", fonts=("display", "text"), fill=BG):
    faces = "".join(
        f"@font-face{{font-family:{name};src:url(data:font/woff2;base64,{FONTS[name]['data']})}}"
        f".{name}{{font-family:{name},{'monospace' if name == 'mono' else 'Arial,sans-serif'}}}"
        for name in fonts
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {height}" role="img" aria-label="{escape(title)}">'
        f"<style>{faces}{css}"
        "@media(prefers-reduced-motion:reduce){*{animation:none!important;opacity:1!important}.scan,.hide,.cover,.ball{display:none}}</style>"
        f'<rect x=".5" y=".5" width="{w - 1}" height="{height - 1}" rx="14" fill="{fill}" stroke="{LINE}"/>{body}</svg>\n'
    )


def icon(slug, x, y, size, fill=None):
    data = ICONS[slug]
    color = fill or "#" + data["hex"]
    r, g, b = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    if 0.299 * r + 0.587 * g + 0.114 * b < 75:  # too dark on navy
        color = INK
    return f'<path transform="translate({x:.1f} {y:.1f}) scale({size / 24:.3f})" fill="{color}" d="{data["path"]}"/>'


# --- Data ------------------------------------------------------------------


def fetch_badges(login):
    """Achievement slugs shown on the public profile. GitHub has no API for these."""
    request = urllib.request.Request(f"https://github.com/{login}", headers={"User-Agent": "profile-cards"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            page = response.read().decode("utf-8", "replace")
    except OSError:
        return []
    return [slug for slug in BADGES if f"achievement={slug}" in page]


def fetch(login, token):
    query = """query($login:String!){user(login:$login){avatarUrl(size:360) createdAt followers{totalCount} pullRequests{totalCount} issues{totalCount}
      contributionsCollection{totalCommitContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
      repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC){totalCount nodes{isFork stargazerCount languages(first:20){edges{size node{name}}}}}}}"""
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise SystemExit(f"GitHub API error: {payload['errors']}")
    user = payload["data"]["user"]
    calendar = user["contributionsCollection"]["contributionCalendar"]
    totals = {}
    for repo in user["repositories"]["nodes"]:
        if repo["isFork"]:
            continue
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            if name not in SKIP_LANGUAGES:
                totals[name] = totals.get(name, 0) + edge["size"]
    portrait = HERE / "portrait.jpg"  # delete this file to use the GitHub avatar instead
    if portrait.exists():
        kind, picture = "image/jpeg", portrait.read_bytes()
    else:
        with urllib.request.urlopen(user["avatarUrl"], timeout=30) as response:
            kind, picture = response.headers.get_content_type(), response.read()
    avatar = f"data:{kind};base64,{base64.b64encode(picture).decode()}"
    return {
        "total": calendar["totalContributions"],
        "weeks": [[(d["date"], d["contributionCount"]) for d in w["contributionDays"]] for w in calendar["weeks"]],
        "repos": user["repositories"]["totalCount"],
        "languages": totals,
        "avatar": avatar,
        "commits": user["contributionsCollection"]["totalCommitContributions"],
        "stars": sum(repo["stargazerCount"] for repo in user["repositories"]["nodes"]),
        "prs": user["pullRequests"]["totalCount"],
        "issues": user["issues"]["totalCount"],
        "followers": user["followers"]["totalCount"],
        "years": (dt.date.today() - dt.date.fromisoformat(user["createdAt"][:10])).days // 365,
        "badges": fetch_badges(login),
    }


def streaks(days):
    longest = run = 0
    for _, count in days:
        run = run + 1 if count else 0
        longest = max(longest, run)
    tail = list(days)
    if tail and not tail[-1][1]:  # today may not have a contribution yet
        tail.pop()
    current = 0
    while tail and tail.pop()[1]:
        current += 1
    return current, longest


# --- Drawing helpers -------------------------------------------------------


def tone(color, factor):
    """Darken (below 1) or lighten (above 1) a hex colour."""
    rgb = [int(color[i : i + 2], 16) for i in (1, 3, 5)]
    rgb = [v * factor if factor <= 1 else v + (255 - v) * (factor - 1) for v in rgb]
    return "#" + "".join(f"{round(v):02x}" for v in rgb)


def block(x, base, w, h, depth, color):
    """A solid block: front face, right side and top, standing on `base`."""
    d = depth * 0.6
    return (
        f'<path d="M{x + w:.1f} {base:.1f}v{-h:.1f}l{depth:.1f} {-d:.1f}v{h:.1f}z" fill="{tone(color, 0.45)}"/>'
        f'<path d="M{x:.1f} {base - h:.1f}l{depth:.1f} {-d:.1f}h{w:.1f}l{-depth:.1f} {d:.1f}z" fill="{tone(color, 1.3)}"/>'
        f'<rect x="{x:.1f}" y="{base - h:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{tone(color, 0.82)}"/>'
    )


def title(text, note="", w=W):
    return label(28, 42, text, 20, INK, "display") + (label(w - 28, 41, note, 13, MUTED, "mono", "end") if note else "")


def flat(data):
    return [day for week in data["weeks"] for day in week]


def short(date):
    return dt.date.fromisoformat(date).strftime("%d %b").lstrip("0")


# --- Cards -----------------------------------------------------------------


def header(data):
    days = flat(data)
    _, longest = streaks(days)
    cx, cy, r = 196, 184, 92
    parts = [
        f'<radialGradient id="glow"><stop offset="0" stop-color="{ORANGE}" stop-opacity=".3"/><stop offset="1" stop-color="{ORANGE}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{ORANGE}"/><stop offset=".55" stop-color="{YELLOW}"/><stop offset="1" stop-color="{GREEN}"/></linearGradient>'
        f'<clipPath id="t"><rect x="400" y="146" width="410" height="32"/></clipPath><clipPath id="p"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath><circle cx="{cx}" cy="{cy}" r="172" fill="url(#glow)"/>'
    ]
    # One tick per week of the year: the longer and warmer, the busier the week.
    weeks = [sum(c for _, c in week) for week in data["weeks"][-52:]]
    peak = max(weeks) or 1
    for i, count in enumerate(weeks):
        level = 0 if not count else min(5, 1 + int(4 * count / peak))
        parts.append(f'<rect x="{cx - 2}" y="{cy - r - 14 - 5 - 14 * count / peak:.1f}" width="4" height="{5 + 14 * count / peak:.1f}" rx="2" fill="{LEVELS[level] if count else LINE}" transform="rotate({i * 360 / len(weeks):.1f} {cx} {cy})"/>')
    orbit = 148
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{orbit}" fill="none" stroke="{LINE}" stroke-dasharray="2 6"/>')
    for i, slug in enumerate(ORBIT):
        angle = i * 360 / len(ORBIT)
        px, py = cx + orbit * math.cos(math.radians(angle)), cy + orbit * math.sin(math.radians(angle))
        parts.append(
            f'<g class="orbit" style="transform-origin:{cx}px {cy}px"><g class="upright" style="transform-origin:{px:.1f}px {py:.1f}px">'
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="17" fill="{PANEL}" stroke="{LINE}"/>{icon(slug, px - 9, py - 9, 18)}</g></g>'
        )
    if data["avatar"]:
        parts.append(f'<image href="{data["avatar"]}" x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" clip-path="url(#p)" preserveAspectRatio="xMidYMid slice"/>')
    else:
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{PANEL}"/>' + label(cx, cy + 22, "GB", 62, ORANGE, "display", "middle"))
    # Tiles cover the photo, then shrink away in a diagonal wave.
    n, cell = 9, 2 * r / 9
    tiles = ""
    for row in range(n):
        for col in range(n):
            tx, ty = cx - r + col * cell, cy - r + row * cell
            shade = [PANEL, "#24262b", tone(ORANGE, 0.45), "#1f2126"][(row * 5 + col * 3) % 4]
            tiles += f'<rect class="cover" x="{tx:.1f}" y="{ty:.1f}" width="{cell + 0.6:.1f}" height="{cell + 0.6:.1f}" fill="{shade}" style="transform-origin:{tx + cell / 2:.1f}px {ty + cell / 2:.1f}px;animation-delay:{(row + col) * 0.07:.2f}s"/>'
    around = 2 * math.pi * (r + 5)
    parts.append(f'<g clip-path="url(#p)">{tiles}</g><circle class="spin" style="transform-origin:{cx}px {cy}px" cx="{cx}" cy="{cy}" r="{r + 5}" fill="none" stroke="url(#ring)" stroke-width="3.5" stroke-linecap="round" stroke-dasharray="{around * 0.76:.0f} {around * 0.24:.0f}"/>')
    x = 404
    parts.append(label(x, 82, "$ whoami", 15, GREEN, "mono") + label(x, 132, NAME, 44, INK, "display", extra='letter-spacing="-1"'))
    count, each = len(ROLES), 4
    css = (
        ".orbit{animation:turn 60s linear infinite}.upright{animation:turn 60s linear infinite reverse}.spin{animation:turn 14s linear infinite}@keyframes turn{to{transform:rotate(360deg)}}"
        ".cover{animation:uncover .6s ease-in both}@keyframes uncover{to{transform:scale(0)}}"
        f".role{{opacity:0;animation:role {count * each}s steps(1) infinite}}@keyframes role{{0%{{opacity:1}}{100 / count:.2f}%,100%{{opacity:0}}}}"
        f".type{{animation:type {count * each}s infinite}}.blink{{animation:blink 1s steps(1) infinite}}@keyframes blink{{50%{{opacity:0}}}}"
        f"@keyframes type{{0%{{transform:translateX(0);animation-timing-function:steps(22)}}{42 / count:.2f}%,100%{{transform:translateX(var(--w))}}}}"
    )
    for i, role in enumerate(ROLES):
        w = len(role) * 11.4 + 2
        delay = f"animation-delay:{i * each}s"
        parts.append(
            f'<g clip-path="url(#t)"><g class="role{" hide" if i else ""}" style="{delay}">{label(x, 168, role, 19, YELLOW, "mono")}'
            f'<g class="type hide" style="--w:{w:.0f}px;{delay}"><rect x="{x}" y="148" width="340" height="28" fill="{BG}"/><rect class="blink" x="{x + 2}" y="151" width="9" height="21" fill="{ORANGE}"/></g></g></g>'
        )
    for i, (kind, text) in enumerate(FACTS):
        y = 206 + i * 25
        parts.append(label(x, y, kind, 14, [ORANGE, YELLOW, GREEN][i], "mono") + label(x + 56, y, text, 15.5, MUTED))
    parts.append(f'<path d="M{x} 276H{W - 30}" stroke="{LINE}"/>')
    for i, (value, name) in enumerate(((data["total"], "contributions"), (data["repos"], "repositories"), (data["stars"], "stars"), (longest, "day streak"))):
        px = x + (0, 124, 236, 306)[i]
        parts.append(label(px, 310, str(value), 26, INK, "display") + label(px, 330, name, 13, MUTED))
    return card("".join(parts), 368, f"{NAME}, {ROLES[0]} at {FACTS[0][1]}", css=css, fonts=("display", "text", "mono"))


def about(data):
    face = (
        f'<clipPath id="a"><circle cx="46" cy="32" r="18"/></clipPath><image href="{data["avatar"]}" x="28" y="14" width="36" height="36" clip-path="url(#a)"/>'
        if data["avatar"] else f'<circle cx="46" cy="32" r="18" fill="{ORANGE}"/>' + label(46, 37, "GB", 14, DARK, "display", "middle")
    )
    parts = [
        f'<path d="M1 64V15A14 14 0 0 1 15 1H{W - 15}A14 14 0 0 1 {W - 1} 15V64Z" fill="{PANEL}"/>{face}<circle cx="59" cy="45" r="5" fill="{GREEN}" stroke="{PANEL}" stroke-width="2"/>'
        + label(78, 30, NAME, 16, INK, "display") + label(78, 50, "Software Engineer, India", 13.5, GREEN) + label(W - 28, 38, "about me", 13, MUTED, "mono", "end")
    ]
    css = ".m{opacity:0;animation:pop .45s ease-out forwards}@keyframes pop{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}.w{opacity:0;animation:wait 1s steps(1) forwards}@keyframes wait{0%{opacity:1}100%{opacity:0}}.d{animation:dot .6s ease-in-out infinite alternate}@keyframes dot{to{transform:translateY(-4px)}}"
    y = 84
    for i, (question, answer) in enumerate(CHAT):
        start = 0.3 + i * 2
        w1, w2 = width(question, 16) + 34, width(answer, 16) + 34
        left = W - 28 - w2
        parts.append(f'<g class="m" style="animation-delay:{start:.1f}s"><path d="M28 {y + 26}V{y + 42}L42 {y + 36}Z" fill="{PANEL}"/><rect x="28" y="{y}" width="{w1:.0f}" height="38" rx="13" fill="{PANEL}"/>{label(45, y + 24.5, question, 16, INK)}</g>')
        y += 48
        dots = "".join(f'<circle class="d" style="animation-delay:{k * 0.15:.2f}s" cx="{W - 72 + k * 12}" cy="{y + 20}" r="3.5" fill="{DARK}"/>' for k in range(3))
        parts.append(f'<g class="w hide" style="animation-delay:{start + 0.5:.1f}s"><rect x="{W - 92}" y="{y}" width="64" height="38" rx="13" fill="{ORANGE}"/>{dots}</g>')
        parts.append(f'<g class="m" style="animation-delay:{start + 1.5:.1f}s"><path d="M{W - 28} {y + 26}V{y + 42}L{W - 42} {y + 36}Z" fill="{ORANGE}"/><rect x="{left:.0f}" y="{y}" width="{w2:.0f}" height="38" rx="13" fill="{ORANGE}"/>{label(left + 17, y + 24.5, answer, 16, DARK)}</g>')
        y += 54
    return card("".join(parts), y + 8, "About me: " + " ".join(f"{q} {a}" for q, a in CHAT), css=css, fonts=("display", "text", "mono"))


def stack(data):
    """Three carousels. Every coin follows an ellipse, larger and brighter at the front."""
    total = sum(len(slugs) for _, slugs in STACK)
    parts, css = [title("Tech stack", f"{total} tools")], ""
    steps, cx, rx, ry = 24, W / 2, 340, 46
    for row, (name, slugs) in enumerate(STACK):
        cy, color = 128 + row * 156, ACCENTS[row]
        parts.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{LINE}" stroke-dasharray="3 6"/>' + label(cx, cy - 1, name, 16, color, "display", "middle"))
        frames = []
        for k in range(steps + 1):
            a = 2 * math.pi * k / steps + math.pi / 2
            front = (math.sin(a) + 1) / 2
            frames.append(f"{100 * k / steps:.2f}%{{transform:translate({cx + rx * math.cos(a):.1f}px,{cy + ry * math.sin(a):.1f}px) scale({0.62 + 0.5 * front:.3f});opacity:{0.45 + 0.55 * front:.2f}}}")
        seconds = 34 + row * 4
        css += f"@keyframes r{row}{{{''.join(frames)}}}.r{row}{{animation:r{row} {seconds}s linear infinite{' reverse' if row % 2 else ''}}}"
        for i, slug in enumerate(slugs):
            a = 2 * math.pi * i / len(slugs) + math.pi / 2
            front = (math.sin(a) + 1) / 2
            still = f"transform:translate({cx + rx * math.cos(a):.1f}px,{cy + ry * math.sin(a):.1f}px) scale({0.62 + 0.5 * front:.3f})"
            share = i / len(slugs) if row % 2 == 0 else 1 - i / len(slugs)
            hexa = "#" + ICONS[slug]["hex"]
            lum = sum(w * int(hexa[p : p + 2], 16) for w, p in ((0.299, 1), (0.587, 3), (0.114, 5)))
            fill = tone(hexa, 0.62) if lum > 185 else hexa
            d = ICONS[slug]["path"]
            parts.append(
                f'<g class="r{row}" style="{still};animation-delay:-{share * seconds:.2f}s"><ellipse cy="31" rx="17" ry="4" fill="#000" opacity=".4"/>'
                f'<circle cy="3" r="26" fill="#a59f95"/><circle r="26" fill="#f7f3ec"/><path transform="translate(-14 -14) scale(1.167)" fill="{fill}" d="{d}"/></g>'
            )
    names = ", ".join(ICONS[s]["title"] for _, slugs in STACK for s in slugs)
    return card("".join(parts), 526, "Tech stack: " + names, css=css, fonts=("display", "text", "mono"))


def stats(data):
    bars = [("Commits", data["commits"], ORANGE), ("Repos", data["repos"], YELLOW), ("Stars", data["stars"], GREEN), ("PRs", data["prs"], PINK), ("Issues", data["issues"], VIOLET)]
    peak = max(max(v for _, v, _ in bars), 1)
    active = sum(1 for _, c in flat(data) if c)
    parts = [title("GitHub stats", w=412), f'<path d="M18 214H272L294 200H40Z" fill="{PANEL}"/>']
    css = ".up{animation:up 1.1s cubic-bezier(.2,.9,.3,1) backwards;transform-origin:0 208px}@keyframes up{from{transform:scaleY(0)}}.coin{transform-origin:346px 132px;animation:flip 5s ease-in-out infinite}@keyframes flip{0%,60%,100%{transform:none}80%{transform:scaleX(.08)}}"
    for i, (name, value, color) in enumerate(bars):
        x, h = 28 + i * 50, 6 + 104 * math.sqrt(value / peak)
        parts.append(f'<g class="up" style="animation-delay:{i * 0.1:.1f}s">{block(x, 208, 28, h, 12, color)}</g>' + label(x + 18, 208 - h - 14, str(value), 17, INK, "display", "middle") + label(x + 16, 234, name, 12.5, MUTED, anchor="middle"))
    parts.append(
        f'<ellipse cx="346" cy="204" rx="34" ry="6" fill="#000" opacity=".5"/><g class="coin"><circle cx="349" cy="134" r="46" fill="{tone(YELLOW, 0.5)}"/><circle cx="346" cy="132" r="46" fill="{YELLOW}"/>'
        f'<circle cx="346" cy="132" r="38" fill="none" stroke="{tone(YELLOW, 0.62)}" stroke-width="2"/>{label(346, 145, str(active), 36, DARK, "display", "middle")}</g>' + label(346, 234, "active days", 12.5, MUTED, anchor="middle")
    )
    return card("".join(parts), 254, "GitHub stats: " + ", ".join(f"{v} {n.lower()}" for n, v, _ in bars) + f", {active} active days", 412, css)


def languages(data):
    ranked = sorted(data["languages"].items(), key=lambda item: -item[1])
    whole = sum(size for _, size in ranked) or 1
    shares = [(n, s / whole, LANG_COLORS.get(n, VIOLET)) for n, s in ranked[:5]]
    rest = 1 - sum(s for _, s, _ in shares)
    if rest > 0.005:
        shares.append(("Other", rest, "#77736d"))
    r, width_, depth = 62, 42, 18
    circle = 2 * math.pi * r

    def ring(factor):
        out, start = "", 0.0
        for _, share, color in shares:
            out += f'<circle r="{r}" fill="none" stroke="{tone(color, factor)}" stroke-width="{width_}" stroke-dasharray="{max(share * circle - 1.5, 1):.1f} {circle:.1f}" stroke-dashoffset="{-start * circle:.1f}"/>'
            start += share
        return out

    parts = [title("Most-used languages", w=412), f'<defs><g id="lo">{ring(0.5)}</g></defs><ellipse cx="112" cy="174" rx="92" ry="44" fill="#000" opacity=".45"/>']
    parts += [f'<use href="#lo" transform="translate(112 {148 + depth - k}) scale(1 .56) rotate(-60)"/>' for k in range(0, depth, 2)]
    parts.append(f'<g class="lift"><g transform="translate(112 148) scale(1 .56) rotate(-60)">{ring(1)}</g></g>')
    css = ".lift{animation:lift 1s ease-out backwards}@keyframes lift{from{opacity:0;transform:translateY(-26px)}}"
    for i, (name, share, color) in enumerate(shares):
        y = 82 + i * 27
        parts.append(f'<rect x="236" y="{y - 11}" width="12" height="12" rx="3" fill="{color}"/>' + label(257, y, name, 15) + label(388, y, f"{share * 100:.0f}%", 15, MUTED, anchor="end"))
    return card("".join(parts), 254, "Most-used languages: " + ", ".join(f"{n} {s * 100:.0f}%" for n, s, _ in shares), 412, css)


def streak(data):
    days = flat(data)
    current, longest = streaks(days)
    run = best_end = 0
    for i, (_, count) in enumerate(days):
        run = run + 1 if count else 0
        if run == longest and longest and not best_end:
            best_end = i
    span = f"{short(days[best_end - longest + 1][0])} to {short(days[best_end][0])}" if longest else "none yet"
    parts = [f'<path d="M280 36V134M560 36V134" stroke="{LINE}"/>']
    for x, value, name, note in ((140, data["total"], "Total contributions", "last 12 months"), (700, longest, "Longest streak", span)):
        parts.append(label(x, 82, str(value), 38, INK, "display", "middle") + label(x, 110, name, 15, INK, anchor="middle") + label(x, 131, note, 13.5, MUTED, anchor="middle"))
    ring = 2 * math.pi * 38
    parts.append(
        f'<circle cx="420" cy="76" r="38" fill="none" stroke="{LINE}" stroke-width="5"/><circle class="arc" cx="420" cy="76" r="38" fill="none" stroke="{ORANGE}" stroke-width="5" stroke-linecap="round" stroke-dasharray="{ring * min(1, current / max(longest, 1)):.1f} {ring:.1f}" transform="rotate(-90 420 76)" opacity="{1 if current else 0}"/>'
        f'<g class="fire"><path d="M420 18c9 9 14 15 14 23a14 14 0 0 1-28 0c0-6 3-9 6-13 1 4 3 6 5 6 3-4 1-10 3-16z" fill="{ORANGE}" stroke="{BG}" stroke-width="3"/><path d="M420 35c4 4 6 7 6 11a6 6 0 0 1-12 0c0-4 3-6 6-11z" fill="{YELLOW}"/></g>'
        + label(420, 92, str(current), 30, INK, "display", "middle") + label(420, 138, "Current streak", 15, ORANGE, anchor="middle")
    )
    css = ".fire{transform-origin:420px 54px;animation:fire 1.1s ease-in-out infinite alternate}@keyframes fire{from{transform:scale(1,.94) rotate(-2deg)}to{transform:scale(1.04,1.08) rotate(2deg)}}"
    return card("".join(parts), 162, f"{data['total']} contributions, current streak {current} days, longest streak {longest} days", css=css)


def calendar(data):
    """The year as a pitch: a ball bounces through every week that had a contribution."""
    weeks = data["weeks"][-53:]
    peak = max((c for w in weeks for _, c in w), default=1) or 1
    step, x0, y0, seconds = 14.4, 50, 124, 12
    parts = [title(f"{data['total']} contributions in the last year")]
    xs = [x0 + i * step + 6 for i, week in enumerate(weeks) if any(c for _, c in week)]
    tops = {}
    month = None
    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        parts.append(label(x0 - 8, y0 + row * step + 10, name, 12, MUTED, anchor="end"))
    for i, week in enumerate(weeks):
        first = dt.date.fromisoformat(week[0][0])
        if first.month != month:
            if first.day <= 7 and i < 51:
                parts.append(label(x0 + i * step, y0 + 7 * step + 16, first.strftime("%b"), 13, MUTED))
            month = first.month
        when = (i * step + 6) / (53 * step) * seconds
        for date, count in week:
            row = (dt.date.fromisoformat(date).weekday() + 1) % 7
            x, y = x0 + i * step, y0 + row * step
            level = 0 if not count else min(5, 1 + round(4 * count / peak))
            if count:
                tops[x + 6] = min(tops.get(x + 6, 999), y)
                parts.append(f'<rect class="hit" x="{x:.1f}" y="{y:.1f}" width="11.6" height="11.6" rx="3" fill="{LEVELS[level]}" style="transform-origin:{x + 6:.1f}px {y + 6:.1f}px;animation-delay:{when:.2f}s"/>')
            else:
                parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="11.6" height="11.6" rx="3" fill="{LEVELS[0]}"/>')
    # Hop between active weeks on parabolas, sampled into keyframes.
    stops = [(x0, y0)] + [(x, tops[x]) for x in xs] + [(x0 + 53 * step, y0)]
    frames = []
    for (xa, ya), (xb, yb) in zip(stops, stops[1:]):
        height = min(56, 14 + (xb - xa) * 0.35)
        for k in range(8):
            t = k / 8
            x, y = xa + (xb - xa) * t, ya + (yb - ya) * t - 4 * height * t * (1 - t) - 6
            frames.append(f"{100 * (x - x0) / (53 * step):.2f}%{{transform:translate({x:.1f}px,{max(y, 62):.1f}px)}}")
    frames.append(f"100%{{transform:translate({stops[-1][0]:.1f}px,{y0 - 6}px)}}")
    css = (
        f".ball{{animation:ball {seconds}s linear infinite}}@keyframes ball{{{''.join(frames)}}}"
        f".hit{{animation:hit {seconds}s ease-out infinite}}@keyframes hit{{0%{{fill:#fff;transform:scale(1.5)}}6%{{transform:none}}9%{{fill:var(--x)}}}}"
    )
    css = css.replace("9%{fill:var(--x)}", "")
    parts.append('<g class="ball"><circle r="7" fill="#c8372d"/><path d="M-3-6.3Q0 0-3 6.3M0-7Q3 0 0 7" stroke="#f7e3d0" stroke-width="1.2" fill="none"/></g>')
    parts.append(label(W - 28 - 6 * 17 - 50, 278, "Less", 13, MUTED, anchor="end") + "".join(f'<rect x="{W - 28 - 6 * 17 - 40 + k * 17}" y="267" width="12" height="12" rx="3" fill="{c}"/>' for k, c in enumerate(LEVELS)) + label(W - 28, 278, "More", 13, MUTED, anchor="end"))
    parts.append(label(28, 278, "The ball bounces on every week I contributed.", 13.5, MUTED))
    return card("".join(parts), 298, f"{data['total']} contributions in the last year", css=css)


def activity(data):
    days = flat(data)[-60:]
    peak = max((c for _, c in days), default=0)
    base, left, step = 196, 52, 12.4
    parts = [title("Contribution activity", "last 60 days")]
    top = 4 * math.ceil(max(peak, 1) / 4)
    for k in range(5):
        y = base - 110 * k / 4
        parts.append(f'<path d="M{left} {y:.1f}H{left + 60 * step + 8:.0f}" stroke="{LINE}" stroke-dasharray="3 5"/>' + label(left - 10, y + 4, f"{top * k / 4:g}", 12, MUTED, anchor="end"))
    parts.append(f'<path d="M{left} {base}H{left + 60 * step:.0f}l8-5H{left + 8}Z" fill="{PANEL}"/>')
    marked = False
    for i, (date, count) in enumerate(days):
        x = left + 2 + i * step
        if count:
            h = 110 * count / top
            color = ORANGE if count == peak else YELLOW
            parts.append(f'<g class="up" style="animation-delay:{i * 0.02:.2f}s">{block(x, base, 7.5, h, 5, color)}</g>')
            if count == peak and not marked:
                marked = True
                text = f"{count} on {short(date)}"
                w = width(text, 13) + 18
                px = min(max(x + 6 - w / 2, left), W - 28 - w)
                parts.append(f'<rect x="{px:.1f}" y="{base - h - 32:.1f}" width="{w:.1f}" height="22" rx="7" fill="{INK}"/>' + label(px + 9, base - h - 16.5, text, 13, DARK))
        if i % 10 == 0:
            parts.append(label(x + 4, base + 22, short(date), 13, MUTED, anchor="middle" if i else "start"))
    css = f".up{{transform-origin:0 {base}px;animation:up 1s cubic-bezier(.2,.9,.3,1) backwards}}@keyframes up{{from{{transform:scaleY(0)}}}}"
    return card("".join(parts), 236, f"Contribution activity over the last 60 days, peak {peak} in a day", css=css, fonts=("display", "text", "mono"))


def trophies(data):
    values = {**data, "streak": streaks(flat(data))[1]}
    metals = [("#3a3d43", ""), ("#c9794a", "Bronze"), ("#c3c8cf", "Silver"), ("#f0bd3f", "Gold")]
    parts, spoken = [title("Trophy cabinet", "updated daily")], []
    css = ".fill{animation:fill 1.2s ease-out backwards}@keyframes fill{from{transform:scaleX(0)}}.glint{animation:glint 5s ease-in-out infinite}@keyframes glint{0%,60%{transform:translateX(-60px)}90%,100%{transform:translateX(70px)}}"
    cup = "M-23 0H23C23 24 15 37 4 41V53H13V60H-13V53H-4V41C-15 37-23 24-23 0Z"
    parts.append(f'<clipPath id="cup"><path d="{cup}"/></clipPath>')
    for i, (name, key, goals) in enumerate(TROPHIES):
        value = values[key]
        tier = sum(value >= goal for goal in goals)
        color, metal = metals[tier]
        x = 74 + i * 115.3
        goal = goals[min(tier, 2)]
        glint = f'<g clip-path="url(#cup)"><rect class="glint hide" style="animation-delay:{i * 0.25:.2f}s" x="-6" y="-2" width="11" height="64" fill="#fff" opacity=".5"/></g>' if tier else ""
        parts.append(
            f'<path d="M{x - 15:.1f} 62H{x + 15:.1f}L{x + 34:.1f} 142H{x - 34:.1f}Z" fill="{color}" opacity=".09"/>'
            f'<g transform="translate({x:.1f} 76)"><path d="M-22 6C-40 2-40 27-17 29M22 6C40 2 40 27 17 29" fill="none" stroke="{tone(color, 0.75)}" stroke-width="5"/>'
            f'<path d="{cup}" fill="{color}"/><path d="M6 0H23C23 24 15 37 4 41V53H13V60H4Z" fill="{tone(color, 0.72)}"/><ellipse rx="23" ry="5" fill="{tone(color, 0.55)}"/>{glint}</g>'
            + block(x - 32, 158, 58, 18, 8, "#3a3d43")
            + label(x, 180, name, 14, INK, anchor="middle")
            + label(x, 198, f"{value}", 15, color if tier else MUTED, "display", "middle")
            + f'<rect x="{x - 30:.1f}" y="208" width="60" height="4" rx="2" fill="{LINE}"/><rect class="fill" style="transform-origin:{x - 30:.1f}px 0" x="{x - 30:.1f}" y="208" width="{60 * min(1, value / goal):.1f}" height="4" rx="2" fill="{color if tier else MUTED}"/>'
            + label(x, 230, metal or f"bronze at {goals[0]}", 12.5, MUTED, anchor="middle")
        )
        spoken.append(f"{name} {value}" + (f" ({metal})" if metal else ""))
    return card("".join(parts), 246, "Trophy cabinet: " + ", ".join(spoken), css=css, fonts=("display", "text", "mono"))


def achievements(data):
    owned = [slug for slug in BADGES if slug in data["badges"]]
    parts = [title("GitHub achievements", f"{len(owned)} of {len(BADGES)} unlocked")]
    marks = {
        "pull-shark": "M-14 10C-8-2-2-10 10-14 7-4 9 3 14 10Z", "quickdraw": "M3-15-11 3H-1L-4 15 11-4H1Z", "yolo": "M0-15 15 11H-15ZM0-5V3M0 7V8",
        "pair-extraordinaire": "M-6-11A6 6 0 1 1-6.1-11ZM8-11A6 6 0 1 1 7.9-11ZM-15 13C-15 3 1 3 1 13ZM3 13C3 7 15 5 15 13Z",
        "starstruck": "M0-15 4.4-5 15-4.2 6.8 2.6 9.4 13 0 7.3-9.4 13-6.8 2.6-15-4.2-4.4-5Z", "galaxy-brain": "M0-12A12 12 0 1 1-.1-12ZM-17 5C-8 12 12 4 17-6",
    }
    for i, slug in enumerate(sorted(BADGES, key=lambda s: s not in owned)):
        name, goal = BADGES[slug]
        have = slug in owned
        x, color = 88 + i * 133, ACCENTS[i % 4] if have else "#5b5e65"
        line = slug in ("yolo", "galaxy-brain")
        parts.append(
            f'<g class="{"bob" if have else ""}" style="animation-delay:{i * 0.2:.1f}s"><path d="M{x} 64L{x + 34} 83V122L{x} 141L{x - 34} 122V83Z" fill="{PANEL}" stroke="{color}" stroke-width="2" {"" if have else 'stroke-dasharray="4 5"'} stroke-linejoin="round"/>'
            f'<path transform="translate({x} 103)" d="{marks[slug]}" fill="{"none" if line else color}" stroke="{color}" stroke-width="{3 if line else 0}" stroke-linecap="round" stroke-linejoin="round"/></g>'
            + label(x, 166, name, 13.5, INK if have else MUTED, anchor="middle") + label(x, 185, "unlocked" if have else goal, 12.5, color if have else MUTED, anchor="middle")
        )
    css = ".bob{animation:bob 3s ease-in-out infinite alternate}@keyframes bob{to{transform:translateY(-4px)}}"
    return card("".join(parts), 204, f"GitHub achievements: {len(owned)} of {len(BADGES)} unlocked", css=css, fonts=("display", "text", "mono"))


def results(data):
    parts = [title("Project results", "tests and accuracy")]
    css = ".fill{animation:fill 1.3s ease-out backwards}@keyframes fill{from{transform:scaleX(0)}}"
    for i, (number, what, where, share) in enumerate(RESULTS):
        x = 24 + i * 200
        parts.append(
            f'<rect x="{x}" y="62" width="192" height="138" rx="12" fill="{ACCENTS[i]}"/>' + label(x + 18, 92, where, 15, DARK) + label(x + 17, 138, number, 38, DARK, "display", extra='letter-spacing="-1"')
            + label(x + 18, 162, what, 14.5, DARK) + f'<rect x="{x + 18}" y="177" width="156" height="6" rx="3" fill="{DARK}" opacity=".2"/><rect class="fill" style="transform-origin:{x + 18}px 0;animation-delay:{i * 0.15:.2f}s" x="{x + 18}" y="177" width="{156 * share:.0f}" height="6" rx="3" fill="{DARK}"/>'
        )
    return card("".join(parts), 222, "Project results: " + ", ".join(f"{w}: {n} {t}" for n, t, w, _ in RESULTS), css=css, fonts=("display", "text", "mono"))


def project(name, lines, language, slugs, color):
    def draw(data):
        parts = [
            f'<clipPath id="k"><rect width="412" height="182" rx="14"/></clipPath><g clip-path="url(#k)"><circle cx="372" cy="14" r="92" fill="#fff" opacity=".16"/><circle cx="330" cy="206" r="62" fill="{DARK}" opacity=".08"/></g>',
            label(24, 48, name, 22, DARK, "display"),
            f'<circle cx="376" cy="38" r="16" fill="{DARK}"/><path class="go" d="M371 43 381 33M373 33H381V41" fill="none" stroke="{color}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>',
        ]
        parts += [label(24, 82 + i * 23, line, 16.5, DARK) for i, line in enumerate(lines)]
        pill = width(language, 14) + 42
        parts.append(f'<rect x="24" y="134" width="{pill:.0f}" height="28" rx="14" fill="{DARK}"/><circle cx="40" cy="148" r="5" fill="{LANG_COLORS[language]}"/>' + label(53, 153, language, 14, INK))
        for i, slug in enumerate(slugs):
            x = 388 - (len(slugs) - i) * 35
            parts.append(f'<rect x="{x}" y="134" width="29" height="29" rx="8" fill="{DARK}"/>' + icon(slug, x + 6, 140, 17))
        css = ".go{animation:go 2.4s ease-in-out infinite}@keyframes go{50%{transform:translate(2px,-2px)}}"
        return card("".join(parts), 182, f"{name}: {' '.join(lines)}", 412, css, fill=color)

    return draw


def link(name, color):
    def draw(data):
        mark = icon("github", 20, 14, 22, INK) if name == "GitHub" else '<rect x="20" y="14" width="22" height="22" rx="4" fill="#2f7cd0"/>' + label(31, 30.5, "in", 15, "#fff", "display", "middle")
        line = f'<rect class="line" x="20" y="46" width="120" height="3" rx="1.5" fill="{color}"/>'
        css = ".line{transform-origin:20px 0;animation:line 3s ease-in-out infinite alternate}@keyframes line{from{transform:scaleX(.25)}}"
        return card(mark + label(54, 31, name, 17) + line, 58, name, 160, css)

    return draw


def footer(data):
    text = "Thanks for stopping by. Let's build something."
    w = width(text, 19, "display")
    css = ".wave{animation:wave 9s linear infinite}@keyframes wave{to{transform:translateX(-210px)}}"
    hump = "M-10 62" + "q52.5-26 105 0t105 0" * 6 + "V110H-10Z"
    clip = f'<clipPath id="c"><rect x="1" y="1" width="{W - 2}" height="88" rx="13"/></clipPath>'
    return card(f'{clip}<g clip-path="url(#c)"><path class="wave" d="{hump}" fill="{ORANGE}" opacity=".85"/><path class="wave" style="animation-duration:14s" d="{hump}" transform="translate(0 9)" fill="{YELLOW}"/></g>' + label((W - w) / 2, 34, text, 19, INK, "display"), 90, text, css=css)


CARDS = {
    "header": header, "about": about, "stack": stack, "stats": stats, "languages": languages, "streak": streak,
    "calendar": calendar, "activity": activity, "trophies": trophies, "achievements": achievements, "results": results,
    "link-linkedin": link("LinkedIn", YELLOW), "link-github": link("GitHub", GREEN), "footer": footer,
    **{f"project-{key}": project(*rest, ACCENTS[i]) for i, (key, *rest) in enumerate(PROJECTS)},
}

if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    source = json.loads(Path(sys.argv[2]).read_text()) if len(sys.argv) > 2 else fetch(LOGIN, os.environ["GITHUB_TOKEN"])
    for name, draw in CARDS.items():
        (out / f"{name}.svg").write_text(draw(source), encoding="utf-8")
    print(f"Wrote {len(CARDS)} cards to {out}")
