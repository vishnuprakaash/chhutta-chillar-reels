"""Sample on a new story with the real pipeline parts. Never posts, never touches history. Stages: story, then pictures."""
import json, os, sys
from pathlib import Path
sys.path.insert(0, ".")
from reelbot import script_gen, tts, make, cover, topics, config
out = Path("sample/out"); out.mkdir(parents=True, exist_ok=True); day = "2027-01-03"
p = out / "script.json"
from reelbot import recency
for w, hi in (("demonetisation notes queue", "नोटबंदी कतार"), ("2000 rupee note withdrawal", "2000 नोट वापसी"), ("UPI fraud", "यूपीआई ठगी")):
    r = recency.check(w, "2027-01-02", hi); print("RECENCY", w, r["recency"], r["recency_note"], "|", r["latest"][:90])
if not p.exists():
    reel = script_gen.make_script(day)
    p.write_text(json.dumps(reel, ensure_ascii=False, indent=1), encoding="utf-8")
reel = json.loads(p.read_text(encoding="utf-8"))
if "timings" not in reel:
    _, reel["timings"] = tts.narrate(reel["scenes"], str(out))
    p.write_text(json.dumps(reel, ensure_ascii=False, indent=1), encoding="utf-8")
print("SOURCE", reel.get("glimpse_source")); print("NEED", reel["story_plan"]["need_to_know"], "| GLIMPSE", reel["glimpse_line"], "| PASS", reel["pass_on_line"])
for x in reel["scenes"]: print("SCENE", x["speaker"], x["line_hi"], "//", x["line_en"])
print("COVER", reel["cover"])
cover.build(reel, str(out), prev=topics.load()[-1])
if os.getenv("CF_API_TOKEN"):
    make.SPLIT_PICTURES = True
    make.animate(reel, reel["timings"], str(out / "narration.wav"), out, day)
    p.write_text(json.dumps(reel, ensure_ascii=False, indent=1), encoding="utf-8")
    print("LAYOUT", reel["layout"], reel.get("layout_note"))
