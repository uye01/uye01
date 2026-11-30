"""Generate the profile README decorations (light + dark variants).
banner: noise particles are denoised into a neural network, signals pass through, it dissolves again.
wave:   drifting sine field used as a footer divider.
fit:    a curve is fitted through noisy measurements while outliers are down-weighted (naPINN).
robot:  a small rover drives in, notices a block and pushes it away.
go:     a few moves on a Go board ending in a capture.
"""
import math, random, sys, io, os

OUT = sys.argv[1]
THEMES = {
    "light": dict(a="#2C46C7", b="#3FBBD8", faint="#969CA8", line="#D9DBE3", edge="#2C46C7",
                  warm="#CE6A6A", body="#FFFFFF", black="#17191F", black_bd="none", white_bd="#8A8F99"),
    "dark":  dict(a="#7C93FF", b="#52D0EC", faint="#6A7385", line="#2F3646", edge="#7C93FF",
                  warm="#F08A8A", body="#161A24", black="#262A34", black_bd="#8A8F99", white_bd="none"),
}
W, H, CYC = 840, 190, 14

def lerp_hex(c1, c2, t):
    p = lambda c: [int(c[i:i+2], 16) for i in (1, 3, 5)]
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * t) for x, y in zip(p(c1), p(c2)))

def banner(c):
    rnd = random.Random(7)
    sizes = [3, 5, 6, 5, 3]
    xs = [220 + i * 100 for i in range(5)]
    cy, gap = 84, 23
    layers = [[(xs[i], cy + (j - (n - 1) / 2) * gap) for j in range(n)] for i, n in enumerate(sizes)]
    o = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Noise particles denoise into a neural network">')
    css = f'''
.n{{animation:dn {CYC}s cubic-bezier(.5,0,.2,1) infinite}}
.e{{animation:ed {CYC}s ease infinite}}
.z{{opacity:0;animation:nz {CYC}s ease infinite}}
.j{{animation:jt 3.2s ease-in-out infinite alternate}}
.t{{animation:tk {CYC}s cubic-bezier(.5,0,.2,1) infinite}}
.p{{opacity:0}}
@keyframes dn{{0%,7%{{transform:translate(var(--x),var(--y));opacity:.5}}44%,84%{{transform:translate(0,0);opacity:1}}100%{{transform:translate(var(--x),var(--y));opacity:.5}}}}
@keyframes ed{{0%,40%{{opacity:0}}50%,82%{{opacity:1}}88%,100%{{opacity:0}}}}
@keyframes nz{{0%,7%{{opacity:var(--o)}}40%,86%{{opacity:0}}100%{{opacity:var(--o)}}}}
@keyframes jt{{from{{transform:translate(-3px,2px)}}to{{transform:translate(3px,-2px)}}}}
@keyframes tk{{0%,7%{{transform:translate(0,0)}}44%,84%{{transform:translate(400px,0)}}100%{{transform:translate(0,0)}}}}
'''
    # one pulse keyframe per layer gap, so the signal sweeps left to right
    for g in range(4):
        s = 50 + g * 7.5
        css += f'@keyframes p{g}{{0%,{s}%{{opacity:0;transform:translate(0,0)}}{s+1}%{{opacity:1}}{s+7}%{{opacity:1;transform:translate(var(--x),var(--y))}}{s+8}%,100%{{opacity:0;transform:translate(var(--x),var(--y))}}}}\n'
        css += f'.p{g}{{animation:p{g} {CYC}s linear infinite}}\n'
    css += '@media (prefers-reduced-motion:reduce){.n,.e,.z,.j,.t,.p{animation:none!important}}\n'
    o.append(f'<style>{css}</style>')

    # edges
    o.append(f'<g class="e" stroke="{c["edge"]}" stroke-opacity=".22" stroke-width=".8">')
    for l in range(4):
        for (x1, y1) in layers[l]:
            for (x2, y2) in layers[l + 1]:
                o.append(f'<path d="M{x1} {y1:g}L{x2} {y2:g}"/>')
    o.append('</g>')
    # background noise that is denoised away
    o.append('<g class="j">')
    for _ in range(70):
        x, y = rnd.uniform(12, W - 12), rnd.uniform(10, 158)
        r = rnd.uniform(1.1, 2.4)
        col = rnd.choice([c["faint"], c["faint"], c["a"], c["b"]])
        o.append(f'<circle class="z" cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="{col}" style="--o:{rnd.uniform(.3,.75):.2f}"/>')
    o.append('</g>')
    # pulses
    for g in range(4):
        pairs = [(a, b) for a in layers[g] for b in layers[g + 1]]
        for (x1, y1), (x2, y2) in rnd.sample(pairs, 4):
            o.append(f'<circle class="p p{g}" cx="{x1}" cy="{y1:g}" r="2.2" fill="{c["b"]}" style="--x:{x2-x1}px;--y:{y2-y1:g}px"/>')
    # nodes
    for i, layer in enumerate(layers):
        col = lerp_hex(c["a"], c["b"], i / 4)
        for (x, y) in layer:
            sx, sy = rnd.uniform(20, W - 20), rnd.uniform(14, 154)
            o.append(f'<circle class="n" cx="{x}" cy="{y:g}" r="5" fill="{col}" style="--x:{sx-x:.0f}px;--y:{sy-y:.0f}px"/>')
    # reverse-process timeline
    f = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11"'
    o.append(f'<path d="M220 172H620" stroke="{c["line"]}" stroke-width="1.5" stroke-linecap="round"/>')
    o.append(f'<text x="208" y="176" text-anchor="end" fill="{c["faint"]}" {f}>x_T ~ N(0, I)</text>')
    o.append(f'<text x="632" y="176" fill="{c["faint"]}" {f}>x_0</text>')
    o.append(f'<circle class="t" cx="220" cy="172" r="3.5" fill="{c["a"]}"/>')
    o.append('</svg>')
    return "\n".join(o)

def wave(c):
    w, h = 840, 44
    def path(amp, period, phase):
        pts = []
        for x in range(0, 2 * w + 1, 6):
            pts.append(f'{x} {h/2 + amp * math.sin(2 * math.pi * x / period + phase):.1f}')
        return "M" + "L".join(pts)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Drifting wave field">']
    o.append('''<style>
.w{animation:dr linear infinite}
@keyframes dr{to{transform:translate(-840px,0)}}
@media (prefers-reduced-motion:reduce){.w{animation:none!important}}
</style>
<defs><linearGradient id="f"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".18" stop-color="#fff"/><stop offset=".82" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<mask id="m"><rect width="840" height="44" fill="url(#f)"/></mask></defs>''')
    o.append('<g mask="url(#m)" fill="none" stroke-linecap="round">')
    # periods divide 840 so the loop is seamless
    for amp, period, phase, col, op, dur, sw in [
        (11, 420, 0.0, c["a"], .55, 16, 1.4),
        (8, 280, 1.3, c["b"], .6, 23, 1.2),
        (5, 168, 2.6, c["faint"], .45, 31, 1),
    ]:
        o.append(f'<path class="w" style="animation-duration:{dur}s" d="{path(amp, period, phase)}" stroke="{col}" stroke-opacity="{op}" stroke-width="{sw}"/>')
    o.append('</g></svg>')
    return "\n".join(o)

RM = '@media (prefers-reduced-motion:reduce){*{animation:none!important}}'

def head(h, label):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 {h}" width="840" height="{h}" role="img" aria-label="{label}">'

def fit(c):
    rnd = random.Random(3)
    h, cyc = 72, 11
    f = lambda x: 36 + 24 * math.exp(-(x - 60) / 420) * math.sin(2 * math.pi * (x - 60) / 150)
    o = [head(h, "A curve fitted through noisy measurements")]
    o.append(f"""<style>
.d{{transform-box:fill-box;transform-origin:center;animation:pt {cyc}s ease both infinite}}
.x{{animation-name:ol}}
.c{{stroke-dasharray:1;animation:dr {cyc}s ease-in-out infinite}}
@keyframes pt{{0%{{opacity:0;transform:scale(.2)}}4%,88%{{opacity:.75;transform:scale(1)}}95%,100%{{opacity:0;transform:scale(1)}}}}
@keyframes ol{{0%{{opacity:0;transform:scale(.2)}}4%,52%{{opacity:.9;transform:scale(1)}}62%,88%{{opacity:.2;transform:scale(.7)}}95%,100%{{opacity:0;transform:scale(.7)}}}}
@keyframes dr{{0%,20%{{stroke-dashoffset:1;opacity:1}}55%,90%{{stroke-dashoffset:0;opacity:1}}97%,100%{{stroke-dashoffset:0;opacity:0}}}}
{RM}
</style>""")
    n = 62
    for k in range(n):
        x = 60 + k * 720 / (n - 1) + rnd.uniform(-3, 3)
        out = k % 9 == 4
        y = f(x) + (rnd.choice([-1, 1]) * rnd.uniform(17, 24) if out else rnd.gauss(0, 4.2))
        y = min(h - 5, max(5, y))
        o.append(f'<circle class="d{" x" if out else ""}" cx="{x:.0f}" cy="{y:.1f}" r="{2.6 if out else 2.2}" fill="{c["warm"] if out else c["faint"]}" style="animation-delay:{k * 0.028:.2f}s"/>')
    d = "M" + "L".join(f"{x} {f(x):.1f}" for x in range(60, 781, 5))
    o.append(f'<defs><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="60" x2="780"><stop offset="0" stop-color="{c["a"]}"/><stop offset="1" stop-color="{c["b"]}"/></linearGradient></defs>')
    o.append(f'<path class="c" pathLength="1" d="{d}" fill="none" stroke="url(#g)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>')
    o.append('</svg>')
    return "\n".join(o)

def robot(c):
    h, cyc = 64, 16
    o = [head(h, "A small robot pushes a block")]
    o.append(f"""<style>
.r{{animation:go {cyc}s linear infinite}}
.k{{animation:bk {cyc}s linear infinite}}
.wh{{transform-box:fill-box;transform-origin:center;animation:sp {cyc}s linear infinite}}
.ey{{transform-box:fill-box;transform-origin:center;animation:bl 3.4s ease infinite}}
.an{{animation:an 1.1s ease-in-out infinite alternate}}
.q{{opacity:0;transform-box:fill-box;transform-origin:center bottom;animation:q {cyc}s ease infinite}}
@keyframes go{{0%{{transform:translate(-60px,0)}}38%,56%{{transform:translate(380px,0)}}100%{{transform:translate(900px,0)}}}}
@keyframes bk{{0%{{transform:translate(0,0);opacity:0}}6%{{opacity:1}}56%{{transform:translate(0,0);opacity:1}}100%{{transform:translate(520px,0);opacity:1}}}}
@keyframes sp{{0%{{transform:rotate(0)}}38%,56%{{transform:rotate(1440deg)}}100%{{transform:rotate(3240deg)}}}}
@keyframes bl{{0%,90%,100%{{transform:scaleY(1)}}95%{{transform:scaleY(.1)}}}}
@keyframes an{{from{{opacity:.35}}to{{opacity:1}}}}
@keyframes q{{0%,39%{{opacity:0;transform:scale(.4)}}42%,52%{{opacity:1;transform:scale(1)}}55%,100%{{opacity:0;transform:scale(.4)}}}}
{RM}
</style>""")
    o.append(f'<path d="M20 55H820" stroke="{c["line"]}" stroke-width="1.5" stroke-linecap="round" stroke-dasharray="2 9"/>')
    # block: the robot's front edge stops at x = 380 + 40 = 420
    o.append(f'<rect class="k" x="421" y="39" width="15" height="15" rx="3" fill="{c["b"]}"/>')
    def wheel(cx):
        return (f'<g class="wh"><circle cx="{cx}" cy="48" r="6.5" fill="{c["body"]}" stroke="{c["a"]}" stroke-width="2"/>'
                f'<path d="M{cx-4} 48H{cx+4}M{cx} 44V52" stroke="{c["a"]}" stroke-width="1.4" stroke-linecap="round"/></g>')
    o.append('<g class="r">')
    o.append(f'<path d="M20 22V14" stroke="{c["a"]}" stroke-width="1.6" stroke-linecap="round"/><circle class="an" cx="20" cy="12" r="2.6" fill="{c["warm"]}"/>')
    o.append(f'<rect x="4" y="22" width="36" height="22" rx="7" fill="{c["body"]}" stroke="{c["a"]}" stroke-width="2"/>')
    o.append(f'<g class="ey" fill="{c["a"]}"><circle cx="24" cy="32" r="2.4"/><circle cx="33" cy="32" r="2.4"/></g>')
    o.append(wheel(12) + wheel(32))
    o.append(f'<text class="q" x="47" y="20" fill="{c["warm"]}" font-family="ui-monospace,Consolas,monospace" font-size="15" font-weight="700">!</text>')
    o.append('</g></svg>')
    return "\n".join(o)

def go(c):
    h, cyc, sp, x0 = 70, 13, 20, 160
    X = lambda col: x0 + col * sp
    Y = lambda row: 15 + row * sp
    # (col, row, colour); the last black move captures the white stone at (13, 1)
    moves = [(12, 1, "b"), (13, 1, "w"), (13, 0, "b"), (18, 1, "w"), (13, 2, "b"), (8, 2, "w"), (14, 1, "b"), (19, 0, "w")]
    css = '.s{transform-box:fill-box;transform-origin:center;opacity:0}\n'
    for k, (col, row, _) in enumerate(moves):
        t = 4 + k * 8
        if (col, row) == (13, 1):
            rest = f"{t + 3}%,64%{{opacity:1;transform:scale(1)}}70%,100%{{opacity:0;transform:scale(.2)}}"
        else:
            rest = f"{t + 3}%,90%{{opacity:1;transform:scale(1)}}96%,100%{{opacity:0;transform:scale(1)}}"
        css += f'@keyframes s{k}{{0%,{t}%{{opacity:0;transform:scale(1.7)}}{rest}}}\n.s{k}{{animation:s{k} {cyc}s ease infinite}}\n'
    css += '@media (prefers-reduced-motion:reduce){.s{opacity:1;animation:none!important}}\n'
    o = [head(h, "A capture on a Go board")]
    o.append(f'<style>{css}</style>')
    o.append('<defs><linearGradient id="f"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".12" stop-color="#fff"/><stop offset=".88" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
             '<mask id="m"><rect x="120" width="600" height="70" fill="url(#f)"/></mask></defs>')
    o.append(f'<g mask="url(#m)" stroke="{c["line"]}" stroke-width="1">')
    for row in range(3):
        o.append(f'<path d="M120 {Y(row)}H720"/>')
    for col in range(-1, 29):
        o.append(f'<path d="M{X(col)} 0V70"/>')
    o.append('</g>')
    for k, (col, row, colr) in enumerate(moves):
        if colr == "b":
            fill, bd = c["black"], c["black_bd"]
        else:
            fill, bd = "#FFFFFF", c["white_bd"]
        o.append(f'<circle class="s s{k}" cx="{X(col)}" cy="{Y(row)}" r="8.6" fill="{fill}" stroke="{bd}" stroke-width="1"/>')
    o.append('</svg>')
    return "\n".join(o)

for name, c in THEMES.items():
    for kind, fn in (("banner", banner), ("wave", wave), ("fit", fit), ("robot", robot), ("go", go)):
        with io.open(os.path.join(OUT, f"{kind}-{name}.svg"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(fn(c) + "\n")
