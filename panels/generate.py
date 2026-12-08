#!/usr/bin/env python3
"""Draw the pixel-art panels for the profile README: "About Me" and "Languages and Tools".

Both are monochrome retro game windows drawn from the 5x7 font below, so the look does not depend on the viewer's
fonts. They share one character grid, so letters line up vertically across the two windows. Standard library only.

Usage (after editing the text below, commit the script, the SVGs and README.md together):
  python3 panels/generate.py   # writes panels/about.svg and panels/skills.svg, and their size into README.md
"""

import math
import re
from pathlib import Path

NAME_LINE = "I'm Asaoka Masakazu - @asaokamasakazu"
BADGES = [("Work", "Web engineer"), ("Style", "Remote"), ("Life", "VTuber"), ("Cat", "Rura")]

CATEGORIES = [
    ("Languages", ["PHP", "Ruby", "TypeScript", "Go"]),
    ("Frameworks", ["Laravel", "Ruby on Rails", "Vue.js", "Nuxt", "React", "Next.js", "Node.js", "Express"]),
    ("Infra", ["MySQL", "PostgreSQL", "Snowflake", "AWS", "GCP", "Docker", "Terraform"]),
    ("Tools", ["Git", "GitHub", "GitHub Actions", "CircleCI", "JetBrains", "Warp", "TablePlus"]),
    ("Design", ["Figma", "Blender", "Illustrator", "Photoshop", "InDesign"]),
]

# Same width as stats/cards.svg, so the panels and the cards scale alike in the README.
WIDTH = 970
# Every length below except WIDTH is counted in dots, so changing DOT scales both panels.
DOT = 1.5
LETTER_GAP = 2  # in dots
LINE_GAP = 4  # in dots
ADVANCE = (5 + LETTER_GAP) * DOT
LINE = (7 + LINE_GAP) * DOT
# GitHub's own dark-mode text colour, so the panels match the README text around them.
WHITE, BLACK = "#e6edf3", "#000000"
BORDER = 1.5 * DOT
# From the window's outer edge to the text. Text starts on cells INSET_X + k * ADVANCE in both windows.
INSET_X, INSET_Y = 13 * DOT, 12 * DOT
BADGE_GAP = 6  # empty cells between badges
LEAD = 8 * DOT  # room left of each column's text for the cursor
BAND_PAD_X, BAND_PAD_Y = 3 * DOT, 1.5 * DOT
STEP = 0.45  # seconds the cursor rests on each item
TYPE_BEGIN, TYPE_STEP, PAUSE = 0.4, 0.05, 0.25

FONT = {
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#", "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "C": ".###.|#...#|#....|#....|#....|#...#|.###.", "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
    "E": "#####|#....|#....|####.|#....|#....|#####", "F": "#####|#....|#....|####.|#....|#....|#....",
    "G": ".###.|#...#|#....|#.###|#...#|#...#|.####", "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
    "I": ".###.|..#..|..#..|..#..|..#..|..#..|.###.", "J": "..###|...#.|...#.|...#.|...#.|#..#.|.##..",
    "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#", "L": "#....|#....|#....|#....|#....|#....|#####",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#", "N": "#...#|#...#|##..#|#.#.#|#..##|#...#|#...#",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.", "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#", "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    "S": ".####|#....|#....|.###.|....#|....#|####.", "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.", "V": "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
    "W": "#...#|#...#|#...#|#.#.#|#.#.#|#.#.#|.#.#.", "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..", "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
    "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.", "1": "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
    "2": ".###.|#...#|....#|...#.|..#..|.#...|#####", "3": "#####|...#.|..#..|...#.|....#|#...#|.###.",
    "4": "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.", "5": "#####|#....|####.|....#|....#|#...#|.###.",
    "6": "..##.|.#...|#....|####.|#...#|#...#|.###.", "7": "#####|....#|...#.|..#..|.#...|.#...|.#...",
    "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.", "9": ".###.|#...#|#...#|.####|....#|...#.|.##..",
    ".": ".....|.....|.....|.....|.....|.##..|.##..", "-": ".....|.....|.....|.###.|.....|.....|.....",
    "&": ".##..|#..#.|#.#..|.#...|#.#.#|#..#.|.##.#", "'": "..#..|..#..|.#...|.....|.....|.....|.....",
    "@": ".###.|#...#|#.###|#.#.#|#.###|#....|.####", ":": ".....|.##..|.##..|.....|.##..|.##..|.....",
}
CURSOR = "#...|##..|###.|####|###.|##..|#..."
# The cursor turned on its side, so the two triangles are the same size.
MORE = "#######|.#####.|..###..|...#..."


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def rect(x, y, w, h, fill=None):
    paint = f' fill="{fill}"' if fill else ""
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}"{paint}/>'


def pixels(x, y, rows, u, fill=None):
    """One rect per horizontal run of '#', which keeps the file small."""
    out = []
    for r, row in enumerate(rows.split("|")):
        c = 0
        while c < len(row):
            if row[c] != "#":
                c += 1
                continue
            start = c
            while c < len(row) and row[c] == "#":
                c += 1
            out.append(rect(x + start * u, y + r * u, (c - start) * u, u, fill))
    return f'<g shape-rendering="crispEdges">{"".join(out)}</g>'


def glyphs(strings):
    chars = {ch for s in strings for ch in s.upper() if ch != " "}
    missing = chars - FONT.keys()
    assert not missing, f"no glyph for {sorted(missing)}: add it to FONT"
    return "<defs>" + "".join(f'<g id="g{ord(ch)}">{pixels(0, 0, FONT[ch], 1)}</g>' for ch in sorted(chars)) + "</defs>"


def span(s):
    return len(s) * ADVANCE - LETTER_GAP * DOT


def text(x, y, s, fill):
    """(x, y) is the top left of the first glyph."""
    uses = "".join(f'<use href="#g{ord(ch)}" transform="translate({x + i * ADVANCE:g} {y:g}) scale({DOT})"/>'
                   for i, ch in enumerate(s.upper()) if ch != " ")
    return f'<g fill="{fill}">{uses}</g>'


def box(h):
    """A full-width window whose corners step in by one border width, the way old game windows look."""
    w, b = WIDTH, BORDER
    return (
        '<g shape-rendering="crispEdges">'
        + rect(b, b, w - 2 * b, h - 2 * b, BLACK)
        + rect(b, 0, w - 2 * b, b, WHITE) + rect(b, h - b, w - 2 * b, b, WHITE)
        + rect(0, b, b, h - 2 * b, WHITE) + rect(w - b, b, b, h - 2 * b, WHITE)
        + "</g>"
    )


def appear(t, body):
    return f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>{body}</g>'


def more(last_row_y):
    """The bouncing ▼ at the right end of the last row, in the same spot in both windows."""
    return (f'<g>{pixels(WIDTH - INSET_X - 7 * DOT, last_row_y + DOT, MORE, DOT, WHITE)}<animateTransform attributeName="transform" '
            f'type="translate" values="0 0;0 {DOT:g}" calcMode="discrete" dur=".8s" repeatCount="indefinite"/></g>')


def svg(h, label, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {h:g}" width="{WIDTH}" height="{h:g}" '
            f'role="img" aria-label="{esc(label)}">{"".join(body)}</svg>\n')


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


def draw_about():
    badges = [f"{label}: {value}" for label, value in BADGES]
    name_y = INSET_Y
    badge_y = name_y + 2 * LINE
    h = badge_y + 7 * DOT + INSET_Y
    n = len(NAME_LINE)
    reveal = ";".join(f"{k * ADVANCE:g}" for k in range(n + 1))
    body = [
        glyphs([NAME_LINE, *badges]),
        box(h),
        f'<defs><clipPath id="typed"><rect x="{INSET_X:g}" y="{name_y - 2 * DOT:g}" width="0" height="{11 * DOT:g}"><animate attributeName="width" '
        f'values="{reveal}" dur="{n * TYPE_STEP:.2f}s" begin="{TYPE_BEGIN:.2f}s" calcMode="discrete" fill="freeze"/></rect></clipPath></defs>',
        f'<g style="clip-path:url(#typed)">{text(INSET_X, name_y, NAME_LINE, WHITE)}</g>',
    ]
    t, x = TYPE_BEGIN + n * TYPE_STEP + PAUSE, INSET_X
    for badge in badges:
        body.append(appear(t, text(x, badge_y, badge, WHITE)))
        t += PAUSE
        x += (len(badge) + BADGE_GAP) * ADVANCE
    body.append(appear(t, more(badge_y)))
    label = f"About me. {NAME_LINE}. " + " ".join(f"{label}: {value}." for label, value in BADGES)
    return svg(h, label, body)


def draw_skills():
    count = sum(len(items) for _, items in CATEGORIES)
    message = f"{count} SKILLS IN {len(CATEGORIES)} CATEGORIES."

    # Columns are laid out in whole cells so every glyph stays on the shared grid. The band sticks out past its
    # label, so a column whose label is its widest part needs the cell that the band reaches into.
    cells = [math.ceil(max(max(span(i) for i in items), span(cat) + BAND_PAD_X) / ADVANCE) for cat, items in CATEGORIES]
    grid = int((WIDTH - 2 * INSET_X + LETTER_GAP * DOT) // ADVANCE)
    gap = (grid - sum(cells)) // (len(cells) - 1)
    # Two empty cells leave room for the cursor between the previous column's longest item and the next column.
    assert gap >= 2, f"columns are {(2 - gap) * (len(cells) - 1)} cells too wide: shorten the longest names"

    band_y = INSET_Y
    rows = max(len(items) for _, items in CATEGORIES)
    message_y = band_y + (rows + 2) * LINE  # a blank row between the last item and the message
    h = message_y + 7 * DOT + INSET_Y

    body = [glyphs([message, *(c for c, _ in CATEGORIES), *(i for _, items in CATEGORIES for i in items)]), box(h)]
    spots, cell = [], 0
    for (cat, items), width in zip(CATEGORIES, cells):
        x = INSET_X + cell * ADVANCE
        body += [rect(x - BAND_PAD_X, band_y - BAND_PAD_Y, span(cat) + 2 * BAND_PAD_X, 7 * DOT + 2 * BAND_PAD_Y, WHITE),
                 text(x, band_y, cat, BLACK)]
        for j, item in enumerate(items):
            y = band_y + (j + 1) * LINE
            body.append(text(x, y, item, WHITE))
            spots.append(f"{x - LEAD:g} {y:g}")
        cell += width + gap
    body.append(f'<g><animateTransform attributeName="transform" type="translate" values="{";".join(spots)}" '
                f'calcMode="discrete" dur="{len(spots) * STEP:g}s" repeatCount="indefinite"/>{pixels(0, 0, CURSOR, DOT, WHITE)}</g>')

    # Right-aligned to the ▼, then pulled left onto the grid.
    room = WIDTH - INSET_X - 7 * DOT - 4 * DOT - span(message) - INSET_X
    body += [text(INSET_X + (room // ADVANCE) * ADVANCE, message_y, message, WHITE), more(message_y)]

    label = "Languages and tools. " + " ".join(f"{cat}: {', '.join(items)}." for cat, items in CATEGORIES)
    return svg(h, label, body)


def main():
    here = Path(__file__).resolve().parent
    for name, draw in [("about.svg", draw_about), ("skills.svg", draw_skills)]:
        svg_text = draw()
        (here / name).write_text(svg_text)
        size_in_readme(f"panels/{name}", svg_text)
        print(f"wrote {here / name}")


if __name__ == "__main__":
    main()
