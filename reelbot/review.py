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
    ranking = "\n".join(f"| {c['viral_score']} | {_c(c['topic'])} | {c['relatability']}/{c['shareability']}/{c['comedy_potential']}/{c.get('emotion','-')}/{c['strong_ending']}/{c.get('usefulness','-')}/{c.get('conversation','-')}/{c.get('curiosity','-')}/{c['freshness']}/{c['safety']} | {c.get('recency') or '-'} | {_c(c['reason'])} {_c(c.get('recency_note', ''))} |" for c in rk) or ("| - | topic requested by Vishnu, not ranked | | | |" if r.get("topic_source") == "requested" else "| - | ranking unavailable | | | |")
    bank = (f"> **Ranking was unavailable, this is a saved runner-up** (scored on {rk[0].get('scored_on', '?')}).\n\n"
            if r.get("topic_source") == "bank" and rk else "")
    cap = open(script_path.replace("script.json", "caption.txt"), encoding="utf-8").read()
    return f"""{bank}**Watch the reel:** {video_url}
**Cover image:** {video_url.replace("reel.mp4", "cover.jpg")}

**Cover:** {(r.get('cover') or {}).get('headline', '')} / {(r.get('cover') or {}).get('sticker', '')} / {(r.get('cover') or {}).get('punch_line', '')}
**Shareability:** emotion {r.get('emotion', '-')}; takeaway: {r.get('takeaway', '-')}; curiosity: {r.get('curiosity_fact', '-')}; helps: {(r.get('story_plan') or {}).get('helps_whom') or '-'}; pass-it-on line: {r.get('pass_on_line') or '-'}; ends on: {r.get('conversation_line', '-')}; opening glimpse: {_c(r.get('glimpse_line') or '-')} (source: {_c(r.get('glimpse_source') or '-')})
**Look:** {r.get('layout_note') or {'pictures': 'split screen, cartoon pictures on top', 'footage': 'split screen, supplied footage on top'}.get(r.get('layout'), 'full screen')}
**Topic:** {r['topic']} ({r['pillar']})
**Why today:** {r['why_today']}
**Check before approving:** {r['risk_notes']}

### Approve
Add the label **approved** to this issue (GitHub app: open the issue, tap Labels). It posts at 7:30 AM IST, or right away if it's already past 7:30 AM. Posted it yourself? Run **Mark posted manually** in the Actions tab.
To skip today, close the issue.

### Topic ranking (viral potential)
| Score | Topic | Relatable/Share/Funny/Emotion/Ending/Useful/Talk/Curious/Fresh/Safe | Recent | Why |
|---|---|---|---|---|
{ranking}

### Script
| # | Who | Hindi | English |
|---|---|---|---|
{rows}

### Facts used (check against the headlines)
{claims}

### Fact and logic check (changes made before the voice)
{chr(10).join("- " + x for x in r.get("fact_check", [])) or "- not run"}

### Caption
```
{cap}
```
"""

if __name__ == "__main__":
    print(body(sys.argv[1], sys.argv[2]))
