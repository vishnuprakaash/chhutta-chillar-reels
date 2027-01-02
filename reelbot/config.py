import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA = ROOT / "data"
PROMPTS = ROOT / "prompts"

TEXT_MODEL = os.getenv("TEXT_MODEL", "gemini-3.8-flash")
# Free models with their own separate daily limits, tried in order when the one before is busy or out of quota.
TEXT_FALLBACKS = ["gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
TTS_MODEL = os.getenv("TTS_MODEL", "gemini-3.8-flash-tts")
TTS_FALLBACKS = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-3.1-flash-tts-preview"]

# The narrator. Swap the name here, in prompts/channel_bible.md and in the CHAR table of reelbot/puppets.py.
NARRATOR = "Bablu"

SIGN_OFF_HI = "ये सब छुट्टा चिल्लर है भाई... <short pause> पर जोड़ोगे तो काम आएगा। कल फिर गिनेंगे।"
SIGN_OFF_EN = "It's all just loose change, brother... but add it up and it comes in handy. We'll count again tomorrow."

# Voices and style notes from the channel bible.
VOICES = {
    "Bablu": ("Charon", "A Hindi-speaking man in his early thirties from a mid-sized North Indian town, speaking everyday spoken Hindi with natural English words mixed in. A small shopkeeper talking across his counter: calm, dry, straight-faced and polite, like he is reporting something completely normal that is actually absurd. Unhurried pace, never shouting. Let a short pause sit before every punchline and deliver the punchline flatter, not louder. Warmth and a little tiredness underneath. In the final lines, soften and slow down, almost thinking aloud."),
    "Dadi": ("Vindemiatrix", "Elderly North Indian woman, slow, sharp-tongued, affectionate and teasing."),
    "Papa": ("Algenib", "Retired North Indian government clerk, confident, certain of every WhatsApp forward he shares."),
    "Mummy": ("Kore", "North Indian mother, practical, quick, mildly exasperated."),
    "Rinku": ("Puck", "Overexcited young North Indian man, coaching and startup jargon, fast."),
    "Chhedi": ("Orus", "Middle-aged tea stall owner and party worker, loud and sure of himself."),
    "Pinky": ("Achernar", "Warm and tired young Indian woman on a video call from a big city far away."),
}

# Split-screen cartoon pictures above Bablu. Off until Vishnu approves the sample (2 Jan 2027).
SPLIT_PICTURES = os.getenv("SPLIT_PICTURES", "false").lower() == "true"
# Where the pictures are set when the story has no place of its own.
PICTURE_SETTING = "a mid-sized North Indian town, India"

# 7:30 AM IST posting; Indian time is used for dates.
TZ = "Asia/Kolkata"

# Handle shown on every reel (top right). Set to "" to turn off.
WATERMARK = os.getenv("WATERMARK", "@chuttachillar")
