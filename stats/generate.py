#!/usr/bin/env python3
"""Draw the "My GitHub Stats" cards for the profile README.

Reads the contribution calendar from the GitHub GraphQL API and writes one animated SVG holding four
cards (profile, milestones, monthly, visibility). Standard library only, so the workflow needs no setup.

Usage:
  GITHUB_TOKEN=... python3 stats/generate.py <login> <out_dir>
  python3 stats/generate.py <login> <out_dir> --calendar saved.json --joined 2022-06-17   # offline
"""

import argparse
import collections
import datetime as dt
import itertools
import json
import os
import re
import urllib.request
from pathlib import Path

# ---------------------------------------------------------------- data

CALENDAR = "restrictedContributionsCount contributionCalendar { weeks { contributionDays { date contributionCount } } }"


def graphql(query, token, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-stats-cards"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors"):
        raise SystemExit(f"GraphQL error: {body['errors']}")
    return body["data"]


def fetch(login, token):
    user = graphql("query($login: String!) { user(login: $login) { createdAt } }", token, login=login)["user"]
    joined = dt.date.fromisoformat(user["createdAt"][:10])
    now = dt.datetime.now(dt.timezone.utc)
    # One contributionsCollection covers at most a year, so ask for each calendar year under its own alias.
    parts = []
    for y in range(joined.year, now.year + 1):
        end = now.strftime("%Y-%m-%dT%H:%M:%SZ") if y == now.year else f"{y}-12-31T23:59:59Z"
        parts.append(f'y{y}: contributionsCollection(from: "{y}-01-01T00:00:00Z", to: "{end}") {{ {CALENDAR} }}')
    data = graphql("query($login: String!) { user(login: $login) { " + " ".join(parts) + " } }", token, login=login)
    return joined, data["user"]


def read_calendar(collections_by_year):
    days, private = {}, 0
    for y in collections_by_year.values():
        # Counts the token cannot see. With the Actions token that is every private contribution,
        # which is what the visibility card means by "private".
        private += y["restrictedContributionsCount"]
        for w in y["contributionCalendar"]["weeks"]:
            for c in w["contributionDays"]:
                days[c["date"]] = c["contributionCount"]
    return days, private


def months_to(year, month, n):
    """The n months up to and including year-month, oldest first."""
    out = []
    for _ in range(n):
        out.append((year, month))
        month -= 1
        if month == 0:
            year, month = year - 1, 12
    return out[::-1]


class Stats:
    def __init__(self, login, joined, days, private):
        self.login = login
        self.joined = joined
        self.days = days
        self.keys = sorted(k for k in days if k >= str(joined))
        self.today = dt.date.fromisoformat(self.keys[-1])
        self.total = sum(days[k] for k in self.keys)
        self.private = min(private, self.total)
        self.public = self.total - self.private
        self.active = sum(1 for k in self.keys if days[k])
        self.first_day = next((k for k in self.keys if days[k]), str(self.today))
        self.years = collections.Counter()
        self.months = collections.Counter()
        for k in self.keys:
            self.years[k[:4]] += days[k]
            self.months[k[:7]] += days[k]
        ym = (self.today.year - joined.year) * 12 + self.today.month - joined.month - (self.today.day < joined.day)
        self.tenure = f"{ym // 12}y {ym % 12}m"
        # The current month counts while it is still filling up, so early in a month its bar and the totals run low.
        span = months_to(self.today.year, self.today.month, 24)
        self.last12 = [(y, m, self.months[f"{y}-{m:02d}"]) for y, m in span[12:]]
        self.prev12_sum = sum(self.months[f"{y}-{m:02d}"] for y, m in span[:12])

    def crossings(self, targets):
        out, acc, ts = [], 0, list(targets)
        for k in self.keys:
            acc += self.days[k]
            while ts and acc >= ts[0]:
                out.append((k, ts.pop(0)))
        return out


# ---------------------------------------------------------------- drawing primitives

BG = "#0d1117"
TEXT, SUB, COMMENT, BORDER = "#e6edf3", "#8b949e", "#8b93a5", "#30363d"
BLUE, PURPLE, DIM_PURPLE, GREEN = "#58a6ff", "#bc8cff", "#6e40c9", "#3fb950"
GROUND = [(0, "#1d2229"), (0.55, "#12161c"), (1, BG)]
RING_FILL = GROUND[1][1]
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"
CSS = f".f{{font-family:{FONT}}}.m{{font-family:{MONO}}}"
WIDTH = 480
MIN_HEIGHT = 300
SIZE = 13
CHAR_W = SIZE * 0.6017  # advance of a monospace glyph at SIZE; places the typing reveal and the iceberg


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size=SIZE, fill=SUB, weight=400, anchor="start", cls="m"):
    style = f"font-size:{size}px;font-weight:{weight}" + (f";text-anchor:{anchor}" if anchor != "start" else "")
    return f'<text class="{cls}" x="{x:g}" y="{y:g}" fill="{fill}" style="{style}">{s}</text>'


def rect(x, y, w, h, fill, rx=0, extra=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx:g}" fill="{fill}"{extra}/>'


def line(x1, y1, x2, y2, stroke, width=1, extra=""):
    return f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{stroke}" style="stroke-width:{width}{extra}"/>'


def comment(x, y, s):
    return text(x, y, f"# {esc(s)}", fill=COMMENT)


def prompt(x, y):
    cursor = '<animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite"/>'
    return text(x, y, f'<tspan fill="{GREEN}">$</tspan> <tspan fill="{TEXT}">▌{cursor}</tspan>', fill=TEXT)


def stops(items):
    return "".join(f'<stop offset="{o}" style="stop-color:{c};stop-opacity:{a}"/>' for o, c, a in items)


# The light is laid out on a fixed 480x300 frame, so a taller card reads as the same card extended downwards.
FRAME = 'gradientUnits="userSpaceOnUse" gradientTransform="matrix(480 0 0 300 0 0)"'


def chrome(title, h, p):
    defs = (
        "<defs>"
        f'<linearGradient id="{p}bg" x1="0" y1="0" x2="1" y2="1" {FRAME}>{stops((o, c, 1) for o, c in GROUND)}</linearGradient>'
        f'<radialGradient id="{p}glow0" cx="1" cy="0" r="0.8" {FRAME}>{stops([(0, "#ffffff", 0.132), (1, "#ffffff", 0)])}</radialGradient>'
        f'<radialGradient id="{p}glow1" cx="0" cy="1" r="0.6" {FRAME}>{stops([(0, "#ffffff", 0.048), (1, "#ffffff", 0)])}</radialGradient>'
        f'<linearGradient id="{p}rim" x1="0" y1="0" x2="1" y2="1">{stops([(0, "#ffffff", 0.14), (0.5, "#ffffff", 0.04), (1, "#ffffff", 0.3)])}</linearGradient>'
        f'<clipPath id="{p}card"><rect x=".5" y=".5" width="{WIDTH - 1}" height="{h - 1}" rx="12"/></clipPath>'
        "</defs>"
    )
    under = [defs] + [rect(0.5, 0.5, WIDTH - 1, h - 1, f"url(#{p}{g})", 12) for g in ("bg", "glow0", "glow1")]
    bar = rect(0, 0, WIDTH, 31, "#ffffff", 0, ' opacity=".035"') + line(0, 31.5, WIDTH, 31.5, "#ffffff", 1, ";stroke-opacity:.08")
    under.append(f'<g style="clip-path:url(#{p}card)">{bar}</g>')
    under += [f'<circle cx="{20 + i * 16}" cy="16" r="5" fill="{c}"/>' for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840"))]
    under.append(text(WIDTH / 2, 20, esc(title), SIZE - 1, "#9da7b3", anchor="middle", cls="f"))
    over = f'<rect x=".5" y=".5" width="{WIDTH - 1}" height="{h - 1}" rx="12" fill="none" stroke="url(#{p}rim)" style="stroke-width:1"/>'
    return "".join(under), over


class Terminal:
    """A terminal window that types one command and then prints its output line by line."""

    def __init__(self, title, command, label, prompt_gap):
        self.title, self.command, self.label, self.prompt_gap = title, command, label, prompt_gap
        self.lines = []
        self.height = MIN_HEIGHT

    def add(self, *els, bars=()):
        self.lines.append(("".join(els), list(bars)))

    def fit(self, bottom):
        self.height = max(MIN_HEIGHT, bottom)

    def draw(self, p):
        """The card's elements. Ids start with p, so several cards can share one SVG."""
        x, cmd_y, per, t0 = 20, 56, 0.05, 0.3
        cmd_x = x + 2 * CHAR_W
        n = len(self.command)
        steps = ";".join(f"{i * CHAR_W:.2f}" for i in range(n + 1))
        body = [
            f'<defs><clipPath id="{p}type"><rect x="{cmd_x - 0.5:.2f}" y="{cmd_y - 14}" width="0" height="20">'
            f'<animate attributeName="width" values="{steps}" dur="{n * per:.2f}s" begin="{t0}s" calcMode="discrete" fill="freeze"/>'
            "</rect></clipPath></defs>",
            text(x, cmd_y, "$", fill=GREEN),
            f'<g style="clip-path:url(#{p}type)">{text(round(cmd_x, 2), cmd_y, esc(self.command), fill=TEXT)}</g>',
        ]
        start = t = t0 + n * per + 0.35
        for i, (els, bars) in enumerate(self.lines):
            t = start + i * 0.08
            grow = "".join(
                f'<rect x="{bx:g}" y="{by:g}" width="0" height="{bh:g}" rx="1" fill="{c}">'
                f'<animate attributeName="width" from="0" to="{bw:.1f}" begin="{t:.2f}s" dur="0.45s" fill="freeze"/></rect>'
                for bx, by, bw, bh, c in bars
            )
            body.append(f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>{els}{grow}</g>')
        body.append(
            f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t + 0.5:.2f}s" fill="freeze"/>'
            f"{prompt(x, self.height - self.prompt_gap)}</g>"
        )
        under, over = chrome(self.title, self.height, p)
        return f'{under}{"".join(body)}{over}'


# ---------------------------------------------------------------- cards


def fmt(n):
    return f"{n:,}"


def profile(s):
    t = Terminal("~/profile — zsh", f"./stats {s.login}",
                 "Joined date, lifetime contributions, active days and contributions per year", 20)
    for i, (k, v) in enumerate((("joined", f"{s.joined}  ({s.tenure})"), ("lifetime", f"{fmt(s.total)} contributions"),
                                ("active", f"{fmt(s.active)} days"))):
        t.add(text(20, 84 + i * 18, k, fill=BLUE), text(116, 84 + i * 18, v, fill=TEXT))
    t.add(comment(20, 150, "contributions by year"))
    top = max(s.years.values()) or 1
    y = 172
    for i, year in enumerate(sorted(s.years)):
        y = 172 + i * 18
        bw = 250 * s.years[year] / top
        t.add(text(20, y, year, fill=PURPLE), text(72 + bw + 8, y, fmt(s.years[year]), fill=TEXT),
              bars=[(72, y - 9, bw, 10, PURPLE if year == str(s.today.year) else DIM_PURPLE)])
    t.fit(y + 56)
    return t


# Fine steps while the count is small, then every 10k for as long as it keeps growing.
def milestone_targets(total):
    return [100, 500, 1000, 2500, 5000, 7500, 10000, 15000] + list(range(20000, total + 10000, 10000))


def short(v):
    return f"{v / 1000:g}k" if v >= 1000 else str(v)


def milestones(s):
    t = Terminal("~/profile — stats --milestones", "./stats --milestones --reverse",
                 "Contribution milestones printed like a git log", 16)
    rows = [(s.first_day, "(tag: first)", "first contribution", False)]
    rows += [(d, f"(tag: {short(v)})", f"{fmt(v)} contributions", False) for d, v in s.crossings(milestone_targets(s.total))]
    rows.append((str(s.today), "(HEAD -&gt; now)", f"{fmt(s.total)} so far", True))
    y0, step = 80, 18
    last = y0 + (len(rows) - 1) * step
    t.add(line(24, y0 - 4, 24, last - 4, DIM_PURPLE, 1.5))
    for i, (d, tag, desc, head) in enumerate(rows):
        y = y0 + i * step
        t.add(f'<circle cx="24" cy="{y - 4}" r="3.5" fill="{PURPLE if head else RING_FILL}" stroke="{PURPLE}" style="stroke-width:2"/>',
              text(40, y, d, fill=PURPLE), text(137, y, tag, fill=BLUE, weight=700),
              text(290, y, desc, fill=TEXT, weight=700 if head else 400))
    note_y = max(264, last + 22)
    t.add(comment(20, note_y, f"{s.tenure} since joining"))
    t.fit(note_y + 36)
    return t


def monthly(s):
    t = Terminal("~/profile — stats --monthly", "./stats --monthly --last 12",
                 "Contributions per month over the last twelve months, this month included", 16)
    vals = [v for _, _, v in s.last12]
    top = max(vals) or 1
    peak = vals.index(max(vals))
    for i, (yy, mm, v) in enumerate(s.last12):
        y = 80 + i * 15
        hot = i == peak
        bw = 300 * v / top
        t.add(text(20, y, f"{yy}-{mm:02d}", fill=TEXT if hot else PURPLE, weight=700 if hot else 400),
              text(88 + bw + 8, y, fmt(v), fill=TEXT, weight=700 if hot else 400),
              bars=[(88, y - 9, bw, 10, PURPLE if hot else DIM_PURPLE)])
    total = sum(vals)
    notes = [f"total {fmt(total)} · avg {total / 12:.0f}/mo"]
    if s.prev12_sum:
        notes.append(f"{total / s.prev12_sum - 1:+.0%} vs prev 12 mo ({fmt(s.prev12_sum)})")
    one_line = " · ".join(notes)
    # The footer only just fits on one line; once the numbers grow, the comparison wraps and the card grows.
    lines = [one_line] if 20 + len(f"# {one_line}") * CHAR_W <= WIDTH - 20 else notes
    for i, note in enumerate(lines):
        t.add(comment(20, 264 + i * 18, note))
    t.fit(264 + (len(lines) - 1) * 18 + 36)
    return t


ICEBERG = [
    "      /\\",
    "     /  \\",
    "~~~~/    \\~~~~",
    "   /      \\",
    "  /        \\",
    " |          \\",
    "  \\          |",
    "   \\        /",
    "    \\______/",
]
WATERLINE_ROW = 2


def iceberg_row(r, x0, y):
    def colour(ch):
        return BLUE if ch == "~" else PURPLE if r > WATERLINE_ROW else TEXT

    out = []
    for m in re.finditer(r"\S+", ICEBERG[r]):
        col = m.start()
        for c, grp in itertools.groupby(m.group(0), key=colour):
            seg = "".join(grp)
            out.append(text(x0 + col * CHAR_W, y, esc(seg), fill=c, weight=700))
            col += len(seg)
    return "".join(out)


def visibility(s):
    t = Terminal("~/profile — stats --visibility", "./stats --visibility",
                 "Public versus private contributions drawn as an ASCII iceberg", 20)
    pub = s.public / s.total if s.total else 0
    pri = 1 - pub if s.total else 0
    for r in range(len(ICEBERG)):
        els, bars = [iceberg_row(r, 28, 92 + r * 16)], []
        if r == 0:
            els += [text(200, 92, "public", fill=BLUE), text(290, 92, fmt(s.public), fill=TEXT, weight=700),
                    text(460, 92, f"{pub:.1%}", anchor="end")]
            bars.append((200, 100, max(3, 260 * pub), 8, DIM_PURPLE))
        if r == WATERLINE_ROW:
            els.append(line(150, 120, 460, 120, BLUE, 1, ";stroke-dasharray:3 4;opacity:.6"))
        if r == 4:
            els += [text(200, 160, "private", fill=BLUE), text(290, 160, fmt(s.private), fill=TEXT, weight=700),
                    text(460, 160, f"{pri:.1%}", anchor="end")]
            bars.append((200, 168, 260 * pri, 8, PURPLE))
        t.add(*els, bars=bars)
    t.add(comment(20, 254, "most of my work lives below the waterline" if pri > pub else "most of my work is out in the open"))
    return t


README = Path(__file__).resolve().parent.parent / "README.md"


def size_in_readme(src, svg):
    """Give the README's <img src=src> the SVG's aspect ratio, so the page keeps its space free before it loads.

    With width="100%" alone the image has no height until it arrives, and everything below it jumps (layout shift).
    GitHub strips CSS but keeps width and height, adding max-width: 100%; height: auto; max-height: <height>px.
    Both are doubled so the image still fills columns wider than the SVG, as width="100%" did.
    """
    w, h = (float(v) for v in re.search(r'<svg [^>]*?width="([\d.]+)" height="([\d.]+)"', svg).groups())
    text = README.read_text()
    new, n = re.subn(rf'(<img src="{re.escape(src)}") width="[^"]*"(?: height="[^"]*")?',
                     rf'\g<1> width="{2 * w:g}" height="{2 * h:g}"', text)
    if n != 1:
        raise SystemExit(f'README.md should have one <img src="{src}" width=...>, found {n}')
    if new != text:
        README.write_text(new)


GRID = [(profile, milestones), (monthly, visibility)]
# GitHub strips the README's CSS, so separate images get whatever gaps the text layout leaves.
# Drawing the grid as one SVG keeps the gaps even.
GAP = 10


def grid(s):
    placed, labels, y = [], [], 0
    for r, row in enumerate(GRID):
        cards = [build(s) for build in row]
        # Cards in a row share a height so the grid never steps.
        h = max(card.height for card in cards)
        for c, card in enumerate(cards):
            card.height = h
            labels.append(card.label)
            placed.append(f'<g transform="translate({c * (WIDTH + GAP)} {y})">{card.draw(f"c{r}{c}-")}</g>')
        y += h + GAP
    w, h = len(GRID[0]) * (WIDTH + GAP) - GAP, y - GAP
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        f'aria-label="{esc("; ".join(labels))}"><style>{CSS}</style>{"".join(placed)}</svg>\n'
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("login")
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--calendar", type=Path, help="saved GraphQL response to draw from instead of calling the API")
    ap.add_argument("--joined", type=dt.date.fromisoformat, help="account creation date, with --calendar")
    args = ap.parse_args()

    if args.calendar:
        if not args.joined:
            ap.error("--calendar needs --joined")
        data = json.loads(args.calendar.read_text())["data"]
        joined, by_year = args.joined, next(iter(data.values()))
        by_year = {k: v for k, v in by_year.items() if isinstance(v, dict) and "contributionCalendar" in v}
    else:
        token = os.environ.get("GITHUB_TOKEN") or ap.error("set GITHUB_TOKEN")
        joined, by_year = fetch(args.login, token)
    days, private = read_calendar(by_year)
    s = Stats(args.login, joined, days, private)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    out, cards = args.out_dir / "cards.svg", grid(s)
    out.write_text(cards)
    # Offline runs into another folder leave the README alone.
    if out.resolve() == README.parent / "stats/cards.svg":
        size_in_readme("stats/cards.svg", cards)
    print(f"{s.login}: {fmt(s.total)} contributions up to {s.today}, {fmt(s.private)} private")


if __name__ == "__main__":
    main()
