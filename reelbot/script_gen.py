"""Pick today's live issue and write Bablu's script in the channel bible's voice."""
import json, datetime, re
from urllib.parse import quote
from typing import List, Literal
from pydantic import BaseModel, Field
from google.genai import types
from .config import PROMPTS, DATA, SIGN_OFF_HI, SIGN_OFF_EN, NARRATOR
from .gemini import generate_text
from . import topics as T, topic_bank, recency
import os, time
from .config import ROOT

Speaker = Literal["Bablu", "Dadi", "Papa", "Mummy", "Rinku", "Chhedi", "Pinky"]
Motion = Literal["push_in", "pull_out", "pan_left", "pan_right", "still"]
Location = Literal["shop", "kitchen", "tea_shop", "road", "living_room", "phone_chat", "video_call", "wedding_hall"]
Expression = Literal["neutral", "deadpan", "smile", "shocked", "annoyed", "sad", "excited", "angry", "crying", "smug", "confused"]

class OnScreen(BaseModel):
    name: Speaker
    expression: Expression

class Scene(BaseModel):
    speaker: Speaker = Field(description="Who speaks this line. Mostly Bablu; cast only for short quoted one-liners.")
    line_hi: str = Field(description="The spoken line in everyday spoken Hindi, in Devanagari script, natural English words allowed (write them in Devanagari or Latin as people type them). May contain <short pause> before a punchline. No stage directions.")
    line_en: str = Field(description="Plain English meaning of the line.")
    location: Location = Field(description="Where the shot happens. shop = Bablu's kirana counter (his home base). phone_chat = a family WhatsApp-style chat on a phone (use for forwards, scam messages); video_call = a call with someone abroad.")
    characters: List[OnScreen] = Field(description="0 to 3 cast members visible in the shot, each with an expression. Bablu is usually deadpan. Use 0 for phone_chat.")
    on_screen_text: str = Field(description="Optional big sticker text for a price, number or short absurd phrase (max 4 words, Hindi or English, e.g. '₹350'). Empty string if none.")
    motion: Motion = Field(description="Camera move: push_in for punchlines and the turn, pan for reveals, pull_out for absurd wide reveals.")

Prop = Literal["phone", "cash", "coins", "form", "toffee", "gift", "none"]

class Cover(BaseModel):
    layout: Literal["closeup", "versus", "reveal"] = Field(description="closeup = one huge face reacting, with the prop circled; versus = two characters facing off (two sides of the story); reveal = a character next to a giant circled prop with an arrow (the thing everyone should look at). Pick what fits the story and don't repeat yesterday's.")
    headline: str = Field(description="Short shocking headline in Devanagari, 2 to 5 words, curiosity gap, true to the reel (e.g. 'सर्वर ने हाथ जोड़े!').")
    highlight: str = Field(description="The ONE word from the headline to colour yellow, copied exactly as it appears in the headline.")
    sticker: str = Field(description="Big sticker: a number or amount works best, max 10 characters (e.g. '₹50,000', '30 लाख', '3 दिन').")
    punch_line: str = Field(description="One short punch line in Devanagari, 3 to 7 words, shown at the bottom of the cover.")
    character: Speaker = Field(description="Whose face is on the cover. Usually Bablu.")
    face: Expression = Field(description="The face, matching the story's emotion: angry, crying, smug, confused, shocked, excited or annoyed. Vary it; don't reuse yesterday's face.")
    co_star: Speaker = Field(description="Second character for the versus layout (ignored otherwise); a cast member on the other side of the story.")
    co_star_face: Expression = Field(description="The co-star's face, contrasting with the main face (e.g. smug vs angry).")
    prop: Prop = Field(description="One prop held next to the character that fits the story.")

class StoryPlan(BaseModel):
    who: str = Field(description="Who it happened to, as the news reports it (place, bank or institution, names as the news gives them; keep identity secret in sensitive cases).")
    what_happened: str = Field(description="What happened, in plain words, as reported.")
    who_decided_or_paid: str = Field(description="Who did, decided or paid it (e.g. 'a consumer court ordered the bank to pay', not 'the bank gave it'), and what each number is (whose money, for what, per what).")
    why_it_matters: str = Field(description="Why it matters to an ordinary viewer.")
    takeaway: str = Field(description="The one practical takeaway.")
    helps_whom: str = Field(description="The specific people the takeaway would genuinely help, in English (e.g. 'people paying an EMI', 'parents of exam students'). Empty string if it isn't really useful to anyone specific; never force it.")
    need_to_know: str = Field(description="The one point a viewer must know to avoid losing out: a risk, a scam, a deadline or a money matter, in English, exactly as the headlines support it. Empty string if the story has none; never force it.")
    closing_question: str = Field(description="The rhetorical closing question, in Devanagari.")

class Reel(BaseModel):
    topic: str
    pillar: Literal["Mehngai and pocket", "Phone and fraud", "Jobs and exams", "System and roads", "Show-off and shaadi", "Other live issue"]
    why_today: str = Field(description="One sentence on the news hook and why it is live today.")
    factual_claims: List[str] = Field(description="Every factual claim the script relies on, each with the source it came from.")
    risk_notes: str = Field(description="Anything a human reviewer should double-check (named public figures, court cases, sensitive groups). Write 'none' if nothing.")
    story_plan: StoryPlan = Field(description="Fill this BEFORE writing the scenes (Rule A, clarity). The narration says each part out loud, in this order.")
    scenes: List[Scene] = Field(description="6 to 10 scenes that, read in order, form ONE continuous spoken story. Do NOT include the sign-off; it is added automatically.")
    caption_hi: str = Field(description="The Instagram caption in Devanagari, three short lines separated by newlines: (1) what happened, stating who, who decided or paid, and what each number is, accurately; (2) the takeaway; (3) the closing question.")
    caption_en: str = Field(description="English meaning of the caption, same three lines.")
    emotion: Literal["humour", "surprise", "nostalgia", "happiness", "inspiration"] = Field(description="The ONE clear emotion this reel triggers.")
    takeaway: str = Field(description="The one practical takeaway woven into the story (a money-saving tip, important info, something worth knowing), in English, as it appears in the script.")
    curiosity_fact: str = Field(description="The one 'most people don't know this' fact or real reason behind something used in the story, in English, with its source headline. Must be true and from the headlines or common knowledge.")
    pass_on_line: str = Field(description="The implicit pass-it-on line, copied exactly from the scenes (just before the conversation line), in Devanagari. Empty string if story_plan.helps_whom is empty.")
    glimpse_line: str = Field(description="The opening glimpse, copied exactly from scene 1, in Devanagari. Empty string if story_plan.need_to_know is empty.")
    conversation_line: str = Field(description="The rhetorical conversation-starter line, copied from the LAST scene (just before the sign-off), in Devanagari.")
    cover: Cover = Field(description="The click-bait cover image for the Instagram grid.")
    hashtags: List[str] = Field(description="3 to 5 hashtags without spaces.")

def _history():
    return T.load()

def _rules():
    p = ROOT / "RULES.md"
    return p.read_text(encoding="utf-8") if p.exists() else ""

FEEDS = [
    "https://news.google.com/rss?hl=hi&gl=IN&ceid=IN:hi",
    "https://news.google.com/rss/headlines/section/topic/NATION?hl=hi&gl=IN&ceid=IN:hi",
    "https://news.google.com/rss/search?q=" + quote("महंगाई OR ठगी OR घोटाला OR पेपर लीक OR नौकरी OR ट्रैफिक OR UPI when:2d") + "&hl=hi&gl=IN&ceid=IN:hi",
    "https://news.google.com/rss/search?q=India+(price+OR+scam+OR+fraud+OR+traffic+OR+jobs+OR+exam)+when:2d&hl=en-IN&gl=IN&ceid=IN:en",
]

def research(today: str) -> tuple[str, list]:
    """Free: headlines from Google News RSS (no key, no cost)."""
    import requests, xml.etree.ElementTree as ET
    items, seen = [], set()
    for url in FEEDS:
        try:
            r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0 (reel-bot)"})
            for it in ET.fromstring(r.content).iter("item"):
                title = (it.findtext("title") or "").strip()
                if not title or title in seen:
                    continue
                seen.add(title)
                src = it.find("source")
                items.append({"title": title, "url": it.findtext("link") or "",
                              "source": src.text if src is not None else "", "date": it.findtext("pubDate") or ""})
        except Exception as e:
            print("feed failed:", url[:60], e)
    items = items[:80]
    notes = "\n".join(f"- {i['title']} ({i['source']}, {i['date'][:16]})" for i in items)
    if not notes:
        notes = "(No headlines could be fetched today. Write an evergreen reel from one of the pillars, with no claims about specific recent events.)"
    return notes, [{"title": i["title"], "url": i["url"], "date": i["date"]} for i in items]

class TopicScore(BaseModel):
    topic: str = Field(description="The issue in one line, tied to a specific headline.")
    headline: str = Field(description="The headline it comes from, copied exactly.")
    pillar: str
    evergreen: bool = Field(description="True only for an everyday habit, tip or life situation that is just as true any month and claims nothing recent. Anything tied to an event, decision, price, order, launch, viral post or case is false.")
    search_words: str = Field(description="2 to 4 plain English words that news reports on exactly this issue would have in their headlines, e.g. 'UPI fraud refund' or 'bank app balance glitch'. No dates, no quotes.")
    search_words_hi: str = Field(description="The same in Hindi, 2 to 4 Devanagari words as Hindi headlines write them.")
    relatability: int = Field(description="1-10: how directly it touches daily life of Hindi-speaking Indians aged 18-40.")
    emotion: int = Field(description="1-10: how strongly it can trigger one clear emotion (humour, surprise, nostalgia, happiness or inspiration).")
    usefulness: int = Field(description="1-10: how naturally one practical takeaway (money-saving tip, important info) fits into the story.")
    conversation: int = Field(description="1-10: how likely viewers are to answer a rhetorical question about it in the comments ('आपके साथ भी हुआ है ना?').")
    curiosity: int = Field(description="1-10: is there a 'most people don't know this' fact or real reason behind it to reveal?")
    shareability: int = Field(description="1-10: would people tag friends, send it to the family group, or argue in comments?")
    comedy_potential: int = Field(description="1-10: how much absurdity Bablu's deadpan can find in it.")
    strong_ending: int = Field(description="1-10: strength of the ending it allows: a quiet harsh truth or turn that lands and makes people rewatch or share.")
    freshness: int = Field(description="1-10: talked about today, not already done to death, and not a repeat of a recent reel.")
    safety: int = Field(description="1-10: 10 = no guardrail risk; low if it involves victims, deaths, communal angles, identifying victims, minors or people in sexual-offence, health or private matters, court-pending cases or party fights.")
    hook_idea: str = Field(description="A possible opening line in Hindi (Devanagari) that would stop the scroll.")
    reason: str = Field(description="One sentence on why it would or wouldn't travel.")

class TopicRanking(BaseModel):
    candidates: List[TopicScore] = Field(description="The 6 most promising issues from the headlines, scored honestly.")

WEIGHTS = {"relatability": 0.14, "shareability": 0.14, "comedy_potential": 0.14, "emotion": 0.08, "strong_ending": 0.08,
           "usefulness": 0.1, "conversation": 0.1, "curiosity": 0.08, "freshness": 0.14}

def viral_score(c: dict) -> float:
    base = sum(c[k] * w for k, w in WEIGHTS.items())
    base *= recency.factor(c.get("recency"))   # old news is pushed down (measured from real news dates)
    return round(base if c["safety"] >= 6 else base * 0.3, 2)   # unsafe topics sink to the bottom

def rank_topics(today: str, research_notes: str, headlines: list = ()) -> list:
    bible = (PROMPTS / "channel_bible.md").read_text(encoding="utf-8")
    hist = _history()
    dates = {h["title"].strip(): h.get("date", "") for h in headlines}
    used = [f"{h['date']}: {h['topic']}" for h in hist[-120:]]
    prompt = f"""{bible}

{_rules()}

---
TODAY: {today}
TODAY'S HEADLINES:
{research_notes}

USED TOPICS (every reel made so far). Any candidate that repeats or closely resembles one of these, including the same story
from a new angle, gets freshness 1 or 2:
{chr(10).join(used) or 'none yet'}

TASK: You are the channel's editor deciding what goes viral on Hindi Instagram today.
Pick the 6 most promising issues from the headlines for a Chhutta Chillar reel and score each one honestly (do not inflate scores).
Viral reels here are ones people forward to the family WhatsApp group, tag a friend on, or argue about in comments.\nWhere two topics are close, prefer the one that leaves natural room for an everyday product or service tie-in later (never name a brand)."""
    r = generate_text(
        prompt, types.GenerateContentConfig(response_mime_type="application/json", response_schema=TopicRanking, temperature=0.4),
        what="topic ranking")
    rk = r.parsed if isinstance(r.parsed, TopicRanking) else TopicRanking.model_validate_json(r.text)
    cands = [c.model_dump() for c in rk.candidates]
    for c in cands:
        sim, past = T.closest_past(c["topic"] + " " + c["headline"], hist)
        if past and sim >= 0.5:          # backstop in code: near-repeats can never win
            c["freshness"] = min(c["freshness"], 2)
            c["reason"] = f"Too close to {past['date']}: {past['topic']}. " + c["reason"]
        if c["evergreen"]:
            c.update(recency=None, recency_note="evergreen, no news date needed", latest="")
        else:
            c.update(recency.check(c["search_words"], today, c["search_words_hi"], c["headline"], dates.get(c["headline"].strip(), "")))
        c["viral_score"] = viral_score(c)
    if not cands:
        raise RuntimeError("topic ranking returned no candidates")
    cands.sort(key=lambda c: c["viral_score"], reverse=True)
    for c in cands:
        print(f"   {c['viral_score']:>5}  {c['topic']}  [recency {c['recency'] or '-'}: {c['recency_note']}]")
    return cands

def write_script(today: str, research_notes: str, chosen: dict) -> Reel:
    bible = (PROMPTS / "channel_bible.md").read_text(encoding="utf-8")
    recent = [f"{h['date']}: {h['topic']} ({h['pillar']})" for h in _history()[-120:]]
    recent_covers = "; ".join(f"{h['date']} {h.get('cover_layout', '?')}/{h.get('cover_face', '?')}" for h in _history()[-3:]) or "none"
    recent_pass_on = " / ".join(h["pass_on_line"] for h in _history()[-14:] if h.get("pass_on_line")) or "none"
    chosen_block = (f"TASK: Today's topic has been chosen by viral-potential scoring: {chosen['topic']} "
                    f"(headline: \"{chosen['headline']}\"). Write the reel on this topic. "
                    f"A possible hook to improve on: {chosen['hook_idea']}")
    if chosen.get("footage"):
        chosen_block += ("\nSPLIT SCREEN: real, muted footage of this event plays in the top half for the whole reel, and Bablu tells the story in the "
                         "bottom half. Keep Bablu in nearly every shot, never use phone_chat or video_call, and never point at or describe a "
                         "specific person in the footage: the joke is on the crowd's habit, on us.")
    prompt = f"""{bible}

{_rules()}

---
TODAY: {today}

TODAY'S HEADLINES (from Google News; headlines only, so do not invent details beyond them):
{research_notes}

USED TOPICS (do not repeat or closely resemble any of these; avoid the same pillar two days running; keep political balance over the month):
{chr(10).join(recent) or 'none yet'}

{chosen_block}
STORY PLAN (Rule A, clarity): before writing any scene, fill `story_plan`: who it happened to, what happened, who did, decided or paid it
and what each number is, why it matters, the takeaway, who it helps (if anyone), the closing question. The narration then says each part out loud, in that order,
so a viewer who never saw the news understands the story. Use plain words so no number or claim can be misread (say whose money, for what,
and who decided: "a court ordered the bank to pay", never "the bank gave it"). No headline-only hooks and no unexplained context.
Bablu's general gripes must sound like his opinion and never replace a missing fact.
QUOTING REAL NEWS (Rule B): quote the real instance as reported (the place, the bank or institution, the court, the amounts, and names as
the news gives them) when that makes the story clearer. Exception: keep identity secret for victims, minors, sexual offences, health or
private matters, and anyone the news itself leaves unnamed. The joke stays on the system, never on a private person.
HOW TO WRITE IT (most important): first write the whole thing in your head as ONE continuous story that Bablu tells a regular customer across his counter,
with a clear flow of meaning from start to end: hook, what happened, how it got more absurd, then the quiet harsh turn.
Every sentence must follow from the one before it, using natural spoken connectors (फिर, तो, इसी बीच, और सुनिए, खैर...).
No standalone one-liners, no jumping between unrelated jokes, no list of observations stitched together.
Then cut that story into scenes at natural pauses. Consecutive Bablu lines are recorded as ONE continuous take, so together they must read as
one flowing paragraph. Cast members speak only when Bablu has just set them up (for example "तो पापा बोले..." followed by Papa's line),
and Bablu's next line picks up right after their quote. Keep cast lines to one short sentence, and use at most two cast members.
THE HOOK: scene 1 is the hook, the first 3 seconds that decide whether people keep watching. Open mid-thought with a surprising,
specific, slightly absurd statement or question about today's topic (a number, a contradiction, a confession by Bablu), never a greeting,
never a teaser that sounds like something else: the hook states the real situation accurately,
never "today let's talk about", never the channel name. The hook must also be the first sentence of the story: scene 2 continues
directly from it, so the flow is never broken. Keep the hook under 12 words.
OPENING GLIMPSE (only when `need_to_know` is filled): scene 1 is then a glimpse of that point, and it is also the hook: one short, clear, catchy line by Bablu
(under 12 words) that states the real risk, scam, deadline or money matter in plain words. EXACT FACT ONLY: say just what one of the headlines says, with nothing added,
rounded up, generalised or exaggerated, and no more certain than the headline: a proposal is said as a proposal ("प्रस्ताव है", "बढ़ सकता है", never "बढ़ेगा"), a claim as a claim (if the headline says one man in Patna lost ₹4 lakh, the glimpse says that, not "खाता खाली"). It gives the point, not the whole story,
and never sounds like an alarm or an advertisement ("सावधान", "ज़रूर देखें"). End it with <short pause>; scene 2 then starts the narration and picks up
straight from it, so the story still flows. Copy it into `glimpse_line`. If there is no such point, leave both fields empty and open with the usual hook.
SHAREABILITY CHECKLIST (on top of the satire, never replacing it; tone, continuous story, hook and sign-off stay exactly as above):
- Emotion: the reel triggers ONE clear emotion (humour, surprise, nostalgia, happiness or inspiration). Put it in `emotion`.
- Usefulness: weave ONE practical takeaway into the story itself (a money-saving tip, important info, something worth knowing), said in Bablu's voice, not as a lecture. Put it in `takeaway`.
- Curiosity: include ONE "most people don't know this" fact or the real reason behind something, true and from the headlines or common knowledge. Put it in `curiosity_fact`.
- Pass it on (only when `helps_whom` is filled): right after the takeaway and just before the conversation starter, ONE short natural line that makes the viewer
  think of someone they know who needs this, like "ये बात उस दोस्त को ज़रूर पता होनी चाहिए जिसका EMI चल रहा है". Bablu says it in his own deadpan way as the next
  sentence of the story, naming the kind of person this topic really helps. It is a soft nudge, never an advertisement: no selling, no hype, no urgency ("ज़रूर देखें", "बहुत काम की जानकारी"), no praise of the reel itself.
  It is a thought about that person, never an instruction to the viewer: no "share",
  "forward", "send", "tag", "भेज दो", "शेयर करो", "फॉरवर्ड करो". Word it freshly; don't reuse the example or these recent ones: {recent_pass_on}.
  Copy it into `pass_on_line`. If the takeaway doesn't really help anyone specific, leave both fields empty and skip the line.
- Conversation starter: the LAST scene ends on a rhetorical line that invites people to answer, like "आपके साथ भी हुआ है ना?" or "आप किसकी तरफ हो?". Never "comment karo", "like", "share" or "follow". Copy it into `conversation_line`. The sign-off is added after it automatically.
- Simplicity: plain language, one clear message, short and engaging.
COVER: also fill `cover`, the click-bait cover for the Instagram grid: a layout, a short shocking headline with one highlighted word, a big sticker (a number or amount works best),
a punch line, whose face and which expression (and a contrasting co-star for versus), and one prop. The face and the co-star must be characters who are seen in the scenes; use versus only if two are. Previous covers: {recent_covers}. True to the reel, no real person's likeness, no name the reel keeps secret (Rule B), no false claim, no follow/like ask.
CAPTION: `caption_hi` follows the same shape as the story: what happened (who, who decided or paid, what each number is), the takeaway, the closing question.
Total spoken length 45 to 65 seconds (about 110 to 160 Hindi words), before the sign-off.
Write the way people in North Indian towns actually talk, not newspaper Hindi or shuddh Hindi.
Before answering, read all the lines in order as one piece; if any line does not follow from the previous one, rewrite it.
LOGIC CHECK: the satire may set two facts against each other only if they really connect (the same money, the same people, or a real cause).
Never make one fact "explain" an unrelated one (the mistake to avoid: a statewide remittance total of 970 crore a day set against a tea shop
having no coin change), and never state a claim the headlines don't support (for example where "most" of some money goes).
If a punchline needs such a stretch, write a different punchline.
CLARITY CHECK (last step): reread the whole script and the caption as a stranger who never saw the news. Rewrite anything they could
misread: an unexplained number, a missing "who decided or paid", a hook that sounds like a different story, a gripe that stands in for a fact.
NEUTRALITY: on faith or any other sensitive topic, laugh at the situation, never at either camp, and never take the side of the critics
or the defenders in the comments.
Only use facts stated in the headlines; keep claims general where details are unknown. In factual_claims, name the headline each claim comes from. Follow every guardrail. The sign-off ("{SIGN_OFF_HI}") is added automatically after your scenes."""
    r = generate_text(
        prompt, types.GenerateContentConfig(response_mime_type="application/json", response_schema=Reel, temperature=0.9),
        what="script")
    reel = r.parsed if isinstance(r.parsed, Reel) else Reel.model_validate_json(r.text)
    return reel

class CheckedLine(BaseModel):
    line_hi: str = Field(description="The line, unchanged if it was fine, otherwise rewritten in the same voice and length.")
    line_en: str = Field(description="English meaning of the (possibly rewritten) line.")
    on_screen_text: str = Field(description="The sticker text, unchanged if fine; fixed or emptied if it states an unsupported number.")

class CheckedCover(BaseModel):
    headline: str = Field(description="The cover headline, unchanged if fine, otherwise reworded (2 to 5 words, Devanagari).")
    highlight: str = Field(description="One word copied exactly from the (possibly reworded) headline.")
    sticker: str = Field(description="The cover sticker, unchanged if the headlines support it, otherwise a supported number or a short word or symbol that claims nothing (max 10 characters, e.g. '₹₹₹').")
    punch_line: str = Field(description="The cover punch line, unchanged if fine, otherwise reworded (3 to 7 words, Devanagari).")

GlimpseStatus = Literal["happened", "decided", "proposed", "claimed", "advisory", "none"]

class FactCheck(BaseModel):
    lines: List[CheckedLine] = Field(description="Exactly one entry per input scene, same order.")
    caption_hi: str = Field(description="The Instagram caption, unchanged if clear and true, otherwise rewritten (same three-line shape).")
    caption_en: str = Field(description="English meaning of the (possibly rewritten) caption.")
    cover: CheckedCover = Field(description="The cover text after the same check.")
    pass_on_line: str = Field(description="The pass-it-on line exactly as it now stands in the lines. Empty string if there is none.")
    glimpse_status_source: GlimpseStatus = Field(description="What the headlines say about the glimpse's point: happened, decided (an order or rule in force), proposed (proposal, plan, demand, may happen), claimed (an allegation or unverified claim), advisory (an official warning). 'none' if there is no glimpse.")
    glimpse_status_line: GlimpseStatus = Field(description="How certain the final wording of the glimpse line itself sounds to a listener, on the same scale. 'none' if there is no glimpse.")
    glimpse_source: str = Field(description="The headline that states exactly what the opening glimpse says, copied exactly. Empty string if there is no glimpse or no headline states it.")
    changes: List[str] = Field(description="One short English note per change: what was wrong and what it became. Empty list if nothing changed.")

def fact_check(reel: dict, research_notes: str) -> dict:
    """Second pass before the voice: every line is checked against the headlines. Lines that state a number,
    duration, amount or event the headlines don't contain are rewritten, and jokes that contradict the facts
    (e.g. EMIs on a car someone won for free) are fixed. Satire, hook, flow and the closing question stay."""
    scenes = reel["scenes"]
    listing = "\n".join(f"{i+1}. [{s['speaker']}] {s['line_hi']}  (sticker: {s.get('on_screen_text') or '-'})  // {s['line_en']}"
                        for i, s in enumerate(scenes))
    cover = reel.get("cover") or {}
    cover_text = json.dumps({k: cover.get(k, "") for k in CheckedCover.model_fields}, ensure_ascii=False)
    prompt = f"""You are the fact, logic and clarity checker for a Hindi satire reel. The writer may only use facts stated in the headlines below.

HEADLINES (the only source of facts):
{research_notes}

TOPIC: {reel['topic']}
STORY PLAN: {json.dumps(reel.get('story_plan', {}), ensure_ascii=False)}
PASS-IT-ON LINE: {reel.get('pass_on_line') or 'none'}
OPENING GLIMPSE (line 1, if any): {reel.get('glimpse_line') or 'none'}
CAPTION: {reel.get('caption_hi', '')}  // {reel.get('caption_en', '')}
COVER TEXT: {cover_text}
SCRIPT ({len(scenes)} scenes, in order):
{listing}

Check every line and sticker:
1. FACTS: any specific number, amount, duration, place, date, rule or event presented as what happened in the news must appear in the headlines.
   If it does not, rewrite the line to drop or generalise it (e.g. "कई दिन" only if the headline implies it, otherwise remove the detail).
   Clearly imagined jokes, exaggerations obviously meant as jokes, Bablu's own life and opinions, and general common knowledge are fine.
2. LOGIC: a joke or turn must not contradict the facts of the story (e.g. talking about EMIs on a car someone wins for free,
   or a price rise in a story about a price cut). Two facts may be set against each other only if they really connect
   (the same money, the same people, a real cause); one fact must never "explain" an unrelated one (e.g. a statewide
   remittance total of 970 crore a day set against a tea shop having no coin change), and no line may claim what the
   headlines don't support (e.g. where "most" of some money goes). Rewrite any such line with a different punchline that still lands.
3. CLARITY CHECK: reread the script and the caption as a stranger who never saw the news. They must be able to tell who it happened
   to, what happened, who did, decided or paid it (e.g. "a court ordered the bank to pay", not "the bank gave it"), what each number is,
   and why it matters. Rewrite anything they could misread: an unexplained number, a missing actor, a hook that is a teaser sounding like
   a different story, or a general gripe standing in for a missing fact. Real places, banks, courts, amounts and names as the news reports
   them are fine; names of victims, minors, people in sexual-offence, health or private matters, or anyone the news leaves unnamed are not.
4. PASS-IT-ON LINE: if there is one, it must fit the takeaway, name people the takeaway really helps, promise nothing the headlines don't support,
   and follow naturally from the line before it. It stays an implicit thought about that person: if it tells the viewer to share, forward, send,
   tag, like, comment or follow, or sounds like an advertisement (selling, hype, urgency, praising the reel), reword it as a soft nudge. If the takeaway doesn't really help those people, take the line out of its scene
   (never leave a scene empty). If there is none, don't add one.
5. COVER TEXT: the headline, sticker and punch line follow the same rules as the script. A number or amount on the cover must appear in the headlines;
   if you removed a number from the script, remove it from the cover too. A proposal or claim must not read as settled on the cover
   ("2% बढ़ा" for a proposed rise is wrong; "2% तक?" is fine). Keep it punchy, and keep `highlight` a word from the headline.
6. OPENING GLIMPSE: if there is one, line 1 may hold ONLY what one headline states: no added detail, no exaggeration, no general claim made from a single case,
   no advice dressed up as news. First fill `glimpse_status_source` from the headlines, then `glimpse_status_line` from the words of the line itself. A proposal, plan, demand or
   claim said as settled ("बढ़ेगा" for a proposal) is the most common mistake: reword it so both match ("प्रस्ताव है", "बढ़ सकता है"). Rewrite it to the exact fact in under 12 words (keep its <short pause>), with line 2 still following from it, and copy the headline that
   states it into `glimpse_source`. If no headline states it, leave `glimpse_source` empty.
7. Keep everything else exactly as it is: the hook, the continuous flow between lines, the speaker of each line, the voice,
   the length, <short pause> tags, the takeaway, and the rhetorical closing question in the last line.
Return exactly {len(scenes)} lines, the caption and the cover text. Change as little as possible; if a line is fine, return it unchanged."""
    r = generate_text(
        prompt, types.GenerateContentConfig(response_mime_type="application/json", response_schema=FactCheck, temperature=0.2),
        what="fact check")
    fc = r.parsed if isinstance(r.parsed, FactCheck) else FactCheck.model_validate_json(r.text)
    if cover and fc.cover.headline.strip():
        new = {k: v.strip() for k, v in fc.cover.model_dump().items()}
        for k, v in new.items():
            if v != (cover.get(k) or "").strip():
                print(f"   cover {k}: {cover.get(k)} -> {v}")
        reel["cover"] = {**cover, **new}
    if len(fc.lines) != len(scenes):
        print(f"   fact check returned {len(fc.lines)} lines for {len(scenes)} scenes; keeping the script as written")
        reel["fact_check"] = ["Fact check skipped: it returned the wrong number of lines."]
        return reel
    for s, c in zip(scenes, fc.lines):
        # the checker sometimes copies the "[Bablu]" label back; it must never be spoken or captioned
        s["line_hi"], s["line_en"] = (re.sub(r"^\s*(\d+\.\s*)?\[\w+\]\s*", "", x) for x in (c.line_hi, c.line_en))
        s["on_screen_text"] = c.on_screen_text
    if fc.caption_hi.strip():
        reel["caption_hi"], reel["caption_en"] = fc.caption_hi, fc.caption_en
    reel["pass_on_line"] = fc.pass_on_line.strip()
    if (reel.get("glimpse_line") or "").strip():
        reel["glimpse_line"] = scenes[0]["line_hi"]
        reel["glimpse_source"] = fc.glimpse_source.strip()
        reel["glimpse_status"] = [fc.glimpse_status_source, fc.glimpse_status_line]
    reel["fact_check"] = fc.changes or ["No changes needed."]
    for ch in fc.changes:
        print("   fact check:", ch)
    return reel

UNSETTLED = re.compile("प्रस्ताव|प्लान|योजना बना|तैयारी|सकत|मांग|दावा|आरोप|proposal|propose|plans? to|may |could |likely|alleg|claim", re.I)
HEDGED = re.compile("प्रस्ताव|प्लान|योजना बना|तैयारी|सकत|मांग|दावा|आरोप|शायद|\\?")

def _unsettled(source, status):
    return bool(UNSETTLED.search(source)) or (status or [""])[0] in ("proposed", "claimed")

def exact_glimpse(reel: dict, notes: str) -> dict:
    """The opening glimpse stays only if it is exact fact: the fact check named the headline that states it, that headline
    is really in the source, and so is every number in the line. Otherwise it is dropped and the narration starts at once."""
    line = (reel.get("glimpse_line") or "").strip()
    if not line:
        return reel
    flat = lambda t: " ".join(t.split()).lower()
    numbers = lambda t: {str(int(n)) for n in re.findall(r"\d+", t.replace(",", ""))}   # \d and int() read Hindi digits too
    source = flat(reel.get("glimpse_source") or "").lstrip("- ")
    why = ("no headline states it" if not source or source not in flat(notes) else
           "it has a number the headline does not" if numbers(line) - numbers(source) else
           "it sounds settled but the headline says it is only proposed or claimed" if _unsettled(source, reel.get("glimpse_status")) and not HEDGED.search(line) else "")
    if why and len(reel["scenes"]) > 2:
        print(f"   opening glimpse dropped ({why}): {line}")
        reel["scenes"] = reel["scenes"][1:]
        reel["glimpse_line"] = ""
        reel.setdefault("fact_check", []).append(f"Opening glimpse dropped because {why}: {line}")
    return reel

RANK_ATTEMPTS = 4
RANK_WAIT_S = int(os.getenv("RANK_RETRY_WAIT", "300"))   # 5 minutes between attempts

def ranked_topics(today: str, notes: str, headlines: list) -> list:
    """Never an unscored topic: up to 4 ranking attempts, 5 minutes apart. An empty list means every attempt failed."""
    if not headlines:
        print("No headlines today, so nothing can be scored.")
        return []
    for i in range(1, RANK_ATTEMPTS + 1):
        try:
            return rank_topics(today, notes, headlines)
        except Exception as e:
            print(f"topic ranking attempt {i}/{RANK_ATTEMPTS} failed: {str(e)[:200]}")
            if i < RANK_ATTEMPTS:
                print(f"   waiting {RANK_WAIT_S // 60} min before the next attempt")
                time.sleep(RANK_WAIT_S)
    return []

def requested_topic(today: str) -> dict | None:
    """A topic Vishnu asked for on this date (data/requested_topics.json); it replaces the ranking for that day only."""
    p = DATA / "requested_topics.json"
    topic = json.loads(p.read_text(encoding="utf-8")).get(today) if p.exists() else None
    clip = f"assets/footage/{today}.mp4"          # optional: a clip for that date makes the reel a split screen
    if topic:
        topic["footage"] = clip if (ROOT / clip).exists() else ""
    return topic

def make_script(today: str) -> dict:
    chosen = requested_topic(today)
    if chosen:
        print("Topic requested by Vishnu, so no ranking today.")
        notes, ranking, source = "\n".join(f"- {x}" for x in chosen["facts"]), [], "requested"
    else:
        notes, headlines = research(today)
        ranking = ranked_topics(today, notes, headlines)
        source = "ranked"
    if source == "requested":
        pass
    elif ranking:
        topic_bank.update(ranking, today)
        chosen = ranking[0]
    else:
        chosen = topic_bank.pick(today, _history())
        if not chosen:
            raise SystemExit("BUILD FAILED: topic ranking failed every attempt and the topic bank has no recent, "
                             "unused candidate. No reel is made on an unscored topic.")
        print(f"Ranking was unavailable; using a saved runner-up from {chosen['scored_on']}: {chosen['topic']}")
        source = "bank"
        ranking = [chosen]
        notes += f"\n- {chosen['headline']} (saved topic, headline from {chosen['scored_on']})"
    # wait out a busy Gemini here too, for every topic (31 Dec 2026: ranking got through, the script step died on 503s)
    for i in range(1, RANK_ATTEMPTS + 1):
        try:
            reel = write_script(today, notes, chosen).model_dump()
            break
        except Exception as e:
            if i == RANK_ATTEMPTS:
                raise
            print(f"script attempt {i}/{RANK_ATTEMPTS} failed: {str(e)[:200]}; waiting {RANK_WAIT_S // 60} min")
            time.sleep(RANK_WAIT_S)
    reel["topic_source"] = source
    if source == "requested":
        reel["topic"], reel["pillar"] = chosen["topic"], chosen["pillar"]
        if chosen.get("footage"):
            reel["footage"] = chosen["footage"]
    try:
        reel = fact_check(reel, notes)
    except Exception as e:
        print("fact check failed, keeping the script as written:", str(e)[:200])
        reel["fact_check"] = [f"Fact check failed: {str(e)[:150]}"]
    reel = exact_glimpse(reel, notes)
    reel["topic_ranking"] = ranking
    reel["scenes"].append({
        "speaker": NARRATOR, "line_hi": SIGN_OFF_HI, "line_en": SIGN_OFF_EN,
        "location": "shop", "characters": [{"name": NARRATOR, "expression": "smile"}],
        "on_screen_text": "", "motion": "push_in"})
    reel["research_notes"] = notes
    reel["date"] = today
    return reel
