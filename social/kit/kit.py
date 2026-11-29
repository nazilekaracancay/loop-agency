"""Naz social visuals kit: dark + LOOP lime, 1080x1350, one idea per slide, explanatory drawings."""

LIME = "#C8FF00"
BG = "#0E0E0E"
CARD = "#161616"
LINE = "#2E2E2E"
TEXT = "#EDEAE4"
MUTED = "#8A877F"
SOFT = "#B9B5AD"
PAPER = "#F4F2EE"

HEAD = """<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box}
body{margin:0;background:#0E0E0E}
.s{position:relative;width:1080px;height:1350px;background:#0E0E0E;color:#EDEAE4;font-family:'Inter Tight',sans-serif;overflow:hidden}
.m{font-family:'JetBrains Mono',monospace}
.top{position:absolute;left:88px;right:88px;top:80px;display:flex;justify-content:space-between;font-family:'JetBrains Mono',monospace;font-size:20px;letter-spacing:1px;color:#8A877F}
.foot{position:absolute;left:88px;right:88px;top:1230px;border-top:1px solid #2A2A2A;padding-top:22px;display:flex;justify-content:flex-end;font-family:'JetBrains Mono',monospace;font-size:18px;color:#C8FF00}
.body{position:absolute;left:88px;right:88px;top:140px;bottom:140px;display:flex;flex-direction:column}
.h1{font-weight:600;font-size:100px;line-height:.96;letter-spacing:-4px;margin:0}
.h2{font-weight:600;font-size:80px;line-height:.98;letter-spacing:-3px;margin:0}
.h3{font-weight:600;font-size:64px;line-height:1;letter-spacing:-2.5px;margin:0}
.lime{color:#C8FF00}
.muted{color:#8A877F}
.card{background:#161616;border:1px solid #2E2E2E;border-radius:14px}
.tag{font-family:'JetBrains Mono',monospace;font-size:16px;color:#C8FF00}
.grow{flex-grow:1}
.lede{font-size:34px;line-height:1.35;color:#B9B5AD}
.lede b{color:#EDEAE4;font-weight:500}
</style></head><body><div class="s">"""
TAIL = "</div></body></html>"


def page(series, pageno, inner, foot="KAYDIR →", lang="tr"):
    return (HEAD.format(lang=lang)
            + f'<div class="top"><span>{series}</span><span>{pageno}</span></div>'
            + inner
            + f'<div class="foot">{foot}</div>' + TAIL)


def arrow_h(x, y, n, color="#6B6B6B", head=True, left=False):
    """Horizontal arrow from x..x+n at y (pointing right unless left=True)."""
    mid = f'<defs><marker id="h{x}{y}" orient="auto" markerWidth="5" markerHeight="5" refX="2" refY="2"><path d="M0 0 L4 2 L0 4 Z" fill="{color}"/></marker></defs>' if head else ""
    d = f"M {n} 4 L 4 4" if left else f"M 0 4 L {n-4 if head else n} 4"
    me = f' marker-end="url(#h{x}{y})"' if head else ""
    return (f'<svg width="{n}" height="8" style="position:absolute;left:{x}px;top:{y-4}px;overflow:visible" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round">'
            f'{mid}<path d="{d}"{me}/></svg>')


def arrow_v(x, y, n, color="#6B6B6B", head=True, up=False):
    mid = f'<defs><marker id="v{x}{y}" orient="auto" markerWidth="5" markerHeight="5" refX="2" refY="2"><path d="M0 0 L4 2 L0 4 Z" fill="{color}"/></marker></defs>' if head else ""
    d = f"M 4 {n} L 4 4" if up else f"M 4 0 L 4 {n-4 if head else n}"
    me = f' marker-end="url(#v{x}{y})"' if head else ""
    return (f'<svg width="8" height="{n}" style="position:absolute;left:{x-4}px;top:{y}px;overflow:visible" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round">'
            f'{mid}<path d="{d}"{me}/></svg>')


def box(x, y, w, h, inner="", style=""):
    return f'<div style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;{style}">{inner}</div>'


def check(color=LIME, size=24):
    return f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12l5 5L20 6"/></svg>'


def cross(color="#6B6B6B", size=24):
    return f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="3" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg>'


def storefront(x, y, w, h):
    """Light storefront wireframe for contrast on dark."""
    pad = 20
    iw = w - 2 * pad
    hero_h = int(h * 0.32)
    tile_w = (iw - 16) // 2
    tile_h = int((h - 140 - hero_h) / 2) - 8
    s = box(x, y, w, h, style=f"border-radius:16px;background:{PAPER}")
    for i in range(3):
        s += box(x + pad + i * 18, y + 20, 10, 10, style="border-radius:5px;background:#CFCAC0")
    s += box(x + pad, y + 48, iw, 28, style="border-radius:4px;background:#FFFFFF")
    s += box(x + pad + 12, y + 58, 60, 8, style="border-radius:2px;background:#1A1A1A")
    hy = y + 92
    s += box(x + pad, hy, iw, hero_h, style="border-radius:8px;background:#FFFFFF")
    s += box(x + pad + 24, hy + 40, int(iw * 0.55), 18, style="border-radius:3px;background:#1A1A1A")
    s += box(x + pad + 24, hy + 68, int(iw * 0.4), 18, style="border-radius:3px;background:#1A1A1A")
    s += box(x + pad + 24, hy + hero_h - 56, 110, 32, style=f"border-radius:16px;background:{LIME}")
    ty = hy + hero_h + 16
    for r in range(2):
        for c in range(2):
            s += box(x + pad + c * (tile_w + 16), ty + r * (tile_h + 16), tile_w, tile_h, style="border-radius:8px;background:#E2DED6")
    return s


def chip(x, y, text, dark=True):
    st = (f"background:{BG};color:{LIME}" if dark else f"background:{LIME};color:{BG}")
    return f'<div class="m" style="position:absolute;left:{x}px;top:{y}px;padding:6px 10px;border-radius:6px;font-size:14px;{st}">{text}</div>'


def role(text, on_lime=False):
    c = "#2A3300" if on_lime else MUTED
    return f'<span class="m" style="font-size:14px;color:{c}">{text}</span>'
