"""Code-drawn 2D characters and locations. Free, consistent from reel to reel, and animatable
(mouth follows the voice, eyes blink). Everything is plain PIL drawing, no AI images."""
from functools import lru_cache
import math, random
from PIL import Image, ImageDraw, ImageFilter

SS = 2                     # supersampling for smooth edges
SW, SH = 700, 1400         # sprite size at 1x
OUT = (40, 28, 24)         # outline colour
LW = 5                     # outline width at 1x

def _c(h):
    h = h.lstrip("#"); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

CHAR = {
    "Bablu":  dict(skin="#b07650", hair="#1d1714", hair_style="messy", glasses=True, facial="stubble",
                   top="check", top_col="#c46a3a", top_col2="#9a4f28", lower="pants", acc=None, age=0, height=1.0, build=1.05),
    "Dadi":   dict(skin="#c08a66", hair="#eeeeea", hair_style="bun", glasses=False, facial=None,
                   top="saree", top_col="#f6f1e4", top_col2="#9c2a3a", lower="dhoti", acc="cord_glasses", age=2, height=0.86, build=0.95),
    "Papa":   dict(skin="#a8704c", hair="#8d8d8d", hair_style="bald", glasses=False, facial="thick_moustache",
                   top="plain", top_col="#f4f4f0", top_col2="#dcdcd5", lower="dhoti", acc="phone", age=1, height=0.98, build=1.12),
    "Mummy":  dict(skin="#b8805a", hair="#231a16", hair_style="plait", glasses=False, facial=None,
                   top="churidar", top_col="#2f7d6d", top_col2="#e7b84b", lower="churidar", acc="dupatta", age=1, height=0.92, build=1.0),
    "Rinku":  dict(skin="#c18b62", hair="#14100e", hair_style="gelled", glasses=False, facial=None,
                   top="hoodie", top_col="#3d3d4a", top_col2="#ff8a3d", lower="pants", acc="earbuds", age=0, height=1.02, build=0.95),
    "Chhedi": dict(skin="#9d6542", hair="#1b1512", hair_style="short", glasses=False, facial="big_moustache",
                   top="plain", top_col="#e9dcc0", top_col2="#cbbb98", lower="dhoti", acc="scarf", age=1, height=0.96, build=1.25),
    "Pinky":  dict(skin="#c4916c", hair="#1c1512", hair_style="tied", glasses=False, facial=None,
                   top="jacket", top_col="#5a4a8a", top_col2="#463a6e", lower="pants", acc=None, age=0, height=0.94, build=0.95),
}

EXPRESSIONS = ["neutral", "deadpan", "smile", "shocked", "annoyed", "sad", "excited", "angry", "crying", "smug", "confused"]

def _darker(col, f=0.8):
    return tuple(max(0, int(v * f)) for v in col)

# ---------- character drawing ----------

def _draw_character(name, mouth, eyes, expr, scarf_col=None):
    s = CHAR[name]; k = SS
    img = Image.new("RGBA", (SW * k, SH * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    skin, hair = _c(s["skin"]), _c(s["hair"])
    top, top2 = _c(s["top_col"]), _c(s["top_col2"])
    lw = LW * k
    cx = SW * k // 2
    b = s["build"]
    def P(x, y): return (cx + x * k, y * k)
    def E(x0, y0, x1, y1, **kw): d.ellipse([cx + x0 * k, y0 * k, cx + x1 * k, y1 * k], outline=OUT, width=lw, **kw)
    def R(x0, y0, x1, y1, r=20, **kw): d.rounded_rectangle([cx + x0 * k, y0 * k, cx + x1 * k, y1 * k], r * k, outline=OUT, width=lw, **kw)
    def Poly(pts, **kw): d.polygon([P(x, y) for x, y in pts], outline=OUT, width=lw, **kw)

    head_y = 330
    sh_w = 205 * b   # half shoulder width
    # lower body
    if s["lower"] == "dhoti":
        Poly([(-sh_w * 0.85, 900), (sh_w * 0.85, 900), (sh_w * 0.95, 1400), (-sh_w * 0.95, 1400)], fill=(247, 245, 236))
        d.line([P(-sh_w * 0.85, 935), P(sh_w * 0.85, 935)], fill=_c("#e9e5d8"), width=6 * k)
        d.line([P(30, 960), P(60, 1400)], fill=(215, 212, 200), width=4 * k)
    elif s["lower"] == "churidar":
        Poly([(-sh_w * 0.9, 880), (sh_w * 0.9, 880), (sh_w * 1.05, 1400), (-sh_w * 1.05, 1400)], fill=top)
    else:
        Poly([(-sh_w * 0.8, 900), (sh_w * 0.8, 900), (sh_w * 0.8, 1400), (-sh_w * 0.8, 1400)], fill=_c("#2b3550"))
        d.line([P(0, 960), P(0, 1400)], fill=OUT, width=3 * k)
    # arms (behind torso)
    arm_fill = skin if s["top"] == "saree" else top
    for sgn in (-1, 1):
        R(sgn * sh_w - 34, 560, sgn * sh_w + 34, 1000, r=34, fill=arm_fill)
    for sgn in (-1, 1):
        x = sgn * sh_w
        E(x - 38, 960, x + 38, 1040, fill=skin)
    # torso
    Poly([(-sh_w, 560), (sh_w, 560), (sh_w * 0.88, 930), (-sh_w * 0.88, 930)], fill=top)
    if s["top"] == "check":
        for i in range(-4, 5):
            d.line([P(i * 46, 565), P(i * 44, 925)], fill=top2, width=7 * k)
        for j in range(6):
            yy = 600 + j * 60
            w = sh_w - (yy - 560) * 0.12 * 0.9
            d.line([P(-w + 6, yy), P(w - 6, yy)], fill=top2, width=7 * k)
        Poly([(-sh_w, 560), (sh_w, 560), (sh_w * 0.88, 930), (-sh_w * 0.88, 930)])
        Poly([(-50, 555), (0, 640), (50, 555)], fill=top2)
        for j in range(4): E(-7, 660 + j * 70, 7, 674 + j * 70, fill=(240, 240, 240))
    elif s["top"] == "plain":
        Poly([(-55, 555), (0, 650), (55, 555)], fill=top2)
        d.line([P(0, 650), P(0, 925)], fill=top2, width=4 * k)
        R(sh_w * 0.3, 640, sh_w * 0.65, 700, r=6, fill=top2)  # pocket
    elif s["top"] == "saree":
        Poly([(-sh_w, 560), (sh_w, 560), (sh_w * 0.88, 930), (-sh_w * 0.88, 930)], fill=top)
        Poly([(-sh_w * 0.9, 600), (-sh_w * 0.5, 560), (sh_w * 0.9, 900), (sh_w * 0.6, 930)], fill=(250, 247, 238))
        d.line([P(-sh_w * 0.5, 560), P(sh_w * 0.9, 900)], fill=top2, width=12 * k)
    elif s["top"] == "churidar":
        Poly([(-60, 555), (0, 640), (60, 555)], fill=skin)
        for j in range(3):
            for i in range(-2, 3):
                E(i * 70 - 12, 700 + j * 80, i * 70 + 12, 724 + j * 80, fill=top2)
    elif s["top"] == "hoodie":
        Poly([(-120, 540), (0, 660), (120, 540), (0, 600)], fill=_darker(top, 0.8))
        d.line([P(-30, 640), P(-34, 760)], fill=top2, width=6 * k)
        d.line([P(30, 640), P(34, 760)], fill=top2, width=6 * k)
        R(-120, 790, 120, 900, r=30, fill=_darker(top, 0.9))
    elif s["top"] == "jacket":
        d.line([P(0, 600), P(0, 925)], fill=OUT, width=4 * k)
        Poly([(-90, 545), (0, 620), (90, 545), (70, 520), (-70, 520)], fill=_darker(top, 0.85))
        for j in range(5): d.line([P(-sh_w * 0.8, 640 + j * 60), P(sh_w * 0.8, 640 + j * 60)], fill=top2, width=3 * k)
    # accessories on body
    if s["acc"] == "dupatta":
        Poly([(-sh_w, 560), (-sh_w + 60, 560), (sh_w * 0.9, 920), (sh_w * 0.65, 930)], fill=top2)
    if s["acc"] == "scarf" or scarf_col:
        col = scarf_col or (200, 60, 50)
        Poly([(-sh_w * 0.95, 565), (-sh_w * 0.5, 555), (-sh_w * 0.55, 860), (-sh_w * 0.85, 870)], fill=col)
        Poly([(sh_w * 0.5, 555), (sh_w * 0.95, 565), (sh_w * 0.85, 870), (sh_w * 0.55, 860)], fill=col)
    if s["acc"] == "phone":
        R(sh_w - 62, 900, sh_w + 5, 1010, r=10, fill=(30, 30, 36))
        R(sh_w - 54, 910, sh_w - 4, 995, r=6, fill=(120, 190, 220))
    # neck
    R(-42, 470, 42, 580, r=16, fill=_darker(skin, 0.9))
    # ears
    E(-150, head_y - 30, -105, head_y + 50, fill=skin)
    E(105, head_y - 30, 150, head_y + 50, fill=skin)
    # back hair
    if s["hair_style"] in ("bun", "plait", "tied"):
        E(-140, head_y - 175, 140, head_y + 60, fill=hair)
    if s["hair_style"] == "tied":
        E(95, head_y - 90, 175, head_y + 150, fill=hair)
    if s["hair_style"] == "bun":
        E(-62, head_y - 250, 62, head_y - 140, fill=hair)
    if s["hair_style"] == "plait":
        for j in range(5): E(95 - j * 4, head_y + 40 + j * 70, 160 - j * 4, head_y + 120 + j * 70, fill=hair)
    # head
    jaw = 1.05 if b > 1.1 else 1.0
    E(-130 * jaw, head_y - 165, 130 * jaw, head_y + 160, fill=skin)
    # front hair
    hs = s["hair_style"]
    if hs == "messy":
        Poly([(-132, head_y - 40), (-120, head_y - 150), (-60, head_y - 190), (10, head_y - 200), (80, head_y - 185),
              (130, head_y - 120), (134, head_y - 40), (100, head_y - 105), (60, head_y - 80), (30, head_y - 120),
              (-10, head_y - 85), (-50, head_y - 115), (-90, head_y - 80)], fill=hair)
    elif hs == "gelled":
        Poly([(-130, head_y - 60), (-120, head_y - 165), (-40, head_y - 240), (60, head_y - 235), (125, head_y - 170),
              (132, head_y - 60), (90, head_y - 120), (-80, head_y - 125)], fill=hair)
    elif hs == "short":
        Poly([(-132, head_y - 50), (-118, head_y - 150), (-40, head_y - 185), (60, head_y - 182), (122, head_y - 140),
              (133, head_y - 50), (95, head_y - 110), (-95, head_y - 112)], fill=hair)
    elif hs == "bald":
        E(-136, head_y - 80, -100, head_y + 20, fill=hair); E(100, head_y - 80, 136, head_y + 20, fill=hair)
    elif hs in ("bun", "plait", "tied"):
        Poly([(-132, head_y - 30), (-110, head_y - 140), (0, head_y - 172), (110, head_y - 140), (132, head_y - 30),
              (90, head_y - 110), (0, head_y - 125), (-90, head_y - 110)], fill=hair)
    # age lines
    if s["age"] >= 1:
        d.arc([cx - 60 * k, (head_y - 120) * k, cx + 60 * k, (head_y - 80) * k], 200, 340, fill=_darker(skin, 0.75), width=3 * k)
    if s["age"] >= 2:
        d.arc([cx - 70 * k, (head_y - 100) * k, cx + 70 * k, (head_y - 60) * k], 200, 340, fill=_darker(skin, 0.75), width=3 * k)
        for sgn in (-1, 1):
            d.line([P(sgn * 112, head_y - 10), P(sgn * 98, head_y + 5)], fill=_darker(skin, 0.75), width=3 * k)
    # stubble / moustache
    if s["facial"] == "stubble":
        for _ in range(140):
            rr = random.Random(_)
            ang = rr.uniform(0.15, math.pi - 0.15); rad = rr.uniform(0.82, 0.98)
            x = math.cos(ang) * 125 * rad; y = head_y + 25 + math.sin(ang) * 130 * rad
            d.ellipse([cx + x * k - 2 * k, y * k - 2 * k, cx + x * k + 2 * k, y * k + 2 * k], fill=_darker(skin, 0.68))
    # eyes
    ey = head_y - 10
    brow_dy = {"shocked": -22, "excited": -16, "annoyed": 6, "sad": -4, "angry": 10, "crying": -6}.get(expr, 0)
    for sgn in (-1, 1):
        ex = sgn * 52
        if eyes == "closed":
            d.arc([cx + (ex - 26) * k, (ey - 12) * k, cx + (ex + 26) * k, (ey + 14) * k], 10, 170, fill=OUT, width=5 * k)
        else:
            big = 1.25 if expr == "shocked" else 1.0
            E(ex - 26 * big, ey - 22 * big, ex + 26 * big, ey + 22 * big, fill=(255, 255, 255))
            E(ex - 11, ey - 9, ex + 11, ey + 13, fill=(35, 25, 20))
            d.ellipse([cx + (ex - 4) * k, (ey - 5) * k, cx + (ex + 2) * k, (ey + 1) * k], fill=(255, 255, 255))
            lid = {"deadpan": 0.48, "annoyed": 0.4, "sad": 0.25, "angry": 0.32, "crying": 0.3, "smug": 0.42}.get(expr, 0.0)
            if expr == "confused" and sgn < 0: lid = 0.3
            if eyes == "half": lid = max(lid, 0.6)
            if lid > 0:
                top_y = ey - 24 * big; cut = top_y + 46 * big * lid
                d.chord([cx + (ex - 28) * k, (top_y - 2) * k, cx + (ex + 28) * k, (ey + 24) * k], 180, 360, fill=skin)
                d.rectangle([cx + (ex - 28) * k, (top_y - 2) * k, cx + (ex + 28) * k, cut * k], fill=skin)
                d.line([P(ex - 27, cut), P(ex + 27, cut)], fill=OUT, width=5 * k)
        # brows
        bcol = (150, 150, 150) if s["hair"] == "#eeeeea" else _darker(hair, 0.9)
        by = ey - 48 + brow_dy
        if expr in ("smug", "confused") and sgn > 0: by -= 22          # one eyebrow up
        din, dout = {"annoyed": (12, -6), "sad": (-12, 6), "angry": (20, -12), "crying": (-14, 8)}.get(expr, (0, 0))
        d.line([P(ex - 30 * sgn, by + din), P(ex + 30 * sgn, by + dout)], fill=bcol, width=9 * k)
    if expr == "crying" and eyes != "closed":                      # tears
        for sgn in (-1, 1):
            tx = sgn * 52
            for j in range(2):
                ty = ey + 30 + j * 46
                d.ellipse([cx + (tx - 10) * k, ty * k, cx + (tx + 10) * k, (ty + 28) * k], fill=(110, 190, 245), outline=OUT, width=2 * k)
    if s["glasses"]:
        for sgn in (-1, 1):
            ex = sgn * 52
            d.rounded_rectangle([cx + (ex - 40) * k, (ey - 30) * k, cx + (ex + 40) * k, (ey + 28) * k], 14 * k, outline=(25, 25, 25), width=6 * k)
        d.line([P(-12, ey - 6), P(12, ey - 6)], fill=(25, 25, 25), width=6 * k)
        d.line([P(-92, ey - 10), P(-120, ey - 18)], fill=(25, 25, 25), width=5 * k)
        d.line([P(92, ey - 10), P(120, ey - 18)], fill=(25, 25, 25), width=5 * k)
    if s["acc"] == "cord_glasses":
        d.arc([cx - 120 * k, (ey + 60) * k, cx + 120 * k, (ey + 330) * k], 0, 180, fill=(120, 90, 40), width=3 * k)
    # nose
    d.arc([cx - 16 * k, (head_y + 20) * k, cx + 16 * k, (head_y + 56) * k], 300, 120, fill=_darker(skin, 0.65), width=5 * k)
    # moustaches
    my = head_y + 78
    if s["facial"] == "thick_moustache":
        Poly([(-62, my), (0, my - 18), (62, my), (48, my + 14), (0, my + 2), (-48, my + 14)], fill=_c("#6f6f6f"))
    elif s["facial"] == "big_moustache":
        Poly([(-85, my + 8), (-40, my - 18), (0, my - 10), (40, my - 18), (85, my + 8), (55, my + 16), (0, my + 2), (-55, my + 16)], fill=hair)
    # mouth
    mY = head_y + 105
    smile = expr in ("smile", "excited")
    frown = expr in ("sad", "crying")
    if mouth == 0 and expr == "angry":
        R(-40, mY - 12, 40, mY + 16, r=6, fill=(250, 250, 245))      # gritted teeth
        d.line([P(-38, mY + 2), P(38, mY + 2)], fill=OUT, width=3 * k)
    elif mouth == 0 and expr == "crying":
        E(-30, mY - 6, 30, mY + 30, fill=(95, 32, 32))                # wailing
    elif mouth == 0 and expr == "smug":
        d.arc([cx - 10 * k, (mY - 26) * k, cx + 46 * k, (mY + 10) * k], 20, 150, fill=OUT, width=6 * k)
        d.line([P(-30, mY + 4), P(0, mY + 6)], fill=OUT, width=6 * k)
    elif mouth == 0 and expr == "confused":
        d.line([P(-30, mY + 8), P(-5, mY - 2), P(20, mY + 6), P(34, mY - 4)], fill=OUT, width=6 * k)
    elif mouth == 0:
        if smile:
            d.arc([cx - 40 * k, (mY - 30) * k, cx + 40 * k, (mY + 14) * k], 20, 160, fill=OUT, width=6 * k)
        elif frown:
            d.arc([cx - 34 * k, (mY - 2) * k, cx + 34 * k, (mY + 30) * k], 200, 340, fill=OUT, width=6 * k)
        elif expr == "shocked":
            E(-16, mY - 14, 16, mY + 22, fill=(90, 30, 30))
        else:
            d.line([P(-30, mY), P(30, mY + (3 if expr == "deadpan" else 0))], fill=OUT, width=6 * k)
    else:
        h = {1: 14, 2: 28, 3: 42}[mouth]; w = {1: 30, 2: 34, 3: 38}[mouth] + (8 if smile else 0)
        E(-w, mY - h * 0.45, w, mY + h, fill=(95, 32, 32))
        if mouth >= 2:
            d.chord([cx - (w - 8) * k, (mY + h * 0.2) * k, cx + (w - 8) * k, (mY + h + 4) * k], 200, 340, fill=(200, 90, 90))
        if smile or mouth >= 2:
            d.chord([cx - (w - 4) * k, (mY - h * 0.45 + 3) * k, cx + (w - 4) * k, (mY + h * 0.3) * k], 180, 360, fill=(250, 250, 245))
    if s["acc"] == "earbuds":
        E(-152, head_y + 10, -128, head_y + 36, fill=(250, 250, 250)); E(128, head_y + 10, 152, head_y + 36, fill=(250, 250, 250))
    return img  # supersampled; sprite() resizes once to the final size

@lru_cache(maxsize=512)
def sprite(name, mouth=0, eyes="open", expr="neutral", scale=1.0, scarf=None):
    im = _draw_character(name, mouth, eyes, expr, scarf)
    h = CHAR[name]["height"] * scale
    return im.resize((int(SW * h), int(SH * h)), Image.LANCZOS)

# ---------- locations ----------

def _grad(d, box, top, bot):
    x0, y0, x1, y1 = box
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0 - 1)
        d.line([(x0, y), (x1, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))

def _tree(d, x, y, s=1.0, col=(58, 120, 66)):
    """A neem-style roadside tree."""
    d.line([(x, y), (x + 10 * s, y - 380 * s)], fill=(110, 82, 56), width=int(34 * s))
    for dx, dy, r in [(-120, -430, 150), (110, -440, 160), (0, -560, 180), (-40, -380, 120), (70, -360, 120)]:
        d.ellipse([x + (dx - r) * s, y + (dy - r) * s, x + (dx + r) * s, y + (dy + r) * s], fill=col, outline=OUT, width=4)

def location(name, W, H, seed=0):
    rnd = random.Random(seed)
    img = Image.new("RGB", (W, H)); d = ImageDraw.Draw(img)
    floor_y = int(H * 0.68)
    if name == "shop":   # Bablu's kirana counter: shelves of packets and jars, a toffee jar, a QR stand
        d.rectangle([0, 0, W, floor_y], fill=(232, 214, 170))
        d.rectangle([0, 0, W, int(H * 0.08)], fill=(150, 40, 40))                      # shop board strip, blank
        d.rectangle([int(W * 0.25), int(H * 0.015), int(W * 0.75), int(H * 0.065)], fill=(250, 220, 90), outline=OUT, width=5)
        pal = [(220, 60, 50), (240, 180, 40), (60, 140, 80), (60, 100, 180), (230, 120, 40), (150, 70, 150), (245, 245, 235)]
        for j, sy in enumerate([0.14, 0.25, 0.36, 0.47]):                             # shelves
            y = int(H * sy)
            d.rectangle([20, y + 150, W - 20, y + 175], fill=(120, 76, 44), outline=OUT, width=4)
            x = 40
            while x < W - 120:
                w = rnd.randint(55, 110); h = rnd.randint(80, 145); col = rnd.choice(pal)
                if rnd.random() < 0.3:   # glass jar
                    d.rounded_rectangle([x, y + 150 - h, x + w, y + 150], 18, fill=(205, 225, 230), outline=OUT, width=4)
                    d.rectangle([x + 8, y + 150 - h - 14, x + w - 8, y + 150 - h + 6], fill=col, outline=OUT, width=3)
                else:                    # packet or box
                    d.rectangle([x, y + 150 - h, x + w, y + 150], fill=col, outline=OUT, width=4)
                    d.rectangle([x + 10, y + 150 - h * 0.6, x + w - 10, y + 150 - h * 0.35], fill=(250, 245, 230))
                x += w + rnd.randint(10, 24)
        for i in range(9):                                                              # hanging sachet strip
            x = int(W * 0.04) + i * 34
            d.rectangle([x, int(H * 0.09), x + 28, int(H * 0.09) + 46], fill=pal[i % len(pal)], outline=OUT, width=2)
        d.rectangle([0, floor_y - 40, W, H], fill=(140, 92, 54))                       # counter
        d.rectangle([0, floor_y - 40, W, floor_y], fill=(170, 116, 70), outline=OUT, width=5)
        for i in range(5): d.line([(0, floor_y + 60 + i * 110), (W, floor_y + 60 + i * 110)], fill=(122, 80, 46), width=4)
        jx = int(W * 0.08)                                                              # toffee jar
        d.rounded_rectangle([jx, floor_y - 230, jx + 150, floor_y - 40], 30, fill=(215, 232, 236), outline=OUT, width=5)
        d.rectangle([jx + 15, floor_y - 260, jx + 135, floor_y - 225], fill=(200, 60, 50), outline=OUT, width=4)
        for _ in range(16):
            tx = rnd.randint(jx + 20, jx + 115); ty = rnd.randint(floor_y - 200, floor_y - 70)
            d.ellipse([tx, ty, tx + 22, ty + 16], fill=rnd.choice(pal))
        qx = int(W * 0.8)                                                               # UPI QR stand, no logo
        d.rectangle([qx, floor_y - 240, qx + 140, floor_y - 40], fill=(250, 250, 250), outline=OUT, width=5)
        for yy in range(5):
            for xx in range(5):
                if rnd.random() < 0.55:
                    d.rectangle([qx + 15 + xx * 22, floor_y - 220 + yy * 22, qx + 33 + xx * 22, floor_y - 202 + yy * 22], fill=(20, 20, 20))
    elif name == "kitchen":
        d.rectangle([0, 0, W, floor_y], fill=(236, 226, 200))
        for y in range(int(H * 0.30), floor_y, 70):
            for x in range(0, W, 70): d.rectangle([x, y, x + 70, y + 70], outline=(200, 190, 165), width=3)
        d.rectangle([60, int(H * 0.12), W - 60, int(H * 0.17)], fill=(120, 80, 50), outline=OUT, width=4)
        for i, col in enumerate([(220, 160, 60), (200, 70, 50), (90, 140, 80), (230, 200, 120), (150, 100, 60), (90, 90, 150)]):
            x = 90 + i * ((W - 180) // 6)
            d.rounded_rectangle([x, int(H * 0.12) - 110, x + 90, int(H * 0.12)], 12, fill=col, outline=OUT, width=4)
        d.rectangle([0, floor_y - 120, W, floor_y], fill=(80, 70, 66), outline=OUT, width=5)   # counter
        d.ellipse([W * 0.6, floor_y - 190, W * 0.85, floor_y - 120], fill=(70, 70, 75), outline=OUT, width=5)
        d.rectangle([0, floor_y, W, H], fill=(110, 100, 92))
    elif name == "tea_shop":
        _grad(d, (0, 0, W, floor_y), (250, 215, 150), (240, 180, 120))
        d.rectangle([0, 0, W, int(H * 0.10)], fill=(70, 110, 90))
        for i in range(0, W, 80): d.rectangle([i, int(H * 0.10), i + 40, int(H * 0.13)], fill=(230, 200, 80))
        d.rectangle([int(W * 0.06), int(H * 0.16), int(W * 0.5), int(H * 0.26)], fill=(250, 245, 230), outline=OUT, width=5)  # blank rate board
        for j in range(3): d.line([(int(W * 0.09), int(H * 0.18) + j * 45), (int(W * 0.46), int(H * 0.18) + j * 45)], fill=(180, 170, 150), width=8)
        d.rectangle([int(W * 0.55), floor_y - 300, W - 40, floor_y - 40], fill=(200, 230, 235), outline=OUT, width=5)  # glass case
        for j in range(2):
            for i in range(4):
                x = int(W * 0.58) + i * 95; y = floor_y - 270 + j * 120
                d.ellipse([x, y, x + 70, y + 60], fill=(214, 140, 50), outline=OUT, width=3)  # samosas
        d.rounded_rectangle([int(W * 0.12), floor_y - 190, int(W * 0.26), floor_y - 40], 20, fill=(190, 190, 195), outline=OUT, width=5)  # kettle
        d.rectangle([0, floor_y - 40, W, floor_y], fill=(110, 70, 40), outline=OUT, width=4)
        d.rectangle([0, floor_y, W, H], fill=(90, 80, 70))
    elif name == "road":
        _grad(d, (0, 0, W, int(H * 0.5)), (170, 190, 205), (215, 215, 205))
        for x in (int(W * 0.05), int(W * 0.9)): _tree(d, x, int(H * 0.52), 1.0)
        d.line([(int(W * 0.3), int(H * 0.08)), (int(W * 0.3), int(H * 0.52))], fill=(110, 110, 110), width=16)
        d.line([(0, int(H * 0.11)), (W, int(H * 0.09))], fill=(40, 40, 40), width=3)
        d.rectangle([int(W * 0.45), int(H * 0.16), int(W * 0.95), int(H * 0.30)], fill=(250, 250, 245), outline=OUT, width=5)  # flex board, blank
        d.rectangle([int(W * 0.47), int(H * 0.18), int(W * 0.6), int(H * 0.28)], fill=(240, 180, 90))
        d.line([(int(W * 0.55), int(H * 0.30)), (int(W * 0.55), int(H * 0.5))], fill=(90, 90, 90), width=10)
        d.line([(int(W * 0.85), int(H * 0.30)), (int(W * 0.85), int(H * 0.5))], fill=(90, 90, 90), width=10)
        d.rectangle([0, int(H * 0.5), W, H], fill=(105, 105, 110))
        for i in range(7):
            x = rnd.randint(-50, W - 150); y = rnd.randint(int(H * 0.55), H - 120); w = rnd.randint(140, 320)
            d.ellipse([x, y, x + w, y + w * 0.35], fill=(80, 70, 60), outline=OUT, width=4)
            d.ellipse([x + 15, y + 8, x + w - 15, y + w * 0.3], fill=(140, 160, 175))
    elif name == "living_room":
        d.rectangle([0, 0, W, floor_y], fill=(214, 222, 200))
        d.ellipse([int(W * 0.7), int(H * 0.08), int(W * 0.85), int(H * 0.16)], fill=(250, 250, 245), outline=OUT, width=5)
        d.line([(int(W * 0.775), int(H * 0.12)), (int(W * 0.775), int(H * 0.095))], fill=OUT, width=5)
        d.line([(int(W * 0.775), int(H * 0.12)), (int(W * 0.81), int(H * 0.12))], fill=OUT, width=5)
        d.rectangle([int(W * 0.1), int(H * 0.08), int(W * 0.25), int(H * 0.2)], fill=(250, 245, 235), outline=OUT, width=4)  # calendar
        d.rectangle([int(W * 0.1), int(H * 0.08), int(W * 0.25), int(H * 0.1)], fill=(200, 60, 50))
        d.rounded_rectangle([int(W * 0.05), floor_y - 260, int(W * 0.95), floor_y - 20], 40, fill=(160, 90, 60), outline=OUT, width=6)  # sofa
        d.rectangle([0, floor_y, W, H], fill=(196, 160, 120))
    elif name == "phone_chat":
        _grad(d, (0, 0, W, H), (40, 46, 60), (20, 22, 30))
        pw, ph = int(W * 0.78), int(H * 0.82)
        x0, y0 = (W - pw) // 2, int(H * 0.06)
        d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], 70, fill=(20, 20, 24), outline=(90, 90, 100), width=8)
        d.rounded_rectangle([x0 + 25, y0 + 25, x0 + pw - 25, y0 + ph - 25], 50, fill=(232, 222, 205))
        d.rectangle([x0 + 25, y0 + 25, x0 + pw - 25, y0 + 170], fill=(40, 120, 100))
        d.ellipse([x0 + 50, y0 + 60, x0 + 140, y0 + 150], fill=(230, 230, 230))
        y = y0 + 230
        for i in range(6):
            mine = rnd.random() < 0.35; w = rnd.randint(int(pw * 0.35), int(pw * 0.7)); h = rnd.randint(90, 170)
            x = x0 + pw - 60 - w if mine else x0 + 60
            d.rounded_rectangle([x, y, x + w, y + h], 26, fill=(210, 245, 200) if mine else (255, 255, 255))
            for j in range(h // 50):
                d.line([(x + 25, y + 35 + j * 45), (x + w - 25 - rnd.randint(0, 80), y + 35 + j * 45)], fill=(170, 170, 170), width=12)
            y += h + 35
            if y > y0 + ph - 200: break
    elif name == "video_call":
        _grad(d, (0, 0, W, H), (60, 60, 75), (30, 30, 40))
        d.rounded_rectangle([int(W * 0.06), int(H * 0.05), int(W * 0.94), int(H * 0.72)], 40, fill=(206, 222, 235), outline=(15, 15, 20), width=14)
        d.rectangle([int(W * 0.06) + 14, int(H * 0.05) + 14, int(W * 0.94) - 14, int(H * 0.25)], fill=(220, 230, 240))
        d.rectangle([int(W * 0.6), int(H * 0.09), int(W * 0.88), int(H * 0.26)], fill=(180, 200, 220), outline=OUT, width=5)
        for i in range(30):
            x = rnd.randint(int(W * 0.61), int(W * 0.87)); y = rnd.randint(int(H * 0.1), int(H * 0.25))
            d.ellipse([x, y, x + 8, y + 8], fill=(255, 255, 255))
        d.rounded_rectangle([int(W * 0.66), int(H * 0.55), int(W * 0.9), int(H * 0.69)], 20, fill=(150, 80, 50), outline=(255, 255, 255), width=6)  # self view
        for i, col in enumerate([(220, 60, 60), (80, 80, 90), (80, 80, 90)]):
            cx = int(W * 0.35) + i * 160; cy = int(H * 0.79)
            d.ellipse([cx - 55, cy - 55, cx + 55, cy + 55], fill=col)
    elif name == "wedding_hall":
        _grad(d, (0, 0, W, floor_y), (120, 40, 50), (170, 70, 70))
        for i in range(0, W, 90):
            for j in range(9): d.ellipse([i + 30, 40 + j * 70, i + 70, 80 + j * 70], fill=(250, 190, 60) if j % 2 else (255, 245, 240))
        d.rectangle([0, floor_y - 120, W, floor_y], fill=(230, 190, 120), outline=OUT, width=5)  # stage
        d.rectangle([0, floor_y, W, H], fill=(150, 40, 45))
        for j in range(4):
            for i in range(7):
                x = 40 + i * (W // 7); y = floor_y + 60 + j * 150
                d.rounded_rectangle([x, y, x + 110, y + 100], 14, fill=(240, 240, 240), outline=OUT, width=4)
    else:  # plain backdrop
        _grad(d, (0, 0, W, H), (245, 214, 160), (220, 150, 110))
    # soft dark band at the bottom for captions
    band = Image.new("L", (W, H), 0); bd = ImageDraw.Draw(band)
    for y in range(int(H * 0.70), H):
        bd.line([(0, y), (W, y)], fill=int(170 * (y - H * 0.70) / (H * 0.30)))
    img = Image.composite(Image.new("RGB", (W, H), (10, 10, 14)), img, band)
    return img

LOCATIONS = ["shop", "kitchen", "tea_shop", "road", "living_room", "phone_chat", "video_call", "wedding_hall"]
