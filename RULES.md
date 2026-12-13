# Chhutta Chillar standing rules

These rules are permanent. The script writer and the topic scorer read this file on every run, so changing it here changes what the pipeline does.

## Story and narration
1. **One continuous story.** The narration is one coherent piece with a clear flow of meaning, told by Bablu like a shopkeeper telling a regular customer what happened. Every sentence follows from the one before. Never separate lines or jokes stitched together.
2. **Hook opening.** The first line is a short (under 12 words), scroll-stopping opener: a surprising fact or number, a contradiction, or Bablu confessing something. Never a greeting ("नमस्ते", "दोस्तों"), never "आज बात करेंगे", never the channel name. The hook is also the first sentence of the story, so the flow is never broken.
3. Cast members speak only right after Bablu sets them up, in one short sentence, and Bablu picks up straight after.
4. Ends with the fixed sign-off: "ये सब छुट्टा चिल्लर है भाई... पर जोड़ोगे तो काम आएगा। कल फिर गिनेंगे।" ("It's all just loose change, brother... but add it up and it comes in handy. We'll count again tomorrow."). It plays on the channel name: the small coins of daily life look worthless, but collected together they add up to something. "We'll count again tomorrow" is the only nudge to come back: implicit, never explicit. Scripts must never ask viewers to follow, like, share or subscribe.
5. Tone: light on the surface, sharp underneath, social satire in the spirit of Jaspal Bhatti's Flop Show (straight face, absurd systems, the common man's helplessness), but about today: UPI, reels, coaching, EMIs, delivery apps. A pinch of nationalism only where it fits naturally (see the channel bible).
6. **Original characters only.** Never a real person's likeness, voice imitation or film clips; never copy dialogues, scenes or characters from any film or show.

## Topics
7. **Score before choosing.** Every day, the best candidate topics from the news are scored for viral potential (relatable, shareable, funny, strong ending, fresh, safe). The top safe topic becomes the reel.
8. **No repeats.** A topic that repeats or closely resembles anything in [TOPICS.md](TOPICS.md) scores as stale and is not chosen. The same story told from a new angle counts as a repeat.
9. Prefer topics that leave natural room for a future brand tie-in (an everyday product, app or service that could plausibly sit on Bablu's shelf or in the story), but never name, praise or mock a real brand in the script now.
10. All guardrails in `prompts/channel_bible.md` apply (no communal angles, no named private people, no jokes about victims, no party names).

## Video
11. **Watermark** "@chuttachillar" (exact spelling) in the top-right corner of every reel.
12. **No "AI-generated" label on the video.** Only Instagram's own AI flag (`is_ai_generated`) is set on the post.
12a. **Click-bait cover image with every reel.** The make step also draws a cover (the reel's set, Bablu looking shocked, a big Devanagari title of 3 to 7 words that opens a curiosity gap, and the @chuttachillar watermark). It must stay true to the reel: no false claims, no real person's name or likeness. It is used as the Instagram cover (first frames plus `thumb_offset=0`) and sent to Telegram with the video and caption.

## Delivery
13. Every reel posts to Instagram (@chhutta.chillar) at 7:30 AM IST (made at 3:30 AM IST), and the same cover image, video and caption are sent to Vishnu's private chat with the Telegram bot (chat set by the `TG_CHAT_ID` secret; never found through getUpdates).

## Storage
14. **Clean up every day** (9 PM IST): a reel's video, audio and script are deleted from GitHub 3 days after it posts (7 days if it never posted), build files after 2 days, and run logs after 14 days. TOPICS.md and the topic history are never deleted.

## Cost
15. **Completely free.** Gemini free tier only (no billing), free news feeds, code-drawn characters, GitHub Actions free minutes, direct upload to Instagram. Never add a paid service.

## Focus
16. No side features or extras beyond what Vishnu asked for. When a choice is needed, give one recommended option, not a list.

## Instagram upload (lessons learned on the Malayalam channel)
17. **Encode every reel to Instagram's spec before upload:** H.264 High, level 4.1, yuv420p, 30 fps, keyframe every 2 s; AAC audio at **128 kbps, 48 kHz, stereo**. A reel with 192 kbps mono audio was refused by Instagram's upload server (`400 ProcessingFailedError`); re-encoding to this spec fixed it. The post step re-encodes every reel automatically, so never remove that step or raise the audio bitrate.
18. **Upload to the `uri` Instagram returns with the container** (`Authorization: OAuth <token>`, `offset: 0`, `file_size`), never a hand-built upload address. On an upload refusal, check the video format first before changing the request.
19. Gemini TTS needs `api_version` `v1beta`.
