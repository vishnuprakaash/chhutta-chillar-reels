import os, time
from google import genai
from google.genai import types

# Without a limit, one stalled request hangs the whole build (24 Dec 2026: 75 minutes, no reel).
CALL_TIMEOUT_MS = 240_000
TIMEOUT_TRIES = 2

_client = None
def client():
    global _client
    if _client is None:
        # Speech generation is only on the v1beta API.
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"],
                               http_options=types.HttpOptions(api_version=os.getenv("GEMINI_API_VERSION", "v1beta"),
                                                              timeout=CALL_TIMEOUT_MS))
    return _client

def retry(fn, tries=6, what="Gemini call"):
    for i in range(tries):
        try:
            return fn()
        except Exception as e:
            msg = str(e)
            if ("Timeout" in type(e).__name__ or "timed out" in msg) and i < min(tries, TIMEOUT_TRIES) - 1:
                print(f"{what}: no answer in {CALL_TIMEOUT_MS // 1000}s, trying again")
                continue
            if any(k in msg for k in ("429", "RESOURCE_EXHAUSTED", "503", "500", "UNAVAILABLE", "DEADLINE")) and i < tries - 1:
                wait = 15 * (i + 1)
                print(f"{what}: busy or rate-limited, retrying in {wait}s ({msg[:120]})")
                time.sleep(wait)
                continue
            raise
