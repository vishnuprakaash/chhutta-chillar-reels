"""Split screen pictures: the top half shows a cartoon of what is being narrated, Bablu stays below. Gemini writes one
frame per spoken beat; Cloudflare Workers AI (free daily allowance, it refuses instead of billing) draws them with FLUX.2
klein, which takes reference pictures: each person is drawn once as a portrait (copied from the code-drawn character) and
each place once as an empty view, and those are handed to every frame that uses them, so people and places stay the same.
Every picture is checked before use. If anything here fails, the reel goes out in the normal full-screen look."""
import base64, io, json, os, time
from typing import List
import requests
from google.genai import types
from PIL import Image
from pydantic import BaseModel, Field
from . import puppets as P
from .config import ASSETS, NARRATOR, PICTURE_SETTING
from .gemini import generate_text

W, PH = 1080, 860                    # same top panel as the supplied-footage split screen
MODEL = "@cf/black-forest-labs/flux-2-klein-4b"
MIN_BEAT = 3.5                       # seconds a picture stays up; fewer pictures, so there is free allowance left for redraws
TIME_LIMIT = 16 * 60                 # drawing longer than this gives up, so the daily reel still goes out on time
STYLE = ("Modern 2D cartoon illustration, clean bold outlines, flat cel shading, bright natural colours. ")
NOW = ("Present day, 2026: current architecture, smartphones, modern vehicles and everyday clothes of {setting}. "
       "Nothing old-fashioned. No text, no speech bubbles, no logos, no watermark.")

# The reel's own cast, described to match the characters drawn in the bottom half, in clothes people wear today.
CAST = {
    "Bablu": "a 32-year-old North Indian man, medium-brown skin, messy black hair, rectangular black glasses, light stubble, orange-brown checked shirt, navy blue trousers",
    "Dadi": "an 80-year-old North Indian grandmother, medium-brown skin, white hair in a bun, off-white cotton saree with a maroon border",
    "Papa": "a 64-year-old North Indian man, medium-brown skin, bald on top with grey hair at the sides, thick grey moustache, plain white collared shirt, grey trousers",
    "Mummy": "a 56-year-old North Indian woman, medium-brown skin, long black plaited hair, green salwar kameez with a mustard yellow dupatta",
    "Rinku": "a 23-year-old North Indian man, medium-brown skin, gelled black hair, clean shaven, dark grey hoodie with orange drawstrings, wireless earbuds, navy jeans",
    "Chhedi": "a heavy-built 50-year-old North Indian tea stall owner, brown skin, short black hair, big black moustache, cream half-sleeve shirt, red gamchha on his shoulders, grey trousers",
    "Pinky": "a 34-year-old North Indian woman, medium-brown skin, black hair tied back, purple jacket, navy jeans",
}

def beats_of(captions):
    """Group the timed caption chunks (scene, start, end, text) into beats that never cross a scene."""
    out = []
    for si, s, e, c in captions:
        if out and out[-1]["scene"] == si and out[-1]["end"] - out[-1]["start"] < MIN_BEAT:
            out[-1]["end"] = e; out[-1]["text"] += " " + c
        else:
            out.append({"scene": si, "start": s, "end": e, "text": c})
    merged = []
    for b in out:                      # a short leftover joins the beat before it
        if merged and merged[-1]["scene"] == b["scene"] and b["end"] - b["start"] < 1.2:
            merged[-1]["end"] = b["end"]; merged[-1]["text"] += " " + b["text"]
        else:
            merged.append(b)
    return merged

class Person(BaseModel):
    name: str = Field(description="Short id, e.g. 'milk seller'.")
    look: str = Field(description="Age, build, skin, hair, face and present-day clothes with colours, 20 to 35 words.")

class Place(BaseModel):
    name: str = Field(description="Short id, e.g. 'tea shop'.")
    look: str = Field(description="What the place looks like: layout, wall and floor colours, main furniture and objects, time of day. 25 to 45 words. No people.")

class Shot(BaseModel):
    i: int = Field(description="Beat number as given.")
    who: List[str] = Field(description="Names of the people visible, at most 1. Empty if nobody.")
    place: str = Field(description="Name of the place from `places` where this frame happens.")
    scene: str = Field(description="The action and objects, 20 to 45 words, referring to people by name; do not describe their looks or re-describe the place.")
    vehicle: str = Field(default="", description="Empty, or the one kind of vehicle that must be in this frame, e.g. 'autorickshaw'.")

class Shots(BaseModel):
    setting: str = Field(description="Where the story happens, the city, state or country the story is really set in, or the default setting given.")
    places: List[Place] = Field(description="The places used, 1 to 4. Reuse a place whenever the action is in the same spot.")
    others: List[Person] = Field(description="People who appear in the frames and are not in the cast list. At most 2.")
    shots: List[Shot]

def plan(reel, captions):
    """(beats, looks, places, setting): beats carry 'who', 'place' and 'scene_text'; looks and places map names to descriptions."""
    beats = beats_of(captions)
    last = len(reel["scenes"]) - 1
    closing = [b for b in beats if b["scene"] == last] if last > 0 else []
    beats = beats[:len(beats) - len(closing)]
    listing = "\n".join(f"{i}: \"{b['text']}\"  (meaning of the whole line: {reel['scenes'][b['scene']]['line_en']})" for i, b in enumerate(beats))
    prompt = f"""A Hindi reel tells a true everyday story. The top half of the screen shows a cartoon picture of what is being said.

STORY: {json.dumps(reel.get('story_plan'), ensure_ascii=False)}

CAST (their looks are already fixed): {", ".join(CAST)}. {NARRATOR} is the narrator, a kirana shopkeeper.

BEATS:
{listing}

For EVERY beat describe one cartoon frame.
- A viewer with the sound off must recognise what is happening: concrete people, action, objects and a real kind of place.
- Where: if the story names or clearly has its own place, every frame is set there and people, clothes and places match it. Otherwise set it in {PICTURE_SETTING}. Always present day, with the clothes people wear now.
- Show the literal thing being said, never a symbol or metaphor. Use as few places as the story needs and reuse them.
- Use cast members where the story is about them; add at most 2 other people in `others`, each with a very distinctive fixed look (age, hair, moustache or not, exact shirt colour).
- KEEP EVERY FRAME VERY SIMPLE, the artist cannot draw complicated ones. Each frame shows EITHER one person, OR one vehicle with nobody, OR a close-up of one object, OR the empty place. Never two people, never a person with a vehicle. For a conversation, cut from one face to the other.
- The person does one easy thing: stands, sits on a normal seat, smiles, frowns, looks surprised, or holds one large object. No counting on fingers, pointing at details, handing things over or using dashboards.
- Vehicles: fill `vehicle` only for a frame of the vehicle alone, and then leave `who` empty.
- `scene` describes only what is visible. No quoted words, nobody "saying" or "explaining", no signs, screens with writing, meter readings or documents to read.
- Never a real identifiable person, politician, party, brand or deity. No children in danger, no blood, no weapons.
- Avoid anything that needs readable writing."""
    r = generate_text(prompt, types.GenerateContentConfig(response_mime_type="application/json", response_schema=Shots, temperature=0.4),
                 what="picture planning")
    got = r.parsed if isinstance(r.parsed, Shots) else Shots.model_validate_json(r.text)
    looks = {**{p.name: p.look for p in got.others}, **CAST}
    places = {p.name: p.look for p in got.places}
    shots = {s.i: s for s in got.shots}
    if not places or sum(i in shots for i in range(len(beats))) < 0.8 * len(beats):
        raise RuntimeError("picture plan is incomplete")
    prev = next(shots[i] for i in range(len(beats)) if i in shots)
    for i, b in enumerate(beats):          # an odd missed beat repeats its neighbour
        prev = shot = shots.get(i, prev)
        b["vehicle"] = shot.vehicle.strip().lower()
        b["who"] = [] if b["vehicle"] else [n for n in shot.who if n in looks][:1]
        b["scene_text"] = shot.scene
        b["place"] = shot.place if shot.place in places else next(iter(places))
    used = {n for b in beats for n in b["who"]}
    for k, b in enumerate(closing):        # the sign-off replays the story, spread from start to end
        src = beats[k * (len(beats) - 1) // max(len(closing) - 1, 1)]
        b.update(who=src["who"], vehicle=src["vehicle"], place=src["place"], scene_text=src["scene_text"], replay=beats.index(src))
    return beats + closing, {n: looks[n] for n in used}, {b["place"]: places[b["place"]] for b in beats}, got.setting

def _draw(prompt, refs=(), width=1024, height=816, seed=7):
    url = f"https://api.cloudflare.com/client/v4/accounts/{os.environ['CF_ACCOUNT_ID'].strip()}/ai/run/{MODEL}"
    form = [("prompt", (None, prompt[:2040])), ("width", (None, str(width))), ("height", (None, str(height))), ("seed", (None, str(seed)))]
    for k, im in enumerate(refs):
        small = im.copy(); small.thumbnail((500, 500), Image.LANCZOS)      # references must be under 512 px
        buf = io.BytesIO(); small.save(buf, "PNG")
        form.append((f"input_image_{k}", (f"ref{k}.png", buf.getvalue(), "image/png")))
    r = requests.post(url, headers={"Authorization": f"Bearer {os.environ['CF_API_TOKEN'].strip()}"}, files=form, timeout=180)
    if not r.ok:
        raise RuntimeError(f"Cloudflare refused the picture: HTTP {r.status_code} {r.text[:300]}")
    data = r.content if r.headers.get("content-type", "").startswith("image/") else base64.b64decode(r.json()["result"]["image"])
    return Image.open(io.BytesIO(data)).convert("RGB")

def portrait(look, name="", seed=7):
    refs, like = (), ""
    if name in P.CHAR:                 # copy the character drawn in the lower half and on the cover
        spr = P.sprite(name, 0, "open", "neutral", 0.8)
        flat = Image.new("RGB", spr.size, (238, 238, 232)); flat.paste(spr, (0, 0), spr)
        refs, like = (flat,), "Redraw the character of image 0 as the same person: same face shape, hair, glasses or moustache, and clothes in the same colours. "
    return _draw(f"{STYLE}{like}Character reference: {look}. One person only, facing the viewer, head to knees, exactly two arms and two hands "
                 "hanging at the sides, plain light background, friendly neutral expression. No text.", refs, width=768, height=1024, seed=seed)

def view(look, setting, seed=7):
    return _draw(f"{STYLE}Background reference: {look} In {setting}. Empty: no people and no vehicles of any kind, open ground or floor in the middle, eye-level wide view. " + NOW.format(setting=setting), seed=seed)

def vehicle_view(kind, setting, seed=7):
    return _draw(f"{STYLE}Vehicle reference: one ordinary {kind} as seen in {setting}, whole and complete, side three-quarter view, "
                 "parked and empty, no people, plain light background. No text, no logos.", seed=seed)

def picture(shot, portraits, looks, views, vehicles, setting, seed=7, avoid=""):
    who, kind = shot["who"], shot["vehicle"]
    cast = " ".join(f"{n} is the person in image {k}: {looks[n]}." for k, n in enumerate(who, 1))
    keep = (" Draw each of them with exactly the same face, hairstyle, body and clothes as in their reference image, "
            "in a new pose inside this scene. Exactly one person in the whole picture.") if who else " No people."
    place = (" The place is the one in image 0: keep its walls, floor, furniture, objects and colours the same, "
             "only the camera may move closer.")
    ride = (f" The only subject is one {kind}, the one in image 1, whole, standing on its wheels on the ground. Nobody in the picture."
            if kind else " No vehicles.")
    fix = f" Avoid this mistake: {avoid}." if avoid else ""
    return _draw(f"{STYLE}{shot['scene_text']}{ride}{place} {cast}{keep}{fix} Correct anatomy, natural proportions. {NOW.format(setting=setting)}",
                 [views[shot["place"]]] + [portraits[n] for n in who] + ([vehicles[kind]] if kind else []), seed=seed)

def repair(im, shot, portraits, looks, why, seed):
    """Correct only the faulty part: repaint the same picture with just that mistake fixed."""
    who = "".join(f" {n} must look like the person in image 1: {looks[n]}." for n in shot["who"])
    return _draw(f"{STYLE}Repaint image 0 exactly as it is: same composition, pose, place, objects and colours. The only change is to fix "
                 f"this mistake: {why[:400]}.{who} Correct anatomy, natural proportions. No text.",
                 [im] + [portraits[n] for n in shot["who"]], seed=seed)

class Seen(BaseModel):
    i: str = Field(description="Picture id exactly as given.")
    people: int = Field(description="Number of people or heads visible, counting people in the background.")
    hands: List[str] = Field(description="One entry per visible hand: where it is and what it does. List every hand, even if that makes more than two.")
    arms: List[str] = Field(description="One entry per visible arm or sleeve, traced from the shoulder. If one shoulder has two forearms, list both.")
    legs: List[str] = Field(description="One entry per visible leg. Empty if hidden or out of the picture.")
    faults: List[str] = Field(description="Every abnormality a viewer would notice, a few words each: missing, floating, fused, backwards or "
        "see-through limbs, six fingers, melted face, wrong size of a person or object next to its surroundings, a person on top of or "
        "inside a vehicle, a broken or half-built vehicle or object, something floating or standing where it cannot, letters or garbled "
        "writing, a speech bubble, clearly another person or other clothes than the reference, or anything else illogical. Empty if none.")

class SeenAll(BaseModel):
    pictures: List[Seen]

CHECK = """You check cartoon pictures for mistakes made by an image generator before they go into a video. Look slowly at each one: left side,
right side, every hand, the face, the clothes, then the objects, the vehicle and the background. Do not assume a person has two hands: list every
hand and arm you actually see. Report only what a viewer would notice as wrong. These are NOT faults: cartoon style, clothing folds, simple hands with
normal fingers, body parts hidden behind something or outside the picture, or a gesture, pose, expression or small object that differs from the description.
Reference drawings come first; do not judge those. Then judge every picture, one entry each."""

def problems(seen, people):
    """The model lists what it sees and the code counts, so an extra hand cannot be waved through."""
    limit = 2 * max(people, 1)
    out = [f"{len(v)} {k}: " + "; ".join(v) for k, v in (("hands", seen.hands), ("arms", seen.arms), ("legs", seen.legs)) if len(v) > limit]
    if seen.people != people:
        out.append(f"{seen.people} people in the picture instead of {people}")
    return "; ".join(out + seen.faults)

def _small(im, size=640):
    im = im.copy(); im.thumbnail((size, size), Image.LANCZOS); return im

def inspect(items, refs, looks):
    """items: {id: (picture, number of people there should be, description, [names])}. All in one request (the free tier counts
    requests). Returns {id: what is wrong}. Raises if any picture was not checked, because an unchecked picture is never used."""
    contents = [CHECK]
    for n in sorted({n for it in items.values() for n in it[3] if n in refs}):
        contents += [f"Reference of {n}: {looks[n]}", _small(refs[n], 448)]
    for k, (im, people, text, who) in items.items():
        contents += [f"Picture {k}. People expected: {people}{' (' + ', '.join(who) + ')' if who else ''}. Asked for: {text}", _small(im)]
    for attempt in (1, 2):
        r = generate_text(contents, types.GenerateContentConfig(response_mime_type="application/json", response_schema=SeenAll, temperature=0.0),
                          what="picture check")
        got = r.parsed if isinstance(r.parsed, SeenAll) else SeenAll.model_validate_json(r.text)
        seen = {s.i.removeprefix("Picture").strip(" .:"): s for s in got.pictures}
        if set(items) <= set(seen):
            wrong = {k: problems(seen[k], items[k][1]) for k in items}
            return {k: w for k, w in wrong.items() if w}
        print("   picture check skipped some pictures" + (", asking again" if attempt == 1 else ""))
    raise RuntimeError("picture check skipped some pictures")

def _again(fn, tries=3):
    for k in range(tries):
        try:
            return fn()
        except Exception as e:
            print(f"   picture failed (try {k + 1}/{tries}): {str(e)[:200]}")
            if k == tries - 1:
                raise
            time.sleep(10 * (k + 1))

def build(reel, captions):
    """Plan, draw and check the whole top half. Raises if it cannot be done well, and the reel then goes out full screen."""
    began = time.time()
    for key in ("CF_ACCOUNT_ID", "CF_API_TOKEN"):
        if not os.getenv(key, "").strip():
            raise RuntimeError(f"the {key} secret is not set")
    def in_time():
        if time.time() - began > TIME_LIMIT:
            raise RuntimeError("drawing the pictures took too long")
    beats, looks, places, setting = plan(reel, captions)
    print(f"   setting: {setting}; people: {', '.join(looks) or 'none'}; places: {', '.join(places)}")

    # 1. reference pictures: one per person, place and kind of vehicle, each checked before anything is copied from it
    saved = {n: ASSETS / "characters" / f"{n}.jpg" for n in looks if n in CAST}
    portraits = {n: Image.open(p).convert("RGB") for n, p in saved.items() if p.exists()}
    kinds = sorted({b["vehicle"] for b in beats if b["vehicle"]})
    makers = {**{f"person {n}": (lambda seed, n=n: portrait(looks[n], n, seed)) for n in looks if n not in portraits},
              **{f"place {n}": (lambda seed, n=n: view(places[n], setting, seed)) for n in places},
              **{f"vehicle {k}": (lambda seed, k=k: vehicle_view(k, setting, seed)) for k in kinds}}
    asked = {**{f"person {n}": looks[n] for n in looks}, **{f"place {n}": "the empty place: " + places[n] for n in places},
             **{f"vehicle {k}": f"one parked, empty {k}" for k in kinds}}
    refs, todo = {}, makers
    for attempt in range(3):
        new = {}
        for name, make in todo.items():
            in_time(); new[name] = _again(lambda: make(seed=7 + 4 * attempt))
        refs.update(new)
        bad = inspect({n: (im, int(n.startswith("person ")), asked[n], []) for n, im in new.items()}, {}, looks) if new else {}
        for n, why in bad.items():
            print(f"   {n} rejected: {why}")
        todo = {n: makers[n] for n in bad}
        if not bad:
            break
    if todo:
        raise RuntimeError("reference pictures still failed the check: " + ", ".join(todo))
    for n in looks:
        if n not in portraits:
            portraits[n] = refs[f"person {n}"]
            if n in saved:                 # a checked cast portrait is kept and reused every day
                saved[n].parent.mkdir(parents=True, exist_ok=True); portraits[n].save(saved[n], quality=92)
    views = {n: refs[f"place {n}"] for n in places}
    vehicles = {k: refs[f"vehicle {k}"] for k in kinds}

    # 2. one picture per beat, all checked; only the faulty ones are corrected and checked again
    drawn = {}
    for k, b in enumerate(beats):
        if "replay" not in b:
            in_time()
            print(f"   {b['start']:5.1f}s {b['place']} {b['who']} {b['vehicle']}: {b['scene_text']}")
            drawn[k] = _again(lambda: picture(b, portraits, looks, views, vehicles, setting))
    def check(ks):
        got = inspect({str(k): (drawn[k], len(beats[k]["who"]), beats[k]["scene_text"], beats[k]["who"]) for k in ks}, portraits, looks)
        return {int(k): w for k, w in got.items()}
    bad, log = check(drawn), []
    for attempt in (1, 2):
        if not bad:
            break
        for k, why in bad.items():
            in_time()
            print(f"   frame {k} rejected: {why}")
            log.append({"frame": k, "problem": why, "fix": "repaired" if attempt == 1 else "redrawn"})
            drawn[k] = _again(lambda: repair(drawn[k], beats[k], portraits, looks, why, 11) if attempt == 1 else
                              picture(beats[k], portraits, looks, views, vehicles, setting, 23, why[:200]))
        bad = check(bad)
    if len(bad) > len(drawn) // 3:
        raise RuntimeError(f"{len(bad)} of {len(drawn)} pictures still failed the check")
    for k, why in bad.items():             # never show a broken picture: hold a good one from the same place
        near = sorted((j for j in drawn if j not in bad and beats[j]["place"] == beats[k]["place"]), key=lambda j: abs(j - k))
        print(f"   frame {k} still wrong ({why}), replaced")
        log.append({"frame": k, "problem": why, "fix": "replaced by a good picture"})
        drawn[k] = drawn[near[0]] if near else views[beats[k]["place"]]
    reel["pictures"] = [{k: b[k] for k in ("start", "place", "who", "vehicle", "scene_text")} for b in beats]
    reel["picture_check"] = log
    return Top(beats, [drawn[b.get("replay", k)] for k, b in enumerate(beats)])

class Top:
    """frame(t) gives the top half at time t."""
    def __init__(self, beats, pictures):
        self.beats = beats
        self.pics = [p.resize((W, PH), Image.LANCZOS) for p in pictures]
        self.at = 0

    def _draw(self, k, t):
        b = self.beats[k]
        end = self.beats[k + 1]["start"] if k + 1 < len(self.beats) else b["end"]
        p = min(max((t - b["start"]) / max(end - b["start"], 0.5), 0.0), 1.0)
        z = 1.0 + 0.08 * (p if k % 2 == 0 else 1 - p)        # slow push in, then pull out
        cw, ch = W / z, PH / z
        x0, y0 = (W - cw) * (0.5 + (0.3 if k % 4 < 2 else -0.3) * (p - 0.5)), (PH - ch) * 0.45
        return self.pics[k].resize((W, PH), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))

    def frame(self, t):
        while self.at + 1 < len(self.beats) and self.beats[self.at + 1]["start"] <= t:
            self.at += 1
        k = self.at
        img, dt = self._draw(k, t), t - self.beats[k]["start"]
        if k and dt < 0.3:
            img = Image.blend(self._draw(k - 1, t), img, max(dt, 0) / 0.3)
        return img
