"""Click-bait Instagram cover: the reel's own set and narrator, shocked, with a big Devanagari
hook title and the watermark. Free: PIL for the picture, libass (FFmpeg) for correctly shaped Hindi text."""
import subprocess
from PIL import Image
from . import puppets as P
from .config import WATERMARK, NARRATOR

W, H = 1080, 1920

def _ass_escape(t):
    return t.replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ")

def build(reel, out_dir):
    first = reel["scenes"][0]
    loc = first.get("location", "shop")
    if loc in ("phone_chat", "video_call"):
        loc = "shop"
    img = P.location(loc, W, H, seed=99)
    spr = P.sprite(NARRATOR, 2, "open", "shocked", 1.35)
    img.paste(spr, ((W - spr.width) // 2, H - spr.height + int(spr.height * 0.27)), spr)
    bg = f"{out_dir}/cover_bg.png"
    img.save(bg)

    title = _ass_escape(reel.get("cover_text_hi") or reel.get("caption_hi", ""))
    ass = f"{out_dir}/cover.ass"
    with open(ass, "w", encoding="utf-8") as f:
        f.write(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Noto Sans Devanagari,132,&H00101010,&H00101010,&H0030D8FF,&H00000000,1,0,0,0,100,100,0,-2,3,26,0,8,70,70,250,1
Style: Mark,DejaVu Sans,44,&H30FFFFFF,&H30FFFFFF,&H90000000,&H00000000,1,0,0,0,100,100,0,0,1,3,0,9,40,40,100,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 1,0:00:00.00,0:00:10.00,Title,,0,0,0,,{title}
""" + (f"Dialogue: 2,0:00:00.00,0:00:10.00,Mark,,0,0,0,,{WATERMARK}\n" if WATERMARK else ""))
    out = f"{out_dir}/cover.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", bg, "-vf", f"ass={ass}",
                    "-frames:v", "1", "-q:v", "2", out], check=True)
    return out
