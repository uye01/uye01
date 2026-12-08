"""Generate the "wild robot" profile animation (light + dark SVG).

The contribution graph becomes a field: days with contributions are tall grass.
A trainer wanders through it, runs into wild robots and battles them with AI techniques.
The trainer's route, the robots and the techniques are re-rolled on every run, so the
workflow that runs this on a schedule gives a different scene each time.

Everything is drawn as pixel art in the style of an old handheld RPG: bitmap font,
square tiles, boxed dialogue windows.

Usage:
  GITHUB_TOKEN=... python assets/wild_robot.py OUT_DIR [--login NAME] [--seed N]
  python assets/wild_robot.py OUT_DIR --demo        # made-up contribution data, for local previews
"""
import argparse, io, json, os, random, sys, time, urllib.request

sys.dont_write_bytecode = True

WEEKS, PITCH, TILE = 26, 31, 30
W, H = 840, 292
X0, Y0 = 17, 48      # top-left tile
STEP = 0.34          # seconds per tile
BATTLE = 16.2        # seconds per battle
EPS = 0.01
EX, EY = 684, 76     # centre of the enemy sprite in the battle scene

THEMES = {
    "light": dict(panel="#FFFFFF", ink="#1E2128", muted="#5F6672", line="#D9DBE3", win="#1E2128", win2="#C4CAD6",
                  a="#2C46C7", a2="#1F3394", b="#3FBBD8", warm="#CE6A6A", flash="#1E2128", edge="#1E2128", shade="#C9CED9",
                  cell=["#ECEEF2", "#9BE9A8", "#40C463", "#30A14E", "#216E39"],
                  blade=["#D5D9E0", "#40C463", "#216E39", "#17552B", "#0F3F1F"],
                  M="#C4CAD6", D="#7A8296", K="#1E2128", P="#3A4152", skin="#F2C9A0", hair="#3A2A20",
                  hp=["#30A14E", "#D9A520", "#CE6A6A"], path=["#EBDDB6", "#D3C08C"], wood=["#CDEBD2", "#2F9E58", "#7AD694", "#1E6E3C", "#8A5A3A"],
                  sky=["#CFE4FF", "#E3F0FF", "#F3F9FF"], ground=["#CDEBD2", "#DDF3E1"], plat="#A9DDB2", rim="#7CC48A",
                  tag=dict(VISION="#2A9CB8", CONTROL="#CE6A6A", GEN="#8A63D2", REPR="#2C46C7",
                           EFFIC="#B9801A", ROBOT="#30A14E", PLAN="#0F8F7E", PHYSICS="#C2569B")),
    "dark":  dict(panel="#11151D", ink="#ECEEF3", muted="#9AA3B4", line="#2F3646", win="#9AA3B4", win2="#3A4152",
                  a="#7C93FF", a2="#5A70D8", b="#52D0EC", warm="#F08A8A", flash="#FFFFFF", edge="#05070B", shade="#343C4D",
                  cell=["#171C24", "#0E4429", "#006D32", "#26A641", "#39D353"],
                  blade=["#242B37", "#26A641", "#39D353", "#0E4429", "#0B3A22"],
                  M="#AEB6C6", D="#6B7489", K="#4C556A", P="#8D96A8", skin="#F2C9A0", hair="#5A4636",
                  hp=["#39D353", "#E3B341", "#F08A8A"], path=["#3B3323", "#4F4530"], wood=["#122A1C", "#1F6B3A", "#3BA55D", "#113F23", "#5A3E2B"],
                  sky=["#111A30", "#172240", "#1D2B4F"], ground=["#143021", "#102619"], plat="#1F4A30", rim="#2E6B45",
                  tag=dict(VISION="#52D0EC", CONTROL="#F08A8A", GEN="#B79CFF", REPR="#7C93FF",
                           EFFIC="#E3B341", ROBOT="#39D353", PLAN="#3DD6C1", PHYSICS="#F08CCB")),
}

SKILLS = [("Vision-Language Model", "VISION"), ("Reinforcement Learning", "CONTROL"),
          ("Diffusion Policy", "GEN"), ("Imitation Learning", "CONTROL"),
          ("Self-Supervised Learning", "REPR"), ("Contrastive Learning", "REPR"),
          ("Knowledge Distillation", "EFFIC"), ("Sim-to-Real Transfer", "ROBOT"),
          ("World Model", "PLAN"), ("Physics-Informed NN", "PHYSICS")]

# what each robot does on its own turn
MOVES = {"ROVER": "Wheel Spin", "MANIPULATOR": "Pick and Place", "QUADRUPED": "Trot Tackle",
         "DRONE": "Rotor Gust", "HUMANOID": "Backflip"}

# 5 x 7 bitmap font (upper case only)
FONT = {
    "A": ".###./#...#/#...#/#####/#...#/#...#/#...#", "B": "####./#...#/#...#/####./#...#/#...#/####.",
    "C": ".###./#...#/#..../#..../#..../#...#/.###.", "D": "####./#...#/#...#/#...#/#...#/#...#/####.",
    "E": "#####/#..../#..../####./#..../#..../#####", "F": "#####/#..../#..../####./#..../#..../#....",
    "G": ".###./#...#/#..../#.###/#...#/#...#/.###.", "H": "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    "I": ".###./..#../..#../..#../..#../..#../.###.", "J": "..###/...#./...#./...#./...#./#..#./.##..",
    "K": "#...#/#..#./#.#../##.../#.#../#..#./#...#", "L": "#..../#..../#..../#..../#..../#..../#####",
    "M": "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#", "N": "#...#/##..#/#.#.#/#..##/#...#/#...#/#...#",
    "O": ".###./#...#/#...#/#...#/#...#/#...#/.###.", "P": "####./#...#/#...#/####./#..../#..../#....",
    "Q": ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#", "R": "####./#...#/#...#/####./#.#../#..#./#...#",
    "S": ".####/#..../#..../.###./....#/....#/####.", "T": "#####/..#../..#../..#../..#../..#../..#..",
    "U": "#...#/#...#/#...#/#...#/#...#/#...#/.###.", "V": "#...#/#...#/#...#/.#.#./.#.#./..#../..#..",
    "W": "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#", "X": "#...#/#...#/.#.#./..#../.#.#./#...#/#...#",
    "Y": "#...#/#...#/.#.#./..#../..#../..#../..#..", "Z": "#####/....#/...#./..#../.#.../#..../#####",
    "0": ".###./#...#/#..##/#.#.#/##..#/#...#/.###.", "1": "..#../.##../..#../..#../..#../..#../.###.",
    "2": ".###./#...#/....#/...#./..#../.#.../#####", "3": "####./....#/....#/.###./....#/....#/####.",
    "4": "...#./..##./.#.#./#..#./#####/...#./...#.", "5": "#####/#..../####./....#/....#/#...#/.###.",
    "6": ".###./#..../#..../####./#...#/#...#/.###.", "7": "#####/....#/...#./..#../.#.../.#.../.#...",
    "8": ".###./#...#/#...#/.###./#...#/#...#/.###.", "9": ".###./#...#/#...#/.####/....#/....#/.###.",
    "!": "..#../..#../..#../..#../..#../...../..#..", "?": ".###./#...#/....#/...#./..#../...../..#..",
    ".": "...../...../...../...../...../...../..#..", "-": "...../...../...../.###./...../...../.....",
    "=": "...../...../.###./...../.###./...../.....", ":": "...../..#../...../...../...../..#../.....",
    " ": "...../...../...../...../...../...../.....",
}

# trainer: head/body (front and back) + two leg frames
T_FRONT = """
..CCCCCC..
.CCCCCCCC.
.CCCWWCCC.
cccccccccc
.HSSSSSSH.
.SESSSSES.
.SSSSSSSS.
..BBBBBB..
.SBBWWBBS.
..BBBBBB..
"""
T_BACK = """
..CCCCCC..
.CCCCCCCC.
.CCCCCCCC.
.CCCCCCCC.
.HHHHHHHH.
.HHHHHHHH.
.SHHHHHHS.
..BAAAAB..
.SBAAAABS.
..BAAAAB..
"""
LEGS = ["""
..PP..PP..
..KK..KK..
""", """
.PP....PP.
.KK....KK.
"""]

# 10 x 10 tile decorations
SPECKS = """
..........
..b.......
......b...
..........
...b......
.......b..
..........
.b........
.....b....
..........
"""
GRASS = ["""
..........
...b......
..bbb..b..
.bbbbbbbb.
..........
......b...
.b...bbb..
bbb.bbbbb.
..........
..........
""", """
...b...b..
..bbb.bbb.
.bbbbbbbbb
..........
.b...b....
bbb.bbb.b.
bbbbbbbbbb
..........
..b...b...
.bbbbbbbb.
"""]
TREE = """
...GGGG...
..GGGGGG..
.GGgGGGGG.
GGgGGGGGGG
GGGGGGGGGG
GGGGGGGGdG
.GGGGGGdG.
..GGGGGG..
....TT....
....TT....
"""
CURSOR = """
#....
##...
###..
####.
###..
##...
#....
"""

ROBOTS = {
    "ROVER": """
........R.......
........D.......
........D.......
...MMMMMMMMMM...
..MMMMMMMMMMMM..
..MMLLMMMMLLMM..
..MMLLMMMMLLMM..
..MMMMMMMMMMMM..
..MMMDDDDDDMMM..
..MMMMMMMMMMMM..
...AAAAAAAAAA...
..AAAAAAAAAAAA..
.KKKK......KKKK.
KKDDKK....KKDDKK
KKDDKK....KKDDKK
.KKKK......KKKK.
""",
    "MANIPULATOR": """
..........KK.KK.
..........K...K.
..........KKKKK.
...........MMM..
..........MMMM..
.........MMMM...
........MMMM....
......AAAAM.....
.....AALLAA.....
.....AALLAA.....
......AAAA......
......MMMM......
......MMMM......
....AAAAAAAA....
...DDDDDDDDDD...
..KKKKKKKKKKKK..
""",
    "QUADRUPED": """
................
................
.MMM............
MMLMM...........
MMMMM.......R...
.MMMMMMMMMMMD...
..MMMMMMMMMMM...
..MAAAAAAAAAM...
..MMMMMMMMMMM...
..DD.DD..DD.DD..
..DD.DD..DD.DD..
..AA.AA..AA.AA..
..DD.DD..DD.DD..
..DD.DD..DD.DD..
.KKK.KK.KKK.KK..
................
""",
    "DRONE": """
................
KKKKK......KKKKK
..D..........D..
..D..........D..
..DMMMMMMMMMMD..
...MMMMMMMMMM...
...MMLLMMLLMM...
...MMLLMMLLMM...
...MMMMMMMMMM...
....AAAAAAAA....
.....MMRRMM.....
......MRRM......
....D......D....
...D........D...
..DDD......DDD..
................
""",
    "HUMANOID": """
......MMMM......
.....MMMMMM.....
.....MLMMLM.....
.....MMMMMM.....
......DDDD......
...AAAAAAAAAA...
..MMAAAAAAAAMM..
..MMAALLLLAAMM..
..MMAAAAAAAAMM..
..MM.AAAAAA.MM..
..DD.MMMMMM.DD..
.....MM..MM.....
.....MM..MM.....
.....DD..DD.....
.....MM..MM.....
....KKK..KKK....
""",
}


# ---------------------------------------------------------------- contribution data
def fetch_levels(login, token):
    q = ("query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{"
         "weeks{contributionDays{contributionLevel weekday}}}}}}")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"login": login}}).encode(),
        headers={"Authorization": "bearer " + token, "User-Agent": "profile-readme-generator"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.load(r)
            break
        except OSError as e:   # timeouts and connection errors: try again a few times
            if attempt == 3:
                raise SystemExit(f"GitHub API request failed: {e}")
            time.sleep(3 * (attempt + 1))
    if data.get("errors") or not (data.get("data") or {}).get("user"):
        raise SystemExit("GitHub API error: " + json.dumps(data.get("errors") or data)[:400])
    lv = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    grid = []
    for w in weeks[-WEEKS:]:
        col = [None] * 7
        for d in w["contributionDays"]:
            col[d["weekday"]] = lv[d["contributionLevel"]]
        grid.append(col)
    return grid


def demo_levels(rnd):
    grid = [[rnd.choice([0, 0, 0, 1, 1, 2, 3, 4]) if rnd.random() < 0.75 else 0 for _ in range(7)] for _ in range(WEEKS)]
    grid[-1][4:] = [None] * 3
    return grid


# ---------------------------------------------------------------- animation helpers
class Track:
    """One CSS property of one element over the whole loop, as a list of (seconds, value)."""
    count = 0

    def __init__(self, prop, value):
        Track.count += 1
        self.name, self.prop, self.pts = f"k{Track.count}", prop, [(0.0, value)]

    def hold(self, t):
        self.pts.append((t, self.pts[-1][1]))
        return self

    def to(self, t, value):
        self.pts.append((t, value))
        return self

    def set(self, t, value):
        return self.hold(t - EPS).to(t, value)

    def tween(self, t0, t1, value):
        return self.hold(t0).to(t1, value)

    def css(self, total):
        out, prev = [], -1.0
        for t, v in self.pts + [(total, self.pts[-1][1])]:
            p = round(min(max(t, 0.0), total) / total * 100, 4)
            if p <= prev:
                p = round(prev + 0.0001, 4)
            if p > 100:
                continue
            out.append(f"{p:g}%{{{self.prop}:{v}}}")
            prev = p
        return f"@keyframes {self.name}{{{''.join(out)}}}.{self.name}{{animation:{self.name} {total:g}s linear infinite}}"


def runs(rows, s, x0=0, y0=0, on=None):
    """Path data per character of a pixel grid, horizontal runs merged."""
    paths = {}
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            ch, n = row[x], 1
            while x + n < len(row) and row[x + n] == ch:
                n += 1
            if ch != "." and (on is None or ch == on):
                paths.setdefault(ch, []).append(f"M{x0 + x*s:g} {y0 + y*s:g}h{n*s:g}v{s:g}h-{n*s:g}z")
            x += n
    return paths


def outlined(rows, top=True):
    """Pad the grid by one cell and mark every empty cell that touches a filled one with "O"."""
    w, h = len(rows[0]), len(rows)
    g = ["." * (w + 2)] + ["." + r + "." for r in rows] + ["." * (w + 2)]
    out = []
    for y in range(h + 2):
        row = ""
        for x in range(w + 2):
            near = any(0 <= y + dy < h + 2 and 0 <= x + dx < w + 2 and g[y + dy][x + dx] != "."
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            row += "O" if g[y][x] == "." and near and (top or y > 0) else g[y][x]
        out.append(row)
    return out


def sprite(art, pal, s, outline=False, top=True):
    rows = art.strip().splitlines()
    p = runs(outlined(rows, top), s, -s, -s) if outline else runs(rows, s)
    return '<g shape-rendering="crispEdges">' + "".join(f'<path fill="{pal[ch]}" d="{"".join(d)}"/>' for ch, d in p.items()) + "</g>"


def ptext(x, y, s, fill, px=2, anchor="start", extra="", shadow=None):
    """Bitmap text; (x, y) is the top-left corner (top-right with anchor="end")."""
    s = s.upper()
    adv, fat = 6.5 * px, px / 2
    if anchor == "end":
        x -= len(s) * adv - px
    d = []
    for i, ch in enumerate(s):
        for r, row in enumerate(FONT.get(ch, FONT["?"]).split("/")):
            k = 0
            while k < 5:
                if row[k] == "#":
                    n = 1
                    while k + n < 5 and row[k + n] == "#":
                        n += 1
                    d.append(f"M{x + i * adv + k * px:g} {y + r * px:g}h{n * px + fat:g}v{px:g}h-{n * px + fat:g}z")
                    k += n
                else:
                    k += 1
    body = f'<path shape-rendering="crispEdges" fill="{fill}" d="{"".join(d)}" {extra}/>'
    return (f'<path shape-rendering="crispEdges" fill="{shadow}" transform="translate({px},{px})" d="{"".join(d)}"/>' if shadow else "") + body


def window(c, x, y, w, h):
    """Boxed window with a double border."""
    return (f'<g shape-rendering="crispEdges"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c["win"]}"/>'
            f'<rect x="{x+3}" y="{y+3}" width="{w-6}" height="{h-6}" fill="{c["panel"]}"/>'
            f'<rect x="{x+5.5}" y="{y+5.5}" width="{w-11}" height="{h-11}" fill="none" stroke="{c["win2"]}"/></g>')


def bar(c, x, y, w, inner):
    """Health bar frame; `inner` is the markup of the fill."""
    return (f'<g shape-rendering="crispEdges"><rect x="{x-2}" y="{y-2}" width="{w+4}" height="13" fill="{c["win"]}"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="9" fill="{c["line"]}"/>{inner}</g>')


def trainer(pal, s, back=False):
    """Body plus two alternating leg frames (10 x 12 pixels)."""
    legs = "".join(f'<g class="lg{i}" transform="translate(0,{10*s})"{" opacity=\"0\"" if i else ""}>{sprite(a, pal, s, True, top=False)}</g>' for i, a in enumerate(LEGS))
    return sprite(T_BACK if back else T_FRONT, pal, s, True) + legs


def palette(c):
    return {"M": c["M"], "D": c["D"], "K": c["K"], "A": c["a"], "L": c["b"], "R": c["warm"], "W": "#FFFFFF",
            "C": c["a"], "c": c["a2"], "S": c["skin"], "H": c["hair"], "E": "#1E2128", "B": c["b"], "P": c["P"], "O": c["edge"]}


def cell_xy(col, row):
    return X0 + col * PITCH, Y0 + row * PITCH


# ---------------------------------------------------------------- route
def dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def walk(a, b, rnd):
    """Unit steps from a to b, horizontal and vertical moves shuffled so the route meanders."""
    moves = [(1 if b[0] > a[0] else -1, 0)] * abs(b[0] - a[0]) + [(0, 1 if b[1] > a[1] else -1)] * abs(b[1] - a[1])
    rnd.shuffle(moves)
    out, cur = [], a
    for dx, dy in moves:
        cur = (cur[0] + dx, cur[1] + dy)
        out.append(cur)
    return out


def pick(cands, origin, lo, hi, rnd, avoid=()):
    cands = [p for p in cands if p not in avoid and p != origin]
    near = [p for p in cands if lo <= dist(p, origin) <= hi]
    if near:
        return rnd.choice(near)
    return min(cands, key=lambda p: (abs(dist(p, origin) - (lo + hi) / 2), rnd.random()))


def plan_route(grid, rnd):
    cells = [(x, y) for x in range(WEEKS - 1) for y in range(7) if grid[x][y] is not None]
    grass = [p for p in cells if grid[p[0]][p[1]] > 0] or cells
    start = rnd.choice([p for p in cells if p[0] < 8])
    e1 = pick(grass, start, 6, 11, rnd)
    e2 = pick(grass, e1, 6, 11, rnd, avoid=(e1,))
    end = pick(cells, e2, 5, 8, rnd, avoid=(e1, e2))
    return start, [walk(start, e1, rnd), walk(e1, e2, rnd), walk(e2, end, rnd)]


# ---------------------------------------------------------------- scenes
def frame(c):
    return (f'<g shape-rendering="crispEdges"><rect width="{W}" height="{H}" fill="{c["win"]}"/>'
            f'<rect x="3" y="3" width="{W-6}" height="{H-6}" fill="{c["panel"]}"/></g>')


def overworld(c, grid, route):
    """The contribution graph as a map: grass on days with commits, a dirt path where the trainer
    walks over empty days, trees all around."""
    o = [frame(c)]
    o.append(f'<defs><clipPath id="map"><rect x="3" y="3" width="{W-6}" height="{H-6}"/></clipPath></defs><g clip-path="url(#map)">')
    o.append(f'<rect shape-rendering="crispEdges" x="3" y="3" width="{W-6}" height="{H-6}" fill="{c["wood"][0]}"/>')
    tree_pal = {"G": c["wood"][1], "g": c["wood"][2], "d": c["wood"][3], "T": c["wood"][4], "O": c["edge"]}
    tree = sprite(TREE, tree_pal, 3, True)
    spots = [(x, y) for x in range(-1, WEEKS + 1) for y in (-1, 7)] + [(x, y) for x in (-1, WEEKS) for y in range(7)]
    spots += [(x, y) for x in range(WEEKS) for y in range(7) if grid[x][y] is None]
    for x, y in sorted(spots, key=lambda p: p[1]):
        px, py = cell_xy(x, y)
        o.append(f'<g transform="translate({px},{py})">{tree}</g>')
    tiles, specks, grass = {}, {}, {}
    for x in range(WEEKS):
        for y in range(7):
            lv = grid[x][y]
            if lv is None:
                continue
            px, py = cell_xy(x, y)
            kind = "path" if lv == 0 and (x, y) in route else lv
            tiles.setdefault(kind, []).append(f"M{px} {py}h{TILE}v{TILE}h-{TILE}z")
            if lv == 0:
                specks.setdefault(kind, []).extend(runs(SPECKS.strip().splitlines(), 3, px, py)["b"])
            else:
                grass.setdefault((lv, (x * 3 + y) % 3), []).extend(runs(GRASS[lv > 2].strip().splitlines(), 3, px, py)["b"])
    fill = lambda kind, i: c["path"][i] if kind == "path" else (c["cell"][kind] if i == 0 else c["blade"][kind])
    o.append('<g shape-rendering="crispEdges">')
    for kind, d in tiles.items():
        o.append(f'<path fill="{fill(kind, 0)}" d="{"".join(d)}"/>')
    for kind, d in specks.items():
        o.append(f'<path fill="{fill(kind, 1)}" d="{"".join(d)}"/>')
    for (lv, k), d in sorted(grass.items()):
        o.append(f'<path class="gr g{k}" fill="{c["blade"][lv]}" d="{"".join(d)}"/>')
    o.append("</g></g>")
    # signs over the top row of trees
    o.append(window(c, 10, 9, 250, 28))
    o.append(f'<rect class="dot" shape-rendering="crispEdges" x="20" y="19" width="8" height="8" fill="{c["hp"][0]}"/>')
    o.append(ptext(36, 16, "WILD ROBOT FIELD", c["ink"], 2))
    o.append(window(c, W - 10 - 284, 9, 284, 28))
    o.append(ptext(W - 22, 16, "TALL GRASS = COMMITS", c["muted"], 2, "end"))
    return "".join(o)


def battle(c, pal, name, skills, picks, hp1, level, tb, tracks):
    """Markup for one battle; its animation tracks are appended to `tracks`."""
    te = tb + BATTLE
    reset = te + 0.45
    T = lambda prop, v: tracks.append(Track(prop, v)) or tracks[-1]
    at = lambda s: tb + s
    hit_col = [c["tag"][skills[p][1]] for p in picks]

    show = T("opacity", "0").set(tb - 0.16, "1").set(te + 0.24, "0")

    # enemy: slide in, shake when hit, shrink away when it joins
    ex = T("transform", "translate(90px,0)").tween(at(0), at(0.5), "translate(0,0)")
    eo = T("opacity", "0").tween(at(0), at(0.3), "1")
    def shake(track, blink, hit):
        for i, dx in enumerate((9, -9, 6, -6, 0)):
            track.tween(at(hit + i * 0.1), at(hit + (i + 1) * 0.1), f"translate({dx}px,0)")
        for i, v in enumerate(("0", "1", "0", "1")):
            blink.set(at(hit + 0.05 + i * 0.1), v)

    shake(ex, eo, 4.65)
    ex.tween(at(6.5), at(6.62), "translate(-30px,14px)").tween(at(6.62), at(6.85), "translate(0,0)")   # its own attack
    shake(ex, eo, 10.45)
    ex.set(reset, "translate(90px,0)")
    es = T("transform", "scale(1)").tween(at(12.0), at(12.45), "scale(0)").set(reset, "scale(1)")
    eo.set(at(12.45), "0")
    sp = T("opacity", "0").set(at(12.4), "1").tween(at(12.9), at(13.2), "0")
    sps = T("transform", "scale(.3)").set(at(12.39), "scale(.3)").tween(at(12.4), at(13.0), "scale(1.15)").set(reset, "scale(.3)")

    # player slides in from the left, hops when attacking, flinches when hit
    px = T("transform", "translate(-150px,0)").tween(at(0), at(0.5), "translate(0,0)")
    po = T("opacity", "1")

    # health bars and experience
    hp = T("transform", "scaleX(1)").tween(at(4.8), at(5.6), f"scaleX({hp1})").tween(at(10.6), at(11.4), "scaleX(0)").set(reset, "scaleX(1)")
    hc = T("fill", c["hp"][0])
    if hp1 < 0.5:
        hc.set(at(5.3), c["hp"][1])
    hc.set(at(11.0), c["hp"][2]).set(reset, c["hp"][0])
    php = T("transform", "scaleX(1)").tween(at(7.0), at(7.6), f"scaleX({round(0.5 + hp1 / 2, 2)})").set(reset, "scaleX(1)")
    e0 = round(hp1 * 0.6, 2)
    exp = T("transform", f"scaleX({e0})").tween(at(14.5), at(15.6), f"scaleX({round(e0 + 0.45, 2)})").set(reset, f"scaleX({e0})")

    # projectile and impact burst (one set per turn so each can take the technique's colour)
    fx = []
    for k, use in enumerate((4.2, 10.0)):
        px.tween(at(use), at(use + 0.15), "translate(16px,-6px)").tween(at(use + 0.15), at(use + 0.3), "translate(0,0)")
        pjo = T("opacity", "0").set(at(use + 0.15), "1").set(at(use + 0.45), "0")
        pj = T("transform", "translate(0,0)").set(at(use + 0.14), "translate(0,0)").tween(at(use + 0.15), at(use + 0.45), f"translate({EX-190}px,{EY-124}px)").set(reset, "translate(0,0)")
        bso = T("opacity", "0").set(at(use + 0.45), "1").tween(at(use + 0.7), at(use + 0.82), "0")
        bs = T("transform", "scale(.2)").set(at(use + 0.44), "scale(.2)").tween(at(use + 0.45), at(use + 0.78), "scale(1.6)").set(reset, "scale(.2)")
        fx.append((pjo, pj, bso, bs, hit_col[k]))
        if k == 0:
            shake(px, po, 6.75)
    px.set(reset, "translate(-150px,0)")

    # menu cursor and the chosen row
    cur, row = T("transform", "translate(0,0)"), 0
    for start, target in ((2.5, picks[0]), (8.4, picks[1])):
        t = start
        while row != target:
            row += 1 if target > row else -1
            cur.set(at(t), f"translate(0,{row * 24}px)")
            t += 0.3
    cur.set(reset, "translate(0,0)")
    sel = [T("opacity", "0") for _ in range(4)]
    for (a, b), k in (((3.7, 8.0), picks[0]), ((9.5, 12.4), picks[1])):
        for i, v in enumerate(("1", "0", "1")):     # blink once, then stay lit
            sel[k].set(at(a + i * 0.12), v)
        sel[k].set(at(b), "0")
    menu = T("opacity", "0").set(at(2.0), "1")       # the menu opens after the intro line
    menu.set(reset, "0")

    # messages: each is shown for its windows and wiped in from the left
    def message(spans, line1, line2, fill2):
        vis, wipe = T("opacity", "0"), T("transform", "scaleX(1)")
        for a, b in spans:
            vis.set(at(a), "1").set(at(b), "0")
            wipe.set(at(a) - 0.02, "scaleX(1)").tween(at(a), at(a + 0.6), "scaleX(0)")
        return (f'<g class="{vis.name}" opacity="0">{ptext(28, 224, line1, c["ink"], shadow=c["shade"])}{ptext(28, 250, line2, fill2, shadow=c["shade"])}'
                f'<rect class="{wipe.name}" style="transform-origin:456px 0" x="22" y="218" width="434" height="54" fill="{c["panel"]}"/></g>')

    o = [f'<g class="{show.name}" opacity="0">', frame(c)]
    # field: flat colour bands, platforms
    o.append('<defs><clipPath id="fld"><rect x="8" y="8" width="824" height="192"/></clipPath></defs>')
    o.append('<g clip-path="url(#fld)"><g shape-rendering="crispEdges">')
    for y, h, col in ((8, 40, c["sky"][0]), (48, 36, c["sky"][1]), (84, 30, c["sky"][2]), (114, 40, c["ground"][0]), (154, 46, c["ground"][1])):
        o.append(f'<rect x="8" y="{y}" width="824" height="{h}" fill="{col}"/>')
    for cx, cy, rx in ((EX, 142, 96), (125, 196, 108)):
        o.append(f'<ellipse cx="{cx}" cy="{cy+4}" rx="{rx}" ry="14" fill="{c["rim"]}"/><ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="14" fill="{c["plat"]}"/>')
    o.append("</g>")
    # sprites
    o.append(f'<g class="{po.name}"><g class="{px.name}" style="transform:translate(-150px,0)"><g transform="translate(70,90)">{sprite(T_BACK, pal, 11, True)}</g></g></g>')
    o.append(f'<g class="{eo.name}" opacity="0"><g class="{ex.name}" style="transform:translate(90px,0)"><g class="bob">'
             f'<g class="{es.name}" style="transform-origin:{EX}px {EY}px"><g transform="translate({EX-64},{EY-64})">{sprite(ROBOTS[name], pal, 8, True)}</g></g></g></g></g>')
    star = "M0 -24L5 -8L20 -14L10 0L20 14L5 8L0 24L-5 8L-20 14L-10 0L-20 -14L-5 -8Z"
    for pjo, pj, bso, bs, col in fx:
        o.append(f'<g class="{pjo.name}" opacity="0"><g class="{pj.name}" shape-rendering="crispEdges"><rect x="181" y="115" width="18" height="18" fill="{col}" opacity=".4"/><rect x="185" y="119" width="10" height="10" fill="{col}"/></g></g>')
        o.append(f'<g class="{bso.name}" opacity="0"><g transform="translate({EX},{EY})"><path class="{bs.name}" d="{star}" fill="{col}" stroke="{c["panel"]}" stroke-width="2"/></g></g>')
    spark = "M0 -9L2.2 -2.2L9 0L2.2 2.2L0 9L-2.2 2.2L-9 0L-2.2 -2.2Z"
    o.append(f'<g class="{sp.name}" opacity="0"><g transform="translate({EX},{EY})"><g class="{sps.name}">'
             + "".join(f'<path transform="translate({dx},{dy}) scale({s})" d="{spark}" fill="{col}"/>'
                       for dx, dy, s, col in ((0, 0, 1.8, c["a"]), (-48, -28, 1.1, c["b"]), (44, -36, 0.9, c["warm"]), (38, 32, 1.2, c["b"]), (-40, 34, 0.8, c["a"])))
             + "</g></g></g>")
    o.append("</g>")
    # enemy status
    o.append(window(c, 24, 20, 268, 56))
    o.append(ptext(38, 31, name, c["ink"], shadow=c["shade"]) + ptext(278, 31, f"LV{level}", c["muted"], 2, "end"))
    o.append(ptext(38, 54, "HP", c["a"]))
    o.append(bar(c, 70, 57, 206, f'<g class="{hp.name}" style="transform-origin:70px 61px"><rect class="{hc.name}" x="70" y="57" width="206" height="9" fill="{c["hp"][0]}"/></g>'))
    # player status
    o.append(window(c, 206, 132, 264, 66))
    o.append(ptext(220, 143, "HANKYEOL", c["ink"], shadow=c["shade"]) + ptext(456, 143, "LV26", c["muted"], 2, "end"))
    o.append(ptext(220, 164, "HP", c["a"]))
    o.append(bar(c, 252, 167, 202, f'<g class="{php.name}" style="transform-origin:252px 171px"><rect x="252" y="167" width="202" height="9" fill="{c["hp"][0]}"/></g>'))
    o.append(ptext(220, 183, "EXP", c["muted"], 1))
    o.append(f'<g shape-rendering="crispEdges"><rect x="252" y="184" width="202" height="5" fill="{c["line"]}"/>'
             f'<g class="{exp.name}" style="transform-origin:252px 186px;transform:scaleX({e0})"><rect x="252" y="184" width="202" height="5" fill="{c["b"]}"/></g></g>')
    # dialogue window
    o.append(window(c, 8, 206, 824, 78))
    o.append(message([(0, 2.0)], "A wild " + name, "appeared!", c["ink"]))
    o.append(message([(2.0, 4.0), (8.0, 9.8)], "What will", "HANKYEOL do?", c["ink"]))
    for k, (a, b) in enumerate(((4.0, 6.0), (9.8, 12.4))):
        o.append(message([(a, b)], "HANKYEOL used", skills[picks[k]][0] + "!", hit_col[k]))
    o.append(message([(6.0, 8.0)], name + " used", MOVES[name] + "!", c["warm"]))
    o.append(message([(12.4, 14.2)], name, "joined the lab!", c["a"]))
    o.append(message([(14.2, BATTLE + 0.3)], "HANKYEOL gained", f"{level * 7} EXP!", c["a"]))
    o.append(f'<path class="more" shape-rendering="crispEdges" d="M438 264h12v3h-3v3h-6v-3h-3z" fill="{c["warm"]}"/>')
    # technique menu
    o.append(f'<g class="{menu.name}" opacity="0">' + window(c, 476, 170, 356, 114))
    for i, (s, tag) in enumerate(skills):
        y = 180 + i * 24
        o.append(f'<rect class="{sel[i].name}" shape-rendering="crispEdges" opacity="0" x="484" y="{y}" width="340" height="22" fill="{c["a"]}" fill-opacity=".2"/>')
        o.append(ptext(504, y + 4, s, c["ink"], shadow=c["shade"]))
    o.append(f'<g class="{cur.name}"><g transform="translate(487,184)">{sprite(CURSOR, {"#": c["a"]}, 2)}</g></g>')
    o.append("</g></g>")
    return "".join(o)


def build(c, grid, seed):
    rnd = random.Random(seed)
    Track.count = 0
    pal = palette(c)
    start, legs = plan_route(grid, rnd)
    robots = rnd.sample(list(ROBOTS), 2)
    tracks = []
    T = lambda prop, v: tracks.append(Track(prop, v)) or tracks[-1]

    pos = lambda p: "translate({}px,{}px)".format(*cell_xy(*p))
    move, flip = T("transform", pos(start)), T("transform", "scaleX(1)")
    front, back = T("opacity", "1"), T("opacity", "0")
    bubble, flash = T("opacity", "0"), T("opacity", "0")
    battles, t, cur, facing_back = [], 0.7, start, False

    bars = [T("transform", "scaleX(0)"), T("transform", "scaleX(0)")]

    def wipe(close0, close1, open0, open1):
        for b in bars:
            b.tween(close0, close1, "scaleX(1)").tween(open0, open1, "scaleX(0)")

    def face(t0, want_back):
        nonlocal facing_back
        if want_back != facing_back:
            front.set(t0, "0" if want_back else "1")
            back.set(t0, "1" if want_back else "0")
            facing_back = want_back

    for i, leg in enumerate(legs):
        for p in leg:
            if p[0] != cur[0]:
                flip.set(t + EPS, "scaleX(1)" if p[0] > cur[0] else "scaleX(-1)")
                face(t + EPS, False)
            else:
                face(t + EPS, p[1] < cur[1])
            move.tween(t, t + STEP, pos(p))
            t += STEP
            cur = p
        if i == 2:
            break
        face(t + 0.03, False)
        bubble.set(t + 0.05, "1").set(t + 0.7, "0")
        t += 0.75
        for j, v in enumerate(("1", "0", "1", "0")):
            flash.set(t + 0.02 + j * 0.07, v)
        wipe(t + 0.25, t + 0.6, t + 0.75, t + 1.05)
        tb = t + 0.83
        skills = rnd.sample(SKILLS, 4)
        picks = rnd.sample(range(4), 2)
        battles.append(battle(c, pal, robots[i], skills, picks, round(rnd.uniform(0.3, 0.55), 2), rnd.randint(18, 64), tb, tracks))
        te = tb + BATTLE
        wipe(te - 0.2, te + 0.15, te + 0.33, te + 0.63)
        t = te + 0.85
    total = round(t + 1.0, 2)
    fade = T("opacity", "0").tween(0, 0.5, "1").tween(total - 0.5, total, "0")

    css = "".join(tr.css(total) for tr in tracks)
    css += (".gr{animation:rs 1.4s steps(1) infinite}.g1{animation-delay:-.45s}.g2{animation-delay:-.9s}"
            "@keyframes rs{0%{transform:translate(0,0)}50%{transform:translate(3px,0)}}"
            f".lg0{{animation:la {STEP}s steps(1) infinite}}.lg1{{animation:lb {STEP}s steps(1) infinite}}"
            "@keyframes la{0%{opacity:1}50%{opacity:0}}@keyframes lb{0%{opacity:0}50%{opacity:1}}"
            f".hopw{{animation:hw {STEP}s steps(1) infinite}}@keyframes hw{{0%{{transform:translate(0,0)}}50%{{transform:translate(0,-3px)}}}}"
            ".bob{animation:bob 1s steps(1) infinite}@keyframes bob{0%{transform:translate(0,0)}50%{transform:translate(0,-4px)}}"
            ".dot{animation:dot 1s steps(1) infinite}@keyframes dot{0%{opacity:1}50%{opacity:.25}}"
            ".more{animation:mo .7s steps(1) infinite}@keyframes mo{0%{transform:translate(0,0)}50%{transform:translate(0,3px)}}"
            "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")

    # trainer sprite is 30 x 36: as wide as a tile, feet on its bottom edge
    oy = TILE - 36
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
         f'aria-label="A trainer walks through the contribution graph, meets wild robots and battles them with AI techniques">']
    o.append(f"<style>{css}</style>")
    o.append(f'<g class="{fade.name}">')
    o.append(overworld(c, grid, {start} | {p for leg in legs for p in leg}))
    o.append(f'<g class="{move.name}" style="transform:{pos(start)}">'
             f'<g class="{bubble.name}" opacity="0" shape-rendering="crispEdges"><rect x="6" y="{oy-25}" width="18" height="21" fill="{c["win"]}"/><rect x="8" y="{oy-23}" width="14" height="17" fill="{c["panel"]}"/>'
             f'{ptext(10, oy - 22, "!", c["warm"], 2)}</g>'
             f'<g class="{flip.name}" style="transform-origin:{TILE/2}px 0"><g class="hopw"><g transform="translate(0,{oy})">'
             f'<g class="{front.name}">{trainer(pal, 3)}</g><g class="{back.name}" opacity="0">{trainer(pal, 3, back=True)}</g>'
             f'</g></g></g></g>')
    o.extend(battles)
    for k, b in enumerate(bars):
        rows = "".join(f"M0 {i * H / 8:g}h{W}v{H / 8 + 0.5:g}h-{W}z" for i in range(8) if i % 2 == k)
        o.append(f'<path class="{b.name}" shape-rendering="crispEdges" style="transform-origin:{W * k}px 0;transform:scaleX(0)" d="{rows}" fill="{c["flash"]}"/>')
    o.append(f'<rect class="{flash.name}" opacity="0" width="{W}" height="{H}" fill="{c["flash"]}"/>')
    o.append("</g></svg>")
    return "\n".join(o), total, robots


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--login", default=os.environ.get("GH_LOGIN", "uye01"))
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    seed = a.seed if a.seed is not None else random.SystemRandom().randrange(10 ** 9)
    if a.demo:
        grid = demo_levels(random.Random(seed))
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("GITHUB_TOKEN is not set (use --demo for a local preview)")
        grid = fetch_levels(a.login, token)
    os.makedirs(a.out, exist_ok=True)
    for name, c in THEMES.items():
        svg, total, robots = build(c, grid, seed)
        with io.open(os.path.join(a.out, f"wild-robot-{name}.svg"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(svg + "\n")
    print(f"seed={seed} loop={total}s robots={robots} bytes={len(svg)}")


if __name__ == "__main__":
    main()
