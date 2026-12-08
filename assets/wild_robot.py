"""Generate the "wild robot" profile animation (light + dark SVG).

The contribution graph becomes a field: days with contributions are tall grass.
A trainer wanders through it, runs into wild robots and battles them with AI techniques.
The trainer's route, the robots and the techniques are re-rolled on every run, so the
workflow that runs this on a schedule gives a different scene each time.

Usage:
  GITHUB_TOKEN=... python assets/wild_robot.py OUT_DIR [--login NAME] [--seed N]
  python assets/wild_robot.py OUT_DIR --demo        # made-up contribution data, for local previews
"""
import argparse, io, json, os, random, sys, time, urllib.request

sys.dont_write_bytecode = True

WEEKS, PITCH, CELL = 26, 31, 27
W, H = 840, 264
X0, Y0 = 19, 38      # top-left tile
STEP = 0.34          # seconds per tile
BATTLE = 12.4        # seconds per battle
EPS = 0.01
MONO = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"'
EX, EY = 432, 100    # centre of the enemy sprite in the battle scene

THEMES = {
    "light": dict(panel="#FFFFFF", ink="#1E2128", muted="#5F6672", line="#D9DBE3", box="#F6F7FA",
                  a="#2C46C7", a2="#1F3394", b="#3FBBD8", warm="#CE6A6A", flash="#1E2128",
                  cell=["#EEF0F3", "#9BE9A8", "#40C463", "#30A14E", "#216E39"],
                  speck=["#DCDFE5", "#7FDB90", "#2FA650", "#237F3D", "#17552B"],
                  blade=["", "#40C463", "#216E39", "#1A5C2E", "#0F4A22"],
                  M="#C4CAD6", D="#7A8296", K="#1E2128", P="#3A4152", skin="#F2C9A0", hair="#3A2A20",
                  hp=["#30A14E", "#D9A520", "#CE6A6A"],
                  sky=["#E6F0FF", "#F8FBFF"], ground="#E4F4E7", plat="#C9EBCF", rim="#A3D9AD", shadow="#1E2128",
                  tag=dict(VISION="#2A9CB8", CONTROL="#CE6A6A", GEN="#8A63D2", REPR="#2C46C7",
                           EFFIC="#B9801A", ROBOT="#30A14E", PLAN="#0F8F7E", PHYSICS="#C2569B")),
    "dark":  dict(panel="#11151D", ink="#ECEEF3", muted="#9AA3B4", line="#2F3646", box="#181D28",
                  a="#7C93FF", a2="#5A70D8", b="#52D0EC", warm="#F08A8A", flash="#FFFFFF",
                  cell=["#171C24", "#0E4429", "#006D32", "#26A641", "#39D353"],
                  speck=["#222935", "#14592F", "#0A8A40", "#1E8A36", "#2BAE44"],
                  blade=["", "#26A641", "#39D353", "#0E4429", "#0E4429"],
                  M="#AEB6C6", D="#6B7489", K="#4C556A", P="#8D96A8", skin="#F2C9A0", hair="#5A4636",
                  hp=["#39D353", "#E3B341", "#F08A8A"],
                  sky=["#172036", "#11151D"], ground="#12241A", plat="#1B3B28", rim="#2A5E3D", shadow="#000000",
                  tag=dict(VISION="#52D0EC", CONTROL="#F08A8A", GEN="#B79CFF", REPR="#7C93FF",
                           EFFIC="#E3B341", ROBOT="#39D353", PLAN="#3DD6C1", PHYSICS="#F08CCB")),
}

SKILLS = [("Vision-Language Model", "VISION"), ("Reinforcement Learning", "CONTROL"),
          ("Diffusion Policy", "GEN"), ("Imitation Learning", "CONTROL"),
          ("Self-Supervised Learning", "REPR"), ("Contrastive Learning", "REPR"),
          ("Knowledge Distillation", "EFFIC"), ("Sim-to-Real Transfer", "ROBOT"),
          ("World Model", "PLAN"), ("Physics-Informed NN", "PHYSICS")]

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


def sprite(art, pal, s):
    """Pixel art -> one <path> per colour, horizontal runs merged."""
    paths = {}
    for y, row in enumerate(art.strip().splitlines()):
        x = 0
        while x < len(row):
            ch = row[x]
            n = 1
            while x + n < len(row) and row[x + n] == ch:
                n += 1
            if ch != ".":
                paths.setdefault(ch, []).append(f"M{x*s} {y*s}h{n*s}v{s}h-{n*s}z")
            x += n
    return '<g shape-rendering="crispEdges">' + "".join(f'<path fill="{pal[ch]}" d="{"".join(d)}"/>' for ch, d in paths.items()) + "</g>"


def trainer(pal, s, back=False, animate=True):
    """Body plus two alternating leg frames (10 x 12 pixels)."""
    legs = "".join(f'<g class="{"lg" + str(i) if animate else ""}" transform="translate(0,{10*s})"{" opacity=\"0\"" if i and animate else ""}>{sprite(a, pal, s)}</g>'
                   for i, a in enumerate(LEGS[: 2 if animate else 1]))
    return sprite(T_BACK if back else T_FRONT, pal, s) + legs


def palette(c):
    return {"M": c["M"], "D": c["D"], "K": c["K"], "A": c["a"], "L": c["b"], "R": c["warm"], "W": "#FFFFFF",
            "C": c["a"], "c": c["a2"], "S": c["skin"], "H": c["hair"], "E": "#1E2128", "B": c["b"], "P": c["P"]}


def txt(x, y, s, fill, size=12, weight=700, extra=""):
    return f'<text x="{x}" y="{y}" fill="{fill}" {MONO} font-size="{size}" font-weight="{weight}" {extra}>{s}</text>'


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
    return f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="12" fill="{c["panel"]}" stroke="{c["line"]}" stroke-width="1.5"/>'


def overworld(c, grid):
    o = [frame(c)]
    o.append(f'<circle class="dot" cx="24" cy="18" r="3.5" fill="{c["hp"][0]}"/>')
    o.append(txt(34, 22, "WILD ROBOT FIELD", c["ink"], 11, 700, 'letter-spacing=".08em"'))
    o.append(txt(W - 19, 22, f"last {WEEKS} weeks &#183; tall grass = commits", c["muted"], 10.5, 500, 'text-anchor="end"'))
    for x in range(WEEKS):
        for y in range(7):
            lv = grid[x][y]
            if lv is None:
                continue
            px, py = cell_xy(x, y)
            o.append(f'<rect x="{px}" y="{py}" width="{CELL}" height="{CELL}" rx="6" fill="{c["cell"][lv]}"/>')
            k = (x * 7 + y * 3) % 4   # vary the ground texture a little from tile to tile
            o.append(f'<path d="M{px+6+k} {py+7}h2M{px+17-k} {py+12+k}h2M{px+9+k} {py+20}h2" stroke="{c["speck"][lv]}" stroke-width="2" stroke-linecap="round"/>')
            if lv:
                h = 5 + lv * 2.5
                b = py + 23
                o.append(f'<path class="gr g{(x * 3 + y) % 3}" d="M{px+4} {b}l2-{h-3}l2 {h-3}M{px+9.5} {b}l2.5-{h}l2.5 {h}M{px+16} {b}l2.5-{h-2}l2.5 {h-2}M{px+13} {b-1}l1.5-{h-5}l1.5 {h-5}" '
                         f'fill="none" stroke="{c["blade"][lv]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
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
    ex = T("transform", "translate(70px,0)").tween(at(0), at(0.5), "translate(0,0)")
    eo = T("opacity", "0").tween(at(0), at(0.4), "1")
    for hit in (4.65, 8.65):
        for i, dx in enumerate((9, -9, 6, -6, 0)):
            ex.tween(at(hit + i * 0.1), at(hit + (i + 1) * 0.1), f"translate({dx}px,0)")
        for i, v in enumerate(("0.2", "1", "0.2", "1")):
            eo.set(at(hit + 0.05 + i * 0.1), v)
    ex.set(reset, "translate(70px,0)")
    es = T("transform", "scale(1) rotate(0deg)").tween(at(10.0), at(10.45), "scale(0) rotate(200deg)").set(reset, "scale(1) rotate(0deg)")
    eo.set(at(10.45), "0")
    sp = T("opacity", "0").set(at(10.4), "1").tween(at(10.9), at(11.2), "0")
    sps = T("transform", "scale(.3)").set(at(10.39), "scale(.3)").tween(at(10.4), at(11.0), "scale(1.15)").set(reset, "scale(.3)")

    # health bar
    hp = T("transform", "scaleX(1)").tween(at(4.8), at(5.6), f"scaleX({hp1})").tween(at(8.8), at(9.6), "scaleX(0)").set(reset, "scaleX(1)")
    hc = T("fill", c["hp"][0])
    if hp1 < 0.5:
        hc.set(at(5.3), c["hp"][1])
    hc.set(at(9.2), c["hp"][2]).set(reset, c["hp"][0])

    # player hop, projectile and impact burst (one set per turn so each can take the technique's colour)
    px = T("transform", "translate(0,0)")
    fx = []
    for k, use in enumerate((4.2, 8.2)):
        px.tween(at(use), at(use + 0.15), "translate(14px,-4px)").tween(at(use + 0.15), at(use + 0.3), "translate(0,0)")
        pjo = T("opacity", "0").set(at(use + 0.15), "1").set(at(use + 0.45), "0")
        pj = T("transform", "translate(0,0)").set(at(use + 0.14), "translate(0,0)").tween(at(use + 0.15), at(use + 0.45), f"translate({EX-168}px,{EY-176}px)").set(reset, "translate(0,0)")
        bso = T("opacity", "0").set(at(use + 0.45), "1").tween(at(use + 0.7), at(use + 0.82), "0")
        bs = T("transform", "scale(.2)").set(at(use + 0.44), "scale(.2)").tween(at(use + 0.45), at(use + 0.78), "scale(1.5)").set(reset, "scale(.2)")
        fx.append((pjo, pj, bso, bs, hit_col[k]))

    # menu cursor and the chosen row
    cur, row = T("transform", "translate(0,0)"), 0
    for start, target in ((2.5, picks[0]), (6.6, picks[1])):
        t = start
        while row != target:
            row += 1 if target > row else -1
            cur.tween(at(t), at(t + 0.12), f"translate(0,{row * 34}px)")
            t += 0.3
    cur.set(reset, "translate(0,0)")
    sel = [T("opacity", "0") for _ in range(4)]
    sel[picks[0]].set(at(3.7), "1").set(at(6.2), "0")
    sel[picks[1]].set(at(7.7), "1").set(at(10.4), "0")

    # messages: each is shown for its windows and wiped in from the left
    def message(spans, line1, line2, fill2):
        vis, wipe = T("opacity", "0"), T("transform", "scaleX(1)")
        for a, b in spans:
            vis.set(at(a), "1").set(at(b), "0")
            wipe.set(at(a) - 0.02, "scaleX(1)").tween(at(a), at(a + 0.55), "scaleX(0)")
        return (f'<g class="{vis.name}" opacity="0">{txt(552, 40, line1, c["ink"], 13)}{txt(552, 60, line2, fill2, 13)}'
                f'<rect class="{wipe.name}" style="transform-origin:822px 0" x="546" y="24" width="276" height="44" fill="{c["box"]}"/></g>')

    o = [f'<g class="{show.name}" opacity="0">', frame(c)]
    # field
    o.append(f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c["sky"][0]}"/><stop offset="1" stop-color="{c["sky"][1]}"/></linearGradient>'
             f'<clipPath id="fld"><rect x="12" y="12" width="512" height="240" rx="9"/></clipPath></defs>')
    o.append(f'<g clip-path="url(#fld)"><rect x="12" y="12" width="512" height="240" fill="url(#sky)"/>'
             f'<ellipse cx="268" cy="330" rx="440" ry="175" fill="{c["ground"]}"/></g>')
    for cx, cy in ((EX, 170), (106, 240)):
        o.append(f'<ellipse cx="{cx}" cy="{cy+3}" rx="92" ry="14" fill="{c["rim"]}"/><ellipse cx="{cx}" cy="{cy}" rx="92" ry="14" fill="{c["plat"]}"/>'
                 f'<ellipse cx="{cx}" cy="{cy}" rx="46" ry="6" fill="{c["shadow"]}" opacity=".16"/>')
    # enemy info
    o.append(f'<rect x="28" y="28" width="204" height="52" rx="10" fill="{c["panel"]}" stroke="{c["line"]}" stroke-width="1.5"/>')
    o.append(txt(42, 49, name, c["ink"], 13) + txt(218, 49, f"Lv{level}", c["muted"], 11, 600, 'text-anchor="end"'))
    o.append(txt(42, 68, "HP", c["a"], 9.5) + f'<rect x="62" y="60" width="156" height="9" rx="4.5" fill="{c["line"]}"/>')
    o.append(f'<g class="{hp.name}" style="transform-origin:62px 64px"><rect class="{hc.name}" x="62" y="60" width="156" height="9" rx="4.5" fill="{c["hp"][0]}"/></g>')
    # player info
    o.append(f'<rect x="300" y="190" width="204" height="52" rx="10" fill="{c["panel"]}" stroke="{c["line"]}" stroke-width="1.5"/>')
    o.append(txt(314, 211, "HANKYEOL", c["ink"], 13) + txt(490, 211, "Lv26", c["muted"], 11, 600, 'text-anchor="end"'))
    o.append(txt(314, 230, "HP", c["a"], 9.5) + f'<rect x="334" y="222" width="156" height="9" rx="4.5" fill="{c["hp"][0]}"/>')
    # sprites
    o.append(f'<g class="{eo.name}" opacity="0"><g class="{ex.name}" style="transform:translate(70px,0)"><g class="bob">'
             f'<g class="{es.name}" style="transform-origin:{EX}px {EY}px"><g transform="translate({EX-64},{EY-64})">{sprite(ROBOTS[name], pal, 8)}</g></g></g></g></g>')
    o.append(f'<g class="{px.name}"><g transform="translate(61,132)">{trainer(pal, 9, animate=False)}</g></g>')
    star = "M0 -24L5 -8L20 -14L10 0L20 14L5 8L0 24L-5 8L-20 14L-10 0L-20 -14L-5 -8Z"
    for pjo, pj, bso, bs, col in fx:
        o.append(f'<g class="{pjo.name}" opacity="0"><g class="{pj.name}"><circle cx="168" cy="176" r="8" fill="{col}" opacity=".35"/><circle cx="168" cy="176" r="4.5" fill="{col}"/></g></g>')
        o.append(f'<g class="{bso.name}" opacity="0"><g transform="translate({EX},{EY})"><path class="{bs.name}" d="{star}" fill="{col}" stroke="{c["panel"]}" stroke-width="2" stroke-linejoin="round"/></g></g>')
    spark = "M0 -9L2.2 -2.2L9 0L2.2 2.2L0 9L-2.2 2.2L-9 0L-2.2 -2.2Z"
    o.append(f'<g class="{sp.name}" opacity="0"><g transform="translate({EX},{EY})"><g class="{sps.name}">'
             + "".join(f'<path transform="translate({dx},{dy}) scale({s})" d="{spark}" fill="{col}"/>'
                       for dx, dy, s, col in ((0, 0, 1.6, c["a"]), (-44, -26, 1, c["b"]), (40, -34, 0.8, c["warm"]), (34, 30, 1.1, c["b"]), (-36, 32, 0.7, c["a"])))
             + "</g></g></g>")
    # message box
    o.append(f'<rect x="536" y="12" width="292" height="64" rx="10" fill="{c["box"]}" stroke="{c["line"]}" stroke-width="1.5"/>')
    o.append(message([(0, 2.0)], "A wild " + name, "appeared!", c["ink"]))
    o.append(message([(2.0, 4.0), (6.2, 8.0)], "What will", "HANKYEOL do?", c["ink"]))
    for k, (a, b) in enumerate(((4.0, 6.2), (8.0, 10.4))):
        o.append(message([(a, b)], "HANKYEOL used", skills[picks[k]][0] + "!", hit_col[k]))
    o.append(message([(10.4, BATTLE + 0.3)], name, "joined the lab!", c["a"]))
    # technique menu
    o.append(f'<rect x="536" y="84" width="292" height="168" rx="10" fill="{c["box"]}" stroke="{c["line"]}" stroke-width="1.5"/>')
    o.append(txt(552, 103, "TECHNIQUES", c["muted"], 9.5, 700, 'letter-spacing=".1em"'))
    for i, (s, tag) in enumerate(skills):
        y = 110 + i * 34
        o.append(f'<rect class="{sel[i].name}" opacity="0" x="543" y="{y}" width="278" height="30" rx="7" fill="{c["a"]}" fill-opacity=".14"/>')
        o.append(txt(570, y + 19.5, s, c["ink"], 12, 600))
        o.append(f'<rect x="{814 - len(tag) * 5.6 - 12:.1f}" y="{y + 7.5}" width="{len(tag) * 5.6 + 12:.1f}" height="15" rx="7.5" fill="{c["tag"][tag]}" fill-opacity=".16"/>'
                 + txt(808, y + 18.5, tag, c["tag"][tag], 9, 700, 'text-anchor="end"'))
    o.append(f'<path class="{cur.name}" d="M553 120l9 5l-9 5z" fill="{c["a"]}"/>')
    o.append("</g>")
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

    def flicker(t0):
        for i, v in enumerate(("0.9", "0", "0.9", "0")):
            flash.tween(t0 + i * 0.1, t0 + (i + 1) * 0.1, v)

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
        flicker(t)
        tb = t + 0.4
        skills = rnd.sample(SKILLS, 4)
        picks = rnd.sample(range(4), 2)
        battles.append(battle(c, pal, robots[i], skills, picks, round(rnd.uniform(0.3, 0.55), 2), rnd.randint(18, 64), tb, tracks))
        flicker(tb + BATTLE)
        t = tb + BATTLE + 0.7
    total = round(t + 1.0, 2)
    fade = T("opacity", "0").tween(0, 0.5, "1").tween(total - 0.5, total, "0")

    css = "".join(tr.css(total) for tr in tracks)
    css += (".gr{transform-box:fill-box;transform-origin:50% 100%;animation:sw 2.4s ease-in-out infinite alternate}"
            ".g1{animation-delay:-.8s}.g2{animation-delay:-1.6s}"
            "@keyframes sw{from{transform:skewX(-7deg)}to{transform:skewX(7deg)}}"
            f".lg0{{animation:la {STEP}s steps(1) infinite}}.lg1{{animation:lb {STEP}s steps(1) infinite}}"
            "@keyframes la{0%{opacity:1}50%{opacity:0}}@keyframes lb{0%{opacity:0}50%{opacity:1}}"
            f".hopw{{animation:hw {STEP}s steps(1) infinite}}@keyframes hw{{0%{{transform:translate(0,0)}}50%{{transform:translate(0,-1.5px)}}}}"
            ".bob{animation:bob 1.3s ease-in-out infinite alternate}@keyframes bob{from{transform:translate(0,0)}to{transform:translate(0,-5px)}}"
            ".dot{animation:dot 1.2s ease-in-out infinite alternate}@keyframes dot{from{opacity:.35}to{opacity:1}}"
            "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")

    # trainer sprite is 30 x 36: centred on the 27px tile, feet on its bottom edge
    ox, oy = (CELL - 30) / 2, CELL - 36 - 1
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
         f'aria-label="A trainer walks through the contribution graph, meets wild robots and battles them with AI techniques">']
    o.append(f"<style>{css}</style>")
    o.append(f'<g class="{fade.name}">')
    o.append(overworld(c, grid))
    o.append(f'<g class="{move.name}" style="transform:{pos(start)}">'
             f'<ellipse cx="{CELL/2}" cy="{CELL-2}" rx="10" ry="3.5" fill="{c["shadow"]}" opacity=".2"/>'
             f'<g class="{bubble.name}" opacity="0"><rect x="{CELL/2-9}" y="{oy-22}" width="18" height="19" rx="5" fill="{c["panel"]}" stroke="{c["warm"]}" stroke-width="1.6"/>'
             f'<text x="{CELL/2}" y="{oy-7.5}" text-anchor="middle" fill="{c["warm"]}" {MONO} font-size="13" font-weight="700">!</text></g>'
             f'<g class="{flip.name}" style="transform-origin:{CELL/2}px 0"><g class="hopw"><g transform="translate({ox},{oy})">'
             f'<g class="{front.name}">{trainer(pal, 3)}</g><g class="{back.name}" opacity="0">{trainer(pal, 3, back=True)}</g>'
             f'</g></g></g></g>')
    o.extend(battles)
    o.append(f'<rect class="{flash.name}" opacity="0" width="{W}" height="{H}" rx="12" fill="{c["flash"]}"/>')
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
