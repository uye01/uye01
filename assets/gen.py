"""Generate the profile README images (light + dark variants).

robot-push: a small robot drives in, gets stuck against a box, bumps it twice, then pushes it away.
homepage:   pill-shaped Homepage link.

Usage: python assets/gen.py assets
"""
import io, os, sys

OUT = sys.argv[1]
THEMES = {
    "light": dict(a="#2C46C7", b="#3FBBD8", line="#D9DBE3", warm="#CE6A6A", body="#FFFFFF", tint=".07"),
    "dark":  dict(a="#7C93FF", b="#52D0EC", line="#2F3646", warm="#F08A8A", body="#161A24", tint=".14"),
}
MONO = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"'
CYC = 16  # seconds per loop


def bot(c):
    """The robot in its own coordinates: body x 4..40, wheels resting on y = 55, facing right."""
    def wheel(cx):
        return (f'<g class="wh"><circle cx="{cx}" cy="48" r="6.5" fill="{c["body"]}" stroke="{c["a"]}" stroke-width="2"/>'
                f'<path d="M{cx-4} 48H{cx+4}M{cx} 44V52" stroke="{c["a"]}" stroke-width="1.4" stroke-linecap="round"/></g>')
    return (f'<path d="M20 22V14" stroke="{c["a"]}" stroke-width="1.6" stroke-linecap="round"/><circle class="an" cx="20" cy="12" r="2.6" fill="{c["warm"]}"/>'
            f'<rect x="4" y="22" width="36" height="22" rx="7" fill="{c["body"]}" stroke="{c["a"]}" stroke-width="2"/>'
            f'<g class="ey" fill="{c["a"]}"><circle cx="24" cy="32" r="2.4"/><circle cx="33" cy="32" r="2.4"/></g>'
            + wheel(12) + wheel(32))


def push(c):
    # the robot's front edge is 40px ahead of its origin, so it touches the box (x = 421) at translate 380
    css = f"""
.r{{animation:go {CYC}s linear infinite}}
.k{{animation:bk {CYC}s linear infinite}}
.wh{{transform-box:fill-box;transform-origin:center;animation:sp {CYC}s linear infinite}}
.ey{{transform-box:fill-box;transform-origin:center;animation:bl 3.4s ease infinite}}
.an{{animation:an 1.1s ease-in-out infinite alternate}}
.q{{opacity:0;transform-box:fill-box;transform-origin:center bottom;animation:q {CYC}s ease infinite}}
@keyframes go{{0%{{transform:translate(-60px,0)}}32%{{transform:translate(380px,0)}}36%{{transform:translate(366px,0)}}40%{{transform:translate(380px,0)}}44%{{transform:translate(366px,0)}}48%,56%{{transform:translate(380px,0)}}100%{{transform:translate(900px,0)}}}}
@keyframes bk{{0%{{transform:translate(0,0);opacity:0}}6%{{opacity:1}}32%{{transform:translate(0,0)}}33%{{transform:translate(3px,0)}}35%,40%{{transform:translate(0,0)}}41%{{transform:translate(3px,0)}}43%,56%{{transform:translate(0,0);opacity:1}}100%{{transform:translate(520px,0);opacity:1}}}}
@keyframes sp{{0%{{transform:rotate(0)}}32%{{transform:rotate(1440deg)}}36%{{transform:rotate(1380deg)}}40%{{transform:rotate(1440deg)}}44%{{transform:rotate(1380deg)}}48%,56%{{transform:rotate(1440deg)}}100%{{transform:rotate(3240deg)}}}}
@keyframes bl{{0%,90%,100%{{transform:scaleY(1)}}95%{{transform:scaleY(.1)}}}}
@keyframes an{{from{{opacity:.35}}to{{opacity:1}}}}
@keyframes q{{0%,33%{{opacity:0;transform:scale(.4)}}36%,52%{{opacity:1;transform:scale(1)}}55%,100%{{opacity:0;transform:scale(.4)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
"""
    return "\n".join([
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 64" width="840" height="64" role="img" aria-label="A small robot gets stuck against a box, then pushes it away">',
        f"<style>{css}</style>",
        f'<path d="M20 55H820" stroke="{c["line"]}" stroke-width="1.5" stroke-linecap="round" stroke-dasharray="2 9"/>',
        f'<rect class="k" x="421" y="39" width="15" height="15" rx="3" fill="{c["b"]}"/>',
        f'<g class="r">{bot(c)}<text class="q" x="47" y="20" fill="{c["warm"]}" {MONO} font-size="15" font-weight="700">!</text></g>',
        "</svg>",
    ])


for name, c in THEMES.items():
    with io.open(os.path.join(OUT, f"robot-push-{name}.svg"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(push(c) + "\n")


def button(c):
    """Pill-shaped Homepage link (the README wraps it in an <a>)."""
    sans = 'font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"'
    return "\n".join([
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 122 34" width="122" height="34" role="img" aria-label="Homepage">',
        f'<rect x=".75" y=".75" width="120.5" height="32.5" rx="16.25" fill="{c["a"]}" fill-opacity="{c["tint"]}" stroke="{c["a"]}" stroke-opacity=".55" stroke-width="1.5"/>',
        f'<path d="M16 17.5L23 11l7 6.5M18.2 16v7.2h9.6V16" fill="none" stroke="{c["a"]}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>',
        f'<text x="71" y="21.6" text-anchor="middle" fill="{c["a"]}" {sans} font-size="13" font-weight="600">Homepage</text>',
        "</svg>",
    ])


for name, c in THEMES.items():
    with io.open(os.path.join(OUT, f"homepage-{name}.svg"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(button(c) + "\n")
