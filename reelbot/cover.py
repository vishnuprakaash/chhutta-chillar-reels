"""Click-bait Instagram cover, drawn in code in the same style as the reel (free, no image APIs).
The script writer supplies headline, sticker, punch line, face and prop. Hindi text is shaped by libass (FFmpeg).
Everything important sits inside Instagram's 3:4 profile-grid crop (y 240 to 1680 of 1920)."""
import math, os, subprocess
from PIL import ImageDraw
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

def _burst(d, cx, cy, r, col):
    pts = []
    for i in range(32):
        a = math.pi * 2 * i / 32
        rr = r if i % 2 == 0 else r * 0.8
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    d.polygon(pts, fill=col)
    d.line(pts + [pts[0]], fill=OUT, width=7)

def build(reel, out_dir):
    c = reel.get("cover") or {}
    who = c.get("character") if c.get("character") in P.CHAR else NARRATOR
    face = c.get("face") if c.get("face") in P.EXPRESSIONS else "shocked"
    loc = reel["scenes"][0].get("location", "shop")
    if loc in ("phone_chat", "video_call"):
        loc = "shop"
    img = P.location(loc, W, H, seed=99)
    # character: face centred in the grid crop, a little left so the prop fits on the right
    spr = P.sprite(who, 2 if face in ("shocked", "excited") else 0, "open", face, 1.25)
    head_cy = int(spr.height * 330 / 1400)
    img.paste(spr, (int(W * 0.46 - spr.width / 2), 930 - head_cy), spr)
    d = ImageDraw.Draw(img)
    if c.get("prop") and c["prop"] != "none":
        _prop(d, c["prop"], int(W * 0.8), 1270)
    sticker = _esc(c.get("sticker"))
    if sticker:
        _burst(d, 205, 1250, 175, (225, 50, 45))
    bg = f"{out_dir}/cover_bg.png"
    img.save(bg)

    headline = _esc(c.get("headline") or reel.get("cover_text_hi") or reel.get("caption_hi", ""))
    punch = _esc(c.get("punch_line"))
    ev = [f"Dialogue: 1,0:00:00.00,0:00:10.00,Head,,0,0,0,,{headline}"]
    if sticker:
        size = 100 if len(sticker) <= 6 else (80 if len(sticker) <= 8 else 62)
        ev.append(f"Dialogue: 2,0:00:00.00,0:00:10.00,Sticker,,0,0,0,,{{\\pos(205,1250)\\frz12\\fs{size}}}{sticker}")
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
Style: Head,Noto Sans Devanagari,124,&H00101010,&H00101010,&H0030D8FF,&H00000000,1,0,0,0,100,100,0,-2,3,24,0,8,60,60,{GRID_TOP + 30},1
Style: Sticker,Noto Sans Devanagari,92,&H00FFFFFF,&H00FFFFFF,&H00101010,&H00000000,1,0,0,0,100,100,0,0,1,6,0,5,0,0,0,1
Style: Punch,Noto Sans Devanagari,76,&H00FFFFFF,&H00FFFFFF,&H00141414,&H00141414,1,0,0,0,100,100,0,0,3,20,0,2,60,60,{H - GRID_BOT + 40},1
Style: Mark,DejaVu Sans,44,&H30FFFFFF,&H30FFFFFF,&H90000000,&H00000000,1,0,0,0,100,100,0,0,1,3,0,9,40,40,100,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n")
    out = f"{out_dir}/cover.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", bg, "-vf", f"ass={ass}",
                    "-frames:v", "1", "-q:v", "2", out], check=True)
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
