#!/usr/bin/env python3
"""Draws the last 52 weeks of contributions as moon phases.

Usage: moons.py OUT_DIR            (needs GH_TOKEN and OWNER)
       moons.py OUT_DIR --sample   (made-up data, for previews)
Writes moons-dark.svg and moons-light.svg. Standard library only.
"""
import json, math, os, random, sys, urllib.request
from datetime import date, timedelta

QUERY = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{totalContributions weeks{firstDay contributionDays{contributionCount}}}}}}"""

THEMES = {
    "dark": dict(lit="#ffffff", dark="#17171b", edge="#3a3a42", text="#a9a9b2", strong="#f0f0f2",
                 glow=("#ff3038", "#d0267f", "#6a35ff")),
    "light": dict(lit="#0b0b0d", dark="#f1f1f4", edge="#c9c9d1", text="#55555e", strong="#111114",
                  glow=("#ff2a33", "#d81f86", "#6a35ff")),
}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-moons"})
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    if data.get("errors"):
        raise SystemExit(f"GitHub API error: {data['errors']}")
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [(w["firstDay"], sum(d["contributionCount"] for d in w["contributionDays"]))
             for w in cal["weeks"]]
    return cal["totalContributions"], weeks


def sample():
    rnd = random.Random(7)
    start = date.today() - timedelta(weeks=52)
    weeks = [((start + timedelta(weeks=i)).isoformat(),
              max(0, int(22 + 18 * math.sin(i / 5) + rnd.uniform(-16, 16)))) for i in range(53)]
    return sum(n for _, n in weeks[-52:]), weeks


def phase(cx, cy, r, f):
    """Lit part of a moon, f from 0 (new) to 1 (full), growing from the right."""
    if f <= 0:
        return ""
    if f >= .995:
        return f"M{cx - r} {cy}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0Z"
    rx = abs(1 - 2 * f) * r
    sweep = 1 if f > .5 else 0
    return (f"M{cx} {cy - r}A{r} {r} 0 0 1 {cx} {cy + r}"
            f"A{rx:.2f} {r} 0 0 {sweep} {cx} {cy - r}Z")


def glow(c, r):
    """Shared halo: red above, violet below, fading outwards from the rim."""
    size = 31
    colours = "".join(f'<stop offset="{o}" stop-color="{x}"/>' for o, x in zip((".15", ".5", ".85"), c["glow"]))
    fade = "".join(f'<stop offset="{(r - 1 + (size - r + 1) * t) / size:.3f}" stop-color="#fff" '
                   f'stop-opacity="{math.exp(-3 * t) * (1 - t):.3f}"/>' for t in (0, .15, .3, .5, .75, 1))
    return (f'<defs><linearGradient id="c" x1="0" y1="0" x2="0" y2="1">{colours}</linearGradient>'
            f'<radialGradient id="f" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="{size}">{fade}</radialGradient>'
            f'<mask id="m" maskUnits="userSpaceOnUse" x="-{size}" y="-{size}" width="{2 * size}" height="{2 * size}">'
            f'<circle r="{size}" fill="url(#f)"/></mask>'
            f'<circle id="g" r="{size}" fill="url(#c)" mask="url(#m)"/></defs>')


def draw(total, weeks, c):
    weeks = weeks[-52:]
    top = max([n for _, n in weeks] + [1])
    cols, step, r = 26, 48, 17
    out, halos, prev = [], [], None
    for i, (day, n) in enumerate(weeks):
        x = 40 + (i % cols) * step
        y = 104 + (i // cols) * 84
        month = int(day[5:7])
        if month != prev and i % cols < cols:
            out.append(f'<text x="{x - r}" y="{y - 27}" fill="{c["text"]}" font-size="17">{MONTHS[month - 1]}</text>')
        prev = month
        f = 0 if n == 0 else max(.12, math.sqrt(n / top))
        out.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c["dark"]}" stroke="{c["edge"]}"/>')
        if f:
            halos.append(f'<use href="#g" x="{x}" y="{y}" opacity="{min(1, .15 + f ** 1.5):.2f}"/>')
            out.append(f'<path d="{phase(x, y, r, f)}" fill="{c["lit"]}"/>')
    label = f"{total:,} contributions in the last year"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 224" role="img" aria-label="{label}, one moon per week" '
            f'font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">'
            f'<text x="23" y="30" fill="{c["strong"]}" font-size="23" font-weight="600">{label}</text>'
            f'<text x="1257" y="30" text-anchor="end" fill="{c["text"]}" font-size="19">One moon per week. The fuller, the busier.</text>'
            + glow(c, r) + "".join(halos) + "".join(out) + "</svg>")


def main():
    out = sys.argv[1]
    total, weeks = sample() if "--sample" in sys.argv else fetch(os.environ["OWNER"], os.environ["GH_TOKEN"])
    os.makedirs(out, exist_ok=True)
    for name, colours in THEMES.items():
        with open(os.path.join(out, f"moons-{name}.svg"), "w") as fh:
            fh.write(draw(total, weeks, colours))


if __name__ == "__main__":
    main()
