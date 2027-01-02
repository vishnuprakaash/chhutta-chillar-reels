"""Fallback topic bank: scored runners-up saved after each successful ranking (data/topic_bank.json).
Used only when the topic ranking fails all its attempts, so a reel is never made on an unscored topic. No extra Gemini calls."""
import datetime, json
from .config import DATA
from . import topics as T, recency

BANK = DATA / "topic_bank.json"
MAX_ITEMS, MAX_AGE_DAYS, MIN_FRESHNESS, MAX_SIMILARITY = 12, 3, 6, 0.5

def load():
    return json.loads(BANK.read_text(encoding="utf-8")) if BANK.exists() else []

def _save(bank):
    BANK.write_text(json.dumps(bank, ensure_ascii=False, indent=1), encoding="utf-8")

def _recent(bank, today):
    t = datetime.date.fromisoformat(today)
    return [c for c in bank if 0 <= (t - datetime.date.fromisoformat(c["scored_on"])).days <= MAX_AGE_DAYS]

def update(ranking, today):
    """Keep the unused scored candidates (never the chosen one, never low freshness): at most 12, none older than 3 days."""
    chosen = ranking[0]["topic"] if ranking else None
    bank = [c for c in _recent(load(), today) if c["topic"] != chosen]
    for c in ranking[1:]:
        if c["freshness"] >= MIN_FRESHNESS and c["safety"] >= 6 and (c.get("recency") or 10) >= recency.MIN and all(b["topic"] != c["topic"] for b in bank):
            bank.append({**c, "scored_on": today})
    bank.sort(key=lambda c: c["viral_score"], reverse=True)
    _save(bank[:MAX_ITEMS])

def pick(today, hist):
    """Best saved candidate that is recent and not too similar to any used topic; removed from the bank. None if none qualifies."""
    bank = _recent(load(), today)
    for c in sorted(bank, key=lambda c: c["viral_score"], reverse=True):
        sim, past = T.closest_past(c["topic"] + " " + c["headline"], hist)
        if past and sim >= MAX_SIMILARITY:
            continue
        _save([b for b in bank if b is not c])
        return c
    return None
