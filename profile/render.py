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
    ("What do you do?", "I'm a Software Engineer at Jigyasha Career Counselling."),
    ("What do you build on your own?", "A cricket coach that reads body pose and a DJ for your music."),
    ("Anything fun?", "A mechanical watch in 3D that tells the real time."),
    ("Still studying?", "Yes, B.Tech Computer Science, 2023 to 2027."),
]
STACK = [
    ("Languages and web", ["python", "typescript", "javascript", "dart", "php", "react", "nextdotjs", "html5", "css", "bootstrap"]),
    ("AI and backend", ["pytorch", "mediapipe", "opencv", "scikitlearn", "fastapi", "nodedotjs", "express", "sqlite", "mysql"]),
    ("Mobile, 3D and tools", ["flutter", "firebase", "threedotjs", "docker", "git", "github", "linux", "vite", "erpnext"]),
]
# Correct predictions out of 25 validation clips for each shot.
SHOTS = [
    ("Lofted shot", 19), ("Sweep", 17), ("Cover drive", 16), ("Defence", 16), ("Hook", 16),
    ("Pull shot", 16), ("Straight drive", 16), ("Flick", 15), ("Late cut", 11), ("Square cut", 10),
]
PROJECTS = [
    ("cricket", "AI Cricket Coach", ["Finds the shot type, joint angles and a", "technique score in a batting video."], "PyTorch, MediaPipe, FastAPI, React", "#5fd0c5"),
    ("automix", "AutoMix AI", ["Mixes your own music library like a DJ,", "with the beats of both songs locked."], "Python, TypeScript, Web Audio", "#7fb2f0"),
    ("watch", "Mechanical Time", ["A scroll-driven 3D film of a watch whose", "gears turn from real tooth counts."], "Next.js, Three.js, GSAP", "#f2b66d"),
    ("shopledger", "ShopLedger fix", ["Fixed wrong GST on invoices in a legacy", "billing app, with five tests. Workshop."], "Node.js, Express", "#b9a5f2"),
]
# Generated platform scaffolding (Flutter runners), not hand-written code.
SKIP_LANGUAGES = {"C++", "C", "CMake", "Swift", "Kotlin", "Objective-C"}

# --- Look ------------------------------------------------------------------

BG, PANEL, LINE = "#0b1524", "#132236", "#22374f"
INK, MUTED, TEAL, BLUE = "#f1f6fb", "#a9bdd1", "#5fd0c5", "#3f8fd6"
LEVELS = ["#16273b", "#1d4a5c", "#2a7c86", "#45ada8", "#7ee6da"]
LANG_COLORS = ["#5fd0c5", "#3f8fd6", "#f2b66d", "#b9a5f2", "#8fb8e8", "#6d86a8"]
W = 840


def width(text, size, font="text"):
    table = FONTS[font]["widths"]
    return sum(table.get(char, 0.6) for char in text) * size


def label(x, y, text, size=15, fill=INK, font="text", anchor="start", extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{escape(text)}</text>'


def card(body, height, title, w=W, css="", fonts=("display", "text")):
    faces = "".join(
        f"@font-face{{font-family:{name};src:url(data:font/woff2;base64,{FONTS[name]['data']})}}"
        f".{name}{{font-family:{name},{'monospace' if name == 'mono' else 'Arial,sans-serif'}}}"
        for name in fonts
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {height}" role="img" aria-label="{escape(title)}">'
        f"<style>{faces}{css}"
        "@media(prefers-reduced-motion:reduce){*{animation:none!important;opacity:1!important}.caret,.scan,.hide{display:none}}</style>"
        f'<rect x=".5" y=".5" width="{w - 1}" height="{height - 1}" rx="14" fill="{BG}" stroke="{LINE}"/>{body}</svg>\n'
    )


def icon(slug, x, y, size, fill=None):
    data = ICONS[slug]
    color = fill or "#" + data["hex"]
    r, g, b = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    if 0.299 * r + 0.587 * g + 0.114 * b < 75:  # too dark on navy
        color = INK
    return f'<path transform="translate({x:.1f} {y:.1f}) scale({size / 24:.3f})" fill="{color}" d="{data["path"]}"/>'


# --- Data ------------------------------------------------------------------


def fetch(login, token):
    query = """query($login:String!){user(login:$login){avatarUrl(size:360)
      contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
      repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC){totalCount nodes{isFork languages(first:20){edges{size node{name}}}}}}}"""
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
    with urllib.request.urlopen(user["avatarUrl"], timeout=30) as response:
        kind = response.headers.get_content_type()
        avatar = f"data:{kind};base64,{base64.b64encode(response.read()).decode()}"
    return {
        "total": calendar["totalContributions"],
        "weeks": [[(d["date"], d["contributionCount"]) for d in w["contributionDays"]] for w in calendar["weeks"]],
        "repos": user["repositories"]["totalCount"],
        "languages": totals,
        "avatar": avatar,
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


# --- Cards -----------------------------------------------------------------


def header(data):
    _, longest = streaks([d for w in data["weeks"] for d in w])
    x, y, s = 52, 50, 232
    parts = [f'<clipPath id="p"><rect x="{x}" y="{y}" width="{s}" height="{s}" rx="8"/></clipPath>']
    if data["avatar"]:
        parts.append(f'<image href="{data["avatar"]}" x="{x}" y="{y}" width="{s}" height="{s}" clip-path="url(#p)" preserveAspectRatio="xMidYMid slice"/>')
    else:
        parts.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" rx="8" fill="{PANEL}"/>' + label(x + s / 2, y + s / 2 + 28, "GB", 80, TEAL, "display", "middle"))
    parts.append(
        '<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5fd0c5" stop-opacity="0"/><stop offset="1" stop-color="#5fd0c5" stop-opacity=".45"/></linearGradient>'
        f'<g clip-path="url(#p)"><g class="scan"><rect x="{x}" y="{y - 60}" width="{s}" height="58" fill="url(#g)"/><rect x="{x}" y="{y - 3}" width="{s}" height="2" fill="{TEAL}"/></g></g>'
    )
    a, b, k = x - 12, y - 12, s + 24
    parts.append(
        f'<path d="M{a} {b + 34}V{b}H{a + 34}M{a + k - 34} {b}H{a + k}V{b + 34}M{a + k} {b + k - 34}V{b + k}H{a + k - 34}M{a + 34} {b + k}H{a}V{b + k - 34}" fill="none" stroke="{TEAL}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    tx = 340
    parts.append(label(tx, 76, "$ whoami", 15, TEAL, "mono"))
    parts.append(label(tx, 128, NAME, 46, INK, "display", extra='letter-spacing="-1"'))
    n, each = len(ROLES), 3.6
    css = (
        f".scan{{animation:scan 4.5s ease-in-out infinite alternate}}@keyframes scan{{to{{transform:translateY({s + 62}px)}}}}"
        f".role{{opacity:0;animation:role {n * each}s infinite}}"
        f"@keyframes role{{0%{{opacity:0;transform:translateY(8px)}}{8 / n:.1f}%,{92 / n:.1f}%{{opacity:1;transform:none}}{100 / n:.1f}%,100%{{opacity:0}}}}"
    )
    for i, role in enumerate(ROLES):
        hidden = " hide" if i else ""
        parts.append(f'<g class="role{hidden}" style="animation-delay:{i * each}s">{label(tx, 164, role, 21, TEAL)}</g>')
    for i, (kind, text) in enumerate(FACTS):
        yy = 202 + i * 25
        parts.append(label(tx, yy, kind, 14, BLUE, "mono") + label(tx + 58, yy, text, 15.5, MUTED))
    xx = tx
    for value, name in ((data["total"], "contributions"), (data["repos"], "public repos"), (longest, "day best streak")):
        value = str(value)
        parts.append(label(xx, 300, value, 26, INK, "display"))
        xx += width(value, 26, "display") + 8
        parts.append(label(xx, 300, name, 14, MUTED))
        xx += width(name, 14) + 24
    return card("".join(parts), 332, f"{NAME}, {ROLES[0]} at {FACTS[0][1]}", css=css, fonts=("display", "text", "mono"))


def about(data):
    parts, css = [], ".m{opacity:0;animation:pop .5s ease-out forwards}@keyframes pop{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}"
    y = 26
    for i, (question, answer) in enumerate(CHAT):
        w1, w2 = width(question, 16) + 34, width(answer, 16) + 34
        parts.append(f'<g class="m" style="animation-delay:{0.3 + i * 1.3:.1f}s"><rect x="26" y="{y}" width="{w1:.0f}" height="38" rx="12" fill="{PANEL}"/>{label(43, y + 24.5, question, 16, MUTED)}</g>')
        y += 48
        parts.append(f'<g class="m" style="animation-delay:{0.9 + i * 1.3:.1f}s"><rect x="{W - 26 - w2:.0f}" y="{y}" width="{w2:.0f}" height="38" rx="12" fill="{TEAL}"/>{label(W - 26 - w2 + 17, y + 24.5, answer, 16, BG)}</g>')
        y += 54
    return card("".join(parts), y + 8, "About me: " + " ".join(f"{q} {a}" for q, a in CHAT), css=css)


def stack(data):
    parts, css = [label(28, 42, "Tech stack", 22, INK, "display")], ""
    y = 66
    for row, (title, slugs) in enumerate(STACK):
        parts.append(label(28, y + 16, title, 14, MUTED))
        tiles, x = [], 0
        for slug in slugs:
            name = ICONS[slug]["title"]
            w = width(name, 15) + 56
            tiles.append(f'<rect x="{x:.1f}" y="0" width="{w:.1f}" height="42" rx="10" fill="{PANEL}"/>{icon(slug, x + 13, 11, 20)}{label(x + 42, 26.5, name, 15)}')
            x += w + 10
        group = "".join(tiles)
        css += f".r{row}{{animation:r{row} {x / 26:.0f}s linear infinite}}@keyframes r{row}{{{'from' if row % 2 else 'to'}{{transform:translateX(-{x:.1f}px)}}}}"
        parts.append(
            f'<svg x="14" y="{y + 28}" width="{W - 28}" height="42"><g class="r{row}"><g id="s{row}">{group}</g>'
            f'<use href="#s{row}" x="{x:.1f}"/><use href="#s{row}" x="{2 * x:.1f}"/></g></svg>'
        )
        y += 92
    fade = f'<linearGradient id="f"><stop offset="0" stop-color="{BG}"/><stop offset=".07" stop-color="{BG}" stop-opacity="0"/><stop offset=".93" stop-color="{BG}" stop-opacity="0"/><stop offset="1" stop-color="{BG}"/></linearGradient>'
    for i in range(len(STACK)):
        fade += f'<rect x="12" y="{66 + 92 * i + 26}" width="{W - 24}" height="46" fill="url(#f)"/>'
    names = ", ".join(ICONS[s]["title"] for _, slugs in STACK for s in slugs)
    return card("".join(parts) + fade, y + 12, "Tech stack: " + names, css=css)


def stats(data):
    days = [d for w in data["weeks"] for d in w]
    current, longest = streaks(days)
    rows = [(data["total"], "contributions in the last year"), (sum(1 for d in days if d[1]), "active days"), (longest, "longest streak in days"), (current, "current streak in days")]
    if not current:
        rows.pop()
    parts = [label(24, 40, "GitHub activity", 20, INK, "display")]
    for i, (value, name) in enumerate(rows):
        y = 84 + i * 40
        parts.append(label(88, y, str(value), 28, TEAL if i == 0 else INK, "display", "end") + label(104, y - 2, name, 15.5, MUTED))
    return card("".join(parts), 232, "GitHub activity: " + ", ".join(f"{v} {n}" for v, n in rows), 412)


def languages(data):
    ranked = sorted(data["languages"].items(), key=lambda item: -item[1])
    whole = sum(size for _, size in ranked) or 1
    shares = [(n, s / whole) for n, s in ranked[:5]]
    rest = 1 - sum(s for _, s in shares)
    if rest > 0.005:
        shares.append(("Other", rest))
    parts = [label(24, 40, "Most-used languages", 20, INK, "display")]
    r, start = 56, 0.0
    circle = 2 * math.pi * r
    css = f".arc{{animation:draw 1.4s ease-out backwards}}@keyframes draw{{from{{stroke-dasharray:0 {circle:.1f}}}}}"
    for i, (name, share) in enumerate(shares):
        length = max(share * circle - 3, 1)
        parts.append(f'<circle class="arc" cx="96" cy="138" r="{r}" fill="none" stroke="{LANG_COLORS[i]}" stroke-width="22" stroke-dasharray="{length:.1f} {circle - length:.1f}" transform="rotate({start * 360 - 90:.1f} 96 138)"/>')
        start += share
        y = 82 + i * 25
        parts.append(f'<rect x="200" y="{y - 11}" width="12" height="12" rx="3" fill="{LANG_COLORS[i]}"/>' + label(222, y, name, 15) + label(386, y, f"{share * 100:.0f}%", 15, MUTED, anchor="end"))
    return card("".join(parts), 232, "Most-used languages: " + ", ".join(f"{n} {s * 100:.0f}%" for n, s in shares), 412, css)


def calendar(data):
    weeks = data["weeks"][-53:]
    peak = max((c for w in weeks for _, c in w), default=1) or 1
    step, x0, y0 = 14.6, 38, 92
    parts = [label(28, 42, "Contribution calendar", 20, INK, "display")]
    css = ".c{animation:hit 7s ease-out infinite}@keyframes hit{0%,7%{fill:#fff}22%{fill:var(--c)}}"
    month = None
    for i, week in enumerate(weeks):
        first = dt.date.fromisoformat(week[0][0])
        if first.month != month:
            if first.day <= 7 and i < 51:
                parts.append(label(x0 + i * step, y0 - 12, first.strftime("%b"), 13, MUTED))
            month = first.month
        for date, count in week:
            row = (dt.date.fromisoformat(date).weekday() + 1) % 7
            level = 0 if not count else min(4, 1 + int(3 * count / peak + 0.5))
            live = f' class="c" style="--c:{LEVELS[level]};animation-delay:{i * 0.06:.2f}s"' if count else ""
            parts.append(f'<rect x="{x0 + i * step:.1f}" y="{y0 + row * step:.1f}" width="11.6" height="11.6" rx="3" fill="{LEVELS[level]}"{live}/>')
    return card("".join(parts), 216, f"Contribution calendar: {data['total']} contributions in the last year", css=css)


def model(data):
    total = sum(n for _, n in SHOTS)
    accuracy = f"{100 * total / (25 * len(SHOTS)):.1f}%"
    parts = [
        label(28, 42, "Cricket model", 20, INK, "display"),
        label(28, 118, accuracy, 50, TEAL, "display", extra='letter-spacing="-1"'),
        label(28, 148, "validation accuracy", 15.5, MUTED),
        label(28, 170, "across 10 batting shots.", 15.5, MUTED),
        label(28, 192, "Guessing would give 10%.", 15.5, MUTED),
        label(28, 246, "Pose landmarks from", 15, MUTED), label(28, 267, "MediaPipe, classified by", 15, MUTED), label(28, 288, "a PyTorch BiLSTM.", 15, MUTED),
    ]
    css = ".b{animation:grow 1.2s ease-out backwards}@keyframes grow{from{transform:scaleX(0)}}"
    for i, (name, right) in enumerate(SHOTS):
        y = 40 + i * 26
        parts.append(label(392, y + 12, name, 15, INK, anchor="end"))
        parts.append(f'<rect x="408" y="{y}" width="330" height="15" rx="4" fill="{PANEL}"/><rect class="b" style="transform-origin:408px 0;animation-delay:{i * 0.08:.2f}s" x="408" y="{y}" width="{330 * right / 25:.0f}" height="15" rx="4" fill="{TEAL if right > 12 else BLUE}"/>')
        parts.append(label(W - 28, y + 12, f"{right} of 25", 14, MUTED, anchor="end"))
    return card("".join(parts), 318, f"AI Cricket Coach: {accuracy} validation accuracy across 10 shots", css=css)


def project(title, lines, tools, color):
    def draw(data):
        parts = [
            f'<rect x="1" y="1" width="410" height="176" rx="13" fill="{color}"/>',
            label(24, 46, title, 23, BG, "display"),
            f'<path d="M366 46 380 32M369 32H380V43" fill="none" stroke="{BG}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" class="go"/>',
        ]
        parts += [label(24, 80 + i * 23, line, 16.5, BG) for i, line in enumerate(lines)]
        parts.append(label(24, 150, tools, 14.5, BG, extra='opacity=".8"'))
        css = ".go{animation:go 2.4s ease-in-out infinite}@keyframes go{50%{transform:translate(4px,-4px)}}"
        return card("".join(parts), 178, f"{title}: {' '.join(lines)} {tools}", 412, css)

    return draw


def link(name):
    def draw(data):
        mark = icon("github", 20, 15, 22, INK) if name == "GitHub" else f'<rect x="20" y="15" width="22" height="22" rx="4" fill="{BLUE}"/>' + label(31, 31.5, "in", 15, "#fff", "display", "middle")
        return card(mark + label(54, 32, name, 17), 52, name, 160)

    return draw


CARDS = {
    "header": header, "about": about, "stack": stack, "stats": stats, "languages": languages,
    "calendar": calendar, "model": model, "link-linkedin": link("LinkedIn"), "link-github": link("GitHub"),
    **{f"project-{key}": project(*rest) for key, *rest in PROJECTS},
}

if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    source = json.loads(Path(sys.argv[2]).read_text()) if len(sys.argv) > 2 else fetch(LOGIN, os.environ["GITHUB_TOKEN"])
    for name, draw in CARDS.items():
        (out / f"{name}.svg").write_text(draw(source), encoding="utf-8")
    print(f"Wrote {len(CARDS)} cards to {out}")
