"""Send each reel (video + caption) to Vishnu's private Telegram bot chat. Free Telegram Bot API."""
import os, time, requests

API = "https://api.telegram.org/bot{key}/{method}"

def _call(method, tries=5, **kw):
    """Retries dropped connections (a big video upload can get 'Connection reset by peer'), rewinding any file first."""
    for n in range(tries):
        try:
            for f in (kw.get("files") or {}).values():
                f[1].seek(0)
            r = requests.post(API.format(key=os.environ["TG_BOT_KEY"], method=method), timeout=300, **kw)
            break
        except (requests.ConnectionError, requests.Timeout) as e:
            if n == tries - 1:
                raise
            print(f"Telegram {method}: {e}; retrying in {10 * (n + 1)} s")
            time.sleep(10 * (n + 1))
    j = r.json()
    if not j.get("ok"):
        raise RuntimeError(f"Telegram {method} failed: {j.get('description')}")
    return j["result"]

def chat_id():
    """Where reels go: the TG_CHAT_ID secret (Vishnu's personal Telegram user id).
    Never looked up through getUpdates, because the same account runs several bots."""
    cid = os.getenv("TG_CHAT_ID", "").strip()
    if not cid:
        raise RuntimeError("TG_CHAT_ID is not set. Add your personal Telegram user id as the TG_CHAT_ID secret, "
                           "and press Start once in the bot's chat so it is allowed to message you.")
    return cid

def send_cover(cover_path):
    with open(cover_path, "rb") as f:
        return _call("sendPhoto", data={"chat_id": chat_id()}, files={"photo": ("cover.jpg", f, "image/jpeg")}).get("message_id")

BANK_NOTE = "Ranking was unavailable, this is a saved runner-up.\n\n"

def preview_caption(caption, script_path):
    """Telegram copy of the caption, marked when the topic came from the fallback bank (Instagram's caption is unchanged)."""
    try:
        import json
        bank = json.load(open(script_path, encoding="utf-8")).get("topic_source") == "bank"
    except Exception:
        bank = False
    return BANK_NOTE + caption if bank else caption

def send_reel(video_path, caption, cover_path=None):
    """Cover image first (if there is one), then the video with the caption."""
    if cover_path and os.path.exists(cover_path):
        send_cover(cover_path)
    cap = caption if len(caption) <= 1024 else caption[:1020] + "..."
    with open(video_path, "rb") as f:
        msg = _call("sendVideo", data={"chat_id": chat_id(), "caption": cap, "supports_streaming": "true",
                                       "width": 1080, "height": 1920}, files={"video": ("reel.mp4", f, "video/mp4")})
    return msg.get("message_id")

if __name__ == "__main__":  # python -m reelbot.telegram  (REEL_TAG=YYYY-MM-DD resends that reel)
    tag = os.getenv("REEL_TAG", "").strip()
    if tag:
        import subprocess, tempfile
        from .post import prepare_for_instagram
        d = tempfile.mkdtemp()
        subprocess.run(["gh", "release", "download", f"reel-{tag}", "--dir", d, "--pattern", "reel.mp4",
                        "--pattern", "caption.txt", "--pattern", "script.json"], check=True)
        subprocess.run(["gh", "release", "download", f"reel-{tag}", "--dir", d, "--pattern", "cover.jpg"])  # older reels have none
        prepare_for_instagram(d)
        print("Sent reel", tag, "as message", send_reel(f"{d}/reel.mp4", preview_caption(open(f"{d}/caption.txt", encoding="utf-8").read(), f"{d}/script.json"), f"{d}/cover.jpg"))
    else:
        cid = chat_id()
        _call("sendMessage", data={"chat_id": cid, "text": "Chhutta Chillar bot connected. Daily reels will arrive here at 7:30 AM."})
        print("Test message sent to", cid)
