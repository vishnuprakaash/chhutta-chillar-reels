"""Click-bait Instagram cover, drawn in code in the same style as the reel (free, no image APIs).
The script writer supplies headline, sticker, punch line, face and prop. Hindi text is shaped by libass (FFmpeg).
Everything important sits inside Instagram's 3:4 profile-grid crop (y 240 to 1680 of 1920)."""
import math, os, subprocess
from PIL import Image, ImageDraw
from . import puppets as P
from .config import WATERMARK, NARRATOR

W, H = 1080, 1920
GRID_TOP, GRID_BOT = 240, 1680
OUT = P.OUT
COVER_S = 0.2   # the cover is the last 0.2 s of the reel

def _esc(t):
    return (t or "").replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ").strip()

def _prop(d, kind, x, y):
    """Draw a simple prop centred at (x, y), outlined like the characters."""
    if kind == "phone":
        d.rounded_rectangle([x - 85, y - 160, x + 85, y + 160], 26, fill=(30, 30, 36), outline=OUT, width=7)
        d.rounded_rectangle([x - 68, y - 135, x + 68, y + 130], 14, fill=(120, 200, 230))
        for j in range(3):
            d.rounded_rectangle([x - 55, y - 110 + j * 70, x + 40 - j * 15, y - 70 + j * 70], 10, fill=(255, 255, 255))
    elif kind == "cash":
        for j in range(4):
            dx, dy = -30 + j * 18, -60 + j * 28
            d.rectangle([x - 150 + dx, y - 70 + dy, x + 150 + dx, y + 70 + dy], fill=(150, 200, 140), outline=OUT, width=6)
            d.ellipse([x - 40 + dx, y - 40 + dy, x + 40 + dx, y + 40 + dy], fill=(120, 175, 115), outline=OUT, width=4)
    elif kind == "coins":
        for j in range(7):
            d.ellipse([x - 90, y + 110 - j * 34, x + 90, y + 160 - j * 34], fill=(235, 190, 70), outline=OUT, width=6)
        d.ellipse([x + 50, y + 60, x + 170, y + 180], fill=(215, 215, 220), outline=OUT, width=6)
    elif kind == "form":
        pts = [(x - 120, y - 170), (x + 130, y - 150), (x + 110, y + 180), (x - 140, y + 160)]
        d.polygon(pts, fill=(250, 248, 240))
        d.line(pts + [pts[0]], fill=OUT, width=6)
        for j in range(6):
            d.line([(x - 100, y - 110 + j * 45), (x + 90, y - 95 + j * 45)], fill=(160, 160, 170), width=8)
        d.ellipse([x + 20, y + 90, x + 100, y + 150], outline=(200, 40, 40), width=8)   # rubber stamp
    elif kind == "toffee":
        d.rounded_rectangle([x - 110, y - 120, x + 110, y + 170], 40, fill=(215, 232, 236), outline=OUT, width=7)
        d.rectangle([x - 90, y - 160, x + 90, y - 115], fill=(200, 60, 50), outline=OUT, width=6)
        cols = [(220, 60, 50), (240, 180, 40), (60, 140, 80), (60, 100, 180), (150, 70, 150)]
        for j in range(14):
            tx = x - 80 + (j * 37) % 160; ty = y - 80 + (j * 53) % 220
            d.ellipse([tx, ty, tx + 34, ty + 24], fill=cols[j % len(cols)], outline=OUT, width=2)
    elif kind == "gift":
        d.rectangle([x - 130, y - 90, x + 130, y + 160], fill=(200, 60, 80), outline=OUT, width=7)
        d.rectangle([x - 145, y - 140, x + 145, y - 80], fill=(220, 80, 100), outline=OUT, width=7)
        d.rectangle([x - 22, y - 140, x + 22, y + 160], fill=(250, 210, 80), outline=OUT, width=5)
        d.ellipse([x - 90, y - 200, x - 5, y - 135], outline=(250, 210, 80), width=14)
        d.ellipse([x + 5, y - 200, x + 90, y - 135], outline=(250, 210, 80), width=14)

def _burst(d, cx, cy, r, col, n=32, inner=0.8):
    pts = []
    for i in range(n):
        a = math.pi * 2 * i / n
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    d.polygon(pts, fill=col)
    d.line(pts + [pts[0]], fill=OUT, width=7)

# bold background colours (dark centre ray, light ray), rotated by date so the grid stays varied
BGS = [((178, 24, 38), (214, 48, 52)), ((22, 64, 150), (40, 96, 196)), ((92, 30, 140), (124, 54, 178)),
       ((8, 112, 104), (20, 146, 132)), ((206, 92, 10), (236, 122, 26)), ((24, 24, 30), (52, 52, 64))]
LAYOUTS = ["closeup", "versus", "reveal"]
FACES = ["angry", "crying", "smug", "confused", "shocked", "excited", "annoyed"]

def _background(seed):
    dark, light = BGS[seed % len(BGS)]
    img = Image.new("RGB", (W, H), dark)
    d = ImageDraw.Draw(img)
    cx, cy, n = W // 2, 1000, 28
    for i in range(0, n, 2):                       # sunburst rays from behind the face
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        d.polygon([(cx, cy), (cx + math.cos(a0) * 2600, cy + math.sin(a0) * 2600),
                   (cx + math.cos(a1) * 2600, cy + math.sin(a1) * 2600)], fill=light)
    vig = Image.new("L", (W, H), 0); vd = ImageDraw.Draw(vig)  # darker edges so the middle pops
    for r in range(0, 1300, 20):
        vd.ellipse([cx - 1300 + r, cy - 1500 + r, cx + 1300 - r, cy + 1500 - r], fill=max(0, 150 - r // 7))
    img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, vig)
    return img

def _prop_img(kind, scale):
    lay = Image.new("RGBA", (500, 500), (0, 0, 0, 0))
    _prop(ImageDraw.Draw(lay), kind, 250, 250)
    return lay.resize((int(500 * scale), int(500 * scale)), Image.LANCZOS)

def _circle(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(20, 20, 20), width=22)
    d.ellipse([cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4], outline=(255, 40, 40), width=14)

def _arrow(d, x0, y0, x1, y1):
    """Thick red arrow from (x0, y0) pointing at (x1, y1)."""
    ang = math.atan2(y1 - y0, x1 - x0); L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = math.cos(ang), math.sin(ang); px, py = -uy, ux
    sw, hw, hl = 26, 70, 95
    bx, by = x1 - ux * hl, y1 - uy * hl
    pts = [(x0 + px * sw, y0 + py * sw), (bx + px * sw, by + py * sw), (bx + px * hw, by + py * hw), (x1, y1),
           (bx - px * hw, by - py * hw), (bx - px * sw, by - py * sw), (x0 - px * sw, y0 - py * sw)]
    d.polygon(pts, fill=(255, 40, 40))
    d.line(pts + [pts[0]], fill=(20, 20, 20), width=8)

def _paste_char(img, name, face, scale, head_x, head_y, flip=False):
    spr = P.sprite(name, 2 if face in ("shocked", "excited", "crying") else 0, "open", face, scale)
    if flip:
        spr = spr.transpose(Image.FLIP_LEFT_RIGHT)
    hy = int(spr.height * 330 / 1400)
    img.paste(spr, (int(head_x - spr.width / 2), int(head_y - hy)), spr)
    return spr

def _pick(c, hist_prev, layouts=LAYOUTS):
    layout = c.get("layout") if c.get("layout") in layouts else layouts[0]
    face = c.get("face") if c.get("face") in FACES else "shocked"
    if hist_prev:   # never the same layout or face two covers in a row
        if layout == hist_prev.get("cover_layout"):
            layout = layouts[(layouts.index(layout) + 1) % len(layouts)]
        if face == hist_prev.get("cover_face"):
            face = FACES[(FACES.index(face) + 1) % len(FACES)]
    return layout, face

def reel_cast(reel):
    """The characters seen in the reel, in order of appearance."""
    return list(dict.fromkeys([c["name"] for s in reel.get("scenes", []) for c in s.get("characters", []) if c.get("name") in P.CHAR]
                              + [s["speaker"] for s in reel.get("scenes", []) if s.get("speaker") in P.CHAR]))

def build(reel, out_dir, prev=None):
    """prev: the previous history entry (to avoid repeating its layout and face)."""
    c = reel.get("cover") or {}
    cast = reel_cast(reel) or [NARRATOR]        # the cover shows only characters who are in the reel
    who = c.get("character") if c.get("character") in cast else (NARRATOR if NARRATOR in cast else cast[0])
    others = [n for n in cast if n != who]
    layout, face = _pick(c, prev, LAYOUTS if others else [x for x in LAYOUTS if x != "versus"])
    co = c.get("co_star") if c.get("co_star") in others else (others[0] if others else who)
    co_face = c.get("co_star_face") if c.get("co_star_face") in P.EXPRESSIONS else "smug"
    if co_face == face:
        co_face = "smug" if face != "smug" else "angry"
    prop = c.get("prop") if c.get("prop") in ("phone", "cash", "coins", "form", "toffee", "gift") else None
    seed = sum(map(ord, reel.get("date", ""))) + LAYOUTS.index(layout)
    img = _background(seed)
    d = ImageDraw.Draw(img)
    sticker = _esc(c.get("sticker"))
    st_pos = None
    if layout == "closeup":
        if prop:
            pi = _prop_img(prop, 1.0); img.paste(pi, (230 - pi.width // 2, 1290 - pi.height // 2), pi)
            d = ImageDraw.Draw(img); _circle(d, 230, 1290, 210)
        _paste_char(img, who, face, 2.5, 690, 960)
        d = ImageDraw.Draw(img)
        if prop:
            _arrow(d, 470, 860, 330, 1110)
        st_pos = (225, 760)
    elif layout == "versus":
        _paste_char(img, who, face, 1.4, 265, 950)
        _paste_char(img, co, co_face, 1.4, 815, 950, flip=True)
        d = ImageDraw.Draw(img)
        _burst(d, 540, 1210, 115, (255, 255, 255), n=20, inner=0.72)
        st_pos = (540, 560)
    else:  # reveal
        _paste_char(img, who, face, 1.6, 300, 900)
        if prop:
            pi = _prop_img(prop, 1.45); img.paste(pi, (790 - pi.width // 2, 1160 - pi.height // 2), pi)
            d = ImageDraw.Draw(img); _circle(d, 790, 1160, 290)
            _arrow(d, 540, 820, 640, 950)
        d = ImageDraw.Draw(img)
        st_pos = (880, 640)
    if sticker:
        _burst(d, st_pos[0], st_pos[1], 135 if layout == "versus" else 165, (255, 214, 0), n=24, inner=0.82)
    bg = f"{out_dir}/cover_bg.png"
    img.save(bg)

    headline = _esc(c.get("headline") or reel.get("caption_hi", ""))
    hl = _esc(c.get("highlight"))
    if hl and hl in headline:   # one word in yellow
        headline = headline.replace(hl, "{\\c&H00D7FF&}" + hl + "{\\c&HFFFFFF&}", 1)
    punch = _esc(c.get("punch_line"))
    ev = [f"Dialogue: 1,0:00:00.00,0:00:10.00,Head,,0,0,0,,{headline}"]
    if layout == "versus":
        ev.append("Dialogue: 2,0:00:00.00,0:00:10.00,Vs,,0,0,0,,{\\pos(540,1210)}बनाम")
    if sticker:
        size = 88 if len(sticker) <= 6 else (72 if len(sticker) <= 9 else 60)
        ev.append(f"Dialogue: 2,0:00:00.00,0:00:10.00,Sticker,,0,0,0,,{{\\pos({st_pos[0]},{st_pos[1]})\\frz10\\fs{size}}}{sticker}")
    if punch:
        ev.append(f"Dialogue: 1,0:00:00.00,0:00:10.00,Punch,,0,0,0,,{punch}")
    if WATERMARK:
        ev.append(f"Dialogue: 3,0:00:00.00,0:00:10.00,Mark,,0,0,0,,{WATERMARK}")
    ass = f"{out_dir}/cover.ass"
    with open(ass, "w", encoding="utf-8") as f:
        f.write(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Head,Noto Sans Devanagari,124,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,0,0,1,11,7,8,50,50,{GRID_TOP + 20},1
Style: Sticker,Noto Sans Devanagari,84,&H00101010,&H00101010,&H00FFFFFF,&H00000000,1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Vs,Noto Sans Devanagari,66,&H00101010,&H00101010,&H00FFFFFF,&H00000000,1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Punch,Noto Sans Devanagari,76,&H00FFFFFF,&H00FFFFFF,&H001A1A1A,&H001A1A1A,1,0,0,0,100,100,0,0,3,20,0,2,60,60,{H - GRID_BOT + 30},1
Style: Mark,DejaVu Sans,44,&H30FFFFFF,&H30FFFFFF,&H90000000,&H00000000,1,0,0,0,100,100,0,0,1,3,0,9,40,40,100,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n")
    out = f"{out_dir}/cover.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", bg, "-vf", f"ass={ass}",
                    "-frames:v", "1", "-q:v", "2", out], check=True)
    reel["cover_used"] = {"layout": layout, "face": face}
    return out

def append_to_reel(reel_mp4, cover_jpg):
    """Add the cover as the last 0.2 s of the reel (silent), so Instagram can use that frame as the cover.
    Returns thumb_offset in milliseconds: the middle of the cover segment."""
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", reel_mp4],
                               capture_output=True, text=True, check=True).stdout.strip())
    tmp = reel_mp4.replace(".mp4", "_c.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", reel_mp4, "-loop", "1", "-framerate", "30", "-t", str(COVER_S), "-i", cover_jpg,
                    "-filter_complex",
                    "[0:v]setsar=1,fps=30,format=yuv420p[v];[1:v]scale=1080:1920,setsar=1,fps=30,format=yuv420p[c];"
                    f"[v][c]concat=n=2:v=1:a=0[outv];[0:a]apad=pad_dur={COVER_S}[outa]",
                    "-map", "[outv]", "-map", "[outa]",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-profile:v", "high", "-level", "4.1", "-g", "60", "-keyint_min", "60",
                    "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, reel_mp4)
    return int((dur + COVER_S / 2) * 1000)
