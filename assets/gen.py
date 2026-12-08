"""Generate the pill-shaped Homepage link for the profile README (light + dark variants).

Usage: python assets/gen.py assets
"""
import io, os, sys

OUT = sys.argv[1]
THEMES = {
    "light": dict(a="#2C46C7", tint=".07"),
    "dark":  dict(a="#7C93FF", tint=".14"),
}


def button(c):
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
