"""Posts every open, approved reel issue. Run by the 7:30 AM IST schedule or when an issue is labelled."""
import datetime, json, os, subprocess, sys, zoneinfo, tempfile, glob
from .instagram import post_reel
from . import topics, telegram

def gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True).stdout

IG_ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-profile:v", "high", "-level", "4.1",
          "-pix_fmt", "yuv420p", "-r", "30", "-g", "60", "-keyint_min", "60", "-sc_threshold", "0",
          "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart"]

def release_missing(tag):
    """True only when GitHub says the reel's release is gone (cleanup deletes unposted media after 7 days)."""
    r = subprocess.run(["gh", "release", "view", f"reel-{tag}"], capture_output=True, text=True)
    return r.returncode != 0 and "release not found" in r.stderr.lower()

def prepare_for_instagram(d):
    """Re-encode to Instagram's Reel spec (128k stereo audio, 2 s keyframes) and add the watermark if missing."""
    from .config import WATERMARK
    try:
        done = json.load(open(f"{d}/script.json", encoding="utf-8")).get("watermarked", False)
    except Exception:
        done = False
    vf = "format=yuv420p"
    if WATERMARK and not done:
        font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        vf = (f"drawtext=fontfile={font}:text='{WATERMARK}':fontsize=40:fontcolor=white@0.75:"
              f"borderw=3:bordercolor=black@0.45:x=w-tw-40:y=120,format=yuv420p")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f"{d}/reel.mp4", "-vf", vf, *IG_ENC, f"{d}/wm.mp4"], check=True)
    os.replace(f"{d}/wm.mp4", f"{d}/reel.mp4")
    print("Prepared for Instagram" + (" (watermark added)" if WATERMARK and not done else ""))

def instagram_connected():
    return bool(os.getenv("IG_USER_ID", "").strip() and os.getenv("IG_ACCESS_TOKEN", "").strip())

def sent_to_telegram(number):
    return "Sent to Telegram." in gh("issue", "view", str(number), "--json", "comments",
                                     "--jq", "[.comments[].body] | join(\"\\n\")")

def main():
    now = datetime.datetime.now(zoneinfo.ZoneInfo("Asia/Kolkata"))
    if os.getenv("GITHUB_EVENT_NAME") == "issues" and (now.hour, now.minute) < (7, 30):
        print("Approved early; the 7:30 AM IST run will post it.")
        return
    issues = json.loads(gh("issue", "list", "--label", "approved", "--label", "reel", "--state", "open",
                           "--json", "number,title"))
    if not issues:
        print("Nothing approved to post.")
        return
    failed = []
    ig_ready = instagram_connected()
    # newest first, so today's reel never waits behind older ones still queued for Instagram
    for iss in sorted(issues, key=lambda x: x["number"], reverse=True):
        tag = iss["title"].split()[-1]          # "Reel for 2026-12-12" -> 2026-12-12
        if tag > now.date().isoformat():
            print(f"{tag} is made ahead of time; it posts on its own day.")
            continue
        if any(e["date"] == tag and e.get("posted") for e in topics.load()):
            print(f"{tag} is already marked posted (posted by hand?); closing without posting.")
            gh("issue", "close", str(iss["number"]), "--comment", "Already marked posted, so it was not auto-posted.")
            continue
        if release_missing(tag):
            print(f"{tag}: the reel's files were already cleaned up; closing without posting.")
            gh("issue", "close", str(iss["number"]), "--comment",
               "This reel was never posted to Instagram and its files have been cleaned up, so it left the queue.")
            continue
        sent_before = sent_to_telegram(iss["number"])
        if not ig_ready and sent_before:
            print(f"{tag}: already on Telegram, waiting for Instagram to be connected.")
            continue                     # nothing to do yet, so don't spend a minute re-encoding it
        try:
            d = tempfile.mkdtemp()
            gh("release", "download", f"reel-{tag}", "--dir", d, "--pattern", "reel.mp4", "--pattern", "caption.txt",
               "--pattern", "script.json")
            subprocess.run(["gh", "release", "download", f"reel-{tag}", "--dir", d, "--pattern", "cover.jpg"])  # older reels have none
            caption = open(f"{d}/caption.txt", encoding="utf-8").read()
            prepare_for_instagram(d)
        except Exception as e:
            print(f"{tag}: could not prepare the reel: {e}")
            failed.append(e)             # one broken reel never blocks the others
            continue
        print(f"Posting {tag}...")
        notes, ig_error = [], None
        try:
            if not ig_ready:
                raise RuntimeError("Instagram is not connected yet (IG_USER_ID / IG_ACCESS_TOKEN secrets are empty)")
            thumb = json.load(open(f"{d}/script.json", encoding="utf-8")).get("thumb_offset_ms")   # the cover frame at the end
            media_id, link = post_reel(f"{d}/reel.mp4", caption, thumb_offset=thumb)
            notes.append(f"Posted to Instagram: {link}")
            topics.mark_posted(tag, link)
            print("Instagram:", link)
        except Exception as e:
            ig_error = e
            notes.append(f"Instagram post failed: {e}")
        if sent_before:
            print("Telegram: already sent on an earlier run, not sending again")
        elif os.getenv("TG_BOT_KEY"):
            try:
                telegram.send_reel(f"{d}/reel.mp4", telegram.preview_caption(caption, f"{d}/script.json"), f"{d}/cover.jpg")
                notes.append("Sent to Telegram.")
                print("Telegram: sent")
            except Exception as e:
                notes.append(f"Telegram failed: {e}")
                print("Telegram failed:", e)
        gh("issue", "comment", str(iss["number"]), "--body", "\n".join(notes))
        if ig_error:
            failed.append(ig_error)      # keep going so a stuck older reel never blocks today's
            continue
        gh("issue", "close", str(iss["number"]))
    if failed:
        raise failed[0]

if __name__ == "__main__":
    main()
