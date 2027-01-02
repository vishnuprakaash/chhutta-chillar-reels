"""Sample on a new story with the real pipeline parts. Never posts, never touches history. Stages: story, then pictures."""
import json, os, sys
from pathlib import Path
sys.path.insert(0, ".")
from reelbot import script_gen, tts, make, cover, topics, config
out = Path("sample/out"); out.mkdir(parents=True, exist_ok=True); day = "2027-01-03"
p = out / "script.json"
if not p.exists():
    reel = script_gen.make_script(day)
    p.write_text(json.dumps(reel, ensure_ascii=False, indent=1), encoding="utf-8")
reel = json.loads(p.read_text(encoding="utf-8"))
if "timings" not in reel:
    _, reel["timings"] = tts.narrate(reel["scenes"], str(out))
    p.write_text(json.dumps(reel, ensure_ascii=False, indent=1), encoding="utf-8")
cover.build(reel, str(out), prev=topics.load()[-1])
if os.getenv("CF_API_TOKEN"):
    make.SPLIT_PICTURES = True
    make.animate(reel, reel["timings"], str(out / "narration.wav"), out, day)
    p.write_text(json.dumps(reel, ensure_ascii=False, indent=1), encoding="utf-8")
    print("LAYOUT", reel["layout"], reel.get("layout_note"))
