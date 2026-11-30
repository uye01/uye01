"""Generate the profile README decorations (light + dark variants).
banner: noise particles are denoised into a neural network, signals pass through, it dissolves again.
wave:   drifting sine field used as a footer divider.
"""
import math, random, sys, io, os

OUT = sys.argv[1]
THEMES = {
    "light": dict(a="#2C46C7", b="#3FBBD8", faint="#969CA8", line="#D9DBE3", edge="#2C46C7"),
    "dark":  dict(a="#7C93FF", b="#52D0EC", faint="#6A7385", line="#2F3646", edge="#7C93FF"),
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

for name, c in THEMES.items():
    for kind, fn in (("banner", banner), ("wave", wave)):
        with io.open(os.path.join(OUT, f"{kind}-{name}.svg"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(fn(c) + "\n")
