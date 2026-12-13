"""Redraw the cover of an already-made reel (e.g. after a cover design change) and swap it into the release:
the old last 0.2 s cover is cut off, the new cover is appended, thumb_offset is updated.
COVER_JSON (optional) overrides the cover fields, e.g. {"layout": "closeup", "face": "smug", ...}."""
import json, os, subprocess, tempfile
from . import cover, topics

def main():
    tag = os.environ["REEL_TAG"].strip()
    d = tempfile.mkdtemp()
    subprocess.run(["gh", "release", "download", f"reel-{tag}", "--dir", d, "--pattern", "reel.mp4", "--pattern", "script.json"], check=True)
    r = json.load(open(f"{d}/script.json", encoding="utf-8"))
    if os.getenv("COVER_JSON", "").strip():
        r["cover"] = {**(r.get("cover") or {}), **json.loads(os.environ["COVER_JSON"])}
    if r.get("thumb_offset_ms"):   # cut the old cover frames off the end
        keep = (r["thumb_offset_ms"] - int(cover.COVER_S * 500)) / 1000
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f"{d}/reel.mp4", "-t", f"{keep:.3f}", "-c:v", "libx264", "-preset", "medium",
                        "-crf", "20", "-profile:v", "high", "-level", "4.1", "-g", "60", "-keyint_min", "60",
                        "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", f"{d}/cut.mp4"], check=True)
        os.replace(f"{d}/cut.mp4", f"{d}/reel.mp4")
    prev = sorted((e for e in topics.load() if e["date"] < tag), key=lambda e: e["date"])
    cover.build(r, d, prev=prev[-1] if prev else None)
    r["thumb_offset_ms"] = cover.append_to_reel(f"{d}/reel.mp4", f"{d}/cover.jpg")
    json.dump(r, open(f"{d}/script.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    hist = topics.load()
    for e in hist:
        if e["date"] == tag:
            e["cover_layout"], e["cover_face"] = r["cover_used"]["layout"], r["cover_used"]["face"]
    topics.save(hist)
    subprocess.run(["gh", "release", "upload", f"reel-{tag}", f"{d}/reel.mp4", f"{d}/cover.jpg", f"{d}/script.json", "--clobber"], check=True)
    print("New cover for", tag, r["cover_used"])

if __name__ == "__main__":
    main()
