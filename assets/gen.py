"""Generate the profile README robot scenes (light + dark variants).

Dividers (840 wide, placed between sections):
  cap:    the robot drives by in a graduation cap and tosses it.
  push:   the robot notices a block and pushes it away.
  stars:  the robot stops to watch a shooting star.
Side scenes (220 wide, floated in the right margin):
  hello:  the robot waves next to a cup of coffee.
  papers: papers land on a stack one by one and the robot cheers.

Usage: python assets/gen.py assets
"""
import io, os, random, sys

OUT = sys.argv[1]
THEMES = {
    "light": dict(a="#2C46C7", b="#3FBBD8", faint="#969CA8", line="#D9DBE3", warm="#CE6A6A", body="#FFFFFF"),
    "dark":  dict(a="#7C93FF", b="#52D0EC", faint="#6A7385", line="#2F3646", warm="#F08A8A", body="#161A24"),
}
MONO = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"'
RM = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
# shared by every scene: blinking eyes, glowing antenna
BASE = """.ey{transform-box:fill-box;transform-origin:center;animation:bl 3.4s ease infinite}
.an{animation:an 1.1s ease-in-out infinite alternate}
.wh{transform-box:fill-box;transform-origin:center}
@keyframes bl{0%,90%,100%{transform:scaleY(1)}95%{transform:scaleY(.1)}}
@keyframes an{from{opacity:.35}to{opacity:1}}
"""


def head(w, h, label):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'


def bot(c, top="antenna", arm=False):
    """The robot in its own coordinates: body x 4..40, wheels resting on y = 55, facing right."""
    def wheel(cx):
        return (f'<g class="wh"><circle cx="{cx}" cy="48" r="6.5" fill="{c["body"]}" stroke="{c["a"]}" stroke-width="2"/>'
                f'<path d="M{cx-4} 48H{cx+4}M{cx} 44V52" stroke="{c["a"]}" stroke-width="1.4" stroke-linecap="round"/></g>')
    o = []
    if top == "antenna":
        o.append(f'<path d="M20 22V14" stroke="{c["a"]}" stroke-width="1.6" stroke-linecap="round"/><circle class="an" cx="20" cy="12" r="2.6" fill="{c["warm"]}"/>')
    if arm:
        o.append(f'<g class="arm"><path d="M38 33L48 23" stroke="{c["a"]}" stroke-width="2" stroke-linecap="round"/><circle cx="48.5" cy="22.5" r="2.6" fill="{c["body"]}" stroke="{c["a"]}" stroke-width="1.6"/></g>')
    o.append(f'<rect x="4" y="22" width="36" height="22" rx="7" fill="{c["body"]}" stroke="{c["a"]}" stroke-width="2"/>')
    o.append(f'<g class="lk"><g class="ey" fill="{c["a"]}"><circle cx="24" cy="32" r="2.4"/><circle cx="33" cy="32" r="2.4"/></g></g>')
    o.append(wheel(12) + wheel(32))
    if top == "cap":
        o.append(f'<g class="cap"><rect x="13" y="18" width="18" height="5" fill="{c["a"]}" opacity=".7"/>'
                 f'<path d="M5 17L22 10.5L39 17L22 23.5Z" fill="{c["a"]}"/>'
                 f'<path d="M22 17L35 18.5V25" fill="none" stroke="{c["warm"]}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/><circle cx="35" cy="26" r="1.7" fill="{c["warm"]}"/></g>')
    return "".join(o)


def ground(c, x1, x2, y):
    return f'<path d="M{x1} {y}H{x2}" stroke="{c["line"]}" stroke-width="1.5" stroke-linecap="round" stroke-dasharray="2 9"/>'


# ---------------------------------------------------------------- dividers
def cap(c):
    cyc = 15
    o = [head(840, 84, "A robot in a graduation cap tosses it into the air")]
    o.append(f"""<style>{BASE}
.r{{animation:go {cyc}s linear infinite}}
.wh{{animation:sp {cyc}s linear infinite}}
.hop{{animation:hp {cyc}s ease-in-out infinite}}
.cap{{transform-origin:22px 17px;animation:cp {cyc}s ease-in-out infinite}}
@keyframes go{{0%{{transform:translate(-60px,0)}}38%,60%{{transform:translate(400px,0)}}100%{{transform:translate(900px,0)}}}}
@keyframes sp{{0%{{transform:rotate(0)}}38%,60%{{transform:rotate(1500deg)}}100%{{transform:rotate(3200deg)}}}}
@keyframes hp{{0%,42%{{transform:translate(0,0)}}46%{{transform:translate(0,-5px)}}50%,100%{{transform:translate(0,0)}}}}
@keyframes cp{{0%,43%{{transform:translate(0,0) rotate(0)}}50%{{transform:translate(2px,-13px) rotate(200deg)}}57%,100%{{transform:translate(0,0) rotate(360deg)}}}}
{RM}
</style>""")
    o.append(ground(c, 20, 820, 75))
    o.append(f'<g class="r"><g class="hop"><g transform="translate(0,20)">{bot(c, top="cap")}</g></g></g></svg>')
    return "\n".join(o)


def push(c):
    cyc = 16
    o = [head(840, 64, "A small robot pushes a block")]
    o.append(f"""<style>{BASE}
.r{{animation:go {cyc}s linear infinite}}
.k{{animation:bk {cyc}s linear infinite}}
.wh{{animation:sp {cyc}s linear infinite}}
.q{{opacity:0;transform-box:fill-box;transform-origin:center bottom;animation:q {cyc}s ease infinite}}
@keyframes go{{0%{{transform:translate(-60px,0)}}38%,56%{{transform:translate(380px,0)}}100%{{transform:translate(900px,0)}}}}
@keyframes bk{{0%{{transform:translate(0,0);opacity:0}}6%{{opacity:1}}56%{{transform:translate(0,0);opacity:1}}100%{{transform:translate(520px,0);opacity:1}}}}
@keyframes sp{{0%{{transform:rotate(0)}}38%,56%{{transform:rotate(1440deg)}}100%{{transform:rotate(3240deg)}}}}
@keyframes q{{0%,39%{{opacity:0;transform:scale(.4)}}42%,52%{{opacity:1;transform:scale(1)}}55%,100%{{opacity:0;transform:scale(.4)}}}}
{RM}
</style>""")
    o.append(ground(c, 20, 820, 55))
    # block: the robot's front edge stops at x = 380 + 40 = 420
    o.append(f'<rect class="k" x="421" y="39" width="15" height="15" rx="3" fill="{c["b"]}"/>')
    o.append(f'<g class="r">{bot(c)}<text class="q" x="47" y="20" fill="{c["warm"]}" {MONO} font-size="15" font-weight="700">!</text></g></svg>')
    return "\n".join(o)


def stars(c):
    rnd = random.Random(11)
    cyc = 18
    o = [head(840, 84, "A robot stops to watch a shooting star")]
    o.append(f"""<style>{BASE}
.r{{animation:go {cyc}s linear infinite}}
.wh{{animation:sp {cyc}s linear infinite}}
.lk{{animation:lk {cyc}s ease infinite}}
.hop{{animation:hp {cyc}s ease-in-out infinite}}
.tw{{animation:tw 2.6s ease-in-out infinite alternate}}
.ss{{opacity:0;animation:ss {cyc}s linear infinite}}
@keyframes go{{0%{{transform:translate(-60px,0)}}30%,76%{{transform:translate(392px,0)}}100%{{transform:translate(900px,0)}}}}
@keyframes sp{{0%{{transform:rotate(0)}}30%,76%{{transform:rotate(1480deg)}}100%{{transform:rotate(3100deg)}}}}
@keyframes lk{{0%,32%{{transform:translate(0,0)}}36%,70%{{transform:translate(-2px,-3px)}}74%,100%{{transform:translate(0,0)}}}}
@keyframes hp{{0%,58%{{transform:translate(0,0)}}61%{{transform:translate(0,-6px)}}64%{{transform:translate(0,0)}}67%{{transform:translate(0,-6px)}}70%,100%{{transform:translate(0,0)}}}}
@keyframes tw{{from{{opacity:.2}}to{{opacity:.9}}}}
@keyframes ss{{0%,44%{{opacity:0;transform:translate(600px,2px)}}46%{{opacity:1}}54%{{opacity:1}}57%,100%{{opacity:0;transform:translate(250px,44px)}}}}
{RM}
</style>""")
    for k in range(18):
        x, y = 40 + k * 44 + rnd.uniform(-14, 14), rnd.uniform(6, 40)
        o.append(f'<circle class="tw" cx="{x:.0f}" cy="{y:.0f}" r="{rnd.uniform(1, 1.8):.1f}" fill="{rnd.choice([c["faint"], c["faint"], c["b"]])}" style="animation-delay:-{rnd.uniform(0, 2.6):.1f}s"/>')
    o.append(f'<g class="ss"><path d="M0 0L30 -3.6" stroke="{c["b"]}" stroke-width="1.6" stroke-linecap="round" opacity=".7"/><circle r="2.2" fill="{c["b"]}"/></g>')
    o.append(ground(c, 20, 820, 75))
    o.append(f'<g class="r"><g class="hop"><g transform="translate(0,20)">{bot(c)}</g></g></g></svg>')
    return "\n".join(o)


# ---------------------------------------------------------------- side scenes
def hello(c):
    w, h, g = 220, 170, 150
    o = [head(w, h, "A robot waves next to a cup of coffee")]
    o.append(f"""<style>{BASE}
.arm{{transform-origin:38px 33px;animation:wv 1.5s ease-in-out infinite alternate}}
.bub{{transform-box:fill-box;transform-origin:85% 100%;animation:bb 7s ease infinite}}
.st{{animation:st 3s ease-in-out infinite}}
@keyframes wv{{from{{transform:rotate(-24deg)}}to{{transform:rotate(22deg)}}}}
@keyframes bb{{0%,6%{{opacity:0;transform:scale(.5)}}12%,62%{{opacity:1;transform:scale(1)}}68%,100%{{opacity:0;transform:scale(.5)}}}}
@keyframes st{{0%{{opacity:0;transform:translate(0,4px)}}40%{{opacity:.8}}100%{{opacity:0;transform:translate(0,-9px)}}}}
{RM}
</style>""")
    o.append(ground(c, 14, 206, g + 0.5))
    # coffee cup with steam
    o.append(f'<path d="M48 {g-12}h-3a4 4 0 0 0 0 8h3" fill="none" stroke="{c["a"]}" stroke-width="1.8"/>')
    o.append(f'<rect x="48" y="{g-17}" width="20" height="17" rx="3.5" fill="{c["body"]}" stroke="{c["a"]}" stroke-width="2"/>')
    for x, d in ((54, 0), (62, 1.5)):
        o.append(f'<path class="st" style="animation-delay:-{d}s" d="M{x} {g-22}c-3-3 3-5 0-9" fill="none" stroke="{c["faint"]}" stroke-width="1.6" stroke-linecap="round"/>')
    # speech bubble
    o.append(f'<g class="bub"><path d="M52 34h48a10 10 0 0 1 10 10v8a10 10 0 0 1-10 10h-3l6 9l-15-9H52a10 10 0 0 1-10-10v-8a10 10 0 0 1 10-10z" fill="{c["body"]}" stroke="{c["line"]}" stroke-width="1.5" stroke-linejoin="round"/>'
             f'<text x="76" y="53.5" text-anchor="middle" fill="{c["a"]}" {MONO} font-size="15" font-weight="700">Hi!</text></g>')
    # robot, mirrored so it faces the text on its left
    o.append(f'<g transform="translate(204,{g-99}) scale(-1.8,1.8)">{bot(c, arm=True)}</g></svg>')
    return "\n".join(o)


def papers(c):
    w, h, g, cyc = 220, 190, 170, 11
    css = f"""{BASE}
.hop{{animation:hp {cyc}s ease-in-out infinite}}
.lk{{animation:lk {cyc}s ease infinite}}
.sk{{opacity:0;transform-box:fill-box;transform-origin:center;animation:sk {cyc}s ease infinite}}
@keyframes hp{{0%,60%{{transform:translate(0,0)}}64%{{transform:translate(0,-11px)}}68%{{transform:translate(0,0)}}72%{{transform:translate(0,-11px)}}76%,100%{{transform:translate(0,0)}}}}
@keyframes lk{{0%,4%{{transform:translate(0,0)}}8%,54%{{transform:translate(1px,-2px)}}58%,100%{{transform:translate(0,0)}}}}
@keyframes sk{{0%,58%{{opacity:0;transform:scale(.3) rotate(0)}}64%,76%{{opacity:1;transform:scale(1) rotate(45deg)}}82%,100%{{opacity:0;transform:scale(.3) rotate(90deg)}}}}
"""
    for k in range(4):
        t = 6 + k * 13
        css += (f"@keyframes s{k}{{0%,{t}%{{opacity:0;transform:translate(0,-105px) rotate({(-1) ** k * 9}deg)}}{t + 2}%{{opacity:1}}"
                f"{t + 9}%,90%{{opacity:1;transform:translate(0,0) rotate(0)}}96%,100%{{opacity:0;transform:translate(0,0) rotate(0)}}}}\n"
                f".s{k}{{transform-box:fill-box;transform-origin:center;animation:s{k} {cyc}s cubic-bezier(.4,0,.7,1) infinite}}\n")
    css += RM
    o = [head(w, h, "Papers land on a stack one by one and a robot cheers")]
    o.append(f"<style>{css}\n</style>")
    o.append(ground(c, 14, 206, g + 0.5))
    for k, dx in enumerate((0, 3, -2, 2)):
        x, y = 26 + dx, g - 9 - k * 9
        o.append(f'<g class="s{k}"><rect x="{x}" y="{y}" width="58" height="8" rx="2.5" fill="{c["body"]}" stroke="{c["a"]}" stroke-width="1.7"/>'
                 f'<path d="M{x + 7} {y + 4}h26M{x + 39} {y + 4}h10" stroke="{c["faint"]}" stroke-width="1.3" stroke-linecap="round"/></g>')
    star = "M0 -7L1.8 -1.8L7 0L1.8 1.8L0 7L-1.8 1.8L-7 0L-1.8 -1.8Z"
    for x, y, col, d in ((30, 112, c["warm"], 0), (84, 104, c["b"], .25), (58, 92, c["a"], .12)):
        o.append(f'<g transform="translate({x},{y})"><path class="sk" style="animation-delay:{d}s" d="{star}" fill="{col}"/></g>')
    o.append(f'<g class="hop"><g transform="translate(204,{g-99}) scale(-1.8,1.8)">{bot(c)}</g></g></svg>')
    return "\n".join(o)


SCENES = {"cap": cap, "push": push, "stars": stars, "hello": hello, "papers": papers}
for name, c in THEMES.items():
    for kind, fn in SCENES.items():
        with io.open(os.path.join(OUT, f"robot-{kind}-{name}.svg"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(fn(c) + "\n")
