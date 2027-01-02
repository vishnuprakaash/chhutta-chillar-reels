"""Daily job: script -> voice (first) -> frames -> animated reel. Writes out/<date>/."""
import json, os, sys, datetime, zoneinfo
from pathlib import Path
from .config import DATA, ROOT, TZ, WATERMARK, SPLIT_PICTURES
from . import script_gen, tts, video, topics, cover, cartoon

def caption_for(reel):
    seen, tags = set(), []
    for h in [*reel["hashtags"], "ChhuttaChillar", "Hindi"]:
        h = h.lstrip("#")
        if h.lower() not in seen:
            seen.add(h.lower()); tags.append("#" + h)
    tags = " ".join(tags)
    return (f"{reel['caption_hi']}\n{reel['caption_en']}\n\n"
            f"Satire, not news.\n\n{tags}")

def animate(reel, timings, narration, out, today):
    """Supplied footage on top if there is any; else cartoon pictures of the story (when turned on); else, or if the pictures
    fail for any reason, the normal full screen."""
    args = (reel["scenes"], timings, narration, str(out / "reel.mp4"), str(out / "build"))
    if reel.get("footage"):
        reel["layout"] = "footage"
        return video.build(*args, date=today, footage=str(ROOT / reel["footage"]))
    if SPLIT_PICTURES:
        try:
            captions = [(i, *c) for i, (sc, (s, e)) in enumerate(zip(reel["scenes"], timings)) for c in video._chunks(sc["line_hi"], s, e)]
            mp4 = video.build(*args, date=today, top=cartoon.build(reel, captions))
            reel["layout"] = "pictures"
            return mp4
        except Exception as e:
            reel["layout_note"] = f"Pictures failed, so this reel is full screen: {str(e)[:200]}"
            print("::warning::" + reel["layout_note"])
    reel["layout"] = "full"
    return video.build(*args, date=today)

def main():
    today = os.getenv("REEL_DATE") or datetime.datetime.now(zoneinfo.ZoneInfo(TZ)).date().isoformat()
    if any(e["date"] == today and e.get("posted") for e in topics.load()):
        print(f"{today} is already marked posted (posted by hand); no reel to make today.")
        return
    timed = os.getenv("GITHUB_EVENT_NAME") == "schedule" or os.getenv("SCHEDULED", "").lower() == "true"
    if timed and any(e["date"] == today for e in topics.load()):
        print(f"A reel for {today} is already made; this timed run keeps it.")
        return
    out = Path(os.getenv("OUT_DIR", "out")) / today
    out.mkdir(parents=True, exist_ok=True)

    print("1/3 Script")
    reel = script_gen.make_script(today)
    reel["watermarked"] = bool(WATERMARK)
    (out / "script.json").write_text(json.dumps(reel, ensure_ascii=False, indent=2), encoding="utf-8")
    print("   Topic:", reel["topic"])

    print("2/3 Voice (audio first)")
    narration, timings = tts.narrate(reel["scenes"], str(out))

    print("3/3 Animate (code-drawn characters, lip sync from the voice)")
    mp4 = animate(reel, timings, narration, out, today)

    print("Cover image (also added as the last 0.2 s of the reel, used as the Instagram cover)")
    prev = sorted((e for e in topics.load() if e["date"] < today), key=lambda e: e["date"])
    cover.build(reel, str(out), prev=prev[-1] if prev else None)
    reel["thumb_offset_ms"] = cover.append_to_reel(mp4, str(out / "cover.jpg"))
    (out / "script.json").write_text(json.dumps(reel, ensure_ascii=False, indent=2), encoding="utf-8")

    caption = caption_for(reel)
    (out / "caption.txt").write_text(caption, encoding="utf-8")
    # a re-run replaces the day's unposted entry; a posted entry for the date always stays in the used-topics log
    hist = [e for e in topics.load() if e["date"] != today or e.get("posted")]
    rk = reel.get("topic_ranking") or []
    hist.append({"date": today, "topic": reel["topic"], "pillar": reel["pillar"],
                 "viral_score": rk[0]["viral_score"] if rk else None, "posted": False, "instagram": "",
                 **({"note": "Saved runner-up (ranking unavailable)"} if reel.get("topic_source") == "bank" else {}),
                 **({"note": "Topic requested by Vishnu"} if reel.get("topic_source") == "requested" else {}),
                 **({"pass_on_line": reel["pass_on_line"]} if reel.get("pass_on_line") else {}),
                 "cover_layout": reel.get("cover_used", {}).get("layout"), "cover_face": reel.get("cover_used", {}).get("face")})
    topics.save(hist[-365:])
    print("Done:", mp4, f"{timings[-1][1]:.1f}s")

if __name__ == "__main__":
    main()
