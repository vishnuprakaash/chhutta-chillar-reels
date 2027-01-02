"""Fact-check test, no voice, never posts: the saved script with a glimpse that overstates a proposal, then one new story."""
import json, os, sys
from pathlib import Path
sys.path.insert(0, ".")
from reelbot import script_gen as S
def show(r):
    print("GLIMPSE", r.get("glimpse_line"), "| STATUS", r.get("glimpse_status"), "| SOURCE", r.get("glimpse_source"))
    print("SCENE1", r["scenes"][0]["line_hi"]); print("SCENE2", r["scenes"][1]["line_hi"]); print("COVER", r["cover"]["headline"], "/", r["cover"]["sticker"], "/", r["cover"]["punch_line"]); print("CHANGES", r["fact_check"])
r = json.load(open("sample/challan.json", encoding="utf-8")); last = r["scenes"].pop()
r = S.exact_glimpse(S.fact_check(r, r["research_notes"]), r["research_notes"]); print("OLD STORY"); show(r)
r = S.make_script("2027-01-03"); print("NEW STORY", r["topic"]); show(r)
out = Path("sample/out"); out.mkdir(parents=True, exist_ok=True); (out / "script.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
