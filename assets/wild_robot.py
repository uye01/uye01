"""Generate the "wild robot" profile animation (light + dark SVG).

The contribution graph becomes a field: days with contributions are tall grass.
A trainer wanders through it, runs into wild robots and battles them with AI techniques.
The trainer's route, the robots and the techniques are re-rolled on every run, so the
workflow that runs this on a schedule gives a different scene each time.

Usage:
  GITHUB_TOKEN=... python assets/wild_robot.py OUT_DIR [--login NAME] [--seed N]
  python assets/wild_robot.py OUT_DIR --demo        # made-up contribution data, for local previews
"""
import argparse, io, json, os, random, sys, urllib.request

WEEKS, PITCH, CELL = 35, 24, 20
W, H = WEEKS * PITCH, 7 * PITCH + 8
X0, Y0 = 2, 6
STEP = 0.32          # seconds per tile
BATTLE = 12.2        # seconds per battle
EPS = 0.01
MONO = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"'

THEMES = {
    "light": dict(panel="#FFFFFF", ink="#1E2128", muted="#5F6672", line="#D9DBE3", box="#F6F7FA",
                  a="#2C46C7", a2="#1F3394", b="#3FBBD8", warm="#CE6A6A", flash="#1E2128",
                  cell=["#EBEDF0", "#9BE9A8", "#40C463", "#30A14E", "#216E39"],
                  blade=["", "#40C463", "#216E39", "#1A5C2E", "#0F4A22"],
                  M="#C4CAD6", D="#7A8296", K="#1E2128", P="#3A4152", skin="#F2C9A0", hair="#3A2A20",
                  hp=["#30A14E", "#D9A520", "#CE6A6A"], ground="#DDF3E1"),
    "dark":  dict(panel="#11151D", ink="#ECEEF3", muted="#9AA3B4", line="#2F3646", box="#181D28",
                  a="#7C93FF", a2="#5A70D8", b="#52D0EC", warm="#F08A8A", flash="#FFFFFF",
                  cell=["#161B22", "#0E4429", "#006D32", "#26A641", "#39D353"],
                  blade=["", "#26A641", "#39D353", "#0E4429", "#0E4429"],
                  M="#AEB6C6", D="#6B7489", K="#4C556A", P="#8D96A8", skin="#F2C9A0", hair="#5A4636",
                  hp=["#39D353", "#E3B341", "#F08A8A"], ground="#14301F"),
}

SKILLS = ["Vision-Language Model", "Reinforcement Learning", "Diffusion Policy", "Imitation Learning",
          "Self-Supervised Learning", "Contrastive Learning", "Knowledge Distillation",
          "Sim-to-Real Transfer", "World Model", "Physics-Informed NN"]

TRAINER = """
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
..PP..PP..
..KK..KK..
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
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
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


def palette(c):
    return {"M": c["M"], "D": c["D"], "K": c["K"], "A": c["a"], "L": c["b"], "R": c["warm"], "W": "#FFFFFF",
            "C": c["a"], "c": c["a2"], "S": c["skin"], "H": c["hair"], "E": "#1E2128", "B": c["b"], "P": c["P"]}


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
    start = rnd.choice([p for p in cells if p[0] < 10])
    e1 = pick(grass, start, 7, 13, rnd)
    e2 = pick(grass, e1, 7, 13, rnd, avoid=(e1,))
    end = pick(cells, e2, 5, 9, rnd, avoid=(e1, e2))
    return start, [walk(start, e1, rnd), walk(e1, e2, rnd), walk(e2, end, rnd)]


# ---------------------------------------------------------------- scenes
def overworld(c, grid):
    o = []
    for x in range(WEEKS):
        for y in range(7):
            lv = grid[x][y]
            if lv is None:
                continue
            px, py = cell_xy(x, y)
            o.append(f'<rect x="{px}" y="{py}" width="{CELL}" height="{CELL}" rx="4" fill="{c["cell"][lv]}"/>')
            if lv:
                h = 4 + lv * 2
                o.append(f'<path class="gr g{(x * 3 + y) % 3}" d="M{px+4} {py+17}l1.5-{h-2}l1.5 {h-2}M{px+8.5} {py+17}l1.5-{h}l1.5 {h}M{px+13} {py+17}l1.5-{h-3}l1.5 {h-3}" '
                         f'fill="none" stroke="{c["blade"][lv]}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>')
    return "".join(o)


def battle(c, pal, idx, name, skills, picks, hp1, level, tb, tracks):
    """Markup for one battle; its animation tracks are appended to `tracks`."""
    te = tb + BATTLE
    reset = te + 0.45
    T = lambda prop, v: tracks.append(Track(prop, v)) or tracks[-1]
    at = lambda s: tb + s

    show = T("opacity", "0").set(tb - 0.16, "1").set(te + 0.24, "0")

    # enemy: slide in, shake when hit, sink when defeated
    ex = T("transform", "translate(60px,0)").tween(at(0), at(0.5), "translate(0,0)")
    eo = T("opacity", "0").tween(at(0), at(0.4), "1")
    for hit in (4.65, 8.65):
        for i, dx in enumerate((8, -8, 6, -6, 0)):
            ex.tween(at(hit + i * 0.1), at(hit + (i + 1) * 0.1), f"translate({dx}px,0)")
        for i, v in enumerate(("0.2", "1", "0.2", "1")):
            eo.set(at(hit + 0.05 + i * 0.1), v)
    ex.tween(at(9.8), at(10.3), "translate(0,26px)").set(reset, "translate(60px,0)")
    eo.tween(at(9.8), at(10.3), "0")

    # health bar
    hp = T("transform", "scaleX(1)").tween(at(4.8), at(5.6), f"scaleX({hp1})").tween(at(8.8), at(9.6), "scaleX(0)").set(reset, "scaleX(1)")
    hc = T("fill", c["hp"][0])
    if hp1 < 0.5:
        hc.set(at(5.3), c["hp"][1])
    hc.set(at(9.2), c["hp"][2]).set(reset, c["hp"][0])

    # player hop, projectile and impact burst
    px = T("transform", "translate(0,0)")
    pj, pjo = T("transform", "translate(0,0)"), T("opacity", "0")
    bs, bso = T("transform", "scale(.2)"), T("opacity", "0")
    for use in (4.2, 8.2):
        px.tween(at(use), at(use + 0.15), "translate(12px,0)").tween(at(use + 0.15), at(use + 0.3), "translate(0,0)")
        pjo.set(at(use + 0.15), "1").set(at(use + 0.45), "0")
        pj.set(at(use + 0.14), "translate(0,0)").tween(at(use + 0.15), at(use + 0.45), "translate(284px,-22px)")
        bso.set(at(use + 0.45), "1").tween(at(use + 0.7), at(use + 0.8), "0")
        bs.set(at(use + 0.44), "scale(.2)").tween(at(use + 0.45), at(use + 0.75), "scale(1.25)")

    # menu cursor
    cur, row, t = T("transform", "translate(0,0)"), 0, None
    for start, target in ((2.5, picks[0]), (6.6, picks[1])):
        t = start
        while row != target:
            row += 1 if target > row else -1
            cur.tween(at(t), at(t + 0.12), f"translate(0,{row * 24}px)")
            t += 0.3
    cur.set(reset, "translate(0,0)")
    sel = [T("opacity", "0") for _ in range(4)]
    sel[picks[0]].set(at(3.7), "1").set(at(6.2), "0")
    sel[picks[1]].set(at(7.7), "1").set(at(10.4), "0")

    # messages
    def window(spans):
        tr = T("opacity", "0")
        for a, b in spans:
            tr.set(at(a), "1").set(at(b), "0")
        return tr.name
    m_appear, m_what = window([(0, 2.0)]), window([(2.0, 4.0), (6.2, 8.0)])
    m_use = [window([(4.0, 6.2)]), window([(8.0, 10.4)])]
    m_join = window([(10.4, BATTLE + 0.3)])

    txt = lambda x, y, s, fill, size=12, weight=700, extra="": f'<text x="{x}" y="{y}" fill="{fill}" {MONO} font-size="{size}" font-weight="{weight}" {extra}>{s}</text>'
    o = [f'<g class="{show.name}" opacity="0">']
    o.append(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="10" fill="{c["panel"]}" stroke="{c["line"]}" stroke-width="1.5"/>')
    o.append(f'<ellipse cx="456" cy="146" rx="78" ry="11" fill="{c["ground"]}"/><ellipse cx="122" cy="158" rx="78" ry="11" fill="{c["ground"]}"/>')
    # enemy info
    o.append(f'<rect x="214" y="16" width="164" height="42" rx="8" fill="{c["box"]}" stroke="{c["line"]}"/>')
    o.append(txt(226, 33, name, c["ink"], 12) + txt(366, 33, f"Lv{level}", c["muted"], 10.5, 600, 'text-anchor="end"'))
    o.append(txt(226, 49, "HP", c["muted"], 9) + f'<rect x="244" y="42" width="122" height="7" rx="3.5" fill="{c["line"]}"/>')
    o.append(f'<g class="{hp.name}" style="transform-origin:244px 45px"><rect class="{hc.name}" x="244" y="42" width="122" height="7" rx="3.5" fill="{c["hp"][0]}"/></g>')
    # player info
    o.append(f'<rect x="214" y="112" width="164" height="42" rx="8" fill="{c["box"]}" stroke="{c["line"]}"/>')
    o.append(txt(226, 129, "HANKYEOL", c["ink"], 12) + txt(366, 129, "Lv26", c["muted"], 10.5, 600, 'text-anchor="end"'))
    o.append(txt(226, 145, "HP", c["muted"], 9) + f'<rect x="244" y="138" width="122" height="7" rx="3.5" fill="{c["hp"][0]}"/>')
    # sprites
    o.append(f'<g class="{eo.name}" opacity="0"><g class="{ex.name}" style="transform:translate(60px,0)"><g class="bob"><g transform="translate(408,46)">{sprite(ROBOTS[name], pal, 6)}</g></g></g></g>')
    o.append(f'<g class="{px.name}"><g transform="translate(87,74)">{sprite(TRAINER, pal, 7)}</g></g>')
    o.append(f'<g class="{pjo.name}" opacity="0"><circle class="{pj.name}" cx="168" cy="112" r="6" fill="{c["b"]}"/></g>')
    star = "M0 -24L5 -8L20 -14L10 0L20 14L5 8L0 24L-5 8L-20 14L-10 0L-20 -14L-5 -8Z"
    o.append(f'<g class="{bso.name}" opacity="0"><g transform="translate(456,92)"><path class="{bs.name}" d="{star}" fill="{c["warm"]}" stroke="{c["panel"]}" stroke-width="2"/></g></g>')
    # message + skill menu
    o.append(f'<rect x="536" y="10" width="292" height="50" rx="8" fill="{c["box"]}" stroke="{c["line"]}"/>')
    o.append(f'<g class="{m_appear}" opacity="0">{txt(550, 31, "A wild " + name, c["ink"])}{txt(550, 48, "appeared!", c["ink"])}</g>')
    o.append(f'<g class="{m_what}" opacity="0">{txt(550, 31, "What will", c["ink"])}{txt(550, 48, "HANKYEOL do?", c["ink"])}</g>')
    for k in (0, 1):
        o.append(f'<g class="{m_use[k]}" opacity="0">{txt(550, 31, "HANKYEOL used", c["ink"])}{txt(550, 48, skills[picks[k]] + "!", c["a"])}</g>')
    o.append(f'<g class="{m_join}" opacity="0">{txt(550, 31, name, c["ink"])}{txt(550, 48, "joined the lab!", c["a"])}</g>')
    o.append(f'<rect x="536" y="66" width="292" height="102" rx="8" fill="{c["box"]}" stroke="{c["line"]}"/>')
    for i, s in enumerate(skills):
        o.append(f'<rect class="{sel[i].name}" opacity="0" x="542" y="{70 + i * 24}" width="280" height="22" rx="5" fill="{c["a"]}" fill-opacity=".14"/>')
        o.append(txt(568, 85.5 + i * 24, s, c["ink"], 11.5, 600))
    o.append(f'<path class="{cur.name}" d="M551 76.5l8 4.5l-8 4.5z" fill="{c["a"]}"/>')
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
    move, face = T("transform", pos(start)), T("transform", "scaleX(1)")
    bubble, flash = T("opacity", "0"), T("opacity", "0")
    battles, t, cur = [], 0.7, start

    def flicker(t0):
        for i, v in enumerate(("0.9", "0", "0.9", "0")):
            flash.tween(t0 + i * 0.1, t0 + (i + 1) * 0.1, v)

    for i, leg in enumerate(legs):
        for p in leg:
            if p[0] != cur[0]:
                face.set(t + EPS, "scaleX(1)" if p[0] > cur[0] else "scaleX(-1)")
            move.tween(t, t + STEP, pos(p))
            t += STEP
            cur = p
        if i == 2:
            break
        bubble.set(t + 0.05, "1").set(t + 0.7, "0")
        t += 0.75
        flicker(t)
        tb = t + 0.4
        skills = rnd.sample(SKILLS, 4)
        picks = rnd.sample(range(4), 2)
        battles.append(battle(c, pal, i, robots[i], skills, picks, round(rnd.uniform(0.3, 0.55), 2), rnd.randint(18, 64), tb, tracks))
        flicker(tb + BATTLE)
        t = tb + BATTLE + 0.7
    total = round(t + 1.0, 2)
    fade = T("opacity", "0").tween(0, 0.5, "1").tween(total - 0.5, total, "0")

    css = "".join(tr.css(total) for tr in tracks)
    css += (".gr{transform-box:fill-box;transform-origin:50% 100%;animation:sw 2.4s ease-in-out infinite alternate}"
            ".g1{animation-delay:-.8s}.g2{animation-delay:-1.6s}"
            "@keyframes sw{from{transform:skewX(-7deg)}to{transform:skewX(7deg)}}"
            ".wk{animation:wk .32s steps(2,jump-none) infinite alternate}@keyframes wk{from{transform:translate(0,0)}to{transform:translate(0,-1.5px)}}"
            ".bob{animation:bob 1.3s ease-in-out infinite alternate}@keyframes bob{from{transform:translate(0,0)}to{transform:translate(0,-4px)}}"
            "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
         f'aria-label="A trainer walks through the contribution graph, meets wild robots and battles them with AI techniques">']
    o.append(f"<style>{css}</style>")
    o.append(f'<g class="{fade.name}">')
    o.append(overworld(c, grid))
    o.append(f'<g class="{move.name}" style="transform:{pos(start)}">'
             f'<g class="{bubble.name}" opacity="0"><rect x="3" y="-21" width="14" height="15" rx="4" fill="{c["panel"]}" stroke="{c["warm"]}" stroke-width="1.5"/>'
             f'<text x="10" y="-9.5" text-anchor="middle" fill="{c["warm"]}" {MONO} font-size="11" font-weight="700">!</text></g>'
             f'<g class="{face.name}" style="transform-origin:10px 8px"><g class="wk"><g transform="translate(0,-4)">{sprite(TRAINER, pal, 2)}</g></g></g></g>')
    o.extend(battles)
    o.append(f'<rect class="{flash.name}" opacity="0" width="{W}" height="{H}" rx="10" fill="{c["flash"]}"/>')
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
