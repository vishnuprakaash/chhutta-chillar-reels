"""Mark a day's reel as posted by hand: cancels that day's auto-post and logs the topic as used, so it never repeats.
Run from the Actions tab: "Mark posted manually" (date defaults to today, IST)."""
import datetime, json, os, subprocess, zoneinfo
from . import topics
from .config import TZ

def main():
    day = os.getenv("DAY", "").strip() or datetime.datetime.now(zoneinfo.ZoneInfo(TZ)).date().isoformat()
    link = os.getenv("IG_LINK", "").strip()
    topic = os.getenv("TOPIC", "").strip()
    hist = topics.load()
    entry = next((e for e in hist if e["date"] == day and not e.get("posted")), None)   # only the unposted entry
    if entry is None and any(e["date"] == day for e in hist):
        print(f"{day} is already marked posted; nothing to change.")
        return
    if entry is None:   # posted before the pipeline made one: log it so today's make run skips and the topic never repeats
        entry = {"date": day, "topic": topic or "(posted by hand, topic not given)", "pillar": "", "viral_score": None,
                 "posted": False, "instagram": ""}
        hist.append(entry)
    elif topic:
        entry["topic"] = topic
    entry["posted"] = True
    entry["instagram"] = link or entry.get("instagram", "")
    entry["note"] = "Posted by hand"
    topics.save(hist)
    print(f"{day}: marked posted by hand ({entry['topic']})")
    issues = json.loads(subprocess.run(["gh", "issue", "list", "--state", "open", "--label", "reel", "--limit", "50",
                                        "--json", "number,title"], capture_output=True, text=True, check=True).stdout)
    for iss in issues:
        if iss["title"] == f"Reel for {day}":
            subprocess.run(["gh", "issue", "close", str(iss["number"]), "--comment",
                            "Posted by hand. Auto-post cancelled and the topic is logged as used."], check=True)
            print("Closed issue", iss["number"])

if __name__ == "__main__":
    main()
