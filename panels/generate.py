#!/usr/bin/env python3
"""Draw the pixel-art panels for the profile README: "About Me", "Languages and Tools" and "My Favorites".

They are monochrome retro game windows drawn from the 5x7 font below, so the look does not depend on the viewer's
fonts. They share one character grid, so letters line up vertically across the windows. Standard library only.

Usage (after editing the text below, commit the script, the SVGs and README.md together):
  python3 panels/generate.py   # writes the SVGs next to this script, and their size and alt into README.md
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

# Real case: the panels draw capitals, but the accessible label and the README's alt read the names as written.
FAVORITES = [
    ("Game", ["Dragon Quest", "Final Fantasy", "Octopath Traveler", "NieR:Automata", "Dungeon Encounters",
              "Street Fighter", "Monster Hunter", "Slay the Spire", "Cyberpunk 2077"]),
    ("Mobile Suit", ["Gundam GP02A", "Kshatriya", "Xi Gundam"]),
]

# Same width as stats/cards.svg, so the panels and the cards scale alike in the README.
WIDTH = 970
# Every length below except WIDTH is counted in dots, so changing DOT scales every panel.
DOT = 1.5
LETTER_GAP = 2  # in dots
LINE_GAP = 4  # in dots
ADVANCE = (5 + LETTER_GAP) * DOT
LINE = (7 + LINE_GAP) * DOT
# GitHub's own dark-mode text colour, so the panels match the README text around them.
WHITE, BLACK = "#e6edf3", "#000000"
BORDER = 1.5 * DOT
# From the window's outer edge to the first text cell.
INSET_X, INSET_Y = 13 * DOT, 12 * DOT
BADGE_GAP = 6  # empty cells between badges
LEAD = 8 * DOT  # room left of each column's text for the cursor
BAND_PAD_X, BAND_PAD_Y = 3 * DOT, 1.5 * DOT
# Cells that fit between the insets; the last one needs no letter gap after it.
GRID = int((WIDTH - 2 * INSET_X + LETTER_GAP * DOT) // ADVANCE)
SKILL_COLUMNS = 5
FAVORITE_COLUMNS = 3
TILE_TEXT = 2  # cells from a tile's left edge to its text, besides BAND_PAD_X
TILE_PAD_Y = 4 * DOT  # black between a tile's frame and its text, above and below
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
MORE_X = WIDTH - INSET_X - len(MORE.split("|")[0]) * DOT
MORE_GAP = 4 * DOT  # the least room between the closing message and the ▼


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


def span(s):
    return len(s) * ADVANCE - LETTER_GAP * DOT


def text(x, y, s, fill):
    """(x, y) is the top left of the first glyph."""
    assert (x - INSET_X) % ADVANCE == 0 and (y - INSET_Y) % LINE == 0, f"{s!r} at ({x:g}, {y:g}) is off the grid"
    missing = set(s.upper()) - FONT.keys() - {" "}
    assert not missing, f"no glyph for {sorted(missing)}: add it to FONT"
    uses = "".join(f'<use href="#g{ord(ch)}" transform="translate({x + i * ADVANCE:g} {y:g}) scale({DOT})"/>'
                   for i, ch in enumerate(s.upper()) if ch != " ")
    return f'<g fill="{fill}">{uses}</g>'


def frame(x, y, w, h, b):
    """A white outline whose corners step in by one border width, the way old game windows look."""
    return (rect(x + b, y, w - 2 * b, b, WHITE) + rect(x + b, y + h - b, w - 2 * b, b, WHITE)
            + rect(x, y + b, b, h - 2 * b, WHITE) + rect(x + w - b, y + b, b, h - 2 * b, WHITE))


def box(h):
    return ('<g shape-rendering="crispEdges">' + rect(BORDER, BORDER, WIDTH - 2 * BORDER, h - 2 * BORDER, BLACK)
            + frame(0, 0, WIDTH, h, BORDER) + "</g>")


def appear(t, body):
    return f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>{body}</g>'


def more(last_row_y):
    """The bouncing ▼ at the right end of the last row, in the same spot in every window."""
    return (f'<g>{pixels(MORE_X, last_row_y + DOT, MORE, DOT, WHITE)}<animateTransform attributeName="transform" '
            f'type="translate" values="0 0;0 {DOT:g}" calcMode="discrete" dur=".8s" repeatCount="indefinite"/></g>')


def band(x, y, label):
    """The band sticks out past its text, so it reads as a bar rather than a highlight."""
    return (rect(x - BAND_PAD_X, y - BAND_PAD_Y, span(label) + 2 * BAND_PAD_X, 7 * DOT + 2 * BAND_PAD_Y, WHITE)
            + text(x, y, label, BLACK))


def cursor(spots, begin=None):
    """spots are the items' top-left corners, not the ▶'s."""
    values = ";".join(f"{x - LEAD:g} {y:g}" for x, y in spots)
    start = "" if begin is None else f' begin="{begin:.2f}s"'
    return (f'<g><animateTransform attributeName="transform" type="translate" values="{values}" calcMode="discrete" '
            f'dur="{len(spots) * STEP:g}s"{start} repeatCount="indefinite"/>{pixels(0, 0, CURSOR, DOT, WHITE)}</g>')


def footer(message, y):
    """The closing message is right-aligned to the ▼, then pulled left onto the grid."""
    room = MORE_X - MORE_GAP - span(message) - INSET_X
    return [text(INSET_X + (room // ADVANCE) * ADVANCE, y, message, WHITE), more(y)]


def svg(h, label, body):
    body = "".join(body)
    chars = sorted({chr(int(c)) for c in re.findall(r'href="#g(\d+)"', body)})
    defs = "<defs>" + "".join(f'<g id="g{ord(ch)}">{pixels(0, 0, FONT[ch], 1)}</g>' for ch in chars) + "</defs>"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {h:g}" width="{WIDTH}" height="{h:g}" '
            f'role="img" aria-label="{esc(label)}">{defs}{body}</svg>\n')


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


def alt_in_readme(src, svg):
    """The README's alt follows the SVG's accessible label, so the two cannot drift apart."""
    label = re.search(r'aria-label="([^"]*)"', svg).group(1)
    text = README.read_text()
    new, n = re.subn(rf'(<img src="{re.escape(src)}"[^>]*? alt=")[^"]*"', lambda m: f'{m.group(1)}{label}"', text)
    if n != 1:
        raise SystemExit(f'README.md should have one <img src="{src}" ... alt=...>, found {n}')
    if new != text:
        README.write_text(new)


def about_times():
    """When each About Me badge appears, then its ▼."""
    first = TYPE_BEGIN + len(NAME_LINE) * TYPE_STEP + PAUSE
    return [first + k * PAUSE for k in range(len(BADGES) + 1)]


def draw_about():
    badges = [f"{label}: {value}" for label, value in BADGES]
    name_y = INSET_Y
    badge_y = name_y + 2 * LINE
    h = badge_y + 7 * DOT + INSET_Y
    n = len(NAME_LINE)
    reveal = ";".join(f"{k * ADVANCE:g}" for k in range(n + 1))
    body = [
        box(h),
        f'<defs><clipPath id="typed"><rect x="{INSET_X:g}" y="{name_y - 2 * DOT:g}" width="0" height="{11 * DOT:g}"><animate attributeName="width" '
        f'values="{reveal}" dur="{n * TYPE_STEP:.2f}s" begin="{TYPE_BEGIN:.2f}s" calcMode="discrete" fill="freeze"/></rect></clipPath></defs>',
        f'<g style="clip-path:url(#typed)">{text(INSET_X, name_y, NAME_LINE, WHITE)}</g>',
    ]
    *badge_times, more_at = about_times()
    x = INSET_X
    for badge, t in zip(badges, badge_times):
        body.append(appear(t, text(x, badge_y, badge, WHITE)))
        x += (len(badge) + BADGE_GAP) * ADVANCE
    body.append(appear(more_at, more(badge_y)))
    label = f"About me. {NAME_LINE}. " + " ".join(f"{label}: {value}." for label, value in BADGES)
    return svg(h, label, body)


def category_panel(title, noun, groups, starts, row_lines=1, tile=None, begin=None):
    """starts are the cells the columns begin on, row_lines the rows one row of items takes, and tile(x, y), if
    given, draws behind the item at (x, y). With begin, the categories appear one PAUSE apart from then, and the
    closing message, the ▼ and the ▶ one PAUSE after the last."""
    n = len(starts)
    body, spots, y = [], [], INSET_Y
    for k, (name, items) in enumerate(groups):
        group = [band(INSET_X, y, name)]
        for i, item in enumerate(items):
            spot = (INSET_X + starts[i % n] * ADVANCE, y + row_lines * (1 + i // n) * LINE)
            if tile:
                group.append(tile(*spot))
            group.append(text(*spot, item, WHITE))
            spots.append(spot)
        body.append("".join(group) if begin is None else appear(begin + k * PAUSE, "".join(group)))
        y += (2 + row_lines * math.ceil(len(items) / n)) * LINE  # the band, the items and a blank row
    h = y + 7 * DOT + INSET_Y
    message = f"{sum(len(items) for _, items in groups)} {noun} IN {len(groups)} CATEGORIES."
    label = f"{title}. " + " ".join(f"{name}: {', '.join(items)}." for name, items in groups)
    if begin is None:
        return svg(h, label, [box(h), *body, cursor(spots), *footer(message, y)])
    done = begin + len(groups) * PAUSE
    return svg(h, label, [box(h), *body, appear(done, cursor(spots, done) + "".join(footer(message, y)))])


def draw_skills():
    n = SKILL_COLUMNS
    # The cells left over are shared out equally between the columns.
    widths = [max((len(i) for _, items in CATEGORIES for i in items[c::n]), default=0) for c in range(n)]
    gap = (GRID - sum(widths)) // (n - 1)
    # Two empty cells leave room for the cursor between one column's longest item and the next column.
    assert gap >= 2, f"columns are {(2 - gap) * (n - 1)} cells too wide: shorten the longest names or use fewer columns"
    # Fills in one PAUSE after About Me's ▼. The two are separate images, so this only waits as long as About Me takes,
    # counted from this image's own load.
    return category_panel("Languages and tools", "SKILLS", CATEGORIES, [sum(widths[:c]) + c * gap for c in range(n)],
                          begin=about_times()[-1] + PAUSE)


def draw_favorites():
    n = FAVORITE_COLUMNS
    tile_h = 7 * DOT + 2 * (DOT + TILE_PAD_Y)
    row_lines = math.ceil(tile_h / LINE)
    row_gap = row_lines * LINE - tile_h
    # The tiles stick out past their text by the band's padding, as the bands do, so the first tile lines up with the
    # band and the row of tiles sits centred. Side by side they sit at least as far apart as the rows do. The width is
    # rounded to whole dots because WIDTH is not a whole number of them.
    edge = INSET_X - BAND_PAD_X
    pitch = math.ceil((WIDTH - 2 * edge + row_gap) / (n * ADVANCE))
    w = round((WIDTH - 2 * edge - (n - 1) * pitch * ADVANCE) / DOT) * DOT
    pad = BAND_PAD_X + TILE_TEXT * ADVANCE
    assert pitch * ADVANCE - w >= row_gap, "the tiles crowd each other: use fewer columns"
    assert max(span(i) for _, items in FAVORITES for i in items) + 2 * pad <= w, "a name does not fit its tile: shorten it"

    def tile(x, y):
        return f'<g shape-rendering="crispEdges">{frame(x - pad, y - DOT - TILE_PAD_Y, w, tile_h, DOT)}</g>'

    return category_panel("My favorites", "FAVORITES", FAVORITES, [c * pitch + TILE_TEXT for c in range(n)], row_lines, tile)


def main():
    here = Path(__file__).resolve().parent
    # Draw all before writing any, so a failed assert leaves the files as they were.
    drawn = {name: draw() for name, draw in [("about.svg", draw_about), ("skills.svg", draw_skills),
                                             ("favorites.svg", draw_favorites)]}
    for name, svg_text in drawn.items():
        (here / name).write_text(svg_text)
        size_in_readme(f"panels/{name}", svg_text)
        alt_in_readme(f"panels/{name}", svg_text)
        print(f"wrote {here / name}")


if __name__ == "__main__":
    main()
