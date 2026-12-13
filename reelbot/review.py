"""Writes the GitHub issue body for each reel (topic scores, script, status)."""
import json, re, sys

def _c(t):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).strip().replace("|", "/")

def body(script_path, video_url):
    r = json.load(open(script_path, encoding="utf-8"))
    rows = "\n".join(f"| {i} | {s['speaker']} | {_c(s['line_hi'])} | {_c(s['line_en'])} |"
                     for i, s in enumerate(r["scenes"], 1))
    claims = "\n".join(f"- {c}" for c in r["factual_claims"]) or "- none"
    rk = r.get("topic_ranking") or []
    ranking = "\n".join(f"| {c['viral_score']} | {_c(c['topic'])} | {c['relatability']}/{c['shareability']}/{c['comedy_potential']}/{c['strong_ending']}/{c['freshness']}/{c['safety']} | {_c(c['reason'])} |" for c in rk) or "| - | ranking unavailable | | |"
    cap = open(script_path.replace("script.json", "caption.txt"), encoding="utf-8").read()
    return f"""**Watch the reel:** {video_url}
**Cover image:** {video_url.replace("reel.mp4", "cover.jpg")}

**Cover title:** {r.get('cover_text_hi', '')}
**Topic:** {r['topic']} ({r['pillar']})
**Why today:** {r['why_today']}
**Check before approving:** {r['risk_notes']}

### Approve
Add the label **approved** to this issue (GitHub app: open the issue, tap Labels). It posts at 7:30 AM IST, or right away if it's already past 7:30 AM.
To skip today, close the issue.

### Topic ranking (viral potential)
| Score | Topic | Relatable/Share/Funny/Ending/Fresh/Safe | Why |
|---|---|---|---|
{ranking}

### Script
| # | Who | Hindi | English |
|---|---|---|---|
{rows}

### Facts used (check against the headlines)
{claims}

### Caption
```
{cap}
```
"""

if __name__ == "__main__":
    print(body(sys.argv[1], sys.argv[2]))
